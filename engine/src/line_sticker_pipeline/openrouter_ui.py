"""Settings window for the optional OpenRouter helper: key, model, connection test."""
import threading

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QCompleter, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from . import openrouter_client as client
from .thai_ui import thai_message

KEYS_PAGE = 'https://openrouter.ai/keys'
_requests = []              # see RequestWorker


class RequestWorker(QObject):
    """Runs one request outside the GUI thread.

    A Qt object must not be destroyed from its own signal or from another
    thread, so finished workers are released when the next one starts. The
    daemon thread lets the program exit while a request still waits.
    """
    completed=Signal(object)
    failed=Signal(str)

    def __init__(self,action):
        super().__init__(); self.action=action
        self.thread_=threading.Thread(target=self.run,daemon=True)
        _requests[:]=[worker for worker in _requests if worker.thread_.is_alive()]
        _requests.append(self)

    def start(self): self.thread_.start()

    def run(self):
        try: signal,value=self.completed,self.action()
        except Exception as exc: signal,value=self.failed,str(exc)
        try: signal.emit(value)
        except RuntimeError: pass           # the program is closing


def model_note(model):
    """Price and end date as one Thai line."""
    parts=[]
    try:
        price=[float(model['pricing'][key])*1_000_000 for key in ('prompt','completion')]
        parts.append('ฟรี' if not any(price) else f'ราคาต่อ 1 ล้านโทเคน: ส่ง ${price[0]:.2f} · รับ ${price[1]:.2f}')
    except (KeyError,TypeError,ValueError): pass
    if model.get('expiration_date'): parts.append(f'จะเลิกให้บริการ {model["expiration_date"]}')
    return ' · '.join(parts)


class OpenRouterDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent); self.setWindowTitle('ตั้งค่า OpenRouter'); self.setModal(True); self.setMinimumWidth(560)
        self.saved=client.saved_values(); self.models={}; self.worker=None
        layout=QVBoxLayout(self); layout.setContentsMargins(20,16,20,16); layout.setSpacing(12)
        layout.addWidget(self._text('ใช้เมื่อเปิดตัวช่วย AI เท่านั้น ถ้าไม่ใช้ AI ไม่ต้องตั้งค่าหน้านี้'))
        form=QFormLayout(); form.setRowWrapPolicy(QFormLayout.WrapAllRows); form.setVerticalSpacing(8); layout.addLayout(form)

        self.key=QLineEdit(); self.key.setEchoMode(QLineEdit.Password); self.key.setAccessibleName('API key')
        self.key.setPlaceholderText(f'มี key แล้ว (ลงท้าย {self.saved["api_key"][-4:]}) เว้นว่างไว้เพื่อใช้ต่อ'
                                    if self.saved['api_key'] else 'วาง key ที่ขึ้นต้นด้วย sk-or-')
        self.show_key=QCheckBox('แสดง key ที่พิมพ์')
        self.show_key.toggled.connect(lambda on:self.key.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password))
        self.get_key=QPushButton('ขอ key ที่เว็บ OpenRouter'); self.get_key.setToolTip(KEYS_PAGE)
        self.get_key.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(KEYS_PAGE)))
        form.addRow('1. API key',self.key); form.addRow(self._row(self.show_key,self.get_key))

        self.model=QComboBox(); self.model.setEditable(True); self.model.setInsertPolicy(QComboBox.NoInsert)
        self.model.setAccessibleName('โมเดล'); self.model.setMaxVisibleItems(16)
        self.model.completer().setFilterMode(Qt.MatchContains); self.model.completer().setCompletionMode(QCompleter.PopupCompletion)
        self.model.addItems(client.SUGGESTED_MODELS)
        self.model.setCurrentText(self.saved['model'] or client.SUGGESTED_MODELS[0])
        self.model.currentTextChanged.connect(self.describe_model)
        self.load_button=QPushButton('โหลดรายชื่อโมเดลที่อ่านภาพได้'); self.load_button.clicked.connect(self.load_models)
        form.addRow('2. โมเดล (พิมพ์บางส่วนของชื่อเพื่อค้นหา)',self.model)
        self.model_info=self._text(''); form.addRow(self.model_info); form.addRow(self._row(self.load_button))

        self.test_button=QPushButton('ทดสอบการเชื่อมต่อ'); self.test_button.clicked.connect(self.test)
        form.addRow('3. ตรวจก่อนใช้',self._row(self.test_button))
        self.status=self._text('การทดสอบไม่ส่งภาพและไม่มีค่าใช้จ่าย'); layout.addWidget(self.status)
        layout.addWidget(self._text('key เก็บไว้ในบัญชี Windows ของคุณ แยกจากโฟลเดอร์โปรแกรม จึงไม่ติดไปเมื่อส่งโปรแกรมให้ผู้อื่น '
                                    'อย่าส่ง key ให้ใคร'))
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        self.save_button=buttons.button(QDialogButtonBox.Save)
        self.delete_button=QPushButton('ลบ key'); self.delete_button.setEnabled(client.settings_path().is_file())
        self.delete_button.clicked.connect(self.delete)
        buttons.addButton(self.delete_button,QDialogButtonBox.DestructiveRole)
        for b in (self.get_key,self.load_button,self.test_button,self.delete_button,
                  buttons.button(QDialogButtonBox.Cancel)): b.setAutoDefault(False)
        self.save_button.setDefault(True)
        buttons.accepted.connect(self.save); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    @staticmethod
    def _text(text):
        label=QLabel(text); label.setWordWrap(True); return label

    @staticmethod
    def _row(*widgets):
        row=QHBoxLayout()
        for widget in widgets: row.addWidget(widget)
        row.addStretch(1); return row

    def values(self):
        return client.clean_values(self.key.text() or self.saved['api_key'],self.model.currentText())

    def describe_model(self,*_):
        name=self.model.currentText().strip(); found=self.models.get(name)
        if not self.models: self.model_info.setText('')
        elif found is None: self.model_info.setText('ไม่มีโมเดลชื่อนี้ในรายการ อาจพิมพ์ผิดหรือเลิกให้บริการแล้ว')
        elif not client.reads_images(found): self.model_info.setText('โมเดลนี้อ่านภาพไม่ได้ เลือกโมเดลอื่น')
        else: self.model_info.setText(model_note(found))

    def use_models(self,models):
        self.models={model['id']:model for model in models}
        current=self.model.currentText(); self.model.blockSignals(True); self.model.clear()
        self.model.addItems(sorted(name for name,model in self.models.items() if client.usable_for_review(model)))
        self.model.setCurrentText(current); self.model.blockSignals(False); self.describe_model()

    def request(self,action,done,message):
        self.status.setText(message); self.test_button.setEnabled(False); self.load_button.setEnabled(False)
        self.worker=RequestWorker(action)
        self.worker.completed.connect(done); self.worker.failed.connect(self.request_failed)
        self.worker.start()

    def request_done(self,message):
        self.worker=None; self.test_button.setEnabled(True); self.load_button.setEnabled(True); self.status.setText(message)

    def request_failed(self,message): self.request_done('ไม่สำเร็จ: '+thai_message(message))

    def load_models(self):
        def done(models):
            self.use_models(models)
            self.request_done(f'มีโมเดลที่อ่านภาพได้ {self.model.count()} รายการ พิมพ์ชื่อเพื่อค้นหา หรือกดลูกศรเพื่อเลือก')
        self.request(client.list_models,done,'กำลังโหลดรายชื่อโมเดล…')

    def test(self):
        try: values=self.values()
        except ValueError as exc: self.status.setText(thai_message(str(exc))); return
        def done(result):
            self.use_models(result['models']); found=self.models.get(values['model'])
            if found is None: text=f'key ใช้ได้ แต่ไม่มีโมเดล {values["model"]} แล้ว เลือกโมเดลอื่นจากรายการ'
            elif not client.reads_images(found): text=f'key ใช้ได้ แต่โมเดล {values["model"]} อ่านภาพไม่ได้ เลือกโมเดลอื่น'
            else:
                text='พร้อมใช้: key ถูกต้อง และโมเดลนี้อ่านภาพได้'
                left=result['limit_remaining']
                if left is not None: text+=f' · วงเงินของ key เหลือ ${left:.2f}'
                elif result['is_free_tier']: text+=' · บัญชีนี้ยังไม่เคยเติมเงิน โมเดลที่มีราคาอาจใช้ไม่ได้'
            self.request_done(text)
        self.request(lambda:client.check_connection(values['api_key']),done,'กำลังทดสอบ…')

    def save(self):
        try: values=self.values(); client.save_settings(**values)
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'บันทึกไม่สำเร็จ',thai_message(str(exc))); return
        old=client.legacy_settings_path()
        if old.is_file():
            answer=QMessageBox.question(self,'ลบไฟล์ key เดิม',
                f'บันทึกแล้ว โปรแกรมจะใช้ค่าใหม่นี้\n\nยังมีไฟล์เดิมที่เก็บ key อยู่ในโฟลเดอร์โปรแกรม:\n{old}\n\n'
                'ไฟล์นี้ไม่ได้ใช้แล้ว และอาจติดไปถ้าบีบอัดทั้งโฟลเดอร์ ลบไฟล์นี้ถาวรหรือไม่?',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.Yes)
            if answer==QMessageBox.Yes:
                try: old.unlink()
                except OSError as exc: QMessageBox.warning(self,'ลบไฟล์เดิมไม่ได้',str(exc))
        self.accept()

    def delete(self):
        answer=QMessageBox.question(self,'ลบ key','ลบ key และโมเดลที่บันทึกไว้ในเครื่องนี้หรือไม่? '
            'key ยังใช้ได้ที่ OpenRouter จนกว่าจะยกเลิกที่เว็บ',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        try: client.settings_path().unlink(missing_ok=True)
        except OSError as exc: QMessageBox.warning(self,'ลบไม่สำเร็จ',str(exc)); return
        self.accept()

    def done(self,result):
        if self.worker:                     # the request may still be waiting for the network
            self.worker.completed.disconnect(); self.worker.failed.disconnect(); self.worker=None
        super().done(result)
