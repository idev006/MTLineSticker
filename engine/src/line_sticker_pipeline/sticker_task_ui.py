"""Qt adapters for single-sticker services and read-only comparison."""
from copy import deepcopy
import threading
from PySide6.QtCore import QThread, Signal, QTimer, QRectF, Qt
from PySide6.QtGui import QPixmap, QColor, QPen, QBrush
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QCheckBox, QSplitter, QWidget
from .single_sticker import preview_sticker, reprocess_sticker
from .inspection_ui import InspectionView
from .guidance_ui import pixmap
from .proof_colors import PROOF_COLORS, DEFAULT_PROOF_COLOR
from .thai_ui import thai_message, HAZE_STATUS_TEXT
from .window_fit import fit_to_screen


class StickerWorker(QThread):
    completed=Signal(dict)
    failed=Signal(str)

    def __init__(self,project,job_id,frame,output=None):
        super().__init__()
        self.project=deepcopy(project); self.job_id=job_id; self.frame=frame; self.output=output
        self.cancel=threading.Event()

    def run(self):
        try:
            args=(self.project,self.job_id,self.frame)
            result=(preview_sticker(*args,should_cancel=self.cancel.is_set) if self.output is None else
                    reprocess_sticker(*args,self.output,should_cancel=self.cancel.is_set))
            self.completed.emit(result)
        except Exception as exc: self.failed.emit(str(exc))


class ComparisonDialog(QDialog):
    def __init__(self,rgba,previous,frame,parent=None,decision=None,crop_preview=None,compare_labels=None):
        super().__init__(parent)
        kind=decision[0] if decision else None
        purpose={'history':'เทียบประวัติการแก้ไข','source':'เทียบพิกเซลต้นฉบับ'}.get(kind,'ดูตัวอย่างการเปลี่ยนแปลง')
        self.setWindowTitle(f'สติกเกอร์ {frame:02d} — {purpose}'); fit_to_screen(self,1100,700)
        if kind=='history' and compare_labels is None:
            compare_labels=('ฉบับก่อนหน้าที่เลือก','ผลที่บันทึกปัจจุบัน')
        layout=QVBoxLayout(self); toolbar=QHBoxLayout(); layout.addLayout(toolbar)
        compare_toolbar=QHBoxLayout(); layout.addLayout(compare_toolbar)
        edge_toolbar=QHBoxLayout(); layout.addLayout(edge_toolbar)
        if decision:
            note=QLabel(('' if kind in ('history','source') else 'พื้นหลัง: ')+thai_message(decision[1])); note.setWordWrap(True); layout.addWidget(note)
        if crop_preview is not None and crop_preview.get('haze_report'):
            report=crop_preview['haze_report']
            text=(f"ฝ้าความทึบต่ำ: {HAZE_STATUS_TEXT.get(report.get('status'),report.get('status','ไม่ทราบ'))} · "
                  f"อาจเป็นฝ้า: {report.get('candidate_pixels',0)} px · "
                  f"ลบแล้ว: {report.get('removed_pixels',0)} px · "
                  f"ความทึบต่ำที่เหลือ: {report.get('remaining_low_alpha_pixels',0)} px")
            if report.get('warning'): text+='\n'+thai_message(report['warning'])
            text+='\nตรวจด้วย เทียบพิกเซลต้นฉบับ และพื้นหลังสำหรับตรวจหลายสี พิกเซลความทึบต่ำอาจเป็นตัวงานโปร่งแสงที่ตั้งใจไว้'
            self.haze_note=QLabel(text); self.haze_note.setWordWrap(True)
            self.haze_note.setObjectName('alphaHazeReport'); layout.addWidget(self.haze_note)
        if crop_preview is not None and crop_preview.get('crop_risk'):
            from .crop_risk_ui import risk_summary
            self.risk_note=QLabel(risk_summary(crop_preview['crop_risk'])); self.risk_note.setWordWrap(True); layout.addWidget(self.risk_note)
        colors=QComboBox(); colors.addItems(PROOF_COLORS)
        self.colors=colors
        toolbar.addWidget(QLabel('พื้นหลังสำหรับตรวจ')); toolbar.addWidget(colors)
        self.views=[]
        self.comparable=[]; self.syncing=False
        self.linked=QCheckBox('ซูม / เลื่อนภาพผลลัพธ์พร้อมกัน'); self.linked.setChecked(True)
        compare_toolbar.addWidget(self.linked)
        for text,action in [('พอดีจอทั้งคู่',lambda:[v.fit_image() for v in self.views]),
                            ('100%',lambda:[v.set_zoom(1) for v in self.views])]:
            b=QPushButton(text); b.clicked.connect(action); toolbar.addWidget(b)
        toolbar.addStretch()
        row=QSplitter(Qt.Horizontal); layout.addWidget(row,1)
        labels=compare_labels or ('ผลที่บันทึกไว้ก่อนหน้า','ตัวอย่างตามค่าปัจจุบัน')
        pictures=[(labels[0],QPixmap(previous) if previous else QPixmap()),
                  (labels[1],pixmap(rgba))]
        if crop_preview is not None and 'source_frame' in crop_preview:
            pictures.insert(0,('ต้นฉบับ: สีฟ้า = ขอบที่เก็บไว้ · สีแดง = ส่วนที่ตัดทิ้ง',pixmap(crop_preview['source_frame'])))
        if crop_preview is not None and not previous:
            pictures=[item for item in pictures if item[0]!=labels[0]]
        self.crop_overlay=[]
        for index,(title,picture) in enumerate(pictures):
            panel=QWidget(); column=QVBoxLayout(panel); row.addWidget(panel)
            heading=QLabel(title); heading.setWordWrap(True); column.addWidget(heading)
            if picture.isNull(): column.addWidget(QLabel('ยังไม่มีผลที่บันทึกไว้'),1)
            else:
                view=InspectionView(picture,DEFAULT_PROOF_COLOR); self.views.append(view); column.addWidget(view,1)
                if title==labels[1]:
                    from .edge_review_ui import add_edge_review
                    self.edge_overlay,self.edge_toggle,self.edge_focus=add_edge_review(view,rgba,edge_toolbar,layout)
                if title in labels:
                    self.comparable.append(view)
                    view.viewChanged.connect(lambda v=view:self.sync_views(v))
                if index==0 and crop_preview is not None and 'source_frame' in crop_preview:
                    from .crop_risk_ui import add_risk_overlay
                    self.risk_overlay=add_risk_overlay(view,crop_preview.get('crop_risk'),crop_preview.get('source_origin',(0,0)))
                    self.risk_toggle=QCheckBox('จุดเสี่ยงที่ขอบครอป'); self.risk_toggle.setChecked(True)
                    self.risk_toggle.toggled.connect(self.risk_overlay.setVisible); compare_toolbar.addWidget(self.risk_toggle)
                    x,y,w,h=crop_preview['crop_bounds']; W,H=picture.width(),picture.height()
                    for rect in [(0,0,W,y),(0,y+h,W,H-y-h),(0,y,x,h),(x+w,y,W-x-w,h)]:
                        item=view.scene().addRect(QRectF(*rect),QPen(Qt.NoPen),QBrush(QColor(255,0,0,90)))
                        self.crop_overlay.append(item)
                    pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True)
                    self.crop_overlay.append(view.scene().addRect(QRectF(x,y,w,h),pen))
        if self.crop_overlay:
            toggle=QCheckBox('แสดงแนวครอป'); toggle.setChecked(True)
            toggle.toggled.connect(lambda checked:[item.setVisible(checked) for item in self.crop_overlay])
            compare_toolbar.addWidget(toggle)
        colors.currentTextChanged.connect(self.change_color)
        if crop_preview is not None and 'aligned_result' in crop_preview:
            self.source_compare=QPushButton('เทียบพิกเซลต้นฉบับ')
            self.source_compare.clicked.connect(lambda:ComparisonDialog(crop_preview['aligned_result'],
                pixmap(crop_preview['aligned_source']),frame,self,
                decision=('source','ตำแหน่งเดียวกับต้นฉบับ ก่อนปรับขนาดลงผืนภาพ ส่วนที่ถูกครอปออกไม่อยู่ในการเทียบนี้'),
                compare_labels=('ครอปจากต้นฉบับ','ครอปหลังประมวลผล')).exec())
            compare_toolbar.addWidget(self.source_compare)
        if len(self.comparable)==2 and self.comparable[0].picture.size()==self.comparable[1].picture.size():
            self.blink=QCheckBox('แสดงผลก่อนหน้าในช่องตัวอย่าง')
            self.blink.toggled.connect(lambda checked:self.comparable[1].image_item.setPixmap(
                self.comparable[0].picture if checked else self.comparable[1].picture))
            compare_toolbar.addWidget(self.blink)
            def previous_mode(checked):
                self.edge_toggle.setEnabled(not checked);self.edge_focus.setEnabled(not checked and self.edge_focus.property('hasCandidates'))
                self.edge_overlay.setVisible(not checked and self.edge_toggle.isChecked())
            self.edge_focus.setProperty('hasCandidates',self.edge_focus.isEnabled())
            self.blink.toggled.connect(previous_mode)
        self.linked.toggled.connect(lambda checked:self.sync_views(self.comparable[-1]) if checked and self.comparable else None)
        for text in ('Ctrl+ล้อเมาส์: ซูม · ลาก: เลื่อนภาพ · ภาพผลลัพธ์ที่เชื่อมกันใช้ตำแหน่งร่วมกัน ภาพต้นฉบับเลื่อนแยก',
                     'ดูได้อย่างเดียว เทียบพิกเซลต้นฉบับ ใช้ตรวจการประมวลผลก่อนปรับขนาดลงผืนภาพ ให้ตรวจภาพพร้อมใช้ด้วย'):
            note=QLabel(text); note.setWordWrap(True); layout.addWidget(note)
        close=QPushButton('ปิดตัวอย่าง'); close.clicked.connect(self.accept); layout.addWidget(close)
        QTimer.singleShot(0,lambda:[v.fit_image() for v in self.views])

    def sync_views(self,source):
        if self.syncing or not self.linked.isChecked(): return
        self.syncing=True
        try:
            center=source.mapToScene(source.viewport().rect().center())
            for view in self.comparable:
                if view is source: continue
                view.set_zoom(source.transform().m11())
                view.centerOn(center)
                # A linked manual zoom makes both views manual; a linked fit
                # must retain resize-to-fit after the views are unlinked.
                view.fit_mode=source.fit_mode
        finally: self.syncing=False

    def change_color(self,name):
        for view in self.views: view.background=PROOF_COLORS[name]; view.viewport().update()
