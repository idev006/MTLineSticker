"""U4: colour picks on patterned artwork (brocade, glitter) via texture mode."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
import pytest
from PIL import Image

from line_sticker_pipeline.mask_editor import MaskSession


def patterned_sticker(path):
    """A gold panel with strong per-pixel variation beside a flat red panel."""
    rgba = np.zeros((80, 120, 4), np.uint8); rgba[..., 3] = 255
    noise = np.random.default_rng(7).integers(-70, 71, (80, 60, 1))   # glitter-like per-pixel variation
    rgba[:, :60, :3] = np.clip(np.array([215, 160, 40]) + noise, 0, 255)
    rgba[:, 60:, :3] = (200, 30, 30)
    Image.fromarray(rgba).save(path)
    return path


def test_texture_mode_connects_patterned_area_only(tmp_path):
    session = MaskSession(patterned_sticker(tmp_path / '01.png'))
    session.select(30, 40, 60, 'connected')
    raw = int(session.selection.sum())
    session.select(30, 40, 60, 'connected', texture=True)
    textured = session.selection.copy()
    assert raw < 30
    assert textured[:, :60].mean() > .9 and not textured[:, 62:].any()


def test_flat_colour_pick_is_identical_with_or_without_texture_off(tmp_path):
    session = MaskSession(patterned_sticker(tmp_path / '01.png'))
    session.select(90, 40, 25, 'connected')
    assert int(session.selection.sum()) == 80 * 60 and session.selection[:, 60:].all()


def test_editor_texture_checkbox_and_small_selection_hint(tmp_path):
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    app = QApplication.instance() or QApplication([])
    dialog = MaskDialog(patterned_sticker(tmp_path / '01.png'))
    dialog.view.seed = (30, 40); dialog.tool_controls['tolerance'].setValue(60); dialog.view.select_seed()
    assert 'ลายละเอียด' in dialog.view.feedback
    dialog.texture_mode.setChecked(True); app.processEvents()
    assert dialog.session.selection[:, :60].mean() > .9 and 'น้อยมาก' not in dialog.view.feedback
    dialog.session.clear_selection(); dialog.done(0)
