import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
import pytest
from test_mask_editor import sample
from line_sticker_pipeline.mask_editor import MaskSession
from line_sticker_pipeline.paint import PaintStroke


def test_selection_modes_empty_and_history(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path);before=s.rgba()
    a=[(40,40),(80,40),(80,80),(40,80)]
    s.polygon_selection(a);first=s.selection.copy()
    s.polygon_selection([(60,60),(90,60),(90,90),(60,90)],'add')
    assert s.selection.sum()>first.sum()
    s.polygon_selection(a,'intersect');assert np.array_equal(s.selection,first)
    s.polygon_selection(a,'subtract');assert s.selection_active and not s.selection.any()
    stroke=PaintStroke(s,[0,0,0],100,100,100,False);stroke.segment((50,50),(100,100))
    assert np.array_equal(s.rgba(),before)
    s.undo();s.undo();assert np.array_equal(s.selection,first)
    s.invert_selection();assert np.array_equal(s.selection,~first)
    s.clear_selection();assert not s.selection_active and np.all(s.selection_weights()==1)
    s.undo();assert s.selection_active


@pytest.mark.parametrize('mode',['paint','erase','restore'])
def test_feather_and_stroke_selection_limit(tmp_path,mode):
    path,_=sample(tmp_path);s=MaskSession(path)
    if mode=='restore':s.alpha[35:95,35:95]=0
    s.polygon_selection([(40,40),(80,40),(80,80),(40,80)]);s.set_feather(5)
    before=s.rgba();selection=s.selection.copy()
    stroke=PaintStroke(s,[0,0,0],100,50,100,False,mode)
    stroke.segment((60,60),(60,60));once=s.rgba()
    stroke.segment((60,60),(60,60));assert np.array_equal(s.rgba(),once)
    assert np.array_equal(s.rgba()[~selection],before[~selection])
    assert np.array_equal(s.selection,selection)
    center=abs(float(s.rgba()[50,50,0 if mode=='paint' else 3])-float(before[50,50,0 if mode=='paint' else 3]))
    edge=abs(float(s.rgba()[40,50,0 if mode=='paint' else 3])-float(before[40,50,0 if mode=='paint' else 3]))
    assert 0<edge<center
    s.undo();assert np.array_equal(s.rgba(),before) and np.array_equal(s.selection,selection)
    s.redo();assert np.array_equal(s.rgba(),once)


def test_eraser_hardness_and_new_stroke_buildup(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path)
    stroke=PaintStroke(s,[0,0,0],20,50,0,mode='erase');stroke.segment((45,45),(45,45))
    assert s.alpha[45,45]==128 and 128<s.alpha[45,50]<255
    stroke=PaintStroke(s,[0,0,0],20,50,0,mode='erase');stroke.segment((45,45),(45,45))
    assert s.alpha[45,45]==64


def test_polygon_on_transparent_pixels_and_save(tmp_path):
    path,_=sample(tmp_path);original=path.read_bytes();s=MaskSession(path)
    s.polygon_selection([(10,10),(20,10),(20,20),(10,20)])
    stroke=PaintStroke(s,[20,80,200],20,100,100,False);stroke.segment((15,15),(15,15))
    assert s.alpha[15,15]==255 and s.alpha[15,5]==0
    output=s.save();assert path.read_bytes()==original
    assert np.array_equal(MaskSession(output).rgba(),s.rgba())


@pytest.mark.parametrize('zoom',[1.21,3.01])
def test_native_lasso_polygon_and_eraser(tmp_path,zoom):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt,QPointF
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([])
    path,_=sample(tmp_path);d=MaskDialog(str(path));d.show();app.processEvents()
    d.view.set_zoom(zoom);d.view.centerOn(80,80);app.processEvents()
    def pos(x,y):return d.view.mapFromScene(QPointF(x+.5,y+.5))
    viewport=d.view.viewport()
    d.tool_buttons['Lasso'].setChecked(True)
    QTest.mousePress(viewport,Qt.LeftButton,Qt.NoModifier,pos(50,50))
    for x,y in [(90,50),(90,90),(50,90)]:QTest.mouseMove(viewport,pos(x,y))
    QTest.mouseRelease(viewport,Qt.LeftButton,Qt.NoModifier,pos(50,50))
    assert d.session.selection[70,70] and not d.session.selection[100,100]
    chosen=d.session.selection.copy()
    d.tool_buttons['Pick paint color'].setChecked(True)
    QTest.mouseClick(viewport,Qt.LeftButton,Qt.NoModifier,pos(70,70))
    assert d.view.tool=='Paint' and np.array_equal(d.session.selection,chosen)
    d.tool_buttons['Erase'].setChecked(True);d.paint_controls['opacity'].setValue(50)
    d.paint_controls['hardness'].setValue(100)
    QTest.mouseClick(viewport,Qt.LeftButton,Qt.NoModifier,pos(70,70))
    assert d.session.alpha[70,70]==128 and d.session.alpha[100,100]==255
    assert d.save_button.isEnabled()
    d.action(d.session.undo);assert not d.session.dirty
    d.tool_buttons['Polygon'].setChecked(True)
    for x,y in [(60,60),(80,60),(80,80)]:QTest.mouseClick(viewport,Qt.LeftButton,Qt.NoModifier,pos(x,y))
    QTest.keyClick(d.view,Qt.Key_Return)
    assert d.session.selection[65,70] and not d.view.path_points
    before=d.session.selection.copy()
    QTest.mouseClick(viewport,Qt.LeftButton,Qt.NoModifier,pos(40,40))
    QTest.keyClick(d.view,Qt.Key_Escape)
    assert not d.view.path_points and np.array_equal(d.session.selection,before)
    d.accept()
