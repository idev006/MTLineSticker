"""Native adapters for sheet preflight and explicitly scoped color cleanup."""
from copy import deepcopy
import cv2
import numpy as np
from PySide6.QtCore import Qt, Signal, QTimer, QRectF, QLocale
from PySide6.QtGui import QPen, QColor, QPainterPath
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QSpinBox,QComboBox,QCheckBox,QMessageBox)
from .inspection_ui import InspectionView
from .guidance_ui import pixmap
from .proof_colors import PROOF_COLORS
from .sheet_preflight import inspect_sheet
from .unframed_detection import analysis_status as unframed_analysis_status
from .scoped_cleanup import deletion_mask
from .thai_ui import UNFRAMED_STATUS_TEXT, thai_message, wrapped_label
from .window_fit import fit_to_screen


def rgba(image):
    return cv2.cvtColor(image,cv2.COLOR_BGRA2RGBA if image.shape[2]==4 else cv2.COLOR_BGR2RGBA)


class SheetView(InspectionView):
    selected=Signal(int)

    def mouseDoubleClickEvent(self,event):
        point=self.mapToScene(event.position().toPoint())
        for item in self.frames:
            if QRectF(*item['frame']).contains(point):
                self.selected.emit(item['number']); event.accept(); return
        super().mouseDoubleClickEvent(event)

    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        if not getattr(self,'show_masks',True): return
        painter.save(); painter.setPen(QPen(QColor('#00BDEB'),1)); painter.setBrush(QColor(0,189,235,72))
        for frame in getattr(self,'frames',[]):
            mask=frame.get('mask')
            if mask is None: continue
            x,y,_,_=frame['frame']
            contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                if len(contour)<3: continue
                path=QPainterPath(); first=contour[0,0]
                path.moveTo(x+float(first[0]),y+float(first[1]))
                for point in contour[1:,0]: path.lineTo(x+float(point[0]),y+float(point[1]))
                path.closeSubpath(); painter.drawPath(path)
        painter.restore()


class PreflightDialog(QDialog):
    def __init__(self,project,job_id,parent=None):
        super().__init__(parent)
        self.setWindowTitle('ตรวจชีตก่อนประมวลผล'); fit_to_screen(self,1050,800)
        self.selected_frame=None; self.switch_to_unframed=False
        image,self.report=inspect_sheet(project,job_id,suggest_mode=True)
        layout=QVBoxLayout(self); row=QHBoxLayout(); layout.addLayout(row)
        row.addWidget(QLabel('จำนวนสติกเกอร์ที่คาดไว้ (0 = ไม่ระบุ)'))
        self.expected=QSpinBox(); self.expected.setRange(0,999); self.expected.setValue(project.job(job_id).expected_count)
        self.expected.setLocale(QLocale.c())
        row.addWidget(self.expected)
        self.note=QLabel(); self.note.setWordWrap(True); layout.addWidget(self.note)
        self.expected.valueChanged.connect(self.update_note)
        self.view=SheetView(pixmap(rgba(image))); self.view.frames=self.report['frames']
        self.view.show_masks=self.report.get('analysis_mode')=='unframed'
        layout.addWidget(self.view,1)
        from .crop_risk_ui import add_risk_overlay
        self.risk_overlays=[]
        if self.view.show_masks:
            self.mask_toggle=QCheckBox('แสดงพื้นที่สติกเกอร์ที่คาดว่าจะตัด (สีฟ้า)'); self.mask_toggle.setChecked(True)
            self.mask_toggle.toggled.connect(self.set_masks_visible); layout.addWidget(self.mask_toggle)
        for frame in self.report['frames']:
            if self.report.get('analysis_mode')=='unframed':
                pen=QPen(QColor('#FFAA00'),1); pen.setCosmetic(True); pen.setStyle(Qt.DashLine)
                self.view.scene().addRect(QRectF(*frame['frame']),pen)
            else:
                pen=QPen(QColor('#CC00FF') if frame.get('inferred') else QColor('#FFAA00'),2); pen.setCosmetic(True)
                if frame.get('inferred'): pen.setStyle(Qt.DashLine)
                self.view.scene().addRect(QRectF(*frame['frame']),pen)
                if frame['crop']:
                    pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True)
                    self.view.scene().addRect(QRectF(*frame['crop']),pen)
                self.risk_overlays.append(add_risk_overlay(self.view,frame.get('crop_risk')))
            label=self.view.scene().addSimpleText(str(frame['number']))
            label.setBrush(QColor('black')); label.setPos(frame['frame'][0]+4,frame['frame'][1]+4)
            font=label.font(); font.setPixelSize(max(16,round(image.shape[1]/65))); font.setBold(True); label.setFont(font)
        if self.report.get('analysis_mode')=='unframed':
            layout.addWidget(wrapped_label('พื้นสีฟ้า: รูปทรงที่คาดว่าจะตัด · เส้นประสีส้ม: ขอบเขตแต่ละดวง · ดับเบิลคลิกเพื่อดูตัวอย่างการตัดดวงนั้น ตอนประมวลผลโปรแกรมจะวิเคราะห์ใหม่อีกครั้ง ให้ตรวจทุกดวงหลังประมวลผล เพราะตัวอย่างนี้ไม่ใช่การอนุมัติ\nCtrl+ล้อเมาส์: ซูม · ลาก: เลื่อนภาพ'))
        else:
            risk_toggle=QCheckBox('แสดงจุดเสี่ยงที่ขอบครอปทึบ (สีบานเย็น อาจเกิดจากหมึกกรอบได้)'); risk_toggle.setChecked(True)
            risk_toggle.toggled.connect(lambda checked:[item.setVisible(checked) for item in self.risk_overlays]); layout.addWidget(risk_toggle)
            layout.addWidget(wrapped_label('สีส้ม: กรอบที่ตรวจพบ · เส้นประสีม่วง: กรอบที่สร้างจากตำแหน่งข้างเคียง ควรตรวจ · สีฟ้า: แนวครอปจริง · ดับเบิลคลิกกรอบเพื่อดูตัวอย่าง\nCtrl+ล้อเมาส์: ซูม · ลาก: เลื่อนภาพ การตรวจรูปทรงไม่รับรองว่าตัวงานครบ'))
        if self.report.get('unframed_suggestion'):
            switch=QPushButton(f"เปลี่ยนชีตนี้เป็นแบบไม่มีกรอบ (พบ {self.report['unframed_suggestion']['count']} ดวง) แล้วตรวจใหม่")
            switch.setAccessibleName('เปลี่ยนชีตนี้เป็นแบบไม่มีกรอบ')
            switch.clicked.connect(self.choose_unframed); layout.addWidget(switch)
        close=QPushButton('บันทึกจำนวนที่คาดไว้ / ปิด'); close.clicked.connect(self.accept); layout.addWidget(close)
        cancel=QPushButton('ยกเลิก'); cancel.clicked.connect(self.reject); row.addWidget(cancel)
        self.view.selected.connect(self.choose); self.update_note()
        QTimer.singleShot(0,self.view.fit_image)

    def update_note(self):
        count=self.report['count']; expected=self.expected.value()
        messages=[f'ตรวจพบ: {count}']
        if expected and expected!=count: messages.append(f'คาดไว้ {expected} ดวง แต่ตรวจพบ {count} ดวง: ประมวลผลชีตนี้ไม่ได้จนกว่าจะตรงกัน')
        messages.extend(thai_message(e) for e in self.report['errors'] if not e.startswith('Expected '))
        if self.report.get('analysis_mode')=='unframed':
            analysis=self.report.get('analysis',{})
            status=unframed_analysis_status(analysis,expected)
            messages.append(f"สถานะแบบไม่มีกรอบ: {UNFRAMED_STATUS_TEXT.get(status,status)} · จำนวนบริเวณ: {count} · พิกเซลที่ไม่แน่ใจ: {analysis.get('ambiguous_background_pixels',0)}")
            if analysis.get('overlap'): messages.append('ขอบเขตของบางดวงซ้อนกัน ประมวลผลไม่ได้จนกว่าการวิเคราะห์จะปลอดภัย')
            elif status=='uncertain_background': messages.append('ขอบชีตมีสีไม่สม่ำเสมอพอ ประมวลผลชีตนี้ไม่ได้')
            messages.append('พื้นที่สีฟ้าเป็นเพียงข้อเสนอจากการวิเคราะห์ ไม่ใช่การอนุมัติคุณภาพ ให้ตรวจทุกดวงหลังประมวลผล')
        messages.extend(thai_message(w) for w in self.report['warnings'])
        suggestion=self.report.get('unframed_suggestion')
        if suggestion:
            if suggestion.get('certain',True):
                messages.append(f"โหมดมีกรอบพบ {suggestion['grid_count']} กรอบ แต่โหมดไม่มีกรอบพบ {suggestion['count']} ดวง "
                                'ชีตนี้อาจไม่มีกรอบพิมพ์ ควรเปลี่ยนวิธีแยกชีตเป็นแบบไม่มีกรอบ')
            else:
                messages.append(f"โหมดไม่มีกรอบก็แยกได้ {suggestion['count']} ดวงเท่ากัน ดูภาพด้านล่าง: ถ้าแต่ละดวงไม่มีเส้นกรอบพิมพ์ล้อมรอบ "
                                '(มีแค่ขอบขาวบนพื้นสี) ให้กดเปลี่ยนเป็นแบบไม่มีกรอบ ถ้าใช้โหมดมีกรอบกับชีตแบบนี้ ผลจะเป็นสี่เหลี่ยมที่ยังมีสีพื้นชีตอยู่')
        self.note.setText('\n'.join(messages))

    def choose_unframed(self):
        self.switch_to_unframed=True; self.accept()

    def set_masks_visible(self,visible):
        self.view.show_masks=visible; self.view.viewport().update()

    def choose(self,number):
        self.selected_frame=number; self.accept()


class CleanupView(InspectionView):
    sampled=Signal(object)
    polygonReady=Signal(object)

    def __init__(self,picture):
        super().__init__(picture); self.mode='Polygon'; self.points=[]; self.allowed=[]
        self.setDragMode(InspectionView.NoDrag)

    def mousePressEvent(self,event):
        if self.mode=='Pan' or event.button()!=Qt.LeftButton: return super().mousePressEvent(event)
        p=self.mapToScene(event.position().toPoint()); x,y=int(p.x()),int(p.y())
        if not (0<=x<self.picture.width() and 0<=y<self.picture.height()): return
        if self.mode=='Pick frame color': self.sampled.emit((x,y))
        else: self.points.append([x,y]); self.viewport().update()
        event.accept()

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key_Return,Qt.Key_Enter) and self.points:
            if len(self.points)>=3: self.polygonReady.emit(deepcopy(self.points)); self.points=[]
            self.viewport().update(); event.accept(); return
        if event.key()==Qt.Key_Escape and self.points:
            self.points=[]; self.viewport().update(); event.accept(); return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self,event):
        if self.mode=='Polygon' and len(self.points)>=3:
            self.polygonReady.emit(deepcopy(self.points)); self.points=[]; self.viewport().update(); event.accept()
        else: super().mouseDoubleClickEvent(event)

    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        for polygon in self.allowed:
            path=QPainterPath(); path.moveTo(*polygon[0])
            for point in polygon[1:]: path.lineTo(*point)
            path.closeSubpath()
            pen=QPen(QColor('#00FFFF'),1); pen.setCosmetic(True); painter.setPen(pen); painter.drawPath(path)
        if self.points:
            path=QPainterPath(); path.moveTo(*self.points[0])
            for point in self.points[1:]: path.lineTo(*point)
            pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True); painter.setPen(pen); painter.drawPath(path)


class CleanupDialog(QDialog):
    def __init__(self,project,job_id,frame,parent=None):
        super().__init__(parent); self.setWindowTitle(f'ลบสีกรอบเฉพาะพื้นที่ — สติกเกอร์ {frame}'); fit_to_screen(self,1000,760)
        from .background import resolve_guidance
        image,report=inspect_sheet(project,job_id)
        if not 1<=frame<=report['count']: raise ValueError('เลือกหมายเลขสติกเกอร์ที่ตรวจพบ')
        bounds=report['frames'][frame-1]['crop']
        if bounds is None: raise ValueError('แก้ขอบเขตครอปก่อนวาดพื้นที่ลบ')
        x,y,w,h=bounds; self.crop=image[y:y+h,x:x+w].copy()
        job=project.job(job_id); config=project.effective(job,frame)
        self.protected=resolve_guidance(config.background_guidance,job.source_hash,frame,list(bounds))[2]
        self.other=[deepcopy(r) for r in config.scoped_cleanup if r['frame']!=frame]
        self.rules=[deepcopy(r) for r in config.scoped_cleanup if r['frame']==frame]
        self.base={'source':job.source_hash,'frame':frame,'crop':list(bounds),'color':[0,255,0],'tolerance':25,'polygons':[]}
        self.color=None; self.polygons=[]; self.result_rules=None
        layout=QVBoxLayout(self)
        note=QLabel('ดูดสีกรอบหรือเศษกรอบที่มองเห็น วาดรูปหลายเหลี่ยมกำหนดพื้นที่ที่อนุญาตให้ลบ แล้วตรวจตัวอย่างส่วนที่จะลบ (สีแดง)\nพื้นที่นี้จำกัดเฉพาะการลบสีครั้งนี้ การประมวลผลอื่นที่ตั้งไว้ยังทำงานตามปกติ'); note.setWordWrap(True); layout.addWidget(note)
        row=QHBoxLayout(); layout.addLayout(row)
        self.mode=QComboBox()
        for label,value in (('ดูดสีกรอบ','Pick frame color'),('วาดพื้นที่หลายเหลี่ยม','Polygon'),('เลื่อนภาพ','Pan')): self.mode.addItem(label,value)
        row.addWidget(self.mode)
        self.swatch=QLabel('ยังไม่ได้ดูดสี'); row.addWidget(self.swatch)
        row.addWidget(QLabel('ค่าความต่างสี (RGB)')); self.tolerance=QSpinBox(); self.tolerance.setRange(0,255); self.tolerance.setValue(25); row.addWidget(self.tolerance)
        self.tolerance.setLocale(QLocale.c())
        self.preview=QCheckBox('แสดงส่วนที่จะลบเป็นโปร่งใส'); row.addWidget(self.preview)
        self.view=CleanupView(pixmap(rgba(self.crop))); layout.addWidget(self.view,1)
        self.status=QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        row=QHBoxLayout(); layout.addLayout(row)
        for title,callback in [('เลิกทำรูปหลายเหลี่ยม',self.undo_polygon),('เพิ่มกฎสี',self.add_rule),('ล้างกฎทั้งหมดของสติกเกอร์นี้',self.clear_rules),('พอดีจอ',self.view.fit_image),('บันทึกกฎ',self.save_rules),('ยกเลิก',self.reject)]:
            button=QPushButton(title); button.clicked.connect(callback); row.addWidget(button)
        colors=QComboBox(); colors.addItems(PROOF_COLORS); colors.currentTextChanged.connect(self.set_background); layout.addWidget(colors)
        layout.addWidget(wrapped_label('หลายเหลี่ยม: คลิกทีละจุด กด Enter หรือดับเบิลคลิกเพื่อจบ Esc เพื่อทิ้งเส้นที่ยังไม่เสร็จ ถ้าไม่วาดพื้นที่ จะไม่มีการลบทั้งภาพ'))
        self.mode.currentIndexChanged.connect(lambda _:self.set_mode(self.mode.currentData())); self.set_mode(self.mode.currentData())
        self.view.sampled.connect(self.sample); self.view.polygonReady.connect(self.add_polygon)
        self.tolerance.valueChanged.connect(self.refresh); self.preview.toggled.connect(self.refresh)
        self.refresh(); QTimer.singleShot(0,self.view.fit_image)

    def set_background(self,name):
        self.view.background=PROOF_COLORS[name]; self.view.viewport().update()

    def set_mode(self,name):
        self.view.mode=name; self.view.points=[]
        self.view.setDragMode(InspectionView.ScrollHandDrag if name=='Pan' else InspectionView.NoDrag)

    def sample(self,point):
        x,y=point
        if self.crop.shape[2]==4 and self.crop[y,x,3]==0: return
        self.color=[int(v) for v in self.crop[y,x,:3][::-1]]
        self.swatch.setText('#'+''.join(f'{v:02X}' for v in self.color))
        self.mode.setCurrentIndex(self.mode.findData('Polygon')); self.refresh()

    def add_polygon(self,points):
        self.polygons.append(points); self.refresh()

    def undo_polygon(self):
        if self.polygons: self.polygons.pop()
        self.refresh()

    def current_rules(self):
        rules=deepcopy(self.rules)
        if self.color is not None:
            rules.append(self.base|{'color':self.color,'tolerance':self.tolerance.value(),'polygons':deepcopy(self.polygons)})
        return rules

    def add_rule(self):
        if self.color is None or not self.polygons: return
        self.rules=self.current_rules(); self.polygons=[]; self.color=None; self.swatch.setText('ดูดสีถัดไป'); self.mode.setCurrentIndex(self.mode.findData('Pick frame color')); self.refresh()

    def clear_rules(self):
        self.rules=[]; self.polygons=[]; self.color=None; self.view.points=[]; self.swatch.setText('ยังไม่ได้ดูดสี'); self.refresh()

    def refresh(self,*args):
        picture=rgba(self.crop)
        self.view.allowed=[p for r in self.current_rules() for p in r['polygons']]
        try:
            mask=deletion_mask(self.crop,self.current_rules(),self.base['source'],self.base['frame'],self.base['crop'],self.protected)
            if self.preview.isChecked(): picture[mask,3]=0
            else: picture[mask,:3]=[255,40,40]; picture[mask,3]=255
            self.status.setText(f'พิกเซลที่จะลบ {int(mask.sum())} · กฎที่บันทึก {len(self.rules)} + รูปหลายเหลี่ยมปัจจุบัน {len(self.polygons)} · ยังคงการป้องกันตัวงานไว้')
        except ValueError as exc: self.status.setText(str(exc))
        self.view.image_item.setPixmap(pixmap(picture))
        self.view.viewport().update()

    def save_rules(self):
        if self.view.points:
            QMessageBox.warning(self,'รูปหลายเหลี่ยมยังไม่เสร็จ','กด Enter เพื่อจบ หรือ Esc เพื่อทิ้ง ก่อนบันทึก'); return
        try:
            rules=self.current_rules()
            deletion_mask(self.crop,rules,self.base['source'],self.base['frame'],self.base['crop'],self.protected)
        except ValueError as exc:
            QMessageBox.warning(self,'กฎการลบสี',thai_message(str(exc))); return
        self.result_rules=self.other+rules; self.accept()
