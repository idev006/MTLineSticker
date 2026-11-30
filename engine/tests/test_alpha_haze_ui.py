"""Native settings and transparent, advisory alpha-haze preview reporting."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import numpy as np
from PySide6.QtWidgets import QApplication

from line_sticker_pipeline.batch_ui import SettingsForm
from line_sticker_pipeline.engine import EngineConfig
from line_sticker_pipeline.sticker_task_ui import ComparisonDialog


def test_haze_controls_require_explicit_auto_opt_in():
    app = QApplication.instance() or QApplication([])
    form = SettingsForm()
    form.display(EngineConfig(background_mode='auto'))
    assert form.inputs['alpha_haze_cleanup'].isEnabled()
    assert not form.inputs['alpha_haze_cleanup'].isChecked()
    assert not form.inputs['alpha_haze_threshold'].isEnabled()
    assert not form.inputs['alpha_haze_guard'].isEnabled()
    changes = []
    form.changed.connect(lambda key, value: changes.append((key, value)))
    form.inputs['alpha_haze_cleanup'].setChecked(True)
    assert changes[-1] == ('alpha_haze_cleanup', True)
    assert form.inputs['alpha_haze_threshold'].isEnabled()
    assert form.inputs['alpha_haze_guard'].isEnabled()
    form.inputs['alpha_haze_threshold'].setValue(64)
    form.inputs['alpha_haze_guard'].setValue(4)
    for mode in ('keep', 'remove'):
        form.inputs['background_mode'].setCurrentIndex(form.inputs['background_mode'].findData(mode))
        assert not form.inputs['alpha_haze_cleanup'].isEnabled()
        assert not form.inputs['alpha_haze_threshold'].isEnabled()
        assert not form.inputs['alpha_haze_guard'].isEnabled()
        assert form.values()['alpha_haze_cleanup'] is True
        assert form.values()['alpha_haze_threshold'] == 64
        assert form.values()['alpha_haze_guard'] == 4
    form.inputs['background_mode'].setCurrentIndex(form.inputs['background_mode'].findData('auto'))
    assert form.inputs['alpha_haze_threshold'].isEnabled()
    assert 'การป้องกัน' in form.inputs['alpha_haze_cleanup'].toolTip()
    form.close()


def test_haze_preview_reports_evidence_without_visual_pass_claim():
    app = QApplication.instance() or QApplication([])
    rgba = np.full((32,32,4),255,np.uint8)
    report = {'status':'REVIEW_REQUIRED', 'candidate_pixels':400,
              'removed_pixels':300, 'remaining_low_alpha_pixels':100,
              'warning':'Detached translucent artwork may be removed.'}
    dialog = ComparisonDialog(rgba,None,1,crop_preview={
        'haze_report':report,'aligned_source':rgba,'aligned_result':rgba})
    text = dialog.haze_note.text()
    assert dialog.haze_note.wordWrap()
    assert 'REVIEW_REQUIRED' in text
    assert 'อาจเป็นฝ้า: 400 px' in text
    assert 'ลบแล้ว: 300 px' in text
    assert 'ความทึบต่ำที่เหลือ: 100 px' in text
    from line_sticker_pipeline.thai_ui import thai_message
    assert thai_message(report['warning']) in text
    assert 'เทียบพิกเซลต้นฉบับ' in text
    assert dialog.source_compare.isEnabled()
    dialog.close()
