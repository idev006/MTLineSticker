"""Native pixel editor; mask operations and persistence live in MaskSession."""
import copy

from PySide6.QtCore import Qt, QTimer, Signal, QRectF
from PySide6.QtGui import QShortcut, QKeySequence, QColor, QPen, QPainterPath
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QMessageBox, QRadioButton, QButtonGroup, QColorDialog, QCheckBox, QWidget, QGridLayout)
from .mask_editor import MaskSession
from .inspection_ui import InspectionView
from .guidance_ui import pixmap
from .proof_colors import PROOF_COLORS
from .numeric_ui import NumericControl


class MaskView(InspectionView):
    touched=Signal()
    paintSampled=Signal(object)

    def __init__(self,session):
        super().__init__(pixmap(session.rgba())); self.session=session
        self.tool='Select area'; self.radius=3; self.tolerance=25; self.last=None
        self.seed=None; self.feedback='Click a visible sticker pixel to select its connected color area.'
        self.scope='connected'
        self.paint_color=[255,255,255]; self.diameter=12; self.opacity=100; self.hardness=80; self.lock_alpha=True
        self.pen_nodes=[]; self.pen_dragging=False
        self.handle_mode='Independent'; self.pen_alt=False; self.pen_press_point=None
        self.pen_mode='Bezier'; self.pen_target=None; self.pen_selected=None
        self.pen_undo=[]; self.pen_redo=[]
        self.path_points=[]; self.selection_mode='replace'; self.show_selection=True
        self.stroke=None; self.hover=None; self.setMouseTracking(True)
        self.selection_outline=QPainterPath(); self.outline_mask=None; self.ant_phase=0
        self.selection_visible=False; self.animate_selection=True
        self.ant_timer=QTimer(self); self.ant_timer.setInterval(120); self.ant_timer.timeout.connect(self.advance_ants)
        self.setDragMode(InspectionView.NoDrag)
        self.viewport().setCursor(Qt.CrossCursor)

    def point(self,event):
        p=self.image_item.mapFromScene(self.mapToScene(event.position().toPoint()))
        return int(p.x()//1),int(p.y()//1)

    def mousePressEvent(self,event):
        if self.tool=='Pan' or event.button()!=Qt.LeftButton: return super().mousePressEvent(event)
        self.setFocus()
        point=self.point(event)
        if self.tool=='Pen':
            self.pen_alt=bool(event.modifiers() & Qt.AltModifier); self.pen_press_point=point
            hit=self.pen_hit(point)
            if hit is not None and hit==(0,0) and len(self.pen_nodes)>=3 and event.modifiers() & Qt.ControlModifier:
                self.finish_path(); event.accept(); return
            self.pen_checkpoint()
            if hit is not None:
                self.pen_selected=hit[0]; self.pen_target=hit
                if event.modifiers() & Qt.AltModifier and hit[1]==0:
                    anchor=self.pen_nodes[hit[0]][0]
                    self.pen_nodes[hit[0]]=[anchor,anchor,anchor]; self.pen_target=(hit[0],4)
            elif len(self.pen_nodes)<1024:
                self.pen_nodes.append([point,point,point]); self.pen_selected=len(self.pen_nodes)-1
                self.pen_target=(self.pen_selected,3)
            else:
                self.feedback='Maximum 1024 anchors reached.'; self.touched.emit(); event.accept(); return
            self.pen_dragging=True
            self.viewport().update(); event.accept(); return
        if self.tool in ('Lasso','Polygon'):
            if self.tool=='Lasso': self.path_points=[point]; self.last=point
            else: self.path_points.append(point)
            self.viewport().update(); event.accept(); return
        if self.tool=='Select area':
            self.seed=point; self.select_seed()
        elif self.tool=='Pick paint color':
            x,y=point; h,w=self.session.alpha.shape
            if 0<=x<w and 0<=y<h and self.session.alpha[y,x]>0:
                self.paintSampled.emit([int(v) for v in self.session.rgb[y,x]])
        elif self.tool in ('Paint','Erase','Restore'):
            from .paint import PaintStroke
            self.seed=None; self.last=point
            self.stroke=PaintStroke(self.session,self.paint_color,self.diameter,self.opacity,self.hardness,self.lock_alpha,mode={'Paint':'paint','Erase':'erase','Restore':'restore'}[self.tool])
            self.stroke.segment(point,point)
        else:
            self.seed=None
            self.session.checkpoint(); self.last=point
            self.session.brush(point,point,self.radius,self.tool=='Restore')
        self.touched.emit(); event.accept()

    def select_seed(self):
        if self.seed is None: return
        x,y=self.seed; self.session.select(x,y,self.tolerance,self.scope)
        h,w=self.session.alpha.shape
        if not (0<=x<w and 0<=y<h):
            self.feedback=f'Click ({x}, {y}) is outside the image. Click inside the sticker.'
        elif self.session.alpha[y,x]==0:
            self.feedback=f'Click ({x}, {y}) is transparent. The proof background is not editable image color.'
        else:
            rgb=self.session.rgb[y,x]; color='#'+''.join(f'{int(v):02X}' for v in rgb)
            self.feedback=f'Source {color} at ({x}, {y}) · alpha {int(self.session.alpha[y,x])}/255. Inspect the preview before applying.'

    def set_tolerance(self,value):
        self.tolerance=value
        if self.tool=='Select area' and self.seed is not None:
            self.select_seed(); self.touched.emit()

    def mouseMoveEvent(self,event):
        self.hover=self.point(event); self.viewport().update()
        if self.tool=='Pen' and self.pen_dragging:
            self.pen_alt=self.pen_alt or bool(event.modifiers() & Qt.AltModifier)
            self.update_pen_handle(self.hover); event.accept(); return
        if self.tool=='Lasso' and self.last is not None:
            self.path_points.append(self.hover); event.accept(); return
        if self.last is not None:
            point=self.point(event)
            if self.stroke is not None: self.stroke.segment(self.last,point)
            else: self.session.brush(self.last,point,self.radius,self.tool=='Restore')
            self.last=point; self.touched.emit(); event.accept()
        else: super().mouseMoveEvent(event)

    def pen_checkpoint(self):
        self.pen_undo.append(copy.deepcopy(self.pen_nodes)); self.pen_undo=self.pen_undo[-50:]
        self.pen_redo=[]

    def pen_hit(self,point):
        radius=7/max(self.transform().m11(),0.01)
        for part in (0,1,2):
            for i,node in enumerate(self.pen_nodes):
                x,y=node[part]
                if (point[0]-x)**2+(point[1]-y)**2<=radius**2: return i,part
        return None

    def draft_history(self,redo=False):
        source=self.pen_redo if redo else self.pen_undo
        target=self.pen_undo if redo else self.pen_redo
        if source:
            target.append(copy.deepcopy(self.pen_nodes)); self.pen_nodes=source.pop()
            self.pen_dragging=False; self.pen_selected=None; self.pen_target=None
            self.viewport().update()

    def update_pen_handle(self,point):
        if self.pen_target is None: return
        index,part=self.pen_target; node=self.pen_nodes[index]; anchor=node[0]
        if part==0:
            dx,dy=point[0]-anchor[0],point[1]-anchor[1]
            self.pen_nodes[index]=[(x+dx,y+dy) for x,y in node]
        elif part in (3,4):
            if self.pen_mode=='Bezier' or part==4:
                node[1]=(2*anchor[0]-point[0],2*anchor[1]-point[1]); node[2]=point
        else:
            from .pen_selection import move_handle
            self.pen_nodes[index]=move_handle(node,part,point,'Independent' if self.pen_alt else self.handle_mode)
        self.viewport().update()

    def mouseReleaseEvent(self,event):
        if self.tool=='Pen' and self.pen_dragging and event.button()==Qt.LeftButton:
            point=self.point(event)
            self.pen_alt=self.pen_alt or bool(event.modifiers() & Qt.AltModifier)
            if (self.pen_alt and self.pen_target and self.pen_target[1] in (1,2)
                    and self.pen_press_point is not None
                    and sum((a-b)**2 for a,b in zip(point,self.pen_press_point)) <= (3/max(self.transform().m11(),.01))**2):
                index,part=self.pen_target; self.pen_nodes[index][part]=self.pen_nodes[index][0]
            else: self.update_pen_handle(point)
            self.pen_dragging=False; self.touched.emit()
            event.accept(); return
        if self.tool=='Lasso' and self.last is not None:
            self.path_points.append(self.point(event)); self.last=None; self.finish_path(); event.accept(); return
        if self.last is not None:
            if self.stroke is not None: self.stroke.segment(self.last,self.point(event)); self.touched.emit()
            self.last=None; self.stroke=None; event.accept()
        else: super().mouseReleaseEvent(event)

    def finish_path(self):
        if self.tool=='Pen':
            try:
                self.session.pen_selection(self.pen_nodes,self.selection_mode)
            except ValueError as exc:
                self.feedback=str(exc); self.touched.emit(); return
            self.cancel_path(); self.seed=None
            self.feedback='Pen selection ready. Invert to edit outside the enclosed artwork.'
            self.touched.emit(); return
        points=self.path_points; self.path_points=[]; self.last=None
        try:
            self.session.polygon_selection(points,self.selection_mode)
            self.seed=None; self.feedback='Selection ready. Paint or erase inside the selected area.'
        except ValueError as exc: self.feedback=str(exc)
        self.touched.emit(); self.viewport().update()

    def cancel_path(self):
        self.pen_nodes=[]; self.pen_dragging=False
        self.pen_target=None; self.pen_selected=None; self.pen_undo=[]; self.pen_redo=[]
        self.path_points=[]; self.last=None; self.viewport().update(); self.touched.emit()

    def mouseDoubleClickEvent(self,event):
        if self.tool=='Polygon' and event.button()==Qt.LeftButton:
            self.path_points.append(self.point(event)); self.finish_path(); event.accept()
        else: super().mouseDoubleClickEvent(event)

    def keyPressEvent(self,event):
        if self.pen_nodes:
            if event.key() in (Qt.Key_Return,Qt.Key_Enter):
                self.finish_path(); event.accept(); return
            if event.key()==Qt.Key_Escape:
                self.cancel_path(); event.accept(); return
            if event.key() in (Qt.Key_Backspace,Qt.Key_Delete):
                self.pen_checkpoint()
                index=self.pen_selected if event.key()==Qt.Key_Delete and self.pen_selected is not None else len(self.pen_nodes)-1
                self.pen_nodes.pop(index); self.pen_selected=None; self.pen_target=None; self.pen_dragging=False
                self.viewport().update(); self.touched.emit(); event.accept(); return
        if self.path_points and event.key() in (Qt.Key_Return,Qt.Key_Enter):
            self.finish_path(); event.accept(); return
        if self.path_points and event.key()==Qt.Key_Escape:
            self.cancel_path(); event.accept(); return
        super().keyPressEvent(event)

    def set_selection_outline(self,mask,visible,animate):
        import numpy as np
        from .selection_outline import boundary_segments
        if self.outline_mask is None or not np.array_equal(self.outline_mask,mask):
            self.outline_mask=mask.copy(); self.selection_outline=QPainterPath()
            for x1,y1,x2,y2 in boundary_segments(mask):
                self.selection_outline.moveTo(x1,y1); self.selection_outline.lineTo(x2,y2)
        self.selection_visible=visible; self.animate_selection=animate
        self.update_ant_timer(); self.viewport().update()

    def update_ant_timer(self):
        if self.isVisible() and self.selection_visible and self.animate_selection and not self.selection_outline.isEmpty():
            if not self.ant_timer.isActive(): self.ant_timer.start()
        else: self.ant_timer.stop()

    def advance_ants(self):
        self.ant_phase=(self.ant_phase+1)%8; self.viewport().update()

    def showEvent(self,event):
        super().showEvent(event); self.update_ant_timer()

    def hideEvent(self,event):
        self.ant_timer.stop(); super().hideEvent(event)

    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        if self.selection_visible and not self.selection_outline.isEmpty():
            painter.save(); painter.setBrush(Qt.NoBrush)
            white=QPen(Qt.white,1); white.setCosmetic(True); painter.setPen(white); painter.drawPath(self.selection_outline)
            black=QPen(Qt.black,1); black.setCosmetic(True); black.setDashPattern([4,4]); black.setDashOffset(self.ant_phase)
            painter.setPen(black); painter.drawPath(self.selection_outline); painter.restore()
        if self.pen_nodes:
            path=QPainterPath(); path.moveTo(*self.pen_nodes[0][0])
            for previous,current in zip(self.pen_nodes,self.pen_nodes[1:]):
                path.cubicTo(*previous[2],*current[1],*current[0])
            if len(self.pen_nodes)>2:
                path.cubicTo(*self.pen_nodes[-1][2],*self.pen_nodes[0][1],*self.pen_nodes[0][0])
            pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True); painter.setPen(pen)
            painter.drawPath(path)
            radius=3/max(self.transform().m11(),0.01)
            for index,(anchor,incoming,outgoing) in enumerate(self.pen_nodes):
                pen=QPen(QColor("#FF9900" if index==self.pen_selected else "#00FFFF"),2)
                pen.setCosmetic(True); painter.setPen(pen)
                handles=QPainterPath(); handles.moveTo(*incoming); handles.lineTo(*outgoing)
                painter.drawPath(handles)
                for x,y in (anchor,incoming,outgoing):
                    painter.drawEllipse(QRectF(x-radius,y-radius,2*radius,2*radius))
        if self.path_points:
            path=QPainterPath(); path.moveTo(*self.path_points[0])
            for point in self.path_points[1:]: path.lineTo(*point)
            if self.hover is not None: path.lineTo(*self.hover)
            pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True); painter.setPen(pen); painter.drawPath(path)
        if self.tool in ('Paint','Erase','Restore') and self.hover is not None:
            x,y=self.hover; r=self.diameter/2
            for color,width in ((Qt.black,3),(Qt.white,1)):
                pen=QPen(color); pen.setWidth(width); pen.setCosmetic(True); painter.setPen(pen)
                painter.drawEllipse(QRectF(x-r,y-r,2*r,2*r))

    def leaveEvent(self,event):
        self.hover=None; self.viewport().update(); super().leaveEvent(event)


class MaskDialog(QDialog):
    def __init__(self,path,parent=None,position=None,total=None):
        super().__init__(parent); self.session=MaskSession(path); self.output=None
        self.navigation=0
        self.setWindowTitle('Edit sticker — '+self.session.path.name); self.resize(1050,850)
        layout=QVBoxLayout(self)
        if position is not None:
            nav=QHBoxLayout(); layout.addLayout(nav)
            previous=QPushButton('← Previous'); previous.setEnabled(position>1)
            previous.clicked.connect(lambda:self.navigate(-1)); nav.addWidget(previous)
            nav.addWidget(QLabel(f'Sticker {position} of {total}'))
            next_button=QPushButton('Next →'); next_button.setEnabled(position<total)
            next_button.clicked.connect(lambda:self.navigate(1)); nav.addWidget(next_button)
            save_next=QPushButton('Save & next'); save_next.setEnabled(position<total)
            save_next.clicked.connect(lambda:self.navigate(1,True)); nav.addWidget(save_next)
        layout.addWidget(QLabel('Repair: select area → paint / erase → inspect → save revision. Color replacement: pick source → preview → apply.'))
        self.operation_panel=QWidget(); row=QHBoxLayout(self.operation_panel); row.setContentsMargins(0,0,0,0); layout.addWidget(self.operation_panel)
        row.addWidget(QLabel('Operation'))
        self.operation=QComboBox(); self.operation.addItems(['Replace color','Remove background']); row.addWidget(self.operation)
        row.addWidget(QLabel('Match scope'))
        self.scope=QComboBox(); self.scope.addItem('Connected area at click','connected'); self.scope.addItem('All matching pixels in this sticker','all'); row.addWidget(self.scope)
        self.scope.setToolTip('All matching pixels may include clothing or text with the same color. Inspect preview first.')
        row=QGridLayout(); layout.addLayout(row)
        self.view=MaskView(self.session)
        self.tools=QButtonGroup(self); self.tool_buttons={}
        for index,name in enumerate(('Select area','Lasso','Polygon','Pen','Pan','Paint','Pick paint color','Erase','Restore')):
            option=QRadioButton({'Select area':'Pick source color','Erase':'Erase brush','Restore':'Restore brush'}.get(name,name)); self.tools.addButton(option); self.tool_buttons[name]=option; row.addWidget(option,index//4,index%4)
            option.toggled.connect(lambda checked,n=name:self.set_tool(n) if checked else None)
        self.pen_panel=QWidget(); pen_row=QHBoxLayout(self.pen_panel); pen_row.setContentsMargins(0,0,0,0)
        pen_row.addWidget(QLabel('New anchors'))
        self.pen_mode=QComboBox(); self.pen_mode.addItems(['Bezier','Polygon'])
        self.pen_mode.currentTextChanged.connect(lambda mode:setattr(self.view,'pen_mode',mode)); pen_row.addWidget(self.pen_mode)
        self.pen_commit=QPushButton('Make selection'); self.pen_commit.clicked.connect(self.view.finish_path); pen_row.addWidget(self.pen_commit)
        self.reedit_path=QPushButton('Edit saved path'); self.reedit_path.clicked.connect(self.load_pen_path); pen_row.addWidget(self.reedit_path)
        cancel_path=QPushButton('Cancel path'); cancel_path.clicked.connect(self.view.cancel_path); pen_row.addWidget(cancel_path)
        layout.addWidget(self.pen_panel); self.pen_panel.hide()
        self.handle_panel=QWidget(); handle_row=QHBoxLayout(self.handle_panel); handle_row.setContentsMargins(0,0,0,0)
        handle_row.addWidget(QLabel('Handle drag'))
        self.handle_mode=QComboBox(); self.handle_mode.addItems(['Independent','Aligned','Mirrored'])
        self.handle_mode.currentTextChanged.connect(lambda mode:setattr(self.view,'handle_mode',mode)); handle_row.addWidget(self.handle_mode)
        hint=QLabel('Alt-drag: one side · Alt-click handle: collapse one side · Alt-drag anchor: smooth'); hint.setWordWrap(True); handle_row.addWidget(hint,1)
        layout.addWidget(self.handle_panel); self.handle_panel.hide()
        self.tolerance_panel=QWidget(); row=QHBoxLayout(self.tolerance_panel); row.setContentsMargins(0,0,0,0); layout.addWidget(self.tolerance_panel); self.tool_controls={}
        for title,low,high,value,field in [('Tolerance',0,255,25,'tolerance')]:
            row.addWidget(QLabel(title)); spin=NumericControl(low,high,title); spin.setValue(value)
            if field=='tolerance': spin.valueChanged.connect(self.view.set_tolerance)
            else: spin.valueChanged.connect(lambda value:setattr(self.view,'radius',value))
            row.addWidget(spin)
            self.tool_controls[field]=spin
        self.tool_buttons['Select area'].setChecked(True)
        self.paint_panel=QWidget(); paint_layout=QVBoxLayout(self.paint_panel); paint_layout.setContentsMargins(0,0,0,0)
        paint_row=QHBoxLayout(); paint_layout.addLayout(paint_row)
        self.paint_button=QPushButton('Paint color: #FFFFFF'); self.paint_button.clicked.connect(self.choose_paint_color); paint_row.addWidget(self.paint_button)
        self.alpha_lock=QCheckBox('Lock transparency'); self.alpha_lock.setChecked(True)
        self.alpha_lock.toggled.connect(lambda value:setattr(self.view,'lock_alpha',value)); paint_row.addWidget(self.alpha_lock)
        self.paint_controls={}
        paint_values=QHBoxLayout(); paint_layout.addLayout(paint_values)
        for title,lo,hi,value,key in [('Size (diameter px)',1,100,12,'diameter'),('Opacity / strength %',0,100,100,'opacity'),('Hardness %',0,100,80,'hardness')]:
            row_p=QVBoxLayout(); paint_values.addLayout(row_p,1); row_p.addWidget(QLabel(title))
            control=NumericControl(lo,hi,title); control.setValue(value)
            control.valueChanged.connect(lambda value,k=key:setattr(self.view,k,value)); row_p.addWidget(control); self.paint_controls[key]=control
        layout.addWidget(self.paint_panel); self.paint_panel.hide()
        selection_row=QHBoxLayout(); layout.addLayout(selection_row)
        self.selection_mode=QComboBox()
        for name in ('replace','add','subtract','intersect'): self.selection_mode.addItem(name.title(),name)
        self.selection_mode.currentIndexChanged.connect(lambda _:setattr(self.view,'selection_mode',self.selection_mode.currentData()))
        selection_row.addWidget(QLabel('Shape selection')); selection_row.addWidget(self.selection_mode)
        selection_row.addWidget(QLabel('Feather inward (px)'))
        self.feather=NumericControl(0,30,'Selection feather'); self.feather.valueChanged.connect(self.change_feather)
        selection_row.addWidget(self.feather)
        invert=QPushButton('Invert'); invert.clicked.connect(lambda:self.action(self.session.invert_selection)); selection_row.addWidget(invert)
        self.show_selection=QCheckBox('Show selection'); self.show_selection.setChecked(True)
        self.show_selection.toggled.connect(self.refresh); selection_row.addWidget(self.show_selection)
        self.animate_selection=QCheckBox('Animate'); self.animate_selection.setChecked(True)
        self.animate_selection.toggled.connect(self.refresh); selection_row.addWidget(self.animate_selection)
        self.view.paintSampled.connect(self.set_paint_color)
        row=QHBoxLayout(); layout.addLayout(row)
        self.source_color=QLabel('Source: click a visible pixel in the image'); row.addWidget(self.source_color,1)
        clear=QPushButton('Clear selection'); clear.clicked.connect(self.clear_selection); row.addWidget(clear)
        self.color_action_panel=QWidget(); row=QHBoxLayout(self.color_action_panel); row.setContentsMargins(0,0,0,0); layout.addWidget(self.color_action_panel)
        self.target_color=[255,255,255]
        self.color_button=QPushButton('Target color: #FFFFFF'); self.color_button.clicked.connect(self.choose_color); row.addWidget(self.color_button)
        self.transparent_target=QLabel('Target: Transparent (alpha = 0)'); row.addWidget(self.transparent_target); self.transparent_target.hide()
        self.color_preview=QCheckBox('Preview result'); self.color_preview.toggled.connect(self.refresh); row.addWidget(self.color_preview)
        self.replace_button=QPushButton('Apply color'); self.replace_button.clicked.connect(lambda:self.action(lambda:self.session.replace_color(self.target_color))); row.addWidget(self.replace_button)
        self.apply_button=QPushButton('Apply transparency'); self.apply_button.clicked.connect(lambda:self.action(self.session.erase_selection)); row.addWidget(self.apply_button); self.apply_button.hide()
        row=QHBoxLayout(); layout.addLayout(row)
        for title,callback in [('Undo',lambda:self.history()),('Redo',lambda:self.history(True)),
                               ('Fit',self.view.fit_image),('100%',lambda:self.view.set_zoom(1))]:
            b=QPushButton(title); b.clicked.connect(callback); row.addWidget(b)
        colors=QComboBox(); colors.addItems(PROOF_COLORS); colors.currentTextChanged.connect(self.color); row.addWidget(colors)
        row.addStretch(); self.zoom=QLabel(); row.addWidget(self.zoom)
        self.view.zoomChanged.connect(lambda z:self.zoom.setText(f'{z*100:.0f}%'))
        layout.addWidget(self.view,1)
        self.note=QLabel(); layout.addWidget(self.note)
        self.click_note=QLabel(); self.click_note.setWordWrap(True); layout.addWidget(self.click_note)
        layout.addWidget(QLabel('Lasso: drag · Polygon: click, Enter/double-click to finish, Esc to cancel · Ctrl+wheel: zoom · Ctrl+Z/Y: undo/redo'))
        warning=QLabel('Restore brush restores transparency only; Undo restores color edits. Saving regenerates the paired Cut artwork and resets review. Reprocess from sheet does not replay manual edits.'); warning.setWordWrap(True); layout.addWidget(warning)
        row=QHBoxLayout(); layout.addLayout(row)
        self.save_button=QPushButton('Save new revision'); self.save_button.clicked.connect(self.save); row.addWidget(self.save_button)
        self.save_state_button=QPushButton('Save path / mask revision'); self.save_state_button.clicked.connect(lambda:self.save(include_draft=True)); row.addWidget(self.save_state_button)
        cancel=QPushButton('Cancel'); cancel.clicked.connect(self.reject); row.addWidget(cancel)
        self.view.touched.connect(self.refresh)
        QShortcut(QKeySequence('Ctrl+D'),self,activated=self.clear_selection)
        QShortcut(QKeySequence('Ctrl+Shift+I'),self,activated=lambda:self.action(self.session.invert_selection))
        QShortcut(QKeySequence('Ctrl+Z'),self,activated=lambda:self.history())
        QShortcut(QKeySequence('Ctrl+Y'),self,activated=lambda:self.history(True))
        self.operation.currentTextChanged.connect(self.change_operation)
        self.scope.currentIndexChanged.connect(self.change_scope)
        self.refresh(); QTimer.singleShot(0,self.view.fit_image)

    def load_pen_path(self):
        if not self.session.pen_nodes: return
        if self.view.pen_nodes and QMessageBox.question(self,'Replace draft?',
                'Replace the unfinished path with the stored path?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
        self.tool_buttons['Pen'].setChecked(True)
        self.view.pen_checkpoint(); self.view.pen_nodes=copy.deepcopy(self.session.pen_nodes)
        self.view.feedback='Stored path loaded for editing. Make selection applies current selection mode; pixels remain unchanged.'
        self.refresh(); self.view.viewport().update()

    def has_unsaved_edits(self):
        return self.session.dirty or self.session.state_dirty or bool(self.view.pen_nodes)

    def history(self,redo=False):
        if self.view.pen_nodes or self.view.pen_undo or self.view.pen_redo:
            self.view.draft_history(redo); self.refresh()
        else: self.action(self.session.redo if redo else self.session.undo)

    def action(self,callback):
        self.view.stroke=None; self.view.last=None; self.view.cancel_path()
        self.color_preview.setChecked(False)
        callback(); self.view.seed=None
        self.view.feedback='Action completed. Select another area or save the revision.'
        self.refresh()

    def set_tool(self,name):
        if name not in ('Pen','Pan') or self.view.tool not in ('Pen','Pan'): self.view.cancel_path()
        self.view.stroke=None; self.view.last=None
        self.view.tool=name
        if hasattr(self,'pen_panel'): self.pen_panel.setVisible(name=='Pen')
        if hasattr(self,'handle_panel'): self.handle_panel.setVisible(name=='Pen')
        self.view.setDragMode(InspectionView.ScrollHandDrag if name=='Pan' else InspectionView.NoDrag)
        self.view.viewport().setCursor(Qt.OpenHandCursor if name=='Pan' else Qt.CrossCursor)
        self.tool_controls['tolerance'].setEnabled(name=='Select area')

        if hasattr(self,'paint_panel'):
            brush=name in ('Paint','Pick paint color','Erase','Restore')
            self.operation_panel.setVisible(not brush); self.color_action_panel.setVisible(not brush)
            self.tolerance_panel.setVisible(name=='Select area'); self.source_color.setVisible(not brush)
            self.paint_button.setVisible(name in ('Paint','Pick paint color')); self.alpha_lock.setVisible(name=='Paint')
            self.paint_panel.setVisible(name in ('Paint','Pick paint color','Erase','Restore'))
            self.paint_button.setEnabled(name in ('Paint','Pick paint color')); self.alpha_lock.setEnabled(name=='Paint')
            if name in ('Paint','Pick paint color','Erase','Restore','Lasso','Polygon','Pen'): self.color_preview.setChecked(False)
            self.view.feedback={
                'Paint':'Drag to paint. The active selection limits the stroke; disable Lock transparency to paint empty pixels.',
                'Erase':'Drag to reduce alpha. Strength controls how much is erased; low Hardness gives a soft edge.',
                'Restore':'Drag to restore original alpha within the selection. Original RGB is not restored.',
                'Pen':'Polygon: click corners. Bezier: drag curves. Drag old anchors/handles to edit; Alt-click anchor: corner. Enter or Ctrl-click first point: select. Delete: selected point; Backspace: last. Ctrl+Z/Y: draft history; Esc: cancel.',
                'Lasso':'Drag an outline and release to close it. Choose Add or Subtract to refine the selection.',
                'Polygon':'Click vertices. Enter or double-click closes the selection; Escape cancels the unfinished path.',
                'Pick paint color':'Click a visible image pixel to sample paint color. The proof background cannot be sampled.'
            }.get(name,self.view.feedback)
            self.refresh()
        self.view.viewport().update()

    def set_paint_color(self,color):
        self.view.paint_color=color
        self.paint_button.setText('Paint color: '+QColor(*color).name().upper())
        self.tool_buttons['Paint'].setChecked(True)

    def choose_paint_color(self):
        color=QColorDialog.getColor(QColor(*self.view.paint_color),self,'Paint color')
        if color.isValid(): self.set_paint_color([color.red(),color.green(),color.blue()])

    def change_feather(self,value):
        self.session.set_feather(value); self.refresh()

    def clear_selection(self):
        self.view.cancel_path()
        self.session.clear_selection(); self.view.seed=None
        self.view.feedback='Selection cleared. Click a visible sticker pixel.'; self.refresh()

    def change_operation(self,name):
        remove=name=='Remove background'
        self.color_button.setVisible(not remove); self.replace_button.setVisible(not remove)
        self.transparent_target.setVisible(remove); self.apply_button.setVisible(remove)
        self.tool_buttons['Select area'].setChecked(True)
        self.clear_selection()

    def change_scope(self):
        self.view.scope=self.scope.currentData()
        self.view.select_seed(); self.refresh()

    def color(self,name): self.view.background=PROOF_COLORS[name]; self.view.viewport().update()

    def choose_color(self):
        color=QColorDialog.getColor(QColor(*self.target_color),self,'Replacement color')
        if color.isValid():
            self.target_color=[color.red(),color.green(),color.blue()]
            self.color_button.setText('Target color: '+color.name().upper())
            self.color_preview.setChecked(True); self.refresh()

    def refresh(self):
        import numpy as np
        rgba=self.session.rgba(); selection=self.session.selection
        self.feather.blockSignals(True); self.feather.setValue(self.session.feather); self.feather.blockSignals(False)
        weight=self.session.selection_weights() if selection.any() else np.zeros(selection.shape,np.float32)
        if self.color_preview.isChecked():
            if self.operation.currentText()=='Remove background': rgba[...,3]=np.rint(rgba[...,3]*(1-weight)).astype(np.uint8)
            else: rgba[...,:3]=np.rint(rgba[...,:3]*(1-weight[...,None])+np.asarray(self.target_color)*weight[...,None]).astype(np.uint8)
        self.view.set_selection_outline(selection,self.show_selection.isChecked() and not self.color_preview.isChecked(),self.animate_selection.isChecked())
        self.view.image_item.setPixmap(pixmap(rgba))
        self.apply_button.setEnabled(bool(selection.any()))
        self.replace_button.setEnabled(bool(selection.any()))
        self.reedit_path.setEnabled(bool(self.session.pen_nodes))
        self.save_state_button.setEnabled(self.has_unsaved_edits())
        self.save_button.setEnabled(self.session.dirty and not (self.color_preview.isChecked() and selection.any()))
        self.note.setText(f'{int(selection.sum())} pixels selected · '+('Restricted to selection · ' if self.session.selection_active or selection.any() else 'Whole image · ')+('Unsaved edits / selection / path' if self.has_unsaved_edits() else 'No changes'))
        self.click_note.setText(self.view.feedback)
        seed=self.view.seed
        if seed is not None and selection.any():
            x,y=seed; rgb=self.session.rgb[y,x]; code='#'+''.join(f'{int(v):02X}' for v in rgb)
            self.source_color.setText('Source color: '+code)
            ink='#000000' if int(rgb.sum())>380 else '#FFFFFF'
            self.source_color.setStyleSheet(f'background:{code};color:{ink};padding:6px;border:1px solid #808080;')
        else:
            self.source_color.setText('Source: click a visible pixel in the image'); self.source_color.setStyleSheet('')

    def save(self,checked=False,include_draft=False):
        if self.view.pen_nodes and not include_draft:
            QMessageBox.information(self,'Unfinished path','Make selection or Cancel path before saving.'); return
        if self.session.selection.any() and self.color_preview.isChecked():
            QMessageBox.information(self,'Pending selection','Apply or clear the selection before saving.'); return
        try:
            if include_draft and self.view.pen_nodes: self.session.remember_path(self.view.pen_nodes)
            self.output=self.session.save()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Cannot save',str(exc)); return
        self.accept()

    def navigate(self,direction,save_first=False):
        if self.has_unsaved_edits():
            choice=QMessageBox.Save if save_first else QMessageBox.question(self,'Unsaved edits',
                'Save edits before moving to another sticker?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel)
            if choice==QMessageBox.Cancel: return
            if choice==QMessageBox.Save:
                self.save(include_draft=True)
                if self.output is None: return
        self.navigation=direction; self.accept()

    def reject(self):
        if self.has_unsaved_edits() and QMessageBox.question(self,'Discard edits?','Close without saving pixel edits, selection and Pen path?',
            QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Discard: return
        super().reject()
