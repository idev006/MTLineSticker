import os,time
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from copy import deepcopy
import pytest
pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from PySide6.QtCore import Qt,QItemSelectionModel
from PySide6.QtTest import QTest
from test_batch_project import make_sheet
from line_sticker_pipeline.batch_ui import BatchWindow


@pytest.mark.parametrize('second_enabled',[False,True])
def test_run_selected_real_worker(tmp_path,monkeypatch,second_enabled):
    app=QApplication.instance() or QApplication([])
    w=BatchWindow()
    for n in ('a','b','c'):
        path=tmp_path/'input'/f'{n}.png'; make_sheet(path); w.project.add_files([path])
    ids=[j.id for j in w.project.jobs]
    w.project.jobs[1].enabled=second_enabled
    w.refresh_tree(); w.show(); app.processEvents()
    # Highlight first two rows; second is explicitly disabled. Third must never run.
    for i in (0,1): w.tree.topLevelItem(i).setSelected(True)
    w.tree.setCurrentItem(w.tree.topLevelItem(1),0,QItemSelectionModel.NoUpdate)
    before=deepcopy(w.project.jobs[1:])
    w.refresh_tree()
    assert set(w.selected_ids())==set(ids[:2])
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:str(tmp_path/'output'))
    errors=[]; monkeypatch.setattr(QMessageBox,'warning',lambda *a:errors.append(str(a)))
    QTest.mouseClick(w.run_selected,Qt.LeftButton)
    assert w.worker is not None and not w.run_selected.isEnabled()
    end=time.monotonic()+30
    while w.worker.isRunning() and time.monotonic()<end:
        app.processEvents(); QTest.qWait(20)
    assert not w.worker.isRunning()
    app.processEvents()
    assert not errors
    assert w.project.jobs[0].status=='COMPLETED' and len(w.project.jobs[0].outputs)==2
    assert len(w.project.jobs[0].cut_outputs)==2
    w.tree.setCurrentItem(w.tree.topLevelItem(0)); app.processEvents()
    assert len(w.cards)==2
    w.output_view.setCurrentIndex(w.output_view.findData('cut')); app.processEvents()
    assert len(w.cards)==2 and all(Path(card.path).parent.name=='cut' for card in w.cards)
    assert 'ครบคู่' in w.result_note.text()
    assert w.project.jobs[2]==before[1]
    if second_enabled:
        assert w.project.jobs[1].status=='COMPLETED' and len(w.project.jobs[1].outputs)==2
    else:
        assert w.project.jobs[1]==before[0]
    assert w.run_selected.isEnabled()
    w.dirty=False; w.close()


def test_run_selected_empty_and_cancel(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    w=BatchWindow(); calls=[]
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:calls.append(1) or '')
    w.run_selected.click(); assert not calls and w.worker is None
    path=tmp_path/'input/a.png'; make_sheet(path); w.project.add_files([path]); w.refresh_tree()
    w.tree.topLevelItem(0).setSelected(True)
    w.run_selected.click(); assert calls==[1] and w.worker is None
    w.project.jobs[0].enabled=False
    w.run_selected.click(); assert calls==[1] and w.worker is None
    w.dirty=False; w.close()


def test_run_all_runs_only_enabled_sheets(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    w=BatchWindow()
    for name in ('a','b','c'):
        path=tmp_path/'input'/f'{name}.png'; make_sheet(path); w.project.add_files([path])
    w.project.jobs[1].enabled=False
    w.refresh_tree(); w.show(); app.processEvents()
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:str(tmp_path/'output'))
    errors=[]; monkeypatch.setattr(QMessageBox,'warning',lambda *a:errors.append(str(a)))
    QTest.mouseClick(w.run_all,Qt.LeftButton)
    assert w.worker is not None and not w.run_all.isEnabled()
    end=time.monotonic()+30
    while w.worker.isRunning() and time.monotonic()<end:
        app.processEvents(); QTest.qWait(20)
    app.processEvents()
    assert not errors
    assert [j.status for j in w.project.jobs]==['COMPLETED','READY','COMPLETED']
    assert all(len(w.project.jobs[i].outputs)==2 for i in (0,2))
    assert w.project.jobs[1].outputs==[]
    assert w.run_all.isEnabled()
    w.dirty=False; w.close()


def test_active_batch_window_exposes_sheet_modes_and_requires_remote_consent(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    w=BatchWindow()
    source=tmp_path/'input.png'; make_sheet(source); w.project.add_files([source]); job=w.project.jobs[0]
    w.project.update([job.id],{'analysis_mode':'unframed','ai_mode':'auto'})
    w.refresh_tree(); w.tree.setCurrentItem(w.tree.topLevelItem(0)); app.processEvents()
    assert w.item_form.inputs['analysis_mode'].currentData()=='unframed'
    assert w.item_form.inputs['ai_mode'].currentData()=='auto'
    w.frame.setValue(1); app.processEvents()
    assert not w.item_form.inputs['analysis_mode'].isEnabled()
    assert not w.item_form.inputs['ai_mode'].isEnabled()
    second=tmp_path/'second.png'; make_sheet(second); w.project.add_files([second]); w.refresh_tree(); app.processEvents()
    for row in (0,1): w.tree.topLevelItem(row).setSelected(True)
    w.tree.setCurrentItem(w.tree.topLevelItem(0)); w.frame.setValue(1); app.processEvents()
    w.tree.topLevelItem(1).setSelected(True)   # setCurrentItem drops the other selection
    asked=[]; monkeypatch.setattr(QMessageBox,'question',lambda *a:asked.append(a[2]) or QMessageBox.Yes)
    w.apply_selected(); assert '1 ชีตที่เลือก' in asked[0]
    assert 'analysis_mode' not in w.project.jobs[1].overrides
    assert 'ai_mode' not in w.project.jobs[1].overrides
    w.frame.setValue(0); app.processEvents()
    messages=[]; dialogs=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *args:messages.append(args[2]) or QMessageBox.Cancel)
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *args,**kwargs:dialogs.append(1) or str(tmp_path/'out'))
    w.start([job.id])
    assert messages and 'ภาพต้นฉบับอาจถูกส่งไป OpenRouter' in messages[0]
    assert 'input.png — อัตโนมัติ' in messages[0]
    assert not dialogs and w.worker is None
    from line_sticker_pipeline.sheet_preflight import preflight_signature
    w.project.job(job.id).preflight_signature=preflight_signature(w.project,w.project.job(job.id))
    w.project.update([job.id],{'fit_margin':17})
    stale=[]; monkeypatch.setattr(QMessageBox,'warning',lambda *args:stale.append((str(args[1]),str(args[2]))))
    w.start([job.id])
    assert stale and 'ผลตรวจชีตล้าสมัย' in stale[0][0]
    assert not dialogs and w.worker is None
    w.dirty=False; w.close()


def test_active_batch_window_starts_worker_only_after_remote_consent(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    w=BatchWindow()
    source=tmp_path/'input.png'; make_sheet(source); w.project.add_files([source]); job=w.project.jobs[0]
    w.project.update([job.id],{'analysis_mode':'unframed','ai_mode':'on'})
    w.refresh_tree(); w.tree.setCurrentItem(w.tree.topLevelItem(0)); app.processEvents()
    questions=[]; output_pickers=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *args:questions.append(str(args[2])) or QMessageBox.Yes)
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',
                        lambda *args,**kwargs:output_pickers.append(1) or str(tmp_path/'output'))

    class Signal:
        def connect(self, callback): self.callback=callback
    class RecordingWorker:
        def __init__(self,project,output,ids):
            self.project=project; self.output=output; self.ids=ids
            self.progress=Signal(); self.completed=Signal(); self.failed=Signal(); self.finished=Signal()
            self.started=False
        def isRunning(self): return self.started
        def start(self): self.started=True

    workers=[]
    monkeypatch.setattr('line_sticker_pipeline.batch_ui.BatchWorker',
                        lambda project,output,ids:workers.append(RecordingWorker(project,output,ids)) or workers[-1])
    w.start([job.id])
    assert questions and 'input.png — เปิด' in questions[0]
    assert output_pickers==[1]
    assert len(workers)==1 and workers[0].started and workers[0].ids==[job.id]
    assert w.worker is workers[0]
    w.set_running(False); w.dirty=False; w.close()
