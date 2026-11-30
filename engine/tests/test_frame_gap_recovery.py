"""Evidence-backed recovery for frame borders interrupted by artwork."""
import os
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.engine import EngineConfig, StickerEngine, read_color_image
from line_sticker_pipeline.frame_detection import (
    _recover_lattice_holes, _recover_color_supported_lattice_holes,
    detect_ink_frames, detect_ink_frames_with_diagnostics,
)
from line_sticker_pipeline.sheet_preflight import geometry_report
from line_sticker_pipeline.batch_project import BatchProject, run_project


def regular_grid(columns=4, rows=2, missing=(0, 1)):
    """Return a black 95px cell grid and detected peers with one cell absent."""
    image = Image.new("RGBA", (430, 220), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    frames = []
    xs = [10 + index * 105 for index in range(columns)]
    ys = [10 + index * 105 for index in range(rows)]
    for row, y in enumerate(ys):
        for col, x in enumerate(xs):
            draw.rectangle((x, y, x + 94, y + 94), outline=(0, 0, 0, 255), width=3)
            if (row, col) != missing:
                frames.append((x, y, 95, 95))
    rgba = np.asarray(image)
    gray = cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2GRAY)
    dark = (gray <= 85) & (rgba[..., 3] > 32)
    return image, dark, frames


def colored_grid(missing=((1, 2), (1, 3)), weak_side=None, candidate_color=None):
    """A mint-rule 4x2 grid; omitted peers model contours rejected as frames."""
    image=Image.new('RGBA',(430,220),(255,255,255,255))
    draw=ImageDraw.Draw(image)
    frames=[]; holes=set(missing)
    for row,y in enumerate((10,115)):
        for col,x in enumerate((10,115,220,325)):
            rect=(x,y,95,95)
            color=(255,0,0,255) if candidate_color==(row,col) else (145,235,105,255)
            draw.rectangle((x,y,x+94,y+94),outline=color,width=3)
            if (row,col) not in holes: frames.append(rect)
    if weak_side:
        row,col,side=weak_side; x=10+col*105; y=10+row*105
        if side=='top': draw.rectangle((x+15,y,x+80,y+3),fill=(255,255,255,255))
        elif side=='bottom': draw.rectangle((x+15,y+91,x+80,y+94),fill=(255,255,255,255))
        elif side=='left': draw.rectangle((x,y+15,x+3,y+80),fill=(255,255,255,255))
        elif side=='right': draw.rectangle((x+91,y+15,x+94,y+80),fill=(255,255,255,255))
    rgba=np.asarray(image)
    hsv=cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2HSV)
    visible=rgba[...,3]>32
    color_masks=[]
    for center in range(0,180,15):
        delta=np.abs(hsv[...,0].astype(np.int16)-center)
        delta=np.minimum(delta,180-delta)
        color_masks.append((delta<=12)&(hsv[...,1]>=35)&visible)
    return color_masks,frames


def test_recovers_supported_interior_lattice_hole():
    _, dark, frames = regular_grid(missing=(0, 1))
    assert _recover_lattice_holes(dark, frames) == [(115, 10, 95, 95)]


@pytest.mark.parametrize("missing", [(0, 2), (1, 1)])
def test_recovers_supported_edge_hole_with_three_neighbors(missing):
    _, dark, frames = regular_grid(missing=missing)
    assert len(_recover_lattice_holes(dark, frames)) == 1


def test_rejects_hole_when_any_border_side_is_weak():
    image, dark, frames = regular_grid(missing=(0, 1))
    draw = ImageDraw.Draw(image)
    draw.rectangle((130, 10, 180, 13), fill=(255, 255, 255, 255))
    rgba = np.asarray(image)
    gray = cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2GRAY)
    weak_dark = (gray <= 85) & (rgba[..., 3] > 32)
    assert _recover_lattice_holes(weak_dark, frames) == []


def test_rejects_when_more_than_allowed_holes_or_peer_is_missing():
    _, dark, frames = regular_grid(missing=(0, 1))
    incomplete_peers = [rect for rect in frames if rect != (10, 115, 95, 95)]
    assert _recover_lattice_holes(dark, incomplete_peers) == []


def test_rejects_corner_hole_with_only_two_orthogonal_peers():
    _, dark, frames = regular_grid(columns=3, missing=(0, 0))
    assert len(frames) == 5
    assert _recover_lattice_holes(dark, frames) == []


def test_rejects_irregular_lattice_and_overlapping_cells():
    _, dark, frames = regular_grid(missing=(0, 1))
    irregular = [(x + (45 if x > 300 else 0), y, w, h) for x, y, w, h in frames]
    assert _recover_lattice_holes(dark, irregular) == []
    overlapping = [(x, y, 110, h) for x, y, w, h in frames]
    assert _recover_lattice_holes(dark, overlapping) == []


def test_recovers_two_color_supported_holes_with_peer_hue_agreement():
    masks,frames=colored_grid()
    assert _recover_color_supported_lattice_holes(masks,frames)==[
        (220,115,95,95),(325,115,95,95)
    ]


def test_rejects_color_candidate_with_weak_side():
    masks,frames=colored_grid(weak_side=(1,3,'bottom'))
    assert _recover_color_supported_lattice_holes(masks,frames)==[]


def test_rejects_color_candidate_when_its_rule_hue_differs_from_peers():
    masks,frames=colored_grid(missing=((1,3),),candidate_color=(1,3))
    assert _recover_color_supported_lattice_holes(masks,frames)==[]


def test_rejects_color_recovery_for_more_than_two_holes():
    masks,frames=colored_grid(missing=((1,1),(1,2),(1,3)))
    assert _recover_color_supported_lattice_holes(masks,frames)==[]


def test_real_love_love_sheet_recovers_all_eight_frames_when_fixture_is_configured(tmp_path):
    raw_path = os.environ.get("MT_LOVE_LOVE_FRAME_FIXTURE")
    if not raw_path:
        pytest.skip("Set MT_LOVE_LOVE_FRAME_FIXTURE to the real 7-of-8 source sheet")
    image = read_color_image(Path(raw_path))
    frames, inferred = detect_ink_frames_with_diagnostics(image)
    assert len(frames) == 8
    assert frames[1] == (485, 6, 464, 401)
    assert inferred == [frames[1]]
    assert [(x, y) for x, y, _, _ in frames] == sorted(
        ((x, y) for x, y, _, _ in frames), key=lambda point: (point[1], point[0])
    )
    report = geometry_report(image, frames, lambda _: EngineConfig(), 8, inferred)
    assert report['count'] == 8
    assert report['frames'][1]['inferred'] is True
    assert any('Sticker 2: frame reconstructed' in warning for warning in report['warnings'])
    engine_report = StickerEngine(EngineConfig(output_mode='frame_crop')).process_sheet(
        Path(raw_path), tmp_path / 'frame-diagnostic'
    )
    assert engine_report['inferred_frame_rects'] == [list(frames[1])]
    assert engine_report['stickers'][1]['frame_inferred'] is True
    project = BatchProject()
    project.add_files([raw_path])
    job = project.jobs[0]
    job.expected_count = 8
    progress = []
    outcomes = run_project(project, tmp_path / 'batch-output', progress=lambda *event: progress.append(event))
    outcome = outcomes[job.id]
    assert outcome['status'] == 'COMPLETED'
    assert outcome['inferred_frames'] == [2]
    assert any('Sticker 2: frame reconstructed' in warning for warning in outcome['warnings'])
    assert any('reconstructed frame(s): 02' in message for _, _, message in progress)
    project.apply_outcomes(outcomes)
    assert project.job(job.id).inferred_frames == [2]
    assert project.job(job.id).warnings == outcome['warnings']
    project_path = tmp_path / 'batch-project.json'
    project.save(project_path)
    reloaded = BatchProject.load(project_path)
    assert reloaded.job(job.id).inferred_frames == [2]
    assert reloaded.job(job.id).warnings == outcome['warnings']


def test_real_khen_noi_sheet_one_recovers_two_green_rule_frames():
    raw_path=os.environ.get('MT_KHEN_NOI_1_FIXTURE')
    if not raw_path:
        pytest.skip('Set MT_KHEN_NOI_1_FIXTURE to the real six-of-eight green sheet')
    frames,inferred=detect_ink_frames_with_diagnostics(read_color_image(Path(raw_path)))
    assert len(frames)==8
    assert inferred==[(965,412,472,403),(1442,412,472,403)]


def test_real_khen_noi_sheet_two_keeps_weak_fourth_side_blocked():
    raw_path=os.environ.get('MT_KHEN_NOI_2_FIXTURE')
    if not raw_path:
        pytest.skip('Set MT_KHEN_NOI_2_FIXTURE to the real seven-of-eight green sheet')
    frames,inferred=detect_ink_frames_with_diagnostics(read_color_image(Path(raw_path)))
    assert len(frames)==7
    assert inferred==[]
