# Data contracts, state และ traceability

ฉบับ 1.0 • 2026-09-07 • เจ้าของ: Software Engineering + Graphic Engineering

## CURRENT — ข้อมูลที่มีจริง

| Artifact | ข้อมูลหลัก | ผู้เขียน / ผู้อ่าน |
|---|---|---|
| EngineConfig | mode, canvas, inset, tolerance, softness, margin, number option, cleanup | UI/CLI → Engine |
| PipelineOptions | workers, recursive, package flags | UI/CLI → Pipeline |
| scan item | path, sha256, duplicate, bytes | Scanner → Pipeline |
| sheet_report.json | sheet, sheet_size, output_mode, frame/crop rect, output_file, output_size, bytes, sha256 | Engine → report consumer |
| worker result | sheet report + source_path + output_dir | Parallel runner → Pipeline; สอง field หลังไม่ได้เพิ่มลง sheet_report บนดิสก์ |
| jobs.sqlite3 | source_path unique, status, stage, progress, error, timestamps | Pipeline → JobStore/UI |
| visual_qa_report.json | REVIEW_REQUIRED, automated_status, human_review_required, issues, stickers | VisualQaInspector → Pipeline/UI |
| production_report.json | counts, output mode/folder, workers, technical failures, visual QA, blockers, package, jobs | Pipeline → UI/CLI |

SQLite มีตาราง events และ method event แต่ production flow ที่ตรวจยังไม่ได้เขียน event audit อย่างครบถ้วน; jobs เป็นแถวต่อ source path ไม่ใช่ run history และไม่มี enforced transition graph

ลำดับ output ของ batch ปัจจุบัน: sort source path → ลำดับช่องใน sheet → ตั้งชื่อ final 01.png เป็นต้นไป จำนวนและลำดับอาจเปลี่ยนเมื่อเพิ่มชีต จึงยังใช้เลขไฟล์แทน permanent sticker ID ไม่ได้

## CURRENT — State ที่ต้องตีความให้ถูก

```mermaid
stateDiagram-v2
    [*] --> DISCOVERED: new source
    DISCOVERED --> READY
    READY --> PROCESSING
    PROCESSING --> QA_PENDING: sheet result
    QA_PENDING --> PASSED: collected outputs
    PASSED --> FAILED: technical validation failure
    PASSED --> COMPLETED: final export and optional package
    READY --> CANCELLED: checkpoint
    PROCESSING --> CANCELLED: checkpoint
    QA_PENDING --> CANCELLED: checkpoint
```

แผนภาพเป็นเส้นทางหลักที่ code เรียก ไม่ใช่ข้อจำกัดที่ DB บังคับ; cancellation ยังเกิดจาก checkpoint อื่นได้ และ generic error อาจทิ้ง state เดิมไว้ ค่า PASSED ปัจจุบันไม่ใช่ human approval และอาจถูกตั้งก่อน technical validation ส่วน COMPLETED อาจเกิดก่อน report เขียนเสร็จ

## TARGET — Entity ที่ควรเพิ่ม

| Entity | Required fields ที่เสนอ | Invariant |
|---|---|---|
| Project | schema_version, project_id, set_id, source_refs | schema migration ต้องระบุได้ |
| Source | source_id, sha256, dimensions, snapshot_ref | snapshot ไม่ถูกแก้ |
| FrameRevision | frame_id, revision, source_id, rect, order | rect valid และอยู่ใน source |
| MaskRevision | mask_id, frame_revision, alpha_ref, hash, algorithm/version, edit_refs | mask ขนาดตรง crop |
| RenderRevision | sticker_id, revision, mask_hash, config_hash, profile_version, file_hash | ผล render อ้างย้อนถึง source ได้ |
| Finding | finding_id, revision, code, severity, message, region_optional | ผูกกับ revision และพิกัดที่ระบุ |
| Approval | revision_hash, reviewer, decision, timestamp, notes | เปลี่ยนภาพแล้วใช้ approval เดิมไม่ได้ |
| Run | run_id, config_hash, engine_version, stages, outcome, error | terminal outcome ของทุก job ต้องถูกบันทึก |
| ExportRevision | export_id, selected_revisions, main/tab hashes, profile, manifest, status | เปิดใช้ได้เมื่อครบและ valid ทั้งชุด |

รายการนี้เป็น specification ที่เสนอ ยังไม่มี schema/API ที่ implement แล้ว

## TARGET — Image และ coordinate contract

- Source coordinates: จุดกำเนิดซ้ายบน x ไปขวา y ลงล่าง หน่วยพิกเซล
- Rectangle: `[x, y, width, height]` ช่วงขวา/ล่างไม่รวมปลายทาง; crop pixel `(u,v)` ตรง source `(x+u,y+v)`
- Frame rect กับ crop rect เป็นคนละค่า; inset ต้องถูกใช้ครั้งเดียว
- Mask: grayscale uint8 ขนาดเท่า crop, 0 โปร่งใส 255 ทึบ; บันทึก alpha แยกจาก RGB
- Render: RGB/RGBA สัญญาสี sRGB, straight alpha ตอนเก็บไฟล์; ใช้ premultiplied alpha ชั่วคราวเมื่อ resize แล้วแปลงกลับ
- Input alpha และ orientation: TARGET ต้อง normalize และรักษา alpha เดิมก่อน segmentation; CURRENT decode สีไม่ได้รับประกันส่วนนี้
- UI zoom/pan ต้องแปลงพิกัดกลับ crop ก่อนแก้ mask ไม่บันทึกพิกัดจอเป็นพิกัดภาพ
- source hash + frame/mask/config/profile/engine version เป็น dependency key; ห้ามใช้เพียงชื่อไฟล์เป็น cache key

## TARGET — การหมดอายุของข้อมูล

```mermaid
flowchart LR
    S[Source revision] --> F[Frame revision]
    F --> M[Mask revision]
    M --> R[Render revision]
    C[Render config / profile] --> R
    R --> Q[QA results]
    Q --> A[Human approval]
    R --> A
    A --> E[Export revision]
```

เมื่อ parent เปลี่ยน descendants ต้องเป็น stale จนสร้าง/ตรวจใหม่; ประวัติเก่ายังอ่านได้ แต่ส่งออกเป็น latest ไม่ได้โดยอาศัย approval เก่า

## TARGET — แยก state สามชุด

| State family | ค่าที่เสนอ | ใช้ตอบอะไร |
|---|---|---|
| Run | QUEUED, RUNNING, SUCCEEDED, FAILED, CANCELLED, INTERRUPTED | โปรแกรมทำงานจบหรือยัง |
| Review | UNREVIEWED, CHANGES_REQUESTED, APPROVED, STALE | ภาพ revision นี้อนุมัติหรือยัง |
| Export | DRAFT, BLOCKED, BUILDING, READY, FAILED, STALE | ชุดนี้ส่งมอบได้หรือยัง |

SUCCEEDED ไม่เปลี่ยน Review เป็น APPROVED; APPROVED ไม่ข้าม technical gate และ READY ต้องอ้าง revision ที่ยังตรง

## Verification matrix สำหรับบัตรต่อไป

| งาน | Acceptance ที่ต้องมี | Diagram |
|---|---|---|
| Frame editor | ย้าย/เพิ่ม/ลบกรอบและ save/reopen ได้พิกัดเดิม | SQ-04 |
| Mask editor | zoom แล้วแปรงตรงจุด; undo คืน mask hash; ขอบขาวไม่หาย | SQ-05 |
| Approval | แก้ 1 pixel หรือ profile แล้ว approval/export เป็น stale | SQ-06 |
| Transactional export | จำลอง disk failure ระหว่างเขียนและเปลี่ยน pointer; รุ่นดีเดิมยังเปิดได้ | SQ-06 |
| Recovery | kill worker แล้วเปิดใหม่; reuse เฉพาะ hash/config ตรง | SQ-07 |
| Generic failure | ทุก job ใน run มี outcome/error ถูกต้อง ไม่มี false COMPLETED | SQ-03/SQ-07 |
| Cancellation | ยกเลิกระหว่าง stage ไม่สร้าง package ของ run ที่ยกเลิก | SQ-03/SQ-07 |

## Sharing contract สำหรับบุคคลภายนอก

ส่ง overview, pipeline และ diagram พร้อมป้าย CURRENT/TARGET และเลขฉบับ หากส่งรายงานงานจริงให้ทำสำเนาสำหรับส่งมอบ: ใช้ relative artifact references และ stable IDs แทน absolute local paths ตรวจว่าไม่มีข้อมูลของโครงการอื่นใน jobs report และแนบเฉพาะ assets ที่ได้รับอนุญาต การ redact สำเนาไม่แก้หลักฐานต้นฉบับภายใน

ยังไม่มี public HTTP API ใน CURRENT; ไม่ควรให้ partner เชื่อมโดยแก้ `.work` หรือ SQLite โดยตรง TARGET integration ควรผ่าน versioned contract และ error codes ที่ตกลงร่วมกัน
