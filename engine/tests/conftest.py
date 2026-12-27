"""Shared test isolation.

Desktop windows remember the output folder and window geometry in
settings/settings.ini. Tests must never overwrite the settings of the person
running them, so that file is redirected to a per-test one, and the registry
values of earlier versions are not read.
"""
import os

import pytest


@pytest.fixture(autouse=True)
def isolated_qsettings(tmp_path, monkeypatch):
    try:
        from line_sticker_pipeline import app_settings
    except ImportError:
        yield None
        return
    path = tmp_path / 'qsettings.ini'
    monkeypatch.setattr(app_settings, 'settings_file', lambda: path)
    monkeypatch.setattr(app_settings, 'old_values', dict)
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
