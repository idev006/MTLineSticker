"""Property panel grouping (docs/architecture/SETTINGS_UX_DESIGN.md)."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

from line_sticker_pipeline.engine import EngineConfig
from line_sticker_pipeline.settings_layout import LAYOUT, STYLE_PRESETS, CUSTOM_STYLE, matching_style, visible

pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication


def app():
    return QApplication.instance() or QApplication([])


def test_every_engine_setting_has_a_place_and_presets_are_valid():
    config = EngineConfig()
    for key in LAYOUT:
        assert hasattr(config, key)
    for _, values in STYLE_PRESETS.values():
        for key, value in values.items():
            assert key in LAYOUT and type(value) is type(getattr(config, key))
    assert matching_style({}) == CUSTOM_STYLE


def test_rows_follow_sheet_type_and_advanced_switch():
    assert visible('unframed_shadow_rim', 'unframed', False) and not visible('unframed_shadow_rim', 'grid', True)
    assert visible('frame_cut_method', 'grid', False) and not visible('frame_cut_method', 'unframed', True)
    assert not visible('bg_softness', 'grid', False) and visible('bg_softness', 'grid', True)


def test_form_hides_rows_and_reports_hidden_overrides():
    app()
    from line_sticker_pipeline.batch_ui import SettingsForm
    form = SettingsForm(); form.show_advanced.setChecked(False)
    rows = lambda key: form.rows[key].isRowVisible(form.inputs[key])
    form.display(EngineConfig(analysis_mode='grid'), {'bg_softness': 3})
    assert rows('frame_cut_method') and not rows('unframed_pocket_cleanup') and not rows('bg_softness')
    assert not form.hidden_note.isHidden() and 'ความนุ่ม' in form.hidden_note.text()
    form.display(EngineConfig(analysis_mode='unframed'), {})
    assert rows('unframed_pocket_cleanup') and not rows('frame_cut_method') and form.hidden_note.isHidden()
    form.show_advanced.setChecked(True)
    assert rows('bg_softness')


def test_advanced_switch_is_remembered():
    app()
    from line_sticker_pipeline.batch_ui import SettingsForm
    SettingsForm().show_advanced.setChecked(True)
    assert SettingsForm().show_advanced.isChecked()
    SettingsForm().show_advanced.setChecked(False)
    assert not SettingsForm().show_advanced.isChecked()


def test_style_preset_matches_and_emits_whole_sheet_values():
    app()
    from line_sticker_pipeline.batch_ui import SettingsForm
    form = SettingsForm(); chosen = []
    form.styleChosen.connect(chosen.append)
    form.display(EngineConfig(analysis_mode='unframed', unframed_shadow_rim=True, background_mode='auto'))
    assert form.style.currentData() == 'white_with_shadow'
    form.display(EngineConfig(analysis_mode='grid', frame_cut_method='fixed_inset'))
    assert form.style.currentData() == CUSTOM_STYLE
    form.choose_style(form.style.findData('white_on_colour'))
    assert chosen == [STYLE_PRESETS['white_on_colour'][1]]
    form.set_sheet_modes_enabled(False)
    assert not form.style.isEnabled()


def test_window_applies_a_style_to_the_sheet(tmp_path):
    app()
    from PIL import Image
    from line_sticker_pipeline.batch_ui import BatchWindow
    source = tmp_path / 'sheet.png'; Image.new('RGB', (40, 40), 'white').save(source)
    window = BatchWindow(); window.import_paths([str(source)])
    window.current_id = window.project.jobs[0].id; window.refresh_properties()
    form = window.item_form
    form.choose_style(form.style.findData('white_with_shadow'))
    job = window.project.job(window.current_id)
    assert job.overrides['analysis_mode'] == 'unframed' and job.overrides['unframed_shadow_rim'] is True
    assert form.style.currentData() == 'white_with_shadow'
    window.default_form.choose_style(window.default_form.style.findData('printed_frame'))
    assert window.project.defaults.analysis_mode == 'grid'
    window.dirty = False; window.close()


def test_line_kinds_use_their_own_limits(tmp_path):
    import numpy as np
    from PIL import Image
    from line_sticker_pipeline.canvas import CanvasConfig, export_canvases, line_validator
    import json
    rgba = np.zeros((60, 80, 4), np.uint8); rgba[5:55, 5:75] = (200, 30, 30, 255)
    source = tmp_path / '01.png'; Image.fromarray(rgba).save(source)
    assert line_validator(CanvasConfig())[0] == 'sticker'
    for config, kind in ((CanvasConfig(240, 240, 10), 'main'), (CanvasConfig(96, 74, 2), 'tab')):
        root = export_canvases([source], tmp_path / kind, config)
        record = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))['stickers'][0]
        assert record['line_kind'] == kind and record['line_technical_pass'], record['line_issues']


def test_export_warns_when_count_is_not_a_line_set(monkeypatch):
    app()
    from PySide6.QtWidgets import QFileDialog, QMessageBox
    from line_sticker_pipeline import review_export
    from line_sticker_pipeline.batch_ui import BatchWindow
    window = BatchWindow(); asked = []; pickers = []
    monkeypatch.setattr(review_export, 'reviewed_rows', lambda project: [object()] * 7)
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: asked.append(a[2]) or QMessageBox.No)
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: pickers.append(1) or '')
    window.export_results()
    assert asked and '7' in asked[0] and not pickers
    monkeypatch.setattr(review_export, 'reviewed_rows', lambda project: [object()] * 8)
    asked.clear(); window.export_results()
    assert not asked and pickers
    window.dirty = False; window.close()
