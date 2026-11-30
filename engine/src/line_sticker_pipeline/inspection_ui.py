"""Read-only zoom/pan and proofing tools for exported stickers."""
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QTimer, QRectF
from PySide6.QtGui import QPixmap, QColor, QPainter, QShortcut, QKeySequence
from PySide6.QtWidgets import (QDialog, QGraphicsView, QGraphicsScene, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QComboBox, QColorDialog, QCheckBox)
from .proof_colors import PROOF_COLORS, DEFAULT_PROOF_COLOR
from .window_fit import fit_to_screen


class InspectionView(QGraphicsView):
    zoomChanged=Signal(float)
    viewChanged=Signal()

    def __init__(self,picture,background=DEFAULT_PROOF_COLOR,parent=None):
        super().__init__(parent)
        self.picture=picture; self.background=background; self.fit_mode=True
        self.changing_view=False
        scene=QGraphicsScene(self); self.setScene(scene)
        self.image_item=scene.addPixmap(picture)
        scene.setSceneRect(QRectF(picture.rect()))
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setRenderHint(QPainter.SmoothPixmapTransform,False)
        self.setFocusPolicy(Qt.StrongFocus)

    def drawBackground(self,painter,rect):
        if self.background=='Checkerboard':
            painter.fillRect(rect,QColor('#DDDDDD'))
            size=16
            for y in range(int(rect.top())//size*size,int(rect.bottom())+size,size):
                for x in range(int(rect.left())//size*size,int(rect.right())+size,size):
                    if (x//size+y//size)%2: painter.fillRect(QRectF(x,y,size,size),QColor('#AAAAAA'))
        else: painter.fillRect(rect,QColor(PROOF_COLORS.get(self.background,self.background)))

    def set_zoom(self,factor):
        self.fit_mode=False
        factor=max(.1,min(16.0,factor))
        self.changing_view=True
        try: self.scale(factor/self.transform().m11(),factor/self.transform().m11())
        finally: self.changing_view=False
        self.zoomChanged.emit(self.transform().m11())
        self.viewChanged.emit()

    def zoom_by(self,multiplier): self.set_zoom(self.transform().m11()*multiplier)

    def fit_image(self):
        self.fit_mode=True
        self.changing_view=True
        try:
            # Fit the full canvas, not QGraphicsPixmapItem's alpha-dependent shape.
            if not self.picture.isNull(): self.fitInView(QRectF(self.picture.rect()),Qt.KeepAspectRatio)
        finally: self.changing_view=False
        self.zoomChanged.emit(self.transform().m11())
        self.viewChanged.emit()

    def wheelEvent(self,event):
        if event.modifiers() & Qt.ControlModifier:
            delta=event.angleDelta().y() or event.pixelDelta().y()
            if delta: self.zoom_by(1.2**(delta/120))
            event.accept()
        else: super().wheelEvent(event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.fit_mode: self.fit_image()

    def scrollContentsBy(self,dx,dy):
        super().scrollContentsBy(dx,dy)
        if not self.changing_view: self.viewChanged.emit()


class InspectionDialog(QDialog):
    def __init__(self,path,background=DEFAULT_PROOF_COLOR,parent=None):
        super().__init__(parent)
        self.setWindowTitle(Path(path).name+' — ดูสติกเกอร์')
        fit_to_screen(self,920,760)
        picture=QPixmap(path)
        self.view=InspectionView(picture,background)
        layout=QVBoxLayout(self); toolbar=QHBoxLayout(); layout.addLayout(toolbar)
        for title,callback in [('−',lambda:self.view.zoom_by(1/1.2)),('+',lambda:self.view.zoom_by(1.2)),
                               ('พอดีจอ',self.view.fit_image),('100%',lambda:self.view.set_zoom(1.0))]:
            b=QPushButton(title); b.clicked.connect(callback); toolbar.addWidget(b)
        self.percent=QLabel(); toolbar.addWidget(self.percent)
        self.view.zoomChanged.connect(lambda factor:self.percent.setText(f'{factor*100:.0f}%'))
        toolbar.addStretch()
        self.colors=QComboBox(); self.colors.addItems([*PROOF_COLORS,'กำหนดเอง…'])
        initial=next((name for name,value in PROOF_COLORS.items() if value==background),'กำหนดเอง…')
        self.colors.setCurrentText(initial); self.colors.currentTextChanged.connect(self.change_color)
        toolbar.addWidget(QLabel('พื้นหลัง')); toolbar.addWidget(self.colors)
        self.smooth=QCheckBox('แสดงผลแบบนุ่ม'); self.smooth.toggled.connect(self.set_smooth); toolbar.addWidget(self.smooth)
        layout.addWidget(self.view,1)
        layout.addWidget(QLabel(f'{picture.width()} × {picture.height()} px · Ctrl+ล้อเมาส์: ซูม · ลาก: เลื่อนภาพ · '
                               'Ctrl+0: พอดีจอ · Ctrl+1: 100% · Esc: ปิด'))
        layout.addWidget(QLabel('ดูได้อย่างเดียว พื้นหลังและการแสดงผลแบบนุ่มไม่เปลี่ยนไฟล์ PNG'))
        QShortcut(QKeySequence('Ctrl+0'),self,activated=self.view.fit_image)
        QShortcut(QKeySequence('Ctrl+1'),self,activated=lambda:self.view.set_zoom(1.0))
        QTimer.singleShot(0,self.view.fit_image)

    def change_color(self,text):
        if text=='กำหนดเอง…':
            color=QColorDialog.getColor(QColor(DEFAULT_PROOF_COLOR),self,'พื้นหลังสำหรับตรวจ')
            if not color.isValid(): return
            self.view.background=color.name()
        else: self.view.background=PROOF_COLORS[text]
        self.view.viewport().update()

    def set_smooth(self,enabled):
        self.view.image_item.setTransformationMode(Qt.SmoothTransformation if enabled else Qt.FastTransformation)
        self.view.setRenderHint(QPainter.SmoothPixmapTransform,enabled)
