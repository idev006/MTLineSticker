"""Pixel parity: optimized frame cleanup must match the frozen e80da01 oracle."""
import numpy as np
import pytest

import frame_cleanup_reference as reference
from line_sticker_pipeline import frame_cleanup as current


def _framed_crop(seed, h, w, frame_bgr, alpha=False):
    rng=np.random.default_rng(seed)
    crop=np.full((h,w,3),(235,240,238),np.uint8)
    # Interior artwork with texture that sometimes shares the frame hue.
    y0,y1,x0,x1=h//4,3*h//4,w//4,3*w//4
    crop[y0:y1,x0:x1]=rng.integers(0,255,(y1-y0,x1-x0,3),dtype=np.uint8)
    t=int(rng.integers(2,6)); inset=int(rng.integers(0,4))
    for side in range(4):
        if rng.random()<.1: continue  # occasionally broken rule
        if side==0: crop[inset:inset+t,:]=frame_bgr
        if side==1: crop[h-inset-t:h-inset,:]=frame_bgr
        if side==2: crop[:,inset:inset+t]=frame_bgr
        if side==3: crop[:,w-inset-t:w-inset]=frame_bgr
    # Gaps, antialias noise and detached specks near the edges.
    noise=rng.random((h,w))<.03
    crop[noise]=rng.integers(0,255,(int(noise.sum()),3),dtype=np.uint8)
    for _ in range(int(rng.integers(3,12))):
        sy=int(rng.choice([0,int(rng.integers(0,h-4)),h-4])); sx=int(rng.integers(0,w-4))
        crop[sy:sy+3,sx:sx+3]=frame_bgr
    if not alpha:
        return crop
    a=np.full((h,w),255,np.uint8)
    a[rng.random((h,w))<.15]=rng.integers(0,40,dtype=np.uint8)
    a[:2,:]=rng.integers(0,12,(2,w),dtype=np.uint8)
    return np.dstack([crop,a])


CASES=[(seed,h,w,color,alpha) for seed,(h,w,color,alpha) in enumerate([
    (120,140,(60,200,90),False),(97,151,(200,80,220),True),(300,260,(230,160,40),False),
    (64,64,(40,40,230),True),(181,95,(90,230,230),False),(220,330,(60,200,90),True),
    (150,150,(128,128,128),False),(48,200,(20,240,20),True)])]


@pytest.mark.parametrize('seed,h,w,color,alpha',CASES)
def test_printed_and_detached_cleanup_match_reference(seed,h,w,color,alpha):
    crop=_framed_crop(seed,h,w,color,alpha)
    ref_crop=_framed_crop(seed+100,h,w,color,False)
    protected=[(w//2,h//2,6),(2,2,3)] if seed%2 else []
    measured=current.measured_frame_colors(ref_crop)
    expected=reference.measured_frame_colors(ref_crop)
    assert len(measured)==len(expected)
    assert all(np.array_equal(a,b) for a,b in zip(measured,expected))
    for frame_colors in (None,measured):
        got,got_count=current.clean_printed_frame(crop,ref_crop,protected,frame_colors)
        want,want_count=reference.clean_printed_frame(crop,ref_crop,protected)
        assert got_count==want_count and np.array_equal(got,want)
        got_d=current.clean_detached_frame_fragments(got,ref_crop,frame_colors)
        want_d=reference.clean_detached_frame_fragments(want,ref_crop)
        assert got_d[1:]==want_d[1:] and np.array_equal(got_d[0],want_d[0])


@pytest.mark.parametrize('seed',range(25))
def test_vectorized_rule_scan_matches_loop(seed):
    rng=np.random.default_rng(seed)
    h,w=int(rng.integers(4,90)),int(rng.integers(4,90))
    width=max(2,min(32,round(min(h,w)*.08)))
    rule=rng.random((h,w))<rng.uniform(.01,.4)
    expected=np.zeros((h,w),bool)
    for y in range(h):
        left=np.flatnonzero(rule[y,:width]); right=np.flatnonzero(rule[y,-width:])
        if left.size: expected[y,:min(width,int(left[-1])+3)]=True
        if right.size: expected[y,max(w-width,w-width+int(right[0])-2):]=True
    for x in range(w):
        top=np.flatnonzero(rule[:width,x]); bottom=np.flatnonzero(rule[-width:,x])
        if top.size: expected[:min(width,int(top[-1])+3),x]=True
        if bottom.size: expected[max(h-width,h-width+int(bottom[0])-2):,x]=True
    got=np.zeros((h,w),bool)
    current._select_outside_rule(got,rule,width)
    assert np.array_equal(got,expected)


def _speck_case(seed):
    rng=np.random.default_rng(seed)
    h,w=int(rng.integers(90,200)),int(rng.integers(90,200))
    frame_bgr=np.array([(60,200,90),(200,80,220),(230,160,40)][seed%3],np.uint8)
    ref=_framed_crop(seed+300,h,w,tuple(int(v) for v in frame_bgr),False)
    rgba=np.zeros((h,w,4),np.uint8)
    rgba[h//4:3*h//4,w//4:3*w//4,:3]=rng.integers(0,255,(3*h//4-h//4,3*w//4-w//4,3),dtype=np.uint8)
    rgba[h//4:3*h//4,w//4:3*w//4,3]=255
    frame_rgb=frame_bgr[::-1]
    for _ in range(12):  # small frame-colored specks touching the boundary
        side=int(rng.integers(0,4)); s=int(rng.integers(2,6))
        y=0 if side==0 else h-s if side==1 else int(rng.integers(0,h-s))
        x=0 if side==2 else w-s if side==3 else int(rng.integers(0,w-s))
        rgba[y:y+s,x:x+s,:3]=frame_rgb; rgba[y:y+s,x:x+s,3]=int(rng.integers(1,255))
    for _ in range(10):  # faint islands and threads
        y,x=int(rng.integers(0,h-3)),int(rng.integers(0,w-3))
        rgba[y:y+3,x:x+3,:3]=rng.integers(0,255,3,dtype=np.uint8); rgba[y:y+3,x:x+3,3]=int(rng.integers(1,17))
    return rgba,ref


@pytest.mark.parametrize('seed',range(6))
def test_detached_fragments_with_specks_match_reference(seed):
    rgba,ref=_speck_case(seed)
    colors=current.measured_frame_colors(ref)
    want=reference.clean_detached_frame_fragments(rgba,ref)
    for frame_colors in (None,colors):
        got=current.clean_detached_frame_fragments(rgba,ref,frame_colors)
        assert got[1:]==want[1:] and np.array_equal(got[0],want[0])


def test_speck_cases_exercise_detached_removal():
    removed=[reference.clean_detached_frame_fragments(*_speck_case(seed))[1] for seed in range(6)]
    assert sum(1 for count in removed if count>0)>=2
