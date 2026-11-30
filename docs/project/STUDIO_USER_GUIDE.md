# คู่มือ Sticker Studio

**คู่มือปัจจุบัน:** อ่าน [คู่มือภาษาไทยและ workflow ล่าสุด](../user/USER_MANUAL_TH.md) หรือ Help → คู่มือภาษาไทย / F1 สำหรับ Batch workspace, การตรวจชีต, scoped cleanup, ประวัติและ Resume เนื้อหาการสแกน folder และ Background picker ด้านล่างเป็นบันทึก UI รุ่นเดิม ไม่ใช่ตำแหน่งปุ่มใน Desktop ปัจจุบัน; CLI folder และ preset ยังคงรองรับ

## เปิดโปรแกรม
ใช้ **Install.bat** ครั้งแรก และ **Start.bat** สำหรับเปิด Desktop ตัวช่วยสำหรับผู้พัฒนาอยู่ใน tools/launchers:

| ไฟล์ | หน้าที่ |
|---|---|
| `Install.bat` | ติดตั้ง dependencies ครั้งแรกลง `.venv` ที่รากโครงการ |
| `Start.bat` | เปิด Desktop โดยไม่ติดตั้งแพ็กเกจซ้ำทุกครั้ง |
| `tools/launchers/Process-Sticker-Sheets.bat` | ถาม Input/Output, โหลด preset หรือกำหนด workers/recursive/ลบเลข แล้วประมวลผลหลายชีต |
| `tools/launchers/Test-Sticker-Engines.bat` | รันทดสอบ engine ใน `.venv` |

เมนูใช้ภาษาอังกฤษเพื่อหลีกเลี่ยงปัญหา encoding ใน Windows console แต่รับ path ภาษาไทยและช่องว่างได้ ค่าตั้งต้น Input เป็นโฟลเดอร์ตัวอย่าง; Output สร้างชื่อรอบใหม่เพื่อไม่ทับผลเดิม กด Enter เพื่อใช้ค่าในวงเล็บ สำหรับตัวอย่างให้ตอบ `y` ที่ Remove frame numbers และตรวจว่าไม่มีงานภาพในพื้นที่ลบเลข

Process shortcut ส่งออกเป็นสติกเกอร์โปร่งใสเสมอ และไม่สร้าง submission ZIP แม้ preset จะเปิด package ไว้ สามารถระบุ path เพื่อบันทึก effective config ตอนท้ายของคำถามได้ โหลด preset แล้วใช้ workers/recursive/การลบเลขจาก preset; หากต้องการแก้ให้ใช้ UI หรือ CLI หน้าต่างจะแสดงข้อผิดพลาดและรอ Enter ก่อนปิด

ตัวติดตั้งต้องมี Python Install Manager ที่ใช้คำสั่ง py ได้ และ Python 3.11+ แบบ 64-bit
ใช้ virtual environment `.venv` ที่รากโครงการ หาก dependencies ยังไม่ครบ ให้เรียก Install.bat ก่อน (ต้องใช้อินเทอร์เน็ต) และไม่สร้าง `engine/.venv`

### ขั้นตอน folder UI รุ่นเดิม (อ้างอิงทางประวัติศาสตร์)

1. เลือก Input folder ที่มี sticker sheet และ Output folder ที่ไม่ซ้อนกับ Input
2. เลือก **Transparent stickers 370 x 320** เพื่อแยกภาพและลบพื้นหลัง หรือ **Original-size frame crops** เพื่อตัดเฉพาะกรอบ
3. สำหรับตัวอย่างใน `sets/SET-001-EVERYDAY-ADMIN/New folder` เปิด **Remove frame numbers**
4. ใช้ BG tolerance 42 และ Border px 8 เป็นจุดเริ่มต้น แล้วกดเริ่มประมวลผล
5. ตรวจ Preview และ `visual_qa_sheet.png` โดยเฉพาะข้อความไทย ขอบขาว นิ้วมือ และของตกแต่ง

การลบเลขใน engine ปัจจุบันใช้ detached corner badge/component ไม่ใช้สี่เหลี่ยมตายตัว 55 × 42 แล้ว ต้องตรวจ Preview และปิดหากงานมุมภาพเสี่ยงได้รับผลกระทบ
Tolerance สูงขึ้นลบสีพื้นได้มากขึ้น แต่เสี่ยงลบสีของสติกเกอร์ที่คล้ายพื้นหลัง
เหมาะกับกรอบสีเข้มแยกจากกัน พื้นหลังค่อนข้างเรียบ และภาพที่ไม่ชนกรอบ ไม่รองรับชีตกรอบร่วม/ภาพถ่ายพื้นหลังซับซ้อนอย่างรับประกัน

## CLI (PowerShell จากราก repository)
```powershell
& .\.venv\Scripts\python.exe -m pip install -e './engine[desktop,test]'
& .\.venv\Scripts\python.exe -m line_sticker_pipeline.cli 'sets/SET-001-EVERYDAY-ADMIN/New folder' 'output/sample-transparent' --remove-frame-numbers --no-package --workers 1
```

ผลลัพธ์ folder CLI ปัจจุบัน: `stickers-cut`, `stickers-370x320`, `production_report.json`, `visual_qa_report.json`, `visual_qa_sheet.png` จำนวนไฟล์ตามกรอบที่ตรวจพบ ไม่ได้กำหนดไว้ที่ 10
พิกัดกรอบและ hash รายภาพอยู่ใน `.work/processed` ใต้ Output
การรันซ้ำแทนที่ไฟล์ในโฟลเดอร์ผลลัพธ์ของโหมดนั้น ควรแยก Output ต่อรอบถ้าต้องการเก็บรุ่นเก่า

โปรแกรมตรวจเทคนิคได้ แต่ยังต้องตรวจภาพด้วยคนก่อนส่งขาย โดยผล automated visual check อาจเตือนผิดกับสีตกแต่งฟ้า/เขียว
ตัวอย่างมี 10 ภาพ ซึ่งยังไม่ตรงจำนวนชุดสำหรับส่ง LINE: 8, 16, 24, 32 หรือ 40 ตาม [LINE guidelines](https://creator.line.me/en/guideline/sticker/) ตรวจเมื่อ 2026-09-07
โปรแกรมจึงไม่สร้าง submission package ให้ตัวอย่างนี้ และไม่ส่งไฟล์ขึ้น LINE อัตโนมัติ

## เลือกสีพื้นหลังและแก้พื้นหลังในช่องปิด
### หลายชีตที่มีสีพื้นต่างกัน
เลือก Input folder แล้วกด **สแกน** → เปิดแท็บ **Sheet backgrounds** รายการแสดง path เพื่อแยกไฟล์ชื่อซ้ำในโฟลเดอร์ย่อย

- **AUTO:** ยังไม่มีสีพื้น local ที่เลือกไว้ ใช้การประมาณพื้นหลังรายกรอบ ไม่ใช่การรับรองคุณภาพ
- **SAMPLED:** มีจุดสีพื้นของชีตนี้แล้ว ดูจำนวนจุด สี RGB และจุด Protect ได้
- **REVIEW:** มี batch color hints ที่อาจกระทบชีตต่างสี หรือจุดเดิมไม่ตรงกับ crop ปัจจุบัน ให้ตรวจหมายเหตุ

ดับเบิลคลิกชีต หรือเลือกแถวแล้วกด **Pick background for selected sheet** → เลือก scope `sheet` หากทั้งชีตใช้สีพื้นเดียวกัน หรือ `frame` หากแต่ละสติกเกอร์ต่างกัน → Preview → OK ทำซ้ำกับชีตอื่น แล้ว Save config ก่อนเริ่ม batch

สีของชีตล่าสุดไม่ทับสีของชีตก่อนหน้า Undo และ Clear ทำงานเฉพาะชีตที่เปิดอยู่เท่านั้น การโหลด preset ที่อ้างชีตไม่อยู่ใน scan จะแสดงจำนวน saved sources absent; สแกนใหม่เมื่อเปลี่ยน Input/recursive ส่วนการเปลี่ยน Border px จะรีเฟรชสถานะ crop ที่ไม่ตรง

ค่า **Shared tolerance** ยังเป็นค่าร่วมของงาน ไม่ใช่ค่าแยกชีต การเลือกสีไม่ทำให้ภาพได้รับอนุมัติ และไม่จำเป็นต้องเลือกสีทุกภาพหากผลอัตโนมัติถูกต้องแล้ว

### เครื่องมือเลือกสีในแต่ละชีต
1. เลือกโหมด **Transparent stickers** แล้วกด **Background picker** เลือกไฟล์ชีตต้นฉบับ
2. เลือก Sticker ที่ต้องการแก้ ภาพซ้ายเป็นต้นฉบับหลังตัดกรอบ ภาพขวาเป็นผล Preview
3. ใช้ Tool **Background** คลิกพื้นที่พื้นหลัง เลือกได้หลายจุด หากพื้นหลังค้างในช่องระหว่างมือกับหน้า ให้คลิกภายในช่องนั้นโดยตรง
4. Scope ค่าเริ่มต้น **frame** ใช้กับภาพนี้; **sheet** ส่งสีให้ทุกภาพในชีต; **batch** ส่งสีให้ชีตอื่นด้วย ใช้เมื่อพื้นหลังคล้ายกันจริงเท่านั้น จุดที่ใช้เปิดช่องปิดไม่ถูกคัดลอกไปภาพอื่น
5. ใช้ **Protect** คลิกหรือลากบนรายละเอียดที่ห้ามลบ ปรับ Radius ได้ จุด Protect เป็นพื้นที่วงกลมเฉพาะภาพเสมอ
6. กด **Update preview** แล้วสลับ Checkerboard / White / Dark ตรวจขอบ ตัวอักษร และของตกแต่ง หากแก้ค่า/จุดแล้วต้อง Update preview ใหม่
7. ใช้ **Undo last mark** เพื่อลบจุดล่าสุด หรือ **Clear this frame** เพื่อลบจุดที่บันทึกกับภาพนี้ กด **OK** เพื่อใช้ หรือ Cancel เพื่อทิ้งการแก้ในหน้าต่างนี้
8. กด **Save config** ที่หน้าหลักเพื่อเก็บจุดและสีไว้ครั้งหน้า แล้วเริ่มประมวลผล

Preset ใหม่เป็น schema v2; โหลด v1 เดิมได้อัตโนมัติ จุดผูกกับเนื้อหาชีตด้วย hash หากแก้ไฟล์ต้นฉบับให้เลือกจุดใหม่; จุด local เดิมไม่ใช้กับไฟล์ใหม่ หากเปลี่ยน Border px ของชีตเดิม ต้อง Clear/resample กรอบนั้นก่อน สีพื้นไม่จำกัดเฉพาะสีเขียว แต่บริเวณสีเหมือนตัวละครยังต้องใช้ Protect และตรวจภาพเอง การเลือกสีไม่รับประกันว่าขอบสีพื้นจะสะอาดหมดทุกจุด

## บันทึกและโหลด preset
Desktop มีปุ่ม **Save config** และ **Load config** สำหรับ preset JSON ใช้ร่วมกับ CLI ได้ เก็บค่าประมวลผลทั้งหมดรวม workers/recursive/package options แต่ไม่เก็บ Input/Output path เพื่อย้าย preset ข้ามเครื่องได้

```powershell
& .\.venv\Scripts\python.exe -m line_sticker_pipeline.cli 'sets/SET-001-EVERYDAY-ADMIN/New folder' 'output/preset-run' --remove-frame-numbers --no-package --save-config 'presets/admin.json'
& .\.venv\Scripts\python.exe -m line_sticker_pipeline.cli 'sets/SET-001-EVERYDAY-ADMIN/New folder' 'output/preset-next' --config 'presets/admin.json' --workers 2
```

ค่าที่ระบุบน CLI ทับค่าจาก preset เฉพาะตัวที่ระบุ ใช้ `--no-recursive` และ `--no-remove-frame-numbers` เพื่อปิดค่าที่เปิดจาก preset ได้ ระบบแจ้งข้อผิดพลาดหาก JSON/schema/ค่าไม่ถูกต้อง ก่อนเริ่มประมวลผล การเปิดโปรแกรมครั้งหน้าต้อง Load preset ที่บันทึกไว้; ยังไม่ได้ restore preset ทั้งชุดอัตโนมัติ

การติดตั้ง engine อย่างเดียวและคำสั่ง Linux/macOS อยู่ใน [Engine-first guide](../architecture/ENGINE_FIRST.md)

## ทดสอบด้วย environment ของโครงการ
```powershell
& .\.venv\Scripts\python.exe -m pytest -c engine/pyproject.toml engine/tests -q
```
รุ่นนี้ส่งมอบเป็น Python Desktop/CLI ยังไม่ใช่ signed executable ที่ผ่าน clean-machine UAT
