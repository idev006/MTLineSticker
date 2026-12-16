"""Native application information and developer credit."""
from datetime import datetime
from importlib.metadata import version, PackageNotFoundError
import subprocess
import sys
import tomllib
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel, QMessageBox, QPushButton,
                               QVBoxLayout)

DEVELOPER = 'MT (Masteriii)'
MANUAL_TEXT = ('docs', 'user', 'USER_MANUAL_TH.md')


def application_version():
    """Version declared by the shipped engine/pyproject.toml.

    Editable installs keep the metadata of the version that was installed
    first, so the source declaration wins when it is present.
    """
    from .paths import PathManager
    try:
        with PathManager.resource('engine','pyproject.toml').open('rb') as handle:
            return str(tomllib.load(handle)['project']['version'])
    except (OSError, ValueError, KeyError, tomllib.TOMLDecodeError):
        pass
    try: return version('mt-line-sticker-studio')
    except PackageNotFoundError: return 'รุ่นพัฒนา'


def application_released():
    """Release date-time of this build (release.RELEASED), or None if unreadable."""
    from .release import RELEASED
    try:
        return datetime.strptime(RELEASED, '%Y-%m-%d %H:%M')
    except (TypeError, ValueError):
        return None


def manual_text_path():
    from .paths import PathManager
    return PathManager.resource(*MANUAL_TEXT)


def open_text_file(path):
    """Open a text file in Notepad on Windows, else in the default text app."""
    if sys.platform == 'win32':
        subprocess.Popen(['notepad.exe', str(path)])
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


class AboutDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('เกี่ยวกับโปรแกรม'); self.setModal(True); self.setMinimumWidth(460)
        layout=QVBoxLayout(self); layout.setContentsMargins(24,20,24,20); layout.setSpacing(12)
        title=QLabel('MT LINE Sticker Studio')
        font=title.font(); font.setPointSizeF(font.pointSizeF()+4); font.setBold(True); title.setFont(font)
        layout.addWidget(title)
        layout.addWidget(self._text('เปลี่ยนชีตภาพให้เป็นสติกเกอร์ที่พร้อมตรวจ แก้ไข และจัดชุด'))

        info=QFormLayout(); info.setHorizontalSpacing(16); info.setVerticalSpacing(8)
        released=application_released()
        self.values={
            'developer': self._text(DEVELOPER),
            'version': self._text(application_version()),
            'released': self._text(released.strftime('%Y-%m-%d %H:%M') if released else 'ไม่ทราบ'),
        }
        info.addRow('ผู้พัฒนา:', self.values['developer'])
        info.addRow('เวอร์ชัน:', self.values['version'])
        info.addRow('ออกรุ่นเมื่อ:', self.values['released'])
        self.manual_button=QPushButton('เปิดคู่มือการใช้งาน (ไฟล์ข้อความ)')
        self.manual_button.setToolTip(str(manual_text_path()))
        self.manual_button.clicked.connect(self.open_manual)
        info.addRow('คู่มือ:', self.manual_button)
        self.problem_button=QPushButton('แจ้งปัญหา…'); self.problem_button.clicked.connect(self.report_problem)
        info.addRow('พบปัญหา:', self.problem_button)
        layout.addLayout(info)

        for text in (
            'สร้างขึ้นเพื่อให้ผู้สร้างสรรค์โฟกัสกับงานออกแบบ\n'
            'ด้วยเครื่องมือแยกภาพ ลบพื้นหลัง เปลี่ยนสี และตรวจงานในที่เดียว',
            'เตรียม · ปรับแต่ง · ตรวจ · ส่งออก',
            'ขอบคุณที่ร่วมทดสอบและเสนอความคิดเห็น\nทุกข้อเสนอแนะช่วยให้โปรแกรมใช้งานได้ดีขึ้น',
        ):
            layout.addWidget(self._text(text))
        buttons=QDialogButtonBox(QDialogButtonBox.Close); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    @staticmethod
    def _text(text):
        label=QLabel(text); label.setWordWrap(True); label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return label

    def report_problem(self):
        from .problem_report import ProblemDialog
        ProblemDialog(self).exec()

    def open_manual(self):
        path=manual_text_path()
        if not path.is_file():
            QMessageBox.warning(self,'ไม่พบคู่มือ',f'ไม่พบไฟล์คู่มือ:\n{path}')
            return
        try:
            open_text_file(path)
        except OSError as error:
            QMessageBox.warning(self,'เปิดคู่มือไม่ได้',f'เปิดไฟล์คู่มือไม่ได้:\n{path}\n\n{error}')
