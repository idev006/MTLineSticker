from copy import deepcopy
from pathlib import Path
import os
import json
from PIL import Image, ImageDraw
import pytest
from line_sticker_pipeline.batch_project import BatchProject, run_project
from line_sticker_pipeline.engine import sha256_file
from line_sticker_pipeline.paired_outputs import pair_state


def make_sheet(path,color=(90,200,130)):
    path.parent.mkdir(parents=True,exist_ok=True)
    image=Image.new('RGB',(620,300),color)
    draw=ImageDraw.Draw(image)
    for x in (10,320):
        draw.rectangle((x,10,x+280,280),outline='black',width=4)
        draw.rectangle((x+70,80,x+200,230),fill=(120,65,30))
    image.save(path)


def test_precedence_and_edit_isolation(tmp_path):
    a=tmp_path/'a.png'; b=tmp_path/'b.png'; make_sheet(a); make_sheet(b)
    project=BatchProject(); project.add_files([a,b]); first,second=project.jobs
    project.set_defaults({'bg_tolerance':30})
    project.update([first.id],{'bg_tolerance':45})
    project.update([first.id],{'bg_tolerance':60},frame=2)
    first,second=project.jobs
    assert project.effective(first).bg_tolerance==45
    assert project.effective(first,2).bg_tolerance==60
    assert project.effective(second).bg_tolerance==30
    project.reset(first.id,2); assert project.effective(first,2).bg_tolerance==45


def test_project_roundtrip_relative_paths(tmp_path):
    a=tmp_path/'inputs/a.png'; make_sheet(a)
    project=BatchProject(); project.add_files([a]); project.update([project.jobs[0].id],{'fit_margin':30})
    path=tmp_path/'project.json'; project.save(path)
    assert not Path(json.loads(path.read_text())['project']['jobs'][0]['source']).is_absolute()
    loaded=BatchProject.load(path)
    assert loaded==project
    with pytest.raises(ValueError): loaded.update([loaded.jobs[0].id],{'wrong_field':4})
    payload=json.loads(path.read_text())
    payload['project']['jobs'][0].pop('cut_outputs')
    payload['project']['jobs'][0].pop('analysis_report')
    payload['project']['jobs'][0].pop('preflight_signature')
    payload['project']['jobs'][0].pop('preflight_mask_sha256')
    path.write_text(json.dumps(payload))
    legacy=BatchProject.load(path)
    assert legacy.jobs[0].cut_outputs==[]
    assert legacy.jobs[0].analysis_report=={}
    assert legacy.jobs[0].preflight_signature==''
    assert legacy.jobs[0].preflight_mask_sha256==''


def test_independent_parallel_configs_and_failed_sheet(tmp_path):
    a=tmp_path/'input/a.png'; b=tmp_path/'input/b.png'; c=tmp_path/'input/c.png'
    for path in (a,b,c): make_sheet(path)
    project=BatchProject(); project.add_files([a,b,c]); project.workers=2
    ids=[j.id for j in project.jobs]
    project.update([ids[0]],{'fit_margin':20})
    project.update([ids[1]],{'fit_margin':40})
    project.update([ids[1]],{'fit_margin':60},frame=2)
    c.write_bytes(b'changed')
    result=run_project(project,tmp_path/'output')
    assert result[ids[0]]['status']=='COMPLETED'
    assert result[ids[1]]['status']=='COMPLETED'
    assert result[ids[2]]['status']=='FAILED'
    assert 'changed' in result[ids[2]]['error']
    assert len(result[ids[0]]['cut_outputs'])==len(result[ids[0]]['outputs'])==2
    assert pair_state(result[ids[0]]['outputs'],result[ids[0]]['cut_outputs'])=='SYNCED'
    assert result[ids[0]]['analysis_report']['ai_review']['status']=='not_requested'
    assert result[ids[0]]['analysis_report']['mode']=='grid'
    project.apply_outcomes(result)
    assert project.job(ids[0]).analysis_report['ai_review']['status']=='not_requested'
    boxes=[]
    for path in result[ids[1]]['outputs']:
        with Image.open(path) as im: boxes.append(im.getchannel('A').getbbox())
    assert boxes[1][3]-boxes[1][1] < boxes[0][3]-boxes[0][1]
    # Separate revisions never remove the first run's successful outputs.
    prior=Path(result[ids[0]]['outputs'][0])
    again=run_project(project,tmp_path/'output',[ids[0]])
    assert prior.exists() and str(prior)!=again[ids[0]]['outputs'][0]


def test_invalid_frame_does_not_claim_success(tmp_path):
    a=tmp_path/'input/a.png'; make_sheet(a)
    project=BatchProject(); project.add_files([a]); job=project.jobs[0]
    project.update([job.id],{'fit_margin':30},frame=99)
    result=run_project(project,tmp_path/'output')
    assert result[job.id]['status']=='FAILED'


def test_bad_project_and_empty_selection(tmp_path):
    path=tmp_path/'bad.json'; path.write_text('{"schema_version":false}')
    with pytest.raises(ValueError): BatchProject.load(path)
    with pytest.raises(ValueError): run_project(BatchProject(),tmp_path/'out')


def test_analysis_and_ai_modes_are_sheet_scoped_and_legacy_projects_migrate(tmp_path):
    source=tmp_path/'input.png'; make_sheet(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed','ai_mode':'auto'})
    job=project.jobs[0]
    assert project.effective(job).analysis_mode=='unframed'
    with pytest.raises(ValueError,match='whole sheet'):
        project.update([job.id],{'ai_mode':'on'},frame=1)
    path=tmp_path/'project.json'; project.save(path)
    payload=json.loads(path.read_text())
    payload['project']['defaults'].pop('analysis_mode')
    payload['project']['defaults'].pop('ai_mode')
    payload['project']['jobs'][0]['frames']={'1':{'fit_margin':20,'ai_mode':'on'}}
    path.write_text(json.dumps(payload))
    loaded=BatchProject.load(path); migrated=loaded.jobs[0]
    assert loaded.defaults.analysis_mode=='grid' and loaded.defaults.ai_mode=='off'
    assert migrated.frames['1']=={'fit_margin':20}
    assert any('migrated sheet-only settings ai_mode' in warning for warning in migrated.warnings)


def test_failed_unframed_sheet_keeps_engine_diagnostics_in_batch_outcome(tmp_path):
    import numpy as np
    source=tmp_path/'source'/'uncertain.png'; source.parent.mkdir()
    Image.fromarray(np.random.default_rng(4).integers(0,255,(180,220,3),dtype=np.uint8)).save(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed','ai_mode':'off'})
    result=run_project(project,tmp_path/'run',[job.id])[job.id]
    assert result['status']=='FAILED'
    assert result['analysis_report']['status']=='uncertain_background'
    assert result['analysis_report']['ai_review']['status']=='not_requested'
    assert not list((tmp_path/'run'/job.id).rglob('*.png'))
    project.apply_outcomes({job.id:result})
    assert project.job(job.id).analysis_report['status']=='uncertain_background'


def test_synthetic_unframed_batch_inspect_to_worker_outputs_and_manifest(tmp_path):
    import numpy as np
    from line_sticker_pipeline.sheet_preflight import inspect_sheet, preflight_signature
    source=tmp_path/'source'/'flat-sheet.png'; source.parent.mkdir()
    image=Image.new('RGB',(1280,560),(243,12,208)); draw=ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x,y=28+col*310,28+row*260
            draw.ellipse((x,y,x+215,y+205),fill='white')
            draw.ellipse((x+16,y+16,x+199,y+189),fill=(20,80+col*25,190))
            draw.ellipse((x+70,y+58,x+112,y+100),fill=(255,210,40))
    image.save(source)
    before=sha256_file(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed','ai_mode':'off'})
    project.job(job.id).expected_count=8
    _,preview=inspect_sheet(project,job.id)
    assert preview['count']==8 and preview['analysis']['status']=='ok'
    project.job(job.id).preflight_signature=preflight_signature(project,project.job(job.id))
    project.job(job.id).preflight_mask_sha256=preview['mask_sha256']

    destination=tmp_path/'fresh-run'
    result=run_project(project,destination,[job.id])[job.id]
    assert result['status']=='COMPLETED',result['error']
    assert len(result['outputs'])==len(result['cut_outputs'])==8
    assert result['analysis_report']['mask_sha256']==preview['mask_sha256']
    assert result['analysis_report']['ai_review']['status']=='not_requested'
    assert pair_state(result['outputs'],result['cut_outputs'])=='SYNCED'
    for prepared,cut in zip(result['outputs'],result['cut_outputs']):
        with Image.open(prepared) as canvas:
            assert canvas.size==(370,320) and canvas.mode=='RGBA'
            box=canvas.getchannel('A').getbbox(); assert box
            assert min(box[0],box[1],370-box[2],320-box[3])>=10
        with Image.open(cut) as natural:
            assert natural.mode=='RGBA' and natural.size!=(370,320)
    manifests=list(destination.glob('run-*.json'))
    assert len(manifests)==1
    recorded=json.loads(manifests[0].read_text(encoding='utf-8'))[job.id]
    assert recorded['analysis_report']['mask_sha256']==preview['mask_sha256']
    assert sha256_file(source)==before


@pytest.mark.skipif(not os.environ.get('MT_BATCH_REAL_SOURCE'),reason='optional real-source Batch integration')
def test_real_source_unframed_batch_off_integrity_and_outputs(tmp_path):
    source=Path(os.environ['MT_BATCH_REAL_SOURCE']).resolve()
    assert source.is_file()
    before=sha256_file(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed','ai_mode':'off'})
    project.job(job.id).expected_count=8
    result=run_project(project,tmp_path/'real-batch-output',[job.id])[job.id]
    assert result['status']=='COMPLETED',result['error']
    assert len(result['outputs'])==len(result['cut_outputs'])==8
    assert result['analysis_report']['status']=='ok'
    assert result['analysis_report']['ai_review']['status']=='not_requested'
    for prepared,cut in zip(result['outputs'],result['cut_outputs']):
        with Image.open(prepared) as image:
            assert image.size==(370,320) and image.mode=='RGBA'
            box=image.getchannel('A').getbbox(); assert box
            assert min(box[0],box[1],370-box[2],320-box[3])>=10
        with Image.open(cut) as image:
            assert image.mode=='RGBA' and image.size!=(370,320)
    assert sha256_file(source)==before
