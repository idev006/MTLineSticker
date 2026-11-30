import numpy as np
import pytest
from line_sticker_pipeline.frame_geometry import inner_bounds
from line_sticker_pipeline.engine import EngineConfig,StickerEngine
from line_sticker_pipeline.config import StudioConfig


def reference():
    a=np.zeros((200,200,4),np.uint8)
    a[:8]=(0,255,0,255); a[-8:]=(0,255,0,255)
    a[:,:8]=(0,255,0,255); a[:,-8:]=(0,255,0,255)
    # Matching-color lettering adjacent to the rule, over white backing.
    a[12:45,80:150]=(255,255,255,255)
    a[14:36,95:102]=(0,255,0,255)
    return a


@pytest.mark.parametrize('clearance',[1,2,3])
def test_inner_edge_preserves_matching_text(clearance):
    a=reference(); before=a.copy()
    assert inner_bounds(a,clearance)==(8+clearance,8+clearance,192-clearance,192-clearance)
    e=StickerEngine(EngineConfig(frame_cut_method='inner_edge',frame_clearance=clearance,background_mode='auto'))
    x,y,w,h=e.crop_rect(a,(0,0,200,200)); crop=a[y:y+h,x:x+w]
    assert np.array_equal(crop[14-y:36-y,95-x:102-x],a[14:36,95:102])
    assert np.array_equal(a,before)
    e.render_frame_artwork(crop,'a'*64,1,[x,y,w,h],a)
    assert e.frame_pixels_removed==0 and e.detached_frame_pixels_removed==0


def test_ambiguous_frame_rejected():
    with pytest.raises(ValueError,match='confidently'):
        inner_bounds(np.zeros((200,200,4),np.uint8))


def test_method_preset_and_native_controls(tmp_path):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import SettingsForm
    app=QApplication.instance() or QApplication([])
    config=EngineConfig(frame_cut_method='inner_edge',frame_clearance=3)
    path=tmp_path/'preset.json'; StudioConfig(engine=config).save(path)
    assert StudioConfig.load(path).engine==config
    form=SettingsForm(); form.display(config)
    assert form.inputs['frame_clearance'].isEnabled()
    assert not form.inputs['remove_printed_frame'].isEnabled()
    control=form.inputs['frame_cut_method']; control.setCurrentIndex(control.findData('fixed_inset'))
    assert form.inputs['inner_border_crop'].isEnabled()
    assert not form.inputs['frame_clearance'].isEnabled()
    form.close()


@pytest.mark.parametrize('method',['inner_edge','inner_connected','fixed_inset','legacy_color'])
def test_methods_validated(method):
    StickerEngine(EngineConfig(frame_cut_method=method))


def test_connected_rule_preserves_isolated_matching_letter():
    from line_sticker_pipeline.frame_geometry import clean_connected_rule
    a=reference()
    # Frame-connected irregular spur beside, but not touching, lettering.
    a[7:22,40:45]=(0,255,0,255)
    # Disconnected thin straight rule, still part of the perimeter geometry.
    a[10,10:190]=(0,255,0,20)
    left,top,right,bottom=inner_bounds(a,1)
    crop=a[top:bottom,left:right].copy()
    result,count=clean_connected_rule(crop,a,1)
    assert count>0
    assert not result[12-top:22-top,40-left:45-left,3].any()
    assert not result[10-top,:,3].any()
    assert np.array_equal(result[14-top:36-top,95-left:102-left],a[14:36,95:102])
    protected,n=clean_connected_rule(crop,a,1,True)
    assert n==0 and np.array_equal(protected,crop)


@pytest.mark.parametrize('config',[EngineConfig(frame_cut_method='bad'),EngineConfig(frame_clearance=0),EngineConfig(frame_clearance=4)])
def test_invalid_frame_options(config):
    with pytest.raises(ValueError): StickerEngine(config)


def test_cli_frame_choice():
    from line_sticker_pipeline.cli import build_parser,settings_from_args
    args=build_parser().parse_args(['input','output','--frame-cut-method','inner_connected','--frame-clearance','3'])
    result=settings_from_args(args)
    assert result.engine.frame_cut_method=='inner_connected'
    assert result.engine.frame_clearance==3


def test_old_preset_migrates_without_changing_method(tmp_path):
    import json
    path=tmp_path/'old.json'; StudioConfig().save(path)
    payload=json.loads(path.read_text(encoding='utf-8'))
    del payload['engine']['frame_cut_method']; del payload['engine']['frame_clearance']
    path.write_text(json.dumps(payload),encoding='utf-8')
    assert StudioConfig.load(path).engine.frame_cut_method=='legacy_color'
