"""Resizable batch workbench. All processing/config policy is in services."""
from copy import deepcopy
from pathlib import Path
import threading

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSize, QEvent, QTimer, QItemSelectionModel
from PySide6.QtGui import QPixmap, QColor, QDesktopServices, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSplitter, QTreeWidget, QTreeWidgetItem, QAbstractItemView,
    QTabWidget, QFormLayout, QSpinBox, QCheckBox, QScrollArea, QGridLayout,
    QComboBox, QColorDialog, QFileDialog, QMessageBox, QPlainTextEdit, QDialog, QDialogButtonBox, QHeaderView, QToolBar, QInputDialog,
    QRadioButton, QButtonGroup, QGroupBox)

from .batch_project import BatchProject, run_project
from .config import StudioConfig
from .proof_colors import PROOF_COLORS, DEFAULT_PROOF_COLOR
from dataclasses import asdict
from .guidance_ui import ImageCanvas, BackgroundDialog
from .numeric_ui import FocusCombo, FocusSpin, NumericControl
from .scanner import scan_folder
from .app_settings import open_settings
from .paths import PathManager
from .thai_ui import (status_text, sheet_state_text, pair_text, revision_label, AI_MODE_TEXT, thai_message,
                      ANALYSIS_MODE_TEXT, AI_STATUS_TEXT, AI_REASON_TEXT, AI_TRIGGER_TEXT, UNFRAMED_STATUS_TEXT)
from .window_fit import fit_to_screen
from .settings_layout import TABS, LAYOUT, STYLE_PRESETS, CUSTOM_STYLE, matching_style, visible as setting_visible
import time


# Use the platform Qt style and system palette; proof colors are image content.


def button(text, callback, primary=False):
    widget=QPushButton(text); widget.clicked.connect(callback)
    if primary: widget.setObjectName('Primary')
    return widget


def analysis_summary(report):
    if not report: return 'ยังไม่มีรายงานการวิเคราะห์ของการประมวลผลล่าสุด'
    analysis=report.get('analysis',report)
    mode=analysis.get('mode','unknown'); state=analysis.get('status','unknown')
    text=f'การวิเคราะห์: {ANALYSIS_MODE_TEXT.get(mode,mode)} · {UNFRAMED_STATUS_TEXT.get(state,state)}'
    if 'region_count' in analysis:
        text+=f"\nตรวจพบ: {analysis['region_count']} บริเวณสติกเกอร์"
        if analysis.get('expected_count'):
            text+=f" · ที่คาดไว้: {analysis['expected_count']}"
    if analysis.get('reason'):
        text+='\nผลวิเคราะห์ในเครื่อง: '+thai_message(str(analysis['reason']))
    ai=analysis.get('ai_review',{})
    if ai:
        status,mode=ai.get('status','unknown'),ai.get('mode','unknown')
        text+=f"\nOpenRouter: {AI_STATUS_TEXT.get(status,status)} (โหมด {AI_MODE_TEXT.get(mode,mode)})"
        reasons=ai.get('trigger_reasons',[])
        if reasons: text+=' · เหตุที่ส่งตรวจ: '+', '.join(AI_TRIGGER_TEXT.get(r,r) for r in reasons)
        if ai.get('reason'): text+=' · '+AI_REASON_TEXT.get(ai['reason'],ai['reason'])
        if ai.get('model'): text+=' · โมเดล: '+str(ai['model'])
        if ai.get('latency_seconds') is not None: text+=f" · {ai['latency_seconds']} วินาที"
        usage=ai.get('usage')
        if isinstance(usage,dict):
            fields=[]
            if usage.get('total_tokens') is not None: fields.append(f"{usage['total_tokens']} โทเคน")
            if usage.get('cost') is not None: fields.append(f"ค่าใช้จ่ายที่ผู้ให้บริการแจ้ง {usage['cost']}")
            if fields: text+=' · '+', '.join(fields)
        advice=ai.get('response') or ai.get('warning')
        if advice: text+='\nคำแนะนำเท่านั้น ไม่เปลี่ยนพิกเซล: '+str(advice)[:1200]
    return text


def result_headline_text(job):
    from .paired_outputs import pair_state
    sync=pair_state(job.outputs,job.cut_outputs)
    text=f'{status_text(job.status)} · พร้อมใช้ {len(job.outputs)} + ตัดตามรูป {len(job.cut_outputs)} · {pair_text(sync)}'
    if job.status=='FAILED' and job.error:
        # AI advice is presented in the expandable details.
        text+='\nสาเหตุที่ล้มเหลว: '+thai_message(job.error.partition('; OpenRouter advisory:')[0])
    return text


def result_details_text(job):
    note=('ผลที่สำเร็จครั้งก่อน ไม่ใช่ผลของการประมวลผลหรือการตั้งค่าปัจจุบัน'
          if job.status!='COMPLETED' and job.outputs
          else 'ไม่ได้สร้างไฟล์ใด ให้กด ตรวจชีต / จำนวนที่คาดไว้ ก่อนลองใหม่'
          if job.status=='FAILED'
          else 'การตรวจทางเทคนิคไม่แทนการตรวจด้วยตา')
    return analysis_summary(job.analysis_report)+'\n'+note


def result_note_text(job):
    return result_headline_text(job)+'\n'+result_details_text(job)


def marks_summary(config):
    marks=list(config.background_guidance)
    protect=sum(1 for m in marks if m.get('kind')=='protect')
    return (f'จุดป้องกันตัวงาน {protect} จุด · จุดพื้นหลัง {len(marks)-protect} จุด · '
            f'กฎลบสีกรอบเฉพาะพื้นที่ {len(config.scoped_cleanup)} ข้อ')


class ProofCanvas(ImageCanvas):
    opened=Signal()

    placeholder=''
    THEME='theme'   # neutral panel that follows the OS light/dark scheme

    def fill_color(self):
        if self.background!=self.THEME: return QColor(self.background)
        from PySide6.QtGui import QPalette
        dark=self.palette().color(QPalette.Window).lightness()<128   # the style's palette follows the OS
        return QColor('#2B2B2B' if dark else '#E8E8E8')

    def paintEvent(self,event):
        # ImageCanvas knows checker/white/dark; custom colors are presentation only.
        if self.background.startswith('#') or self.background==self.THEME:
            from PySide6.QtGui import QPainter, QPalette
            painter=QPainter(self); painter.fillRect(self.rect(),self.fill_color())
            rect=self.display_rect()
            if rect: painter.drawPixmap(rect,self.picture)
            elif self.placeholder:
                ink=self.palette().color(QPalette.PlaceholderText) if self.background==self.THEME else QColor('#606060')
                painter.setPen(ink); painter.drawText(self.rect(),Qt.AlignCenter|Qt.TextWordWrap,self.placeholder)
        else: super().paintEvent(event)

    def mouseDoubleClickEvent(self,event): self.opened.emit()


class ResultCard(QWidget):
    selected=Signal(int)
    editRequested=Signal(int)
    reviewRequested=Signal(int,str)
    def __init__(self,path,frame,common,parent=None):
        super().__init__(parent)
        self.path=path; self.override=None; self.common=common
        layout=QVBoxLayout(self); layout.setContentsMargins(8,8,8,8)
        self.canvas=ProofCanvas(); self.canvas.setMinimumSize(150,140)
        self.canvas.picture=QPixmap(path)
        self.canvas.background=common
        layout.addWidget(self.canvas,1)
        layout.addWidget(QLabel(f'{frame:02d}  ·  {Path(path).name}'))
        self.color=FocusCombo(); self.color.addItems(['ใช้พื้นหลังร่วม',*PROOF_COLORS,'กำหนดเอง…'])
        self.color.currentTextChanged.connect(self.change_color); layout.addWidget(self.color)
        layout.addWidget(button('แก้ค่าของสติกเกอร์นี้',lambda:self.selected.emit(frame)))
        layout.addWidget(button('แก้ไขภาพ',lambda:self.editRequested.emit(frame),True))
        self.review_group=QGroupBox('สถานะการตรวจ')
        self.review_group.setAccessibleName(f'สถานะการตรวจสติกเกอร์ {frame}')
        review_layout=QVBoxLayout(self.review_group); review_layout.setContentsMargins(8,4,8,4); review_layout.setSpacing(0)
        self.review_buttons={}
        self.review_choice=QButtonGroup(self.review_group); self.review_choice.setExclusive(True)
        for state,label in (('UNREVIEWED','ยังไม่ตรวจ'),('NEEDS_FIX','ต้องแก้'),('APPROVED','อนุมัติ')):
            option=QRadioButton(label); option.setAccessibleName(f'สติกเกอร์ {frame}: {label}')
            option.setToolTip({'UNREVIEWED':'ยังไม่ได้ตรวจ','NEEDS_FIX':'ต้องแก้ก่อนอนุมัติ',
                               'APPROVED':'อนุมัติแล้ว ส่งออกได้'}[state])
            option.clicked.connect(lambda checked=False,value=state: self.reviewRequested.emit(frame,value) if checked else None)
            self.review_choice.addButton(option); self.review_buttons[state]=option; review_layout.addWidget(option)
        layout.addWidget(self.review_group)
        self.set_review_state('UNREVIEWED')
        self.canvas.opened.connect(self.enlarge)
        self.setToolTip('ดับเบิลคลิกภาพเพื่อดูขนาดใหญ่ สีพื้นหลังสำหรับตรวจไม่เปลี่ยนไฟล์ PNG')

    def change_color(self,text):
        if text=='ใช้พื้นหลังร่วม': self.override=None
        elif text=='กำหนดเอง…':
            color=QColorDialog.getColor(QColor(self.override or '#FFFFFF'),self,'พื้นหลังสำหรับตรวจ')
            if not color.isValid(): return
            self.override=color.name()
        else: self.override=PROOF_COLORS[text]
        self.canvas.background=self.override or self.common; self.canvas.update()

    def set_common(self,value):
        self.common=value; self.canvas.background=self.override or value; self.canvas.update()

    def set_review_state(self,state):
        option=self.review_buttons.get(state,self.review_buttons['UNREVIEWED'])
        option.blockSignals(True); option.setChecked(True); option.blockSignals(False)

    def enlarge(self):
        from .inspection_ui import InspectionDialog
        InspectionDialog(self.path,self.canvas.background,self).exec()


class SettingsForm(QWidget):
    """Grouped by the user's question (docs/architecture/SETTINGS_UX_DESIGN.md)."""
    changed=Signal(str,object)
    styleChosen=Signal(dict)
    openRouterRequested=Signal()

    def __init__(self):
        super().__init__(); self.loading=False; self.inputs={}; self.labels={}; self.sheet_modes_enabled=True
        self.overrides=None; self.rows={}
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0)
        self.sections=QTabWidget(); outer.addWidget(self.sections)
        forms={}
        for section in TABS:
            page=QWidget(); form=QFormLayout(page); form.setRowWrapPolicy(QFormLayout.WrapAllRows)
            forms[section]=form; self.sections.addTab(page,section)
        self.style=FocusCombo(); self.style.setAccessibleName('รูปแบบชีต')
        for key,(label,_) in STYLE_PRESETS.items(): self.style.addItem(label,key)
        self.style.addItem('กำหนดเอง',CUSTOM_STYLE)
        self.style.setToolTip('ตั้งค่าหลายข้อพร้อมกันตามลักษณะชีต แล้วปรับเพิ่มได้ ถ้าค่าไม่ตรงชุดใดจะแสดง กำหนดเอง')
        self.style.activated.connect(self.choose_style)
        forms['ชีต'].addRow(QLabel('รูปแบบชีต'),self.style)
        names={'background_mode':'โหมดพื้นหลัง','bg_tolerance':'ค่าความต่างสีพื้นหลัง','bg_softness':'ความนุ่มของขอบพื้นหลัง',
               'analysis_mode':'วิธีแยกชีต','ai_mode':'ตัวช่วย OpenRouter',
               'alpha_haze_cleanup':'ลบฝ้าพื้นหลังจาง ๆ ที่อาจเหลือ (เลือกเปิดเอง)',
               'alpha_haze_threshold':'เพดานความทึบของฝ้า (1-96 / 255)',
               'alpha_haze_guard':'แถบกันรอบตัวงาน (px ต้นฉบับ)',
               'frame_cut_method':'วิธีตัดกรอบ','frame_clearance':'เว้นเข้าในขอบกรอบเพิ่ม (1-3 px)',
               'crop_separate_sides':'ปรับแต่ละด้านแยกกัน',
               'crop_top':'ด้านบน (px ต้นฉบับ)','crop_right':'ด้านขวา (px ต้นฉบับ)',
               'crop_bottom':'ด้านล่าง (px ต้นฉบับ)','crop_left':'ด้านซ้าย (px ต้นฉบับ)',
               'frame_hue_tolerance':'ค่าความต่างเฉดสีของการล้างส่วนที่ติดกรอบ (0-45)',
               'frame_cleanup_band':'ความกว้างสูงสุดของการล้างส่วนที่ติดกรอบ (px)',
               'inner_border_crop':'ระยะตัดเข้าจากกรอบแบบคงที่ (px)','fit_margin':'ระยะขอบผืนภาพ (px)',
               'remove_printed_frame':'ลบกรอบสีที่พิมพ์ไว้', 'remove_frame_numbers':'ลบป้าย/ตัวเลขที่มุมซึ่งแยกจากตัวงาน',
               'clean_edge_strength':'ล้างขอบขาว (%) · 0 = ปิด',
               'clean_edge_radius':'รัศมีการล้างขอบ (px ต้นฉบับ)',
               'unframed_edge_unmix':'ไม่มีกรอบ: ลบสีพื้นชีตที่ติดขอบ',
               'unframed_pocket_cleanup':'ไม่มีกรอบ: ลบช่องพื้นสีที่ถูกล้อม',
               'unframed_shadow_rim':'ไม่มีกรอบ: ลบขอบเงารอบนอก'}
        assert set(names)==set(LAYOUT)
        for key in LAYOUT:
            title=names[key]; layout=forms[LAYOUT[key][0]]; self.rows[key]=layout
            label=QLabel(title); self.labels[key]=(label,title)
            if key=='background_mode':
                control=FocusCombo()
                for text,value in [('ตรวจหาอัตโนมัติ','auto'),('ลบพื้นหลัง','remove'),('ไม่ลบพื้นหลัง','keep')]: control.addItem(text,value)
                control.currentIndexChanged.connect(lambda _:self.emit_change('background_mode',self.inputs['background_mode'].currentData()))
            elif key=='analysis_mode':
                control=FocusCombo(); control.setAccessibleName('วิธีแยกชีต')
                control.addItem('มีกรอบ (ตาราง)','grid'); control.addItem('ไม่มีกรอบ','unframed')
                control.setToolTip('เลือกวิธีแยกสติกเกอร์ออกจากทั้งชีต โหมดไม่มีกรอบต้องแยกรูปทรงออกจากพื้นชีตได้อย่างมั่นใจ')
                control.currentIndexChanged.connect(lambda _:self.emit_change('analysis_mode',self.inputs['analysis_mode'].currentData()))
            elif key=='ai_mode':
                control=FocusCombo(); control.setAccessibleName('โหมดตัวช่วย OpenRouter')
                control.addItem('ปิด','off'); control.addItem('เปิด','on'); control.addItem('อัตโนมัติ','auto')
                control.setToolTip('เปิด: ขอคำแนะนำทุกชีต · อัตโนมัติ: ขอเมื่อการวิเคราะห์ในเครื่องไม่แน่ใจ ภาพต้นฉบับที่เลือกอาจถูกส่งไป OpenRouter และอาจมีค่าใช้จ่าย AI ไม่เปลี่ยนพิกเซลและข้ามการตรวจความปลอดภัยในเครื่องไม่ได้')
                control.currentIndexChanged.connect(lambda _:self.emit_change('ai_mode',self.inputs['ai_mode'].currentData()))
            elif key=='frame_cut_method':
                control=FocusCombo()
                for text,value in [('วัดขอบในของกรอบ (แนะนำ)','inner_edge'),('ขอบใน + ล้างส่วนที่ติดกรอบ','inner_connected'),('ตัดเข้าคงที่อย่างเดียว','fixed_inset'),('ลบสีแบบเดิม (ระวัง)','legacy_color')]: control.addItem(text,value)
                control.currentIndexChanged.connect(lambda _:self.emit_change('frame_cut_method',self.inputs['frame_cut_method'].currentData()))
            elif key in ('remove_frame_numbers','remove_printed_frame','crop_separate_sides','alpha_haze_cleanup','unframed_edge_unmix',
                         'unframed_pocket_cleanup','unframed_shadow_rim'):
                control=QCheckBox(); control.toggled.connect(lambda value,k=key:self.emit_change(k,value))
            else:
                low,high={'alpha_haze_threshold':(1,96),'alpha_haze_guard':(1,12),
                          'crop_top':(0,1000),'crop_right':(0,1000),'crop_bottom':(0,1000),'crop_left':(0,1000),
                          'frame_hue_tolerance':(0,45),'frame_cleanup_band':(1,48),'frame_clearance':(1,3),'fit_margin':(0,150),'inner_border_crop':(0,100),
                          'clean_edge_strength':(0,100),'clean_edge_radius':(1,5)}.get(key,(0,255))
                suffix=' %' if key=='clean_edge_strength' else (' px' if key in ('fit_margin','inner_border_crop','clean_edge_radius') else '')
                control=NumericControl(low,high,title,suffix)
                control.valueChanged.connect(lambda value,k=key:self.emit_change(k,value))
            self.inputs[key]=control; layout.addRow(label,control)
            if key=='ai_mode':
                self.openrouter_button=button('ตั้งค่า OpenRouter…',lambda:self.openRouterRequested.emit())
                self.openrouter_button.setToolTip('ใส่ API key เลือกโมเดล และทดสอบการเชื่อมต่อ'); layout.addRow(self.openrouter_button)
            if key=='frame_cut_method':
                control.setToolTip('วัดขอบใน: เก็บพิกเซลภายในครอปไว้ทั้งหมด · ล้างส่วนที่ติดกรอบ: ลบชิ้นสีเดียวกับกรอบที่ติดกับกรอบด้วย ควรตรวจตัวงานที่แตะกรอบ · ลบสีแบบเดิม: อาจทำให้ตัวอักษรสีเดียวกับกรอบเสีย โปรเจกต์เก่าใช้วิธีที่บันทึกไว้เดิม')
            elif key=='frame_clearance':
                control.setToolTip('จำนวนพิกเซลต้นฉบับที่เว้นเข้าไปจากขอบในที่วัดได้ เริ่มที่ 1 ถ้าเพิ่มเป็น 3 อาจตัดตัวงานที่ชิดกรอบ')
            elif key=='remove_printed_frame':
                control.setToolTip('ใช้กับวิธีลบสีแบบเดิมเท่านั้น ตัวงานสีเดียวกับกรอบใกล้ขอบอาจเสียหาย แนะนำให้ใช้วัดขอบในและตรวจตัวอย่างก่อน')
            elif key=='remove_frame_numbers':
                control.setToolTip('ลบป้ายเล็กที่แยกจากตัวงานบริเวณมุมซ้ายบน ถ้ามีตัวงานอยู่ที่มุมนั้นด้วย ให้ดูตัวอย่างก่อน')
            elif key=='unframed_edge_unmix':
                control.setToolTip('ใช้กับชีตไม่มีกรอบบนพื้นสีเรียบเท่านั้น พิกเซลขอบที่ผสมสีพื้นชีต (เช่น ขอบชมพูจากพื้นบานเย็น) จะถูกเอาสีพื้นออกและปรับความโปร่งใสให้ตรงกัน เปลี่ยนได้เฉพาะแถบ 3 px ที่ขอบรูปทรง และไม่แตะตัวงานที่สีใกล้สีพื้น ถ้าขอบตัวงานดูบางลง ให้ปิดเฉพาะชีตนั้น แล้วตรวจบนพื้นขาว เขียว และเข้ม')
            elif key=='unframed_pocket_cleanup':
                control.setToolTip('ลบพื้นสีของชีตที่ถูกล้อมไว้ระหว่างตัวงาน (เช่นช่องว่างระหว่างหัวกับตัวอักษร) '
                                   'ปิดถ้าตัวงานด้านในมีสีเดียวกับพื้นชีตแล้วถูกลบไป ช่องพื้นที่ถูกล้อมจะยังอยู่ ให้ลบเองในหน้าแก้ไขภาพ '
                                   'ตั้งได้ทั้งชีตเท่านั้น')
            elif key=='unframed_shadow_rim':
                control.setToolTip('ลบขอบเงาที่ทำให้สีพื้นรอบขอบขาวเข้มขึ้น (ไม่เกิน 6 px จากพื้นด้านนอก) '
                                   'ปิดถ้าตัวงานสีเข้มที่ชิดขอบด้านนอกถูกกัด ตั้งได้ทั้งชีตเท่านั้น')
            elif key.startswith('alpha_haze_'):
                control.setToolTip('ใช้กับโหมดอัตโนมัติเท่านั้น ลบฝ้าจาง ๆ ที่ต่อกับขอบครอป โดยเว้นแถบรอบตัวงานที่ทึบกว่า ตัวงานโปร่งแสงที่แยกออกมาอาจถูกลบด้วย ให้ใช้การป้องกันและเทียบพิกเซลต้นฉบับก่อนยอมรับผล การลบนี้ไม่รับรองว่าพื้นหลังสะอาด')
        line_note=QLabel('ไฟล์สติกเกอร์ LINE: ไม่เกิน 370 × 320 px ไฟล์ละไม่เกิน 1 MB ด้านกว้างและสูงเป็นเลขคู่ '
                         'พื้นโปร่งใส ชุดละ 8, 16, 24, 32 หรือ 40 ดวง ภาพหลัก 240 × 240 และแท็บ 96 × 74 สร้างได้ที่ เตรียมผืนภาพ')
        line_note.setWordWrap(True); forms['ผลลัพธ์'].addRow(line_note)
        self.show_advanced=QCheckBox('แสดงค่าขั้นสูง')
        self.show_advanced.setToolTip('ค่าที่ไม่ค่อยต้องเปลี่ยน ซ่อนไว้แล้วใช้ค่าที่ปลอดภัย การซ่อนไม่ได้ปิดค่านั้น')
        self.show_advanced.setChecked(str(open_settings().value('show_advanced_settings','false')).lower()=='true')
        self.show_advanced.toggled.connect(self.toggle_advanced); outer.addWidget(self.show_advanced)
        self.hidden_note=QLabel(''); self.hidden_note.setWordWrap(True); outer.addWidget(self.hidden_note)
        self.update_visibility()

    def toggle_advanced(self,checked):
        open_settings().setValue('show_advanced_settings',bool(checked))
        self.update_visibility()

    def update_visibility(self):
        mode=self.inputs['analysis_mode'].currentData() or 'grid'
        advanced=self.show_advanced.isChecked()
        for key,control in self.inputs.items():
            self.rows[key].setRowVisible(control,setting_visible(key,mode,advanced))
        hidden=[] if advanced or not self.overrides else [
            self.labels[k][1] for k in LAYOUT if LAYOUT[k][1] and k in self.overrides and LAYOUT[k][2] in ('all',mode)]
        self.hidden_note.setText(f'มีค่าขั้นสูงที่ตั้งเฉพาะไว้ {len(hidden)} ค่า: '+', '.join(hidden) if hidden else '')
        self.hidden_note.setVisible(bool(hidden))

    def choose_style(self,index):
        key=self.style.itemData(index)
        if key==CUSTOM_STYLE or self.loading: return
        self.styleChosen.emit(dict(STYLE_PRESETS[key][1]))

    def emit_change(self,key,value):
        self.update_mode_controls()
        if not self.loading: self.changed.emit(key,value)

    def display(self,config,overrides=None):
        self.loading=True
        for key,control in self.inputs.items():
            value=getattr(config,key)
            if isinstance(control,QComboBox): control.setCurrentIndex(control.findData(value))
            elif isinstance(control,QCheckBox): control.setChecked(value)
            else:
                control.setMaximum(max(control.maximum(),value)); control.setValue(value)
            label,title=self.labels[key]
            suffix='' if overrides is None else (' · ตั้งเฉพาะ' if key in overrides else ' · ใช้ค่าตั้งต้น')
            label.setText(title+suffix)
        self.overrides=overrides
        self.style.setCurrentIndex(self.style.findData(matching_style(self.values())))
        self.loading=False
        self.update_mode_controls()

    def update_mode_controls(self):
        self.update_visibility()
        self.style.setEnabled(self.sheet_modes_enabled)
        for key in ('analysis_mode','ai_mode'):
            self.inputs[key].setEnabled(self.sheet_modes_enabled)
        unframed=self.inputs['analysis_mode'].currentData()=='unframed'
        for key in ('unframed_pocket_cleanup','unframed_shadow_rim'):
            self.inputs[key].setEnabled(self.sheet_modes_enabled and unframed)
        method=self.inputs['frame_cut_method'].currentData()
        self.inputs['frame_clearance'].setEnabled(method in ('inner_edge','inner_connected'))
        separate=self.inputs['crop_separate_sides'].isChecked()
        for key in ('crop_top','crop_right','crop_bottom','crop_left'):
            self.inputs[key].setEnabled(separate)
            self.inputs[key].setToolTip('วิธีวัดขอบ: ระยะตัดเข้าเพิ่มหลังระยะเว้น · วิธีคงที่/แบบเดิม: ระยะตัดเข้าจากกรอบที่ตรวจพบ · 0 = ไม่ตัดเพิ่ม')
        for key in ('frame_hue_tolerance','frame_cleanup_band'):
            self.inputs[key].setEnabled(method=='inner_connected')
        self.inputs['inner_border_crop'].setEnabled(not separate and method not in ('inner_edge','inner_connected'))
        self.inputs['remove_printed_frame'].setEnabled(method=='legacy_color')
        active=self.inputs['background_mode'].currentData()!='keep'
        for key in ('bg_tolerance','bg_softness','clean_edge_strength','clean_edge_radius','remove_frame_numbers'):
            self.inputs[key].setEnabled(active and (key!='clean_edge_radius' or self.inputs['clean_edge_strength'].value()>0))
        self.inputs['unframed_edge_unmix'].setEnabled(self.inputs['analysis_mode'].currentData()=='unframed')
        haze_active=self.inputs['background_mode'].currentData()=='auto'
        self.inputs['alpha_haze_cleanup'].setEnabled(haze_active)
        for key in ('alpha_haze_threshold','alpha_haze_guard'):
            self.inputs[key].setEnabled(haze_active and self.inputs['alpha_haze_cleanup'].isChecked())

    def set_sheet_modes_enabled(self,enabled):
        self.sheet_modes_enabled=enabled
        for key in ('analysis_mode','ai_mode','unframed_pocket_cleanup','unframed_shadow_rim'):
            self.inputs[key].setEnabled(enabled and (key in ('analysis_mode','ai_mode')
                                                     or self.inputs['analysis_mode'].currentData()=='unframed'))
            if not enabled:
                self.inputs[key].setToolTip('วิธีแยกชีตและโหมด AI ตั้งได้ทั้งชีตเท่านั้น เลือก ทั้งชีต เพื่อเปลี่ยน')
        self.style.setEnabled(enabled)

    def values(self):
        return {key:(c.currentData() if isinstance(c,QComboBox) else c.isChecked() if isinstance(c,QCheckBox) else c.value()) for key,c in self.inputs.items()}


class BatchWorker(QThread):
    progress=Signal(str,str,str)
    completed=Signal(dict)
    failed=Signal(str)

    def __init__(self,project,output,ids):
        super().__init__(); self.project=deepcopy(project); self.output=output; self.ids=ids
        self.cancel=threading.Event()

    def run(self):
        try:
            result=run_project(self.project,self.output,self.ids,
                lambda *args:self.progress.emit(*args),self.cancel.is_set)
            self.completed.emit(result)
        except Exception as exc: self.failed.emit(str(exc))


class FolderImportDialog(QDialog):
    OUTPUT_FOLDERS={'out','output','outputs','result','results','stickers-370x320','stickers-cut','cut','underlay'}

    def __init__(self,folder,rows,existing=(),parent=None):
        super().__init__(parent)
        self.setWindowTitle('เลือกชีตที่จะเพิ่ม'); self.resize(750,500)
        self.folder=Path(folder).resolve(); self.existing={str(Path(p).resolve()) for p in existing}
        layout=QVBoxLayout(self)
        note=QLabel('เลือกชีตต้นฉบับ ไฟล์ในโฟลเดอร์ผลลัพธ์และภาพซ้ำจะไม่ถูกเลือกไว้ก่อน'); note.setWordWrap(True)
        layout.addWidget(note)
        self.tree=QTreeWidget(); self.tree.setHeaderLabels(['ภาพ','เหตุที่ควรตรวจ']); self.tree.setRootIsDecorated(False)
        layout.addWidget(self.tree)
        for row in rows:
            path=Path(row['path']).resolve(); relative=path.relative_to(self.folder)
            reasons=[]
            if any(part.lower() in self.OUTPUT_FOLDERS for part in relative.parts[:-1]): reasons.append('อยู่ในโฟลเดอร์ผลลัพธ์')
            if row['duplicate']: reasons.append('ภาพซ้ำ')
            if str(path) in self.existing: reasons.append('มีในโปรเจกต์แล้ว')
            item=QTreeWidgetItem([str(relative),' · '.join(reasons)])
            item.setData(0,Qt.UserRole,str(path)); item.setToolTip(0,str(path))
            item.setFlags(item.flags()|Qt.ItemIsUserCheckable)
            item.setCheckState(0,Qt.Unchecked if reasons else Qt.Checked)
            self.tree.addTopLevelItem(item)
        self.tree.header().setSectionResizeMode(0,QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1,QHeaderView.ResizeToContents)
        self.count=QLabel(); layout.addWidget(self.count)
        self.tree.itemChanged.connect(self.update_count); self.update_count()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('เพิ่มที่เลือก')
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    def selected_paths(self):
        return [self.tree.topLevelItem(index).data(0,Qt.UserRole)
                for index in range(self.tree.topLevelItemCount())
                if self.tree.topLevelItem(index).checkState(0)==Qt.Checked]

    def update_count(self,*args):
        self.count.setText(f'เลือกแล้ว {len(self.selected_paths())} จาก {self.tree.topLevelItemCount()} ภาพ')


class BatchWindow(QMainWindow):
    def __init__(self):
        from .locale_ui import configure_locale
        configure_locale()
        super().__init__(); self.project=BatchProject(); self.project_path=None; self.dirty=False
        self.recovery=None; self.recovery_failed=False      # set by enable_recovery() in the real program
        self.recovery_timer=QTimer(self); self.recovery_timer.setSingleShot(True); self.recovery_timer.setInterval(2000)
        self.recovery_timer.timeout.connect(self.write_recovery)
        self.worker=None; self.current_id=None; self.common=DEFAULT_PROOF_COLOR; self.cards=[]; self.loading=False
        self.output_root=None  # chosen once per opened project, then reused by every run
        self.settings=open_settings()
        self.setWindowTitle('MT LINE Sticker Studio — พื้นที่ทำงาน'); fit_to_screen(self,1440,900); self.setMinimumSize(1020,680)

        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(8,6,8,6)
        outer.setSpacing(4)
        toolbar=QToolBar('คำสั่งพื้นที่ทำงาน',self); toolbar.setObjectName('WorkspaceActions')
        toolbar.setMovable(False); toolbar.setFloatable(False)

        self.addToolBar(toolbar)
        self.edit_actions=[]
        for text,action in [('เพิ่มไฟล์',self.add_files),('เพิ่มโฟลเดอร์',self.add_folder),('เปิดโปรเจกต์',self.open_project),('บันทึกโปรเจกต์',self.save_project),('นำชีตที่เลือกออก',self.remove_selected)]:
            b=button(text,action); toolbar.addWidget(b); self.edit_actions.append(b)
        toolbar.addSeparator()
        self.run_selected=button('ประมวลผลที่เลือก',lambda:self.start(self.selected_ids()),True)
        self.run_selected.setToolTip('ประมวลผลชีตที่ไฮไลต์และเปิดใช้งาน ชีตที่เสร็จแล้วจะถูกประมวลผลใหม่ กด Ctrl/Shift ค้างแล้วคลิกเพื่อเลือกหลายชีต')
        self.run_all=button('ประมวลผลทั้งหมด',lambda:self.start(None),True)
        self.run_all.setToolTip('ประมวลผลทุกชีตที่เปิดใช้งาน รวมชีตที่เสร็จแล้ว ถ้าต้องการข้ามชีตที่เสร็จแล้ว ให้ใช้ ทำต่อที่ค้าง')
        self.retry=button('ลองใหม่เฉพาะที่ล้มเหลว',lambda:self.start([j.id for j in self.project.jobs if j.status=='FAILED']))
        self.retry.setToolTip('ประมวลผลชีตที่เปิดใช้งานซึ่งครั้งล่าสุดล้มเหลว')
        self.resume=button('ทำต่อที่ค้าง',lambda:self.start(self.project.resume_ids()))
        self.resume.setToolTip('ประมวลผลชีตที่พร้อม ค่าเปลี่ยน ถูกยกเลิก หรือถูกขัดจังหวะ ชีตที่ล้มเหลวให้ใช้ ลองใหม่เฉพาะที่ล้มเหลว')
        self.cancel=button('ยกเลิก',self.cancel_run); self.cancel.setEnabled(False)
        self.cancel.setToolTip('หยุดเริ่มชีตใหม่ ชีตที่กำลังทำอยู่จะทำจนเสร็จอย่างปลอดภัย')
        for b in (self.run_selected,self.run_all,self.retry,self.resume,self.cancel): toolbar.addWidget(b)
        toolbar.addSeparator()
        export_button=button('ส่งออก PNG ที่อนุมัติ',self.export_results); toolbar.addWidget(export_button); self.edit_actions.append(export_button)
        canvas_button=button('เตรียมผืนภาพ…',self.prepare_canvas); toolbar.addWidget(canvas_button); self.edit_actions.append(canvas_button)
        self.output_button=button('โฟลเดอร์ผลลัพธ์…',self.change_output_root)
        self.output_button.setToolTip('เลือกโฟลเดอร์ที่การประมวลผลจะเขียนผลลัพธ์ ถามครั้งเดียวต่อโปรเจกต์ แล้วใช้ซ้ำ')
        toolbar.addWidget(self.output_button); self.edit_actions.append(self.output_button)
        toolbar.addSeparator()
        toolbar.addWidget(button('เกี่ยวกับโปรแกรม',self.show_about))
        help_menu=self.menuBar().addMenu('ช่วยเหลือ')
        manual=help_menu.addAction('คู่มือภาษาไทย'); manual.setShortcut('F1')
        manual.triggered.connect(lambda:self.open_user_document('USER_MANUAL_TH'))
        prompts=help_menu.addAction('ตัวอย่างพรอมป์ต์ Sticker Sheet')
        prompts.triggered.connect(lambda:self.open_user_document('STICKER_PROMPTS_TH'))
        help_menu.addSeparator(); help_menu.addAction('ตั้งค่า OpenRouter…',self.open_openrouter_settings)
        help_menu.addAction('แจ้งปัญหา…',self.show_problem_report)
        help_menu.addAction('เกี่ยวกับโปรแกรม',self.show_about)
        toolbar.setToolTip('นำเข้า → ตั้งค่า → ประมวลผล → ตรวจ / แก้ไข → บันทึกโปรเจกต์ → ส่งออก PNG ที่อนุมัติ')
        self.splitter=QSplitter(Qt.Horizontal); outer.addWidget(self.splitter,1)
        left=QWidget(); ll=QVBoxLayout(left); ll.setContentsMargins(0,0,4,0)
        ll.addWidget(QLabel('ชีต · เลือกหนึ่งชีตเพื่อตรวจ'))
        self.tree=QTreeWidget(); self.tree.setHeaderLabels(['ชีต','สถานะ']); self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setRootIsDecorated(False); self.tree.setIconSize(QSize(40,32))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0,QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1,QHeaderView.ResizeToContents)
        self.tree.currentItemChanged.connect(self.select_item); self.tree.itemChanged.connect(self.toggle_item)
        ll.addWidget(self.tree); self.splitter.addWidget(left)
        self.tabs=QTabWidget(); self.splitter.addWidget(self.tabs)
        # The source sheet is opaque: a neutral surround reads better than a proof colour.
        self.source=ProofCanvas(); self.source.setMinimumSize(200,200); self.source.background=ProofCanvas.THEME
        self.source.placeholder='เลือกชีตทางซ้ายเพื่อดูภาพต้นฉบับ\nหรือกด เพิ่มไฟล์ / เพิ่มโฟลเดอร์ เพื่อเริ่มงาน'
        self.tabs.addTab(self.source,'ต้นฉบับ')
        result_page=QWidget(); rl=QVBoxLayout(result_page)
        proof=QHBoxLayout(); self.background=FocusCombo(); self.background.addItems([*PROOF_COLORS,'กำหนดเอง…'])
        self.background.currentTextChanged.connect(self.proof_color)
        self.output_view=FocusCombo(); self.output_view.addItem('พร้อมใช้ 370×320','canvas'); self.output_view.addItem('ตัดตามรูป','cut')
        self.output_view.currentIndexChanged.connect(lambda _:self.show_results())
        self.card_size=QSpinBox(); self.card_size.setRange(180,440); self.card_size.setValue(240); self.card_size.setSuffix(' px')
        self.card_size.valueChanged.connect(self.layout_cards)
        proof.addWidget(QLabel('มุมมอง')); proof.addWidget(self.output_view)
        proof.addWidget(QLabel('พื้นหลังสำหรับตรวจ')); proof.addWidget(self.background); proof.addStretch(); proof.addWidget(QLabel('ขนาดการ์ด')); proof.addWidget(self.card_size)
        self.approve_sheet_button=button('อนุมัติทุกดวงในชีตนี้',self.approve_sheet)
        self.approve_sheet_button.setToolTip('อนุมัติดวงที่ยังไม่ตรวจทั้งหมดของชีตที่เลือก ดวงที่ตั้งเป็น ต้องแก้ จะไม่ถูกเปลี่ยน ตรวจภาพด้วยตาก่อนกด')
        proof.addWidget(self.approve_sheet_button)
        rl.addLayout(proof); self.result_note=QLabel('ประมวลผลชีตเพื่อดูสติกเกอร์พื้นโปร่งใสแต่ละดวง'); self.result_note.setWordWrap(True); rl.addWidget(self.result_note)
        self.system_details_toggle=QPushButton('แสดงรายละเอียดระบบ')
        self.system_details_toggle.setAccessibleName('แสดงหรือซ่อนรายละเอียดระบบ')
        self.system_details_toggle.setCheckable(True); self.system_details_toggle.setEnabled(False)
        self.system_details_toggle.toggled.connect(self.toggle_system_details)
        rl.addWidget(self.system_details_toggle,0,Qt.AlignLeft)
        self.system_details=QPlainTextEdit(); self.system_details.setReadOnly(True)
        self.system_details.setAccessibleName('ผลวิเคราะห์ของระบบและคำแนะนำจาก OpenRouter')
        self.system_details.setMaximumHeight(180); self.system_details.setVisible(False)
        rl.addWidget(self.system_details)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.viewport().installEventFilter(self)
        self.card_area=QWidget(); self.grid=QGridLayout(self.card_area); self.grid.setAlignment(Qt.AlignTop|Qt.AlignLeft)
        self.scroll.setWidget(self.card_area); rl.addWidget(self.scroll); self.tabs.addTab(result_page,'ผลลัพธ์ · พร้อมใช้ / ตัดตามรูป')
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.tabs.addTab(self.log,'บันทึกการทำงาน')
        self.inspector=QTabWidget(); self.inspector.setMinimumWidth(380); self.splitter.addWidget(self.inspector)  # settings tab bar needs ~340 px
        item_panel=QWidget(); form_layout=QVBoxLayout(item_panel)
        self.item_title=QLabel('เลือกชีต'); self.item_title.setWordWrap(True); form_layout.addWidget(self.item_title)
        self.frame=QSpinBox(); self.frame.setRange(0,999); self.frame.setSpecialValueText('ทั้งชีต'); self.frame.setPrefix(''); self.frame.valueChanged.connect(self.refresh_properties)
        form_layout.addWidget(QLabel('ตั้งค่าให้ · ทั้งชีต หรือหมายเลขสติกเกอร์')); form_layout.addWidget(self.frame)
        form_layout.addWidget(button('ตรวจชีต / จำนวนที่คาดไว้',self.inspect_sheet))
        form_layout.addWidget(button('ลบสีกรอบเฉพาะพื้นที่',self.scoped_cleanup))
        self.item_form=SettingsForm(); self.item_form.changed.connect(self.item_change)
        self.item_form.openRouterRequested.connect(self.open_openrouter_settings)
        self.item_form.styleChosen.connect(self.item_style); form_layout.addWidget(self.item_form)
        form_layout.addWidget(button('กลับไปใช้ค่าตั้งต้น',self.reset_target))
        self.preview_one=button('ดูตัวอย่างสติกเกอร์นี้',lambda:self.start_sticker(False))
        self.reprocess_one=button('ประมวลผลสติกเกอร์นี้ใหม่',lambda:self.start_sticker(True),True)
        form_layout.addWidget(self.preview_one); form_layout.addWidget(self.reprocess_one)
        form_layout.addWidget(button('เทียบประวัติการแก้ไข',self.compare_history))
        form_layout.addWidget(button('คัดลอกค่าไปยังชีตที่เลือก',self.apply_selected))
        form_layout.addWidget(button('เลือกพื้นหลัง / ป้องกันตัวงาน',self.pick_background))
        form_layout.addWidget(button('โหลดค่าที่บันทึกไว้',self.load_preset))
        form_layout.addWidget(button('บันทึกค่าของเป้าหมายนี้',self.save_target_preset))
        form_layout.addWidget(button('เปิดโฟลเดอร์ผลลัพธ์',self.open_output))
        self.item_info=QLabel(''); self.item_info.setWordWrap(True); form_layout.addWidget(self.item_info); form_layout.addStretch()
        item_scroll=QScrollArea(); item_scroll.setWidgetResizable(True); item_scroll.setWidget(item_panel)
        self.inspector.addTab(item_scroll,'ค่าของรายการ')
        default_panel=QWidget(); dl=QVBoxLayout(default_panel)
        dl.addWidget(QLabel('ค่าตั้งต้นของโปรเจกต์ · ใช้กับทุกชีต ยกเว้นที่ตั้งเฉพาะ'))
        self.default_form=SettingsForm(); self.default_form.display(self.project.defaults); self.default_form.changed.connect(self.default_change)
        self.default_form.openRouterRequested.connect(self.open_openrouter_settings)
        self.default_form.styleChosen.connect(self.default_style); dl.addWidget(self.default_form)
        self.workers=QSpinBox(); self.workers.setRange(1,32); self.workers.setValue(self.project.workers); self.workers.valueChanged.connect(self.workers_change)
        dl.addWidget(QLabel('จำนวนชีตที่ทำพร้อมกัน')); dl.addWidget(self.workers)
        self.expected_default=FocusSpin(); self.expected_default.setRange(0,999)
        self.expected_default.setValue(int(self.settings.value('expected_count',8)))
        self.expected_default.setAccessibleName('จำนวนดวงต่อชีต')
        self.expected_default.setToolTip('ใช้กับชีตที่เพิ่มใหม่ ถ้าตรวจพบไม่ตรง โปรแกรมจะหยุดชีตนั้นไว้ให้ตรวจ · 0 = ไม่ตรวจจำนวน')
        self.expected_default.valueChanged.connect(lambda value:self.settings.setValue('expected_count',value))
        dl.addWidget(QLabel('จำนวนดวงต่อชีต (ใช้กับชีตที่เพิ่มใหม่ · 0 = ไม่ตรวจ)')); dl.addWidget(self.expected_default); dl.addStretch()
        defaults_scroll=QScrollArea(); defaults_scroll.setWidgetResizable(True); defaults_scroll.setWidget(default_panel)
        self.inspector.addTab(defaults_scroll,'ค่าตั้งต้น')
        self.splitter.setSizes([260,780,400]); self.splitter.setChildrenCollapsible(False)
        self.splitter.splitterMoved.connect(self.layout_cards)
        state=self.settings.value('splitter')
        if state: self.splitter.restoreState(state)
        geometry=self.settings.value('geometry')
        if geometry: self.restoreGeometry(geometry)
        self.statusBar().showMessage('เพิ่มชีตสติกเกอร์ หรือเปิดโปรเจกต์ที่บันทึกไว้เพื่อเริ่มงาน')
        self.refresh_properties()

    def mark_dirty(self):
        self.dirty=True; self.setWindowTitle('MT LINE Sticker Studio — พื้นที่ทำงาน *')
        # Not restarted while it runs, so steady editing cannot postpone the copy.
        if self.recovery and not self.recovery_timer.isActive(): self.recovery_timer.start()

    def enable_recovery(self,root,old_roots=()):
        from .recovery import RecoveryStore
        self.recovery=RecoveryStore(root,old_roots)

    def write_recovery(self):
        if not self.recovery or not self.dirty: return
        try: self.recovery.write(self.project,self.project_path); self.recovery_failed=False
        except (ValueError,OSError) as exc:
            if not self.recovery_failed:
                self.statusBar().showMessage('เก็บสำเนากู้งานไม่สำเร็จ ให้บันทึกโปรเจกต์เอง: '+thai_message(str(exc)))
            self.recovery_failed=True

    def clear_recovery(self):
        self.recovery_timer.stop()
        if self.recovery: self.recovery.clear()

    def offer_recovery(self):
        """Ask about work left by a program that did not close normally."""
        if not self.recovery: return
        waiting=self.recovery.abandoned()
        try:
            while waiting:
                choice=self.ask_recovery(waiting[0])
                if choice=='later': return
                if choice=='delete': waiting.pop(0).delete(); continue
                work=waiting[0]; path=work.project_path
                # Saving must not replace a newer file or fail on a folder that is gone.
                if not path or work.original_is_newer() or not Path(path).parent.is_dir(): path=None
                self.show_project(work.project,path)
                self.mark_dirty(); self.write_recovery()
                # The old copy goes only once this window has its own.
                if not self.recovery_failed: waiting.pop(0).delete()
                self.statusBar().showMessage('กู้งานคืนแล้ว ตรวจงาน แล้วกด บันทึกโปรเจกต์')
                return
        finally:
            for work in waiting: work.keep()

    def ask_recovery(self,work):
        name=Path(work.project_path).name if work.project_path else 'งานที่ยังไม่เคยบันทึกเป็นไฟล์'
        text=f'ครั้งก่อนโปรแกรมปิดไปก่อนที่งานนี้จะถูกบันทึก\n\n{name}\nเก็บสำเนาล่าสุดเมื่อ {work.saved_at:%Y-%m-%d %H:%M}'
        box=QMessageBox(QMessageBox.Question,'พบงานที่ยังไม่ได้บันทึก','',QMessageBox.NoButton,self)
        restore=None
        if work.project:
            approved=sum(work.project.review_state(job,frame)=='APPROVED'
                         for job in work.project.jobs for frame in range(1,len(job.outputs)+1))
            text+=f'\n{len(work.project.jobs)} ชีต · อนุมัติแล้ว {approved} ดวง'
            if work.original_is_newer():
                text+='\n\nไฟล์โปรเจกต์เดิมถูกบันทึกหลังสำเนานี้ ถ้ากู้คืน โปรแกรมจะให้บันทึกเป็นไฟล์ใหม่ ไฟล์เดิมจึงไม่ถูกเขียนทับ'
            restore=box.addButton('กู้งานคืน',QMessageBox.AcceptRole); box.setDefaultButton(restore)
        else: text+='\n\nเปิดสำเนานี้ไม่ได้: '+thai_message(work.error)
        delete=box.addButton('ลบสำเนานี้',QMessageBox.DestructiveRole)
        later=box.addButton('ไว้ทีหลัง',QMessageBox.RejectRole); box.setEscapeButton(later)
        box.setText(text); box.exec()
        if restore is not None and box.clickedButton() is restore: return 'restore'
        if box.clickedButton() is not delete: return 'later'
        sure=QMessageBox.question(self,'ลบสำเนากู้งาน','ลบสำเนานี้ถาวร กู้คืนอีกไม่ได้ ลบหรือไม่?',
                                  QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        return 'delete' if sure==QMessageBox.Yes else 'later'

    def open_openrouter_settings(self):
        from .openrouter_ui import OpenRouterDialog
        dialog=OpenRouterDialog(self)
        try: return dialog.exec()==QDialog.Accepted
        # A closed dialog that keeps its long model list until the program ends
        # makes Python crash during shutdown.
        finally: dialog.deleteLater()

    def openrouter_ready(self):
        """Offer the settings window when an AI run has no usable key or model."""
        from .openrouter_client import load_local_settings
        for _ in range(2):
            try: load_local_settings(); return True
            except (ValueError,OSError) as exc: reason=str(exc)
            if QMessageBox.question(self,'ยังไม่ได้ตั้งค่า OpenRouter',
                    thai_message(reason)+'\n\nเปิดหน้าตั้งค่าตอนนี้หรือไม่? ถ้าไม่ใช้ AI ให้เปลี่ยน ตัวช่วย OpenRouter เป็น ปิด',
                    QMessageBox.Yes|QMessageBox.No,QMessageBox.Yes)!=QMessageBox.Yes: return False
            if not self.open_openrouter_settings(): return False
        return False

    def show_problem_report(self):
        from .problem_report import ProblemDialog
        ProblemDialog(self).exec()

    def show_about(self):
        from .about_ui import AboutDialog
        AboutDialog(self).exec()

    def open_user_document(self,name):
        path=PathManager.user_document(name)
        if not path.is_file():
            QMessageBox.warning(self,'ไม่พบคู่มือ','ไม่พบเอกสาร กรุณาแตก ZIP ทั้งหมดแล้วเปิดโปรแกรมใหม่'); return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,'เปิดคู่มือไม่ได้',f'เปิดเอกสารไม่สำเร็จ: {path}')

    def selected_ids(self): return [item.data(0,Qt.UserRole) for item in self.tree.selectedItems()]

    def refresh_tree(self):
        self.loading=True
        selected=set(self.selected_ids()); current=self.current_id
        self.tree.clear()
        for job in self.project.jobs:
            state=sheet_state_text(job.status)
            item=QTreeWidgetItem([Path(job.source).name,state]); item.setData(0,Qt.UserRole,job.id)
            item.setToolTip(0,job.source); item.setToolTip(1,thai_message('\n'.join(filter(None,[job.error,*job.warnings]))))
            item.setFlags(item.flags()|Qt.ItemIsUserCheckable); item.setCheckState(0,Qt.Checked if job.enabled else Qt.Unchecked)
            item.setIcon(0,QIcon(job.source)); self.tree.addTopLevelItem(item)
            if job.id==current: self.tree.setCurrentItem(item,0,QItemSelectionModel.NoUpdate)
            item.setSelected(job.id in selected)
        self.tree.resizeColumnToContents(1); self.loading=False

    def select_item(self,item,previous=None):
        if self.loading: return
        self.current_id=item.data(0,Qt.UserRole) if item else None
        self.frame.blockSignals(True); self.frame.setValue(0); self.frame.blockSignals(False)
        self.refresh_properties(); self.show_results()

    def toggle_item(self,item,column):
        if self.loading: return
        self.project.job(item.data(0,Qt.UserRole)).enabled=item.checkState(0)==Qt.Checked; self.mark_dirty()

    def add_files(self):
        paths,_=QFileDialog.getOpenFileNames(self,'เพิ่มชีตสติกเกอร์','','ภาพ (*.png *.jpg *.jpeg *.webp)')
        if paths: self.import_paths(paths)

    def add_folder(self):
        path=QFileDialog.getExistingDirectory(self,'เพิ่มชีตจากโฟลเดอร์ (รวมโฟลเดอร์ย่อย)')
        if not path: return
        try: rows=scan_folder(path,recursive=True)
        except OSError as exc: QMessageBox.warning(self,'สแกนโฟลเดอร์ไม่ได้',thai_message(str(exc))); return
        if not rows:
            QMessageBox.information(self,'เพิ่มโฟลเดอร์','ไม่พบภาพที่รองรับ'); return
        dialog=FolderImportDialog(path,rows,(j.source for j in self.project.jobs),self)
        if dialog.exec()!=QDialog.Accepted: return
        paths=dialog.selected_paths()
        if paths: self.import_paths(paths)

    def import_paths(self,paths):
        before=len(self.project.jobs)
        self.perform(lambda:self.project.add_files(paths))
        for job in self.project.jobs[before:]:
            if not job.expected_count: job.expected_count=self.expected_default.value()
        self.refresh_tree()
        added=len(self.project.jobs)-before
        self.statusBar().showMessage(f'เพิ่ม {added} ชีตแล้ว · เลือกชีตแล้วกด ตรวจชีต / จำนวนที่คาดไว้ หรือกดประมวลผล'
                                     if added else 'ไม่ได้เพิ่มชีตใหม่ (อาจมีในโปรเจกต์แล้ว)')

    def remove_selected(self):
        ids=set(self.selected_ids())
        if not ids:
            self.statusBar().showMessage('เลือกแถวชีตที่จะนำออกก่อน'); return
        answer=QMessageBox.question(self,'นำชีตที่เลือกออก',
            f'นำชีตที่เลือก {len(ids)} ชีตออกจากโปรเจกต์นี้หรือไม่?\nไฟล์ต้นฉบับและไฟล์ผลลัพธ์ยังอยู่ในดิสก์',
            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        self.project.jobs=[j for j in self.project.jobs if j.id not in ids]
        self.current_id=None; self.refresh_tree(); self.refresh_properties(); self.show_results(); self.mark_dirty()
        self.statusBar().showMessage(f'นำ {len(ids)} ชีตออกจากโปรเจกต์แล้ว ไฟล์ในดิสก์ยังอยู่')

    def perform(self,action):
        try: action(); self.mark_dirty(); return True
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'เปลี่ยนค่าไม่ได้',thai_message(str(exc))); return False

    def refresh_properties(self):
        self.item_form.setEnabled(self.current_id is not None)
        target=bool(self.current_id and self.frame.value()>0)
        self.preview_one.setEnabled(target)
        # Use the condition, not isEnabled(): while a run is active the parent
        # inspector is disabled.
        has_output=target and self.frame.value()<=len(self.project.job(self.current_id).outputs)
        self.reprocess_one.setEnabled(has_output)
        if not self.current_id:
            self.item_title.setText('เลือกชีตเพื่อแก้ค่า')
            self.source.picture=QPixmap(); self.source.update(); return
        job=self.project.job(self.current_id); frame=self.frame.value() or None
        try: config=self.project.effective(job,frame)
        except ValueError as exc: self.item_info.setText(thai_message(str(exc))); return
        self.item_title.setText(Path(job.source).name+ ('\nกำลังแก้ค่าทั้งชีต' if frame is None else f'\nกำลังแก้ค่าเฉพาะสติกเกอร์ {frame:02d}'))
        overrides=job.overrides if frame is None else job.frames.get(str(frame),{})
        self.item_form.display(config,overrides)
        self.item_form.set_sheet_modes_enabled(frame is None)
        inferred_note=''
        if job.inferred_frames:
            if frame is None:
                inferred_note='\nตรวจกรอบที่สร้างขึ้นจากตำแหน่งข้างเคียง: '+', '.join(f'{index:02d}' for index in job.inferred_frames)
            elif frame in job.inferred_frames:
                inferred_note='\nกรอบนี้สร้างขึ้นจากตำแหน่งกรอบข้างเคียง ให้ตรวจครอปจากต้นฉบับ'
        warnings=thai_message('\n'.join(job.warnings))
        preflight_note=''
        if job.preflight_signature:
            from .sheet_preflight import preflight_signature
            if job.preflight_signature!=preflight_signature(self.project,job):
                preflight_note='\nผลตรวจชีตล้าสมัย ให้ตรวจชีตอีกครั้งก่อนประมวลผล'
        self.item_info.setText(f'{status_text(job.status)}\n{thai_message(job.error)}{inferred_note}{preflight_note}\n{warnings}\n{analysis_summary(job.analysis_report)}\n{marks_summary(config)}\nเลือกหมายเลขสติกเกอร์เพื่อดูตัวอย่างหรือประมวลผลใหม่ ต้องประมวลผลทั้งชีตก่อนจึงบันทึกทีละดวงได้ ไฟล์เดิมยังเก็บไว้')
        self.source.picture=QPixmap(job.source); self.source.update()

    def item_change(self,key,value):
        if not self.current_id: return
        self.perform(lambda:self.project.update([self.current_id],{key:value},self.frame.value() or None))
        self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def default_change(self,key,value):
        self.perform(lambda:self.project.set_defaults({key:value}))
        self.default_form.display(self.project.defaults); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def item_style(self,values):
        # Presets hold whole-sheet values; the form disables the control for a sticker target.
        if not self.current_id or self.frame.value(): return
        self.perform(lambda:self.project.update([self.current_id],values,None))
        self.refresh_properties(); self.refresh_tree(); self.update_result_note()
        self.statusBar().showMessage('ใช้รูปแบบชีตแล้ว · ตรวจชีตอีกครั้งก่อนประมวลผล')

    def default_style(self,values):
        self.perform(lambda:self.project.set_defaults(values))
        self.default_form.display(self.project.defaults); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def workers_change(self,value): self.project.workers=value; self.mark_dirty()

    def reset_target(self):
        if not self.current_id: return
        job=self.project.job(self.current_id); frame=self.frame.value()
        values=job.frames.get(str(frame),{}) if frame else job.overrides
        if values:
            target=f'ดวงที่ {frame}' if frame else 'ชีตนี้'
            if QMessageBox.question(self,'กลับไปใช้ค่าตั้งต้น',
                    f'ล้างค่าที่ตั้งเฉพาะของ{target} {len(values)} รายการ รวมจุดพื้นหลัง จุดป้องกัน และกฎสี ถ้ามี\nย้อนกลับไม่ได้ ต้องการล้างหรือไม่?')!=QMessageBox.Yes: return
        self.project.reset(self.current_id,frame or None); self.mark_dirty(); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def apply_selected(self):
        values=self.item_form.values()
        if self.frame.value():
            from .batch_project import SHEET_SCOPED_CONFIG_FIELDS
            values={key:value for key,value in values.items() if key not in SHEET_SCOPED_CONFIG_FIELDS}
        others=[i for i in self.selected_ids() if i!=self.current_id]
        if others and QMessageBox.question(self,'คัดลอกค่าไปยังชีตที่เลือก',
                f'ใช้ค่าที่แสดงอยู่กับอีก {len(others)} ชีตที่เลือก ค่าเดิมของชีตเหล่านั้นจะถูกแทนที่ ต้องการคัดลอกหรือไม่?')!=QMessageBox.Yes: return
        self.perform(lambda:self.project.update(self.selected_ids(),values))
        self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def pick_background(self):
        if not self.current_id: return
        job=self.project.job(self.current_id)
        try:
            target=self.frame.value() or None
            dialog=BackgroundDialog(job.source,self.project.effective(job,target),self)
            if target:
                dialog.locked_target=True
                dialog.frame.setCurrentIndex(target-1); dialog.frame.setEnabled(False)
                dialog.scope.setCurrentIndex(dialog.scope.findData('frame')); dialog.scope.setEnabled(False)
            dialog.scope.removeItem(dialog.scope.findData('batch'))
            if dialog.exec():
                self.project.update([job.id],{'background_guidance':dialog.session.config.background_guidance,
                                              'bg_tolerance':dialog.session.config.bg_tolerance},frame=target)
                self.mark_dirty(); self.refresh_properties(); self.refresh_tree(); self.update_result_note()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'เลือกพื้นหลัง',thai_message(str(exc)))

    def load_preset(self):
        if not self.current_id: return
        path,_=QFileDialog.getOpenFileName(self,'โหลดค่าให้ชีต / สติกเกอร์ที่เลือก','','ไฟล์ค่าที่บันทึกไว้ (*.json)')
        if not path: return
        def apply():
            config=StudioConfig.load(path)
            values=asdict(config.engine)
            if self.frame.value():
                from .batch_project import SHEET_SCOPED_CONFIG_FIELDS
                values={key:value for key,value in values.items() if key not in SHEET_SCOPED_CONFIG_FIELDS}
            self.project.update([self.current_id],values,frame=self.frame.value() or None)
        self.perform(apply); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def save_target_preset(self):
        if not self.current_id: return
        path,_=QFileDialog.getSaveFileName(self,'บันทึกค่าของเป้าหมายนี้','','ไฟล์ค่าที่บันทึกไว้ (*.json)')
        if not path: return
        try:
            config=self.project.effective(self.project.job(self.current_id),self.frame.value() or None)
            StudioConfig(engine=config).save(path)
            self.statusBar().showMessage('บันทึกค่าแล้ว จุดกำหนดพื้นหลังยังผูกกับชีตต้นฉบับเดิม')
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'บันทึกค่า',thai_message(str(exc)))

    def proof_color(self,text):
        if text=='กำหนดเอง…':
            color=QColorDialog.getColor(QColor('#FFFFFF'),self,'พื้นหลังสำหรับตรวจร่วม')
            if not color.isValid(): return
            self.common=color.name()
        else: self.common=PROOF_COLORS[text]
        for card in self.cards: card.set_common(self.common)

    def update_result_note(self):
        if not self.current_id:
            self.result_note.setText('เลือกชีต แล้วประมวลผลเพื่อตรวจผลลัพธ์')
            self.system_details.clear(); self.system_details_toggle.setChecked(False)
            self.system_details_toggle.setEnabled(False)
            return
        job=self.project.job(self.current_id)
        for i,card in enumerate(self.cards,1):
            card.set_review_state(self.project.review_state(job,i))
        self.result_note.setText(result_headline_text(job))
        self.system_details.setPlainText(result_details_text(job))
        has_details=bool(job.analysis_report or job.error or job.outputs)
        if not has_details: self.system_details_toggle.setChecked(False)
        self.system_details_toggle.setEnabled(has_details)

    def toggle_system_details(self,visible):
        self.system_details.setVisible(visible)
        self.system_details_toggle.setText('ซ่อนรายละเอียดระบบ' if visible else 'แสดงรายละเอียดระบบ')

    def show_results(self):
        for card in self.cards: self.grid.removeWidget(card); card.deleteLater()
        self.cards=[]; self.update_result_note()
        if self.current_id:
            job=self.project.job(self.current_id)
            paths=job.cut_outputs if self.output_view.currentData()=='cut' and job.cut_outputs else job.outputs
            for i,path in enumerate(paths,1):
                card=ResultCard(path,i,self.common); card.selected.connect(self.frame.setValue)
                card.editRequested.connect(self.edit_result); self.cards.append(card)
                card.set_review_state(self.project.review_state(job,i))
                card.reviewRequested.connect(self.review_result)
        self.layout_cards()

    def layout_cards(self,*args):
        size=self.card_size.value(); columns=max(1,self.scroll.viewport().width()//(size+16))
        for i,card in enumerate(self.cards):
            self.grid.removeWidget(card); card.setFixedSize(size,size+210); self.grid.addWidget(card,i//columns,i%columns)

    def eventFilter(self,watched,event):
        if hasattr(self,'scroll') and watched is self.scroll.viewport() and event.type()==QEvent.Resize and hasattr(self,'card_size'):
            QTimer.singleShot(0,self.layout_cards)
        return super().eventFilter(watched,event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'card_size'): self.layout_cards()

    def open_output(self):
        if self.current_id:
            paths=self.project.job(self.current_id).outputs
            if paths: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(paths[0]).parent)))

    def save_project(self):
        path=self.project_path
        if not path: path,_=QFileDialog.getSaveFileName(self,'บันทึกโปรเจกต์','','โปรเจกต์สติกเกอร์ (*.json)')
        if not path: return False
        try:
            self.project.save(path); self.project_path=path; self.dirty=False; self.clear_recovery()
            self.setWindowTitle('MT LINE Sticker Studio — '+Path(path).name)
            self.statusBar().showMessage('บันทึกโปรเจกต์แล้ว: '+str(path)); return True
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'บันทึกไม่สำเร็จ',thai_message(str(exc))); return False

    def may_discard(self):
        if not self.dirty: return True
        result=QMessageBox.question(self,'โปรเจกต์ยังไม่ได้บันทึก','บันทึกการเปลี่ยนแปลงก่อนทำต่อหรือไม่?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel)
        return self.save_project() if result==QMessageBox.Save else result==QMessageBox.Discard

    def open_project(self):
        if not self.may_discard(): return
        path,_=QFileDialog.getOpenFileName(self,'เปิดโปรเจกต์','','โปรเจกต์สติกเกอร์ (*.json)')
        if not path: return
        try:
            project=BatchProject.load(path)
            self.show_project(project,path); self.dirty=False; self.clear_recovery()
            self.setWindowTitle('MT LINE Sticker Studio — '+Path(path).name)
            self.statusBar().showMessage(f'เปิดโปรเจกต์แล้ว: {len(project.jobs)} ชีต · เลือกชีตเพื่อตรวจผลลัพธ์')
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'เปิดไม่สำเร็จ',thai_message(str(exc)))

    def show_project(self,project,path):
        self.project=project; self.project_path=path; self.current_id=None; self.output_root=None
        self.default_form.display(project.defaults); self.workers.blockSignals(True); self.workers.setValue(project.workers); self.workers.blockSignals(False)
        self.refresh_tree(); self.refresh_properties(); self.show_results()

    def start(self,ids):
        if self.worker and self.worker.isRunning(): return
        ids=None if ids is None else list(ids)
        if not any(j.enabled and (ids is None or j.id in ids) for j in self.project.jobs):
            self.statusBar().showMessage('เลือกชีตที่เปิดใช้งานอย่างน้อยหนึ่งชีต'); return
        selected=[j for j in self.project.jobs if j.enabled and (ids is None or j.id in ids)]
        from .sheet_preflight import preflight_signature
        stale=[Path(job.source).name for job in selected if job.preflight_signature and
               job.preflight_signature!=preflight_signature(self.project,job)]
        if stale:
            QMessageBox.warning(self,'ผลตรวจชีตล้าสมัย',
                'ค่าของชีตหรือจำนวนที่คาดไว้เปลี่ยนหลังการตรวจ ให้ตรวจชีตเหล่านี้อีกครั้งก่อนประมวลผล:\n\n'+
                '\n'.join(stale))
            return
        remote_modes={self.project.effective(job).ai_mode for job in selected} & {'on','auto'}
        if remote_modes and not self.openrouter_ready(): return
        if remote_modes:
            modes=', '.join(AI_MODE_TEXT[mode] for mode in ('on','auto') if mode in remote_modes)
            remote_jobs=[(Path(job.source).name,self.project.effective(job).ai_mode) for job in selected
                         if self.project.effective(job).ai_mode in ('on','auto')]
            sheet_list='\n'.join(f'• {name} — {AI_MODE_TEXT[mode]}' for name,mode in remote_jobs)
            detail=('เปิด: ส่งทุกชีตที่เลือกไปขอคำแนะนำ ' if 'on' in remote_modes else '')
            detail+=('อัตโนมัติ: ส่งเฉพาะชีตที่การวิเคราะห์ในเครื่องไม่แน่ใจ ' if 'auto' in remote_modes else '')
            detail+='ภาพต้นฉบับอาจถูกส่งไป OpenRouter และอาจมีค่าใช้บริการ คำแนะนำของ AI ไม่เปลี่ยนพิกเซลและข้ามการตรวจความปลอดภัยในเครื่องไม่ได้ ทำต่อหรือไม่?'
            consent=QMessageBox.question(self,'ส่งภาพให้ OpenRouter ตรวจ',f'{modes}\nชีตที่อาจถูกส่ง:\n{sheet_list}\n\n{detail}',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)
            if consent!=QMessageBox.Yes: return
        if not self.confirm_reprocess(selected): return
        output=self.require_output_root()
        if not output: return
        self.set_running(True)
        self.worker=BatchWorker(self.project,output,ids)
        self.worker.progress.connect(self.on_progress); self.worker.completed.connect(self.on_complete)
        self.worker.failed.connect(self.batch_failed)
        self.worker.finished.connect(lambda:self.set_running(False)); self.worker.start()

    def require_output_root(self):
        """Return this project's output root, asking only the first time."""
        if self.output_root and Path(self.output_root).is_dir():
            self.statusBar().showMessage('โฟลเดอร์ผลลัพธ์: '+self.output_root)
            return self.output_root
        return self.change_output_root()

    def change_output_root(self):
        output=QFileDialog.getExistingDirectory(self,'เลือกโฟลเดอร์ผลลัพธ์ (นอกโฟลเดอร์ต้นฉบับ)',
                                                self.output_root or PathManager.from_portable(self.settings.value('output_root','')))
        if not output: return None
        self.output_root=output; self.settings.setValue('output_root',PathManager.to_portable(output))
        self.output_button.setToolTip('โฟลเดอร์ผลลัพธ์: '+output+' · คลิกเพื่อเลือกโฟลเดอร์อื่น')
        self.statusBar().showMessage('โฟลเดอร์ผลลัพธ์: '+output)
        return output

    def set_running(self,running):
        for widget in self.edit_actions+[self.tree,self.inspector,self.run_selected,self.run_all,self.retry,self.resume]: widget.setEnabled(not running)
        self.cancel.setEnabled(running)
        for card in self.cards: card.setEnabled(not running)

    def start_sticker(self,save):
        if not self.current_id or not self.frame.value() or (self.worker and self.worker.isRunning()): return
        from .sticker_task_ui import StickerWorker
        job_id=self.current_id; frame=self.frame.value(); output=None
        if save:
            if not self.confirm_reprocess([self.project.job(job_id)],frame): return
            output=self.require_output_root()
            if not output: return
        self.set_running(True)
        self.statusBar().showMessage(f'กำลังประมวลผลสติกเกอร์ {frame:02d}…')
        self.worker=StickerWorker(self.project,job_id,frame,output)
        self.worker.completed.connect(lambda result:self.sticker_complete(job_id,frame,save,result))
        self.worker.failed.connect(lambda message:QMessageBox.warning(self,'งานสติกเกอร์',thai_message(message)))
        self.worker.finished.connect(lambda:self.set_running(False)); self.worker.start()

    def confirm_reprocess(self,jobs,frame=None):
        affected=[]; approved=[]
        for job in jobs:
            frames=[frame] if frame is not None else range(1,len(job.outputs)+1)
            manual=[str(i) for i in frames if self.project.is_manual(job,i)]
            if manual: affected.append(f'{Path(job.source).name}: '+', '.join(manual))
            # Reprocessing one chosen sticker is expected to need a new review;
            # a whole-sheet run can clear many approvals by surprise.
            count=0 if frame is not None else sum(self.project.review_state(job,i)=='APPROVED' for i in frames)
            if count: approved.append(f'{Path(job.source).name}: {count} ดวง')
        if not affected and not approved: return True
        parts=[]
        if affected:
            parts.append('สติกเกอร์เหล่านี้มีการแก้ด้วยมือ:\n'+'\n'.join(affected)+
                 '\n\nการประมวลผลใหม่จะสร้างภาพจากชีตอีกครั้ง และไม่นำงานแก้ด้วยมือกลับมาใส่ '
                 'ไฟล์เดิมยังอยู่ในประวัติการแก้ไข')
        if approved:
            parts.append('สติกเกอร์ที่อนุมัติแล้วในชีตเหล่านี้จะกลับเป็นยังไม่ตรวจ:\n'+'\n'.join(approved)+
                 '\n\nถ้าต้องการทำเฉพาะชีตใหม่หรือชีตที่ยังไม่เสร็จ ให้ตอบ ไม่ แล้วกด ทำต่อที่ค้าง')
        message='\n\n'.join(parts)+'\n\nประมวลผลใหม่หรือไม่?'
        title='มีงานแก้ด้วยมือก่อนประมวลผลใหม่' if affected else 'มีสติกเกอร์ที่อนุมัติแล้ว'
        return QMessageBox.question(self,title,message,
                                    QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes

    def compare_history(self):
        if not self.current_id or not self.frame.value(): return
        job=self.project.job(self.current_id); frame=self.frame.value()
        records=[r for r in reversed(job.history) if r['frame']==frame]
        if not records or frame>len(job.outputs):
            self.statusBar().showMessage('สติกเกอร์นี้ยังไม่มีประวัติการแก้ไข'); return
        labels=[revision_label(i,r) for i,r in enumerate(records)]
        chosen,ok=QInputDialog.getItem(self,'ประวัติการแก้ไข','เลือกฉบับก่อนหน้าเพื่อเทียบกับผลปัจจุบัน',labels,0,False)
        if not ok: return
        try:
            from PIL import Image
            import numpy as np
            from .sticker_task_ui import ComparisonDialog
            old=records[labels.index(chosen)]['output']
            if not Path(old).is_file(): raise ValueError('ไม่พบไฟล์ฉบับเก่า ให้นำโฟลเดอร์เดิมกลับมาก่อน')
            with Image.open(job.outputs[frame-1]) as im: current=np.array(im.convert('RGBA'))
            ComparisonDialog(current,old,frame,self,('history','ฉบับก่อนหน้าเทียบกับผลที่บันทึกปัจจุบัน')).exec()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'ประวัติการแก้ไข',thai_message(str(exc)))

    def inspect_sheet(self):
        if not self.current_id: return
        from .workflow_ui import PreflightDialog
        try:
            dialog=PreflightDialog(self.project,self.current_id,self)
            if dialog.exec():
                job=self.project.job(self.current_id); job.expected_count=dialog.expected.value()
                if dialog.switch_to_unframed:
                    # A sheet override, so other sheets keep their mode. The
                    # Grid inspection is not recorded: it no longer applies.
                    self.project.update([job.id],{'analysis_mode':'unframed'})
                    self.mark_dirty(); self.refresh_tree(); self.refresh_properties()
                    self.statusBar().showMessage('เปลี่ยนชีตนี้เป็นแบบไม่มีกรอบแล้ว')
                    return self.inspect_sheet()
                from .sheet_preflight import preflight_signature
                job.preflight_signature=preflight_signature(self.project,job)
                job.preflight_mask_sha256=dialog.report.get('mask_sha256','')
                self.mark_dirty()
                if dialog.selected_frame is not None:
                    self.frame.setValue(dialog.selected_frame); self.start_sticker(False)
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'ตรวจชีต',thai_message(str(exc)))

    def scoped_cleanup(self):
        if not self.current_id or not self.frame.value():
            self.statusBar().showMessage('เลือกหมายเลขสติกเกอร์ก่อนกำหนดพื้นที่ที่อนุญาตให้ลบ'); return
        from .workflow_ui import CleanupDialog
        try:
            dialog=CleanupDialog(self.project,self.current_id,self.frame.value(),self)
            if dialog.exec():
                self.project.update([self.current_id],{'scoped_cleanup':dialog.result_rules},self.frame.value())
                self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.update_result_note()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'ลบสีกรอบเฉพาะพื้นที่',thai_message(str(exc)))

    def edit_sticker_pixels(self):
        if self.worker and self.worker.isRunning(): return
        if not self.current_id or not self.frame.value(): return
        from .mask_editor_ui import MaskDialog
        job=self.project.job(self.current_id); frame=self.frame.value()
        if frame>len(job.outputs): return
        try:
            while 1<=frame<=len(job.outputs):
                previous=job.outputs[frame-1]
                dialog=MaskDialog(previous,self,frame,len(job.outputs))
                accepted=dialog.exec()
                if accepted and dialog.output:
                    self.project.apply_manual_edit(job.id,frame,previous,dialog.output)
                    self.mark_dirty()
                if not accepted or not dialog.navigation: break
                frame+=dialog.navigation; self.frame.setValue(frame)
            self.show_results(); self.refresh_properties()
            self.statusBar().showMessage('ตรวจภาพล่าสุด แล้วบันทึกโปรเจกต์')
        except (OSError,ValueError) as exc: QMessageBox.warning(self,'แก้ไขภาพ',thai_message(str(exc)))

    def edit_result(self,frame):
        if self.output_view.currentData()=='cut':
            self.output_view.setCurrentIndex(self.output_view.findData('canvas'))
            self.statusBar().showMessage('กำลังแก้ภาพพร้อมใช้ ภาพตัดตามรูปที่คู่กันจะสร้างใหม่เมื่อบันทึก')
        self.frame.setValue(frame); self.edit_sticker_pixels()

    def review_result(self,frame,state):
        if self.worker and self.worker.isRunning(): return
        ok=self.perform(lambda:self.project.set_review(self.current_id,frame,state)); self.update_result_note()
        if ok:
            label={'APPROVED':'อนุมัติ','NEEDS_FIX':'ต้องแก้','UNREVIEWED':'ยังไม่ตรวจ'}.get(state,state)
            self.statusBar().showMessage(f'สติกเกอร์ {frame:02d}: {label} · บันทึกโปรเจกต์เพื่อเก็บสถานะการตรวจ')

    def approve_sheet(self):
        if not self.current_id or (self.worker and self.worker.isRunning()): return
        job=self.project.job(self.current_id)
        states=[self.project.review_state(job,frame) for frame in range(1,len(job.outputs)+1)]
        todo=[frame for frame,state in enumerate(states,1) if state=='UNREVIEWED']
        held=states.count('NEEDS_FIX')
        if not todo:
            self.statusBar().showMessage('ไม่มีดวงที่ยังไม่ตรวจในชีตนี้'); return
        note=f'\nดวงที่ตั้งเป็น ต้องแก้ {held} ดวงจะไม่ถูกเปลี่ยน' if held else ''
        leftover=[f'{frame:02d}' for frame in self.project.leftover_frames(job) if frame in todo]
        if leftover: note+='\n\nอาจมีสีพื้นชีตค้างอยู่ด้านใน ให้ดูดวงที่ '+', '.join(leftover)+' ก่อน'
        answer=QMessageBox.question(self,'อนุมัติทุกดวงในชีตนี้',
            f'อนุมัติ {len(todo)} ดวงที่ยังไม่ตรวจของ {Path(job.source).name} หรือไม่?{note}\n'
            'ควรดูภาพทุกดวงบนพื้นหลังสำหรับตรวจก่อน',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        failed=[]
        for frame in todo:
            try: self.project.set_review(self.current_id,frame,'APPROVED')
            except (ValueError,OSError): failed.append(frame)
        self.mark_dirty(); self.update_result_note()
        text=f'อนุมัติ {len(todo)-len(failed)} ดวงแล้ว · บันทึกโปรเจกต์เพื่อเก็บสถานะการตรวจ'
        if failed: text+=' · ไม่ผ่านการตรวจทางเทคนิค: '+', '.join(f'{f:02d}' for f in failed)
        self.statusBar().showMessage(text)

    def export_results(self):
        from .review_export import export_reviewed, reviewed_rows
        # Check readiness before asking for a folder, so a blocked export is
        # reported immediately with what is left to review.
        try: count=len(reviewed_rows(self.project))
        except (ValueError,OSError) as exc:
            pending=sum(1 for job in self.project.jobs if job.enabled
                        for frame in range(1,len(job.outputs)+1) if self.project.review_state(job,frame)!='APPROVED')
            detail=f'\n\nสติกเกอร์ที่ยังไม่อนุมัติ: {pending} ดวง' if pending else ''
            QMessageBox.warning(self,'ยังส่งออกไม่ได้',thai_message(str(exc))+detail); return
        from .canvas import LINE_SET_SIZES
        if count not in LINE_SET_SIZES:
            answer=QMessageBox.question(self,'จำนวนดวงไม่ตรงชุด LINE',
                f'อนุมัติแล้ว {count} ดวง LINE รับชุดละ 8, 16, 24, 32 หรือ 40 ดวง\n'
                'ส่งออกต่อหรือไม่? (ส่งออกได้ แต่ต้องเพิ่มหรือลดดวงก่อนยื่น LINE)',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
            if answer!=QMessageBox.Yes: return
        output=QFileDialog.getExistingDirectory(self,f'ส่งออก PNG ที่อนุมัติ {count} คู่ — เลือกโฟลเดอร์')
        if not output: return
        try:
            result=export_reviewed(self.project,output)
            self.statusBar().showMessage('ส่งออก PNG ที่อนุมัติแล้ว: '+str(result))
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(result)))
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'ยังส่งออกไม่ได้',thai_message(str(exc)))

    def prepare_canvas(self):
        from .canvas_ui import CanvasDialog
        if self.worker and self.worker.isRunning(): return
        groups={}; previous_scopes={}
        if self.current_id:
            job=self.project.job(self.current_id); frame=self.frame.value()
            if 1<=frame<=len(job.outputs):
                label='สติกเกอร์ที่เลือก' if job.status=='COMPLETED' else f'สติกเกอร์ที่เลือก · ผลครั้งก่อน ({status_text(job.status)})'
                groups[label]=[job.outputs[frame-1]]
                if job.status!='COMPLETED': previous_scopes[label]=job.status
        selected=set(self.selected_ids())
        for scope,jobs in (('ชีตที่เลือก',[j for j in self.project.jobs if j.id in selected]),
                           ('ทุกชีตที่เปิดใช้งาน',[j for j in self.project.jobs if j.enabled])):
            current=[p for job in jobs if job.status=='COMPLETED' for p in job.outputs]
            previous=[p for job in jobs if job.status!='COMPLETED' for p in job.outputs]
            if current: groups[f'{scope} · ผลปัจจุบัน']=current
            if previous:
                label=f'{scope} · ผลครั้งก่อน'
                groups[label]=previous
                previous_scopes[label]=', '.join(sorted({status_text(job.status) for job in jobs if job.status!='COMPLETED' and job.outputs}))
        if not groups:
            QMessageBox.information(self,'เตรียมผืนภาพ','ประมวลผลชีตก่อนเพื่อสร้างสติกเกอร์'); return
        CanvasDialog(groups,self,previous_scopes=previous_scopes).exec()

    def sticker_complete(self,job_id,frame,save,result):
        if save:
            try: self.project.apply_sticker(job_id,frame,result)
            except ValueError as exc: QMessageBox.warning(self,'ใช้ผลลัพธ์ไม่ได้',thai_message(str(exc))); return
            self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.show_results()
            self.tabs.setCurrentIndex(1)
            self.statusBar().showMessage(f'อัปเดตสติกเกอร์ {frame:02d} แล้ว ไฟล์ผลลัพธ์อื่นยังอยู่ บันทึกโปรเจกต์เพื่อเก็บการอ้างอิง')
        else:
            from .sticker_task_ui import ComparisonDialog
            outputs=self.project.job(job_id).outputs
            previous=outputs[frame-1] if frame<=len(outputs) else None
            self.statusBar().showMessage('ตัวอย่าง: '+thai_message(result.get('background_decision',('','พร้อม'))[1]))
            ComparisonDialog(result['rgba'],previous,frame,self,result.get('background_decision'),crop_preview=result).exec()

    def cancel_run(self):
        if self.worker: self.worker.cancel.set(); self.cancel.setEnabled(False); self.statusBar().showMessage('หยุดเริ่มงานใหม่แล้ว ชีตที่กำลังทำจะทำจนเสร็จและเก็บผลไว้')

    def on_progress(self,job_id,status,message):
        self.project.job(job_id).status=status
        self.log.appendPlainText(f'{time.strftime("%H:%M:%S")} · {Path(self.project.job(job_id).source).name} · {status_text(status)} · {thai_message(message)}')
        self.refresh_tree(); self.statusBar().showMessage(thai_message(message))

    def on_complete(self,outcomes):
        self.project.apply_outcomes(outcomes)
        self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.show_results(); self.tabs.setCurrentIndex(1)
        rows=[(job,self.project.leftover_frames(job)) for job in self.project.jobs if job.id in outcomes]
        found=' · '.join(Path(job.source).name+' ดวง '+', '.join(f'{f:02d}' for f in frames) for job,frames in rows if frames)
        if found: self.log.appendPlainText('อาจมีสีพื้นชีตค้างอยู่ด้านใน ให้ดูก่อนอนุมัติ: '+found)
        self.statusBar().showMessage(('อาจมีสีพื้นชีตค้าง ให้ดูก่อนอนุมัติ: '+found) if found else
                                     'ประมวลผลเสร็จแล้ว ตรวจผลลัพธ์ แล้วบันทึกโปรเจกต์')

    def batch_failed(self,message):
        for job in self.project.jobs:
            if job.status in ('RUNNING','QUEUED'): job.status='FAILED'; job.error=message
        self.refresh_tree(); self.mark_dirty()
        QMessageBox.warning(self,'ประมวลผลล้มเหลว',thai_message(message))

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():
            self.statusBar().showMessage('ยกเลิกหรือรอให้การประมวลผลเสร็จก่อนปิดโปรแกรม'); event.ignore(); return
        if not self.may_discard(): event.ignore(); return
        self.settings.setValue('splitter',self.splitter.saveState()); self.settings.setValue('geometry',self.saveGeometry())
        self.recovery_timer.stop()
        if self.recovery: self.recovery.close()
        event.accept()
