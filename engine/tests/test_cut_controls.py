"""User controls when Unframed cutting removes artwork (2026-11-30).

1. Restore-from-source brush: aligned unmasked pixels (underlay) per output.
2. Protect marks are respected by Unframed segmentation.
3. Per-sheet switches for the enclosed-pocket and drop-shadow rules.
"""
import os
from dataclasses import replace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.background import resolve_guidance
from line_sticker_pipeline.engine import EngineConfig, StickerEngine, unframed_options
from line_sticker_pipeline.mask_editor import MaskSession
from line_sticker_pipeline.paint import PaintStroke
from line_sticker_pipeline.unframed_detection import detect_unframed_regions

BG = (229, 0, 136)


def sheet_with_sheet_coloured_artwork(path=None):
    """Two white die-cuts; each holds a block painted exactly in the sheet colour.

    That block is artwork the user wants, but it looks like an enclosed pocket.
    """
    image = Image.new('RGB', (520, 300), BG); draw = ImageDraw.Draw(image)
    for x in (30, 290):
        draw.ellipse((x, 30, x + 200, 240), fill='white')
        draw.rectangle((x + 70, 100, x + 130, 160), fill=BG)
        draw.ellipse((x + 20, 60, x + 50, 90), fill=(30, 90, 200))
    if path:
        image.save(path)
    return np.array(image)[..., ::-1].copy()


def block_kept(rects, masks, offsets=(30, 290)):
    kept = []
    for (x, y, w, h), mask, ox in zip(rects, masks, offsets):
        kept.append(mask[130 - y, ox + 100 - x] == 255)
    return kept


def test_pocket_switch_keeps_sheet_coloured_artwork():
    image = sheet_with_sheet_coloured_artwork()
    rects, masks, report = detect_unframed_regions(image, 2)
    assert report['status'] == 'ok' and block_kept(rects, masks) == [False, False]
    rects, masks, report = detect_unframed_regions(image, 2, pocket_cleanup=False)
    assert report['status'] == 'ok' and block_kept(rects, masks) == [True, True]


def test_protect_mark_keeps_artwork_even_with_pocket_rule_on():
    image = sheet_with_sheet_coloured_artwork()
    rects, masks, report = detect_unframed_regions(image, 2, protect=[(130, 130, 40)])
    assert block_kept(rects, masks) == [True, False] and report['protected_pixels'] > 0


def test_shadow_switch_controls_the_rim():
    shadow = (171, 11, 163); bg = (244, 16, 233)
    image = Image.new('RGB', (520, 300), bg); draw = ImageDraw.Draw(image)
    for x in (30, 290):
        draw.ellipse((x - 3, 34, x + 205, 247), fill=shadow)
        draw.ellipse((x, 30, x + 200, 240), fill='white')
    image = np.array(image)[..., ::-1].copy()
    on = detect_unframed_regions(image, 2)[0]
    off = detect_unframed_regions(image, 2, shadow_rim=False)[0]
    assert all(b[2] > a[2] for a, b in zip(on, off))          # rim stays part of the sticker when off


def test_options_collect_protect_marks_from_sheet_and_stickers():
    mark = dict(source_sha256='abc', frame_order=1, crop_rect=[0, 0, 10, 10], x=5, y=6, rgb=[0, 0, 0],
                scope='frame', kind='protect', radius=3)
    sheet = EngineConfig(analysis_mode='unframed')
    sticker = replace(sheet, background_guidance=[mark])
    options = unframed_options(sheet, 'abc', [sticker])
    assert options == {'protect': [(5, 6, 3)], 'background_seeds': [], 'pocket_cleanup': True, 'shadow_rim': True}
    assert unframed_options(sheet, lambda: pytest.fail('hashed without marks'))['protect'] == []


def test_protect_mark_survives_a_crop_change():
    mark = dict(source_sha256='abc', frame_order=2, crop_rect=[0, 0, 50, 50], x=20, y=30, rgb=[0, 0, 0],
                scope='frame', kind='protect', radius=3)
    colors, seeds, protected = resolve_guidance([mark], 'abc', 2, [10, 10, 60, 60])
    assert protected == [(10, 20, 3)] and not colors and not seeds


def test_switches_are_validated_and_sheet_scoped():
    with pytest.raises(ValueError):
        StickerEngine(EngineConfig(unframed_pocket_cleanup='no'))
    from line_sticker_pipeline.batch_project import BatchProject
    project = BatchProject(); project.jobs = []
    from line_sticker_pipeline.batch_project import SHEET_SCOPED_CONFIG_FIELDS
    assert {'unframed_pocket_cleanup', 'unframed_shadow_rim'} <= SHEET_SCOPED_CONFIG_FIELDS


def run_sheet(tmp_path, **config):
    source = tmp_path / 'sheet.png'; sheet_with_sheet_coloured_artwork(source)
    report = StickerEngine(EngineConfig(analysis_mode='unframed', background_mode='auto', **config)).process_sheet(
        source, tmp_path / 'out', expected_count=2)
    return report, tmp_path / 'out'


def test_underlay_is_written_and_aligned_with_the_output(tmp_path):
    report, out = run_sheet(tmp_path)
    sticker = report['stickers'][0]
    output = np.array(Image.open(out / sticker['output_file']).convert('RGBA'))
    underlay = np.array(Image.open(out / 'underlay' / sticker['output_file']).convert('RGBA'))
    assert underlay.shape == output.shape
    solid = output[..., 3] == 255
    inner = np.zeros_like(solid); inner[60:260, 60:310] = True
    diff = np.abs(underlay[..., :3].astype(int) - output[..., :3].astype(int)).max(axis=2)
    assert np.percentile(diff[solid & inner], 99) <= 3           # same pixels where artwork is kept
    removed = (output[..., 3] == 0) & (underlay[..., 3] == 255)
    assert removed.any()                                          # the cut-away block is in the underlay


def test_source_brush_paints_cut_pixels_back(tmp_path):
    report, out = run_sheet(tmp_path)
    path = out / report['stickers'][0]['output_file']
    session = MaskSession(path)
    removed = (session.alpha == 0) & (session.underlay[..., 3] == 255)
    ys, xs = np.nonzero(removed)
    cy, cx = int(np.median(ys)), int(np.median(xs))
    stroke = PaintStroke(session, [255, 255, 255], 20, 100, 100, True, mode='source')
    stroke.segment((cx - 4, cy), (cx + 4, cy))
    assert session.alpha[cy, cx] == 255
    assert np.abs(session.rgb[cy, cx].astype(int) - session.underlay[cy, cx, :3].astype(int)).max() <= 1
    saved = session.save()
    reopened = MaskSession(saved)                                 # revision keeps its own underlay
    assert reopened.underlay is not None and np.array_equal(reopened.underlay, session.underlay)


def test_source_brush_needs_an_underlay(tmp_path):
    rgba = np.zeros((40, 40, 4), np.uint8); rgba[5:35, 5:35] = (255, 255, 255, 255)
    path = tmp_path / '01.png'; Image.fromarray(rgba).save(path)
    session = MaskSession(path)
    assert session.underlay is None
    with pytest.raises(ValueError):
        PaintStroke(session, [0, 0, 0], 10, 100, 100, True, mode='source')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.mask_editor_ui import MaskDialog
    QApplication.instance() or QApplication([])
    dialog = MaskDialog(path)
    assert not dialog.tool_buttons['Source'].isEnabled()
    dialog.done(0)


def test_settings_form_switches_follow_mode_and_target():
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import SettingsForm
    QApplication.instance() or QApplication([])
    form = SettingsForm()
    form.display(EngineConfig(analysis_mode='grid'))
    assert not form.inputs['unframed_pocket_cleanup'].isEnabled()
    form.display(EngineConfig(analysis_mode='unframed'))
    assert form.inputs['unframed_pocket_cleanup'].isEnabled() and form.inputs['unframed_shadow_rim'].isEnabled()
    form.set_sheet_modes_enabled(False)                           # a single sticker is selected
    assert not form.inputs['unframed_pocket_cleanup'].isEnabled()


def sheet_with_shaded_pocket():
    """White die-cuts each enclosing a drop-shadow pocket (k x sheet colour)."""
    bg = (244, 16, 233); shadow = (171, 11, 163)
    image = Image.new('RGB', (520, 300), bg); draw = ImageDraw.Draw(image)
    for x in (30, 290):
        draw.ellipse((x, 30, x + 200, 240), fill='white')
        draw.rectangle((x + 70, 100, x + 130, 160), fill=shadow)
    return np.array(image)[..., ::-1].copy()


def test_background_mark_removes_the_clicked_enclosed_area():
    image = sheet_with_shaded_pocket()
    rects, masks, _ = detect_unframed_regions(image, 2)
    assert block_kept(rects, masks) == [True, True]                 # shaded pockets stay by design
    rects, masks, report = detect_unframed_regions(image, 2, background_seeds=[(130, 130, 3)])
    assert block_kept(rects, masks) == [False, True] and report['background_seed_pixels'] > 3000
    rects, masks, _ = detect_unframed_regions(image, 2, background_seeds=[(130, 130, 3)], protect=[(130, 130, 40)])
    assert block_kept(rects, masks)[0]                               # protect wins over a background mark
    default = detect_unframed_regions(image, 2)[1]
    white = detect_unframed_regions(image, 2, background_seeds=[(60, 130, 3)])[1]
    assert all(np.array_equal(a, b) for a, b in zip(default, white))  # a click on white artwork changes nothing


def test_unframed_background_marks_are_placed_by_position():
    mark = dict(source_sha256='abc', frame_order=1, crop_rect=[0, 0, 50, 50], x=20, y=30, rgb=[1, 2, 3],
                scope='frame', kind='background', radius=3)
    with pytest.raises(ValueError):
        resolve_guidance([mark], 'abc', 1, [10, 10, 60, 60])
    colors, seeds, _ = resolve_guidance([mark], 'abc', 1, [10, 10, 60, 60], by_position=True)
    assert seeds == [(10, 20, 3)] and colors == [[1, 2, 3]]
    assert resolve_guidance([mark], 'abc', 2, [100, 100, 60, 60], by_position=True) == ([], [], [])
    sheet = EngineConfig(analysis_mode='unframed', background_guidance=[mark])
    assert unframed_options(sheet, 'abc')['background_seeds'] == [(20, 30, 3)]


def test_approve_whole_sheet_skips_needs_fix(tmp_path, monkeypatch):
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication, QMessageBox
    from line_sticker_pipeline.batch_ui import BatchWindow
    QApplication.instance() or QApplication([])
    report, out = run_sheet(tmp_path)
    window = BatchWindow(); window.import_paths([str(tmp_path / 'sheet.png')])
    job = window.project.jobs[0]
    job.outputs = [str(out / s['output_file']) for s in report['stickers']]
    window.current_id = job.id
    window.project.set_review(job.id, 2, 'NEEDS_FIX')
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.Yes)
    window.approve_sheet()
    job = window.project.job(job.id)
    assert window.project.review_state(job, 1) == 'APPROVED' and window.project.review_state(job, 2) == 'NEEDS_FIX'
    window.dirty = False; window.close()
