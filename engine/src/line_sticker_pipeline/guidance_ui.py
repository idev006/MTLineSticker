"""Qt presentation adapter for the headless GuidanceSession."""
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QPen
from PySide6.QtWidgets import (QDialog, QLabel, QVBoxLayout, QHBoxLayout, QComboBox,
    QPushButton, QSpinBox, QDialogButtonBox, QMessageBox)
from .guidance_service import GuidanceSession
from .proof_colors import PROOF_COLORS, DEFAULT_PROOF_COLOR


def pixmap(array):
    h,w,c = array.shape
    fmt = QImage.Format_RGBA8888 if c == 4 else QImage.Format_RGB888
    return QPixmap.fromImage(QImage(array.data, w, h, array.strides[0], fmt).copy())


class ImageCanvas(QLabel):
    picked = Signal(int,int)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(300,340)
        self.picture = QPixmap()
        self.marks = []
        self.background = DEFAULT_PROOF_COLOR

    def set_image(self, array):
        self.picture = pixmap(array)
        self.update()

    def display_rect(self):
        if self.picture.isNull(): return None
        size = self.picture.size().scaled(self.size(), Qt.KeepAspectRatio)
        from PySide6.QtCore import QRect
        return QRect((self.width()-size.width())//2,(self.height()-size.height())//2,size.width(),size.height())

    def paintEvent(self,event):
        painter=QPainter(self)
        if self.background == 'Checkerboard':
            for y in range(0,self.height(),16):
                for x in range(0,self.width(),16):
                    painter.fillRect(x,y,16,16,QColor('#dddddd' if (x//16+y//16)%2 else '#aaaaaa'))
        else:
            painter.fillRect(self.rect(), QColor(PROOF_COLORS.get(self.background,self.background)))
        rect=self.display_rect()
        if rect is None: return
        painter.drawPixmap(rect,self.picture)
        for mark in self.marks:
            x,y,kind=mark[:3]
            radius=mark[3] if len(mark)>3 else 0
            px=rect.x()+int((x+.5)*rect.width()/self.picture.width())
            py=rect.y()+int((y+.5)*rect.height()/self.picture.height())
            painter.setPen(QPen(QColor('#ff3366' if kind=='protect' else '#00aaff'),2))
            rx=max(5,round(radius*rect.width()/self.picture.width()))
            ry=max(5,round(radius*rect.height()/self.picture.height()))
            painter.drawEllipse(px-rx,py-ry,2*rx,2*ry)

    def mousePressEvent(self,event):
        rect=self.display_rect()
        if event.button()==Qt.LeftButton and rect and rect.contains(event.position().toPoint()):
            x=int((event.position().x()-rect.x())*self.picture.width()/rect.width())
            y=int((event.position().y()-rect.y())*self.picture.height()/rect.height())
            self.picked.emit(min(x,self.picture.width()-1),min(y,self.picture.height()-1))

    def mouseMoveEvent(self,event):
        if event.buttons() & Qt.LeftButton:
            rect=self.display_rect()
            if rect and rect.contains(event.position().toPoint()):
                x=int((event.position().x()-rect.x())*self.picture.width()/rect.width())
                y=int((event.position().y()-rect.y())*self.picture.height()/rect.height())
                self.picked.emit(min(x,self.picture.width()-1),min(y,self.picture.height()-1))


class PreviewWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)

    def __init__(self, session, frame):
        super().__init__()
        self.session=session
        self.frame=frame

    def run(self):
        try: self.ready.emit(self.session.preview(self.frame))
        except Exception as exc: self.failed.emit(str(exc))


class BackgroundDialog(QDialog):
    def __init__(self, source, config, parent=None):
        super().__init__(parent)
        self.session=GuidanceSession(source,config)
        self.worker=None
        self.locked_target=False
        self.setWindowTitle(f'Background picker — {self.session.source.name}')
        self.resize(1000,650)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel(f'Sheet: {self.session.source}\n'
                               'Click background to sample. Click inside a trapped background area to remove it.\n'
                               'Protect preserves marked pixels during cleanup. It cannot restore areas outside the crop.'))
        row=QHBoxLayout()
        self.frame=QComboBox()
        self.frame.addItems([f'Sticker {i+1}' for i in range(len(self.session.crops))])
        self.kind=QComboBox(); self.kind.addItems(['Background','Protect'])
        self.scope=QComboBox(); self.scope.addItems(['frame','sheet','batch'])
        self.scope.setToolTip('Frame is safest. Sheet/batch color hints affect other stickers too.')
        self.radius=QSpinBox(); self.radius.setRange(0,30); self.radius.setValue(2)
        self.tolerance=QSpinBox(); self.tolerance.setRange(0,2147483647); self.tolerance.setValue(config.bg_tolerance)
        for label,widget in [('Frame',self.frame),('Tool',self.kind),('Scope',self.scope),('Radius',self.radius),('Shared tolerance',self.tolerance)]:
            row.addWidget(QLabel(label)); row.addWidget(widget)
        layout.addLayout(row)
        views=QHBoxLayout(); self.original=ImageCanvas(); self.result=ImageCanvas()
        views.addWidget(self.original); views.addWidget(self.result); layout.addLayout(views,1)
        self.info=QLabel(); layout.addWidget(self.info)
        controls=QHBoxLayout()
        self.undo=QPushButton('Undo last mark'); self.clear=QPushButton('Clear this frame')
        self.preview=QPushButton('Update preview'); self.bg=QComboBox(); self.bg.addItems(list(PROOF_COLORS))
        for w in (self.undo,self.clear,self.preview,self.bg): controls.addWidget(w)
        layout.addLayout(controls)
        self.buttons=QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addWidget(self.buttons)
        self.original.picked.connect(self.pick)
        self.frame.currentIndexChanged.connect(self.show_frame)
        self.undo.clicked.connect(self.undo_mark); self.clear.clicked.connect(self.clear_marks)
        self.preview.clicked.connect(self.update_preview)
        self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.reject)
        self.bg.currentTextChanged.connect(self.change_background)
        self.tolerance.valueChanged.connect(self.changed)
        self.show_frame()

    def changed(self):
        self.session.config.bg_tolerance=self.tolerance.value()
        self.info.setText('Preview is stale — click Update preview before Apply.')

    def show_frame(self):
        frame=self.frame.currentIndex()+1
        self.original.set_image(self.session.original(frame))
        crop=self.session.crops[frame-1]
        points=[p for p in self.session.config.background_guidance if p['source_sha256']==self.session.sha256 and p['frame_order']==frame]
        self.original.marks=[(p['x']-crop[0],p['y']-crop[1],p['kind'],p['radius']) for p in points]
        self.original.update()
        self.changed()

    def pick(self,x,y):
        try:
            p=self.session.add(self.frame.currentIndex()+1,x,y,self.scope.currentText(),self.kind.currentText().lower(),self.radius.value())
            self.show_frame()
            self.info.setText(f"{p['kind']} RGB {p['rgb']} at ({p['x']}, {p['y']}); preview stale")
        except ValueError as exc: QMessageBox.warning(self,'Sample',str(exc))

    def undo_mark(self): self.session.undo(); self.show_frame()
    def clear_marks(self): self.session.clear(self.frame.currentIndex()+1); self.show_frame()

    def change_background(self,value):
        self.result.background=PROOF_COLORS[value]; self.result.update()

    def update_preview(self):
        self.changed()
        self.set_busy(True)
        self.worker=PreviewWorker(self.session,self.frame.currentIndex()+1)
        self.worker.ready.connect(self.preview_ready)
        self.worker.failed.connect(lambda message: self.info.setText(message))
        self.worker.finished.connect(lambda: self.set_busy(False))
        self.worker.start()

    def preview_ready(self,array):
        self.result.set_image(array)
        self.info.setText('Preview updated. Inspect edges, text and decorations before Apply.')

    def set_busy(self,busy):
        for widget in (self.original,self.frame,self.kind,self.scope,self.radius,self.tolerance,self.undo,self.clear,self.preview,self.buttons):
            widget.setEnabled(not busy)
        if self.locked_target:
            self.frame.setEnabled(False); self.scope.setEnabled(False)

    def reject(self):
        if not self.worker or not self.worker.isRunning(): super().reject()

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning(): event.ignore()
        else: super().closeEvent(event)
