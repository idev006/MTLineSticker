# Sticker Studio — เอกสารสื่อสารระบบ

Current development iteration: [Six-item safety workflow](STUDIO_SAFETY_WORKFLOW.md), covering sheet preflight, scoped cleanup, linked comparisons, revision history and sheet-boundary cancellation/resume. Earlier dated sections are historical evidence; consult this contract and the latest QA entry for current behavior.

Background processing: [Auto / Remove / Keep contract](BACKGROUND_MODES.md).

Current Engine-to-desktop integration audit and Kanban plan: [UI / Engine integration](UI_ENGINE_INTEGRATION_PLAN.md). This is a plan; it does not claim the new mode selectors and unframed mask review are in the active Batch UI.

Frame detection: [Colored frame detection contract and verification](FRAME_DETECTION.md).

Printed frame removal: [Separate cleanup stage and safety contract](FRAME_CLEANUP.md).

ฉบับ 1.0 • 2026-09-07 • ผู้รับผิดชอบการดูแล: PM และ Software Engineering

ชุดเอกสารนี้อธิบายว่าระบบรับอะไร ทำอะไร ใครรับผิดชอบ และส่งมอบอะไร ใช้ร่วมกันระหว่างทีมพัฒนา นักออกแบบ ผู้ทดสอบ ผู้ว่าจ้าง และผู้รับงานต่อ เอกสารนี้ไม่ได้แสดงว่ามีบุคลากรแต่ละตำแหน่งตรวจอนุมัติแล้ว

## อ่านตามผู้ใช้งาน

Current Desktop: [Batch workspace specification](BATCH_WORKSPACE.md) and [user guide](../project/BATCH_WORKSPACE_GUIDE.md). The legacy folder pipeline remains available; the new project runner owns independent per-sheet configurations.

Latest implementation addition: [Engine-first, portable paths and presets](ENGINE_FIRST.md). This supersedes earlier descriptions that settings are available only through UI/CLI arguments; named JSON presets are now shared by both adapters.

Latest image guidance: [Background picker contract and verification](BACKGROUND_GUIDANCE.md), including multi-color samples, protected marks, per-frame/sheet/batch scope and config v2 migration.

Multi-sheet UI: [Sheet inventory and isolation contract](MULTI_SHEET_GUIDANCE.md).

| ผู้อ่าน | เริ่มจาก | สิ่งที่ต้องตกลงร่วมกัน |
|---|---|---|
| ลูกค้า/บุคคลภายนอก | [ภาพรวมและขอบเขต](SYSTEM_OVERVIEW.md) | ข้อมูลเข้า ผลลัพธ์ และข้อจำกัด |
| PM/Process Engineer | [Pipelines](PIPELINES.md) | ขั้นตอน จุดตรวจ และเงื่อนไขส่งต่องาน |
| Software/Graphic/AI Engineer | [Sequence diagrams](SEQUENCES.md) และ [Data contracts](DATA_CONTRACTS.md) | ลำดับเรียกใช้งาน รูปแบบข้อมูล และการจัดการข้อผิดพลาด |
| Designer/Marketing/Tester | P-03/P-04 ใน Pipelines และ SQ-05/SQ-06 | การแก้ mask การอ่านภาพขนาดแชต และการอนุมัติ |

## กติกาการอ่านและแก้ไข

- **CURRENT** = มีใน source code ที่ตรวจ ณ วันที่ระบุ; ไม่ใช่คำรับรอง clean-machine UAT
- **TARGET** = แบบเสนอสำหรับการพัฒนาถัดไป; ยังใช้เป็นคำโฆษณาว่ามีฟีเจอร์แล้วไม่ได้
- **GAP** = ความต่างระหว่างโค้ดปัจจุบันกับแบบเป้าหมายที่ต้องติดตามใน Kanban
- ลูกศรใน Pipeline แสดงการไหลของงาน/ข้อมูล ส่วน Sequence แสดงว่าใครเรียกใครและเกิดก่อน–หลังอย่างไร
- ป้ายสถานะของงานประมวลผลกับการอนุมัติภาพเป็นคนละเรื่อง: COMPLETED ไม่เท่ากับ APPROVED
- หากโค้ดต่างจากข้อกำหนด ให้เปิด GAP และแก้ข้อกำหนดหรือโค้ดผ่านการทบทวน ห้ามเปลี่ยนป้าย TARGET เป็น CURRENT โดยไม่มีหลักฐาน

## Diagram governance — required for every cross-boundary change

ไดอะแกรมเป็นสัญญากำกับทิศทางระหว่าง UI, orchestration, Engine, storage, provider และ QA ไม่ใช่ภาพประกอบ การ์ดที่เปลี่ยนลำดับงานหรือข้ามขอบเขตโมดูลต้องมี CURRENT diagram ของพฤติกรรมที่ตรวจพบ และ TARGET diagram ก่อนเริ่ม implementation

- **Ready gate:** ระบุ actors/components, input/output data, ownership, normal path, alternate/error/cancel paths, privacy and safety gates; ระบุ test/evidence ที่จะพิสูจน์แต่ละ branch
- **Implementation gate:** โค้ดและ tests ต้องเดินตาม TARGET diagram; หากพบว่าต้องเปลี่ยน flow ให้แก้ diagram/contract และ review Kanban ก่อนทำต่อ
- **Done gate:** CURRENT diagram สะท้อนโค้ดจริง, TARGET/CURRENT delta ปิดหรือถูกแยกเป็นงานใหม่, และ acceptance tests เชื่อมกลับไปยัง steps ใน diagram ได้
- แยก CURRENT กับ TARGET ชัดเจน; อย่าเขียน flow เป้าหมายเป็นข้อเท็จจริงปัจจุบัน
- Mermaid source ถือเป็น source of truth; ตรวจ syntax/render และอัปเดต links/index พร้อมไฟล์ diagram

## แหล่งอ้างอิงภายใน

- [ข้อกำหนดปัจจุบัน R1–R7](../project/STUDIO_REQUIREMENTS.md)
- [Kanban และงานต่อยอด](../project/STUDIO_KANBAN.md)
- [Paired cut/prepared outputs](PAIRED_OUTPUTS.md)
- [รายงานทดสอบรอบก่อน](../project/STUDIO_QA_REPORT.md) — ไม่ใช่หลักฐานว่าฟีเจอร์ TARGET ผ่านการทดสอบ
- [คู่มือผู้ใช้](../project/STUDIO_USER_GUIDE.md)
- [บันทึกการตัดสินใจ](../project/DECISION_LOG.md)

## แหล่งโค้ดที่ใช้ตรวจ CURRENT

| ขอบเขต | Source |
|---|---|
| Desktop / CLI | [ui.py](../../engine/src/line_sticker_pipeline/ui.py), [cli.py](../../engine/src/line_sticker_pipeline/cli.py) |
| Orchestration / worker | [pipeline.py](../../engine/src/line_sticker_pipeline/pipeline.py), [parallel.py](../../engine/src/line_sticker_pipeline/parallel.py) |
| Image processing | [engine.py](../../engine/src/line_sticker_pipeline/engine.py) |
| Scan / state / lock | [scanner.py](../../engine/src/line_sticker_pipeline/scanner.py), [jobdb.py](../../engine/src/line_sticker_pipeline/jobdb.py), [locking.py](../../engine/src/line_sticker_pipeline/locking.py) |
| QA / package | [validator.py](../../engine/src/line_sticker_pipeline/validator.py), [visualqa.py](../../engine/src/line_sticker_pipeline/visualqa.py), [packaging.py](../../engine/src/line_sticker_pipeline/packaging.py) |

## การตรวจเอกสารฉบับนี้

ตรวจเทียบลำดับ CURRENT กับ source, ตรวจ relative links, code fences และการจับคู่ alt/opt/loop/end ใน sequence diagrams รวม 5 เอกสารและ 13 Mermaid blocks; ผ่าน structural checks และ git diff whitespace check เมื่อ 2026-09-07 ไม่ได้ทดสอบ render ของ Mermaid ทุก viewer และไม่ได้รัน software regression ใหม่เพราะรอบนี้แก้เฉพาะเอกสาร

## กระบวนการ Document Driven

ข้อเสนอ → ระบุ requirement/acceptance criteria → แก้ Pipeline/Sequence/Contract ที่เกี่ยวข้อง → ทีมทบทวนผลกระทบ → ย้ายบัตรเป็น Ready → เขียนโค้ด → ทดสอบ → แนบหลักฐาน → ปรับสถานะเอกสาร → Done

PM ดูแลความครบถ้วนของบัตร; Software Engineer ดูแลความตรงกับโค้ด; Graphic Engineer/Designer ดูแลความถูกต้องของภาพ; Tester ดูแลเงื่อนไขผ่าน/ไม่ผ่าน; Marketing ตรวจความอ่านง่ายและความเหมาะสมของชุดที่ส่งมอบ การแก้เอกสารไม่ถือเป็นการส่งอีเมลหรือเผยแพร่ให้บุคคลภายนอกอัตโนมัติ

- [Single-sticker preview and reprocessing](SINGLE_STICKER.md): isolated render, revision references and freshness.
- [Manual mask editor](MASK_EDITOR.md): alpha editing, selection, revision persistence and sequence.
- [Workflow and UX control review](WORKFLOW_UX_REVIEW.md): use cases, control decisions, pipeline and validation.
- [Review and export workflow](REVIEW_EXPORT.md): per-frame approvals, navigation and latest PNG collection.

Optional post-processing: [Canvas preparation](CANVAS_PREPARATION.md).
