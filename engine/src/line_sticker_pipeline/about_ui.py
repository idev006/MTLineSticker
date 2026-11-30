"""Native application information and developer credit."""
from importlib.metadata import version, PackageNotFoundError
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QDialogButtonBox


class AboutDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('About Us'); self.setMinimumWidth(440)
        layout=QVBoxLayout(self); layout.setContentsMargins(24,20,24,20); layout.setSpacing(12)
        title=QLabel('MT LINE Sticker Studio')
        font=title.font(); font.setPointSizeF(font.pointSizeF()+4); font.setBold(True); title.setFont(font)
        layout.addWidget(title)
        try: release=version('mt-line-sticker-studio')
        except PackageNotFoundError: release='Development build'
        for text in (
            'From sticker sheets to carefully finished stickers.',
            'เปลี่ยนชีตภาพให้เป็นสติกเกอร์ที่พร้อมตรวจ แก้ไข และจัดชุด',
            f'Version: {release}\nDeveloper: MT',
            'สร้างขึ้นเพื่อให้ผู้สร้างสรรค์โฟกัสกับงานออกแบบ\n'
            'ด้วยเครื่องมือแยกภาพ ลบพื้นหลัง เปลี่ยนสี และตรวจงานในที่เดียว',
            'Prepare · Refine · Review · Export',
            'ขอบคุณที่ร่วมทดสอบและเสนอความคิดเห็น\nทุกข้อเสนอแนะช่วยให้โปรแกรมใช้งานได้ดีขึ้น',
        ):
            label=QLabel(text); label.setWordWrap(True); label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(label)
        buttons=QDialogButtonBox(QDialogButtonBox.Close); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
