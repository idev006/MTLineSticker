"""Reusable presentation-only scalar control with precise keyboard input."""
from PySide6.QtCore import Qt, Signal, QLocale
from PySide6.QtWidgets import QWidget, QHBoxLayout, QSlider, QSpinBox, QPushButton, QAbstractSpinBox, QComboBox


class FocusSlider(QSlider):
    def wheelEvent(self,event):
        if self.hasFocus(): super().wheelEvent(event)
        else: event.ignore()


class FocusSpin(QSpinBox):
    def wheelEvent(self,event):
        if self.hasFocus(): super().wheelEvent(event)
        else: event.ignore()


class FocusCombo(QComboBox):
    """Scrolling the panel over a closed list must not change the setting."""
    def __init__(self,*args):
        super().__init__(*args); self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self,event):
        if self.hasFocus(): super().wheelEvent(event)
        else: event.ignore()


class NumericControl(QWidget):
    valueChanged=Signal(int)

    def __init__(self,low,high,name,suffix=''):
        super().__init__()
        layout=QHBoxLayout(self); layout.setContentsMargins(0,0,0,0)
        self.slider=FocusSlider(Qt.Horizontal); self.slider.setRange(low,high)
        self.slider.setTracking(False); self.slider.setFocusPolicy(Qt.StrongFocus)
        self.slider.setPageStep(max(1,(high-low)//10))
        self.spin=FocusSpin(); self.spin.setLocale(QLocale.c()); self.spin.setRange(low,high); self.spin.setSuffix(suffix)
        self.spin.setKeyboardTracking(False); self.spin.setFocusPolicy(Qt.StrongFocus)
        self.spin.setMinimumWidth(78)
        self.spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.minus=QPushButton('−'); self.plus=QPushButton('+')
        for control,label in ((self.minus,'ลด'),(self.plus,'เพิ่ม')):
            control.setFixedSize(30,32)

            control.setAccessibleName(label+' '+name)
            control.setToolTip(f'{label} {name} · ช่วง {low}–{high}{suffix}')
        self.minus.clicked.connect(self.spin.stepDown); self.plus.clicked.connect(self.spin.stepUp)
        self.slider.setAccessibleName(name+' แถบเลื่อน'); self.spin.setAccessibleName(name+' ค่าที่แน่นอน')
        layout.addWidget(self.slider,1); layout.addWidget(self.minus); layout.addWidget(self.spin); layout.addWidget(self.plus)
        self.slider.valueChanged.connect(self.spin.setValue)
        self.spin.valueChanged.connect(self.changed)
        self.setFocusProxy(self.spin)
        self.update_buttons()

    def update_buttons(self):
        self.minus.setEnabled(self.value()>self.spin.minimum())
        self.plus.setEnabled(self.value()<self.spin.maximum())

    def changed(self,value):
        self.slider.setValue(value); self.update_buttons(); self.valueChanged.emit(value)
    def value(self): return self.spin.value()
    def setValue(self,value): self.spin.setValue(value)
    def maximum(self): return self.spin.maximum()
    def setMaximum(self,value):
        self.slider.setMaximum(value); self.spin.setMaximum(value); self.update_buttons()
