import numpy as np
from PIL import Image,ImageDraw
from line_sticker_pipeline.engine import EngineConfig,StickerEngine,read_color_image,trim_transparent_rgba
from line_sticker_pipeline.background_mode import decide_background,preserved_rgba

def test_preserve_alpha_and_white_diecut(tmp_path):
    image=np.zeros((240,240,4),np.uint8)
    image[30:210,30:210]=[255,255,255,255]
    image[60:180,60:180]=[30,60,100,255]
    image[29,30:210]=[255,255,255,128]
    p=tmp_path/'alpha.png'; Image.fromarray(image).save(p)
    source=read_color_image(p); assert source.shape[2]==4
    e=StickerEngine(EngineConfig(background_mode='auto',clean_edge_strength=100))
    actual=e.render_frame(source,'a'*64,1,[0,0,240,240])
    expected=e.fit_to_canvas(trim_transparent_rgba(preserved_rgba(source)),370,320,e.config.fit_margin)
    assert np.array_equal(actual,expected) and e.background_decision[0]=='preserve'

def test_colored_background_white_outline():
    source=np.full((240,240,3),(30,200,60),np.uint8)
    source[40:200,40:200]=255; source[70:170,70:170]=[20,40,100]
    e=StickerEngine(EngineConfig(background_mode='auto'))
    result=e.render_frame(source,'a'*64,1,[0,0,240,240])
    assert e.background_decision[0]=='remove'
    assert ((result[...,:3]==255).all(axis=2)&(result[...,3]==255)).sum()>100
    assert (result[...,3]==0).sum()>100
    keep=StickerEngine(EngineConfig(background_mode='keep',clean_edge_strength=100))
    out=keep.render_frame(source,'a'*64,1,[0,0,240,240])
    assert ((out[...,:3]==[60,200,30]).all(axis=2)&(out[...,3]==255)).any()

def test_uncertain_preserved_and_alpha_frame_detection(tmp_path):
    assert decide_background(np.full((240,240,3),255,np.uint8),'auto')[0]=='review'
    im=Image.new('RGBA',(620,300)); d=ImageDraw.Draw(im)
    for x in (10,320):
        d.rectangle((x,10,x+280,280),outline='black',width=4)
        d.ellipse((x+50,60,x+220,230),fill='white')
    p=tmp_path/'sheet.png'; im.save(p)
    e=StickerEngine(EngineConfig(background_mode='auto'))
    report=e.process_sheet(p,tmp_path/'out')
    assert report['frames_detected']==2
    assert all(r['background_decision'][0]=='preserve' for r in report['stickers'])

def test_modes_persist_with_independent_overrides_and_legacy(tmp_path):
    import json
    from line_sticker_pipeline.config import StudioConfig
    from line_sticker_pipeline.batch_project import BatchProject,SheetJob
    p=BatchProject(); p.jobs=[SheetJob('a.png','a'*64),SheetJob('b.png','b'*64)]
    p.update([p.jobs[0].id],{'background_mode':'keep'})
    p.update([p.jobs[0].id],{'background_mode':'remove'},frame=1)
    assert p.effective(p.jobs[0]).background_mode=='keep'
    assert p.effective(p.jobs[0],1).background_mode=='remove'
    assert p.effective(p.jobs[1]).background_mode=='auto'
    path=tmp_path/'preset.json'
    for mode in ('auto','remove','keep'):
        StudioConfig(engine=EngineConfig(background_mode=mode)).save(path)
        assert StudioConfig.load(path).engine.background_mode==mode
    payload=json.loads(path.read_text()); del payload['engine']['background_mode']
    path.write_text(json.dumps(payload))
    assert StudioConfig.load(path).engine.background_mode=='remove'

def test_mode_controls():
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import SettingsForm
    app=QApplication.instance() or QApplication([])
    form=SettingsForm(); form.display(EngineConfig(background_mode='keep'))
    assert not form.inputs['bg_tolerance'].isEnabled()
    assert not form.inputs['remove_frame_numbers'].isEnabled()
    assert form.inputs['fit_margin'].isEnabled()
    form.inputs['background_mode'].setCurrentIndex(1)
    assert form.values()['background_mode']=='remove'
    assert form.inputs['bg_tolerance'].isEnabled()
    form.close()
