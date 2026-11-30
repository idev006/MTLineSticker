import numpy as np
import pytest
from line_sticker_pipeline.edge_clean import clean_white_edge

@pytest.mark.parametrize('bg',[(80,170,70),(170,70,160),(40,80,160)])
def test_white_outline_mixture(bg):
    rgb=np.zeros((12,12,3),dtype=np.uint8); alpha=np.zeros((12,12),dtype=np.uint8)
    rgb[3:9,3:9]=255; alpha[3:9,3:9]=255
    mixed=np.rint(np.array(bg)*.5+127.5).astype(np.uint8)
    rgb[2,3:9]=mixed; alpha[2,3:9]=255
    protected=np.zeros((12,12),bool); protected[2,3]=True
    out,a=clean_white_edge(rgb,alpha,[bg],protected,100,2)
    assert np.all(out[2,4:9]==255)
    assert np.all((a[2,4:9]>=126)&(a[2,4:9]<=129))
    assert np.array_equal(out[3:9,3:9],rgb[3:9,3:9])
    assert np.array_equal(a[3:9,3:9],alpha[3:9,3:9])
    assert np.array_equal(out[2,3],rgb[2,3]) and a[2,3]==255
    off,oa=clean_white_edge(rgb,alpha,[bg],protected,0,2)
    assert np.array_equal(off,rgb) and np.array_equal(oa,alpha)

def test_unrelated_art_and_invalid_settings():
    rgb=np.full((10,10,3),(30,50,170),np.uint8); a=np.full((10,10),255,np.uint8)
    protected=np.zeros((10,10),bool)
    out,alpha=clean_white_edge(rgb,a,[(80,170,70)],protected,100,2)
    assert np.array_equal(out,rgb) and np.array_equal(alpha,a)
    with pytest.raises(ValueError): clean_white_edge(rgb,a,[],protected,101,2)
