"""Native optional canvas-export adapter; rendering policy lives in canvas.py."""
from dataclasses import asdict
import json
from pathlib import Path
from PySide6.QtCore import QThread,Signal,QTimer,QSettings,QUrl
from PySide6.QtGui import QColor,QDesktopServices
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,
    QLabel,QComboBox,QSpinBox,QCheckBox,QPushButton,QColorDialog,QFileDialog,QMessageBox)
from .canvas import CanvasConfig,preview_canvas_with_layout,export_canvases
from .guidance_ui import ImageCanvas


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
        self.setWindowTitle('Prepare canvas from processed stickers'); self.resize(850,640)
        self.groups=groups; self.previous_scopes=previous_scopes or {}
        self.worker=None; self.result_path=None; self.color='#FFFFFF'
        self.settings=QSettings('MT','LineStickerStudio')
        layout=QVBoxLayout(self)
        info=QLabel('Optional export · uses latest processed / edited PNGs · originals stay unchanged.\nArtwork is centered horizontally and vertically, keeping its proportions.')
        info.setWordWrap(True); layout.addWidget(info)
        body=QHBoxLayout(); layout.addLayout(body,1)
        self.controls=QWidget(); form=QFormLayout(self.controls); body.addWidget(self.controls)
        self.scope=QComboBox(); self.scope.addItems(list(groups)); form.addRow('Apply to',self.scope)
        self.sample=QComboBox(); form.addRow('Preview sticker',self.sample)
        self.use_previous=QCheckBox('I understand these are previous results; use them for this export')
        self.use_previous.toggled.connect(self.schedule_preview); form.addRow(self.use_previous)
        self.width=QSpinBox(); self.height=QSpinBox(); self.margin=QSpinBox()
        for spin in (self.width,self.height): spin.setRange(1,4096); spin.setSuffix(' px')
        self.margin.setRange(0,2047); self.margin.setSuffix(' px')
        form.addRow('Canvas width',self.width); form.addRow('Canvas height',self.height); form.addRow('Minimum padding',self.margin)
        self.transparent=QCheckBox('Transparent background'); form.addRow(self.transparent)
        self.color_button=QPushButton(); self.color_button.clicked.connect(self.pick_color); form.addRow('Background color',self.color_button)
        self.upscale=QCheckBox('Fit artwork to safe area (scale up or down)'); form.addRow(self.upscale)
        self.upscale.setToolTip('Keep proportions and make the artwork as large as possible without crossing the minimum padding.')
        note=QLabel('Fit keeps the original proportions: one opposite pair reaches the padding; the other pair may be larger. No side may be smaller than the requested padding.\nTransparent padding is trimmed before centering. Custom output may not pass LINE checks.'); note.setWordWrap(True); form.addRow(note)
        preset=QPushButton('370 × 320 · transparent'); preset.clicked.connect(lambda:self.display(CanvasConfig())); form.addRow(preset)
        load=QPushButton('Load canvas preset…'); load.clicked.connect(self.load_preset); form.addRow(load)
        save=QPushButton('Save canvas preset…'); save.clicked.connect(self.save_preset); form.addRow(save)
        self.canvas=ImageCanvas(); self.canvas.background='Checkerboard'; body.addWidget(self.canvas,1)
        self.status=QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        buttons=QHBoxLayout(); layout.addLayout(buttons)
        self.export_button=QPushButton('Export new PNG set…'); self.export_button.clicked.connect(self.export); buttons.addWidget(self.export_button)
        self.open_button=QPushButton('Open export folder'); self.open_button.setEnabled(False); self.open_button.clicked.connect(self.open_result); buttons.addWidget(self.open_button)
        self.close_button=QPushButton('Close'); self.close_button.clicked.connect(self.reject); buttons.addWidget(self.close_button)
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
        self.use_previous.setToolTip(f'Latest run status: {previous}. These PNGs belong to an earlier successful run.' if previous else '')
        self.schedule_preview()

    def schedule_preview(self,*args):
        self.color_button.setEnabled(not self.transparent.isChecked())
        self.timer.start()

    def update_preview(self):
        if self.worker and self.worker.isRunning(): return
        try:
            config=self.config(); source=self.sample.currentData()
            if not source: raise ValueError('No processed stickers in this scope')
            rgba,layout=preview_canvas_with_layout(source,config)
            self.canvas.set_image(rgba)
            p=layout['padding']
            previous=self.previous_scopes.get(self.scope.currentText())
            warning=f'\nPrevious results ({previous}). Confirm above to export.' if previous else ''
            self.status.setText(f"{len(self.sources())} stickers · canvas {config.width} × {config.height} px · artwork {layout['artwork_width']} × {layout['artwork_height']} px\nPadding L {p['left']} · T {p['top']} · R {p['right']} · B {p['bottom']} px · centered X / Y{warning}")
            self.export_button.setEnabled(not previous or self.use_previous.isChecked())
        except (ValueError,OSError) as exc:
            self.status.setText(str(exc)); self.export_button.setEnabled(False); self.canvas.clear(); self.canvas.picture=type(self.canvas.picture)(); self.canvas.update()

    def pick_color(self):
        color=QColorDialog.getColor(QColor(self.color),self,'Canvas background color')
        if color.isValid(): self.color=color.name(); self.color_button.setText(self.color); self.schedule_preview()

    def load_preset(self):
        path,_=QFileDialog.getOpenFileName(self,'Load canvas preset','','JSON (*.json)')
        if path:
            try: self.display(CanvasConfig.load(path))
            except (ValueError,OSError,TypeError) as exc: QMessageBox.warning(self,'Invalid preset',str(exc))

    def save_preset(self):
        try: config=self.config()
        except ValueError as exc: QMessageBox.warning(self,'Invalid canvas',str(exc)); return
        path,_=QFileDialog.getSaveFileName(self,'Save canvas preset','canvas-preset.json','JSON (*.json)')
        if path:
            try: config.save(path)
            except (ValueError,OSError) as exc: QMessageBox.warning(self,'Cannot save preset',str(exc))

    def export(self):
        if self.previous_scopes.get(self.scope.currentText()) and not self.use_previous.isChecked():
            QMessageBox.warning(self,'Previous results','Confirm that you want to export previous results.'); return
        try: config=self.config()
        except ValueError as exc: QMessageBox.warning(self,'Invalid canvas',str(exc)); return
        destination=QFileDialog.getExistingDirectory(self,'Choose canvas export parent folder')
        if not destination: return
        self.settings.setValue('canvas/config',json.dumps(asdict(config)))
        self.controls.setEnabled(False); self.export_button.setEnabled(False); self.close_button.setEnabled(False)
        self.status.setText(f'Exporting {len(self.sources())} stickers…')
        self.worker=CanvasExportWorker(list(self.sources()),destination,config,self)
        self.worker.ready.connect(self.export_ready); self.worker.failed.connect(self.export_failed)
        self.worker.finished.connect(self.export_finished); self.worker.start()

    def export_ready(self,path):
        self.result_path=path; self.open_button.setEnabled(True)
        self.status.setText('Saved: '+str(path)+'\nLINE technical results are recorded in manifest.json; visual review is still required.')

    def export_failed(self,message): self.status.setText('Export failed: '+message)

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
