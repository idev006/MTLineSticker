"""Unframed edge unmix: remove flat sheet colour blended into silhouette edges."""
import json
from dataclasses import asdict, replace

import numpy as np
import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.edge_unmix import apply_unframed_mask, unmix_edge_rgba
from line_sticker_pipeline.engine import EngineConfig, StickerEngine
from line_sticker_pipeline.sheet_preflight import preflight_signature
from line_sticker_pipeline.single_sticker import preview_sticker

MAGENTA = (229, 0, 136)


def _magenta_sheet(path, pink_edge_art=False):
    """Anti-aliased white die-cut stickers on magenta, drawn at 4x then reduced."""
    scale = 4
    big = Image.new('RGB', (640 * scale, 300 * scale), MAGENTA)
    draw = ImageDraw.Draw(big)
    for col in range(2):
        x, y = (30 + col * 320) * scale, 30 * scale
        draw.ellipse((x, y, x + 230 * scale, y + 220 * scale), fill='white')
        draw.ellipse((x + 14 * scale, y + 14 * scale, x + 216 * scale, y + 206 * scale), fill=(30, 110, 200))
        if pink_edge_art:
            # Pink artwork reaching the silhouette edge without a white outline.
            draw.rectangle((x + 100 * scale, y - 12 * scale, x + 130 * scale, y + 20 * scale), fill=(250, 110, 190))
    big.resize((640, 300), Image.LANCZOS).save(path)


def _tint(rgba, bg=MAGENTA):
    """Count visible edge pixels pulled from white toward the sheet colour."""
    import cv2
    alpha = rgba[..., 3]
    rgb = rgba[..., :3].astype(float)
    ring = (alpha > 0) & (cv2.dilate((alpha <= 8).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    white = np.array([255, 255, 255.0]); v = np.array(bg, float) - white
    t = np.clip(((rgb - white) @ v) / (v @ v), 0, 1)
    resid = np.linalg.norm(rgb - (white + t[..., None] * v), axis=2)
    return int((ring & (t >= .15) & (resid < 40)).sum())


def _blended_disc():
    rgba = np.zeros((60, 60, 4), np.uint8)
    yy, xx = np.mgrid[:60, :60]
    r = np.hypot(yy - 30, xx - 30)
    inside = r <= 24
    rgba[inside] = (255, 255, 255, 255)
    rim = (r > 22) & inside
    share = np.clip((r - 22) / 2.0, 0, 1)[rim]  # background share at the rim
    rgba[rim, :3] = np.round(255 * (1 - share[:, None]) + np.array(MAGENTA) * share[:, None]).astype(np.uint8)
    rgba[r <= 10, :3] = (20, 90, 200)
    return rgba


def test_unmix_restores_white_and_lowers_alpha_without_touching_interior():
    rgba = _blended_disc()
    out, changed = unmix_edge_rgba(rgba, MAGENTA)
    assert changed > 0
    assert np.all(out[..., 3] <= rgba[..., 3])            # alpha never increases
    interior = np.hypot(*(np.mgrid[:60, :60] - 30)) <= 18
    assert np.array_equal(out[interior], rgba[interior])
    visible = out[..., 3] > 0
    assert _tint(out) < _tint(rgba) * .1
    assert out[visible, :3].min() >= 0 and np.all(out[out[..., 3] == 0] == 0)


def test_unmix_skips_artwork_close_to_background_colour():
    rgba = np.zeros((40, 40, 4), np.uint8)
    rgba[5:35, 5:35] = (240, 60, 150, 255)                 # pink art reaching the edge
    out, changed = unmix_edge_rgba(rgba, MAGENTA)
    assert changed == 0 and np.array_equal(out, rgba)


def test_mask_helper_without_background_or_disabled_matches_plain_mask():
    rgba = _blended_disc()
    crop = np.ascontiguousarray(rgba[..., [2, 1, 0]])        # BGR crop, mask from alpha
    mask = rgba[..., 3].copy()
    plain, n0 = apply_unframed_mask(crop, mask, None, True)
    off, n1 = apply_unframed_mask(crop, mask, MAGENTA, False)
    on, n2 = apply_unframed_mask(crop, mask, MAGENTA, True)
    assert n0 == n1 == 0 and np.array_equal(plain, off)
    assert n2 > 0 and not np.array_equal(on, plain)


@pytest.mark.parametrize('pink_edge_art', [False, True])
def test_engine_unframed_default_removes_fringe_and_switch_restores_old_output(tmp_path, pink_edge_art):
    source = tmp_path / 'sheet.png'; _magenta_sheet(source, pink_edge_art)
    base = EngineConfig(analysis_mode='unframed', background_mode='auto', frame_cut_method='inner_edge')
    assert base.unframed_edge_unmix is True
    on = StickerEngine(base).process_sheet(source, tmp_path / 'on', expected_count=2)
    off = StickerEngine(replace(base, unframed_edge_unmix=False)).process_sheet(source, tmp_path / 'off', expected_count=2)
    assert on['stickers_exported'] == off['stickers_exported'] == 2
    for a, b in zip(on['stickers'], off['stickers']):
        assert a['edge_unmix_pixels'] > 0 and b['edge_unmix_pixels'] == 0
        cut_on = np.array(Image.open(tmp_path / 'on' / a['cut_output_file']))
        cut_off = np.array(Image.open(tmp_path / 'off' / b['cut_output_file']))
        assert _tint(cut_off) > 50 and _tint(cut_on) < _tint(cut_off) * .2
        prepared = np.array(Image.open(tmp_path / 'on' / a['output_file']))
        assert _tint(prepared) < _tint(np.array(Image.open(tmp_path / 'off' / b['output_file']))) * .2
        if pink_edge_art:
            # Pink artwork touching the edge keeps its body (still near-opaque pink).
            # Only the tab (columns ~100-130, above the white ring); the pink
            # rim around the white ellipse is the fringe and should change.
            def opaque_pink(cut):
                tab = cut[:40, 90:140]
                return int(((tab[..., 0] > 230) & (tab[..., 1] > 80) & (tab[..., 1] < 140)
                            & (tab[..., 3] >= 200)).sum())  # blended edge rows become pure pink at alpha 224+
            assert opaque_pink(cut_off) > 300 and opaque_pink(cut_on) >= .95 * opaque_pink(cut_off)


def test_grid_output_ignores_switch(tmp_path):
    source = tmp_path / 'sheet.png'; _magenta_sheet(source)
    on = StickerEngine(EngineConfig(analysis_mode='grid')).process_sheet(source, tmp_path / 'g1')
    off = StickerEngine(EngineConfig(analysis_mode='grid', unframed_edge_unmix=False)).process_sheet(source, tmp_path / 'g2')
    assert [s['sha256'] for s in on['stickers']] == [s['sha256'] for s in off['stickers']]
    assert all(s['edge_unmix_pixels'] == 0 for s in on['stickers'])


def test_preview_matches_run_and_keys_follow_the_switch(tmp_path):
    source = tmp_path / 'sheet.png'; _magenta_sheet(source)
    project = BatchProject(); project.add_files([source])
    project.defaults = replace(project.defaults, analysis_mode='unframed', ai_mode='off')
    job = project.jobs[0]; job.expected_count = 2
    preview = preview_sticker(project, job.id, 1)
    run = StickerEngine(project.effective(job)).process_sheet(source, tmp_path / 'run', expected_count=2)
    assert np.array_equal(preview['artwork'], np.array(Image.open(tmp_path / 'run' / run['stickers'][0]['cut_output_file'])))
    assert np.array_equal(preview['rgba'], np.array(Image.open(tmp_path / 'run' / run['stickers'][0]['output_file'])))

    key_on, signature_on = project.render_key(job, 1), preflight_signature(project, job)
    job.overrides['unframed_edge_unmix'] = False
    assert project.render_key(job, 1) != key_on                 # outputs differ, so reviews go stale
    assert preflight_signature(project, job) == signature_on   # masks do not, so Inspect stays valid


def test_grid_render_key_ignores_switch(tmp_path):
    source = tmp_path / 'sheet.png'; _magenta_sheet(source)
    project = BatchProject(); project.add_files([source]); job = project.jobs[0]
    import hashlib
    legacy = asdict(project.effective(job, 1))
    for key in ('unframed_edge_unmix', 'unframed_pocket_cleanup', 'unframed_shadow_rim'): legacy.pop(key)
    expected = hashlib.sha256(json.dumps({'source': job.source_hash, 'config': legacy}, sort_keys=True).encode()).hexdigest()
    assert project.render_key(job, 1) == expected
    job.overrides['unframed_edge_unmix'] = False
    assert project.render_key(job, 1) == expected


def test_old_preset_and_project_files_default_to_on(tmp_path):
    engine = asdict(EngineConfig()); engine.pop('unframed_edge_unmix')
    preset = tmp_path / 'preset.json'
    preset.write_text(json.dumps({'schema_version': 2, 'engine': engine, 'pipeline': {'workers': 2, 'recursive': False,
        'package_when_valid_count': True, 'require_visual_qa_pass_for_package': True}}), encoding='utf-8')
    assert StudioConfig.load(preset).engine.unframed_edge_unmix is True
    project = BatchProject(); path = tmp_path / 'project.json'; project.save(path)
    data = json.loads(path.read_text(encoding='utf-8')); data['project']['defaults'].pop('unframed_edge_unmix')
    path.write_text(json.dumps(data), encoding='utf-8')
    assert BatchProject.load(path).defaults.unframed_edge_unmix is True


def test_invalid_switch_value_is_rejected():
    with pytest.raises(ValueError):
        StickerEngine(EngineConfig(unframed_edge_unmix='yes'))


def test_outermost_crop_rows_are_edge_pixels():
    """Unframed crops end at the silhouette: its first/last rows must be cleaned too."""
    rgba = np.zeros((30, 40, 4), np.uint8)
    rgba[:, 8:32] = (255, 255, 255, 255)
    rgba[0, 8:32, :3] = MAGENTA; rgba[-1, 8:32, :3] = MAGENTA      # sheet-colour rows at the crop border
    rgba[10:20, 14:26, :3] = (20, 90, 200)
    out, changed = unmix_edge_rgba(rgba, MAGENTA)
    assert changed > 0
    assert out[0, 8:32, 3].max() <= 2 and out[-1, 8:32, 3].max() <= 2
    assert np.array_equal(out[10:20, 14:26], rgba[10:20, 14:26])


def test_off_line_halo_is_removed_but_pink_art_at_edge_is_kept():
    halo = (210, 66, 149)                      # darker/greyer sheet ring seen on generated sheets
    rgba = np.zeros((40, 60, 4), np.uint8)
    rgba[5:35, 5:28] = (255, 255, 255, 255); rgba[5:35, 4, :] = halo + (255,)    # white outline + halo column
    rgba[5:35, 32:55] = (240, 60, 150, 255); rgba[5:35, 55, :] = halo + (255,)   # pink art + same halo colour
    out, _ = unmix_edge_rgba(rgba, MAGENTA)
    col = out[5:35, 4].astype(int)                         # halo beside white artwork:
    gone = col[:, 3] == 0
    whitened = (col[:, 3] < 64) & (col[:, 1] > 200)        # or a faint decontaminated (white) edge
    assert (gone | whitened).all(), col[:3]
    far = rgba.copy(); far[5:35, 4, :3] = (175, 40, 120)   # off the white-magenta line: halo rule
    out2, _ = unmix_edge_rgba(far, MAGENTA)
    assert out2[5:35, 4, 3].max() == 0
    assert (out[5:35, 55, 3] == 255).all()                 # beside pink artwork: kept
    assert (out[10:30, 40:50, 3] == 255).all()
