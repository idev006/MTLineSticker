"""Thai wording shared by the Desktop UI.

Internal values (job statuses, review states, config keys) stay in English;
only what the user reads is translated here. Numbers are always Arabic digits:
the application locale is QLocale.C (see locale_ui).
"""
import re
from pathlib import Path

STATUS_TEXT = {
    'READY': 'พร้อม', 'QUEUED': 'รอคิว', 'RUNNING': 'กำลังประมวลผล', 'COMPLETED': 'เสร็จแล้ว',
    'FAILED': 'ล้มเหลว', 'STALE': 'ค่าเปลี่ยน ต้องประมวลผลใหม่', 'CANCELLED': 'ยกเลิกแล้ว',
    'INTERRUPTED': 'ถูกขัดจังหวะ',
}
# Short labels for the sheet list column.
SHEET_STATE_TEXT = {
    'COMPLETED': 'รอตรวจ', 'RUNNING': 'กำลังทำ', 'READY': 'พร้อม', 'FAILED': 'ล้มเหลว',
    'STALE': 'ค่าเปลี่ยน', 'CANCELLED': 'ยกเลิก', 'QUEUED': 'รอคิว', 'INTERRUPTED': 'ถูกขัดจังหวะ',
}
PAIR_TEXT = {'SYNCED': 'ครบคู่', 'EMPTY': 'ยังไม่มีผล'}
AI_MODE_TEXT = {'on': 'เปิด', 'auto': 'อัตโนมัติ', 'off': 'ปิด'}
ANALYSIS_MODE_TEXT = {'unframed': 'ไม่มีกรอบ', 'grid': 'มีกรอบ'}
AI_STATUS_TEXT = {'not_requested': 'ไม่ได้ส่งตรวจ', 'advisory': 'ได้คำแนะนำ', 'unavailable': 'ใช้งานไม่ได้',
                  'failed': 'ล้มเหลว', 'ok': 'ได้คำแนะนำ'}
AI_REASON_TEXT = {'AI mode is Off': 'ปิดตัวช่วย AI อยู่', 'Auto triggers were not met': 'ไม่เข้าเงื่อนไขส่งตรวจอัตโนมัติ'}
AI_TRIGGER_TEXT = {'mode_on': 'เปิดตัวช่วยไว้', 'local_status_not_ok': 'ผลวิเคราะห์ในเครื่องไม่ผ่าน',
                   'border_uniformity_below_0.90': 'ขอบชีตสม่ำเสมอต่ำกว่า 0.90', 'candidate_overlap': 'ขอบเขตซ้อนกัน',
                   'inferred_grid_frame': 'มีกรอบที่สร้างจากข้างเคียง', 'ambiguous_pixels_at_least_500': 'พิกเซลไม่แน่ใจตั้งแต่ 500'}

# Qt's own button and dialog texts (no Thai catalogue ships with PySide6).
QT_TEXT = {
    'OK': 'ตกลง', '&OK': 'ตกลง', 'Cancel': 'ยกเลิก', '&Cancel': 'ยกเลิก',
    'Yes': 'ใช่', '&Yes': 'ใช่', 'No': 'ไม่', '&No': 'ไม่',
    'Save': 'บันทึก', '&Save': 'บันทึก', 'Discard': 'ไม่บันทึก', '&Discard': 'ไม่บันทึก',
    "Don't Save": 'ไม่บันทึก', 'Close': 'ปิด', '&Close': 'ปิด', 'Apply': 'ใช้', '&Apply': 'ใช้',
    'Yes to &All': 'ใช่ทั้งหมด', 'N&o to All': 'ไม่ทั้งหมด', 'Abort': 'ยุติ', 'Retry': 'ลองใหม่',
    'Ignore': 'ข้าม', 'Help': 'ช่วยเหลือ', 'Reset': 'รีเซ็ต', 'Restore Defaults': 'คืนค่าเริ่มต้น',
    'Show Details...': 'แสดงรายละเอียด...', 'Hide Details...': 'ซ่อนรายละเอียด...',
    'Select Color': 'เลือกสี', '&Basic colors': 'สีพื้นฐาน', '&Custom colors': 'สีที่กำหนดเอง',
    '&Add to Custom Colors': 'เพิ่มในสีที่กำหนดเอง', '&Pick Screen Color': 'ดูดสีจากหน้าจอ',
    'Hu&e:': 'เฉดสี:', '&Sat:': 'ความสด:', '&Val:': 'ความสว่าง:', '&Red:': 'แดง:', '&Green:': 'เขียว:',
    'Bl&ue:': 'น้ำเงิน:', 'A&lpha channel:': 'ความทึบ:', '&HTML:': 'HTML:',
}


def status_text(status):
    return STATUS_TEXT.get(status, status)


def sheet_state_text(status):
    return SHEET_STATE_TEXT.get(status, status_text(status))


def pair_text(state):
    return PAIR_TEXT.get(state, 'ไฟล์พร้อมใช้และตัดตามรูปไม่ครบคู่' if state else state)


def revision_label(index, record):
    """'1: แก้ด้วยมือ · 2026-11-30 15:56' style label for a history entry."""
    kind = 'แก้ด้วยมือ' if record.get('manual') else 'ผลจากโปรแกรม'
    path = Path(record['output'])
    try:
        import time
        when = time.strftime('%Y-%m-%d %H:%M', time.localtime(path.stat().st_mtime))
    except OSError:
        when = 'ไม่พบไฟล์'
    return f'{index + 1}: {kind} · {when} · {path.parent.name[:8]}'


def install_qt_thai(app):
    """Translate Qt's built-in button/dialog texts to Thai. Returns the translator."""
    from PySide6.QtCore import QTranslator

    class ThaiQtTranslator(QTranslator):
        def translate(self, context, source, disambiguation=None, n=-1):
            # None (not '') lets Qt fall back to its own text for anything unlisted.
            return QT_TEXT.get(source)

        def isEmpty(self):
            return False

    translator = ThaiQtTranslator(app)
    app.installTranslator(translator)
    return translator

# Image editor tools: internal name -> label.
TOOL_TEXT = {
    'Select area': 'เลือกสีต้นทาง', 'Lasso': 'บ่วงบาศ', 'Polygon': 'หลายเหลี่ยม', 'Pen': 'ปากกา',
    'Pan': 'เลื่อนภาพ', 'Paint': 'ระบายสี', 'Pick paint color': 'ดูดสีมาระบาย', 'Erase': 'แปรงลบ',
    'Restore': 'แปรงคืนค่า', 'Source': 'คืนจากต้นฉบับ',
}

UNFRAMED_STATUS_TEXT = {'ok': 'ผ่าน', 'review_required': 'ต้องตรวจ', 'uncertain_background': 'พื้นชีตไม่สม่ำเสมอ',
                       'light_background': 'พื้นชีตสีอ่อนเกินไป'}

# Messages produced by the processing layer stay English in reports and tests;
# they are translated only when shown. Unknown text is shown unchanged.
_MESSAGES = [
    (r'Technical checks passed; visual review required', 'ผ่านการตรวจทางเทคนิค ต้องตรวจด้วยตา'),
    (r'Completed; inspect reconstructed frame\(s\): (.+)\. Visual review required\.', r'เสร็จแล้ว ตรวจกรอบที่สร้างจากตำแหน่งข้างเคียง: \1 ต้องตรวจด้วยตา'),
    (r'Waiting for a worker', 'รอคิวประมวลผล'),
    (r'Processing sheet; cancellation waits for this sheet to finish safely', 'กำลังประมวลผลชีต ถ้ากดยกเลิก จะรอให้ชีตนี้เสร็จก่อนอย่างปลอดภัย'),
    (r'Cancelled before starting; use Resume pending', 'ยกเลิกก่อนเริ่ม ใช้ ทำต่อที่ค้าง เพื่อประมวลผลต่อ'),
    (r'processing cancelled by user', 'ผู้ใช้ยกเลิกการประมวลผล'),
    (r'Cancelled; saved draft was not applied', 'ยกเลิกแล้ว ไม่ได้ใช้ฉบับร่างที่บันทึกไว้'),
    (r'Cancelled', 'ยกเลิกแล้ว'),
    (r'(.+): current run is ([A-Z]+); rerun and review before export', lambda m: f'{m[1]}: สถานะปัจจุบันคือ {status_text(m[2])} ต้องประมวลผลและตรวจก่อนส่งออก'),
    (r'Run every enabled sheet before export', 'ต้องประมวลผลทุกชีตที่เปิดใช้งานก่อนส่งออก'),
    (r'(.+): expected (\d+) stickers, found (\d+)', r'\1: คาดไว้ \2 ดวง แต่พบ \3 ดวง'),
    (r'(.+): prepared/cut outputs are not synchronized; reprocess the sheet', r'\1: ไฟล์พร้อมใช้และตัดตามรูปไม่ครบคู่ ให้ประมวลผลชีตใหม่'),
    (r'Sheet source changed; reimport and review', 'ไฟล์ชีตต้นฉบับเปลี่ยนไป ให้นำเข้าใหม่และตรวจอีกครั้ง'),
    (r'(.+) sticker (\d+): review required', r'\1 สติกเกอร์ \2: ยังไม่ได้อนุมัติ'),
    (r'Output validation failed', 'ไฟล์ผลลัพธ์ไม่ผ่านการตรวจ'),
    (r'No enabled reviewed outputs', 'ไม่มีผลลัพธ์ที่อนุมัติแล้วในชีตที่เปิดใช้งาน'),
    (r'Output pair changed during export', 'ไฟล์คู่เปลี่ยนระหว่างส่งออก'),
    (r'Analysis mode and AI mode apply to a whole sheet, not an individual sticker', 'วิธีแยกชีตและโหมด AI ตั้งได้ทั้งชีตเท่านั้น ตั้งรายดวงไม่ได้'),
    (r'Settings changed during rendering; result was not applied', 'ค่าเปลี่ยนระหว่างประมวลผล จึงไม่ได้ใช้ผลนี้'),
    (r'Run the whole sheet first; Preview is available before that', 'ต้องประมวลผลทั้งชีตก่อน (ดูตัวอย่างได้ก่อนประมวลผล)'),
    (r'Run the whole sheet first', 'ต้องประมวลผลทั้งชีตก่อน'),
    (r'Selected output changed; reopen editor', 'ไฟล์ที่เลือกเปลี่ยนไป ให้เปิดตัวแก้ภาพใหม่'),
    (r'Edited output failed validation', 'ภาพที่แก้ไม่ผ่านการตรวจ'),
    (r'No output to review', 'ยังไม่มีผลลัพธ์ให้ตรวจ'),
    (r'Technical checks failed', 'ไม่ผ่านการตรวจทางเทคนิค'),
    (r'Source changed since import\. Remove and re-add the sheet, then resample\.', 'ไฟล์ต้นฉบับเปลี่ยนหลังนำเข้า ให้นำชีตออกแล้วเพิ่มใหม่ จากนั้นเก็บตัวอย่างสีใหม่'),
    (r'Source changed; reimport the sheet', 'ไฟล์ต้นฉบับเปลี่ยน ให้นำเข้าชีตใหม่'),
    (r'Cannot decode source', 'อ่านไฟล์ต้นฉบับไม่ได้'),
    (r'(\d+) stickers failed technical validation', r'สติกเกอร์ \1 ดวงไม่ผ่านการตรวจทางเทคนิค'),
    (r'Select at least one enabled sheet', 'เลือกชีตที่เปิดใช้งานอย่างน้อยหนึ่งชีต'),
    (r'Select a sticker number, not Whole sheet', 'เลือกหมายเลขสติกเกอร์ ไม่ใช่ทั้งชีต'),
    (r'Unframed analysis requires review: (.+)', r'การวิเคราะห์แบบไม่มีกรอบต้องตรวจ: \1'),
    (r'Sticker number not present in sheet', 'ไม่มีสติกเกอร์หมายเลขนี้ในชีต'),
    (r'Frame count changed; run the whole sheet', 'จำนวนกรอบเปลี่ยน ให้ประมวลผลทั้งชีต'),
    (r'Technical validation failed: (.+)', r'ไม่ผ่านการตรวจทางเทคนิค: \1'),
    (r'No frames detected', 'ไม่พบกรอบ'),
    (r'Expected (\d+) stickers; detected (\d+)\. Inspect the sheet before processing\.', r'คาดไว้ \1 ดวง แต่ตรวจพบ \2 ดวง ให้ตรวจชีตก่อนประมวลผล'),
    (r'Expected (\d+) stickers; detected (\d+)', r'คาดไว้ \1 ดวง แต่ตรวจพบ \2 ดวง'),
    (r'Sticker (\d+): frame reconstructed from neighboring grid evidence; inspect before processing\.', r'สติกเกอร์ \1: กรอบสร้างจากตำแหน่งข้างเคียง ให้ตรวจก่อนประมวลผล'),
    (r'Sticker (\d+): unusual frame area; inspect artwork and detection\.', r'สติกเกอร์ \1: ขนาดกรอบผิดปกติ ให้ตรวจตัวงานและการตรวจจับ'),
    (r'Sticker (\d+): possible sheet colour left inside \((\d+) pixels\); inspect before approving\.', r'สติกเกอร์ \1: อาจมีสีพื้นชีตค้างอยู่ด้านใน (\2 พิกเซล) ให้ดูก่อนอนุมัติ'),
    (r'Sticker (\d+): overlapping detected frames\.', r'สติกเกอร์ \1: กรอบที่ตรวจพบซ้อนกัน'),
    (r'Sticker (\d+): (\d+) opaque crop-edge pixels; inspect magenta markers \(frame ink or artwork\)\.', r'สติกเกอร์ \1: มีพิกเซลทึบที่ขอบครอป \2 จุด ให้ตรวจเครื่องหมายสีบานเย็น (อาจเป็นหมึกกรอบหรือตัวงาน)'),
    (r'Sticker (\d+): possible alpha haze \((\d+) pixels before Protect\); inspect Preview\.', r'สติกเกอร์ \1: อาจมีฝ้าความทึบต่ำ (\2 พิกเซลก่อนป้องกัน) ให้ดูตัวอย่าง'),
    (r'Sticker (\d+): alpha haze inspection lacks an opaque foreground core; inspect Preview\.', r'สติกเกอร์ \1: ตรวจฝ้าไม่ได้เพราะไม่มีแกนตัวงานที่ทึบ ให้ดูตัวอย่าง'),
    (r'Sticker (\w+): migrated sheet-only settings (.+); set these on the whole sheet\.', r'สติกเกอร์ \1: ย้ายค่าที่ตั้งได้เฉพาะทั้งชีต (\2) ออกแล้ว ให้ตั้งที่ทั้งชีตแทน'),
    (r'Sticker (\d+): (.+)', lambda m: f'สติกเกอร์ {m[1]}: {thai_message(m[2])}'),
    (r'Sheet border is not sufficiently uniform \(([\d.]+); minimum 0\.72\)', r'ขอบชีตสีไม่สม่ำเสมอพอ (\1 ต้องไม่ต่ำกว่า 0.72)'),
    (r'No sticker regions detected', 'ไม่พบบริเวณสติกเกอร์'),
    (r'Sheet background is too close to white; white die-cut borders would be removed',
     'พื้นชีตเป็นสีขาวหรือสีอ่อนเกินไป ขอบขาวของสติกเกอร์จะถูกลบไปด้วย ให้สร้างชีตใหม่บนพื้นสีสด เช่น เขียวหรือชมพูเข้ม'),
    (r'Detected sticker bounds overlap', 'ขอบเขตสติกเกอร์ที่ตรวจพบซ้อนกัน'),
    (r'Visible alpha outside detected stickers exceeds 2%; inspect the source', 'มีพิกเซลที่มองเห็นอยู่นอกสติกเกอร์เกิน 2% ให้ตรวจต้นฉบับ'),
    (r'Selection requires at least three finite points', 'พื้นที่เลือกต้องมีอย่างน้อย 3 จุด'),
    (r'Selection requires an enclosed area', 'พื้นที่เลือกต้องเป็นรูปปิดที่มีพื้นที่'),
    (r'Output changed externally; reopen editor', 'ไฟล์ถูกเปลี่ยนจากภายนอก ให้เปิดตัวแก้ภาพใหม่'),
    (r'Cannot save: (.+)', r'บันทึกไม่ได้: \1'),
    (r'Background removal disabled', 'ปิดการลบพื้นหลัง'),
    (r'Explicit background removal', 'ลบพื้นหลังตามที่ตั้งไว้'),
    (r'Existing alpha preserved; inspect remaining background visually', 'คงความโปร่งใสเดิมไว้ ให้ตรวจพื้นหลังที่เหลือด้วยตา'),
    (r'Uniform non-white border background detected', 'พบพื้นหลังสีเรียบที่ไม่ใช่สีขาวรอบขอบ'),
    (r'Uncertain background: pixels preserved; select Remove bg and sample color if needed', 'ไม่แน่ใจว่าพื้นหลังคือส่วนไหน จึงเก็บพิกเซลไว้ ถ้าต้องการให้เลือก ลบพื้นหลัง แล้วเก็บตัวอย่างสี'),
]
_HAZE = ('ฝ้าพื้นหลังเป็นการประเมินโดยประมาณ ตัวงานโปร่งแสงที่แยกออกมาอาจถูกลบด้วย '
         'ใช้การป้องกันและเทียบพิกเซลต้นฉบับ ฝ้าในแถบกันหรือฝ้าที่ถูกล้อมไว้อาจยังเหลือ')
_MESSAGES += [
    (r'unframed analysis blocked \((.+?)\): (.+)', lambda m: f'การวิเคราะห์แบบไม่มีกรอบหยุดไว้ ({thai_message(m[1])}): {m[2]}'),
    (r'Possible background haze is heuristic\..*', _HAZE),
    (r'No reliable opaque foreground core; cleanup skipped\..*', 'ไม่มีแกนตัวงานที่ทึบพอ จึงไม่ลบฝ้า ' + _HAZE),
]
_MESSAGES += [
    (r'OpenRouter review failed: (.+)', lambda m: 'OpenRouter ตรวจไม่สำเร็จ: ' + thai_message(m[1])),
    (r'OpenRouter is not set up', 'ยังไม่ได้ตั้งค่า OpenRouter กด ตั้งค่า OpenRouter… ในแท็บ ชีต'),
    (r'Enter an OpenRouter API key', 'ยังไม่ได้ใส่ API key'),
    (r'The API key contains spaces or unsupported characters', 'key มีช่องว่างหรืออักขระที่ใช้ไม่ได้ ให้คัดลอกใหม่ทั้งบรรทัด'),
    (r'Enter a model as provider/model', 'ชื่อโมเดลต้องเป็นแบบ ผู้ให้บริการ/ชื่อโมเดล เช่น google/gemini-3.5-flash-lite'),
    (r'OpenRouter rejected the API key', 'key ไม่ถูกต้องหรือถูกยกเลิกแล้ว'),
    (r'The OpenRouter account has no credit left', 'เครดิตในบัญชี OpenRouter หมด'),
    (r'The OpenRouter model is not available', 'โมเดลนี้ใช้ไม่ได้แล้ว เลือกโมเดลอื่นใน ตั้งค่า OpenRouter…'),
    (r'OpenRouter is busy or the request limit was reached', 'OpenRouter ไม่ว่างหรือเรียกเกินจำนวนที่กำหนด ลองใหม่ภายหลัง'),
    (r'Could not reach OpenRouter; check the internet connection', 'ติดต่อ OpenRouter ไม่ได้ ตรวจอินเทอร์เน็ต'),
    (r'OpenRouter sent an unreadable answer', 'OpenRouter ส่งคำตอบที่อ่านไม่ได้'),
    (r'OpenRouter sent an empty answer', 'โมเดลไม่ส่งคำตอบ ลองใหม่หรือเลือกโมเดลอื่น'),
    (r'OpenRouter error (.+)', r'OpenRouter แจ้งข้อผิดพลาด: \1'),
]
_COMPILED = [(re.compile(pattern + r'\Z', re.S), template) for pattern, template in _MESSAGES]


def thai_message(text):
    """Thai for a known processing message; multi-line text is translated per line."""
    if not isinstance(text, str) or not text:
        return text
    if '\n' in text:
        return '\n'.join(thai_message(line) for line in text.split('\n'))
    stripped = text.strip()
    for pattern, template in _COMPILED:
        match = pattern.match(stripped)
        if match:
            return template(match) if callable(template) else match.expand(template)
    return text

HAZE_STATUS_TEXT = {
    'no_alpha': 'ไม่มีช่องความโปร่งใส', 'no_low_alpha': 'ไม่พบพิกเซลความทึบต่ำ',
    'insufficient_foreground': 'ตัวงานทึบน้อยเกินไปที่จะตรวจ', 'possible_haze': 'อาจมีฝ้า',
    'cleaned_review_required': 'ลบฝ้าแล้ว ต้องตรวจด้วยตา',
}


def wrapped_label(text):
    """QLabel that wraps; Thai hints are long and must not widen dialogs."""
    from PySide6.QtWidgets import QLabel
    label = QLabel(text); label.setWordWrap(True)
    return label
