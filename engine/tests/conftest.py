"""Shared test isolation.

Desktop windows remember the output folder and window geometry in QSettings,
which on Windows is the user's registry. Tests must never overwrite the
settings of the person running them, so every QSettings created by the UI
modules is redirected to a per-test INI file.
"""
import importlib

import pytest

_UI_MODULES = ('line_sticker_pipeline.batch_ui', 'line_sticker_pipeline.canvas_ui', 'line_sticker_pipeline.ui')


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
