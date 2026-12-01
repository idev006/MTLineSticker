"""About dialog: developer, version, release date-time and the text manual."""
import os
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication, QMessageBox

from line_sticker_pipeline import about_ui, release
from line_sticker_pipeline.about_ui import AboutDialog, application_released, manual_text_path

ROOT = Path(__file__).resolve().parents[2]


def app():
    return QApplication.instance() or QApplication([])


def test_dialog_is_modal_and_shows_developer_version_and_release_time():
    app()
    dialog = AboutDialog()
    assert dialog.isModal()
    assert dialog.values['developer'].text() == 'MT (Masteriii)'
    assert dialog.values['version'].text() == about_ui.application_version()
    assert dialog.values['released'].text() == release.RELEASED
    dialog.close()


def test_release_stamp_is_valid_and_outside_the_install_fingerprint(monkeypatch):
    assert application_released() is not None                   # RELEASED is YYYY-MM-DD HH:MM
    assert 'RELEASED' not in (ROOT / 'engine' / 'pyproject.toml').read_text(encoding='utf-8')
    monkeypatch.setattr(release, 'RELEASED', 'not a date')
    app()
    dialog = AboutDialog()
    assert application_released() is None and dialog.values['released'].text() == 'ไม่ทราบ'
    dialog.close()


def test_manual_button_opens_the_text_manual(monkeypatch):
    app()
    opened = []
    monkeypatch.setattr(about_ui, 'open_text_file', opened.append)
    dialog = AboutDialog()
    dialog.manual_button.click()
    assert opened == [manual_text_path()]
    assert manual_text_path().name == 'USER_MANUAL_TH.md' and manual_text_path().is_file()
    dialog.close()


def test_missing_manual_warns_instead_of_failing(monkeypatch, tmp_path):
    app()
    warnings, opened = [], []
    monkeypatch.setattr(about_ui, 'manual_text_path', lambda: tmp_path / 'missing.md')
    monkeypatch.setattr(about_ui, 'open_text_file', opened.append)
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: warnings.append(args[2]))
    dialog = AboutDialog()
    dialog.manual_button.click()
    assert not opened and 'missing.md' in warnings[0]
    dialog.close()
