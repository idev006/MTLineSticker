"""Shows unexpected errors on screen and prepares a problem report.

The program runs without a console, so an uncaught exception would otherwise
look like a button that does nothing. Nothing is sent anywhere: the user reads
the report, copies it and passes it on.
"""
from datetime import datetime
import faulthandler
from pathlib import Path
import platform
import re
import sys
import threading
import traceback

from PySide6 import __version__ as pyside_version
from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox, QPlainTextEdit,
                               QPushButton, QVBoxLayout)

ERROR_LOG = 'errors.log'
CRASH_LOG = 'crash.log'
MAX_LOG_BYTES = 512*1024
MAX_REPEATS = 5                             # the same error in a timer must not fill the disk
MARK = '=== '


def logs_dir():
    from .paths import PathManager
    return PathManager.resource('logs')


def private(text):
    """Remove the Windows user name in home paths, and anything that looks like an API key."""
    home=str(Path.home())
    for form in {home,home.replace('\\','\\\\'),home.replace('\\','/')}:
        text=re.sub(re.escape(form),'~',text,flags=re.IGNORECASE)
    return re.sub(r'\bsk-[A-Za-z0-9_-]{8,}','sk-***',text)


def _limit(path):
    if path.is_file() and path.stat().st_size>MAX_LOG_BYTES: path.replace(path.with_suffix('.old.log'))


def _tail(path,lines):
    try: return '\n'.join(path.read_text(encoding='utf-8',errors='replace').splitlines()[-lines:]).strip()
    except OSError: return ''


def last_error(logs):
    text=_tail(Path(logs)/ERROR_LOG,400)
    start=text.rfind('\n'+MARK)
    return text[start+1:] if start>=0 else text


def report_text(logs):
    from .about_ui import application_version, application_released
    released=application_released()
    rows=['MT LINE Sticker Studio '+application_version(),
          'ออกรุ่น: '+(released.strftime('%Y-%m-%d %H:%M') if released else 'ไม่ทราบ'),
          'ระบบ: '+platform.platform(),
          f'Python {platform.python_version()} · PySide6 {pyside_version}','',
          'ข้อผิดพลาดล่าสุด:',last_error(logs) or 'ไม่มีบันทึก']
    crash=_tail(Path(logs)/CRASH_LOG,40)
    if crash: rows+=['','บันทึกระดับระบบ (อาจไม่เกี่ยวกับปัญหานี้):',crash]
    return private('\n'.join(rows))


class ProblemDialog(QDialog):
    def __init__(self,parent=None,unexpected=False,logs=None):
        super().__init__(parent); self.logs=Path(logs or logs_dir())
        self.setWindowTitle('เกิดข้อผิดพลาดที่ไม่คาดคิด' if unexpected else 'แจ้งปัญหา')
        self.setModal(True); self.resize(680,460)
        layout=QVBoxLayout(self); layout.setContentsMargins(20,16,20,16); layout.setSpacing(10)
        if unexpected:
            lead=('คำสั่งล่าสุดทำไม่สำเร็จ โปรแกรมยังเปิดอยู่ แต่ผลของคำสั่งนั้นอาจไม่ครบ\n'
                  'บันทึกโปรเจกต์ แล้วปิดและเปิดโปรแกรมใหม่ก่อนทำต่อ')
        else:
            lead='บอกผู้ที่ให้โปรแกรมนี้กับคุณว่ากำลังทำอะไรอยู่ตอนเกิดปัญหา และแนบข้อความด้านล่าง'
        layout.addWidget(self._text(lead))
        self.details=QPlainTextEdit(report_text(self.logs)); self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        layout.addWidget(self._text('ข้อความนี้ไม่มีภาพหรือ API key แต่อาจมีชื่อไฟล์ อ่านก่อนส่งได้ โปรแกรมไม่ส่งข้อมูลให้ใครเอง'))
        buttons=QDialogButtonBox(QDialogButtonBox.Close); buttons.rejected.connect(self.reject)
        self.copy_button=QPushButton('คัดลอกข้อความ'); self.copy_button.clicked.connect(self.copy)
        self.logs_button=QPushButton('เปิดโฟลเดอร์บันทึก'); self.logs_button.clicked.connect(self.open_logs)
        buttons.addButton(self.copy_button,QDialogButtonBox.ActionRole)
        buttons.addButton(self.logs_button,QDialogButtonBox.ActionRole)
        layout.addWidget(buttons)

    @staticmethod
    def _text(text):
        label=QLabel(text); label.setWordWrap(True)
        return label

    def copy(self):
        QGuiApplication.clipboard().setText(self.details.toPlainText())
        self.copy_button.setText('คัดลอกแล้ว')

    def open_logs(self):
        try: self.logs.mkdir(parents=True,exist_ok=True)
        except OSError as exc: QMessageBox.warning(self,'เปิดโฟลเดอร์ไม่ได้',str(exc)); return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.logs)))


class ErrorReporter(QObject):
    """Logs uncaught exceptions and shows each distinct one once per session."""
    caught=Signal()

    def __init__(self,logs=None,window=None):
        super().__init__(); self.logs=Path(logs or logs_dir()); self.window=window
        self.counts={}; self.showing=False; self.crash_stream=None
        # Queued: errors can come from a worker thread or from inside a paint
        # event, where opening a dialog at once is not allowed.
        self.caught.connect(self.show_problem,Qt.QueuedConnection)

    def install(self):
        sys.excepthook=self.handle
        threading.excepthook=lambda args:self.handle(args.exc_type,args.exc_value,args.exc_traceback)
        try:
            self.logs.mkdir(parents=True,exist_ok=True); _limit(self.logs/CRASH_LOG)
            self.crash_stream=(self.logs/CRASH_LOG).open('a',encoding='utf-8')
            faulthandler.enable(self.crash_stream)
        except OSError: pass                # read-only folder: keep running without the file
        return self

    def handle(self,kind,value,trace):
        if issubclass(kind,(KeyboardInterrupt,SystemExit)):
            sys.__excepthook__(kind,value,trace); return
        try:
            place=traceback.extract_tb(trace)[-1:] if trace else []
            key=(kind.__name__,*((frame.filename,frame.lineno) for frame in place))
            count=self.counts[key]=self.counts.get(key,0)+1
            if count>MAX_REPEATS: return
            text=private(''.join(traceback.format_exception(kind,value,trace)))
            if sys.stderr: sys.stderr.write(text)
            self.write(text)
            if count==1: self.caught.emit()
        except Exception:                   # reporting must never raise a second error
            pass

    def write(self,text):
        try:
            self.logs.mkdir(parents=True,exist_ok=True); path=self.logs/ERROR_LOG; _limit(path)
            with path.open('a',encoding='utf-8') as stream:
                stream.write(f'{MARK}{datetime.now():%Y-%m-%d %H:%M:%S}\n{text.rstrip()}\n')
        except OSError: pass

    def show_problem(self):
        if self.showing: return
        self.showing=True
        try: ProblemDialog(self.window,unexpected=True,logs=self.logs).exec()
        finally: self.showing=False
