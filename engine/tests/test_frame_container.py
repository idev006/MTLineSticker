"""Regression for an outer contour suppressing two real neighboring cells."""
import numpy as np
import pytest
from PIL import Image,ImageDraw
import line_sticker_pipeline.frame_detection as detection


def bridged_sheet():
    image=Image.new('RGBA',(1066,369),(0,0,0,0)); draw=ImageDraw.Draw(image)
    # The right column has a shared outer boundary in addition to individual
    # cell rules. No private artwork or input-specific filename is embedded.
    draw.rectangle((854,2,1063,366),outline=(0,0,0,255),width=2)
    for y in (6,189):
        for x in (6,217,430,644,857):
            draw.rectangle((x,y,x+202,y+173),outline=(0,0,0,255),width=2)
            draw.ellipse((x+35,y+30,x+165,y+153),fill=(60,100,160,255))
    # An unrelated compact vertical artwork run makes global projection
    # unsuitable; local four-side evidence must recover the partition.
    draw.rectangle((145,20,148,170),fill=(0,0,0,255))
    draw.rectangle((145,205,148,352),fill=(0,0,0,255))
    return np.array(image)[...,[2,1,0,3]]


def test_container_reproduces_old_nine_and_recovers_ten(monkeypatch):
    image=bridged_sheet(); before=image.copy()
    original=detection._is_grid_container
    monkeypatch.setattr(detection,'_is_grid_container',lambda *args:False)
    old=detection.detect_ink_frames(image)
    monkeypatch.setattr(detection,'_is_grid_container',original)
    new=detection.detect_ink_frames(image)
    assert len(old)==9
    assert len(new)==10
    assert all(160<=h<=180 for x,y,w,h in new)
    assert max(r[1] for r in new[:5])<min(r[1] for r in new[5:])
    assert np.array_equal(image,before)


def test_only_corroborated_regular_partition_replaces_container():
    parent=(300,0,210,380)
    children=[(305,5,200,175),(305,200,200,175)]
    peers=[(0,5,200,175),(0,200,200,175)]
    assert detection._is_grid_container(parent,[parent,*children,*peers])
    assert not detection._is_grid_container(parent,[parent,*children])
    assert not detection._is_grid_container(parent,[parent,children[0],*peers])
    assert not detection._is_grid_container(parent,[parent,*children,peers[0]])
    # Nested decoration is smaller than external frame peers.
    small=[(305,5,90,175),(305,200,90,175)]
    assert not detection._is_grid_container(parent,[parent,*small,*peers])
    # Corresponding horizontal groups use independent column evidence.
    transpose=lambda r:(r[1],r[0],r[3],r[2])
    assert detection._is_grid_container(transpose(parent),list(map(transpose,[parent,*children,*peers])))


def test_overlapping_or_irregular_children_are_not_partition():
    parent=(300,0,210,380)
    children=[(305,5,200,220),(305,150,200,225)]
    peers=[(0,5,200,220),(0,150,200,225)]
    assert not detection._is_grid_container(parent,[parent,*children,*peers])
    children=[(305,5,200,80),(305,200,200,175)]
    peers=[(0,5,200,80),(0,200,200,175)]
    assert not detection._is_grid_container(parent,[parent,*children,*peers])


def test_private_biiigbee_sources_when_supplied():
    import os
    from pathlib import Path
    from line_sticker_pipeline.engine import read_color_image,StickerEngine,EngineConfig
    folder=os.environ.get('MT_BIIIGBEE03_FIXTURES')
    if not folder: pytest.skip('Set MT_BIIIGBEE03_FIXTURES to the private source directory')
    files=sorted(Path(folder).glob('*.png')); assert len(files)==4
    for path in files:
        image=read_color_image(path); engine=StickerEngine(EngineConfig(frame_cut_method='inner_edge'))
        frames=engine.detect_frames(image)
        assert len(frames)==10
        assert all(.9<w/h<1.3 for x,y,w,h in frames)
        assert max(r[1] for r in frames[:5])<min(r[1] for r in frames[5:])
        assert all(engine.crop_rect(image,r)[2]>0 for r in frames)
