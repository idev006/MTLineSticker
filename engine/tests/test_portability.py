import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import pytest
from line_sticker_pipeline.paths import PathManager


@pytest.mark.parametrize('locale_name',['th_TH','ar_EG','fa_IR'])
def test_ui_uses_ascii_digits(locale_name):
    from PySide6.QtCore import QLocale
    from PySide6.QtWidgets import QApplication,QSpinBox,QDoubleSpinBox
    from line_sticker_pipeline.locale_ui import configure_locale
    from line_sticker_pipeline.numeric_ui import NumericControl
    from line_sticker_pipeline.batch_ui import SettingsForm
    app=QApplication.instance() or QApplication([])
    previous=QLocale()
    try:
        QLocale.setDefault(QLocale(locale_name))
        # Even a standalone scalar control must use ASCII digits.
        control=NumericControl(0,10000,'Count');control.setValue(1234)
        assert control.spin.text()=='1234'
        configure_locale()
        form=SettingsForm()
        integer=QSpinBox();integer.setRange(0,10000);integer.setValue(1234)
        decimal=QDoubleSpinBox();decimal.setRange(0,10000);decimal.setValue(1234.5)
        assert integer.text()=='1234' and decimal.text()=='1234.50'
        assert QLocale().toString(1234)=='1234'
        for widget in form.findChildren(QSpinBox):
            assert widget.locale().zeroDigit()=='0'
        control.close();form.close();integer.close();decimal.close()
    finally: QLocale.setDefault(previous)


def test_resources_ignore_cwd_and_relocate(tmp_path,monkeypatch):
    original=PathManager.user_document('USER_MANUAL_TH')
    monkeypatch.chdir(tmp_path)
    assert PathManager.user_document('USER_MANUAL_TH')==original and original.is_file()
    relocated=tmp_path/'ภาษาไทย with spaces'
    doc=relocated/'docs/user/USER_MANUAL_TH.html';doc.parent.mkdir(parents=True);doc.write_text('manual')
    monkeypatch.setattr(PathManager,'application_root',staticmethod(lambda:relocated))
    assert PathManager.user_document('USER_MANUAL_TH')==doc
    assert PathManager.resource('assets','icons','app.png')==relocated/'assets/icons/app.png'


@pytest.mark.parametrize('part',['/outside/file','C:/developer/icon.png','C:\\developer\\icon.png','../secrets','assets/../../file'])
def test_resources_reject_machine_absolute_and_escape(part):
    with pytest.raises(ValueError):PathManager.resource(part)
