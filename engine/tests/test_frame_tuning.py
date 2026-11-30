import os
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
import pytest
from dataclasses import replace
from line_sticker_pipeline.engine import EngineConfig,StickerEngine
from line_sticker_pipeline.frame_geometry import clean_connected_rule,inner_bounds
from line_sticker_pipeline.config import StudioConfig
from test_frame_geometry import reference


@pytest.mark.parametrize('method',['inner_edge','inner_connected','fixed_inset','legacy_color'])
def test_asymmetric_crop(method):
    a=reference()
    cfg=EngineConfig(frame_cut_method=method,crop_separate_sides=True,
                     crop_left=2,crop_top=3,crop_right=4,crop_bottom=5)
    rect=StickerEngine(cfg).crop_rect(a,(0,0,200,200))
    assert rect==((11,12,176,174) if method.startswith('inner') else (2,3,194,192))
    if method=='inner_connected':
        x,y,w,h=rect
        result=StickerEngine(replace(cfg,background_mode='auto')).render_frame_artwork(
            a[y:y+h,x:x+w],'a'*64,1,list(rect),a)
        assert result.shape[2]==4


def test_empty_crop_rejected_and_unchanged_source():
    a=reference(); before=a.copy()
    with pytest.raises(ValueError,match='no artwork'):
        StickerEngine(EngineConfig(frame_cut_method='fixed_inset',crop_separate_sides=True,crop_left=200)).crop_rect(a,(0,0,200,200))
    assert np.array_equal(a,before)


def test_protect_only_local_region_and_cleanup_band():
    a=reference(); a[7:26,40:45]=(0,255,0,255)
    l,t,r,b=inner_bounds(a); crop=a[t:b,l:r]
    result,count=clean_connected_rule(crop,a,protected=[(42-l,15-t,2)])
    assert count>0 and result[15-t,42-l,3]==255
    assert result[20-t,42-l,3]==0
    narrow,_=clean_connected_rule(crop,a,band_limit=10)
    assert narrow[20-t,42-l,3]==255


def test_tuning_preset_roundtrip_and_ui(tmp_path):
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import SettingsForm
    app=QApplication.instance() or QApplication([])
    cfg=EngineConfig(frame_cut_method='inner_connected',crop_separate_sides=True,crop_top=3,
                     frame_hue_tolerance=5,frame_cleanup_band=20)
    path=tmp_path/'preset.json'; StudioConfig(engine=cfg).save(path)
    assert StudioConfig.load(path).engine==cfg
    form=SettingsForm(); form.display(cfg)
    assert form.inputs['crop_top'].isEnabled() and not form.inputs['inner_border_crop'].isEnabled()
    assert form.values()['crop_top']==3
    form.inputs['crop_separate_sides'].setChecked(False)
    assert not form.inputs['crop_top'].isEnabled()
    form.close()


def test_preview_geometry_and_project_roundtrip(tmp_path):
    from test_single_sticker import setup_project
    from line_sticker_pipeline.single_sticker import preview_sticker
    from line_sticker_pipeline.batch_project import BatchProject
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    from PySide6.QtWidgets import QApplication
    app=QApplication.instance() or QApplication([])
    project,jid=setup_project(tmp_path)
    baseline=preview_sticker(project,jid,1)
    project.update([jid],{'crop_separate_sides':True,'crop_top':2,'crop_right':3},frame=1)
    result=preview_sticker(project,jid,1)
    x,y,w,h=baseline['crop_bounds']
    assert result['crop_bounds']==(x,y+2,w-3,h-2)
    assert project.effective(project.job(jid),2).crop_top==0
    path=tmp_path/'project.json'; project.save(path)
    assert BatchProject.load(path)==project
    before=result['source_frame'].copy()
    dialog=ComparisonDialog(result['rgba'],None,1,crop_preview=result)
    assert len(dialog.crop_overlay)==5 and len(dialog.views)==2
    assert np.array_equal(before,result['source_frame'])
    dialog.close()


def test_protect_picker_uses_sticker_override(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from PySide6.QtWidgets import QApplication,QSpinBox
    from test_single_sticker import setup_project
    import line_sticker_pipeline.batch_ui as ui
    from line_sticker_pipeline.guidance_ui import BackgroundDialog
    app=QApplication.instance() or QApplication([])
    project,jid=setup_project(tmp_path)
    project.update([jid],{'crop_separate_sides':True,'crop_top':2},frame=1)
    dialogs=[]
    class AutoDialog(BackgroundDialog):
        def __init__(self,source,config,parent):
            super().__init__(source,config);dialogs.append(self)
        def exec(self):
            assert self.session.config.crop_top==2 and self.locked_target
            self.session.add(1,20,20,kind='protect',radius=3)
            self.set_busy(False)
            assert not self.frame.isEnabled() and not self.scope.isEnabled()
            return 1
    monkeypatch.setattr(ui,'BackgroundDialog',AutoDialog)
    frame=QSpinBox();frame.setValue(1)
    host=SimpleNamespace(current_id=jid,frame=frame,project=project,
                         mark_dirty=lambda:None,refresh_properties=lambda:None,
                         refresh_tree=lambda:None,update_result_note=lambda:None)
    ui.BatchWindow.pick_background(host)
    assert project.effective(project.job(jid),1).background_guidance[0]['kind']=='protect'
    assert project.effective(project.job(jid),2).background_guidance==[]
    for dialog in dialogs:dialog.close()


def test_batch_export_matches_tuned_preview(tmp_path):
    from PIL import Image
    from test_single_sticker import setup_project
    from line_sticker_pipeline.single_sticker import preview_sticker
    project,jid=setup_project(tmp_path)
    project.update([jid],{'frame_cut_method':'inner_connected','crop_separate_sides':True,
                         'crop_top':2,'crop_left':1,'frame_cleanup_band':20},frame=1)
    job=project.job(jid); original=Path(job.source).read_bytes()
    preview=preview_sticker(project,jid,1)
    out=tmp_path/'export'
    report=StickerEngine(project.effective(job)).process_sheet(job.source,out,
                         frame_configs={1:project.effective(job,1)})
    assert np.array_equal(np.array(Image.open(out/'01.png')),preview['rgba'])
    assert np.array_equal(np.array(Image.open(out/'cut/01.png')),preview['artwork'])
    assert Path(job.source).read_bytes()==original
    assert report['stickers'][0]['frame_cut_method']=='inner_connected'
