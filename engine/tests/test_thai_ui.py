"""Thai interface text with Arabic digits."""
import os
import re
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

pytest.importorskip('PySide6')
from PySide6.QtCore import QCoreApplication, QLocale
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QSpinBox

from line_sticker_pipeline.thai_ui import (QT_TEXT, install_qt_thai, sheet_state_text, status_text,
                                           thai_message)

SOURCE = Path(__file__).resolve().parents[1] / 'src' / 'line_sticker_pipeline'
UI_FILES = ['batch_ui.py', 'mask_editor_ui.py', 'workflow_ui.py', 'canvas_ui.py', 'sticker_task_ui.py',
            'guidance_ui.py', 'inspection_ui.py', 'about_ui.py', 'crop_risk_ui.py', 'edge_review_ui.py',
            'numeric_ui.py', 'proof_colors.py', 'thai_ui.py']
THAI_DIGITS = re.compile('[๐-๙]')


def app():
    return QApplication.instance() or QApplication([])


def test_interface_text_never_uses_thai_digits():
    for name in UI_FILES:
        assert not THAI_DIGITS.search((SOURCE / name).read_text(encoding='utf-8')), name


def test_qt_standard_buttons_are_thai():
    instance = app()
    translator = install_qt_thai(instance)
    try:
        assert QCoreApplication.translate('QPlatformTheme', 'Cancel') == 'ยกเลิก'
        assert QCoreApplication.translate('QPlatformTheme', 'Save') == 'บันทึก'
        assert QCoreApplication.translate('QPlatformTheme', 'Discard') == 'ไม่บันทึก'
        assert QCoreApplication.translate('QPlatformTheme', 'Unlisted text') == 'Unlisted text'
        assert all(not THAI_DIGITS.search(value) for value in QT_TEXT.values())
    finally:
        instance.removeTranslator(translator)


def test_numbers_stay_arabic_under_thai_system_locale():
    app()
    from line_sticker_pipeline.locale_ui import configure_locale
    previous = QLocale()
    try:
        QLocale.setDefault(QLocale(QLocale.Thai, QLocale.Thailand))
        configure_locale()
        spin = QSpinBox(); spin.setRange(0, 9999); spin.setValue(1234)
        assert spin.text() == '1234'
    finally:
        QLocale.setDefault(previous)


def test_status_and_processing_messages_are_thai():
    assert status_text('COMPLETED') == 'เสร็จแล้ว' and sheet_state_text('COMPLETED') == 'รอตรวจ'
    assert status_text('SOMETHING_NEW') == 'SOMETHING_NEW'
    assert thai_message('a.png: current run is READY; rerun and review before export') == \
        'a.png: สถานะปัจจุบันคือ พร้อม ต้องประมวลผลและตรวจก่อนส่งออก'
    assert thai_message('Expected 8 stickers; detected 4. Inspect the sheet before processing.\nNo frames detected') == \
        'คาดไว้ 8 ดวง แต่ตรวจพบ 4 ดวง ให้ตรวจชีตก่อนประมวลผล\nไม่พบกรอบ'
    assert thai_message('Sticker 2: something new') == 'สติกเกอร์ 2: something new'
    assert thai_message('not a known message') == 'not a known message'


def test_main_window_shows_thai_labels():
    app()
    from line_sticker_pipeline.batch_ui import BatchWindow
    window = BatchWindow()
    buttons = {button.text() for button in window.findChildren(QPushButton)}
    assert {'เพิ่มไฟล์', 'ประมวลผลทั้งหมด', 'ส่งออก PNG ที่อนุมัติ', 'ตรวจชีต / จำนวนที่คาดไว้'} <= buttons
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ['ต้นฉบับ', 'ผลลัพธ์ · พร้อมใช้ / ตัดตามรูป', 'บันทึกการทำงาน']
    assert window.default_form.inputs['analysis_mode'].itemText(1) == 'ไม่มีกรอบ'
    window.dirty = False; window.close()
