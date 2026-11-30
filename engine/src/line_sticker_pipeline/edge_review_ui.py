"""Display-only edge review controls for an existing InspectionView."""
import numpy as np
from PySide6.QtWidgets import QCheckBox,QPushButton,QLabel
from .edge_review import edge_masks,summarize_edges
from .guidance_ui import pixmap


def add_edge_review(view,rgba,toolbar,summary_layout=None):
    mask,_=edge_masks(rgba); report=summarize_edges(rgba)
    overlay=np.zeros((*mask.shape,4),dtype=np.uint8);overlay[mask]=(255,0,255,255)
    item=view.scene().addPixmap(pixmap(overlay));item.setZValue(6);item.setVisible(False)
    toggle=QCheckBox('ขอบสีฟ้าที่น่าสงสัย');toggle.setObjectName('edgeReviewToggle')
    toggle.toggled.connect(item.setVisible);toolbar.addWidget(toggle)
    focus=QPushButton('ซูมไปที่ขอบสีฟ้า');focus.setObjectName('edgeReviewFocus')
    bounds=report['bounds_xyxy'];focus.setEnabled(bounds is not None)
    def locate():
        if bounds:
            toggle.setChecked(True);x,y,right,bottom=bounds
            view.set_zoom(min(8,max(1,min(view.viewport().width()/max(20,right-x+12),view.viewport().height()/max(20,bottom-y+12)))))
            view.centerOn((x+right)/2,(y+bottom)/2)
    focus.clicked.connect(locate);toolbar.addWidget(focus)
    label=QLabel(f"ขอบสีฟ้าที่น่าสงสัย: {report['candidate_pixels']} px (ชัดเจน: {report['strong_pixels']}) อาจเป็นตัวงานจริง")
    label.setWordWrap(True)
    label.setObjectName('edgeReviewSummary')
    explanation='ตรวจเฉพาะพิกเซลสีฟ้า ไม่ใช่ขอบเปื้อนทุกแบบ ถ้าได้ 0 ไม่ได้แปลว่าภาพสะอาด และสิ่งที่พบอาจเป็นตัวงาน ให้ตรวจบนพื้นหลังสีอื่นด้วย'
    toggle.setToolTip(explanation); focus.setToolTip(explanation)
    label.setText(label.text()+' '+explanation)
    label.setToolTip(str(bounds)+' — ขอบเขตพิกเซลในภาพปัจจุบัน (ไม่รวมขอบขวา/ล่าง) ใช้ แก้ไขภาพ เพื่อซ่อมเฉพาะจุด')
    (summary_layout or toolbar).addWidget(label)
    return item,toggle,focus
