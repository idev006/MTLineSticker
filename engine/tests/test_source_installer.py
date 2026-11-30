"""Release packaging must preserve old builds and exclude private artwork."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile

import pytest


@pytest.fixture
def builder(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[2] / 'tools/build_source_installer.py'
    spec = importlib.util.spec_from_file_location('source_installer_test', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / 'workspace'
    files = {
        'engine/pyproject.toml': '[project]\nversion = "0.3.1"\n',
        'engine/README.md': 'Engine',
        'engine/src/example.py': 'VALUE = 1',
        'engine/tests/test_example.py': 'def test_example(): pass',
        'engine/tools/studio_launcher.ps1': '# launcher',
        'tools/build_source_installer.py': '# builder',
        'tools/launchers/setup.ps1': '# setup',
        'docs/user/USER_MANUAL_TH.md': '# Manual',
        'docs/user/STICKER_PROMPTS_TH.md': '# Prompts',
        'Install.bat': '@echo off',
        'Start.bat': '@echo off',
        'README-TH.txt': 'Readme',
        'input/private.png': 'PRIVATE SOURCE',
        'output/private.png': 'PRIVATE RESULT',
        'sets/private.png': 'PRIVATE SET',
        'assets/icons/studio.png': 'SHIPPED ICON',
        'engine/src/__pycache__/cached.pyc': 'CACHE',
        'engine/src/session.log': 'LOG',
    }
    for name, body in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')
    monkeypatch.setattr(module, 'ROOT', root)
    return module


def test_release_allowlist_and_checksums(builder, tmp_path):
    out = tmp_path / 'new release'
    builder.main(['--output-dir', str(out)])
    archive = next(out.glob('*.zip'))
    with zipfile.ZipFile(archive) as package:
        names = set(package.namelist())
        assert 'MTLineSticker/engine/src/example.py' in names
        assert 'MTLineSticker/assets/icons/studio.png' in names
        assert 'MTLineSticker/docs/user/USER_MANUAL_TH.html' in names
        assert not any('private' in name or '__pycache__' in name or name.endswith('.log') for name in names)
        sums = json.loads(package.read('MTLineSticker/SHA256SUMS.json'))
        assert names == {'MTLineSticker/' + name for name in sums} | {'MTLineSticker/SHA256SUMS.json'}
        for name, expected in sums.items():
            assert hashlib.sha256(package.read('MTLineSticker/' + name)).hexdigest() == expected
    assert archive.with_suffix('.zip.sha256').read_text().split()[0] == hashlib.sha256(archive.read_bytes()).hexdigest()


@pytest.mark.parametrize('extension', ['.zip', '.zip.sha256'])
def test_existing_release_is_untouched(builder, tmp_path, extension):
    out = tmp_path / 'old release'
    out.mkdir()
    existing = out / ('MT-Line-Sticker-Studio-0.3.1-Windows-Setup' + extension)
    existing.write_bytes(b'original release')
    with pytest.raises(FileExistsError, match='new --output-dir'):
        builder.main(['--output-dir', str(out)])
    assert existing.read_bytes() == b'original release'
    assert list(out.iterdir()) == [existing]
    assert not (builder.ROOT / 'docs/user/USER_MANUAL_TH.html').exists()
