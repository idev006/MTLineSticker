"""End-to-end coverage for the no-grid production path."""
import hashlib

import numpy as np
from PIL import Image, ImageDraw

from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.engine import EngineConfig, StickerEngine
from line_sticker_pipeline.options import PipelineOptions
from line_sticker_pipeline.pipeline import ProductionPipeline
from line_sticker_pipeline.unframed_detection import detect_unframed_regions
import pytest


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_unframed_sheet(path):
    image = Image.new("RGB", (1280, 560), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(4):
            x, y = 28 + col * 310, 28 + row * 260
            draw.ellipse((x, y, x + 215, y + 205), fill="white")
            draw.ellipse((x + 16, y + 16, x + 199, y + 189), fill=(20, 80 + col * 25, 190))
            draw.ellipse((x + 70, y + 58, x + 112, y + 100), fill=(255, 210, 40))
    image.save(path)


def test_unframed_pipeline_exports_natural_and_line_canvas_outputs(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "eight-stickers.png"
    _make_unframed_sheet(source)
    original_hash = _sha256(source)

    config = EngineConfig(analysis_mode="unframed", ai_mode="off", background_mode="auto")
    options = PipelineOptions(workers=1, package_when_valid_count=False)
    output = tmp_path / "fresh-run"
    report = ProductionPipeline(config, options).run_folder(source_dir, output)

    assert report["input_images"] == 1
    assert report["stickers"] == report["cut_outputs"] == 8
    assert report["technical_failures"] == 0
    assert len(list((output / "stickers-cut").glob("*.png"))) == 8
    prepared = sorted((output / "stickers-370x320").glob("*.png"))
    natural = sorted((output / "stickers-cut").glob("*.png"))
    assert len(prepared) == len(natural) == 8
    for canvas_path, cut_path in zip(prepared, natural):
        with Image.open(canvas_path) as canvas:
            assert canvas.mode == "RGBA"
            assert canvas.size == (370, 320)
            alpha = np.asarray(canvas.getchannel("A"))
            occupied = np.argwhere(alpha > 0)
            top, left = occupied.min(axis=0)
            bottom, right = occupied.max(axis=0)
            assert min(top, left, 319 - bottom, 369 - right) >= 10
        with Image.open(cut_path) as cut:
            assert cut.mode == "RGBA"
            assert cut.size != (370, 320)

    assert _sha256(source) == original_hash
    assert report["visual_qa"]["human_review_required"] is True


def test_old_preset_migration_and_cli_select_unframed_ai_auto(tmp_path):
    preset = StudioConfig()
    payload = {
        "schema_version": 2,
        "engine": {key: value for key, value in preset.__dict__["engine"].__dict__.items()
                   if key not in ("analysis_mode", "ai_mode")},
        "pipeline": preset.__dict__["pipeline"].__dict__,
    }
    path = tmp_path / "legacy-preset.json"
    import json
    path.write_text(json.dumps(payload), encoding="utf-8")
    loaded = StudioConfig.load(path)
    assert loaded.engine.analysis_mode == "grid"
    assert loaded.engine.ai_mode == "off"

    from line_sticker_pipeline.cli import build_parser, settings_from_args
    args = build_parser().parse_args([
        "input", "output", "--analysis-mode", "unframed", "--ai-mode", "auto",
    ])
    settings = settings_from_args(args)
    assert settings.engine.analysis_mode == "unframed"
    assert settings.engine.ai_mode == "auto"


@pytest.mark.parametrize('ai_mode', ['off', 'on'])
def test_unframed_review_required_fails_closed_even_with_regions_and_ai_advice(tmp_path, monkeypatch, ai_mode):
    from line_sticker_pipeline import unframed_detection, openrouter_client
    source=tmp_path/'uncertain.png'
    Image.new('RGB',(80,80),(240,10,200)).save(source)
    monkeypatch.setattr(unframed_detection,'detect_unframed_regions',lambda image,expected_count=0,**_: (
        [(10,10,40,40)],[np.full((40,40),255,np.uint8)],
        {'status':'review_required','reason':'overlapping candidates'}))
    if ai_mode=='on':
        monkeypatch.setattr(openrouter_client,'review_sheet',lambda *args,**kwargs:{'status':'ok','response':'looks usable'})
    output=tmp_path/'new-run'
    with pytest.raises(ValueError,match='unframed analysis blocked'):
        StickerEngine(EngineConfig(analysis_mode='unframed',ai_mode=ai_mode)).process_sheet(source,output)
    assert not list(output.rglob('*.png'))


def test_unframed_inspect_mask_mismatch_blocks_before_ai_or_export(tmp_path, monkeypatch):
    from line_sticker_pipeline import openrouter_client
    source=tmp_path/'sheet.png'; _make_unframed_sheet(source)
    called=[]
    monkeypatch.setattr(openrouter_client,'review_sheet',lambda *args,**kwargs:called.append(args))
    output=tmp_path/'new-run'
    with pytest.raises(ValueError,match='masks changed since Inspect') as exc:
        StickerEngine(EngineConfig(analysis_mode='unframed',ai_mode='on')).process_sheet(
            source,output,expected_count=8,expected_mask_sha256='0'*64)
    assert exc.value.analysis_report['mask_sha256'] != '0'*64
    assert not called
    assert not list(output.rglob('*.png'))


def test_unframed_mask_false_positive_and_miss_area_stay_within_five_percent():
    image = Image.new("RGB", (1280, 560), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    truth = np.zeros((560, 1280), dtype=bool)
    for row in range(2):
        for col in range(4):
            x, y = 28 + col * 310, 28 + row * 260
            draw.ellipse((x, y, x + 215, y + 205), fill="white")
            draw.ellipse((x + 16, y + 16, x + 199, y + 189), fill=(20, 80 + col * 25, 190))
            draw.ellipse((x + 70, y + 58, x + 112, y + 100), fill=(255, 210, 40))
            # Build expected binary silhouette on a temporary plane for this region.
            plane = Image.new("1", (1280, 560))
            ImageDraw.Draw(plane).ellipse((x, y, x + 215, y + 205), fill=1)
            truth |= np.asarray(plane, dtype=bool)

    rects, masks, report = detect_unframed_regions(np.asarray(image)[:, :, ::-1].copy())
    predicted = np.zeros_like(truth)
    for (x, y, width, height), mask in zip(rects, masks):
        predicted[y:y + height, x:x + width] |= mask > 0
    expected_area = int(truth.sum())
    false_positive_area = int((predicted & ~truth).sum())
    missed_area = int((~predicted & truth).sum())

    assert report["status"] == "ok"
    assert len(rects) == 8  # Item count remains exact; 5% applies to pixel-area error.
    assert false_positive_area / expected_area * 100 <= 5
    assert missed_area / expected_area * 100 <= 5


def test_unframed_single_sticker_preview_matches_engine_export(tmp_path):
    from line_sticker_pipeline.batch_project import BatchProject
    from line_sticker_pipeline.single_sticker import preview_sticker
    source=tmp_path/'source'/'two.png'; source.parent.mkdir()
    image=Image.new('RGB',(500,240),(243,12,208)); draw=ImageDraw.Draw(image)
    draw.ellipse((25,25,205,215),fill='white'); draw.ellipse((280,25,460,215),fill='white')
    draw.ellipse((45,45,185,195),fill=(30,90,180)); draw.ellipse((300,45,440,195),fill=(190,70,40))
    image.save(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]
    project.update([job.id],{'analysis_mode':'unframed','ai_mode':'off'})
    project.job(job.id).expected_count=2
    config=project.effective(project.job(job.id))
    preview=preview_sticker(project,job.id,1)
    report=StickerEngine(config).process_sheet(source,tmp_path/'engine-output',expected_count=2)
    assert np.array_equal(preview['artwork'],np.asarray(Image.open(tmp_path/'engine-output'/'cut'/'01.png')))
    assert np.array_equal(preview['rgba'],np.asarray(Image.open(tmp_path/'engine-output'/'01.png')))
    assert preview['crop_risk'] is None and report['analysis']['status']=='ok'
