"""Fixes from the 2026-11-30 Desktop UI audit (B1-B4, U1-U3)."""
import os
import tomllib
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox, QPushButton

from line_sticker_pipeline.about_ui import AboutDialog, application_version
from line_sticker_pipeline.batch_ui import BatchWindow
from line_sticker_pipeline.engine import read_color_image
from line_sticker_pipeline.sheet_preflight import unframed_suggestion
from test_batch_project import make_sheet
from test_edge_unmix import _magenta_sheet

ROOT = Path(__file__).resolve().parents[2]


def app():
    return QApplication.instance() or QApplication([])


def test_about_shows_declared_version_not_stale_install_metadata():
    app()
    declared = tomllib.loads((ROOT / 'engine' / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    assert application_version() == declared
    dialog = AboutDialog()
    from PySide6.QtWidgets import QLabel
    assert any(f'เวอร์ชัน: {declared}' in label.text() for label in dialog.findChildren(QLabel))
    dialog.close()


def test_window_settings_never_touch_the_real_registry(isolated_qsettings):
    app()
    window = BatchWindow()
    assert Path(window.settings.fileName()) == isolated_qsettings
    window.dirty = False; window.close()


def test_reprocess_is_enabled_again_after_a_run(tmp_path):
    app()
    window = BatchWindow()
    path = tmp_path / 'in' / 'a.png'; make_sheet(path); window.project.add_files([path])
    job = window.project.jobs[0]; out = tmp_path / '01.png'; out.write_bytes(b'x'); job.outputs = [str(out)]
    window.refresh_tree(); window.current_id = job.id; window.frame.setValue(1)
    window.set_running(True)
    window.refresh_properties()          # what sticker_complete does before the worker finishes
    window.set_running(False)
    assert window.reprocess_one.isEnabled()
    window.dirty = False; window.close()


def test_export_reports_block_before_asking_for_a_folder(tmp_path, monkeypatch):
    app()
    window = BatchWindow()
    path = tmp_path / 'in' / 'a.png'; make_sheet(path); window.project.add_files([path])
    pickers, warnings = [], []
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: pickers.append(1) or str(tmp_path))
    monkeypatch.setattr(QMessageBox, 'warning', lambda *a: warnings.append(str(a[2])))
    window.export_results()
    assert warnings and not pickers
    window.dirty = False; window.close()


def test_output_root_is_asked_once_per_project_and_can_be_changed(tmp_path, monkeypatch):
    app()
    window = BatchWindow()
    first, second = tmp_path / 'first', tmp_path / 'second'; first.mkdir(); second.mkdir()
    answers = [str(first), str(second)]; pickers = []
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: pickers.append(1) or answers[len(pickers) - 1])
    assert window.require_output_root() == str(first)
    assert window.require_output_root() == str(first) and len(pickers) == 1
    assert window.change_output_root() == str(second) and len(pickers) == 2
    assert window.require_output_root() == str(second) and len(pickers) == 2
    first_project = tmp_path / 'p.json'; window.project.save(first_project)
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *a, **k: (str(first_project), ''))
    window.dirty = False; window.open_project()
    assert window.output_root is None                     # a different project asks again
    window.dirty = False; window.close()


def test_cancelled_output_choice_keeps_previous_root(tmp_path, monkeypatch):
    app()
    window = BatchWindow(); window.output_root = str(tmp_path)
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: '')
    assert window.change_output_root() is None and window.output_root == str(tmp_path)
    window.dirty = False; window.close()


def test_unframed_is_suggested_only_when_it_explains_the_sheet(tmp_path):
    source = tmp_path / 'sheet.png'; _magenta_sheet(source)
    image = read_color_image(source)
    assert unframed_suggestion(image, grid_count=1) == {'count': 2, 'grid_count': 1, 'certain': True}
    # Same count: still offered, but as a question for the user (Grid on a
    # frameless sheet "completes" with rectangles that keep the sheet colour).
    assert unframed_suggestion(image, grid_count=2) == {'count': 2, 'grid_count': 2, 'certain': False}
    assert unframed_suggestion(image, grid_count=1, expected_count=3) is None


def test_inspect_switches_only_this_sheet_to_unframed_and_reinspects(tmp_path, monkeypatch):
    app()
    window = BatchWindow()
    for name in ('a', 'b'):
        path = tmp_path / f'{name}.png'; _magenta_sheet(path); window.project.add_files([path])
    window.refresh_tree(); window.current_id = window.project.jobs[0].id
    from line_sticker_pipeline import workflow_ui
    seen = []

    def fake_exec(dialog):
        seen.append(dialog.report['analysis_mode'])
        if len(seen) == 1:
            dialog.choose_unframed(); return QDialog.Accepted
        return QDialog.Rejected
    monkeypatch.setattr(workflow_ui.PreflightDialog, 'exec', fake_exec)
    window.inspect_sheet()
    assert seen == ['grid', 'unframed']
    assert window.project.jobs[0].overrides.get('analysis_mode') == 'unframed'
    assert 'analysis_mode' not in window.project.jobs[1].overrides
    assert window.project.jobs[0].preflight_signature == ''
    window.dirty = False; window.close()


def test_history_comparison_is_labelled_as_history():
    app()
    import numpy as np
    from PySide6.QtWidgets import QLabel
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    rgba = np.zeros((20, 20, 4), np.uint8); rgba[5:15, 5:15] = 255
    dialog = ComparisonDialog(rgba, None, 3, decision=('history', 'ฉบับก่อนหน้าเทียบกับผลที่บันทึกปัจจุบัน'))
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    assert 'เทียบประวัติการแก้ไข' in dialog.windowTitle()
    assert 'ผลที่บันทึกปัจจุบัน' in texts and 'ตัวอย่างตามค่าปัจจุบัน' not in texts
    assert not any(text.startswith('พื้นหลัง: ฉบับก่อนหน้า') for text in texts)
    dialog.close()


def test_status_bar_reports_the_latest_action(tmp_path, monkeypatch):
    app()
    window = BatchWindow()
    path = tmp_path / 'in' / 'a.png'; make_sheet(path)
    window.import_paths([str(path)])
    assert window.statusBar().currentMessage().startswith('เพิ่ม 1 ชีตแล้ว')
    window.import_paths([str(path)])
    assert 'ไม่ได้เพิ่มชีตใหม่' in window.statusBar().currentMessage()
    target = tmp_path / 'p.json'
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *a, **k: (str(target), ''))
    assert window.save_project()
    assert window.statusBar().currentMessage() == 'บันทึกโปรเจกต์แล้ว: ' + str(target)
    window.dirty = False; window.close()


def test_settings_tabs_fit_the_property_panel():
    app()
    window = BatchWindow()
    form = window.item_form.sections
    assert [form.tabText(i) for i in range(form.count())] == ['ชีต', 'แยกตัวงาน', 'พื้นหลังและขอบ', 'ผลลัพธ์']
    assert window.inspector.minimumWidth() >= 380
    # Fonts differ per platform; the four tabs must stay narrower than the five old ones.
    from PySide6.QtWidgets import QTabWidget, QWidget
    old = QTabWidget()
    for text in ('ครอป', 'ล้างกรอบ', 'พื้นหลัง', 'ขอบภาพ', 'แยกชีต / AI'): old.addTab(QWidget(), text)
    assert form.tabBar().sizeHint().width() <= old.tabBar().sizeHint().width()
    window.dirty = False; window.close()


def test_dialogs_are_sized_to_the_available_screen():
    app()
    from PySide6.QtWidgets import QWidget
    from line_sticker_pipeline.window_fit import fit_to_screen
    widget = QWidget()
    area = widget.screen().availableGeometry()
    w, h = fit_to_screen(widget, 10000, 10000)
    assert w <= area.width() and h <= area.height() and widget.height() == h
    assert fit_to_screen(widget, 300, 200) == (300, 200)


def test_editor_opens_from_the_card_only_and_source_view_is_neutral(tmp_path):
    app()
    window = BatchWindow()
    texts = [b.text() for b in window.findChildren(QPushButton)]
    assert 'แก้ไขภาพสติกเกอร์นี้' not in texts and not hasattr(window, 'edit_pixels')
    assert window.source.background == '#E8E8E8' and 'เลือกชีต' in window.source.placeholder
    path = tmp_path / 'in' / 'a.png'; make_sheet(path); window.import_paths([str(path)])
    window.tree.setCurrentItem(window.tree.topLevelItem(0)); app().processEvents()
    assert not window.source.picture.isNull()
    window.tree.topLevelItem(0).setSelected(True)
    from PySide6.QtWidgets import QMessageBox
    import unittest.mock as mock
    with mock.patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
        window.remove_selected()
    assert window.source.picture.isNull()          # no stale image after removal
    window.dirty = False; window.close()
