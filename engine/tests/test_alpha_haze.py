from dataclasses import replace
import json
import numpy as np
import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.alpha_haze import clean_alpha_haze, haze_candidates
from line_sticker_pipeline.engine import EngineConfig, StickerEngine, sha256_file
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.single_sticker import preview_sticker
from line_sticker_pipeline.parallel import ParallelBatchRunner


def hazy_image():
    image=np.full((80,100,4),(210,220,230,24),np.uint8)
    image[20:60,30:70]=(255,255,255,255)
    image[30:50,40:60]=(20,40,80,255)
    image[18:20,30:70]=(255,255,255,32)
    return image


def test_exterior_only_guard_rgb_source_and_idempotence():
    image=hazy_image(); before=image.copy()
    clean,report=clean_alpha_haze(image,enabled=True)
    assert report['removed_pixels']>0 and clean[0,0,3]==0
    assert np.array_equal(image,before)
    assert np.array_equal(clean[:,:,:3],image[:,:,:3])
    assert np.array_equal(clean[18:62,28:72],image[18:62,28:72])
    assert np.array_equal(clean_alpha_haze(clean,enabled=True)[0],clean)
    assert report['remaining_low_alpha_pixels']>0


def test_protect_and_enclosed_haze_remain():
    image=hazy_image(); image[35:45,45:55,3]=20
    clean,report=clean_alpha_haze(image,protected=[(10,10,4)],enabled=True)
    assert np.array_equal(clean[10,10],image[10,10])
    assert clean[10,20,3]==0
    assert np.array_equal(clean[35:45,45:55],image[35:45,45:55])


def test_diagonal_only_path_does_not_leak():
    image=np.full((80,80,4),255,np.uint8)
    # With guard=1 these 3x3 corridors leave only diagonal-touching centres.
    for k in range(0,14):
        image[max(0,k-1):k+2,max(0,k-1):k+2,3]=20
    mask,_=haze_candidates(image,guard=1)
    assert mask[0,0] and not mask[10,10]


@pytest.mark.parametrize('alpha',[0,20,200,255])
def test_uniform_and_no_core_are_noops(alpha):
    image=np.full((80,80,4),(20,30,40,alpha),np.uint8)
    clean,report=clean_alpha_haze(image,enabled=True)
    assert np.array_equal(clean,image) and report['removed_pixels']==0
    if alpha==20: assert report['status']=='insufficient_foreground'


def test_rgb_and_high_alpha_barrier():
    rgb=hazy_image()[:,:,:3]
    assert np.array_equal(clean_alpha_haze(rgb,enabled=True)[0],rgb)
    image=hazy_image();image[0,:,3]=200;image[-1,:,3]=200;image[:,0,3]=200;image[:,-1,3]=200
    assert np.array_equal(clean_alpha_haze(image,enabled=True)[0],image)


def test_disabled_and_other_modes_exact_engine_parity():
    image=hazy_image()
    for mode in ('keep','remove','auto'):
        cfg=EngineConfig(background_mode=mode,frame_cut_method='inner_edge')
        old=StickerEngine(cfg).render_frame_artwork(image,'a'*64,1,[0,0,100,80])
        off=StickerEngine(replace(cfg,alpha_haze_cleanup=False)).render_frame_artwork(image,'a'*64,1,[0,0,100,80])
        assert np.array_equal(old,off)
        if mode!='auto':
            on=StickerEngine(replace(cfg,alpha_haze_cleanup=True))
            assert np.array_equal(on.render_frame_artwork(image,'a'*64,1,[0,0,100,80]),old)
            assert on.haze_report['status']=='bypassed_'+mode


@pytest.mark.parametrize('field,value',[('alpha_haze_cleanup',1),('alpha_haze_threshold',0),
    ('alpha_haze_threshold',97),('alpha_haze_guard',0),('alpha_haze_guard',13),('alpha_haze_guard',True)])
def test_invalid_options_rejected(field,value):
    config=replace(EngineConfig(),**{field:value})
    with pytest.raises(ValueError): StickerEngine(config)
    with pytest.raises(ValueError): StudioConfig(engine=config).validate()


def test_preset_migration(tmp_path):
    path=tmp_path/'preset.json'; cfg=EngineConfig(alpha_haze_cleanup=True,alpha_haze_threshold=64,alpha_haze_guard=3)
    StudioConfig(engine=cfg).save(path)
    assert StudioConfig.load(path).engine==cfg
    data=json.loads(path.read_text())
    for key in ('alpha_haze_cleanup','alpha_haze_threshold','alpha_haze_guard'):del data['engine'][key]
    path.write_text(json.dumps(data))
    restored=StudioConfig.load(path).engine
    assert not restored.alpha_haze_cleanup and restored.alpha_haze_threshold==48 and restored.alpha_haze_guard==2


def make_hazy_sheet(path):
    im=Image.new('RGBA',(640,310),(230,230,230,24));d=ImageDraw.Draw(im)
    for x in (10,330):
        d.rectangle((x,10,x+299,299),outline=(0,0,0,255),width=5)
        d.ellipse((x+65,65,x+235,245),fill='white')
        d.ellipse((x+85,85,x+215,225),fill=(100,60,30,255))
    im.save(path)


def test_scope_preview_protect_and_parallel_export(tmp_path):
    sources=tmp_path/'sources';sources.mkdir();paths=[sources/'a.png',sources/'b.png']
    for path in paths:make_hazy_sheet(path)
    hashes=[sha256_file(p) for p in paths]
    project=BatchProject();project.add_files(paths);job=project.jobs[0]
    original=preview_sticker(project,job.id,1)
    assert original['haze_report']['candidate_pixels']>0 and original['haze_report']['removed_pixels']==0
    project.update([job.id],{'alpha_haze_cleanup':True})
    project.update([job.id],{'alpha_haze_guard':4},frame=1)
    assert not project.effective(project.jobs[1]).alpha_haze_cleanup
    assert project.effective(job,2).alpha_haze_guard==2
    clean=preview_sticker(project,job.id,1)
    assert clean['haze_report']['removed_pixels']>0
    from line_sticker_pipeline.engine import read_color_image
    config=project.effective(job,1);image=read_color_image(paths[0]);eng=StickerEngine(config)
    rect=eng.crop_rect(image,eng.detect_frames(image)[0]);x,y,w,h=rect
    mark={'source_sha256':job.source_hash,'frame_order':1,'crop_rect':list(rect),
          'x':x+10,'y':y+10,'rgb':[230,230,230],'scope':'frame','kind':'protect','radius':4}
    project.update([job.id],{'background_guidance':[mark]},frame=1)
    protected=preview_sticker(project,job.id,1)
    assert np.array_equal(protected['aligned_result'][10,10],protected['aligned_source'][10,10])
    assert protected['aligned_result'][10,25,3]==0
    project.save(tmp_path/'project.json');assert BatchProject.load(tmp_path/'project.json')==project
    cfg=EngineConfig(background_mode='auto',frame_cut_method='inner_edge',alpha_haze_cleanup=True)
    serial=ParallelBatchRunner(cfg,workers=1).run(paths,tmp_path/'serial')
    parallel=ParallelBatchRunner(cfg,workers=2).run(paths,tmp_path/'parallel')
    for left,right in zip(serial,parallel):
        assert left['frames_detected']==right['frames_detected']==2
        for a,b in zip(left['stickers'],right['stickers']):
            assert a['sha256']==b['sha256'] and a['cut_sha256']==b['cut_sha256']
            assert a['haze_report']==b['haze_report'] and a['haze_report']['removed_pixels']>0
    # Exact preview/export pair parity with the same effective configuration.
    project.update([job.id],{'alpha_haze_guard':2,'background_guidance':[]},frame=1)
    preview=preview_sticker(project,job.id,1)
    report=serial[0];base=tmp_path/'serial'
    from line_sticker_pipeline.paths import PathManager
    directory=PathManager.sheet_work_dir(base,paths[0])
    assert np.array_equal(np.array(Image.open(directory/'01.png')),preview['rgba'])
    assert np.array_equal(np.array(Image.open(directory/'cut'/'01.png')),preview['artwork'])
    assert [sha256_file(p) for p in paths]==hashes
