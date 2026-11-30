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
        super().__init__(parent); self.setWindowTitle(f'Sticker {frame:02d} — preview changes'); self.resize(1100,700)
        layout=QVBoxLayout(self); toolbar=QHBoxLayout(); layout.addLayout(toolbar)
        compare_toolbar=QHBoxLayout(); layout.addLayout(compare_toolbar)
        edge_toolbar=QHBoxLayout(); layout.addLayout(edge_toolbar)
        if decision:
            note=QLabel('Background: '+decision[1]); note.setWordWrap(True); layout.addWidget(note)
        if crop_preview is not None and crop_preview.get('haze_report'):
            report=crop_preview['haze_report']
            text=(f"Alpha haze: {report.get('status','unknown')} · "
                  f"Possible haze: {report.get('candidate_pixels',0)} px · "
                  f"Removed: {report.get('removed_pixels',0)} px · "
                  f"Remaining low alpha: {report.get('remaining_low_alpha_pixels',0)} px.")
            if report.get('warning'): text+='\n'+report['warning']
            text+='\nInspect Compare source pixels and proof backgrounds; low alpha can include intentional translucent artwork.'
            self.haze_note=QLabel(text); self.haze_note.setWordWrap(True)
            self.haze_note.setObjectName('alphaHazeReport'); layout.addWidget(self.haze_note)
        if crop_preview is not None and crop_preview.get('crop_risk'):
            from .crop_risk_ui import risk_summary
            self.risk_note=QLabel(risk_summary(crop_preview['crop_risk'])); self.risk_note.setWordWrap(True); layout.addWidget(self.risk_note)
        colors=QComboBox(); colors.addItems(PROOF_COLORS)
        self.colors=colors
        toolbar.addWidget(QLabel('Proof background')); toolbar.addWidget(colors)
        self.views=[]
        self.comparable=[]; self.syncing=False
        self.linked=QCheckBox('Link result zoom / pan'); self.linked.setChecked(True)
        compare_toolbar.addWidget(self.linked)
        for text,action in [('Fit both',lambda:[v.fit_image() for v in self.views]),
                            ('100%',lambda:[v.set_zoom(1) for v in self.views])]:
            b=QPushButton(text); b.clicked.connect(action); toolbar.addWidget(b)
        toolbar.addStretch()
        row=QSplitter(Qt.Horizontal); layout.addWidget(row,1)
        labels=compare_labels or ('Previous saved result','Preview with current properties')
        pictures=[(labels[0],QPixmap(previous) if previous else QPixmap()),
                  (labels[1],pixmap(rgba))]
        if crop_preview is not None and 'source_frame' in crop_preview:
            pictures.insert(0,('Source: cyan = kept boundary; red = discarded',pixmap(crop_preview['source_frame'])))
        if crop_preview is not None and not previous:
            pictures=[item for item in pictures if item[0]!=labels[0]]
        self.crop_overlay=[]
        for index,(title,picture) in enumerate(pictures):
            panel=QWidget(); column=QVBoxLayout(panel); row.addWidget(panel)
            heading=QLabel(title); heading.setWordWrap(True); column.addWidget(heading)
            if picture.isNull(): column.addWidget(QLabel('No saved result yet'),1)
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
                    self.risk_toggle=QCheckBox('Crop-edge risk'); self.risk_toggle.setChecked(True)
                    self.risk_toggle.toggled.connect(self.risk_overlay.setVisible); compare_toolbar.addWidget(self.risk_toggle)
                    x,y,w,h=crop_preview['crop_bounds']; W,H=picture.width(),picture.height()
                    for rect in [(0,0,W,y),(0,y+h,W,H-y-h),(0,y,x,h),(x+w,y,W-x-w,h)]:
                        item=view.scene().addRect(QRectF(*rect),QPen(Qt.NoPen),QBrush(QColor(255,0,0,90)))
                        self.crop_overlay.append(item)
                    pen=QPen(QColor('#00FFFF'),2); pen.setCosmetic(True)
                    self.crop_overlay.append(view.scene().addRect(QRectF(x,y,w,h),pen))
        if self.crop_overlay:
            toggle=QCheckBox('Show crop boundary'); toggle.setChecked(True)
            toggle.toggled.connect(lambda checked:[item.setVisible(checked) for item in self.crop_overlay])
            compare_toolbar.addWidget(toggle)
        colors.currentTextChanged.connect(self.change_color)
        if crop_preview is not None and 'aligned_result' in crop_preview:
            self.source_compare=QPushButton('Compare source pixels')
            self.source_compare.clicked.connect(lambda:ComparisonDialog(crop_preview['aligned_result'],
                pixmap(crop_preview['aligned_source']),frame,self,
                decision=('source','Same source coordinates; before canvas resizing. Cropped-away pixels are outside this comparison.'),
                compare_labels=('Original source crop','Processed crop')).exec())
            compare_toolbar.addWidget(self.source_compare)
        if len(self.comparable)==2 and self.comparable[0].picture.size()==self.comparable[1].picture.size():
            self.blink=QCheckBox('Show previous in preview pane')
            self.blink.toggled.connect(lambda checked:self.comparable[1].image_item.setPixmap(
                self.comparable[0].picture if checked else self.comparable[1].picture))
            compare_toolbar.addWidget(self.blink)
            def previous_mode(checked):
                self.edge_toggle.setEnabled(not checked);self.edge_focus.setEnabled(not checked and self.edge_focus.property('hasCandidates'))
                self.edge_overlay.setVisible(not checked and self.edge_toggle.isChecked())
            self.edge_focus.setProperty('hasCandidates',self.edge_focus.isEnabled())
            self.blink.toggled.connect(previous_mode)
        self.linked.toggled.connect(lambda checked:self.sync_views(self.comparable[-1]) if checked and self.comparable else None)
        for text in ('Ctrl + wheel: zoom · Drag: pan · Linked results share canvas coordinates; source frame stays independent.',
                     'Read-only preview. Compare source pixels checks processing before canvas resizing; inspect prepared output too.'):
            note=QLabel(text); note.setWordWrap(True); layout.addWidget(note)
        close=QPushButton('Close preview'); close.clicked.connect(self.accept); layout.addWidget(close)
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
