# Pipeline specification

ฉบับ 1.0 • 2026-09-07 • เจ้าของเอกสาร: Process Engineering + Software Engineering

## P-01 — รับเข้าและจัดคิวงาน

Product scope ที่ยืนยัน: รับชีตหลายสติกเกอร์แบบมีกรอบ → แยกทุกช่อง → ลบกรอบ/พื้นหลัง/เลขที่ไม่ใช่งานภาพ → จัดขนาด → ตรวจมาตรฐานรายไฟล์ → ส่งมอบ PNG โปร่งใส การตัดกรอบเป็นเพียง intermediate; package gate เป็นขั้นแยกหลังได้ไฟล์รายภาพแล้ว Runtime คือ repository-root `.venv`

**CURRENT**, เชื่อม R6; Sequence SQ-01/SQ-03

Input folder + Output folder + EngineConfig + PipelineOptions → ตรวจ path ไม่ซ้อนกัน → เปิด SQLite → ขอ output lock → scan ไฟล์ → ตรวจขนาดนิ่งช่วงสั้น → SHA-256 และตัดไฟล์ซ้ำในรอบ scan → READY → PROCESSING → ส่งชีตให้ process pool

| ขั้น | ข้อมูลออก/จุดตรวจ | เมื่อไม่ผ่าน |
|---|---|---|
| ตรวจโฟลเดอร์ | Input มีจริง; Input/Output ไม่ครอบกัน | ValueError ก่อนสร้าง output |
| Lock | `.work/project.lock` | แจ้ง lock conflict; ห้ามเริ่มประมวลผล |
| Scan | path, bytes, sha256, duplicate | ไฟล์เปลี่ยนขนาดถูกข้าม; ไม่มีภาพ unique ให้ error |
| Dispatch | work path แยกตาม source-path hash | exception จาก worker ย้อนกลับ caller |

ขนาดนิ่ง 0.05 วินาทีไม่ใช่การรับประกันว่าไฟล์เขียนเสร็จหรือไม่เปลี่ยนระหว่าง hash และ decode; TARGET ต้องมี snapshot หรือ revalidation

## P-02 — แยกสติกเกอร์และสร้างความโปร่งใส

**CURRENT**, เชื่อม R1–R4; Sequence SQ-02; เจ้าของ: Senior Graphic Software Engineer

```mermaid
flowchart TD
    A[Decode เป็น BGR] --> B[ตรวจ dark contours]
    B --> C[กรองขนาดและอัตราส่วน]
    C --> D[ตัดกรอบซ้ำและกรอบซ้อน]
    D --> E[จัดแถวและเรียงซ้ายไปขวา]
    E --> F{พบกรอบหรือไม่}
    F -->|ไม่พบ| X[แจ้ง error]
    F -->|พบ| G[Crop ขอบครั้งเดียว]
    G --> H{Output mode}
    H -->|frame_crop| I[บันทึก RGB ขนาดเดิม]
    H -->|line_sticker| J[ลบพื้นที่เลขถ้าเปิดใช้]
    J --> K[ประมาณสีพื้นและระยะห่างสี]
    K --> L[หา background ที่เชื่อมถึงขอบ]
    L --> M[สร้าง alpha และ neutralize RGB โปร่งใส]
    M --> N[Crop ตาม alpha เป็น artwork โปร่งใส]
    N --> R[บันทึก stickers-cut ขนาดเนื้อหาจริง]
    N --> O[resize premultiplied และวางบน canvas โปร่งใส]
    O --> P[บันทึก stickers-370x320]
    I --> Q[พิกัด ขนาด SHA-256 และ sheet report]
    R --> Q
    P --> Q
```

ค่าปัจจุบัน: กรองกรอบพื้นที่อย่างน้อย 30,000 px², กว้างอย่างน้อย 200, สูงอย่างน้อย 150, อัตราส่วนกว้าง/สูง 0.55–1.20; dark threshold 85 ดังนั้นคำว่า auto-detect ไม่ได้ครอบคลุมทุกขนาดหรือทุก layout

ค่าเริ่มต้น inset 8 px, tolerance 42, softness 18, minimum padding 10 px, canvas 370 × 320; ลบเลข OFF; legacy spill cleanup OFF โดย radius เป็น 0 การลบเลขเมื่อเปิดลบ 55 × 42 px จากมุมซ้ายบนหลัง inset

Engine ไม่คืน mask แยกเป็นไฟล์และไม่เก็บ alpha เดิมจาก input (decode เป็นภาพสี); TARGET P-03 จึงต้องมี contract ใหม่สำหรับการเก็บ alpha และแก้ mask

## P-03 — วงรอบตรวจและแก้ภาพ

**TARGET**, เชื่อมข้อเสนอฟีเจอร์และ SQ-04/SQ-05; เจ้าของ: Graphic Engineer + Designer

นำเข้า source snapshot → เสนอกรอบ → ผู้ใช้ยืนยัน → สร้าง mask → Preview ขาว/ดำ/checkerboard/ขนาดแชต → แปรงลบ/คืน + protected region → ปรับขอบสีแยกจาก alpha → จัด canvas → ตรวจอัตโนมัติ → ส่งให้ผู้ตรวจ

Gate: กรอบ valid อยู่ในขอบภาพ, mask ขนาดตรงกับ crop, source ไม่ถูกแก้, Undo/Redo คืนผลได้; เมื่อแก้กรอบให้ invalidate mask/render/QA/approval เดิม เมื่อแก้ mask ให้ invalidate render/QA/approval เมื่อเปลี่ยน export profile ให้ invalidate render/QA/package

AI adapter เป็นทางเลือกในอนาคต ต้องระบุ model/version และใช้ coordinate contract เดียวกัน ถ้า model ไม่พร้อมให้คงโครงการไว้และเสนอวิธี deterministic/manual ห้าม fallback แบบเงียบหรือแก้ภาพต้นฉบับ

## P-04 — QA และการอนุมัติ

**CURRENT บางส่วน / TARGET approval**, เชื่อม R6–R7; SQ-01/SQ-06

| Gate | CURRENT | TARGET |
|---|---|---|
| Technical | ตรวจไฟล์ก่อน final sticker export; fail แล้ว raise | Findings รายภาพและระบุตำแหน่งเมื่อทำได้ |
| Visual heuristic | หลัง final export; ตรวจ spill และสร้าง contact sheet | เพิ่มเศษ mask/การตัดชนกรอบ พร้อม severity |
| Human | `status=REVIEW_REQUIRED` เสมอ; ไม่มี approval API | บันทึกผู้ตรวจ เวลา revision/hash และข้อสังเกต |
| Package | default block เมื่อ visual ไม่ PASS หรือ count ไม่ผ่าน | ทุกภาพต้องผ่านเทคนิคและ approval ของ revision เดียวกัน |

ต้องแยก `automated_status` กับ `approval_status` และ `run_status`; heuristic ที่ไม่พบปัญหาไม่อนุมัติแทนคน

## P-05 — ส่งออกและแพ็กเกจ

**CURRENT:** รวมไฟล์จาก worker → บันทึก artwork ขนาดจริงลง `stickers-cut` → สร้าง/validate ชุด canvas ลง `stickers-370x320` → publish สองโฟลเดอร์จาก staging → สร้าง visual report ของชุด 370×320 → ตรวจ blockers → ถ้าเปิด package และไม่มี blocker ให้ Builder สร้าง main/tab/ZIP → production report

Default visual gate ทำให้แพ็กเกจถูกปิดกั้นเสมอใน flow ปัจจุบัน เพราะ visual status ไม่เป็น PASS; CLI มี `--allow-package-without-visual-qa-pass` ซึ่งข้าม gate ได้แต่ไม่ใช่ human approval โหมด frame crop ไม่เข้าการสร้าง package

**TARGET:** SQ-06 ใช้ immutable export revision, technical check ทั้ง sticker/main/tab/ZIP, approval gate และ publish pointer หลังสร้างครบ ห้ามลบรุ่นดีล่าสุดก่อนรุ่นใหม่สำเร็จ ภาพ main/tab ต้องให้ผู้ใช้เลือกและตรวจ crop/readability ก่อนส่งมอบ

## P-06 — ยกเลิก ล้มเหลว และกู้คืน

**CURRENT:** cooperative cancellation ระหว่าง checkpoint/เมื่อมี future เสร็จ; process ที่กำลังทำงานอาจยังทำต่อและ pool shutdown อาจรอจบ ไม่ใช่ยกเลิกทันที Generic exception ยังไม่เปลี่ยน job ทุกตัวเป็น FAILED และไม่มี resumable checkpoint; ดู SQ-03

**TARGET:** SQ-07 บันทึก run/stage/error, ยกเลิกระหว่างขั้นของชีต, checkpoint พร้อม hash/config/version, resume เฉพาะ artifact ที่ตรวจสอบได้, เก็บ run ที่ล้มเหลวแยกจาก export ที่สำเร็จ

## P-07 — Pipeline การพัฒนาซอฟต์แวร์

**TARGET process:** Requirement → Diagram/Contract → Ready → Implement → Unit/Integration → Golden-image regression → Windows UI/UAT → Evidence review → Release notes → Done

WIP limit 2 ตาม Kanban; หนึ่งบัตรต้องระบุ requirement ID, pipeline/sequence ID, acceptance test, ผู้รับผิดชอบตามบทบาท และหลักฐาน ไม่ย้ายงาน implement เป็น Done เพียงเพราะเขียน diagram เสร็จ

## GAP ที่ต้องปิดก่อนอ้างความพร้อม production

| ID | ข้อเท็จจริงจากโค้ด | งานที่เสนอ |
|---|---|---|
| G1 | ลบ final เก่าก่อน replace; ไม่ atomic ทั้ง run | Versioned export + recovery |
| G2 | PASSED ถูกตั้งก่อนผล validator; transitions ไม่บังคับลำดับ | แยก state และ enforce transitions |
| G3 | ไม่มี persisted human approval แต่มี bypass | Revision-bound approval + audit override |
| G4 | Cancel ไม่ interrupt process ที่กำลังทำงาน | Stage cancellation/checkpoint |
| G5 | Generic failure อาจค้าง PROCESSING; jobs report รวมประวัติ | Run identity + failure finalization |
| G6 | Lock หมดอายุตามอายุ ไม่มี owner-liveness check | Owner/heartbeat-aware lock |
| G7 | Snapshot/config/mask ไม่ครบสำหรับ reproduce/resume | Versioned project/artifact contracts |
| G8 | package เก่าอาจยังอยู่เมื่อรอบใหม่ blocked | ผูก package กับ export revision และแสดง stale |

รายการนี้เป็นงานเอกสาร/Backlog ไม่ได้แก้ implementation ในรอบการจัดทำเอกสารนี้
