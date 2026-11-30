from pathlib import Path
import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw
from line_sticker_pipeline.engine import StickerEngine, EngineConfig, read_color_image
from line_sticker_pipeline.pipeline import ProductionPipeline


def test_more_than_ten_frames_with_row_jitter_and_nested_artwork():
    sheet = Image.new('RGB', (1500, 700), 'white')
    draw = ImageDraw.Draw(sheet)
    for row in range(3):
        for col in range(6):
            x, y = 10 + col * 245, 10 + row * 225 + (col % 2) * 3
            draw.rectangle((x, y, x+220, y+200), outline='black', width=4)
    rects = StickerEngine().detect_frames(cv2.cvtColor(np.array(sheet), cv2.COLOR_RGB2BGR))
    assert len(rects) == 18
    assert [r[0] for r in rects[:6]] == sorted(r[0] for r in rects[:6])


def test_extraction_does_not_crop_twice_or_erase_caption_by_default():
    frame = np.full((100, 100, 3), (120, 230, 210), np.uint8)
    frame[2:20, 2:20] = (0, 0, 0)
    out = StickerEngine(EngineConfig(edge_spill_radius=0)).extract_sticker_rgba(frame)
    assert np.count_nonzero(out[..., 3] == 255) == 18 * 18


@pytest.mark.parametrize('relative', ['.', 'nested', '..'])
def test_overlapping_paths_rejected_before_writes(tmp_path, relative):
    source = tmp_path / 'input'
    source.mkdir()
    with pytest.raises(ValueError, match='overlap'):
        ProductionPipeline().run_folder(source, source / relative)
    assert not (source / '.work').exists()


def test_supplied_sample_detects_exactly_ten_frames():
    folder = Path(__file__).resolve().parents[2] / 'sets/SET-001-EVERYDAY-ADMIN/New folder'
    samples = list(folder.glob('*.png'))
    if not samples:
        pytest.skip('User sample is not distributed in all checkouts')
    rects = StickerEngine().detect_frames(read_color_image(samples[0]))
    assert len(rects) == 10
    assert all(rects[i][0] < rects[i+1][0] for i in (0, 1, 2, 3, 5, 6, 7, 8))


def test_no_frames_returns_empty():
    assert StickerEngine().detect_frames(np.full((600, 800, 3), 255, np.uint8)) == []


def test_default_matting_preserves_white_outline_and_blue_decoration():
    frame = np.full((100, 100, 3), (145, 220, 210), np.uint8)
    frame[20:80, 20:80] = (255, 255, 255)
    frame[30:70, 30:70] = (200, 130, 30)
    out = StickerEngine().extract_sticker_rgba(frame)
    assert np.count_nonzero(out[..., 3] == 255) == 3600
    assert np.count_nonzero(np.all(out[..., :3] == 255, axis=2)) == 2000


def test_automatic_visual_checks_never_claim_human_approval(tmp_path):
    from line_sticker_pipeline.visualqa import VisualQaInspector
    report = VisualQaInspector().inspect_many([], tmp_path)
    assert report['human_review_required'] is True
    assert report['status'] == 'REVIEW_REQUIRED'


def test_recursive_same_name_sheets_are_isolated(tmp_path):
    from line_sticker_pipeline.parallel import ParallelBatchRunner
    paths = []
    for folder, color in [('a', 'red'), ('b', 'blue')]:
        source = tmp_path / folder / 'sheet.png'
        source.parent.mkdir()
        sheet = Image.new('RGB', (300, 260), 'white')
        draw = ImageDraw.Draw(sheet)
        draw.rectangle((10, 10, 280, 250), outline='black', width=4)
        draw.ellipse((80, 80, 200, 200), fill=color)
        sheet.save(source)
        paths.append(source)
    results = ParallelBatchRunner(workers=1).run(paths, tmp_path / 'out')
    assert len({r['output_dir'] for r in results}) == 2
    assert results[0]['stickers'][0]['sha256'] != results[1]['stickers'][0]['sha256']
