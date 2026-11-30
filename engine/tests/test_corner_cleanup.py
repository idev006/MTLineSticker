import numpy as np
from line_sticker_pipeline.corner_cleanup import remove_corner_badges
from line_sticker_pipeline.engine import EngineConfig,StickerEngine


def fixture():
    rgba=np.zeros((300,370,4),np.uint8)
    rgba[70:280,45:350]=(230,200,140,255)
    yy,xx=np.ogrid[:300,:370]
    badge=(xx-24)**2+(yy-24)**2<=22**2
    rgba[badge]=(80,220,100,255)
    return rgba


def test_removes_detached_corner_badge_and_preserves_artwork():
    rgba=fixture(); out,components,pixels=remove_corner_badges(rgba)
    assert components==1 and pixels>1000
    assert out[24,24,3]==0
    assert np.array_equal(out[70:280,45:350],rgba[70:280,45:350])


def test_does_not_remove_large_or_connected_artwork():
    rgba=fixture(); rgba[24:80,24:50]=(230,200,140,255)
    out,components,pixels=remove_corner_badges(rgba)
    assert components==0 and pixels==0 and np.array_equal(out,rgba)


def test_chroma_enclosure_removes_badge_despite_neutral_alpha_bridge():
    rgba=fixture(); rgba[45:75,23:25]=(180,180,180,255)
    out,components,pixels=remove_corner_badges(rgba)
    assert components==1 and pixels>1000 and out[24,24,3]==0
    assert out[100,100,3]==255


def test_engine_option_handles_preserved_alpha_and_keep_bypass():
    rgba=fixture(); bgra=rgba[...,[2,1,0,3]]
    enabled=StickerEngine(EngineConfig(background_mode='auto',remove_printed_frame=False,remove_frame_numbers=True))
    cleaned=enabled.render_frame_artwork(bgra,'a'*64,1,[0,0,370,300])
    assert enabled.background_decision[0]=='preserve'
    assert enabled.corner_components_removed==1
    keep=StickerEngine(EngineConfig(background_mode='keep',remove_printed_frame=False,remove_frame_numbers=True))
    retained=keep.render_frame_artwork(bgra,'a'*64,1,[0,0,370,300])
    assert keep.corner_components_removed==0 and retained.shape[0]>cleaned.shape[0]
