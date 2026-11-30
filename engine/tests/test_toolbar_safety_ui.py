import os
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PIL import Image

pytest.importorskip('PySide6')
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QDialog

from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.batch_ui import BatchWindow, FolderImportDialog
from line_sticker_pipeline.canvas_ui import CanvasDialog


def image(path,color):
    path.parent.mkdir(parents=True,exist_ok=True)
    Image.new('RGBA',(30,20),color).save(path)


def test_folder_import_previews_and_skips_output_folder(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    source=tmp_path/'source.png'; output=tmp_path/'out'/'01.png'
    image(source,'red'); image(output,'blue')
    dialog=FolderImportDialog(tmp_path,[
        {'path':source,'duplicate':False,'bytes':source.stat().st_size},
        {'path':output,'duplicate':False,'bytes':output.stat().st_size}],())
    assert dialog.selected_paths()==[str(source.resolve())]
    assert 'output folder' in dialog.tree.topLevelItem(1).text(1)
    dialog.tree.topLevelItem(1).setCheckState(0,Qt.Checked)
    assert len(dialog.selected_paths())==2
    dialog.close()

    window=BatchWindow()
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:str(tmp_path))
    monkeypatch.setattr(FolderImportDialog,'exec',lambda self:QDialog.Accepted)
    window.add_folder()
    assert [Path(job.source) for job in window.project.jobs]==[source.resolve()]
    window.dirty=False; window.close(); app.processEvents()


def test_remove_selected_needs_selection_and_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    source=tmp_path/'source.png'; image(source,'red')
    window=BatchWindow(); window.project.add_files([source]); window.refresh_tree()
    window.remove_selected()
    assert len(window.project.jobs)==1 and not window.dirty
    window.tree.topLevelItem(0).setSelected(True)
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.No)
    window.remove_selected()
    assert len(window.project.jobs)==1 and not window.dirty
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.Yes)
    window.remove_selected()
    assert not window.project.jobs and window.dirty and source.exists()
    window.dirty=False; window.close(); app.processEvents()


def test_canvas_previous_results_require_opt_in(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    source=tmp_path/'old.png'; image(source,'red')
    dialog=CanvasDialog({'Previous results':[str(source)]},previous_scopes={'Previous results':'FAILED'})
    dialog.update_preview()
    assert not dialog.export_button.isEnabled()
    assert 'Previous results (FAILED)' in dialog.status.text()
    warnings=[]
    monkeypatch.setattr(QMessageBox,'warning',lambda *a,**k:warnings.append(a))
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:pytest.fail('Picker opened before opt-in'))
    dialog.export()
    assert warnings and dialog.worker is None
    dialog.use_previous.setChecked(True); dialog.update_preview()
    assert dialog.export_button.isEnabled()
    dialog.close(); app.processEvents()


def test_prepare_canvas_separates_current_and_previous_sheets(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    window=BatchWindow()
    for name,status in (('current','COMPLETED'),('old','FAILED')):
        source=tmp_path/f'{name}.png'; image(source,'red')
        window.project.add_files([source]); job=window.project.jobs[-1]
        job.status=status; job.outputs=[str(source)]
    window.refresh_tree()
    for index in (0,1): window.tree.topLevelItem(index).setSelected(True)
    captured=[]
    class FakeCanvasDialog:
        def __init__(self,groups,parent,previous_scopes=None):
            captured.append((groups,previous_scopes))
        def exec(self): pass
    monkeypatch.setattr('line_sticker_pipeline.canvas_ui.CanvasDialog',FakeCanvasDialog)
    window.prepare_canvas()
    groups,previous=captured[0]
    assert groups['Selected sheets · current results']==[str(tmp_path/'current.png')]
    assert groups['Selected sheets · previous results']==[str(tmp_path/'old.png')]
    assert previous['Selected sheets · previous results']=='FAILED'
    assert 'Selected sheets · current results' not in previous
    window.dirty=False; window.close(); app.processEvents()


def test_resume_pending_excludes_failed(tmp_path):
    project=BatchProject()
    for status in ('READY','STALE','FAILED','CANCELLED','INTERRUPTED'):
        path=tmp_path/f'{status}.png'; image(path,'red'); project.add_files([path])
        project.jobs[-1].status=status
    assert [project.job(job_id).status for job_id in project.resume_ids()]==[
        'READY','STALE','CANCELLED','INTERRUPTED']
