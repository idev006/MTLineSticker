"""Resizable batch workbench. All processing/config policy is in services."""
from copy import deepcopy
from pathlib import Path
import threading

from PySide6.QtCore import Qt, QThread, Signal, QSettings, QUrl, QSize, QEvent, QTimer, QItemSelectionModel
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
from .numeric_ui import NumericControl
from .scanner import scan_folder


# Use the platform Qt style and system palette; proof colors are image content.


def button(text, callback, primary=False):
    widget=QPushButton(text); widget.clicked.connect(callback)
    if primary: widget.setObjectName('Primary')
    return widget


def analysis_summary(report):
    if not report: return 'No analysis report stored for the latest run.'
    analysis=report.get('analysis',report)
    mode=analysis.get('mode','unknown'); state=analysis.get('status','unknown')
    text=f'Analysis: {mode} · {state}'
    if 'region_count' in analysis:
        text+=f"\nDetected: {analysis['region_count']} sticker regions"
        if analysis.get('expected_count'):
            text+=f" · expected: {analysis['expected_count']}"
    if analysis.get('reason'):
        text+='\nLocal analysis: '+str(analysis['reason'])
    ai=analysis.get('ai_review',{})
    if ai:
        text+=f"\nOpenRouter: {ai.get('status','unknown')} ({ai.get('mode','unknown')})"
        reasons=ai.get('trigger_reasons',[])
        if reasons: text+=' · trigger: '+', '.join(reasons)
        if ai.get('reason'): text+=' · '+ai['reason']
        if ai.get('model'): text+=' · model: '+str(ai['model'])
        if ai.get('latency_seconds') is not None: text+=f" · {ai['latency_seconds']} s"
        usage=ai.get('usage')
        if isinstance(usage,dict):
            fields=[]
            if usage.get('total_tokens') is not None: fields.append(f"{usage['total_tokens']} tokens")
            if usage.get('cost') is not None: fields.append(f"provider-reported cost {usage['cost']}")
            if fields: text+=' · '+', '.join(fields)
        advice=ai.get('response') or ai.get('warning')
        if advice: text+='\nAdvisory only; does not change pixels: '+str(advice)[:1200]
    return text


def result_headline_text(job):
    from .paired_outputs import pair_state
    sync=pair_state(job.outputs,job.cut_outputs)
    text=f'{job.status} · {len(job.outputs)} prepared + {len(job.cut_outputs)} cut · {sync}.'
    if job.status=='FAILED' and job.error:
        # AI advice is presented in the expandable details.
        text+='\nFailure: '+job.error.partition('; OpenRouter advisory:')[0]
    return text


def result_details_text(job):
    note=('Previous successful results — not the current run/settings.'
          if job.status!='COMPLETED' and job.outputs
          else 'No files were exported. Use Inspect sheet / expected count before retrying.'
          if job.status=='FAILED'
          else 'Technical checks do not replace visual review.')
    return analysis_summary(job.analysis_report)+'\n'+note


def result_note_text(job):
    return result_headline_text(job)+'\n'+result_details_text(job)


class ProofCanvas(ImageCanvas):
    opened=Signal()

    def paintEvent(self,event):
        # ImageCanvas knows checker/white/dark; custom colors are presentation only.
        if self.background.startswith('#'):
            from PySide6.QtGui import QPainter
            painter=QPainter(self); painter.fillRect(self.rect(),QColor(self.background))
            rect=self.display_rect()
            if rect: painter.drawPixmap(rect,self.picture)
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
        self.color=QComboBox(); self.color.addItems(['Use shared background',*PROOF_COLORS,'Custom…'])
        self.color.currentTextChanged.connect(self.change_color); layout.addWidget(self.color)
        layout.addWidget(button('Edit sticker properties',lambda:self.selected.emit(frame)))
        layout.addWidget(button('Edit image',lambda:self.editRequested.emit(frame),True))
        self.review_group=QGroupBox('Review status')
        self.review_group.setAccessibleName(f'Sticker {frame} review status')
        review_layout=QVBoxLayout(self.review_group); review_layout.setContentsMargins(8,4,8,4); review_layout.setSpacing(0)
        self.review_buttons={}
        self.review_choice=QButtonGroup(self.review_group); self.review_choice.setExclusive(True)
        for state,label in (('UNREVIEWED','Unreviewed'),('NEEDS_FIX','Needs fix'),('APPROVED','Approved')):
            option=QRadioButton(label); option.setAccessibleName(f'Sticker {frame}: {label}')
            option.setToolTip({'UNREVIEWED':'Not reviewed yet','NEEDS_FIX':'Needs changes before approval',
                               'APPROVED':'Approved for reviewed export'}[state])
            option.clicked.connect(lambda checked=False,value=state: self.reviewRequested.emit(frame,value) if checked else None)
            self.review_choice.addButton(option); self.review_buttons[state]=option; review_layout.addWidget(option)
        layout.addWidget(self.review_group)
        self.set_review_state('UNREVIEWED')
        self.canvas.opened.connect(self.enlarge)
        self.setToolTip('Double-click image to inspect larger. Proof colors do not change the PNG.')

    def change_color(self,text):
        if text=='Use shared background': self.override=None
        elif text=='Custom…':
            color=QColorDialog.getColor(QColor(self.override or '#FFFFFF'),self,'Proof background')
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
    changed=Signal(str,object)

    def __init__(self):
        super().__init__(); self.loading=False; self.inputs={}; self.labels={}; self.sheet_modes_enabled=True
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0)
        self.sections=QTabWidget(); outer.addWidget(self.sections)
        forms={}
        for section in ('Crop','Frame cleanup','Background','Canvas / edges','Analysis / AI'):
            page=QWidget(); form=QFormLayout(page); form.setRowWrapPolicy(QFormLayout.WrapAllRows)
            forms[section]=form; self.sections.addTab(page,section)
        names={'background_mode':'Background mode','bg_tolerance':'Background tolerance','bg_softness':'Background softness',
               'analysis_mode':'Sheet analysis','ai_mode':'OpenRouter assist',
               'alpha_haze_cleanup':'Remove possible faint background haze (opt-in)',
               'alpha_haze_threshold':'Haze alpha ceiling (1-96 / 255)',
               'alpha_haze_guard':'Preserve band around artwork (source px)',
               'frame_cut_method':'Frame cutting method','frame_clearance':'Extra inside border (1-3 px)',
               'crop_separate_sides':'Adjust each side independently',
               'crop_top':'Top (source px)','crop_right':'Right (source px)',
               'crop_bottom':'Bottom (source px)','crop_left':'Left (source px)',
               'frame_hue_tolerance':'Connected cleanup hue tolerance (0-45)',
               'frame_cleanup_band':'Connected cleanup band limit (px)',
               'inner_border_crop':'Linked fixed border inset (px)','fit_margin':'Canvas margin (px)',
               'remove_printed_frame':'Remove printed color frame', 'remove_frame_numbers':'Remove detached corner badge / number',
               'clean_edge_strength':'Clean white edge (%) · 0 = off',
               'clean_edge_radius':'Clean edge radius (source px)',
               'unframed_edge_unmix':'Unframed: remove sheet-color fringe from edges'}
        for key,title in names.items():
            section=('Background' if key in ('background_mode','bg_tolerance','bg_softness','alpha_haze_cleanup','alpha_haze_threshold','alpha_haze_guard') else
                     'Analysis / AI' if key in ('analysis_mode','ai_mode') else
                     'Canvas / edges' if key in ('fit_margin','clean_edge_strength','clean_edge_radius','unframed_edge_unmix') else
                     'Frame cleanup' if key in ('frame_hue_tolerance','frame_cleanup_band','remove_printed_frame','remove_frame_numbers') else 'Crop')
            layout=forms[section]
            label=QLabel(title); self.labels[key]=(label,title)
            if key=='background_mode':
                control=QComboBox()
                for text,value in [('Auto detect','auto'),('Remove bg','remove'),('Not remove bg','keep')]: control.addItem(text,value)
                control.currentIndexChanged.connect(lambda _:self.emit_change('background_mode',self.inputs['background_mode'].currentData()))
            elif key=='analysis_mode':
                control=QComboBox(); control.setAccessibleName('Sheet analysis mode')
                control.addItem('Grid frames','grid'); control.addItem('Unframed stickers','unframed')
                control.setToolTip('Choose how the whole source sheet is segmented. Unframed mode requires a locally confident silhouette/background separation.')
                control.currentIndexChanged.connect(lambda _:self.emit_change('analysis_mode',self.inputs['analysis_mode'].currentData()))
            elif key=='ai_mode':
                control=QComboBox(); control.setAccessibleName('OpenRouter assist mode')
                control.addItem('Off','off'); control.addItem('On','on'); control.addItem('Auto','auto')
                control.setToolTip('On requests an advisory review for every sheet. Auto requests one only when local uncertainty triggers it. Selected source images may be transmitted to OpenRouter and usage may incur cost. AI never changes pixels or overrides local safety gates.')
                control.currentIndexChanged.connect(lambda _:self.emit_change('ai_mode',self.inputs['ai_mode'].currentData()))
            elif key=='frame_cut_method':
                control=QComboBox()
                for text,value in [('Measured inner edge (recommended)','inner_edge'),('Inner edge + connected frame cleanup','inner_connected'),('Fixed inset only','fixed_inset'),('Legacy color removal (caution)','legacy_color')]: control.addItem(text,value)
                control.currentIndexChanged.connect(lambda _:self.emit_change('frame_cut_method',self.inputs['frame_cut_method'].currentData()))
            elif key in ('remove_frame_numbers','remove_printed_frame','crop_separate_sides','alpha_haze_cleanup','unframed_edge_unmix'):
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
            if key=='frame_cut_method':
                control.setToolTip('Measured inner edge preserves pixels inside the crop. Connected cleanup also removes matching-color fragments joined to the frame; inspect artwork touching the frame. Legacy removal may damage matching-color text. Old projects retain their saved method.')
            elif key=='frame_clearance':
                control.setToolTip('Additional source pixels inside the measured inner edge. Start at 1; increasing to 3 may clip artwork close to the frame.')
            elif key=='remove_printed_frame':
                control.setToolTip('Legacy method only. Matching-color artwork near the edge may be damaged. Prefer measured inner edge and inspect the preview.')
            elif key=='remove_frame_numbers':
                control.setToolTip('Explicitly remove a small detached badge anchored at the top-left corner. Preview first if artwork also occupies that corner.')
            elif key=='unframed_edge_unmix':
                control.setToolTip('Unframed sheets on a flat background only. Edge pixels blended with the sheet color (for example a pink rim from a magenta sheet) get the sheet color removed and matching transparency. Only a 3 px band at the silhouette edge can change, and artwork close to the sheet color is left alone. Turn off for a sheet if its edge artwork looks thinned; review on white, green and dark.')
            elif key.startswith('alpha_haze_'):
                control.setToolTip('Auto mode only. Remove possible faint haze connected to the crop boundary, while retaining a band around stronger artwork. Detached translucent artwork may also be removed. Use Protect and Compare source pixels before accepting the result; this does not certify a clean background.')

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
            suffix='' if overrides is None else (' · override' if key in overrides else ' · inherited')
            label.setText(title+suffix)
        self.loading=False
        self.update_mode_controls()

    def update_mode_controls(self):
        for key in ('analysis_mode','ai_mode'):
            self.inputs[key].setEnabled(self.sheet_modes_enabled)
        method=self.inputs['frame_cut_method'].currentData()
        self.inputs['frame_clearance'].setEnabled(method in ('inner_edge','inner_connected'))
        separate=self.inputs['crop_separate_sides'].isChecked()
        for key in ('crop_top','crop_right','crop_bottom','crop_left'):
            self.inputs[key].setEnabled(separate)
            self.inputs[key].setToolTip('Measured methods: additional inset after clearance. Fixed/legacy: absolute inset from detected frame. Zero adds no crop.')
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
        for key in ('analysis_mode','ai_mode'):
            self.inputs[key].setEnabled(enabled)
            if not enabled:
                self.inputs[key].setToolTip('Analysis and AI modes are sheet-level settings. Select Whole sheet to change them.')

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
    OUTPUT_FOLDERS={'out','output','outputs','result','results','stickers-370x320','stickers-cut','cut'}

    def __init__(self,folder,rows,existing=(),parent=None):
        super().__init__(parent)
        self.setWindowTitle('Choose sheets to add'); self.resize(750,500)
        self.folder=Path(folder).resolve(); self.existing={str(Path(p).resolve()) for p in existing}
        layout=QVBoxLayout(self)
        note=QLabel('Select source sheets. Files in output folders and duplicate images start unchecked.'); note.setWordWrap(True)
        layout.addWidget(note)
        self.tree=QTreeWidget(); self.tree.setHeaderLabels(['Image','Reason to review']); self.tree.setRootIsDecorated(False)
        layout.addWidget(self.tree)
        for row in rows:
            path=Path(row['path']).resolve(); relative=path.relative_to(self.folder)
            reasons=[]
            if any(part.lower() in self.OUTPUT_FOLDERS for part in relative.parts[:-1]): reasons.append('output folder')
            if row['duplicate']: reasons.append('duplicate image')
            if str(path) in self.existing: reasons.append('already in project')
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
        buttons.button(QDialogButtonBox.Ok).setText('Add selected')
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    def selected_paths(self):
        return [self.tree.topLevelItem(index).data(0,Qt.UserRole)
                for index in range(self.tree.topLevelItemCount())
                if self.tree.topLevelItem(index).checkState(0)==Qt.Checked]

    def update_count(self,*args):
        self.count.setText(f'{len(self.selected_paths())} of {self.tree.topLevelItemCount()} images selected')


class BatchWindow(QMainWindow):
    def __init__(self):
        from .locale_ui import configure_locale
        configure_locale()
        super().__init__(); self.project=BatchProject(); self.project_path=None; self.dirty=False
        self.worker=None; self.current_id=None; self.common=DEFAULT_PROOF_COLOR; self.cards=[]; self.loading=False
        self.settings=QSettings('MTDEV','BatchWorkspace')
        self.setWindowTitle('MT LINE Sticker Studio — Batch workspace'); self.resize(1440,900); self.setMinimumSize(1020,680)

        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(8,6,8,6)
        outer.setSpacing(4)
        toolbar=QToolBar('Workspace actions',self); toolbar.setObjectName('WorkspaceActions')
        toolbar.setMovable(False); toolbar.setFloatable(False)

        self.addToolBar(toolbar)
        self.edit_actions=[]
        for text,action in [('Add files',self.add_files),('Add folder',self.add_folder),('Open project',self.open_project),('Save project',self.save_project),('Remove selected',self.remove_selected)]:
            b=button(text,action); toolbar.addWidget(b); self.edit_actions.append(b)
        toolbar.addSeparator()
        self.run_selected=button('Run selected',lambda:self.start(self.selected_ids()),True)
        self.run_selected.setToolTip('Run highlighted, enabled sheets. Completed sheets are processed again. Ctrl/Shift-click to select multiple sheets.')
        self.run_all=button('Run all',lambda:self.start(None),True)
        self.run_all.setToolTip('Run every enabled sheet, including completed sheets. Use Resume pending to skip completed sheets.')
        self.retry=button('Retry failed',lambda:self.start([j.id for j in self.project.jobs if j.status=='FAILED']))
        self.retry.setToolTip('Run enabled sheets whose latest attempt failed.')
        self.resume=button('Resume pending',lambda:self.start(self.project.resume_ids()))
        self.resume.setToolTip('Run enabled ready, stale, cancelled, or interrupted sheets. Failed sheets use Retry failed.')
        self.cancel=button('Cancel',self.cancel_run); self.cancel.setEnabled(False)
        self.cancel.setToolTip('Stop starting new sheets. Sheets already running finish safely.')
        for b in (self.run_selected,self.run_all,self.retry,self.resume,self.cancel): toolbar.addWidget(b)
        toolbar.addSeparator()
        export_button=button('Export reviewed PNGs',self.export_results); toolbar.addWidget(export_button); self.edit_actions.append(export_button)
        canvas_button=button('Prepare canvas…',self.prepare_canvas); toolbar.addWidget(canvas_button); self.edit_actions.append(canvas_button)
        toolbar.addSeparator()
        toolbar.addWidget(button('About Us',self.show_about))
        help_menu=self.menuBar().addMenu('Help')
        manual=help_menu.addAction('คู่มือภาษาไทย'); manual.setShortcut('F1')
        manual.triggered.connect(lambda:self.open_user_document('USER_MANUAL_TH'))
        prompts=help_menu.addAction('ตัวอย่างพรอมป์ต์ Sticker Sheet')
        prompts.triggered.connect(lambda:self.open_user_document('STICKER_PROMPTS_TH'))
        help_menu.addSeparator(); help_menu.addAction('About Us',self.show_about)
        toolbar.setToolTip('Import → Configure → Run → Inspect / edit → Save project → Export reviewed PNGs')
        self.splitter=QSplitter(Qt.Horizontal); outer.addWidget(self.splitter,1)
        left=QWidget(); ll=QVBoxLayout(left); ll.setContentsMargins(0,0,4,0)
        ll.addWidget(QLabel('SHEETS · select one to inspect'))
        self.tree=QTreeWidget(); self.tree.setHeaderLabels(['Sheet','State']); self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setRootIsDecorated(False); self.tree.setIconSize(QSize(40,32))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0,QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1,QHeaderView.ResizeToContents)
        self.tree.currentItemChanged.connect(self.select_item); self.tree.itemChanged.connect(self.toggle_item)
        ll.addWidget(self.tree); self.splitter.addWidget(left)
        self.tabs=QTabWidget(); self.splitter.addWidget(self.tabs)
        self.source=ProofCanvas(); self.source.setMinimumSize(200,200); self.tabs.addTab(self.source,'Source')
        result_page=QWidget(); rl=QVBoxLayout(result_page)
        proof=QHBoxLayout(); self.background=QComboBox(); self.background.addItems([*PROOF_COLORS,'Custom…'])
        self.background.currentTextChanged.connect(self.proof_color)
        self.output_view=QComboBox(); self.output_view.addItem('370×320 prepared','canvas'); self.output_view.addItem('Cut artwork','cut')
        self.output_view.currentIndexChanged.connect(lambda _:self.show_results())
        self.card_size=QSpinBox(); self.card_size.setRange(180,440); self.card_size.setValue(240); self.card_size.setSuffix(' px')
        self.card_size.valueChanged.connect(self.layout_cards)
        proof.addWidget(QLabel('View')); proof.addWidget(self.output_view)
        proof.addWidget(QLabel('Proof background')); proof.addWidget(self.background); proof.addStretch(); proof.addWidget(QLabel('Card size')); proof.addWidget(self.card_size)
        rl.addLayout(proof); self.result_note=QLabel('Run a sheet to see individual transparent stickers.'); self.result_note.setWordWrap(True); rl.addWidget(self.result_note)
        self.system_details_toggle=QPushButton('Show system details')
        self.system_details_toggle.setAccessibleName('Show or hide system details')
        self.system_details_toggle.setCheckable(True); self.system_details_toggle.setEnabled(False)
        self.system_details_toggle.toggled.connect(self.toggle_system_details)
        rl.addWidget(self.system_details_toggle,0,Qt.AlignLeft)
        self.system_details=QPlainTextEdit(); self.system_details.setReadOnly(True)
        self.system_details.setAccessibleName('System analysis and OpenRouter advice')
        self.system_details.setMaximumHeight(180); self.system_details.setVisible(False)
        rl.addWidget(self.system_details)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.viewport().installEventFilter(self)
        self.card_area=QWidget(); self.grid=QGridLayout(self.card_area); self.grid.setAlignment(Qt.AlignTop|Qt.AlignLeft)
        self.scroll.setWidget(self.card_area); rl.addWidget(self.scroll); self.tabs.addTab(result_page,'Results · prepared / cut')
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.tabs.addTab(self.log,'Activity')
        self.inspector=QTabWidget(); self.splitter.addWidget(self.inspector)
        item_panel=QWidget(); form_layout=QVBoxLayout(item_panel)
        self.item_title=QLabel('Select a sheet'); self.item_title.setWordWrap(True); form_layout.addWidget(self.item_title)
        self.frame=QSpinBox(); self.frame.setRange(0,999); self.frame.setSpecialValueText('Whole sheet'); self.frame.setPrefix(''); self.frame.valueChanged.connect(self.refresh_properties)
        form_layout.addWidget(QLabel('Settings target · Whole sheet or sticker number')); form_layout.addWidget(self.frame)
        form_layout.addWidget(button('Inspect sheet / expected count',self.inspect_sheet))
        form_layout.addWidget(button('Scoped frame-color deletion',self.scoped_cleanup))
        self.item_form=SettingsForm(); self.item_form.changed.connect(self.item_change); form_layout.addWidget(self.item_form)
        form_layout.addWidget(button('Reset to inherited',self.reset_target))
        self.preview_one=button('Preview this sticker',lambda:self.start_sticker(False))
        self.reprocess_one=button('Reprocess this sticker',lambda:self.start_sticker(True),True)
        form_layout.addWidget(self.preview_one); form_layout.addWidget(self.reprocess_one)
        self.edit_pixels=button('Edit sticker pixels',self.edit_sticker_pixels)
        form_layout.addWidget(self.edit_pixels)
        form_layout.addWidget(button('Compare revision history',self.compare_history))
        form_layout.addWidget(button('Copy properties to selected',self.apply_selected))
        form_layout.addWidget(button('Pick background / protect artwork',self.pick_background))
        form_layout.addWidget(button('Load preset',self.load_preset))
        form_layout.addWidget(button('Save target preset',self.save_target_preset))
        form_layout.addWidget(button('Open result folder',self.open_output))
        self.item_info=QLabel(''); self.item_info.setWordWrap(True); form_layout.addWidget(self.item_info); form_layout.addStretch()
        item_scroll=QScrollArea(); item_scroll.setWidgetResizable(True); item_scroll.setWidget(item_panel)
        self.inspector.addTab(item_scroll,'Item properties')
        default_panel=QWidget(); dl=QVBoxLayout(default_panel)
        dl.addWidget(QLabel('Project defaults · inherited unless overridden'))
        self.default_form=SettingsForm(); self.default_form.display(self.project.defaults); self.default_form.changed.connect(self.default_change); dl.addWidget(self.default_form)
        self.workers=QSpinBox(); self.workers.setRange(1,32); self.workers.setValue(self.project.workers); self.workers.valueChanged.connect(self.workers_change)
        dl.addWidget(QLabel('Parallel sheets')); dl.addWidget(self.workers); dl.addStretch()
        defaults_scroll=QScrollArea(); defaults_scroll.setWidgetResizable(True); defaults_scroll.setWidget(default_panel)
        self.inspector.addTab(defaults_scroll,'Defaults')
        self.splitter.setSizes([280,800,360]); self.splitter.setChildrenCollapsible(False)
        self.splitter.splitterMoved.connect(self.layout_cards)
        state=self.settings.value('splitter')
        if state: self.splitter.restoreState(state)
        geometry=self.settings.value('geometry')
        if geometry: self.restoreGeometry(geometry)
        self.statusBar().showMessage('Add sticker sheets or open a saved project to begin.')
        self.refresh_properties()

    def mark_dirty(self):
        self.dirty=True; self.setWindowTitle('MT LINE Sticker Studio — Batch workspace *')

    def show_about(self):
        from .about_ui import AboutDialog
        AboutDialog(self).exec()

    def open_user_document(self,name):
        from .paths import PathManager
        path=PathManager.user_document(name)
        if not path.is_file():
            QMessageBox.warning(self,'Help unavailable','ไม่พบเอกสาร กรุณาแตก ZIP ทั้งหมดแล้วเปิดโปรแกรมใหม่'); return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,'Cannot open help',f'เปิดเอกสารไม่สำเร็จ: {path}')

    def selected_ids(self): return [item.data(0,Qt.UserRole) for item in self.tree.selectedItems()]

    def refresh_tree(self):
        self.loading=True
        selected=set(self.selected_ids()); current=self.current_id
        self.tree.clear()
        for job in self.project.jobs:
            state={'COMPLETED':'Review','RUNNING':'Running','READY':'Ready','FAILED':'Failed','STALE':'Stale','CANCELLED':'Cancelled'}.get(job.status,job.status)
            item=QTreeWidgetItem([Path(job.source).name,state]); item.setData(0,Qt.UserRole,job.id)
            item.setToolTip(0,job.source); item.setToolTip(1,'\n'.join(filter(None,[job.error,*job.warnings])))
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
        paths,_=QFileDialog.getOpenFileNames(self,'Add sticker sheets','','Images (*.png *.jpg *.jpeg *.webp)')
        if paths: self.perform(lambda:self.project.add_files(paths)); self.refresh_tree()

    def add_folder(self):
        path=QFileDialog.getExistingDirectory(self,'Add sheets recursively')
        if not path: return
        try: rows=scan_folder(path,recursive=True)
        except OSError as exc: QMessageBox.warning(self,'Cannot scan folder',str(exc)); return
        if not rows:
            QMessageBox.information(self,'Add folder','No supported images found.'); return
        dialog=FolderImportDialog(path,rows,(j.source for j in self.project.jobs),self)
        if dialog.exec()!=QDialog.Accepted: return
        paths=dialog.selected_paths()
        if paths: self.perform(lambda:self.project.add_files(paths)); self.refresh_tree()

    def remove_selected(self):
        ids=set(self.selected_ids())
        if not ids:
            self.statusBar().showMessage('Select sheet rows to remove.'); return
        answer=QMessageBox.question(self,'Remove selected sheets',
            f'Remove {len(ids)} selected sheet(s) from this project?\nSource and output files stay on disk.',
            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        self.project.jobs=[j for j in self.project.jobs if j.id not in ids]
        self.current_id=None; self.refresh_tree(); self.refresh_properties(); self.show_results(); self.mark_dirty()

    def perform(self,action):
        try: action(); self.mark_dirty()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Cannot apply change',str(exc))

    def refresh_properties(self):
        self.item_form.setEnabled(self.current_id is not None)
        target=bool(self.current_id and self.frame.value()>0)
        self.preview_one.setEnabled(target)
        self.reprocess_one.setEnabled(target and self.frame.value()<=len(self.project.job(self.current_id).outputs))
        self.edit_pixels.setEnabled(self.reprocess_one.isEnabled())
        if not self.current_id:
            self.item_title.setText('Select a sheet to edit its properties.'); return
        job=self.project.job(self.current_id); frame=self.frame.value() or None
        try: config=self.project.effective(job,frame)
        except ValueError as exc: self.item_info.setText(str(exc)); return
        self.item_title.setText(Path(job.source).name+ ('\nEditing whole sheet' if frame is None else f'\nEditing sticker {frame:02d} only'))
        overrides=job.overrides if frame is None else job.frames.get(str(frame),{})
        self.item_form.display(config,overrides)
        self.item_form.set_sheet_modes_enabled(frame is None)
        inferred_note=''
        if job.inferred_frames:
            if frame is None:
                inferred_note='\nReview reconstructed frame(s): '+', '.join(f'{index:02d}' for index in job.inferred_frames)
            elif frame in job.inferred_frames:
                inferred_note='\nThis frame was reconstructed from neighboring grid evidence; inspect the source crop.'
        warnings='\n'.join(job.warnings)
        preflight_note=''
        if job.preflight_signature:
            from .sheet_preflight import preflight_signature
            if job.preflight_signature!=preflight_signature(self.project,job):
                preflight_note='\nInspect preview is stale; inspect the sheet again before running.'
        self.item_info.setText(f'{job.status}\n{job.error}{inferred_note}{preflight_note}\n{warnings}\n{analysis_summary(job.analysis_report)}\n{len(config.background_guidance)} guidance marks\nSelect a sticker to preview or reprocess it. Run the sheet first to enable saving one sticker. Previous files are kept.')
        self.source.picture=QPixmap(job.source); self.source.update()

    def item_change(self,key,value):
        if not self.current_id: return
        self.perform(lambda:self.project.update([self.current_id],{key:value},self.frame.value() or None))
        self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def default_change(self,key,value):
        self.perform(lambda:self.project.set_defaults({key:value}))
        self.default_form.display(self.project.defaults); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def workers_change(self,value): self.project.workers=value; self.mark_dirty()

    def reset_target(self):
        if self.current_id:
            self.project.reset(self.current_id,self.frame.value() or None); self.mark_dirty(); self.refresh_properties(); self.refresh_tree(); self.update_result_note()

    def apply_selected(self):
        values=self.item_form.values()
        if self.frame.value():
            from .batch_project import SHEET_SCOPED_CONFIG_FIELDS
            values={key:value for key,value in values.items() if key not in SHEET_SCOPED_CONFIG_FIELDS}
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
                dialog.scope.setCurrentText('frame'); dialog.scope.setEnabled(False)
            dialog.scope.removeItem(dialog.scope.findText('batch'))
            if dialog.exec():
                self.project.update([job.id],{'background_guidance':dialog.session.config.background_guidance,
                                              'bg_tolerance':dialog.session.config.bg_tolerance},frame=target)
                self.mark_dirty(); self.refresh_properties(); self.refresh_tree(); self.update_result_note()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Background picker',str(exc))

    def load_preset(self):
        if not self.current_id: return
        path,_=QFileDialog.getOpenFileName(self,'Load settings for current sheet / sticker target','','Preset (*.json)')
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
        path,_=QFileDialog.getSaveFileName(self,'Save settings for current target','','Preset (*.json)')
        if not path: return
        try:
            config=self.project.effective(self.project.job(self.current_id),self.frame.value() or None)
            StudioConfig(engine=config).save(path)
            self.statusBar().showMessage('Preset saved. Source-specific guidance remains tied to its original sheet.')
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Save preset',str(exc))

    def proof_color(self,text):
        if text=='Custom…':
            color=QColorDialog.getColor(QColor('#FFFFFF'),self,'Common proof background')
            if not color.isValid(): return
            self.common=color.name()
        else: self.common=PROOF_COLORS[text]
        for card in self.cards: card.set_common(self.common)

    def update_result_note(self):
        if not self.current_id:
            self.result_note.setText('Select a sheet, then run it to inspect results.')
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
        self.system_details_toggle.setText('Hide system details' if visible else 'Show system details')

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
        if not path: path,_=QFileDialog.getSaveFileName(self,'Save batch project','','Sticker project (*.json)')
        if not path: return False
        try:
            self.project.save(path); self.project_path=path; self.dirty=False
            self.setWindowTitle('MT LINE Sticker Studio — '+Path(path).name); return True
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Save failed',str(exc)); return False

    def may_discard(self):
        if not self.dirty: return True
        result=QMessageBox.question(self,'Unsaved project','Save changes before continuing?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel)
        return self.save_project() if result==QMessageBox.Save else result==QMessageBox.Discard

    def open_project(self):
        if not self.may_discard(): return
        path,_=QFileDialog.getOpenFileName(self,'Open batch project','','Sticker project (*.json)')
        if not path: return
        try:
            project=BatchProject.load(path)
            self.project=project; self.project_path=path; self.current_id=None
            self.default_form.display(project.defaults); self.workers.blockSignals(True); self.workers.setValue(project.workers); self.workers.blockSignals(False)
            self.refresh_tree(); self.refresh_properties(); self.show_results(); self.dirty=False
            self.setWindowTitle('MT LINE Sticker Studio — '+Path(path).name)
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Open failed',str(exc))

    def start(self,ids):
        if self.worker and self.worker.isRunning(): return
        ids=None if ids is None else list(ids)
        if not any(j.enabled and (ids is None or j.id in ids) for j in self.project.jobs):
            self.statusBar().showMessage('Select at least one enabled sheet.'); return
        selected=[j for j in self.project.jobs if j.enabled and (ids is None or j.id in ids)]
        from .sheet_preflight import preflight_signature
        stale=[Path(job.source).name for job in selected if job.preflight_signature and
               job.preflight_signature!=preflight_signature(self.project,job)]
        if stale:
            QMessageBox.warning(self,'Inspect preview is stale',
                'Sheet settings or expected count changed after inspection. Inspect these sheets again before processing:\n\n'+
                '\n'.join(stale))
            return
        remote_modes={self.project.effective(job).ai_mode for job in selected} & {'on','auto'}
        if remote_modes:
            modes=', '.join(mode.upper() for mode in ('on','auto') if mode in remote_modes)
            remote_jobs=[(Path(job.source).name,self.project.effective(job).ai_mode) for job in selected
                         if self.project.effective(job).ai_mode in ('on','auto')]
            sheet_list='\n'.join(f'• {name} — {mode.upper()}' for name,mode in remote_jobs)
            detail=('ON sends each selected sheet for an advisory review. ' if 'on' in remote_modes else '')
            detail+=('AUTO sends a sheet only when local uncertainty triggers review. ' if 'auto' in remote_modes else '')
            detail+='Source images may be transmitted to OpenRouter and may incur provider usage charges. AI advice cannot change pixels or bypass local safety checks. Continue?'
            consent=QMessageBox.question(self,'OpenRouter image review',f'{modes}\nSheets that may be sent:\n{sheet_list}\n\n{detail}',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)
            if consent!=QMessageBox.Yes: return
        if not self.confirm_reprocess(selected): return
        output=QFileDialog.getExistingDirectory(self,'Choose output root (outside source folders)',self.settings.value('output_root',''))
        if not output: return
        self.settings.setValue('output_root',output)
        self.set_running(True)
        self.worker=BatchWorker(self.project,output,ids)
        self.worker.progress.connect(self.on_progress); self.worker.completed.connect(self.on_complete)
        self.worker.failed.connect(self.batch_failed)
        self.worker.finished.connect(lambda:self.set_running(False)); self.worker.start()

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
            output=QFileDialog.getExistingDirectory(self,'Choose output root',self.settings.value('output_root',''))
            if not output: return
            self.settings.setValue('output_root',output)
        self.set_running(True)
        self.statusBar().showMessage(f'Processing sticker {frame:02d}…')
        self.worker=StickerWorker(self.project,job_id,frame,output)
        self.worker.completed.connect(lambda result:self.sticker_complete(job_id,frame,save,result))
        self.worker.failed.connect(lambda message:QMessageBox.warning(self,'Sticker task',message))
        self.worker.finished.connect(lambda:self.set_running(False)); self.worker.start()

    def confirm_reprocess(self,jobs,frame=None):
        affected=[]
        for job in jobs:
            frames=[frame] if frame is not None else range(1,len(job.outputs)+1)
            manual=[str(i) for i in frames if self.project.is_manual(job,i)]
            if manual: affected.append(f'{Path(job.source).name}: '+', '.join(manual))
        if not affected: return True
        message=('These stickers contain manual edits:\n'+'\n'.join(affected)+
                 '\n\nReprocess renders from the sheet and does not replay manual edits. '
                 'Previous files and pair references remain in revision history. Continue?')
        return QMessageBox.question(self,'Manual edits before reprocess',message,
                                    QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes

    def compare_history(self):
        if not self.current_id or not self.frame.value(): return
        job=self.project.job(self.current_id); frame=self.frame.value()
        records=[r for r in reversed(job.history) if r['frame']==frame]
        if not records or frame>len(job.outputs):
            self.statusBar().showMessage('No saved revision history for this sticker yet.'); return
        labels=[f'{i+1}: '+('Manual edit' if r['manual'] else 'Engine result')+' · '+Path(r['output']).parent.name for i,r in enumerate(records)]
        chosen,ok=QInputDialog.getItem(self,'Revision history','Compare an earlier revision with current result',labels,0,False)
        if not ok: return
        try:
            from PIL import Image
            import numpy as np
            from .sticker_task_ui import ComparisonDialog
            old=records[labels.index(chosen)]['output']
            if not Path(old).is_file(): raise ValueError('Historical output is missing; restore its original folder.')
            with Image.open(job.outputs[frame-1]) as im: current=np.array(im.convert('RGBA'))
            ComparisonDialog(current,old,frame,self,('history','Earlier revision versus current saved result')).exec()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Revision history',str(exc))

    def inspect_sheet(self):
        if not self.current_id: return
        from .workflow_ui import PreflightDialog
        try:
            dialog=PreflightDialog(self.project,self.current_id,self)
            if dialog.exec():
                job=self.project.job(self.current_id); job.expected_count=dialog.expected.value()
                from .sheet_preflight import preflight_signature
                job.preflight_signature=preflight_signature(self.project,job)
                job.preflight_mask_sha256=dialog.report.get('mask_sha256','')
                self.mark_dirty()
                if dialog.selected_frame is not None:
                    self.frame.setValue(dialog.selected_frame); self.start_sticker(False)
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Sheet inspection',str(exc))

    def scoped_cleanup(self):
        if not self.current_id or not self.frame.value():
            self.statusBar().showMessage('Select a sticker number before defining allowed-delete areas.'); return
        from .workflow_ui import CleanupDialog
        try:
            dialog=CleanupDialog(self.project,self.current_id,self.frame.value(),self)
            if dialog.exec():
                self.project.update([self.current_id],{'scoped_cleanup':dialog.result_rules},self.frame.value())
                self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.update_result_note()
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Scoped cleanup',str(exc))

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
            self.statusBar().showMessage('Review the latest images, then save project.')
        except (OSError,ValueError) as exc: QMessageBox.warning(self,'Sticker editor',str(exc))

    def edit_result(self,frame):
        if self.output_view.currentData()=='cut':
            self.output_view.setCurrentIndex(self.output_view.findData('canvas'))
            self.statusBar().showMessage('Editing the prepared revision; its Cut artwork pair will be regenerated when saved.')
        self.frame.setValue(frame); self.edit_sticker_pixels()

    def review_result(self,frame,state):
        if self.worker and self.worker.isRunning(): return
        self.perform(lambda:self.project.set_review(self.current_id,frame,state)); self.update_result_note()

    def export_results(self):
        from .review_export import export_reviewed
        output=QFileDialog.getExistingDirectory(self,'Export current approved PNG collection')
        if not output: return
        try:
            result=export_reviewed(self.project,output)
            self.statusBar().showMessage('Reviewed PNGs exported: '+str(result))
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(result)))
        except (ValueError,OSError) as exc: QMessageBox.warning(self,'Export blocked',str(exc))

    def prepare_canvas(self):
        from .canvas_ui import CanvasDialog
        if self.worker and self.worker.isRunning(): return
        groups={}; previous_scopes={}
        if self.current_id:
            job=self.project.job(self.current_id); frame=self.frame.value()
            if 1<=frame<=len(job.outputs):
                label='Current sticker' if job.status=='COMPLETED' else f'Current sticker · previous ({job.status})'
                groups[label]=[job.outputs[frame-1]]
                if job.status!='COMPLETED': previous_scopes[label]=job.status
        selected=set(self.selected_ids())
        for scope,jobs in (('Selected sheets',[j for j in self.project.jobs if j.id in selected]),
                           ('All enabled sheets',[j for j in self.project.jobs if j.enabled])):
            current=[p for job in jobs if job.status=='COMPLETED' for p in job.outputs]
            previous=[p for job in jobs if job.status!='COMPLETED' for p in job.outputs]
            if current: groups[f'{scope} · current results']=current
            if previous:
                label=f'{scope} · previous results'
                groups[label]=previous
                previous_scopes[label]=', '.join(sorted({job.status for job in jobs if job.status!='COMPLETED' and job.outputs}))
        if not groups:
            QMessageBox.information(self,'Prepare canvas','Run a sheet first to create stickers.'); return
        CanvasDialog(groups,self,previous_scopes=previous_scopes).exec()

    def sticker_complete(self,job_id,frame,save,result):
        if save:
            try: self.project.apply_sticker(job_id,frame,result)
            except ValueError as exc: QMessageBox.warning(self,'Cannot apply result',str(exc)); return
            self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.show_results()
            self.tabs.setCurrentIndex(1)
            self.statusBar().showMessage(f'Sticker {frame:02d} updated. Other output files preserved. Save the project to keep references.')
        else:
            from .sticker_task_ui import ComparisonDialog
            outputs=self.project.job(job_id).outputs
            previous=outputs[frame-1] if frame<=len(outputs) else None
            self.statusBar().showMessage('Preview: '+result.get('background_decision',('','Ready'))[1])
            ComparisonDialog(result['rgba'],previous,frame,self,result.get('background_decision'),crop_preview=result).exec()

    def cancel_run(self):
        if self.worker: self.worker.cancel.set(); self.cancel.setEnabled(False); self.statusBar().showMessage('Stopping new work; active sheets finish safely and their results are retained.')

    def on_progress(self,job_id,status,message):
        self.project.job(job_id).status=status
        self.log.appendPlainText(f'{Path(self.project.job(job_id).source).name} · {status} · {message}')
        self.refresh_tree(); self.statusBar().showMessage(message)

    def on_complete(self,outcomes):
        self.project.apply_outcomes(outcomes)
        self.mark_dirty(); self.refresh_tree(); self.refresh_properties(); self.show_results(); self.tabs.setCurrentIndex(1)
        self.statusBar().showMessage('Batch finished. Inspect results, then save the project.')

    def batch_failed(self,message):
        for job in self.project.jobs:
            if job.status in ('RUNNING','QUEUED'): job.status='FAILED'; job.error=message
        self.refresh_tree(); self.mark_dirty()
        QMessageBox.warning(self,'Batch failed',message)

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():
            self.statusBar().showMessage('Cancel or wait for the running batch before closing.'); event.ignore(); return
        if not self.may_discard(): event.ignore(); return
        self.settings.setValue('splitter',self.splitter.saveState()); self.settings.setValue('geometry',self.saveGeometry()); event.accept()
