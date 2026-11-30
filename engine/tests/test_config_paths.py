import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
from PIL import Image, ImageDraw

from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.cli import build_parser, settings_from_args
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.parallel import ParallelBatchRunner


def test_preset_roundtrip_and_cli_precedence(tmp_path):
    preset = StudioConfig()
    preset.engine.fit_margin = 24
    preset.engine.remove_frame_numbers = True
    preset.pipeline.workers = 3
    preset.pipeline.recursive = True
    path = tmp_path / 'settings.json'
    preset.save(path)
    assert StudioConfig.load(path) == preset
    args = build_parser().parse_args(['in','out','--config',str(path),'--workers','2',
                                     '--no-remove-frame-numbers','--no-recursive'])
    loaded = settings_from_args(args)
    assert loaded.engine.fit_margin == 24
    assert loaded.pipeline.workers == 2
    assert not loaded.engine.remove_frame_numbers
    assert not loaded.pipeline.recursive


@pytest.mark.parametrize('field,value', [('workers',0),('workers',True),('workers','2')])
def test_invalid_values_rejected(tmp_path, field, value):
    path = tmp_path/'preset.json'
    StudioConfig().save(path)
    data = json.loads(path.read_text())
    data['pipeline'][field] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError): StudioConfig.load(path)


def test_invalid_schema_and_atomic_save(tmp_path, monkeypatch):
    path = tmp_path/'preset.json'
    StudioConfig().save(path)
    original = path.read_bytes()
    def fail(*args): raise OSError('simulated replace failure')
    monkeypatch.setattr(Path, 'replace', fail)
    with pytest.raises(OSError): StudioConfig().save(path)
    assert path.read_bytes() == original
    assert not list(tmp_path.glob('*.tmp'))
    path.write_text('{"schema_version":999}')
    with pytest.raises(ValueError): StudioConfig.load(path)


@pytest.mark.parametrize('platform,env_key,tail', [
    ('win32','APPDATA',('custom','MTLineSticker')),
    ('linux','XDG_CONFIG_HOME',('custom','MTLineSticker')),
    ('darwin',None,('Library','Application Support','MTLineSticker'))])
def test_os_config_policy(tmp_path, monkeypatch, platform, env_key, tail):
    monkeypatch.setattr(sys,'platform',platform)
    monkeypatch.setattr(Path,'home',lambda: tmp_path)
    if env_key: monkeypatch.setenv(env_key,str(tmp_path/'custom'))
    assert PathManager.config_dir() == tmp_path.joinpath(*tail)


def test_core_import_never_imports_qt():
    subprocess.run([sys.executable,'-c',
        "import line_sticker_pipeline.config, line_sticker_pipeline.pipeline; "
        "import sys; assert not any(x.startswith('PySide6') for x in sys.modules)"],check=True)


def test_serial_parallel_multiple_sheet_equivalence(tmp_path):
    sources=[]
    for folder,color in [('a','red'),('b','blue'),('c','orange')]:
        source=tmp_path/folder/'sheet.png'
        source.parent.mkdir()
        im=Image.new('RGB',(300,280),'white')
        draw=ImageDraw.Draw(im)
        draw.rectangle((10,10,280,260),outline='black',width=4)
        draw.ellipse((70,70,210,210),fill=color)
        im.save(source)
        sources.append(source)
    serial=ParallelBatchRunner(workers=1).run(sources,tmp_path/'serial')
    parallel=ParallelBatchRunner(workers=2).run(reversed(sources),tmp_path/'parallel')
    assert [x['source_path'] for x in serial] == [x['source_path'] for x in parallel]
    assert [x['stickers'][0]['sha256'] for x in serial] == [x['stickers'][0]['sha256'] for x in parallel]
    assert len({x['output_dir'] for x in parallel}) == 3
