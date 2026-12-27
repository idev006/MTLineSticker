"""Native optional canvas-export adapter; rendering policy lives in canvas.py."""
from dataclasses import asdict
import json
from pathlib import Path
from PySide6.QtCore import QThread,Signal,QTimer,QUrl
from PySide6.QtGui import QColor,QDesktopServices
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,
    QLabel,QComboBox,QSpinBox,QCheckBox,QPushButton,QColorDialog,QFileDialog,QMessageBox)
from .canvas import CanvasConfig,preview_canvas_with_layout,export_canvases
from .guidance_ui import ImageCanvas
from .app_settings import open_settings
from .thai_ui import thai_message
from .window_fit import fit_to_screen


class CanvasExportWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self,sources,destination,config,parent=None):
        super().__init__(parent); self.sources=sources; self.destination=destination; self.config=config
    def run(self):
        try: self.ready.emit(export_canvases(self.sources,self.destination,self.config))
        except Exception as exc: self.failed.emit(str(exc))


class CanvasDialog(QDialog):
    def __init__(self,groups,parent=None,previous_scopes=None):
        super().__init__(parent)
        self.setWindowTitle('เตรียมผืนภาพจากสติกเกอร์ที่ประมวลผลแล้ว'); fit_to_screen(self,850,640)
        self.groups=groups; self.previous_scopes=previous_scopes or {}
        self.worker=None; self.result_path=None; self.color='#FFFFFF'
        self.settings=open_settings()
        layout=QVBoxLayout(self)
        info=QLabel('การส่งออกเพิ่มเติม · ใช้ PNG ล่าสุดที่ประมวลผลหรือแก้แล้ว · ไฟล์เดิมไม่เปลี่ยน\nวางตัวงานกึ่งกลางทั้งแนวนอนและแนวตั้ง โดยคงสัดส่วนเดิม')
        info.setWordWrap(True); layout.addWidget(info)
        body=QHBoxLayout(); layout.addLayout(body,1)
        self.controls=QWidget(); form=QFormLayout(self.controls); body.addWidget(self.controls)
        self.scope=QComboBox(); self.scope.addItems(list(groups)); form.addRow('ใช้กับ',self.scope)
        self.sample=QComboBox(); form.addRow('สติกเกอร์ตัวอย่าง',self.sample)
        self.use_previous=QCheckBox('ฉันเข้าใจว่านี่เป็นผลครั้งก่อน และต้องการใช้ส่งออกครั้งนี้')
        self.use_previous.toggled.connect(self.schedule_preview); form.addRow(self.use_previous)
        self.width=QSpinBox(); self.height=QSpinBox(); self.margin=QSpinBox()
        for spin in (self.width,self.height): spin.setRange(1,4096); spin.setSuffix(' px')
        self.margin.setRange(0,2047); self.margin.setSuffix(' px')
        form.addRow('ความกว้างผืนภาพ',self.width); form.addRow('ความสูงผืนภาพ',self.height); form.addRow('ระยะขอบขั้นต่ำ',self.margin)
        self.transparent=QCheckBox('พื้นหลังโปร่งใส'); form.addRow(self.transparent)
        self.color_button=QPushButton(); self.color_button.clicked.connect(self.pick_color); form.addRow('สีพื้นหลัง',self.color_button)
        self.upscale=QCheckBox('ปรับขนาดตัวงานให้พอดีพื้นที่ปลอดภัย (ขยายหรือย่อ)'); form.addRow(self.upscale)
        self.upscale.setToolTip('คงสัดส่วน และขยายตัวงานให้ใหญ่ที่สุดโดยไม่ล้ำระยะขอบขั้นต่ำ')
        note=QLabel('การปรับให้พอดีคงสัดส่วนเดิม ขอบด้านตรงข้ามคู่หนึ่งจะชนระยะขอบ อีกคู่อาจเว้นมากกว่า ไม่มีด้านใดน้อยกว่าระยะขอบที่กำหนด\nตัดขอบโปร่งใสออกก่อนจัดกึ่งกลาง ขนาดที่กำหนดเองอาจไม่ผ่านเกณฑ์ของ LINE'); note.setWordWrap(True); form.addRow(note)
        presets=QHBoxLayout()
        for text,config,tip in (('สติกเกอร์ 370 × 320',CanvasConfig(),'ขนาดสูงสุดของสติกเกอร์ LINE ขอบ 10 px'),
                                ('ภาพหลัก 240 × 240',CanvasConfig(240,240,10),'ภาพหลักของชุด เลือกสติกเกอร์ 1 ดวงเป็นตัวอย่าง'),
                                ('แท็บ 96 × 74',CanvasConfig(96,74,2),'ไอคอนแท็บห้องแชต ตรวจขนาดโดยไม่บังคับขอบ 10 px')):
            preset=QPushButton(text); preset.setToolTip(tip+' · พื้นโปร่งใส')
            preset.clicked.connect(lambda _=False,c=config:self.display(c)); presets.addWidget(preset)
        form.addRow(presets)
        load=QPushButton('โหลดค่าผืนภาพ…'); load.clicked.connect(self.load_preset); form.addRow(load)
        save=QPushButton('บันทึกค่าผืนภาพ…'); save.clicked.connect(self.save_preset); form.addRow(save)
        self.canvas=ImageCanvas(); self.canvas.background='Checkerboard'; body.addWidget(self.canvas,1)
        self.status=QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        buttons=QHBoxLayout(); layout.addLayout(buttons)
        self.export_button=QPushButton('ส่งออกชุด PNG ใหม่…'); self.export_button.clicked.connect(self.export); buttons.addWidget(self.export_button)
        self.open_button=QPushButton('เปิดโฟลเดอร์ที่ส่งออก'); self.open_button.setEnabled(False); self.open_button.clicked.connect(self.open_result); buttons.addWidget(self.open_button)
        self.close_button=QPushButton('ปิด'); self.close_button.clicked.connect(self.reject); buttons.addWidget(self.close_button)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(180); self.timer.timeout.connect(self.update_preview)
        for spin in (self.width,self.height,self.margin): spin.valueChanged.connect(self.schedule_preview)
        self.transparent.toggled.connect(self.schedule_preview); self.upscale.toggled.connect(self.schedule_preview)
        self.sample.currentIndexChanged.connect(self.schedule_preview); self.scope.currentIndexChanged.connect(self.change_scope)
        try:
            config=CanvasConfig(**json.loads(self.settings.value('canvas/config','{}'))); config.validate()
        except (ValueError,TypeError): config=CanvasConfig()
        self.display(config); self.change_scope()

    def config(self):
        config=CanvasConfig(self.width.value(),self.height.value(),self.margin.value(),
                            'transparent' if self.transparent.isChecked() else self.color,self.upscale.isChecked())
        config.validate(); return config

    def display(self,config):
        self.width.setValue(config.width); self.height.setValue(config.height); self.margin.setValue(config.margin)
        self.transparent.setChecked(config.background=='transparent'); self.upscale.setChecked(config.upscale)
        if config.background!='transparent': self.color=config.background
        self.color_button.setText(self.color); self.schedule_preview()

    def sources(self): return self.groups[self.scope.currentText()]

    def change_scope(self):
        self.sample.clear()
        for index,path in enumerate(self.sources(),1): self.sample.addItem(f'{index:02d} · {Path(path).name}',path)
        previous=self.previous_scopes.get(self.scope.currentText())
        self.use_previous.setChecked(False)
        self.use_previous.setVisible(bool(previous))
        self.use_previous.setToolTip(f'สถานะการประมวลผลล่าสุด: {previous} PNG เหล่านี้มาจากการประมวลผลที่สำเร็จครั้งก่อน' if previous else '')
        self.schedule_preview()

    def schedule_preview(self,*args):
        self.color_button.setEnabled(not self.transparent.isChecked())
        self.timer.start()

    def update_preview(self):
        if self.worker and self.worker.isRunning(): return
        try:
            config=self.config(); source=self.sample.currentData()
            if not source: raise ValueError('ไม่มีสติกเกอร์ที่ประมวลผลแล้วในขอบเขตนี้')
            rgba,layout=preview_canvas_with_layout(source,config)
            self.canvas.set_image(rgba)
            p=layout['padding']
            previous=self.previous_scopes.get(self.scope.currentText())
            warning=f'\nผลครั้งก่อน ({previous}) ติ๊กยืนยันด้านบนก่อนส่งออก' if previous else ''
            self.status.setText(f"สติกเกอร์ {len(self.sources())} ดวง · ผืนภาพ {config.width} × {config.height} px · ตัวงาน {layout['artwork_width']} × {layout['artwork_height']} px\nระยะขอบ ซ้าย {p['left']} · บน {p['top']} · ขวา {p['right']} · ล่าง {p['bottom']} px · กึ่งกลางทั้งสองแนว{warning}")
            self.export_button.setEnabled(not previous or self.use_previous.isChecked())
        except (ValueError,OSError) as exc:
            self.status.setText(str(exc)); self.export_button.setEnabled(False); self.canvas.clear(); self.canvas.picture=type(self.canvas.picture)(); self.canvas.update()

    def pick_color(self):
        color=QColorDialog.getColor(QColor(self.color),self,'สีพื้นหลังผืนภาพ')
        if color.isValid(): self.color=color.name(); self.color_button.setText(self.color); self.schedule_preview()

    def load_preset(self):
        path,_=QFileDialog.getOpenFileName(self,'โหลดค่าผืนภาพ','','JSON (*.json)')
        if path:
            try: self.display(CanvasConfig.load(path))
            except (ValueError,OSError,TypeError) as exc: QMessageBox.warning(self,'ไฟล์ค่าไม่ถูกต้อง',thai_message(str(exc)))

    def save_preset(self):
        try: config=self.config()
        except ValueError as exc: QMessageBox.warning(self,'ค่าผืนภาพไม่ถูกต้อง',thai_message(str(exc))); return
        path,_=QFileDialog.getSaveFileName(self,'บันทึกค่าผืนภาพ','canvas-preset.json','JSON (*.json)')
        if path:
            try: config.save(path)
            except (ValueError,OSError) as exc: QMessageBox.warning(self,'บันทึกค่าไม่ได้',thai_message(str(exc)))

    def export(self):
        if self.previous_scopes.get(self.scope.currentText()) and not self.use_previous.isChecked():
            QMessageBox.warning(self,'ผลครั้งก่อน','ติ๊กยืนยันว่าต้องการส่งออกผลครั้งก่อน'); return
        try: config=self.config()
        except ValueError as exc: QMessageBox.warning(self,'ค่าผืนภาพไม่ถูกต้อง',thai_message(str(exc))); return
        destination=QFileDialog.getExistingDirectory(self,'เลือกโฟลเดอร์สำหรับส่งออกผืนภาพ')
        if not destination: return
        self.settings.setValue('canvas/config',json.dumps(asdict(config)))
        self.controls.setEnabled(False); self.export_button.setEnabled(False); self.close_button.setEnabled(False)
        self.status.setText(f'กำลังส่งออกสติกเกอร์ {len(self.sources())} ดวง…')
        self.worker=CanvasExportWorker(list(self.sources()),destination,config,self)
        self.worker.ready.connect(self.export_ready); self.worker.failed.connect(self.export_failed)
        self.worker.finished.connect(self.export_finished); self.worker.start()

    def export_ready(self,path):
        self.result_path=path; self.open_button.setEnabled(True)
        self.status.setText('บันทึกแล้ว: '+str(path)+'\nผลตรวจเทคนิคตามเกณฑ์ LINE บันทึกไว้ใน manifest.json ยังต้องตรวจด้วยตา')

    def export_failed(self,message): self.status.setText('ส่งออกไม่สำเร็จ: '+thai_message(message))

    def export_finished(self):
        self.controls.setEnabled(True); self.close_button.setEnabled(True); self.schedule_preview()

    def open_result(self):
        if self.result_path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result_path)))

    def reject(self):
        if self.worker and self.worker.isRunning(): return
        super().reject()

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning(): event.ignore()
        else: super().closeEvent(event)
