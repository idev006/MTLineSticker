"""Public pipeline callers must not silently replace an earlier run."""
import hashlib
from pathlib import Path

import pytest
from PIL import Image

from line_sticker_pipeline.engine import EngineConfig
from line_sticker_pipeline.options import PipelineOptions
from line_sticker_pipeline.pipeline import ProductionPipeline


def snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


@pytest.mark.parametrize('artifact', [
    'frames/01.png', 'stickers-370x320/01.png', 'stickers-cut/01.png',
    'package/line_submission.zip', 'production_report.json',
    'visual_qa_report.json', 'visual_qa_sheet.png', 'visual_qa_cut_sheet.png',
])
@pytest.mark.parametrize('mode', ['line_sticker', 'frame_crop'])
def test_previous_results_rejected_before_any_write(tmp_path, artifact, mode, monkeypatch):
    source = tmp_path / 'input'; source.mkdir()
    output = tmp_path / 'output'; target = output / artifact
    target.parent.mkdir(parents=True); target.write_bytes(b'previous result')
    work = output / '.work'; work.mkdir()
    (work / 'jobs.sqlite3').write_bytes(b'previous database must not be opened')
    before = snapshot(tmp_path)
    def forbidden(*args, **kwargs):
        pytest.fail('Existing output must be rejected before scanning')
    monkeypatch.setattr('line_sticker_pipeline.pipeline.scan_folder', forbidden)
    with pytest.raises(FileExistsError, match='new run folder'):
        ProductionPipeline(EngineConfig(output_mode=mode)).run_folder(source, output)
    assert snapshot(tmp_path) == before
    assert not (work / 'project.lock').exists()


@pytest.mark.parametrize('precreated', [False, True])
def test_fresh_export_allows_preflight_and_unpublished_work(tmp_path, precreated, monkeypatch):
    source = tmp_path / 'input'; source.mkdir()
    Image.new('RGBA', (30, 30), 'white').save(source / 'sheet.png')
    output = tmp_path / 'output'
    if precreated:
        (output / '.work').mkdir(parents=True)
        (output / 'input.project.json').write_text('preflight evidence')
        (output / '.work' / 'note.txt').write_text('interrupted run evidence')
    before = snapshot(output) if output.exists() else {}
    def run(runner, sheets, destination, **kwargs):
        destination.mkdir(parents=True, exist_ok=True)
        Image.new('RGBA', (30, 30), 'white').save(destination / '01.png')
        return [{'source_path': str(sheets[0]), 'output_dir': str(destination),
                 'stickers': [{'output_file': '01.png'}]}]
    monkeypatch.setattr('line_sticker_pipeline.pipeline.ParallelBatchRunner.run', run)
    report = ProductionPipeline(EngineConfig(output_mode='frame_crop'),
                                PipelineOptions(workers=1)).run_folder(source, output)
    assert report['outputs'] == 1
    assert (output / 'frames' / '01.png').is_file()
    assert all(snapshot(output)[name] == digest for name, digest in before.items())
    # A completed run must never be reused, even with identical inputs/settings.
    completed = snapshot(output)
    with pytest.raises(FileExistsError, match='new run folder'):
        ProductionPipeline(EngineConfig(output_mode='frame_crop')).run_folder(source, output)
    assert snapshot(output) == completed
