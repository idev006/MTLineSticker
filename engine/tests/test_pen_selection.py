import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
import pytest
from test_mask_editor import sample
from line_sticker_pipeline.mask_editor import MaskSession


def nodes():
    return [[(40,40),(40,40),(60,10)],[(100,40),(80,10),(100,40)],[(100,100),(100,100),(100,100)],[(40,100),(40,100),(40,40)]]


def test_curve_selection_preserves_pixels_and_undo(tmp_path):
    path,_=sample(tmp_path);s=MaskSession(path);before=s.rgba()
    s.pen_selection(nodes());assert s.selection[25,70] and not s.selection[10,70]
    assert np.array_equal(s.rgba(),before)
    selected=s.selection.copy();s.erase_selection()
    assert np.array_equal(s.rgba()[~selected],before[~selected])
    s.undo();assert np.array_equal(s.rgba(),before) and np.array_equal(s.selection,selected)
    s.pen_selection(nodes(),'subtract');assert s.selection_active and not s.selection.any()
    s.undo();assert np.array_equal(s.selection,selected)


@pytest.mark.parametrize('bad',[[],[[(0,0)]*3]*3,[[(float('nan'),0)]*3]*3])
def test_invalid_path_is_atomic(tmp_path,bad):
    path,_=sample(tmp_path);s=MaskSession(path)
    with pytest.raises(ValueError):s.pen_selection(bad)
    assert not s.undo_stack and not s.selection_active


@pytest.mark.parametrize('zoom',[1.21,3.01])
def test_pen_native_drag_finish_cancel(tmp_path,zoom):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt,QPointF
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([])
    path,_=sample(tmp_path);d=MaskDialog(str(path));d.show();app.processEvents()
    d.view.set_zoom(zoom);d.view.centerOn(80,80);app.processEvents()
    d.tool_buttons['Pen'].setChecked(True);vp=d.view.viewport()
    def pos(x,y):return d.view.mapFromScene(QPointF(x+.5,y+.5))
    QTest.mousePress(vp,Qt.LeftButton,Qt.NoModifier,pos(40,40))
    QTest.mouseMove(vp,pos(60,20));QTest.mouseRelease(vp,Qt.LeftButton,Qt.NoModifier,pos(60,20))
    assert d.view.pen_nodes[0][2]!=d.view.pen_nodes[0][0]
    for x,y in [(100,40),(100,100),(40,100)]:QTest.mouseClick(vp,Qt.LeftButton,Qt.NoModifier,pos(x,y))
    QTest.keyClick(d.view,Qt.Key_Backspace);assert len(d.view.pen_nodes)==3
    QTest.mouseClick(vp,Qt.LeftButton,Qt.NoModifier,pos(40,100))
    QTest.keyClick(d.view,Qt.Key_Return)
    assert d.session.selection[70,70] and not d.session.dirty and not d.view.pen_nodes
    previous=d.session.selection.copy()
    QTest.mouseClick(vp,Qt.LeftButton,Qt.NoModifier,pos(40,40));QTest.keyClick(d.view,Qt.Key_Escape)
    assert not d.view.pen_nodes and np.array_equal(previous,d.session.selection)
    d.accept()

@pytest.mark.parametrize('zoom',[1.21,3.01])
def test_polygon_edit_handles_history_and_pan(tmp_path,zoom):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt,QPointF
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([])
    path,_=sample(tmp_path);d=MaskDialog(str(path));d.show();app.processEvents()
    d.view.set_zoom(zoom);d.view.centerOn(80,80);app.processEvents()
    d.tool_buttons['Pen'].setChecked(True);d.pen_mode.setCurrentIndex(d.pen_mode.findData('Polygon'));vp=d.view.viewport()
    def pos(x,y):return d.view.mapFromScene(QPointF(x+.5,y+.5))
    def drag(a,b):
        QTest.mousePress(vp,Qt.LeftButton,Qt.NoModifier,pos(*a));QTest.mouseMove(vp,pos(*b));QTest.mouseRelease(vp,Qt.LeftButton,Qt.NoModifier,pos(*b))
    drag((40,40),(60,20))
    assert len(set(d.view.pen_nodes[0]))==1
    for pt in [(100,40),(100,100),(40,100)]:QTest.mouseClick(vp,Qt.LeftButton,Qt.NoModifier,pos(*pt))
    drag((100,40),(110,50));assert len(d.view.pen_nodes)==4 and d.view.pen_nodes[1][0]==(110,50)
    d.history();assert d.view.pen_nodes[1][0]==(100,40)
    d.history(True);assert d.view.pen_nodes[1][0]==(110,50)
    d.tool_buttons['Pan'].setChecked(True);d.tool_buttons['Pen'].setChecked(True);assert len(d.view.pen_nodes)==4
    QTest.keyClick(d.view,Qt.Key_Delete);assert len(d.view.pen_nodes)==3
    d.history();assert len(d.view.pen_nodes)==4
    d.pen_commit.click();assert d.session.selection[70,70] and not d.session.dirty
    d.history();assert not d.session.selection_active
    d.pen_mode.setCurrentIndex(d.pen_mode.findData('Bezier'));drag((50,50),(70,30))
    incoming=d.view.pen_nodes[0][1];drag((70,30),(80,30))
    assert d.view.pen_nodes[0][1]==incoming and d.view.pen_nodes[0][2]==(80,30)
    QTest.mouseClick(vp,Qt.LeftButton,Qt.AltModifier,pos(50,50));assert len(set(d.view.pen_nodes[0]))==1
    d.view.cancel_path();d.accept()
