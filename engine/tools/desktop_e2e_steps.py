"""Steps for desktop_e2e.py: drive every Desktop function on copies of a sticker set.

Run through desktop_e2e.py (it supplies the __main__ guard that spawned batch
workers need). Native pickers and message boxes are answered here; every
dialog is the real application dialog. Settings go to a private INI, never the
user's settings. Writes WORKDIR/report.json.
"""
import json, os, shutil, sys, time, traceback
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
# The offscreen platform has no font directory of its own; use the system fonts.
_fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
if _fonts.is_dir():
    os.environ.setdefault('QT_QPA_FONTDIR', str(_fonts))
WORK = Path(sys.argv[1]).resolve()
SRC = Path(sys.argv[2]).resolve()
EXPECTED = int(sys.argv[3]) if len(sys.argv) > 3 else 8
if WORK.exists(): shutil.rmtree(WORK)
(WORK / 'source').mkdir(parents=True)
for p in sorted(SRC.glob('*.png')): shutil.copy2(p, WORK / 'source' / p.name)
SHEETS = sorted(p.name for p in (WORK / 'source').glob('*.png'))
N = len(SHEETS)
assert N >= 5, 'need a folder with at least 5 sheet PNGs'
for name in ('out', 'export', 'canvas', 'presets'): (WORK / name).mkdir()

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox, QInputDialog
app = QApplication([])
from line_sticker_pipeline.locale_ui import configure_locale; configure_locale()
from line_sticker_pipeline.thai_ui import install_qt_thai; install_qt_thai(app)
import line_sticker_pipeline.batch_ui as batch_ui
import line_sticker_pipeline.canvas_ui as canvas_ui
from line_sticker_pipeline import app_settings
app_settings.settings_file = lambda: WORK / 'settings.ini'; app_settings.old_values = dict
from line_sticker_pipeline import workflow_ui, mask_editor_ui, sticker_task_ui, guidance_ui, about_ui, inspection_ui
from line_sticker_pipeline.batch_ui import BatchWindow, FolderImportDialog

# ---- scripted answers -------------------------------------------------
answers = {'dir': [], 'open': [], 'opens': [], 'save': [], 'question': [], 'item': []}
seen = {'warning': [], 'information': [], 'question': [], 'urls': [], 'dialogs': []}
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: answers['dir'].pop(0) if answers['dir'] else '')
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (answers['open'].pop(0), '') if answers['open'] else ('', ''))
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: (answers['opens'].pop(0), '') if answers['opens'] else ([], ''))
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (answers['save'].pop(0), '') if answers['save'] else ('', ''))
def _question(*a, **k):
    seen['question'].append(str(a[2]) if len(a) > 2 else '')
    return answers['question'].pop(0) if answers['question'] else QMessageBox.Cancel
QMessageBox.question = staticmethod(_question)
QMessageBox.warning = staticmethod(lambda *a, **k: seen['warning'].append(f'{a[1]}: {a[2]}') or QMessageBox.Ok)
QMessageBox.information = staticmethod(lambda *a, **k: seen['information'].append(f'{a[1]}: {a[2]}') or QMessageBox.Ok)
QInputDialog.getItem = staticmethod(lambda parent, title, label, items, *a: (items[0], True) if items else ('', False))
QDesktopServices.openUrl = staticmethod(lambda url: seen['urls'].append(url.toLocalFile()) or True)

def wait(window, limit=600):
    end = time.monotonic() + limit
    while window.worker and window.worker.isRunning() and time.monotonic() < end:
        app.processEvents(); time.sleep(0.02)
    for _ in range(20): app.processEvents()
    assert not (window.worker and window.worker.isRunning()), 'worker did not finish'

results = []
def step(name):
    def wrap(fn):
        start = time.monotonic(); seen['warning'].clear()
        try:
            detail = fn() or ''
            results.append({'step': name, 'ok': True, 'detail': str(detail), 'seconds': round(time.monotonic() - start, 1)})
            print('PASS', name, '-', detail, flush=True)
        except Exception as exc:
            results.append({'step': name, 'ok': False, 'detail': f'{type(exc).__name__}: {exc}', 'trace': traceback.format_exc(), 'warnings': list(seen['warning'])})
            print('FAIL', name, '-', exc, flush=True)
        return fn
    return wrap

w = BatchWindow(); w.resize(1400, 860); w.show(); app.processEvents()
P = lambda: w.project
def select_sheet(index):
    w.tree.clearSelection(); item = w.tree.topLevelItem(index)
    w.tree.setCurrentItem(item); item.setSelected(True); app.processEvents()
    return P().jobs[index]
def all_done(): return [j.status for j in P().jobs]

@step('เพิ่มโฟลเดอร์ (สแกน + หน้าต่างเลือกชีต)')
def _():
    answers['dir'].append(str(WORK / 'source'))
    FolderImportDialog.exec = lambda self: QDialog.Accepted
    w.add_folder()
    assert len(P().jobs) == N, len(P().jobs)
    return f'{len(P().jobs)} ชีต · ' + w.statusBar().currentMessage()

@step('เพิ่มไฟล์ซ้ำ (ไม่ควรเพิ่ม)')
def _():
    answers['opens'].append([str(WORK / 'source' / '1.png')]); w.add_files()
    assert len(P().jobs) == N; return w.statusBar().currentMessage()

@step('นำชีตที่เลือกออก แล้วเพิ่มกลับ')
def _():
    select_sheet(N - 1); answers['question'].append(QMessageBox.Yes); w.remove_selected()
    assert len(P().jobs) == N - 1, len(P().jobs)
    msg = w.statusBar().currentMessage()
    w.import_paths([str(WORK / 'source' / SHEETS[-1])]); assert len(P().jobs) == N
    return msg

@step('ตรวจชีตโหมดมีกรอบ → ปุ่มเปลี่ยนเป็นไม่มีกรอบ')
def _():
    job = select_sheet(0); seen_modes = []
    def run(dialog):
        seen_modes.append((dialog.report['analysis_mode'], bool(dialog.report.get('unframed_suggestion'))))
        if len(seen_modes) == 1:
            assert dialog.report.get('unframed_suggestion'), 'no suggestion on unframed sheet'
            dialog.choose_unframed(); return QDialog.Accepted
        dialog.expected.setValue(EXPECTED); return QDialog.Accepted
    workflow_ui.PreflightDialog.exec = run
    w.inspect_sheet()
    assert seen_modes[0][0] == 'grid' and seen_modes[1][0] == 'unframed', seen_modes
    job = P().job(job.id)
    assert job.overrides.get('analysis_mode') == 'unframed' and job.expected_count == EXPECTED and job.preflight_signature
    return seen_modes

@step('ค่าตั้งต้น: วิธีแยกชีต = ไม่มีกรอบ, ทำพร้อมกัน 2')
def _():
    combo = w.default_form.inputs['analysis_mode']; combo.setCurrentIndex(combo.findData('unframed'))
    w.workers.setValue(2); app.processEvents()
    assert P().defaults.analysis_mode == 'unframed' and P().workers == 2
    return 'ok'

@step('ตรวจชีตทุกแผ่น (จำนวนที่คาดไว้)')
def _():
    workflow_ui.PreflightDialog.exec = lambda d: (d.expected.setValue(EXPECTED), QDialog.Accepted)[1]
    counts = []
    for i in range(N):
        select_sheet(i); w.inspect_sheet(); counts.append(P().jobs[i].expected_count)
    assert counts == [EXPECTED] * N and not seen['warning'], (counts, seen['warning'])
    return counts

@step('ประมวลผลทั้งหมด (ถามโฟลเดอร์ผลลัพธ์ครั้งแรก)')
def _():
    answers['dir'].append(str(WORK / 'out')); w.run_all.click(); wait(w)
    assert all_done() == ['COMPLETED'] * N, all_done()
    assert all(len(j.outputs) == EXPECTED and len(j.cut_outputs) == EXPECTED for j in P().jobs)
    return f'ครบ {N} ชีต × {EXPECTED} ดวง · ' + w.statusBar().currentMessage()

@step('ประมวลผลซ้ำ แล้วกดยกเลิกระหว่างทำ → ทำต่อที่ค้าง')
def _():
    pending_dirs = len(answers['dir']); w.run_all.click()
    assert len(answers['dir']) == pending_dirs, 'asked for output folder again'
    for _ in range(5): app.processEvents()
    w.cancel.click(); wait(w)
    statuses = all_done()
    w.resume.click(); wait(w)
    assert all_done() == ['COMPLETED'] * N, all_done()
    return f'หลังยกเลิก {statuses} → ทำต่อแล้วครบ'

@step('ลองใหม่เฉพาะที่ล้มเหลว')
def _():
    from line_sticker_pipeline.sheet_preflight import preflight_signature
    job = select_sheet(2); job.expected_count = EXPECTED - 1; job.preflight_signature = preflight_signature(P(), job)
    w.run_selected.click(); wait(w)
    assert job.status == 'FAILED', job.status
    failed_note = w.result_note.text().splitlines()[-1][:90]
    job.expected_count = EXPECTED; job.preflight_signature = preflight_signature(P(), job)
    w.retry.click(); wait(w)
    assert job.status == 'COMPLETED' and len(job.outputs) == EXPECTED, job.status
    return 'ล้มเหลวเพราะ: ' + failed_note

@step('ผลลัพธ์: สลับมุมมอง / พื้นหลัง / ขนาดการ์ด / ดูภาพใหญ่')
def _():
    select_sheet(0); w.tabs.setCurrentIndex(1)
    w.output_view.setCurrentIndex(w.output_view.findData('cut')); app.processEvents()
    assert len(w.cards) == EXPECTED and all(Path(c.path).parent.name == 'cut' for c in w.cards)
    w.output_view.setCurrentIndex(w.output_view.findData('canvas')); app.processEvents()
    for i in range(w.background.count() - 1): w.background.setCurrentIndex(i)
    w.card_size.setValue(300); app.processEvents()
    inspection_ui.InspectionDialog.exec = lambda d: seen['dialogs'].append(d.windowTitle()) or 0
    w.cards[0].enlarge()
    return seen['dialogs'][-1]

@step('ดูตัวอย่างสติกเกอร์นี้')
def _():
    sticker_task_ui.ComparisonDialog.exec = lambda d: seen['dialogs'].append(d.windowTitle()) or 0
    w.frame.setValue(1); w.preview_one.click(); wait(w)
    assert 'ดูตัวอย่าง' in seen['dialogs'][-1]; return seen['dialogs'][-1] + ' · ' + w.statusBar().currentMessage()

@step('ประมวลผลสติกเกอร์นี้ใหม่ (ไม่ถามโฟลเดอร์ซ้ำ)')
def _():
    job = P().jobs[0]; before = job.outputs[1]
    w.frame.setValue(2); dirs = len(answers['dir']); w.reprocess_one.click(); wait(w)
    assert len(answers['dir']) == dirs and job.outputs[1] != before and Path(job.outputs[1]).is_file()
    assert w.reprocess_one.isEnabled(), 'reprocess disabled after reprocess'
    return w.statusBar().currentMessage()

@step('แก้ไขภาพ: ยางลบ + บันทึกเป็นฉบับใหม่')
def _():
    job = P().jobs[0]
    def run(dialog):
        from line_sticker_pipeline.paint import PaintStroke
        h, w_ = dialog.session.alpha.shape
        stroke = PaintStroke(dialog.session, [255, 255, 255], 12, 100, 80, True, mode='erase')
        stroke.segment((w_ // 2 - 20, h // 2), (w_ // 2 + 20, h // 2))
        dialog.save(); return QDialog.Accepted if dialog.output else QDialog.Rejected
    mask_editor_ui.MaskDialog.exec = run
    w.edit_result(1)
    assert P().is_manual(job, 1) and job.history, 'manual edit not recorded'
    assert P().review_state(job, 1) == 'UNREVIEWED'
    return w.statusBar().currentMessage()

@step('เทียบประวัติการแก้ไข')
def _():
    w.frame.setValue(1); w.compare_history()
    assert 'เทียบประวัติการแก้ไข' in seen['dialogs'][-1], seen['dialogs'][-1]; return seen['dialogs'][-1]

@step('ประมวลผลใหม่ดวงที่แก้มือ → เตือน และกดไม่')
def _():
    job = P().jobs[0]; before = job.outputs[0]
    w.frame.setValue(1); answers['question'].append(QMessageBox.No); w.reprocess_one.click(); wait(w)
    assert job.outputs[0] == before and 'แก้ด้วยมือ' in seen['question'][-1]
    return 'ไม่ถูกเขียนทับ'

@step('คัดลอกค่าไปยังชีตที่เลือก แล้วกลับไปใช้ค่าตั้งต้น')
def _():
    select_sheet(0); w.frame.setValue(0)
    w.item_form.inputs['fit_margin'].setValue(14); app.processEvents()
    for i in (0, 1): w.tree.topLevelItem(i).setSelected(True)
    answers['question'].append(QMessageBox.Yes); w.apply_selected()
    assert P().jobs[1].overrides.get('fit_margin') == 14, P().jobs[1].overrides
    for i in (0, 1):
        select_sheet(i); answers['question'].append(QMessageBox.Yes); w.reset_target()
    assert 'fit_margin' not in P().jobs[0].overrides and 'fit_margin' not in P().jobs[1].overrides
    return 'คัดลอกและรีเซ็ตได้'

@step('เลือกพื้นหลัง / ป้องกันตัวงาน (ดวงที่ 3)')
def _():
    job = select_sheet(3); w.frame.setValue(3)
    def run(dialog):
        x0, y0, w_, h_ = dialog.session.crops[2] if hasattr(dialog.session, 'crops') else (0, 0, 10, 10)
        dialog.kind.setCurrentIndex(dialog.kind.findData('protect'))
        dialog.pick(w_ // 2, h_ // 2); dialog.update_preview(); return QDialog.Accepted
    guidance_ui.BackgroundDialog.exec = run
    w.pick_background()
    marks = P().effective(P().job(job.id), 3).background_guidance
    assert marks and marks[-1]['kind'] == 'protect', marks
    answers['question'].append(QMessageBox.Yes); w.reset_target(); return f'จุดป้องกัน {len(marks)} จุด แล้วรีเซ็ต'

@step('ลบสีกรอบเฉพาะพื้นที่ (ดวงที่ 2)')
def _():
    job = select_sheet(3); w.frame.setValue(2)
    def run(dialog):
        h, w_ = dialog.crop.shape[:2]
        dialog.sample((w_ // 2, h // 2)); dialog.add_polygon([[2, 2], [30, 2], [30, 30], [2, 30]])
        dialog.save_rules(); return QDialog.Accepted if hasattr(dialog, 'result_rules') else QDialog.Rejected
    workflow_ui.CleanupDialog.exec = run
    w.scoped_cleanup()
    rules = P().effective(P().job(job.id), 2).scoped_cleanup
    assert rules, 'no rule saved'
    answers['question'].append(QMessageBox.Yes); w.reset_target(); return f'กฎ {len(rules)} ข้อ แล้วรีเซ็ต'

@step('บันทึกค่าของเป้าหมายนี้ / โหลดค่าที่บันทึกไว้')
def _():
    job = select_sheet(4); w.frame.setValue(0)
    w.item_form.inputs['fit_margin'].setValue(16); app.processEvents()
    preset = WORK / 'presets' / 'sheet5.json'; answers['save'].append(str(preset)); w.save_target_preset()
    assert preset.is_file(); answers['question'].append(QMessageBox.Yes); w.reset_target()
    other = select_sheet(3); answers['open'].append(str(preset)); w.load_preset()
    other = P().job(other.id)
    assert other.overrides.get('fit_margin') == 16, other.overrides.get('fit_margin')
    answers['question'].append(QMessageBox.Yes); w.reset_target(); return 'บันทึกและโหลดได้'

@step('ทำต่อที่ค้าง (หลังเปลี่ยนค่า)')
def _():
    from line_sticker_pipeline.sheet_preflight import preflight_signature
    stale = [Path(j.source).name for j in P().jobs if j.preflight_signature and j.preflight_signature != preflight_signature(P(), j)]
    detail = {Path(j.source).name: (j.overrides, j.frames) for j in P().jobs if Path(j.source).name in stale}
    answers['question'].append(QMessageBox.Yes)  # sticker 01 has a manual edit: confirm reprocess
    w.resume.click(); wait(w)
    assert 'แก้ด้วยมือ' in seen['question'][-1]
    assert all_done() == ['COMPLETED'] * N, (all_done(), stale, detail); return 'เตือนเรื่องงานแก้มือก่อน แล้วครบ'

@step('บันทึกโปรเจกต์ / เปิดโปรเจกต์')
def _():
    path = WORK / 'e2e-project.json'; answers['save'].append(str(path))
    assert w.save_project() and path.is_file()
    saved = w.statusBar().currentMessage()
    before = [(j.source, list(j.outputs)) for j in P().jobs]
    answers['open'].append(str(path)); w.open_project()
    assert [(j.source, list(j.outputs)) for j in P().jobs] == before and not w.dirty
    return saved + ' · ' + w.statusBar().currentMessage()

@step('ส่งออกก่อนอนุมัติ (ต้องถูกบล็อกโดยไม่ถามโฟลเดอร์)')
def _():
    dirs = len(answers['dir']); w.export_results()
    assert len(answers['dir']) == dirs and seen['warning'], seen['warning']
    return seen['warning'][-1].replace('\n', ' ')[:140]

@step('อนุมัติทุกดวง แล้วส่งออก PNG ที่อนุมัติ')
def _():
    answers['dir'].clear()
    for i in range(N):
        select_sheet(i)
        for frame in range(1, EXPECTED + 1): w.review_result(frame, 'APPROVED')
    assert all(P().review_state(j, f) == 'APPROVED' for j in P().jobs for f in range(1, EXPECTED + 1))
    answers['dir'].append(str(WORK / 'export')); w.export_results()
    exported = [p for p in (WORK / 'export').iterdir() if p.name.startswith('reviewed-')]
    assert exported, seen['warning']
    manifest = json.loads((exported[0] / 'manifest.json').read_text(encoding='utf-8'))
    pngs = len(list((exported[0] / 'stickers-370x320').glob('*.png'))); cuts = len(list((exported[0] / 'stickers-cut').glob('*.png')))
    assert len(manifest['items']) == N * EXPECTED and pngs == N * EXPECTED and cuts == N * EXPECTED
    return f'{pngs} พร้อมใช้ + {cuts} ตัดตามรูป · ' + w.statusBar().currentMessage()[:60]

@step('เตรียมผืนภาพ → ส่งออกชุด PNG ใหม่')
def _():
    select_sheet(0)
    def run(dialog):
        dialog.scope.setCurrentIndex(dialog.scope.findText('ทุกชีตที่เปิดใช้งาน · ผลปัจจุบัน'))
        answers['dir'].clear(); answers['dir'].append(str(WORK / 'canvas')); dialog.export()
        end = time.monotonic() + 300
        while dialog.worker and dialog.worker.isRunning() and time.monotonic() < end:
            app.processEvents(); time.sleep(0.02)
        app.processEvents(); seen['dialogs'].append(dialog.status.text()); return 0
    canvas_ui.CanvasDialog.exec = run
    w.prepare_canvas()
    made = [p for p in (WORK / 'canvas').rglob('*.png')]
    assert len(made) >= N * EXPECTED, (len(made), seen['dialogs'][-1])
    return f'{len(made)} ไฟล์ · ' + seen['dialogs'][-1].splitlines()[0][:70]

@step('เปิดโฟลเดอร์ผลลัพธ์ / คู่มือ F1 / ตัวอย่างพรอมป์ต์ / เกี่ยวกับโปรแกรม')
def _():
    select_sheet(0); w.open_output()
    w.open_user_document('USER_MANUAL_TH'); w.open_user_document('STICKER_PROMPTS_TH')
    assert all(Path(u).exists() for u in seen['urls'][-3:]), seen['urls'][-3:]
    about_ui.AboutDialog.exec = lambda d: seen['dialogs'].append(d.windowTitle()) or 0
    w.show_about()
    return [Path(u).name for u in seen['urls'][-3:]] + [seen['dialogs'][-1]]

@step('ปิดโปรแกรมเมื่อมีงานยังไม่บันทึก (ถามก่อน)')
def _():
    w.mark_dirty(); answers['question'].append(QMessageBox.Cancel)
    from PySide6.QtGui import QCloseEvent
    event = QCloseEvent(); w.closeEvent(event)
    assert not event.isAccepted() and 'บันทึก' in seen['question'][-1]
    answers['question'].append(QMessageBox.Discard); event = QCloseEvent(); w.closeEvent(event)
    assert event.isAccepted(); return 'ถามก่อนปิดถูกต้อง'

(WORK / 'report.json').write_text(json.dumps({'results': results, 'warnings_seen': seen['warning']}, ensure_ascii=False, indent=2), encoding='utf-8')
ok = sum(r['ok'] for r in results); print(f'\n{ok}/{len(results)} passed')
