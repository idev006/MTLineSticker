from pathlib import Path
import numpy as np
from PIL import Image
import pytest
from line_sticker_pipeline.mask_editor import MaskSession
from line_sticker_pipeline.batch_project import BatchProject,SheetJob

def sample(tmp_path):
    rgba=np.zeros((320,370,4),np.uint8)
    rgba[30:250,30:300]=[255,255,255,255]
    rgba[60:90,60:90]=[140,200,100,255]
    rgba[100:130,100:130]=[140,200,100,255]
    path=tmp_path/'01.png'; Image.fromarray(rgba).save(path,dpi=(72,72))
    return path,rgba

def test_local_selection_history_and_reopen(tmp_path):
    path,original=sample(tmp_path); before=path.read_bytes(); s=MaskSession(path)
    s.select(70,70,0); assert s.selection.sum()==900
    s.erase_selection(); assert s.alpha[70,70]==0 and s.alpha[110,110]==255
    s.undo(); assert np.array_equal(s.rgba(),original)
    s.redo(); assert s.alpha[70,70]==0
    output=s.save(); assert path.read_bytes()==before
    assert np.array_equal(np.array(Image.open(output))[...,:3],original[...,:3])
    reopened=MaskSession(output); reopened.checkpoint(); reopened.brush((70,70),(75,70),3,True)
    assert reopened.alpha[70,70]==255 and reopened.alpha[62,62]==0
    reopened.undo(); assert reopened.alpha[70,70]==0
    assert Path(output).parent.joinpath('mask.png').exists()
    j=SheetJob(str(path),'a'*64,outputs=[str(path),str(path)],status='STALE')
    p=BatchProject(jobs=[j]); p.apply_manual_edit(j.id,1,str(path),output)
    assert j.outputs==[output,str(path)] and j.status=='STALE'
    assert Path(j.cut_outputs[0]).is_file() and j.cut_outputs[1]==''
    assert Path(j.cut_outputs[0]).parent.joinpath('pair.json').is_file()
    p.save(tmp_path/'project.json'); assert BatchProject.load(tmp_path/'project.json')==p

def test_cancel_equivalent_and_invalid_save(tmp_path):
    path,_=sample(tmp_path); before=path.read_bytes(); s=MaskSession(path)
    s.checkpoint(); s.brush((40,40),(200,40),4)
    assert s.alpha[40,150]==0 and path.read_bytes()==before
    s.alpha[:]=0
    with pytest.raises(ValueError,match='empty_content'): s.save()
    assert path.read_bytes()==before
    s=MaskSession(path); path.write_bytes(b'changed')
    with pytest.raises(ValueError,match='changed externally'): s.save()

def test_replace_color_keeps_alpha_history_and_reopens(tmp_path):
    path,original=sample(tmp_path); s=MaskSession(path)
    s.select(70,70,0); s.replace_color([20,40,220])
    assert np.array_equal(s.alpha,original[...,3])
    assert np.array_equal(s.rgb[70,70],[20,40,220])
    assert np.array_equal(s.rgb[110,110],original[110,110,:3])
    s.undo(); assert np.array_equal(s.rgba(),original)
    s.redo(); output=s.save(); reopened=MaskSession(output)
    assert np.array_equal(reopened.rgba(),s.rgba()) and not reopened.dirty
    reopened.select(70,70,0); assert reopened.selection.sum()==900
    reopened.erase_selection(); reopened.undo(); assert np.array_equal(reopened.rgba(),s.rgba())
