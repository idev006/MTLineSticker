import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import json,shutil
import numpy as np
import pytest
from PIL import Image
from test_mask_editor import sample
from test_pen_selection import nodes
from line_sticker_pipeline.mask_editor import MaskSession


def test_state_roundtrip_portable_and_pixel_immutable(tmp_path):
    path,_=sample(tmp_path);original=path.read_bytes();s=MaskSession(path)
    s.pen_selection(nodes());s.set_feather(4);selection=s.selection.copy()
    assert not s.dirty and s.state_dirty
    output=Path(s.save());assert path.read_bytes()==original
    moved=tmp_path/'relocated';shutil.copytree(output.parent,moved)
    reopened=MaskSession(moved/output.name)
    assert reopened.pen_nodes==s.pen_nodes and reopened.feather==4 and reopened.selection_active
    assert np.array_equal(reopened.selection,selection) and not reopened.dirty and not reopened.state_dirty
    reopened.erase_selection();new=MaskSession(reopened.save())
    assert new.pen_nodes==s.pen_nodes and np.array_equal(new.original,s.original)
    assert np.array_equal(new.alpha[~selection],s.alpha[~selection])
    reopened.undo();assert np.array_equal(reopened.selection,selection)


@pytest.mark.parametrize('target',['01.png','original.png','selection.png','mask.png'])
def test_mismatched_revision_is_rejected(tmp_path,target):
    path,_=sample(tmp_path);s=MaskSession(path);s.pen_selection(nodes());output=Path(s.save())
    p=output.parent/target
    with Image.open(p) as im:im=im.copy()
    im.putpixel((0,0),255 if im.mode=='L' else (1,2,3,4));im.save(p)
    with pytest.raises(ValueError,match='hash mismatch'):MaskSession(output)


def test_empty_active_selection_and_draft_reopen(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path)
    s.pen_selection(nodes());s.pen_selection(nodes(),'subtract');s.remember_path([[(10,10)]*3])
    reopened=MaskSession(s.save())
    assert reopened.selection_active and not reopened.selection.any()
    assert not reopened.selection_weights().any() and len(reopened.pen_nodes)==1
    # Missing editor state is the legacy format, which continues to open.
    output=Path(s.save());(output.parent/'editor-state.json').unlink()
    metadata=output.parent/'edit.json';info=json.loads(metadata.read_text());info.pop('editor_state_sha256');info.pop('editor_state_schema');metadata.write_text(json.dumps(info))
    assert not MaskSession(output).pen_nodes


def test_state_ui_save_reedit_and_discard_prompt(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QApplication,QMessageBox
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([])
    path,_=sample(tmp_path);d=MaskDialog(str(path));d.show();app.processEvents()
    d.tool_buttons['Pen'].setChecked(True);d.view.pen_nodes=nodes();d.refresh()
    assert d.save_state_button.isEnabled() and not d.session.dirty
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.Cancel)
    d.reject();assert d.isVisible()
    d.save_state_button.click();assert d.output
    reopened=MaskDialog(d.output);reopened.tool_buttons['Pen'].setChecked(True)
    assert reopened.reedit_path.isEnabled()
    reopened.reedit_path.click();assert reopened.view.pen_nodes==reopened.session.pen_nodes
    reopened.view.pen_target=(0,0);reopened.view.update_pen_handle((45,45));reopened.pen_commit.click()
    assert reopened.session.pen_nodes[0][0]==[45,45] and reopened.session.state_dirty
    reopened.accept()


def test_saved_path_history(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path);s.pen_selection(nodes());first=s.pen_nodes
    s.remember_path([[(1,1)]*3]);s.undo();assert s.pen_nodes==first
    s.redo();assert len(s.pen_nodes)==1


def test_state_document_corruption_rejected(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path);output=Path(s.save())
    state=output.parent/'editor-state.json';data=json.loads(state.read_text());data['feather']=30;state.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='hash mismatch'):MaskSession(output)

def test_project_roundtrip_keeps_revision_state(tmp_path):
    from line_sticker_pipeline.batch_project import BatchProject,SheetJob
    path,_=sample(tmp_path);s=MaskSession(path);s.pen_selection(nodes());output=s.save()
    job=SheetJob(str(path),'a'*64,outputs=[str(path)]);project=BatchProject(jobs=[job])
    project.apply_manual_edit(job.id,1,str(path),output);project.save(tmp_path/'project.json')
    loaded=BatchProject.load(tmp_path/'project.json');reopened=MaskSession(loaded.jobs[0].outputs[0])
    assert reopened.pen_nodes==s.pen_nodes and np.array_equal(reopened.selection,s.selection)
    assert loaded.jobs[0].history and Path(loaded.jobs[0].cut_outputs[0]).is_file()


def test_reserved_state_filename_cannot_overwrite_pixels(tmp_path):
    path,_=sample(tmp_path);reserved=tmp_path/'selection.png';reserved.write_bytes(path.read_bytes());before=reserved.read_bytes()
    with pytest.raises(ValueError,match='Reserved'):MaskSession(reserved).save()
    assert reserved.read_bytes()==before and not (tmp_path/'edits').exists()
