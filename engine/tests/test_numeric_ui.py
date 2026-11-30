import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from line_sticker_pipeline.numeric_ui import NumericControl
from line_sticker_pipeline.batch_ui import SettingsForm
from line_sticker_pipeline.engine import EngineConfig

@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])

def test_numeric_sync_and_exact_input(app):
    c=NumericControl(0,100,'Strength'); changes=[]; c.valueChanged.connect(changes.append)
    c.slider.setValue(60); assert c.value()==60 and changes==[60]
    c.spin.setValue(21); assert c.slider.value()==21 and changes==[60,21]
    assert not c.slider.hasTracking() and not c.spin.keyboardTracking()
    c.setMaximum(1000); c.setValue(700); assert c.value()==c.slider.value()==700

def test_settings_loading_and_context(app):
    form=SettingsForm(); changes=[]; form.changed.connect(lambda *args:changes.append(args))
    form.display(EngineConfig(bg_tolerance=700))
    assert not changes and form.inputs['bg_tolerance'].value()==700
    assert not form.inputs['clean_edge_radius'].isEnabled()
    form.inputs['clean_edge_strength'].setValue(50)
    assert form.inputs['clean_edge_radius'].isEnabled()
    assert changes==[('clean_edge_strength',50)]
    assert form.values()['clean_edge_strength']==50

def test_explicit_step_buttons(app):
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    c=NumericControl(1,5,'Radius',' px'); c.show()
    assert not c.minus.isEnabled()
    QTest.mouseClick(c.plus,Qt.LeftButton); assert c.value()==2 and c.slider.value()==2
    QTest.mouseClick(c.minus,Qt.LeftButton); assert c.value()==1
    c.setValue(5); assert not c.plus.isEnabled()
    c.close()
