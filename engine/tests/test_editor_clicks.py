import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QPointF
from PySide6.QtTest import QTest
from PIL import Image,ImageDraw
from line_sticker_pipeline.mask_editor_ui import MaskDialog

@pytest.mark.parametrize('zoom',[1.21,3.01,8.0])
def test_viewport_selection_and_tolerance(tmp_path,zoom):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'01.png'
    im=Image.new('RGBA',(370,320)); draw=ImageDraw.Draw(im)
    draw.rectangle((60,60,89,119),fill=(200,100,20,255))
    draw.rectangle((90,60,119,119),fill=(220,100,20,255))
    im.save(path,dpi=(72,72))
    d=MaskDialog(str(path)); d.show(); app.processEvents()
    d.tool_controls['tolerance'].setValue(0)
    d.view.set_zoom(zoom); d.view.centerOn(80,80); app.processEvents()
    point=d.view.mapFromScene(QPointF(80.5,80.5))
    QTest.mouseClick(d.view.viewport(),Qt.LeftButton,Qt.NoModifier,point)
    assert d.session.selection.sum()==1800
    assert 'สีต้นทาง #C86414' in d.click_note.text()
    assert d.replace_button.isEnabled()
    d.tool_controls['tolerance'].setValue(25)
    assert d.session.selection.sum()==3600
    d.target_color=[10,20,30]; d.color_preview.setChecked(True)
    assert not d.session.dirty
    QTest.mouseClick(d.replace_button,Qt.LeftButton)
    assert d.session.rgb[80,80].tolist()==[10,20,30]
    assert d.session.alpha[80,80]==255 and d.save_button.isEnabled()
    d.action(d.session.undo)
    assert not d.session.dirty
    d.view.centerOn(30,30); app.processEvents()
    point=d.view.mapFromScene(QPointF(30.5,30.5))
    QTest.mouseClick(d.view.viewport(),Qt.LeftButton,Qt.NoModifier,point)
    assert not d.session.selection.any() and 'โปร่งใส' in d.click_note.text()
    assert not d.replace_button.isEnabled()
    d.clear_selection(); d.tool_controls['tolerance'].setValue(40)
    assert not d.session.selection.any()
    d.accept()

def test_explicit_remove_scope_and_preview(tmp_path):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'01.png'
    im=Image.new('RGBA',(370,320)); draw=ImageDraw.Draw(im)
    draw.rectangle((60,60,89,89),fill=(200,100,20,255))
    draw.rectangle((110,110,139,139),fill=(200,100,20,255))
    im.save(path,dpi=(72,72)); original=path.read_bytes()
    d=MaskDialog(str(path)); d.show(); app.processEvents()
    d.operation.setCurrentIndex(d.operation.findData('remove'))
    assert d.color_button.isHidden() and not d.transparent_target.isHidden()
    assert not d.apply_button.isEnabled()
    point=d.view.mapFromScene(QPointF(70.5,70.5))
    QTest.mouseClick(d.view.viewport(),Qt.LeftButton,Qt.NoModifier,point)
    assert d.session.selection.sum()==900 and '#C86414' in d.source_color.text()
    d.scope.setCurrentIndex(1); assert d.session.selection.sum()==1800
    d.color_preview.setChecked(True)
    assert not d.session.dirty and d.session.alpha[70,70]==255
    assert d.view.image_item.pixmap().toImage().pixelColor(70,70).alpha()==0
    QTest.mouseClick(d.apply_button,Qt.LeftButton)
    assert d.session.alpha[70,70]==0 and d.session.alpha[120,120]==0
    assert path.read_bytes()==original
    d.action(d.session.undo); assert not d.session.dirty
    d.operation.setCurrentIndex(d.operation.findData('replace'))
    assert not d.color_button.isHidden() and d.transparent_target.isHidden()
    assert not d.session.selection.any() and not d.replace_button.isEnabled()
    d.accept()

def test_save_and_next(tmp_path):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'01.png'; im=Image.new('RGBA',(370,320)); draw=ImageDraw.Draw(im)
    draw.rectangle((30,30,300,280),fill=(200,100,20,255)); im.save(path,dpi=(72,72))
    d=MaskDialog(str(path),position=1,total=2)
    d.session.checkpoint(); d.session.brush((60,60),(65,65),2)
    d.navigate(1,True)
    assert d.navigation==1 and d.output is not None
    assert path.exists()
