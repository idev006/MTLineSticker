import numpy as np
from test_mask_editor import sample
from line_sticker_pipeline.mask_editor import MaskSession
from line_sticker_pipeline.paint import PaintStroke

def test_paint_opacity_lock_and_single_undo(tmp_path):
    path,_=sample(tmp_path); s=MaskSession(path); before=s.rgba()
    stroke=PaintStroke(s,[255,0,0],20,50,100,True)
    stroke.segment((15,40),(60,40)); once=s.rgba()
    stroke.segment((15,40),(60,40))
    assert np.array_equal(s.rgba(),once)
    assert s.rgb[40,40].tolist()==[255,128,128]
    assert np.array_equal(s.alpha,before[...,3])
    assert s.rgb[40,15].tolist()==before[40,15,:3].tolist()
    assert len(s.undo_stack)==1
    s.undo(); assert np.array_equal(s.rgba(),before)
    s.redo(); assert np.array_equal(s.rgba(),once)

def test_paint_transparent_softness_and_reopen(tmp_path):
    path,_=sample(tmp_path); s=MaskSession(path)
    stroke=PaintStroke(s,[10,20,30],20,50,0,False); stroke.segment((20,20),(20,20))
    assert s.alpha[20,20]==128 and 0<s.alpha[20,25]<128
    assert s.rgb[20,20].tolist()==[10,20,30]
    output=s.save(); assert np.array_equal(MaskSession(output).rgba(),s.rgba())

def test_zero_opacity_no_change(tmp_path):
    path,_=sample(tmp_path); s=MaskSession(path); before=s.rgba()
    stroke=PaintStroke(s,[0,0,0],100,0,100,False); stroke.segment((30,30),(300,280))
    assert np.array_equal(s.rgba(),before)
