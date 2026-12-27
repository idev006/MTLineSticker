"""Unexpected errors reach the screen and the log; reports hide private details."""
import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip('PySide6')
from PySide6.QtCore import QThread, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QDialog

from line_sticker_pipeline import problem_report
from line_sticker_pipeline.problem_report import ErrorReporter, ProblemDialog, last_error, private, report_text


@pytest.fixture
def app(): return QApplication.instance() or QApplication([])


def run_loop(ready=lambda:False,milliseconds=150,limit=15000):
    # A real dialog loop, as in the program. QTest.qWait re-raises slot errors
    # in the test instead of passing them to sys.excepthook.
    # Runs until ready, or up to the limit on a busy PC, then a little longer
    # so that an unwanted second dialog would also be seen.
    loop=QDialog(); timer=QTimer(loop); timer.setInterval(10); deadline=time.monotonic()+limit/1000
    def check():
        if ready() or time.monotonic()>deadline: timer.stop(); QTimer.singleShot(milliseconds,loop.accept)
    timer.timeout.connect(check); timer.start(); QDIALOG_EXEC(loop)


QDIALOG_EXEC=QDialog.exec


@pytest.fixture
def reporter(app,tmp_path,monkeypatch):
    result=ErrorReporter(tmp_path/'logs'); shown=[]
    monkeypatch.setattr(ProblemDialog,'exec',lambda dialog:shown.append((dialog.windowTitle(),dialog.details.toPlainText(),threading.current_thread() is threading.main_thread())))
    result.shown=shown; monkeypatch.setattr(sys,'excepthook',result.handle)
    return result


def test_error_in_a_button_action_is_logged_and_shown_once(reporter):
    calls=[]
    def broken(): calls.append(1); raise KeyError('missing-part')
    for _ in range(8): QTimer.singleShot(0,broken)
    run_loop(lambda:len(calls)==8 and reporter.shown)
    assert len(reporter.shown)==1
    title,text,_=reporter.shown[0]
    assert 'ไม่คาดคิด' in title and "KeyError: 'missing-part'" in text
    log=(reporter.logs/'errors.log').read_text(encoding='utf-8')
    assert log.count('\nKeyError:')==problem_report.MAX_REPEATS


def test_error_in_a_worker_thread_is_shown_from_the_main_thread(reporter):
    class Worker(QThread):
        def run(self): raise RuntimeError('worker broke')
    worker=Worker(); worker.start(); assert worker.wait(15000); run_loop(lambda:reporter.shown)
    assert len(reporter.shown)==1 and 'worker broke' in reporter.shown[0][1] and reporter.shown[0][2]


def test_private_details_are_removed():
    home=str(Path.home())
    text=private(f'File "{home}\\x.py" {home!r} {home.upper()} key sk-or-v1-0123456789abcdef')
    assert Path.home().name.lower() not in text.lower() and '0123456789abcdef' not in text


def test_report_shows_only_the_latest_error_and_version(tmp_path,app):
    reporter=ErrorReporter(tmp_path); reporter.write('first'); reporter.write('second')
    assert 'second' in last_error(tmp_path) and 'first' not in last_error(tmp_path)
    text=report_text(tmp_path)
    assert 'MT LINE Sticker Studio' in text and 'PySide6' in text and 'second' in text


def test_report_without_logs_and_copy(tmp_path,app):
    dialog=ProblemDialog(logs=tmp_path/'none'); assert 'ไม่มีบันทึก' in dialog.details.toPlainText()
    dialog.copy(); assert QGuiApplication.clipboard().text()==dialog.details.toPlainText()


def test_log_size_is_limited(tmp_path,app,monkeypatch):
    monkeypatch.setattr(problem_report,'MAX_LOG_BYTES',50); reporter=ErrorReporter(tmp_path)
    reporter.write('x'*100); reporter.write('new')
    assert 'new' in (tmp_path/'errors.log').read_text(encoding='utf-8')
    assert 'xxx' not in (tmp_path/'errors.log').read_text(encoding='utf-8') and (tmp_path/'errors.old.log').is_file()
