"""Opt-in live contract test. Makes one billable OpenRouter request."""
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.engine import EngineConfig, StickerEngine
from line_sticker_pipeline.openrouter_client import load_local_settings


@pytest.mark.skipif(os.environ.get("MT_OPENROUTER_LIVE_TEST") != "1",
                    reason="set MT_OPENROUTER_LIVE_TEST=1 to make one live provider request")
def test_openrouter_live_advisory_contract(tmp_path):
    """Check real auth, model access, image upload, response and no source mutation."""
    settings = load_local_settings()
    mode = os.environ.get("MT_OPENROUTER_LIVE_MODE", "on").lower()
    assert mode in ("on", "auto")
    source = tmp_path / "synthetic-10-sticker-sheet.png"
    image = Image.new("RGB", (1220, 520), (243, 12, 208))
    draw = ImageDraw.Draw(image)
    for row in range(2):
        for col in range(5):
            x, y = 20 + col * 240, 20 + row * 250
            draw.ellipse((x, y, x + 190, y + 190), fill="white")
            # Near-background foreground makes Auto's ambiguity trigger live-testable.
            draw.ellipse((x + 18, y + 18, x + 172, y + 172), fill=(230, 30, 205))
            draw.ellipse((x + 70, y + 55, x + 118, y + 103), fill=(255, 210, 30))
    image.save(source)
    before = hashlib.sha256(source.read_bytes()).hexdigest()

    started = time.perf_counter()
    report = StickerEngine(EngineConfig(
        analysis_mode="unframed", ai_mode=mode, output_mode="frame_crop",
    )).process_sheet(source, tmp_path / "engine-output")
    elapsed_seconds = round(time.perf_counter() - started, 3)
    result = report["analysis"]["ai_review"]

    assert report["frames_detected"] == report["stickers_exported"] == 10
    if mode == "auto":
        assert report["analysis"]["ambiguous_background_pixels"] >= 500
    assert result["status"] == "advisory"
    assert result["mode"] == mode
    assert result["pixels_changed"] == 0
    assert result["model"] == settings["model"]
    assert result["response"].strip()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    response_text = result["response"].strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", response_text, re.DOTALL | re.IGNORECASE)
    parsed = json.loads(fenced.group(1) if fenced else response_text)
    assert isinstance(parsed.get("count"), int)
    count_error_percent = abs(parsed["count"] - 10) / 10 * 100
    assert count_error_percent <= 5

    evidence = {
        "provider": "OpenRouter",
        "mode": mode,
        "model": result["model"],
        "fixture": "synthetic 5x2 sheet; no user artwork transmitted",
        "engine_path": f"unframed Engine {mode.title()} mode; ten local frame-crop exports",
        "status": result["status"],
        "pixels_changed": result["pixels_changed"],
        "source_unchanged": True,
        "latency_seconds": result.get("latency_seconds", elapsed_seconds),
        "usage": result.get("usage"),
        "expected_count": 10,
        "reported_count": parsed["count"],
        "count_error_percent": count_error_percent,
        "response_characters": len(result["response"]),
        "response": result["response"],
    }
    output = Path(os.environ.get("MT_OPENROUTER_EVIDENCE_DIR", "output/openrouter-live"))
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    (output / f"live-test-{stamp}.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
