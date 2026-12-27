from PIL import Image
from PySide6.QtWidgets import QApplication, QRadioButton
from types import SimpleNamespace

from line_sticker_pipeline.batch_ui import BatchWindow, ResultCard, analysis_summary, result_note_text


def test_result_review_status_uses_exclusive_visible_radio_choices(tmp_path):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'sticker.png'
    Image.new('RGBA',(24,24),(255,0,0,255)).save(path)
    card=ResultCard(path,1,'#FFFFFF')
    emitted=[]
    card.reviewRequested.connect(lambda frame,state:emitted.append((frame,state)))
    try:
        assert set(card.review_buttons)=={'UNREVIEWED','NEEDS_FIX','APPROVED'}
        assert all(isinstance(option,QRadioButton) for option in card.review_buttons.values())
        assert card.review_buttons['UNREVIEWED'].isChecked()

        card.review_buttons['APPROVED'].click(); app.processEvents()
        assert card.review_buttons['APPROVED'].isChecked()
        assert sum(option.isChecked() for option in card.review_buttons.values())==1
        assert emitted==[(1,'APPROVED')]

        card.set_review_state('NEEDS_FIX')
        assert card.review_buttons['NEEDS_FIX'].isChecked()
        assert sum(option.isChecked() for option in card.review_buttons.values())==1
        assert emitted==[(1,'APPROVED')]
    finally:
        card.close()


def test_analysis_summary_displays_advisory_usage_and_trigger_without_secrets():
    text=analysis_summary({'mode':'unframed','status':'ok','ai_review':{
        'status':'advisory','mode':'auto','trigger_reasons':['ambiguous_pixels_at_least_500'],
        'response':'Count looks correct','model':'vendor/model','latency_seconds':1.25,
        'usage':{'total_tokens':25,'cost':0.0002},'api_key':'must-not-appear'}})
    assert 'การวิเคราะห์: ไม่มีกรอบ · ผ่าน' in text and 'OpenRouter: ได้คำแนะนำ (โหมด อัตโนมัติ)' in text
    assert 'พิกเซลไม่แน่ใจตั้งแต่ 500' in text and '25 โทเคน' in text
    assert '0.0002' in text and 'Count looks correct' in text and 'vendor/model' in text
    assert 'must-not-appear' not in text


def test_failed_result_note_explains_local_block_before_ai_advice():
    job=SimpleNamespace(status='FAILED',outputs=[],cut_outputs=[],
        error='unframed analysis blocked (Expected 8 stickers; detected 7): sheet.png; OpenRouter advisory: {"count": 8}',
        analysis_report={'mode':'unframed','status':'review_required','region_count':7,
            'expected_count':8,'reason':'Expected 8 stickers; detected 7',
            'ai_review':{'status':'advisory','mode':'on','response':'{"count": 8}'}})
    note=result_note_text(job)
    assert 'สาเหตุที่ล้มเหลว: การวิเคราะห์แบบไม่มีกรอบหยุดไว้ (คาดไว้ 8 ดวง แต่ตรวจพบ 7 ดวง)' in note
    assert 'การวิเคราะห์: ไม่มีกรอบ · ต้องตรวจ' in note
    assert 'ตรวจพบ: 7 บริเวณสติกเกอร์ · ที่คาดไว้: 8' in note
    assert note.count('OpenRouter advisory:') == 0
    assert note.count('คำแนะนำเท่านั้น') == 1
    assert 'ไม่ได้สร้างไฟล์ใด ให้กด ตรวจชีต / จำนวนที่คาดไว้ ก่อนลองใหม่' in note


def test_results_can_collapse_and_expand_system_details(tmp_path):
    app=QApplication.instance() or QApplication([])
    source=tmp_path/'sheet.png'
    Image.new('RGB',(40,40),(255,0,210)).save(source)
    window=BatchWindow()
    try:
        window.project.add_files([source])
        job=window.project.jobs[0]
        job.status='COMPLETED'
        job.analysis_report={'mode':'unframed','status':'ok','region_count':8,
            'ai_review':{'status':'advisory','mode':'on','response':'Long advisory text'}}
        window.refresh_tree()
        window.tree.setCurrentItem(window.tree.topLevelItem(0))
        window.tabs.setCurrentIndex(1)
        window.show(); app.processEvents()

        assert 'เสร็จแล้ว' in window.result_note.text()
        assert 'Long advisory text' not in window.result_note.text()
        assert window.system_details.isHidden()
        assert window.system_details_toggle.text()=='แสดงรายละเอียดระบบ'

        window.system_details_toggle.click(); app.processEvents()
        assert window.system_details.isVisible()
        assert 'Long advisory text' in window.system_details.toPlainText()
        assert window.system_details_toggle.text()=='ซ่อนรายละเอียดระบบ'

        window.system_details_toggle.click(); app.processEvents()
        assert window.system_details.isHidden()
        assert window.system_details_toggle.text()=='แสดงรายละเอียดระบบ'
    finally:
        window.dirty=False
        window.close()
