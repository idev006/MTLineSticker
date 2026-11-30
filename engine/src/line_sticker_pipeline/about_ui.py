"""Native application information and developer credit."""
from importlib.metadata import version, PackageNotFoundError
import tomllib
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QDialogButtonBox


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


class AboutDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('เกี่ยวกับโปรแกรม'); self.setMinimumWidth(440)
        layout=QVBoxLayout(self); layout.setContentsMargins(24,20,24,20); layout.setSpacing(12)
        title=QLabel('MT LINE Sticker Studio')
        font=title.font(); font.setPointSizeF(font.pointSizeF()+4); font.setBold(True); title.setFont(font)
        layout.addWidget(title)
        release=application_version()
        for text in (
                        'เปลี่ยนชีตภาพให้เป็นสติกเกอร์ที่พร้อมตรวจ แก้ไข และจัดชุด',
            f'เวอร์ชัน: {release}\nผู้พัฒนา: MT',
            'สร้างขึ้นเพื่อให้ผู้สร้างสรรค์โฟกัสกับงานออกแบบ\n'
            'ด้วยเครื่องมือแยกภาพ ลบพื้นหลัง เปลี่ยนสี และตรวจงานในที่เดียว',
            'เตรียม · ปรับแต่ง · ตรวจ · ส่งออก',
            'ขอบคุณที่ร่วมทดสอบและเสนอความคิดเห็น\nทุกข้อเสนอแนะช่วยให้โปรแกรมใช้งานได้ดีขึ้น',
        ):
            label=QLabel(text); label.setWordWrap(True); label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(label)
        buttons=QDialogButtonBox(QDialogButtonBox.Close); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
