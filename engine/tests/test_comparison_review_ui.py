"""Behavior checks for comparison fitting and honest, compact review controls."""
import numpy as np
from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from line_sticker_pipeline.guidance_ui import pixmap
from line_sticker_pipeline.sticker_task_ui import ComparisonDialog


def make_dialog():
    app=QApplication.instance() or QApplication([])
    rgba=np.zeros((320,370,4),np.uint8)
    rgba[80:100,30:50]=[0,200,180,255]
    dialog=ComparisonDialog(rgba,pixmap(rgba),1)
    dialog.show();app.processEvents()
    return app,rgba,dialog


def test_fit_survives_unlink_and_resize_but_manual_zoom_does_not_refit():
    app,rgba,dialog=make_dialog()
    try:
        left,right=dialog.comparable
        assert all(v.fit_mode for v in dialog.comparable)
        dialog.linked.setChecked(False)
        before=[v.transform().m11() for v in dialog.comparable]
        dialog.resize(1600,1000);app.processEvents()
        assert all(v.transform().m11()>old for v,old in zip(dialog.comparable,before))
        dialog.linked.setChecked(True)
        left.set_zoom(3);app.processEvents()
        assert all(not v.fit_mode for v in dialog.comparable)
        dialog.resize(1400,900);app.processEvents()
        assert all(abs(v.transform().m11()-3)<.001 for v in dialog.comparable)
        next(b for b in dialog.findChildren(QPushButton) if b.text()=='Fit both').click()
        assert all(v.fit_mode for v in dialog.comparable)
    finally:
        dialog.close()


def test_compact_cyan_controls_explain_scope_and_do_not_change_pixels():
    app,rgba,dialog=make_dialog()
    try:
        before=rgba.copy();image=dialog.comparable[-1].image_item.pixmap().toImage()
        dialog.resize(1024,700);app.processEvents()
        assert dialog.width()<=1024
        assert dialog.minimumSizeHint().width()<=1024
        summary=dialog.findChild(QLabel,'edgeReviewSummary')
        assert summary.wordWrap()
        assert 'cyan' in dialog.edge_toggle.text().lower()
        assert 'Zero candidates does not mean' in summary.text()
        dialog.edge_focus.click()
        dialog.blink.setChecked(True);dialog.blink.setChecked(False)
        assert dialog.comparable[-1].image_item.pixmap().toImage()==image
        assert np.array_equal(rgba,before)
    finally:
        dialog.close()
