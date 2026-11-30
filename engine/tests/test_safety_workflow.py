import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from copy import deepcopy
from pathlib import Path
from dataclasses import asdict
import numpy as np
import pytest
from PIL import Image
from test_single_sticker import setup_project
from line_sticker_pipeline.batch_project import BatchProject, _run_sheet
from line_sticker_pipeline.sheet_preflight import inspect_sheet, geometry_report
from line_sticker_pipeline.engine import EngineConfig, StickerEngine
from line_sticker_pipeline.scoped_cleanup import apply_cleanup
from line_sticker_pipeline.config import StudioConfig


def test_preflight_count_geometry_and_persistence(tmp_path):
    project,jid=setup_project(tmp_path); job=project.job(jid)
    before=Path(job.source).read_bytes(); job.expected_count=3
    image,report=inspect_sheet(project,jid)
    assert report['count']==2 and 'Expected 3' in report['errors'][0]
    with pytest.raises(ValueError,match='Expected 3'):
        _run_sheet(job.source,job.source_hash,str(tmp_path/'blocked'),asdict(project.effective(job)),{},3)
    assert not (tmp_path/'blocked').exists()
    project.update([jid],{'crop_separate_sides':True,'crop_top':2},1)
    _,report=inspect_sheet(project,jid)
    assert report['frames'][0]['crop']==StickerEngine(project.effective(project.job(jid),1)).crop_rect(image,report['frames'][0]['frame'])
    path=tmp_path/'project.json'; project.save(path)
    assert BatchProject.load(path)==project
    assert Path(job.source).read_bytes()==before
    report=geometry_report(image,[(0,0,100,100),(50,50,100,100)],lambda i:EngineConfig())
    assert any('overlap' in w for w in report['warnings'])


def rule_for(crop):
    h,w=crop.shape[:2]
    return dict(source='a'*64,frame=1,crop=[0,0,w,h],color=[0,255,0],tolerance=0,
                polygons=[[[0,0],[5,0],[5,9],[0,9]]])


def test_scoped_delete_isolation_protection_empty_and_stale():
    crop=np.full((10,20,4),(0,255,0,255),np.uint8); rule=rule_for(crop)
    before=crop.copy()
    result,count=apply_cleanup(crop,[rule],'a'*64,1,rule['crop'],[(2,2,1)])
    assert count>0 and result[2,2,3]==255 and result[8,2,3]==0
    assert np.array_equal(result[:,6:],crop[:,6:]) and np.array_equal(crop,before)
    empty=rule|{'polygons':[]}
    assert np.array_equal(apply_cleanup(crop,[empty],'a'*64,1,rule['crop'])[0],crop)
    for source,bounds in [('b'*64,rule['crop']),('a'*64,[1,0,20,10])]:
        with pytest.raises(ValueError,match='changed'): apply_cleanup(crop,[rule],source,1,bounds)


def test_cleanup_preset_preview_export_parity(tmp_path):
    from line_sticker_pipeline.single_sticker import preview_sticker
    project,jid=setup_project(tmp_path); job=project.job(jid)
    image,report=inspect_sheet(project,jid)
    x,y,w,h=report['frames'][0]['crop']
    color=[int(v) for v in image[y+10,x+10,:3][::-1]]
    rule=dict(source=job.source_hash,frame=1,crop=[x,y,w,h],color=color,tolerance=2,
              polygons=[[[0,0],[w//2,0],[w//2,h-1],[0,h-1]]])
    project.update([jid],{'scoped_cleanup':[rule]},1); job=project.job(jid)
    cfg=project.effective(job,1); path=tmp_path/'preset.json'; StudioConfig(engine=cfg).save(path)
    assert StudioConfig.load(path).engine==cfg
    preview=preview_sticker(project,jid,1)
    out=tmp_path/'out'; report=StickerEngine(project.effective(job)).process_sheet(job.source,out,frame_configs={1:cfg})
    assert report['stickers'][0]['scoped_pixels_removed']>0
    assert np.array_equal(np.array(Image.open(out/'01.png')),preview['rgba'])
    assert np.array_equal(np.array(Image.open(out/'cut/01.png')),preview['artwork'])
    assert project.effective(job,2).scoped_cleanup==[]


def test_preflight_and_cleanup_viewport(tmp_path):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt,QPointF
    from line_sticker_pipeline.workflow_ui import PreflightDialog,CleanupDialog
    app=QApplication.instance() or QApplication([])
    project,jid=setup_project(tmp_path)
    dialog=PreflightDialog(project,jid); dialog.show(); app.processEvents()
    dialog.expected.setValue(3); assert 'ประมวลผลชีตนี้ไม่ได้' in dialog.note.text()
    x,y,w,h=dialog.report['frames'][0]['frame']
    point=dialog.view.mapFromScene(QPointF(x+w/2,y+h/2))
    QTest.mouseDClick(dialog.view.viewport(),Qt.LeftButton,pos=point); app.processEvents()
    assert dialog.selected_frame==1
    editor=CleanupDialog(project,jid,1); editor.show(); app.processEvents()
    view=editor.view
    def click(x,y): QTest.mouseClick(view.viewport(),Qt.LeftButton,pos=view.mapFromScene(QPointF(x,y)))
    click(10,10); assert editor.color is not None and view.mode=='Polygon'
    for p in [(5,5),(50,5),(50,50),(5,50)]: click(*p)
    QTest.keyClick(view,Qt.Key_Return); assert len(editor.polygons)==1
    editor.save_rules(); assert len(editor.result_rules)==1
    project.update([jid],{'scoped_cleanup':editor.result_rules},1)
    path=tmp_path/'p.json'; project.save(path); assert BatchProject.load(path)==project
    editor.close(); dialog.close()


def test_preflight_marks_inferred_frame_for_review(monkeypatch):
    from types import SimpleNamespace
    from PySide6.QtWidgets import QApplication, QGraphicsRectItem
    from PySide6.QtCore import Qt
    from line_sticker_pipeline.workflow_ui import PreflightDialog
    import line_sticker_pipeline.workflow_ui as workflow_ui
    app=QApplication.instance() or QApplication([])
    image=np.zeros((180,180,4),dtype=np.uint8)
    report={'count':1,'expected':1,'errors':[],
        'warnings':['Sticker 1: frame reconstructed from neighboring grid evidence; inspect before processing.'],
        'frames':[{'number':1,'frame':(10,10,100,100),'crop':(12,12,96,96),
                   'inferred':True,'crop_risk':None}]}
    monkeypatch.setattr(workflow_ui,'inspect_sheet',lambda project,jid,**_:(image,report))
    project=SimpleNamespace(job=lambda jid:SimpleNamespace(expected_count=1))
    dialog=PreflightDialog(project,'job')
    assert 'กรอบสร้างจากตำแหน่งข้างเคียง' in dialog.note.text()
    rects=[item for item in dialog.view.scene().items() if isinstance(item,QGraphicsRectItem)]
    assert any(item.pen().style()==Qt.DashLine and item.pen().color().name()=='#cc00ff' for item in rects)
    dialog.close(); app.processEvents()


def test_unframed_preflight_shows_candidate_masks_and_blocks_count_mismatch(tmp_path):
    from PIL import ImageDraw
    from PySide6.QtWidgets import QApplication, QCheckBox
    from line_sticker_pipeline.workflow_ui import PreflightDialog
    source=tmp_path/'unframed.png'
    image=Image.new('RGB',(500,240),(243,12,208)); draw=ImageDraw.Draw(image)
    draw.ellipse((25,25,205,215),fill='white'); draw.ellipse((280,25,460,215),fill='white')
    draw.ellipse((45,45,185,195),fill=(30,90,180)); draw.ellipse((300,45,440,195),fill=(190,70,40))
    image.save(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed'})
    project.job(job.id).expected_count=2
    view_image,report=inspect_sheet(project,job.id)
    assert report['analysis_mode']=='unframed' and report['analysis']['status']=='ok'
    from line_sticker_pipeline.unframed_detection import masks_sha256
    assert report['count']==2 and all(frame.get('mask') is not None for frame in report['frames'])
    assert report['mask_sha256']==masks_sha256([frame['mask'] for frame in report['frames']])
    app=QApplication.instance() or QApplication([])
    dialog=PreflightDialog(project,job.id)
    assert dialog.view.show_masks
    assert isinstance(dialog.mask_toggle,QCheckBox) and dialog.mask_toggle.isChecked()
    dialog.expected.setValue(3)
    assert 'ประมวลผลชีตนี้ไม่ได้' in dialog.note.text()
    assert 'พิกเซลที่ไม่แน่ใจ' in dialog.note.text()
    dialog.mask_toggle.setChecked(False); assert not dialog.view.show_masks
    dialog.close(); app.processEvents()


def test_linked_zoom_pan_and_blink(tmp_path):
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    app=QApplication.instance() or QApplication([])
    before=np.zeros((320,370,4),np.uint8); before[60:260,80:290]=(0,255,0,255)
    after=before.copy(); after[80:120,100:130,3]=0
    path=tmp_path/'before.png'; Image.fromarray(before).save(path)
    dialog=ComparisonDialog(after,str(path),1); dialog.show(); app.processEvents()
    left,right=dialog.comparable
    for view in dialog.views:
        mapped=view.mapFromScene(view.sceneRect()).boundingRect()
        assert mapped.width()<=view.viewport().width() and mapped.height()<=view.viewport().height()
    left.set_zoom(4); left.centerOn(180,150); app.processEvents()
    assert abs(right.transform().m11()-4)<.001
    a=left.mapToScene(left.viewport().rect().center()); b=right.mapToScene(right.viewport().rect().center())
    assert abs(a.x()-b.x())<1 and abs(a.y()-b.y())<1
    dialog.blink.setChecked(True)
    assert right.image_item.pixmap().toImage()==left.picture.toImage()
    dialog.blink.setChecked(False)
    assert right.image_item.pixmap().toImage()==right.picture.toImage()
    dialog.linked.setChecked(False); left.set_zoom(2); assert right.transform().m11()==4
    dialog.close()


def test_manual_warning_history_and_old_project(tmp_path,monkeypatch):
    import json
    from PySide6.QtWidgets import QApplication,QMessageBox
    from line_sticker_pipeline.batch_ui import BatchWindow
    from line_sticker_pipeline.single_sticker import reprocess_sticker
    from line_sticker_pipeline.mask_editor import MaskSession
    from line_sticker_pipeline.batch_project import run_project
    app=QApplication.instance() or QApplication([])
    project,jid=setup_project(tmp_path); project.apply_outcomes(run_project(project,tmp_path/'out'))
    job=project.job(jid); old=job.outputs[0]; original=Path(old).read_bytes()
    session=MaskSession(old); session.rgb[150,150]=[200,20,20]; edited=session.save()
    project.apply_manual_edit(jid,1,old,edited)
    assert project.is_manual(job,1) and job.history[0]['output']==old
    w=BatchWindow(); w.project=project; messages=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *args:messages.append(args[2]) or QMessageBox.No)
    assert not w.confirm_reprocess([job],1) and 'ไม่นำงานแก้ด้วยมือกลับมาใส่' in messages[0]
    result=reprocess_sticker(project,jid,1,tmp_path/'out'); project.apply_sticker(jid,1,result)
    assert not project.is_manual(job,1) and job.history[-1]['manual']
    assert job.history[-1]['output']==edited and Path(job.history[-1]['cut_output']).is_file()
    assert Path(old).read_bytes()==original and Path(edited).is_file()
    path=tmp_path/'project.json'; project.save(path); assert BatchProject.load(path)==project
    data=json.loads(path.read_text(encoding='utf-8'))
    assert not Path(data['project']['jobs'][0]['history'][0]['output']).is_absolute()
    for key in ('history','manual_frames','expected_count'): data['project']['jobs'][0].pop(key)
    path.write_text(json.dumps(data),encoding='utf-8'); assert BatchProject.load(path).jobs[0].history==[]
    w.dirty=False; w.close()


def test_real_cancel_retains_active_and_resume_skips_completed(tmp_path):
    import json
    from test_batch_project import make_sheet
    from line_sticker_pipeline.batch_project import run_project
    project=BatchProject(workers=1)
    for n in range(3):
        path=tmp_path/'input'/f'{n}.png'; make_sheet(path); project.add_files([path])
    running=[]; states=[]
    def progress(jid,status,message):
        states.append((jid,status))
        if status=='RUNNING': running.append(jid)
    outcomes=run_project(project,tmp_path/'out',progress=progress,should_cancel=lambda:bool(running))
    project.apply_outcomes(outcomes)
    assert [j.status for j in project.jobs]==['COMPLETED','CANCELLED','CANCELLED']
    assert len(running)==1 and len(project.jobs[0].outputs)==2
    assert json.loads(next((tmp_path/'out').glob('run-*.json')).read_text(encoding='utf-8'))==outcomes
    old=deepcopy(project.jobs[0]); path=tmp_path/'project.json'; project.save(path); project=BatchProject.load(path)
    project.apply_outcomes(run_project(project,tmp_path/'out',ids=project.resume_ids()))
    assert all(j.status=='COMPLETED' for j in project.jobs)
    assert project.jobs[0]==old and project.resume_ids()==[]


@pytest.mark.parametrize('mode',['keep','remove','auto'])
def test_source_coordinate_comparison_matches_artwork(tmp_path,mode):
    from line_sticker_pipeline.single_sticker import preview_sticker
    from line_sticker_pipeline.engine import trim_transparent_rgba
    project,jid=setup_project(tmp_path)
    project.update([jid],{'background_mode':mode},1)
    result=preview_sticker(project,jid,1)
    assert result['aligned_source'].shape==result['aligned_result'].shape
    assert np.array_equal(trim_transparent_rgba(result['aligned_result']),result['artwork'])
    if mode=='keep':
        assert np.array_equal(result['aligned_source'],result['aligned_result'])


def test_scoped_source_comparison_preserves_coordinate_and_alpha(tmp_path):
    from PIL import ImageDraw
    from line_sticker_pipeline.single_sticker import preview_sticker
    from line_sticker_pipeline.engine import trim_transparent_rgba
    source=tmp_path/'sheet.png'; im=Image.new('RGBA',(300,300),(0,0,0,0)); draw=ImageDraw.Draw(im)
    draw.rectangle((5,5,294,294),outline='black',width=4)
    draw.rectangle((50,50,230,230),fill='white'); draw.rectangle((30,30,36,36),fill=(0,255,0,255))
    im.save(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    _,report=inspect_sheet(project,job.id); x,y,w,h=report['frames'][0]['crop']
    rule=dict(source=job.source_hash,frame=1,crop=[x,y,w,h],color=[0,255,0],tolerance=0,
              polygons=[[[20-x,20-y],[40-x,20-y],[40-x,40-y],[20-x,40-y]]])
    project.update([job.id],{'scoped_cleanup':[rule]},1)
    result=preview_sticker(project,job.id,1)
    assert result['aligned_source'][32-y,32-x,3]==255
    assert result['aligned_result'][32-y,32-x,3]==0
    assert np.array_equal(result['aligned_result'][100-y,100-x],[255,255,255,255])
    # Preserved alpha already trims to content before final trim; reconstruction
    # contains extra transparent source pixels, not extra processed artwork.
    aligned=Image.fromarray(result['aligned_result']); artwork=Image.fromarray(result['artwork'])
    assert np.array_equal(np.array(aligned.crop(aligned.getchannel('A').getbbox())),
                          np.array(artwork.crop(artwork.getchannel('A').getbbox())))


def test_open_source_comparison_from_preview(tmp_path):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer,Qt
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    from line_sticker_pipeline.single_sticker import preview_sticker
    app=QApplication.instance() or QApplication([])
    project,jid=setup_project(tmp_path); result=preview_sticker(project,jid,1)
    source=result['aligned_source'].copy(); processed=result['aligned_result'].copy()
    parent=ComparisonDialog(result['rgba'],None,1,crop_preview=result); parent.show(); app.processEvents()
    evidence=[]
    def inspect_modal():
        dialog=app.activeModalWidget()
        if dialog is not None:
            try:
                evidence.append(len(dialog.comparable))
                evidence.append(dialog.comparable[0].picture.size()==dialog.comparable[1].picture.size())
                dialog.comparable[0].set_zoom(3)
                evidence.append(dialog.comparable[1].transform().m11())
                dialog.blink.setChecked(True)
                evidence.append(dialog.comparable[0].picture.toImage()==dialog.comparable[1].image_item.pixmap().toImage())
            finally: dialog.accept()
    QTimer.singleShot(0,inspect_modal)
    QTest.mouseClick(parent.source_compare,Qt.LeftButton)
    assert evidence==[2,True,3.0,True]
    assert np.array_equal(source,result['aligned_source']) and np.array_equal(processed,result['aligned_result'])
    parent.close()


def test_cancel_before_start_and_resume_disabled_filter(tmp_path):
    from line_sticker_pipeline.batch_project import run_project
    project,jid=setup_project(tmp_path)
    outcomes=run_project(project,tmp_path/'out',should_cancel=lambda:True)
    assert outcomes[jid]['status']=='CANCELLED' and not outcomes[jid]['outputs']
    assert not list((tmp_path/'out').rglob('*.png'))
    project.apply_outcomes(outcomes); project.job(jid).enabled=False
    assert project.resume_ids()==[]


def test_expected_count_blocks_existing_export(tmp_path):
    from line_sticker_pipeline.review_export import export_reviewed
    project,jid=setup_project(tmp_path); job=project.job(jid)
    job.status='COMPLETED'; job.expected_count=2; job.outputs=['one.png']
    with pytest.raises(ValueError,match='expected 2'):
        export_reviewed(project,tmp_path/'out')
