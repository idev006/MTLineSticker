from copy import deepcopy
from pathlib import Path
import numpy as np
from PIL import Image
import pytest
from test_batch_project import make_sheet
from line_sticker_pipeline.batch_project import BatchProject, run_project
from line_sticker_pipeline.single_sticker import preview_sticker, reprocess_sticker
from line_sticker_pipeline.parallel import ProcessingCancelled


def setup_project(tmp_path):
    source=tmp_path/'input/sheet.png'; make_sheet(source)
    project=BatchProject(); project.add_files([source])
    return project,project.jobs[0].id


def test_preview_without_saved_outputs_and_errors(tmp_path):
    project,jid=setup_project(tmp_path); before=deepcopy(project)
    result=preview_sticker(project,jid,1)
    assert result['rgba'].shape==(320,370,4) and project==before
    assert not (tmp_path/'out').exists()
    with pytest.raises(ValueError): reprocess_sticker(project,jid,1,tmp_path/'out')
    with pytest.raises(ValueError): preview_sticker(project,jid,99)
    with pytest.raises(ProcessingCancelled): preview_sticker(project,jid,1,lambda:True)
    Path(project.job(jid).source).write_bytes(b'changed')
    with pytest.raises(ValueError,match='Source changed'): preview_sticker(project,jid,1)
    assert project==before


def test_reprocess_isolation_freshness_and_roundtrip(tmp_path):
    project,jid=setup_project(tmp_path)
    project.apply_outcomes(run_project(project,tmp_path/'out'))
    old=list(project.job(jid).outputs); contents=[Path(p).read_bytes() for p in old]
    project.update([jid],{'fit_margin':50},frame=1)
    preview=preview_sticker(project,jid,1)
    result=reprocess_sticker(project,jid,1,tmp_path/'out')
    assert project.job(jid).outputs==old
    assert np.array_equal(np.array(Image.open(result['output'])),preview['rgba'])
    assert np.array_equal(np.array(Image.open(result['cut_output'])),preview['artwork'])
    project.apply_sticker(jid,1,result)
    job=project.job(jid)
    assert job.status=='COMPLETED' and job.outputs[0]!=old[0] and job.outputs[1:]==old[1:]
    assert len(job.cut_outputs)==len(job.outputs) and job.cut_outputs[0]==result['cut_output']
    assert [Path(p).read_bytes() for p in old]==contents
    project.save(tmp_path/'project.json'); assert BatchProject.load(tmp_path/'project.json')==project
    project.update([jid],{'bg_tolerance':70})
    result=reprocess_sticker(project,jid,1,tmp_path/'out'); project.apply_sticker(jid,1,result)
    assert project.job(jid).status=='STALE'
    project.job(jid).render_keys={}
    project.apply_sticker(jid,1,result); assert project.job(jid).status=='STALE'
    project.update([jid],{'fit_margin':60},frame=1)
    snapshot=deepcopy(project)
    with pytest.raises(ValueError,match='Settings changed'): project.apply_sticker(jid,1,result)
    with pytest.raises(ProcessingCancelled): reprocess_sticker(project,jid,1,tmp_path/'out',lambda:True)
    assert project==snapshot
