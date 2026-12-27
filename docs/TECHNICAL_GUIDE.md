# คู่มือทางเทคนิค MT LINE Sticker Studio

Developer: MT (Masteriii) · ปรับปรุง 2026-12-27 · ใช้กับ `main` ตั้งแต่ `3293ab0`

คู่มือนี้สำหรับผู้ดูแลและผู้พัฒนาโปรแกรม อธิบายว่าโปรแกรมทำงานอย่างไร เก็บข้อมูลไว้ที่ไหน ตรวจและออกรุ่นอย่างไร ผู้ใช้ทั่วไปอ่าน [คู่มือการใช้งาน](user/USER_MANUAL_TH.md) และ [คู่มือการติดตั้ง](user/INSTALL_TH.md) ส่วน AI หรือผู้พัฒนาที่รับงานต่ออ่าน [AI_HANDOFF.md](../AI_HANDOFF.md) ก่อน

## 1. ภาพรวม

| เรื่อง | ค่า |
|---|---|
| ภาษาและไลบรารี | Python 3.12–3.14 (ใช้ 3.14), PySide6 (Qt 6), OpenCV, NumPy |
| แพ็กเกจ | `engine/` ชื่อ `mt-line-sticker-studio` เวอร์ชันใน `engine/pyproject.toml` (ตอนนี้ 0.3.1) |
| โค้ด | `engine/src/line_sticker_pipeline/` |
| เทสต์ | `engine/tests/` (pytest) |
| ระบบที่รองรับ | Windows 64 บิตเท่านั้น (ตัวเปิดโปรแกรมเป็น .bat + PowerShell 5.1) |
| การแจกจ่าย | ซอร์สโค้ด + `Start.bat` ไม่มี EXE ไม่ใช้ PyInstaller |
| หน้าจอ | ภาษาไทยทั้งหมด ตัวเลข 0–9 เสมอ (`QLocale.C`) ธีมตาม Windows |

ทางเข้าโปรแกรม (`[project.scripts]`):

| คำสั่ง | โมดูล | ใช้ทำอะไร |
|---|---|---|
| `mt-line-sticker-desktop` | `ui:main` | หน้าต่างโปรแกรม (Start.bat เรียกตัวนี้) |
| `mt-line-sticker-batch` | `batch_cli:main` | ประมวลผลโปรเจกต์ที่บันทึกไว้จากบรรทัดคำสั่ง |
| `mt-line-sticker` | `cli:main` | ไปป์ไลน์รุ่นเดิมแบบโฟลเดอร์เดียว |

## 2. การไหลของงาน

```
Start.bat → studio_launcher.ps1 → .venv\Scripts\pythonw.exe -m line_sticker_pipeline.ui
  ui.main()            ติดตั้งตัวแปลภาษา Qt, ตัวจับข้อผิดพลาด, เปิด BatchWindow, ถามกู้งาน
  BatchWindow          (batch_ui) รายการชีต แผงตั้งค่า ผลลัพธ์ การตรวจ การส่งออก
  ตรวจชีต               workflow_ui + sheet_preflight → ผลตรวจผูกกับลายเซ็นค่า (preflight_signature)
  ประมวลผล              BatchWorker (QThread) คัดลอกโปรเจกต์ → run_project → process แยกต่อชีต (spawn)
     StickerEngine     (engine) หากรอบหรือรูปทรง → ครอป → ลบพื้นหลัง → ล้างขอบ → ผืนภาพ 370×320 + ตัดตามรูป
  ตรวจผล               การ์ดผลลัพธ์, ดูตัวอย่าง (sticker_task_ui), แก้ไขภาพ (mask_editor_ui)
  ส่งออก                review_export → reviewed-วันที่_เวลา/
```

Engine เป็นเจ้าของการตัดสินใจเรื่องพิกเซลทั้งหมด หน้าจอห้ามข้ามด่านของ Engine ได้แก่ จำนวนดวง กรอบซ้อน แฮชไฟล์ต้นฉบับ และผลตรวจชีตก่อนประมวลผล

## 3. โหมดแยกชีต

**มีกรอบ (Grid)** หากรอบสี่เหลี่ยม (`frame_detection`, `frame_geometry`) แล้วครอปตามวิธีตัดกรอบ (`frame_cleanup`, [FRAME_CUT_METHODS](architecture/FRAME_CUT_METHODS.md)) ลบพื้นหลังตามโหมด (`background_mode`, `background`) และล้างกรอบสี เศษกรอบ ป้ายมุม (`corner_cleanup`)

**ไม่มีกรอบ (Unframed)** `unframed_detection` แยกรูปทรงจากพื้นชีตสีเรียบ แล้ว `edge_unmix` ล้างสีพื้นที่ผสมอยู่ในแถบ 3 px ที่ขอบ กฎที่วัดจากชุดจริงอยู่ใน AI_HANDOFF หัวข้อ "Unframed quality rules" ห้ามผ่อนกฎเหล่านี้โดยไม่มีหลักฐานจากชุดจริง

สถานะการวิเคราะห์ที่หยุดชีต: `review_required` (ไม่มั่นใจหรือจำนวนไม่ตรง), `light_background` (พื้นชีตห่างจากขาวไม่เกิน `NEAR_BACKGROUND` = 72 ทุกช่องสี)

**ด่านป้องกันงานเสีย**
- จำนวนที่คาดไว้ไม่ตรง → ไม่สร้างผลและส่งออกไม่ได้ ชีตใหม่ได้ `expected_count` จากค่า `expected_count` ของโปรเจกต์ (เริ่ม 8)
- `update()` / `set_defaults()` ตั้ง STALE เฉพาะเมื่อ render key ของผลเปลี่ยน (`_keys`, `_mark_changed`)
- ไฟล์ต้นฉบับเปลี่ยน → แฮชไม่ตรง → หยุด
- ประมวลผลซ้ำไม่ทับผลเดิม และไม่เล่นซ้ำงานแก้มือ

## 4. แผนที่โมดูล

| เรื่อง | โมดูล |
|---|---|
| ทางเข้า, ตัวแปลภาษา, `--smoke-test` | `ui.py` |
| หน้าต่างหลัก ผลลัพธ์ การตรวจ ส่งออก | `batch_ui.py` |
| การจัดค่าเป็นแท็บ / ค่าขั้นสูง / รูปแบบชีต | `settings_layout.py` |
| ข้อความไทยและการแปลข้อความ Engine | `thai_ui.py` |
| ช่องตัวเลขและช่องตัวเลือกที่ไม่รับล้อเมาส์ถ้ายังไม่โฟกัส | `numeric_ui.py` (`FocusSpin`, `FocusCombo`) |
| สถานะโปรเจกต์ ค่าเฉพาะ การตรวจ คิว | `batch_project.py`, `parallel.py`, `pipeline.py` |
| ตรวจชีต / เปลี่ยนเป็นไม่มีกรอบ / ลบสีกรอบเฉพาะพื้นที่ | `workflow_ui.py`, `sheet_preflight.py`, `scoped_cleanup.py` |
| Engine | `engine.py`, `paired_outputs.py`, `png_io.py`, `alpha_haze.py`, `edge_clean.py` |
| จุดพื้นหลังและจุดป้องกัน | `guidance_service.py`, `guidance_ui.py`, `guidance_catalog.py` |
| หน้าแก้ไขภาพ | `mask_editor_ui.py`, `mask_editor.py`, `paint.py`, `pen_selection.py`, `selection_outline.py`, `edit_state.py` |
| ดูตัวอย่าง / เทียบ / ขอบสีฟ้า / จุดเสี่ยงครอป | `sticker_task_ui.py`, `inspection_ui.py`, `edge_review*.py`, `crop_risk*.py` |
| ส่งออกที่อนุมัติ / เตรียมผืนภาพ | `review_export.py`, `canvas.py`, `canvas_ui.py`, `validator.py`, `standards.py` |
| OpenRouter | `openrouter_client.py`, `openrouter_ui.py` |
| ที่เก็บค่า / ตำแหน่งไฟล์ | `app_settings.py`, `paths.py` (`PathManager`) |
| กู้งาน / แจ้งปัญหา / เกี่ยวกับโปรแกรม | `recovery.py`, `problem_report.py`, `about_ui.py`, `release.py` |
| สร้างหน้า HTML ของคู่มือ | `user_docs.py` |

## 5. ข้อมูลและไฟล์

**ไฟล์โปรเจกต์ (`*.json`)** มี 3 คีย์เท่านั้น: `defaults` (ค่าตั้งต้น), `workers`, `jobs` แต่ละชีต (`SheetJob`) เก็บ `source`, `source_hash`, `id`, `enabled`, `overrides` (ค่าเฉพาะทั้งชีต), `frames` (ค่าเฉพาะรายดวง), `status`, `outputs` / `cut_outputs`, `render_keys`, `reviews`, `expected_count`, `history`, `analysis_report`, `preflight_signature` และอื่น ๆ พาธเก็บแบบสัมพันธ์กับไฟล์โปรเจกต์เมื่ออยู่ไดรฟ์เดียวกัน ชื่อสถานะและคีย์เป็นภาษาอังกฤษเสมอ เพื่อให้โปรเจกต์เก่าเปิดได้

**โฟลเดอร์ผลลัพธ์**
```
<โฟลเดอร์ผลลัพธ์>/
  <รหัสชีต>/<รหัสรอบ>/
    01.png … 08.png          พร้อมใช้ 370×320
    cut/01.png …             ตัดตามรูป
    underlay/01.png …        พิกเซลต้นฉบับสำหรับ คืนจากต้นฉบับ (ตั้งแต่ 2026-11-30)
    sheet_report.json        รายงานการวิเคราะห์และคำเตือน
    visual_qa_report.json, visual_qa_sheet.png
    edits/<รหัสรุ่น>/         งานแก้มือ: original.png, mask.png, edit.json
  <รหัสชีต>/<รหัสรอบ>/sticker_report.json   (ประมวลผลรายดวง)
```
ไปป์ไลน์ไม่เขียนทับโฟลเดอร์ที่มีผลอยู่แล้ว ประวัติของแต่ละดวงชี้ไปยังรุ่นเก่า

**ส่งออก** `reviewed-YYYY-MM-DD_HHMM/` (`stickers-370x320`, `stickers-cut`, `manifest.json`) และ `canvas-YYYY-MM-DD_HHMM/` ชื่อซ้ำจะต่อท้าย `-2`, `-3` (`PathManager.dated_folder`)

## 6. ที่เก็บค่าและการย้ายโปรแกรม

| ข้อมูล | ที่เก็บ | โค้ด |
|---|---|---|
| ค่าหน้าต่าง โฟลเดอร์ผลลัพธ์ ค่าขั้นสูง ค่าผืนภาพ | `settings/settings.ini` | `app_settings.open_settings()` |
| สำเนากู้งาน | `settings/recovery/<โฟลเดอร์ต่อหน้าต่าง>/` (ล็อกไว้ขณะใช้) | `recovery.RecoveryStore` |
| key และโมเดล OpenRouter | `.env` (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`) | `openrouter_client` |
| บันทึกข้อผิดพลาด | `logs/errors.log`, `logs/crash.log`, `logs/desktop-*.log`, `logs/install-*.log` | `problem_report`, ตัวเปิดโปรแกรม |

- ครั้งแรกที่สร้าง `settings.ini` โปรแกรมคัดลอกค่าจาก Registry ของรุ่นก่อน (`HKCU\Software\MTDEV\BatchWorkspace`, `HKCU\Software\MT\LineStickerStudio`) แล้วไม่แตะ Registry อีก
- สำเนากู้งานรุ่นก่อนใน `%APPDATA%\MTLineSticker\recovery` ยังถูกเสนอให้กู้
- พาธที่อยู่ในโฟลเดอร์โปรแกรมเก็บแบบสัมพันธ์ (`PathManager.to_portable()` / `from_portable()`) พาธนอกโฟลเดอร์เก็บเต็ม
- `BatchProject.load(path, saved_in)` หาไฟล์ภาพจากโฟลเดอร์ที่บันทึกสำเนาไว้ ถ้าโปรแกรมถูกย้าย
- ตัวเปิดโปรแกรมตั้ง `PYTHONPATH=<โฟลเดอร์โปรแกรม>/engine/src` (`Use-OwnCode`) เพราะ `.venv` แบบ editable จำโฟลเดอร์ที่ติดตั้งไว้ ทำให้สำเนาที่ย้ายแล้วใช้โค้ดของตัวเอง
- `.venv` ย้ายไม่ได้ ตัวเปิดโปรแกรมตรวจแล้วสร้างใหม่ให้

## 7. ตัวติดตั้งและตัวเปิดโปรแกรม

ไฟล์: `Start.bat`, `Install.bat` (ASCII) → `engine/tools/studio_launcher.ps1` (UTF-8 **มี BOM** เพราะ PowerShell 5.1 ภาษาไทย) การออกแบบ: [INSTALL_WORKFLOW_DESIGN](architecture/INSTALL_WORKFLOW_DESIGN.md)

| ส่วน | รายละเอียด |
|---|---|
| เลือก Python | จาก `py -0` เท่านั้น รุ่น 3.12–3.14 (`$MinMinor`, `$MaxMinor`) 64 บิต ไม่ติดตั้ง Python ให้ |
| ล้างสภาพแวดล้อม | ลบ `PYTHONHOME`, `PYTHONPATH`, `PYTHONSTARTUP` ตั้ง `PYTHONNOUSERSITE=1` เฉพาะในโปรเซส |
| แพ็กเกจ | `engine/constraints-windows.txt` (รุ่นที่ทดสอบ) และ `engine/build-constraints-windows.txt` (setuptools สำหรับสร้างแพ็กเกจ ใช้ `--build-constraint` ถ้า pip รองรับ ไม่อย่างนั้นใช้ `PIP_CONSTRAINT`) |
| เครื่องหมายติดตั้ง | `.venv/mt-install.json` เก็บลายนิ้วมือของ `pyproject.toml` และไฟล์ constraint ทั้งสอง ถูกลบก่อน pip และเขียนเมื่อครบ ถ้าลายนิ้วมือเปลี่ยน Start.bat ถามให้ติดตั้งใหม่ |
| เปิดโปรแกรม | `Start-DesktopWindow` ใช้ `pythonw.exe` แยกจากหน้าต่างดำ stderr ไป `logs/desktop-*.log` (เก็บ 5 ไฟล์) ถ้าล้มภายใน 3 วินาที แสดงในหน้าต่างดำ |
| รหัสออก | 0 สำเร็จ · 3 ล้มเหลวที่สคริปต์แสดงข้อความแล้ว · อื่น ๆ = สคริปต์เปิดไม่ได้ (.bat แสดงข้อความภาษาอังกฤษและรอกดปุ่ม เว้นแต่ใส่ `-NoPause`) |
| สวิตช์ | `-NoPause`, `-SmokeTest`, `-Upgrade` (Install.bat) |

เครื่องนี้มีไฟล์ `C:\Windows\System32\py` ที่ไม่มีนามสกุลค้างอยู่ ตัวเปิดโปรแกรมจึงเรียกเฉพาะ `py` ที่เป็นโปรแกรม

`engine/tools/build_windows.ps1` (PyInstaller), `run_desktop_windows.ps1` และ `test_windows.ps1` เป็นสคริปต์รุ่นเก่า โปรแกรมไม่ใช้แล้ว

## 8. OpenRouter

- โหมด `off` / `on` / `auto` ต่อชีต (`SHEET_SCOPED_CONFIG_FIELDS`) โหมด `off` ห้ามเรียกผู้ให้บริการ
- ถามยืนยันทุกครั้งก่อนส่ง และ `openrouter_ready()` กันการรันเมื่อยังไม่ตั้งค่า
- คำแนะนำเก็บใน `analysis_report` แสดงแยกจากการตัดสินใจของ Engine ไม่แก้พิกเซลหรือมาสก์
- อ่าน key จาก `.env` ของโปรแกรมก่อน แล้ว `openrouter.toml` ของรุ่นก่อน ไม่อ่านตัวแปร `OPENROUTER_API_KEY` ของ Windows
- เชื่อมต่อแบบ IPv4 ก่อน

## 9. การทดสอบ

คำสั่งจากโฟลเดอร์โปรแกรม:

```powershell
.\.venv\Scripts\python.exe -m pytest engine/tests -q
.\.venv\Scripts\python.exe engine\tools\desktop_e2e.py output\e2e-check "G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.2" 8
.\.venv\Scripts\python.exe -m line_sticker_pipeline.user_docs --check
.\.venv\Scripts\python.exe -m line_sticker_pipeline.ui --smoke-test
```

- ทั้งชุดใช้ราว 11 นาที ส่วนใหญ่เป็นเทสต์ตัวเปิดโปรแกรม ผลล่าสุดดู [QA report](project/STUDIO_QA_REPORT.md)
- `desktop_e2e.py` คัดลอกชีตต้นฉบับ ลบแล้วสร้าง WORKDIR ใหม่ และใช้หน้าจอจริงครบ 26 ขั้น โดยไม่แตะค่าของผู้ใช้
- เทสต์หน้าจอรันแบบไม่แสดงผล (`QT_QPA_PLATFORM=offscreen`)
- `engine/tests/conftest.py` เปลี่ยนที่เก็บค่าเป็นไฟล์ชั่วคราวต่อเทสต์ (`isolated_qsettings`) เทสต์ต้องไม่เขียน `settings/` ของผู้ใช้
- เทสต์ที่ข้ามต้องใช้ไฟล์ส่วนตัวหรือการเรียก OpenRouter จริง ไม่นับว่าผ่าน
- `test_desktop_opens_detached_and_reports_an_early_crash` ขึ้นกับจังหวะเวลา ตกได้บางครั้ง
- เครื่องมือชุดจริง: `benchmark_real_set.py` (วัดเวลา CPU RAM), `verify_real_outputs.py` (ตรวจผลชุดจริง ใช้ `--evidence-dir` โฟลเดอร์ใหม่), `test_real_set.py`, `summarize_real_set.py`, `verify_alpha_haze.py`
- ชีตจริงอยู่ใน `G:\My Drive\tee\MT-LINESTICKERS\…` คัดลอกเข้า `output/` ก่อนทดสอบเสมอ

## 10. ออกรุ่นและส่งต่อ

1. รันเทสต์ทั้งชุดและ `desktop_e2e.py`
2. ตั้ง `RELEASED` ใน `engine/src/line_sticker_pipeline/release.py` เป็นวันเวลาออกรุ่น (แยกจาก `pyproject.toml` เพื่อไม่ให้ผู้ใช้ต้องติดตั้งใหม่) ถ้าเปลี่ยนเวอร์ชัน แก้ `version` ใน `engine/pyproject.toml` ด้วย ซึ่งจะทำให้ Start.bat ของผู้ใช้ถามติดตั้งใหม่หนึ่งครั้ง
3. commit
4. ส่งให้ผู้อื่นตาม [SHARE_WITH_OTHERS_TH](user/SHARE_WITH_OTHERS_TH.md) ห้ามมี `.env`, `openrouter.toml`, `settings`, `.venv`, `sets` ใน ZIP

เพิ่มหรืออัปเกรดแพ็กเกจ: `Install.bat -Upgrade` → เทสต์ทั้งชุด + e2e → อัปเดต `engine/constraints-windows.txt` จาก `pip freeze`

## 11. ดูแลเอกสาร

| เอกสาร | อัปเดตเมื่อ |
|---|---|
| `docs/user/USER_MANUAL_TH.md` | พฤติกรรมหรือชื่อปุ่มที่ผู้ใช้เห็นเปลี่ยน ชื่อปุ่มต้องตรงกับหน้าจอ แล้วรัน `python -m line_sticker_pipeline.user_docs` (เทสต์ตกถ้า HTML ไม่ตรง) |
| `docs/user/INSTALL_TH.md` | ตัวติดตั้ง รุ่น Python หรือไฟล์ในโฟลเดอร์โปรแกรมเปลี่ยน |
| `docs/user/SHARE_WITH_OTHERS_TH.md` | รายการไฟล์ที่ต้องส่งเปลี่ยน |
| `docs/TECHNICAL_GUIDE.md` (ไฟล์นี้) | โครงสร้าง ที่เก็บข้อมูล ตัวติดตั้ง หรือขั้นตอนทดสอบเปลี่ยน |
| `AI_HANDOFF.md` | ทุกครั้งที่จบงาน: commit ล่าสุด หลักฐาน และงานค้าง |
| `docs/project/STUDIO_QA_REPORT.md` | ทุกครั้งที่พฤติกรรมเปลี่ยน: คำสั่งและผลเทสต์ที่แน่นอน |

เอกสารออกแบบรายเรื่องอยู่ใน [docs/architecture](architecture/README.md) บางฉบับเขียนก่อนงานปี 2026-11 ให้ถือโค้ดและคู่มือนี้เป็นหลักเมื่อขัดกัน
