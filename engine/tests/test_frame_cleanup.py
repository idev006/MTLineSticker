import numpy as np
from PIL import Image,ImageDraw
from line_sticker_pipeline.frame_cleanup import clean_printed_frame,clean_detached_frame_fragments
from line_sticker_pipeline.engine import EngineConfig,StickerEngine


def fixture():
    im=Image.new('RGBA',(380,380))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,378,378),radius=25,outline=(0,255,0,255),width=12)
    d.rectangle((40,40,340,340),fill=(255,255,255,255))
    d.rectangle((130,130,250,250),fill=(0,255,0,255))
    return np.array(im)[...,[2,1,0,3]]


def test_rule_cleanup_preserves_white_interior_and_protection():
    ref=fixture(); crop=ref[8:-8,8:-8].copy()
    out,count=clean_printed_frame(crop,ref)
    assert count>500
    assert out[0,100,3]==0
    assert np.array_equal(out[40:300,40:300],crop[40:300,40:300])
    protected,_=clean_printed_frame(crop,ref,[(100,0,3)])
    assert protected[0,100,3]==crop[0,100,3]==255
    assert np.array_equal(ref,fixture())


def test_uniform_background_is_not_a_frame():
    for mode in ('auto','remove','keep'):
        crop=np.full((380,380,4),(0,255,0,255),np.uint8)
        out,count=clean_printed_frame(crop,crop)
        assert count==0 and np.array_equal(out,crop)


def test_disable_and_all_background_modes():
    ref=fixture(); crop=ref[8:-8,8:-8]
    for mode in ('auto','keep','remove'):
        engine=StickerEngine(EngineConfig(background_mode=mode,remove_printed_frame=True))
        engine.render_frame(crop,'a'*64,1,[8,8,364,364],ref)
        assert engine.frame_pixels_removed>500
    disabled=StickerEngine(EngineConfig(background_mode='auto',remove_printed_frame=False))
    disabled.render_frame(crop,'a'*64,1,[8,8,364,364],ref)
    assert disabled.frame_pixels_removed==0


def test_edge_artwork_similar_rgb_distance_different_hue_is_preserved():
    ref=fixture()
    # Pale green frame used to classify tan skin and blue paper by RGB distance.
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0),:3]=[90,220,90]
    ref[-30:,140:180]=[100,160,200,255]
    ref[:30,190:210]=[40,60,70,255]
    ref[-30:,220:250]=[200,180,140,255]
    crop=ref[8:-8,8:-8].copy()
    out,_=clean_printed_frame(crop,ref)
    assert np.array_equal(out[-20:,132:172],crop[-20:,132:172])
    assert np.array_equal(out[:20,182:202],crop[:20,182:202])
    assert np.array_equal(out[-20:,212:242],crop[-20:,212:242])


def test_cleanup_option_preset_and_ui(tmp_path):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import SettingsForm
    from line_sticker_pipeline.config import StudioConfig
    app=QApplication.instance() or QApplication([])
    form=SettingsForm(); config=EngineConfig(background_mode='keep',remove_printed_frame=False)
    form.display(config)
    checkbox=form.inputs['remove_printed_frame']
    assert checkbox.isEnabled() and not checkbox.isChecked()
    checkbox.click(); assert form.values()['remove_printed_frame'] is True
    path=tmp_path/'settings.json'; StudioConfig(engine=config).save(path)
    assert StudioConfig.load(path).engine.remove_printed_frame is False
    form.close()


def test_pale_frame_is_preserved_as_ambiguous():
    ref=fixture()
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0),:3]=[180,240,175]
    crop=ref[8:-8,8:-8].copy()
    out,count=clean_printed_frame(crop,ref)
    assert count==0 and np.array_equal(out,crop)


def test_pale_frame_evidence_removes_only_detached_perimeter_fragments():
    ref=fixture()
    pale_bgra=np.array([175,240,180,255],np.uint8)
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0)]=pale_bgra
    rgba=np.zeros((220,220,4),np.uint8)
    rgba[25:210,25:200]=(245,245,245,255)
    rgba[80:150,70:160]=(30,80,160,255)
    pale_rgba=pale_bgra[[2,1,0,3]]
    rgba[0:6,212:220]=pale_rgba
    rgba[212:220,0:7]=pale_rgba
    # Same frame-like color connected to main artwork must remain untouched.
    rgba[100:108,25:35]=pale_rgba
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components==2 and pixels==104
    assert not out[:6,212:,3].any() and not out[212:,:7,3].any()
    assert np.array_equal(out[100:108,25:35],rgba[100:108,25:35])


def test_frame_color_fragment_connected_by_neutral_pixels_is_safe():
    ref=fixture(); pale_bgra=np.array([175,240,180,255],np.uint8)
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0)]=pale_bgra
    rgba=np.zeros((220,220,4),np.uint8); rgba[25:210,25:200]=(245,245,245,255)
    pale_rgba=pale_bgra[[2,1,0,3]]
    rgba[0:5,100:160]=pale_rgba
    rgba[5:25,125:128]=(180,180,180,255)  # alpha bridge to main
    rgba[80:160,0:32]=pale_rgba            # frame-like artwork entering interior
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components>=1 and pixels>=300
    assert not out[:5,100:160,3].any()
    assert np.array_equal(out[80:160,0:32],rgba[80:160,0:32])
    assert np.array_equal(out[30:200,40:190],rgba[30:200,40:190])


def test_sparse_perimeter_rule_is_removed_without_touching_interior():
    ref=fixture(); pale_bgra=np.array([175,240,180,255],np.uint8)
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0)]=pale_bgra
    rgba=np.zeros((220,220,4),np.uint8); rgba[30:200,30:190]=(245,245,245,255)
    pale_rgba=pale_bgra[[2,1,0,3]]
    rgba[:1,:]=pale_rgba; rgba[-1:,:]=pale_rgba; rgba[:,:1]=pale_rgba; rgba[:,-1:]=pale_rgba
    rgba[1:30,100:102]=(180,180,180,255)
    before=rgba[30:200,30:190].copy()
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components>=1 and pixels>700
    assert not out[:1].any() and not out[-1:].any()
    assert np.array_equal(out[30:200,30:190],before)


def test_faint_frame_color_remnant_is_removed_without_global_alpha_erosion():
    ref=fixture(); pale_bgra=np.array([175,240,180,255],np.uint8)
    ref[(ref[...,1]==255)&(ref[...,0]==0)&(ref[...,2]==0)]=pale_bgra
    rgba=np.zeros((220,220,4),np.uint8)
    rgba[35:185,35:185]=(210,180,150,255)
    pale_rgba=pale_bgra[[2,1,0,3]]
    rgba[5:26,219]=pale_rgba; rgba[5:26,219,3]=4
    rgba[34,60]=(210,180,150,4)  # legitimate faint artwork, away from perimeter
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components>=1 and pixels>=21
    assert not out[5:26,219,3].any()
    assert out[34,60,3]==4
    assert np.all(out[35:185,35:185,3]==255)


def test_disconnected_low_alpha_islands_are_removed_but_main_edge_is_preserved():
    ref=fixture()
    rgba=np.zeros((220,220,4),np.uint8)
    rgba[30:190,30:190]=(210,180,150,255)
    rgba[29,80:100]=(210,180,150,12)  # connected antialias remains part of main
    rgba[5:15,100:110]=(30,220,40,16)  # detached matte residue
    rgba[195:200,100:105]=(30,220,40,17)  # meaningful opacity is retained
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components>=1 and pixels>=100
    assert not out[5:15,100:110,3].any()
    assert np.all(out[29,80:100,3]==12)
    assert np.all(out[195:200,100:105,3]==17)


def test_remote_faint_residue_connected_by_alpha_thread_is_removed():
    ref=fixture()
    rgba=np.zeros((220,220,4),np.uint8)
    rgba[60:160,60:160]=(210,180,150,255)
    rgba[57:60,90:130]=(210,180,150,12)  # normal three-pixel antialias
    rgba[30:57,109]=(30,220,40,4)        # faint thread to remote residue
    rgba[20:30,105:115]=(30,220,40,12)
    out,components,pixels=clean_detached_frame_fragments(rgba,ref)
    assert components>=1 and pixels>=100
    assert np.all(out[57:60,90:130,3]==12)
    assert not out[20:50,105:115,3].any()
    assert np.all(out[60:160,60:160,3]==255)
