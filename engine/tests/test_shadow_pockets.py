"""Sheet colour under a drop shadow: cleared when joined to background, otherwise kept and reported."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.unframed_detection import detect_unframed_regions

BG = (244, 16, 233); SHADOW = (171, 11, 163); DARK = (110, 7, 105)


def sheet(paint, bg=BG):
    image = Image.new('RGB', (520, 300), bg); draw = ImageDraw.Draw(image)
    for x in (30, 290):
        draw.ellipse((x, 30, x + 200, 240), fill='white'); paint(draw, x)
    return np.array(image)[..., ::-1].copy()


def opaque(result, x, y):
    return any(rx <= x < rx + w and ry <= y < ry + h and m[y - ry, x - rx] for (rx, ry, w, h), m in zip(*result[:2]))


def half_shaded(draw, x):
    """Flat sheet colour that runs into a shadow and its dark core."""
    draw.rectangle((x + 60, 100, x + 89, 160), fill=BG)
    draw.rectangle((x + 90, 100, x + 119, 160), fill=SHADOW)
    draw.rectangle((x + 120, 100, x + 139, 160), fill=DARK)


def test_shadow_joined_to_a_cleared_pocket_is_removed():
    result = detect_unframed_regions(sheet(half_shaded), 2); report = result[2]
    assert report['status'] == 'ok' and report['leftover_background'] == [0, 0]
    assert report['joined_shadow_pixels'] > 4000
    assert not any(opaque(result, 30 + dx, 130) for dx in (70, 100, 130)) and opaque(result, 70, 130)


def test_switch_and_protect_mark_keep_the_shadow():
    image = sheet(half_shaded)
    off = detect_unframed_regions(image, 2, pocket_cleanup=False)
    assert opaque(off, 130, 130) and off[2]['joined_shadow_pixels'] == 0
    kept = detect_unframed_regions(image, 2, protect=[(168, 130, 8)])   # joined to the white part
    assert opaque(kept, 165, 130) and not opaque(kept, 425, 130)


def test_isolated_shadow_block_is_kept_and_reported():
    result = detect_unframed_regions(sheet(lambda d, x: x == 30 and d.rectangle((90, 100, 150, 160), fill=SHADOW)), 2)
    assert opaque(result, 120, 130) and result[2]['leftover_background'][0] > 3000
    assert result[2]['leftover_background'][1] == 0


def test_caption_passing_through_the_sheet_colour_has_no_holes():
    """No.1 sheet 2: pink letters shade from near the sheet colour into it."""
    near = (244, 60, 190)                      # close to the sheet, not a shade of it
    def caption(draw, x):
        draw.rectangle((x + 50, 100, x + 150, 130), fill=near)
        draw.rectangle((x + 70, 106, x + 100, 124), fill=BG)
    result = detect_unframed_regions(sheet(caption), 2)
    assert all(opaque(result, 30 + dx, 115) for dx in (55, 75, 85, 98, 140))


def test_grey_sheet_never_treats_grey_artwork_as_shadow():
    grey = (173, 173, 178)
    def art(draw, x):
        draw.rectangle((x + 60, 100, x + 89, 160), fill=grey); draw.rectangle((x + 90, 100, x + 139, 160), fill=(110, 110, 113))
    result = detect_unframed_regions(sheet(art, grey), 2)
    assert opaque(result, 150, 130) and result[2]['joined_shadow_pixels'] == 0


def test_leftover_warning_reaches_the_approval_question(tmp_path, monkeypatch):
    pytest.importorskip('PySide6')
    from dataclasses import asdict
    from PySide6.QtWidgets import QApplication, QMessageBox
    from line_sticker_pipeline.batch_project import _run_sheet
    from line_sticker_pipeline.batch_ui import BatchWindow
    from line_sticker_pipeline.engine import EngineConfig
    QApplication.instance() or QApplication([])
    path = tmp_path / 'sheet.png'
    Image.fromarray(sheet(lambda d, x: x == 290 and d.rectangle((350, 100, 410, 160), fill=SHADOW))[..., ::-1]).save(path)
    window = BatchWindow(); window.import_paths([str(path)]); job = window.project.jobs[0]
    window.project.update([job.id], {'analysis_mode': 'unframed'}); job = window.project.jobs[0]
    result = _run_sheet(str(path), job.source_hash, str(tmp_path / 'out'), asdict(window.project.effective(job)), {}, 2)
    window.on_complete({job.id: {'status': 'COMPLETED', 'error': '', **result}})
    job = window.project.jobs[0]; window.current_id = job.id
    assert window.project.leftover_frames(job) == [2] and '02' in window.statusBar().currentMessage()
    asked = []
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: asked.append(a[2]) or QMessageBox.No)
    window.approve_sheet(); window.refresh_properties()
    assert 'ดวงที่ 02 ก่อน' in asked[0] and 'อาจมีสีพื้นชีตค้าง' in window.item_info.text()
    window.dirty = False; window.close()
