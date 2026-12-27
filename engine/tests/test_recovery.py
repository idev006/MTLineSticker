"""Recovery copies of unsaved work, and the warning before approvals are cleared."""
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication, QMessageBox

from line_sticker_pipeline.batch_project import BatchProject, run_project
from line_sticker_pipeline.batch_ui import BatchWindow
from line_sticker_pipeline.recovery import RecoveryStore, PROJECT_FILE
from test_safety_workflow import setup_project


_windows=[]


@pytest.fixture
def app():
    yield QApplication.instance() or QApplication([])
    # A window left by a test must not write its copy during a later test.
    while _windows:
        w=_windows.pop(); w.recovery_timer.stop(); w.recovery.close()


def approved_project(tmp_path):
    project,jid=setup_project(tmp_path)
    project.apply_outcomes(run_project(project,tmp_path/'out'))
    project.set_review(jid,1,'APPROVED')
    return project,jid


def leave_behind(root,project,path=None):
    """A copy whose program is gone: released lock, files still there."""
    store=RecoveryStore(root); store.write(project,path); store.lock.unlock()
    return store.folder


def window(root):
    result=BatchWindow(); result.enable_recovery(root); _windows.append(result); return result


def test_copy_follows_unsaved_changes_and_goes_after_save(tmp_path,app,monkeypatch):
    project,_=approved_project(tmp_path); w=window(tmp_path/'recovery'); w.project=project
    assert not w.recovery_timer.isActive()
    w.mark_dirty(); assert w.recovery_timer.isActive()
    w.recovery_timer.stop(); w.write_recovery()
    copy=w.recovery.folder/PROJECT_FILE
    assert BatchProject.load(copy)==project
    w.project_path=str(tmp_path/'mine.json'); assert w.save_project()
    assert not w.recovery.folder.exists() and Path(w.project_path).is_file()


def test_discard_on_close_removes_copy_and_cancel_keeps_it(tmp_path,app,monkeypatch):
    project,_=approved_project(tmp_path); w=window(tmp_path/'recovery'); w.project=project
    w.mark_dirty(); w.write_recovery(); folder=w.recovery.folder
    monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.Cancel)
    assert not w.close() and (folder/PROJECT_FILE).is_file()
    monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.Discard)
    assert w.close() and not folder.exists()


def test_window_without_recovery_writes_nothing(tmp_path,app):
    w=BatchWindow(); w.mark_dirty(); w.write_recovery()
    assert w.recovery is None and not w.recovery_timer.isActive()


def test_open_program_is_not_offered_and_abandoned_is(tmp_path,app):
    project,_=approved_project(tmp_path); root=tmp_path/'recovery'
    running=RecoveryStore(root); running.write(project)
    assert RecoveryStore(root).abandoned()==[]
    leave_behind(root,project,tmp_path/'mine.json')
    found=RecoveryStore(root).abandoned()
    assert [work.project for work in found]==[project]
    assert found[0].project_path==str(tmp_path/'mine.json')
    # A second window starting now must not offer the same work again.
    assert RecoveryStore(root).abandoned()==[]


def test_restore_brings_back_approvals_and_saves_to_the_original(tmp_path,app,monkeypatch):
    project,jid=approved_project(tmp_path); root=tmp_path/'recovery'; path=tmp_path/'mine.json'
    project.save(path); os.utime(path,(1_700_000_000,1_700_000_000))
    old=leave_behind(root,project,path); w=window(root)
    monkeypatch.setattr(w,'ask_recovery',lambda work:'restore'); w.offer_recovery()
    assert w.project.review_state(w.project.job(jid),1)=='APPROVED'
    assert w.dirty and w.project_path==str(path)
    assert not old.exists() and (w.recovery.folder/PROJECT_FILE).is_file()


def test_restore_never_targets_a_newer_project_file(tmp_path,app,monkeypatch):
    project,_=approved_project(tmp_path); root=tmp_path/'recovery'; path=tmp_path/'mine.json'
    leave_behind(root,project,path); project.save(path); os.utime(path,(4_000_000_000,4_000_000_000))
    w=window(root); monkeypatch.setattr(w,'ask_recovery',lambda work:'restore'); w.offer_recovery()
    assert w.project.jobs and w.project_path is None


def test_later_keeps_and_delete_removes(tmp_path,app,monkeypatch):
    project,_=approved_project(tmp_path); root=tmp_path/'recovery'; folder=leave_behind(root,project)
    w=window(root)
    monkeypatch.setattr(w,'ask_recovery',lambda work:'later'); w.offer_recovery()
    assert folder.exists() and not w.project.jobs
    monkeypatch.setattr(w,'ask_recovery',lambda work:'delete'); w.offer_recovery()
    assert not folder.exists()


def test_unreadable_copy_is_reported_not_deleted(tmp_path,app,monkeypatch):
    project,_=approved_project(tmp_path); root=tmp_path/'recovery'; folder=leave_behind(root,project)
    (folder/PROJECT_FILE).write_text('{broken',encoding='utf-8')
    w=window(root); shown=[]
    monkeypatch.setattr(QMessageBox,'exec',lambda box:shown.append((box.text(),[b.text() for b in box.buttons()])))
    w.offer_recovery()
    assert 'เปิดสำเนานี้ไม่ได้' in shown[0][0] and 'กู้งานคืน' not in shown[0][1]
    assert (folder/PROJECT_FILE).is_file()


def test_failed_copy_is_shown_once_and_does_not_stop_work(tmp_path,app,monkeypatch):
    w=window(tmp_path/'recovery'); w.mark_dirty(); calls=[]
    def fail(*a): calls.append(1); raise OSError('disk full')
    monkeypatch.setattr(w.recovery,'write',fail)
    w.write_recovery(); assert 'เก็บสำเนากู้งานไม่สำเร็จ' in w.statusBar().currentMessage()
    w.statusBar().clearMessage(); w.write_recovery()
    assert len(calls)==2 and w.statusBar().currentMessage()==''


def test_killed_program_leaves_work_that_can_be_restored(tmp_path,app):
    project,jid=approved_project(tmp_path); root=tmp_path/'recovery'; source=tmp_path/'start.json'; project.save(source)
    script=textwrap.dedent('''
        import sys
        from PySide6.QtWidgets import QApplication
        from pathlib import Path
        from PySide6.QtCore import QTimer
        from line_sticker_pipeline import app_settings, batch_ui
        app_settings.settings_file=lambda:Path(sys.argv[3]); app_settings.old_values=dict
        app=QApplication([]); w=batch_ui.BatchWindow(); w.enable_recovery(sys.argv[2])
        w.show_project(batch_ui.BatchProject.load(sys.argv[1]),None); w.mark_dirty()
        def check():
            if (w.recovery.folder/'project.json').is_file(): print('ready',flush=True)
            else: QTimer.singleShot(100,check)
        check(); app.exec()
    ''')
    child=subprocess.Popen([sys.executable,'-c',script,str(source),str(root),str(tmp_path/'child.ini')],
                           stdout=subprocess.PIPE,text=True,env=os.environ|{'QT_QPA_PLATFORM':'offscreen'})
    try:
        assert child.stdout.readline().strip()=='ready'
        assert RecoveryStore(root).abandoned()==[]          # still running
    finally:
        child.kill(); child.wait(); child.stdout.close()
    # In a Windows venv, python.exe only starts the real program, which can
    # outlive it by about a second and holds the lock until then.
    deadline=time.monotonic()+15
    while not (found:=RecoveryStore(root).abandoned()) and time.monotonic()<deadline: time.sleep(.05)
    assert len(found)==1 and found[0].project.review_state(found[0].project.job(jid),1)=='APPROVED'


def test_reprocess_warns_about_approvals_for_whole_sheets_only(tmp_path,app,monkeypatch):
    project,jid=approved_project(tmp_path); job=project.job(jid); w=BatchWindow(); w.project=project; asked=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *a:asked.append(a) or QMessageBox.No)
    assert not w.confirm_reprocess([job])
    assert asked[0][1]=='มีสติกเกอร์ที่อนุมัติแล้ว' and '1 ดวง' in asked[0][2] and 'ทำต่อที่ค้าง' in asked[0][2]
    assert w.confirm_reprocess([job],1) and len(asked)==1
    project.set_review(jid,1,'UNREVIEWED')
    assert w.confirm_reprocess([job]) and len(asked)==1
