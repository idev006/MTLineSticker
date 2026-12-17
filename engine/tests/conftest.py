"""Shared test isolation.

Desktop windows remember the output folder and window geometry in QSettings,
which on Windows is the user's registry. Tests must never overwrite the
settings of the person running them, so every QSettings created by the UI
modules is redirected to a per-test INI file.
"""
import importlib
import os

import pytest

_UI_MODULES = ('line_sticker_pipeline.batch_ui', 'line_sticker_pipeline.canvas_ui')


@pytest.fixture(autouse=True)
def isolated_qsettings(tmp_path, monkeypatch):
    try:
        from PySide6.QtCore import QSettings
    except ImportError:
        yield None
        return
    path = tmp_path / 'qsettings.ini'

    def factory(*_args, **_kwargs):
        return QSettings(str(path), QSettings.IniFormat)

    for name in _UI_MODULES:
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue
        monkeypatch.setattr(module, 'QSettings', factory)
    yield path


@pytest.fixture(autouse=True)
def isolated_openrouter_settings(tmp_path, monkeypatch):
    """Tests never read or replace the API key of the person running them."""
    if os.environ.get('MT_OPENROUTER_LIVE_TEST') == '1':
        yield None
        return
    from line_sticker_pipeline import openrouter_client
    user = tmp_path / 'own' / '.env'
    legacy = tmp_path / 'program' / 'openrouter.toml'
    legacy.parent.mkdir(); user.parent.mkdir()
    legacy.write_text('api_key = "test-only"\nmodel = "test/vision"\n', encoding='utf-8')
    monkeypatch.delenv('OPENROUTER_API_KEY', raising=False)
    monkeypatch.setattr(openrouter_client, 'settings_path', lambda: user)
    monkeypatch.setattr(openrouter_client, 'legacy_settings_paths', lambda: [legacy])
    yield user, legacy
