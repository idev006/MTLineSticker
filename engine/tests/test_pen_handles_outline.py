import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
import pytest
from test_mask_editor import sample
from line_sticker_pipeline.pen_selection import move_handle
from line_sticker_pipeline.selection_outline import boundary_segments


@pytest.mark.parametrize('mode,opposite',[('Independent',(30,50)),('Aligned',(50,30)),('Mirrored',(50,20))])
def test_handle_modes(mode,opposite):
    original=[(50,50),(30,50),(70,50)]
    moved=move_handle(original,2,(50,80),mode)
    assert moved[1]==opposite and moved[2]==(50,80) and original[1]==(30,50)


def test_boundary_single_pixel_and_hole():
    single=np.zeros((3,3),bool);single[1,1]=True
    assert set(boundary_segments(single))=={(1,1,2,1),(1,2,2,2),(1,1,1,2),(2,1,2,2)}
    mask=np.ones((5,5),bool);mask[2,2]=False
    segments=boundary_segments(mask)
    assert (2,2,3,2) in segments and (0,0,5,0) in segments and len(segments)==8
    assert boundary_segments(np.zeros((5,5),bool))==[]


def test_alt_handle_and_anchor_gestures(tmp_path):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt,QPointF
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([]);path,_=sample(tmp_path)
    d=MaskDialog(str(path));d.show();app.processEvents();d.view.set_zoom(3);d.view.centerOn(80,80)
    d.tool_buttons['Pen'].setChecked(True);d.view.pen_nodes=[[(70,70),(50,70),(90,70)]]
    d.handle_mode.setCurrentIndex(d.handle_mode.findData('Mirrored'));vp=d.view.viewport()
    def pos(x,y):return d.view.mapFromScene(QPointF(x+.5,y+.5))
    def drag(a,b,modifier=Qt.NoModifier):
        QTest.mousePress(vp,Qt.LeftButton,modifier,pos(*a));QTest.mouseMove(vp,pos(*b));QTest.mouseRelease(vp,Qt.LeftButton,modifier,pos(*b))
    drag((90,70),(90,90),Qt.AltModifier)
    assert tuple(d.view.pen_nodes[0][1])==(50,70) and tuple(d.view.pen_nodes[0][2])==(90,90)
    QTest.mouseClick(vp,Qt.LeftButton,Qt.AltModifier,pos(90,90))
    assert tuple(d.view.pen_nodes[0][2])==(70,70) and tuple(d.view.pen_nodes[0][1])==(50,70)
    d.history();assert tuple(d.view.pen_nodes[0][2])==(90,90)
    drag((70,70),(90,70),Qt.AltModifier)
    assert tuple(d.view.pen_nodes[0][0])==(70,70) and tuple(d.view.pen_nodes[0][1])==(50,70)
    assert tuple(d.view.pen_nodes[0][2])==(90,70)
    d.accept()


def test_ants_overlay_timer_and_pixel_integrity(tmp_path):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app=QApplication.instance() or QApplication([]);path,_=sample(tmp_path);original=path.read_bytes()
    d=MaskDialog(str(path));d.show();app.processEvents()
    d.session.polygon_selection([(40,40),(100,40),(100,100),(40,100)]);before=d.session.rgba().copy();d.refresh()
    assert d.view.ant_timer.isActive()
    phase=d.view.ant_phase;QTest.qWait(150);assert d.view.ant_phase!=phase
    assert np.array_equal(before,d.session.rgba()) and path.read_bytes()==original
    # Selection is rendered by foreground painting, never baked into the image pixmap.
    color=d.view.image_item.pixmap().toImage().pixelColor(40,40)
    assert color.red()==int(before[40,40,0]) and color.green()==int(before[40,40,1])
    d.animate_selection.setChecked(False);assert not d.view.ant_timer.isActive() and d.view.selection_visible
    d.show_selection.setChecked(False);assert not d.view.selection_visible
    d.show_selection.setChecked(True);d.animate_selection.setChecked(True);assert d.view.ant_timer.isActive()
    d.hide();assert not d.view.ant_timer.isActive();d.accept()
