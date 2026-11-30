import numpy as np
import pytest
from PIL import Image,ImageDraw
from line_sticker_pipeline.frame_detection import detect_ink_frames,_projection_grid_frames


@pytest.mark.parametrize('color',[(0,0,0),(170,220,150),(230,150,180),(130,190,230)])
@pytest.mark.parametrize('transparent',[False,True])
def test_colored_rounded_frames(color,transparent):
    im=Image.new('RGBA',(960,650),(0,0,0,0) if transparent else (255,255,255,255))
    d=ImageDraw.Draw(im)
    expected=[]
    for y in (12,330):
        for x in (12,330,648):
            d.rounded_rectangle((x,y,x+290,y+290),radius=18,outline=color+(255,),width=4)
            d.ellipse((x+35,y+30,x+250,y+260),fill=(40,50,60,255))
            expected.append((x,y,291,291))
    rgba=np.array(im); bgra=rgba[...,[2,1,0,3]]
    assert detect_ink_frames(bgra)==expected


def test_foreground_blob_and_hidden_ink_are_not_frames():
    im=Image.new('RGBA',(640,340),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse((20,20,300,300),fill=(10,20,30,255))
    # Hidden RGB rectangle must not become visible line evidence.
    d.rectangle((330,20,610,300),outline=(0,0,0,0),width=4)
    assert detect_ink_frames(np.array(im)[...,[2,1,0,3]])==[]


def test_dense_small_frames_in_reading_order():
    im=Image.new('RGBA',(993,1584))
    d=ImageDraw.Draw(im)
    expected=[]
    for row in range(8):
        for col in range(5):
            x,y=20+col*192,16+row*192
            d.rectangle((x,y,x+173,y+173),outline=(40,40,40,255),width=2)
            d.ellipse((x+20,y+20,x+150,y+155),fill=(50,60,70,255))
            expected.append((x,y,174,174))
    assert detect_ink_frames(np.array(im)[...,[2,1,0,3]])==expected


def test_tight_grid_fallback_when_artwork_merges_frame_contours():
    im=Image.new('RGBA',(500,800),(0,0,0,0)); d=ImageDraw.Draw(im)
    expected=[]
    for row in range(8):
        for col in range(5):
            x,y=2+col*100,2+row*100
            d.rectangle((x,y,x+94,y+94),outline=(0,0,0,255),width=3)
            # Touch two sides so contour holes are not a reliable frame source.
            d.rectangle((x,y+20,x+65,y+70),fill=(20,30,40,255))
            d.rectangle((x+30,y+40,x+94,y+80),fill=(20,30,40,255))
            expected.append((x,y,95,95))
    assert detect_ink_frames(np.array(im)[...,[2,1,0,3]])==expected


def test_projection_fallback_rejects_irregular_artwork_lines():
    im=Image.new('RGBA',(500,500),(0,0,0,0)); d=ImageDraw.Draw(im)
    for x in (20,110,260,430): d.line((x,0,x,499),fill=(0,0,0,255),width=3)
    for y in (30,170,240,470): d.line((0,y,499,y),fill=(0,0,0,255),width=3)
    rgba=np.array(im); dark=(rgba[...,0]<=85)&(rgba[...,3]>32)
    assert _projection_grid_frames(dark,50,50)==[]


@pytest.mark.parametrize('name',['1.png','2.png','3.png','4.png'])
def test_private_colored_sheet_regression(name):
    import os
    from pathlib import Path
    from line_sticker_pipeline.engine import read_color_image
    root=os.environ.get('MT_STICKER_FRAME_FIXTURES')
    if not root: pytest.skip('Set MT_STICKER_FRAME_FIXTURES to the private four-sheet fixture directory')
    rects=detect_ink_frames(read_color_image(Path(root)/name))
    assert len(rects)==10
    assert all(370<=w<=410 and 370<=h<=400 for x,y,w,h in rects)
    assert max(r[1] for r in rects[:5])<min(r[1] for r in rects[5:])
    assert all(row==sorted(row,key=lambda r:r[0]) for row in (rects[:5],rects[5:]))
