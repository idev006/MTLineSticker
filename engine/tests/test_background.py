from dataclasses import asdict
import json
import numpy as np
import pytest
from PIL import Image, ImageDraw
from line_sticker_pipeline.background import sample_rgb, resolve_guidance, validate_guidance
from line_sticker_pipeline.engine import StickerEngine, EngineConfig
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.guidance_service import GuidanceSession


@pytest.mark.parametrize('color',[(255,255,255),(0,0,0),(125,125,125),(70,210,80),
                                  (60,130,220),(230,100,170),(240,220,40)])
def test_all_background_colors_enclosed_foreground_preserved(color):
    rgb=np.full((100,100,3),color,np.uint8)
    # Contrasting enclosing outline protects the interior even if its color equals BG.
    outline=tuple(255-c for c in color)
    rgb[20:80,20:80]=outline
    rgb[30:70,30:70]=color
    engine=StickerEngine(EngineConfig(bg_tolerance=5,bg_softness=1))
    normal=engine.extract_sticker_rgba(rgb[...,::-1].copy())
    assert normal[normal.shape[0]//2,normal.shape[1]//2,3]==255
    guided=engine.extract_sticker_rgba(rgb[...,::-1].copy(),guidance=([list(color)],[(50,50,2)],[]))
    assert guided[guided.shape[0]//2,guided.shape[1]//2,3]==0


def test_protection_restores_source_pixels():
    rgb=np.full((100,100,3),(90,200,130),np.uint8)
    out=StickerEngine().extract_sticker_rgba(rgb[...,::-1].copy(),guidance=([],[],[(50,50,5)]))
    assert np.count_nonzero(out[...,3]==255)>50
    assert np.all(out[out[...,3]==255,:3]==[90,200,130])


def test_patch_median_rejects_single_noisy_pixel():
    rgb=np.full((20,20,3),[80,160,200],np.uint8)
    rgb[10,10]=[0,0,0]
    assert sample_rgb(rgb,10,10)==[80,160,200]
    with pytest.raises(ValueError): sample_rgb(rgb,-1,10)


def mark(scope='frame'):
    return dict(source_sha256='a'*64,frame_order=1,crop_rect=[10,10,100,100],
                x=20,y=20,rgb=[80,160,200],scope=scope,kind='background',radius=2)


def test_scope_and_stale_crop():
    assert resolve_guidance([mark()], 'b'*64,1,[10,10,100,100])==([],[],[])
    colors,seeds,_=resolve_guidance([mark('batch')], 'b'*64,1,[10,10,100,100])
    assert colors and not seeds
    colors,seeds,_=resolve_guidance([mark('sheet')], 'a'*64,2,[120,10,100,100])
    assert colors and not seeds
    with pytest.raises(ValueError,match='crop changed'):
        resolve_guidance([mark()], 'a'*64,1,[11,11,98,98])


def test_v1_migration_v2_roundtrip(tmp_path):
    settings=StudioConfig()
    old=asdict(settings.engine); old.pop('background_guidance')
    path=tmp_path/'preset.json'
    path.write_text(json.dumps(dict(schema_version=1,engine=old,pipeline=asdict(settings.pipeline))))
    loaded=StudioConfig.load(path)
    assert loaded.engine.background_guidance==[]
    loaded.engine.background_guidance=[mark()]
    loaded.save(path)
    assert json.loads(path.read_text())['schema_version']==2
    assert StudioConfig.load(path)==loaded


def test_preview_export_parity_and_session_isolation(tmp_path):
    path=tmp_path/'sheet.png'
    im=Image.new('RGB',(300,280),(80,200,140))
    d=ImageDraw.Draw(im); d.rectangle((10,10,280,260),outline='black',width=4)
    d.rectangle((70,70,200,200),outline='white',width=10)
    im.save(path)
    config=EngineConfig()
    session=GuidanceSession(path,config)
    session.add(1,100,100)
    assert config.background_guidance==[]
    preview=session.preview(1)
    StickerEngine(session.config).process_sheet(path,tmp_path/'export')
    assert np.array_equal(preview,np.asarray(Image.open(tmp_path/'export/01.png')))
    session.undo(); assert not session.config.background_guidance


def test_malformed_guidance_rejected():
    p=mark(); p['rgb']=[-1,200,100]
    with pytest.raises(ValueError): validate_guidance([p])


def test_protection_bypasses_destructive_final_cleanup(monkeypatch):
    import line_sticker_pipeline.engine as module
    p=mark(); p['kind']='protect'
    config=EngineConfig(background_guidance=[p],final_edge_cleanup_radius=4)
    def forbidden(*args): raise AssertionError('cleanup must not overwrite protected artwork')
    monkeypatch.setattr(module,'final_edge_cleanup',forbidden)
    crop=np.full((100,100,3),(100,200,80),np.uint8)
    result=StickerEngine(config).render_frame(crop,'a'*64,1,[10,10,100,100])
    assert result[...,3].max()==255
