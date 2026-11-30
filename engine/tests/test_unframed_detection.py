import numpy as np
from PIL import Image, ImageDraw
from line_sticker_pipeline.unframed_detection import detect_unframed_regions


def test_unframed_white_outlined_stickers_on_flat_magenta_background():
    image = Image.new('RGB', (800, 420), (255, 0, 210))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x, y = 18 + col * 195, 18 + row * 195
            draw.ellipse((x, y, x+150, y+150), fill='white')
            draw.ellipse((x+8, y+8, x+142, y+142), fill=(20, 80, 180))
    rects, masks, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1])
    assert len(rects) == len(masks) == 8
    assert report['status'] == 'ok'
    assert all(mask.max() == 255 for mask in masks)


def test_unframed_detection_rejects_textured_border():
    rng = np.random.default_rng(12)
    image = rng.integers(0, 255, (240, 320, 3), dtype=np.uint8)
    rects, masks, report = detect_unframed_regions(image)
    assert not rects and not masks
    assert report['status'] == 'uncertain_background'
    assert report['mode'] == 'unframed'
    assert 'not sufficiently uniform' in report['reason']


def test_unframed_detection_explains_expected_count_block():
    image = Image.new('RGB', (160, 120), (255, 0, 210))
    ImageDraw.Draw(image).ellipse((30, 20, 120, 100), fill='white')
    rects, _, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1], expected_count=8)
    assert len(rects) == 1
    assert report['status'] == 'review_required'
    assert report['mode'] == 'unframed'
    assert report['reason'] == 'Expected 8 stickers; detected 1'


def test_background_like_pink_caption_pixels_are_kept_inside_white_outline():
    image = Image.new('RGB', (360, 220), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((28, 20, 332, 200), radius=30, fill='white')
    # Caption pink differs from the magenta sheet background but is close in hue.
    draw.text((52, 70), 'PINK', fill=(250, 30, 150), stroke_width=2, stroke_fill='white')
    rects, masks, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1])
    assert len(rects) == 1
    x, y, _, _ = rects[0]
    assert masks[0][95-y, 70-x] == 255
    assert report['ambiguous_background_pixels'] > 0


def test_transparent_sheet_uses_alpha_and_attaches_enclosed_symbol():
    image = Image.new('RGBA', (800, 420), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x, y = 18 + col * 195, 18 + row * 195
            draw.ellipse((x, y, x + 150, y + 150), fill=(255, 255, 255, 253))
            if (row, col) == (1, 2):
                draw.rectangle((x + 50, y + 50, x + 100, y + 100), fill=(0, 0, 0, 0))
                draw.rectangle((x + 60, y + 60, x + 90, y + 90), fill=(120, 20, 160, 253))
    rects, masks, report = detect_unframed_regions(np.asarray(image)[:, :, [2, 1, 0, 3]], 8)
    assert len(rects) == len(masks) == 8
    assert report['status'] == 'ok'
    assert report['background_kind'] == 'alpha'
    assert report['satellite_components_attached'] == 1
    x, y, _, _ = rects[6]
    assert masks[6][(18 + 195 + 75) - y, (18 + 2 * 195 + 75) - x] == 255
    assert masks[0][0, 0] == 0


def test_transparent_sheet_blocks_when_visible_alpha_would_be_discarded():
    image = Image.new('RGBA', (300, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((20, 20, 145, 180), fill=(255, 255, 255, 253))
    draw.rectangle((190, 60, 275, 145), fill=(255, 255, 255, 120))
    _, _, report = detect_unframed_regions(np.asarray(image)[:, :, [2, 1, 0, 3]], 1)
    assert report['status'] == 'review_required'
    assert report['unassigned_alpha_fraction'] > .02
    assert 'Visible alpha outside' in report['reason']


def test_unframed_export_clears_hidden_rgb_outside_alpha_mask(tmp_path):
    from line_sticker_pipeline.engine import EngineConfig, StickerEngine

    source = tmp_path / 'sheet.png'
    image = Image.new('RGBA', (300, 220), (255, 255, 255, 0))
    ImageDraw.Draw(image).ellipse((25, 20, 225, 200), fill=(200, 60, 80, 253))
    image.save(source)
    report = StickerEngine(EngineConfig(analysis_mode='unframed', background_mode='auto')).process_sheet(
        source, tmp_path / 'output', expected_count=1)
    cut = np.asarray(Image.open(tmp_path / 'output' / report['stickers'][0]['cut_output_file']).convert('RGBA'))
    assert np.all(cut[cut[..., 3] == 0, :3] == 0)


def test_rgb_sheet_recovers_two_bridged_pairs_from_peer_seams():
    image = Image.new('RGB', (800, 420), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x, y = 18 + col * 195, 18 + row * 195
            draw.ellipse((x, y, x + 150, y + 150), fill='white')
    for row, left_col in ((0, 0), (1, 1)):
        x, y = 18 + left_col * 195 + 150, 18 + row * 195 + 74
        draw.rectangle((x, y, x + 45, y + 4), fill='white')

    rects, masks, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1])
    assert report['status'] == 'ok'
    assert len(rects) == len(masks) == 8
    assert len(report['recovered_bridge_seams']) == 2
    assert all(130 <= width <= 200 for _, _, width, _ in rects)


def test_rgb_sheet_fills_small_gaps_without_merging_stickers():
    image = Image.new('RGB', (800, 420), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x, y = 18 + col * 195, 18 + row * 195
            draw.ellipse((x, y, x + 150, y + 150), fill='white')
    for row, left_col in ((0, 0), (1, 1)):
        x, y = 18 + left_col * 195 + 150, 18 + row * 195 + 74
        draw.rectangle((x, y, x + 42, y + 4), fill='white')

    rects, _, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1], 8)
    assert len(rects) == 8
    assert report['status'] == 'ok'
    assert report['segmentation_cleanup'] == 'closed_without_merge'
    assert report['recovered_bridge_seams'] == []


def test_tiny_bounding_box_overlap_does_not_block_distinct_masks():
    from line_sticker_pipeline.unframed_detection import _bounds_overlap_significantly

    assert not _bounds_overlap_significantly([(10, 10, 400, 300), (405, 10, 400, 300)])
    assert _bounds_overlap_significantly([(10, 10, 400, 300), (370, 10, 400, 300)])


def test_unframed_preflight_uses_same_overlap_threshold():
    from line_sticker_pipeline.engine import EngineConfig
    from line_sticker_pipeline.sheet_preflight import geometry_report

    image = np.zeros((200, 500, 3), np.uint8)
    config = lambda _: EngineConfig(analysis_mode='unframed')
    slight = geometry_report(image, [(10, 10, 200, 150), (208, 10, 200, 150)], config, unframed=True)
    substantial = geometry_report(image, [(10, 10, 200, 150), (150, 10, 200, 150)], config, unframed=True)
    assert not any('overlapping detected frames' in warning for warning in slight['warnings'])
    assert any('overlapping detected frames' in warning for warning in substantial['warnings'])


def _pocket_sheet():
    """Two white die-cut stickers on magenta; one encloses a sheet-colour pocket
    with a thin neck, the other has a caption close to the sheet colour."""
    import cv2 as _cv2
    magenta = (136, 0, 229)  # BGR of (229, 0, 136)
    sheet = np.full((300, 640, 3), magenta, np.uint8)
    # Sticker A: white blob with an enclosed magenta pocket and a 2 px neck.
    _cv2.rectangle(sheet, (30, 30), (270, 270), (255, 255, 255), -1)
    _cv2.rectangle(sheet, (60, 60), (120, 240), (200, 120, 30), -1)
    _cv2.rectangle(sheet, (150, 80), (190, 130), magenta, -1)        # pocket body
    _cv2.rectangle(sheet, (169, 130), (170, 200), magenta, -1)       # thin neck
    _cv2.rectangle(sheet, (150, 200), (190, 230), magenta, -1)       # second pocket body
    # Sticker B: white blob with shaded near-magenta caption bars.
    _cv2.rectangle(sheet, (340, 30), (610, 270), (255, 255, 255), -1)
    for i, x in enumerate(range(370, 590, 40)):
        bar = np.zeros((150, 20, 3), np.uint8)
        shade = np.linspace(0, 1, 150)[:, None]
        rgb = np.array([205, 30, 125]) * (1 - shade) + np.array([180, 10, 110]) * shade
        bar[...] = rgb[..., None, :].repeat(20, axis=1)[..., ::-1].astype(np.uint8)
        bar[60:66, 8:12] = magenta                                    # exact-colour specks in text
        sheet[80:230, x:x + 20] = bar
    return sheet


def test_enclosed_sheet_colour_pocket_is_removed_but_near_colour_caption_kept():
    sheet = _pocket_sheet()
    rects, masks, report = detect_unframed_regions(sheet, 2)
    assert report['status'] == 'ok' and report['region_count'] == 2
    (ax, ay, _, _), mask_a = rects[0], masks[0]
    (bx, by, _, _), mask_b = rects[1], masks[1]
    # Pocket bodies and the thin neck are transparent (closing must not refill them).
    assert not mask_a[100 - ay, 170 - ax] and not mask_a[215 - ay, 170 - ax]
    assert not mask_a[165 - ay, 169 - ax] and not mask_a[165 - ay, 170 - ax]
    assert report['enclosed_background_pixels'] > 2000
    # White outline and blue artwork stay.
    assert mask_a[50 - ay, 50 - ax] and mask_a[150 - ay, 90 - ax]
    # Caption bars (mostly 16-72 from the sheet colour) stay, including their specks.
    caption = mask_b[80 - by:230 - by, 370 - bx:590 - bx]
    bars = np.zeros_like(caption, bool)
    for x in range(0, 220, 40): bars[:, x:x + 20] = True
    assert caption[bars].mean() > .99


def test_drop_shadow_rim_is_background_but_enclosed_shaded_caption_stays():
    """No.2 sheet 5 style: a soft drop shadow darkens the sheet next to the outline.

    The shadow (k*bg, about 0.7 of the sheet colour) touching the outside is
    background. The same colour enclosed by the white outline is a caption
    and must stay (pink captions on a magenta sheet are also k*bg).
    """
    bg = (244, 16, 233); shadow = (171, 11, 163)
    image = Image.new('RGB', (520, 300), bg); draw = ImageDraw.Draw(image)
    for x in (30, 290):
        draw.ellipse((x - 2, 34, x + 204, 246), fill=shadow)              # shadow ring outside the outline
        draw.ellipse((x, 30, x + 200, 240), fill='white')
        draw.rectangle((x + 60, 100, x + 140, 170), fill=shadow)          # caption block in shadow colour
    rgb = np.array(image)[..., ::-1].copy()
    rects, masks, report = detect_unframed_regions(rgb, 2)
    assert report['status'] == 'ok' and len(rects) == 2 and report['shaded_rim_pixels'] > 0
    for (x, y, w, h), mask in zip(rects, masks):
        assert w <= 202 and h <= 212                                       # rim not part of the sticker
        cx, cy = 100 - (x - (30 if x < 260 else 290)), 135 - y
        assert mask[cy, cx] == 255                                         # enclosed caption kept
