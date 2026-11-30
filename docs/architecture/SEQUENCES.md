# Sequence diagrams

ฉบับ 1.0 • 2026-09-07 • อ่านคู่กับ [Pipelines](PIPELINES.md) และ [Contracts](DATA_CONTRACTS.md)

Mermaid ใช้แสดงลำดับการสื่อสาร; ลูกศรกลับหมายถึงผลลัพธ์ ไม่ใช่ network ทุก participant ใน CURRENT เป็นส่วนของแอป/ไฟล์ในเครื่อง

## SQ-01 — CURRENT: เริ่มงานและรับผลลัพธ์

P-01/P-04/P-05; precondition: input directory มีจริงและไม่ซ้อน output; postcondition สำเร็จ: PNG และรายงานถูกสร้าง แต่ยังต้องตรวจภาพ

```mermaid
sequenceDiagram
    actor User as ผู้ใช้
    participant UI as Desktop
    participant Worker as PipelineWorker (QThread)
    participant P as ProductionPipeline
    participant Store as SQLite / Lock
    participant Scan as Scanner
    participant Pool as ProcessPool
    participant QA as Technical / Visual QA
    participant FS as Output files
    User->>UI: เลือกโฟลเดอร์ config และเริ่ม
    UI->>Worker: run()
    Worker->>P: run_folder(config, options, callbacks)
    P->>P: ตรวจ path
    P->>Store: เปิด DB และขอ lock
    P->>Scan: scan_folder และ SHA-256
    Scan-->>P: unique images + duplicates
    P->>Store: READY แล้ว PROCESSING
    P->>Pool: dispatch หนึ่ง task ต่อชีต
    loop เมื่อแต่ละชีตเสร็จ
        Pool-->>P: sheet result
        P->>Store: QA_PENDING
        P-->>Worker: progress
        Worker-->>UI: progress signal
    end
    P->>Store: PASSED (ปัจจุบันตั้งก่อน validator)
    alt line_sticker
        P->>QA: validate_many
        QA-->>P: technical results
    else frame_crop
        Note over P,QA: ข้าม technical sticker validation
    end
    Note over P,FS: เส้นทางต่อไปนี้สำหรับงานที่ไม่มี technical failure
    P->>FS: copy temp / ลบ final เก่า / replace final
    opt line_sticker
        P->>QA: inspect_many(final_paths)
        QA->>FS: visual report + contact sheet
        QA-->>P: REVIEW_REQUIRED + automated_status
    end
    P->>P: คำนวณ package blockers
    opt package enabled และไม่มี blockers
        P->>FS: Builder สร้าง main / tab / ZIP
    end
    P->>Store: COMPLETED
    P->>FS: production_report.json
    P->>Store: ปล่อย lock และปิด DB
    P-->>Worker: report
    Worker-->>UI: finished signal
    UI-->>User: Preview และสถานะ package
```

CLI แทน UI/Worker โดยเรียก P โดยตรงและแสดง progress ทาง stdout ข้อผิดพลาดออกจากเส้นทางสำเร็จข้างต้นไป SQ-03; ปัจจุบัน COMPLETED ถูกตั้งก่อนเขียน production report จึงยังเกิด report-write failure ภายหลังได้

## SQ-02 — CURRENT: ประมวลผลหนึ่งชีต

P-02; output ของ worker ใช้ work directory แยกด้วย hash ของ source path

```mermaid
sequenceDiagram
    participant Pool as ProcessPool
    participant E as StickerEngine
    participant Img as OpenCV / NumPy / Pillow
    participant FS as Work files
    Pool->>E: process_sheet(source, output_dir)
    E->>Img: decode BGR / detect_frames
    Img-->>E: กรอบเรียงตามแถว
    alt ไม่พบกรอบ
        E-->>Pool: ValueError
    else พบกรอบ
        loop ทุกกรอบ
            E->>Img: inset และ crop ครั้งเดียว
            alt frame_crop
                E->>FS: RGB PNG ขนาด crop
            else line_sticker
                opt remove_frame_numbers
                    E->>Img: เติมสีพื้นในพื้นที่เลข 55 x 42
                end
                E->>Img: estimate BG / border-connected mask / alpha
                E->>Img: crop alpha bounds / premultiplied resize
                E->>Img: fit canvas
                E->>FS: RGBA PNG
            end
            E->>FS: อ่าน file size และ SHA-256
        end
        E->>FS: sheet_report.json
        E-->>Pool: sheet report
    end
```

## SQ-UI-01 — CURRENT: active Batch UI to Engine

สถานะ: implementation slice ตรวจ source + automated tests วันที่ 2026-11-08

```mermaid
sequenceDiagram
    actor U as User
    participant UI as BatchWindow
    participant Project as BatchProject
    participant Worker as BatchWorker QThread
    participant Queue as run_project / ProcessPool
    participant Pre as Sheet preflight / detectors
    participant Single as Single-sticker preview service
    participant E as StickerEngine.process_sheet
    participant OR as OpenRouter client
    participant QA as Validator / VisualQaInspector
    participant FS as Work files / manifest

    U->>UI: Add/select sheets; optionally load preset/project
    UI->>Project: Show effective sheet analysis + AI modes
    Note over UI,Project: Modes are disabled for sticker-specific targets; project defaults migrate missing fields to Grid + Off
    opt User inspects an Unframed sheet
        U->>UI: Inspect sheet / expected count
        UI->>Pre: Analyze local candidate regions
        Pre-->>UI: Ordered masks, mask SHA-256, bounds, status and count
        UI-->>U: Cyan silhouette overlay; toggle masks or double-click candidate
        opt User previews one candidate
            UI->>Single: Preview sticker with candidate alpha mask
            Single-->>UI: Prepared preview and natural cut
        end
    end
    U->>UI: Run selected or all
    alt Selected sheet mode is On or Auto
        UI-->>U: Explain source-image transfer and possible provider charges
        U->>UI: Confirm this run or cancel
        alt Cancel consent
            UI-->>U: Do not create worker or start network request
        else Consent granted
            UI->>UI: Continue run confirmation and output selection
        end
    else All selected modes Off
        Note over UI,OR: No consent prompt or provider request
    end
    Note over UI,Worker: Cancel returns from start() here; subsequent worker steps require consent
    UI->>Worker: Start with project snapshot
    Worker->>Queue: run_project(project, destination, ids)
    Queue->>FS: Create run manifest and isolated work paths
    loop Each selected sheet
        Queue->>Pre: Verify source hash
        alt Grid mode
            Queue->>Pre: Detect frames/crops; compare expected count
        else Unframed mode
            Note over Queue,E: No geometry preflight here; Engine receives expected_count
        end
        alt Grid geometry/count rejects
            Pre-->>Queue: Error; no process_sheet outputs
        else Grid preflight passes or Unframed mode
            Queue->>E: process_sheet(source, output_dir, expected_count / overrides)
            E->>E: Detect regions; for unframed, create ordered masks + SHA-256
            alt Unframed mask hash differs from Inspect
                E-->>Queue: Fail closed before AI request and PNG writes
            else Grid mode or inspected masks match
                alt AI policy requests review
                    E->>OR: Send resized image after UI consent
                    OR-->>E: Advisory + optional usage telemetry
                else local-only
                    Note over E,OR: Off / Auto not triggered
                end
                alt Unframed report status is not ok
                    E->>E: Block regardless of AI advice; export no sticker files
                    E-->>Queue: Failed with analysis reason
                else Grid or unframed status ok
                    E->>FS: Natural cuts, prepared PNGs, sheet_report.json
                    E-->>Queue: Full engine report with analysis/AI state
                    Queue->>QA: Validate output and build visual QA
                    QA-->>Queue: Technical / visual status
                end
            end
            Queue->>Queue: Persist analysis/AI report with job outcome
        end
    end
    Queue-->>Worker: Outcomes
    Worker-->>UI: Completed / failed + paths/status
    UI-->>U: Preview, review status and available AI advice/usage
```

**Current parity contract:** Inspect stores a signature over source hash, expected count, sheet settings and sticker overrides plus the SHA-256 of the ordered binary masks. BatchWindow blocks Run if source/config/count inputs changed; the worker independently verifies source bytes; Engine deterministically reanalyzes and compares mask hashes before AI requests or PNG writes. Older projects without an inspected mask hash retain the prior no-Inspect run path.

## SQ-UI-02 — TARGET: governed mode selection, visual preflight and traceable AI review

See [UI / Engine integration plan](UI_ENGINE_INTEGRATION_PLAN.md) for the binding component diagram, target sequence, privacy behavior and acceptance tests. This remains TARGET until UI-UNFRAMED-PREFLIGHT through UI-INTEGRATION-QA pass.

## SQ-03 — CURRENT: error และ cancellation

P-06; แสดงทางเลือกเหตุการณ์แยกกัน ไม่ได้เกิดทุก branch ใน run เดียว

```mermaid
sequenceDiagram
    actor User as ผู้ใช้
    participant W as UI / Worker
    participant P as Pipeline
    participant Pool as ProcessPool
    participant DB as JobStore
    alt ผู้ใช้ยกเลิก
        User->>W: Cancel
        W->>W: ตั้ง threading.Event
        Pool-->>P: future เสร็จ
        P->>P: ตรวจ should_cancel
        P->>Pool: cancel pending futures
        Note over P,Pool: งานที่เริ่มแล้วอาจยังทำต่อ; shutdown อาจรอ
        P->>DB: CANCELLED (best effort)
        P-->>W: ProcessingCancelled
        W-->>User: cancelled signal
    else Technical validation fail
        P->>DB: FAILED สำหรับ jobs ในรอบ
        P-->>W: RuntimeError
        W-->>User: failed signal
    else Decode / worker / IO exception
        Pool-->>P: exception หรือเกิด IO exception ใน Pipeline
        Note over P,DB: ยังไม่มี generic failure finalization ทุก job
        P-->>W: exception
        W-->>User: failed signal
    end
    Note over P,DB: cleanup ปิด DB ใน finally และปล่อย lock หากถืออยู่
```

เมื่อ exception เกิดก่อน final replacement ผลเก่ามักยังอยู่; หลังเริ่ม final replacement ไม่รับประกันว่าจะเหลือชุดสมบูรณ์ ต้องไม่บอกผู้ใช้ว่า rollback สำเร็จโดยไม่มีการตรวจ

## SQ-04 — TARGET: นำเข้าและแก้กรอบก่อนตัด

P-03; proposed participants ยังไม่มี implementation

```mermaid
sequenceDiagram
    actor User as Designer
    participant UI as Project UI
    participant Project as Project Service
    participant Detect as Frame Detector
    participant Store as Revision Store
    User->>UI: Import sheet
    UI->>Project: import(source)
    Project->>Store: source snapshot + hash
    Project->>Detect: propose frames
    Detect-->>UI: boxes + detection warnings
    loop จนกรอบถูกต้อง
        User->>UI: เพิ่ม ลบ ลาก หรือเรียงกรอบ
        UI->>Project: validate boxes
        Project-->>UI: valid หรือแจ้งตำแหน่งผิด
    end
    User->>UI: Confirm frames
    UI->>Project: save frame revision
    Project->>Store: frames + revision + invalidate dependents
    Project-->>UI: พร้อมสร้าง mask
```

## SQ-05 — TARGET: แก้ mask โดยไม่ทำลายต้นฉบับ

P-03; precondition: frame revision valid; เปลี่ยน mask แล้ว approval เดิมต้องหมดอายุ

```mermaid
sequenceDiagram
    actor User as Designer
    participant UI as Mask Editor
    participant Mask as Mask Service
    participant Render as Render Service
    participant Store as Revision Store
    UI->>Mask: create(frame revision, algorithm config)
    alt วิธีประมวลผลพร้อม
        Mask-->>UI: alpha mask + provenance
    else AI model ไม่พร้อม
        Mask-->>UI: แจ้งข้อผิดพลาดและวิธีอื่นที่เลือกได้
    end
    loop แก้ไขและตรวจ
        User->>UI: erase / restore / protect / undo
        UI->>Mask: apply edit in crop coordinates
        Mask-->>UI: updated mask
        UI->>Render: preview(source, mask, profile)
        Render-->>UI: light / dark / checkerboard preview
    end
    User->>UI: Save
    UI->>Store: mask revision + edit history
    Store->>Store: invalidate render / QA / approval / package
    Store-->>UI: saved revision ID
```

## SQ-06 — TARGET: อนุมัติและส่งออกชุด

P-04/P-05; Gate ต้องตรวจ revision ใหม่อีกครั้งก่อน commit เพื่อป้องกันภาพเปลี่ยนระหว่างสร้าง package

```mermaid
sequenceDiagram
    actor Reviewer as ผู้ตรวจภาพ
    participant UI as Review UI
    participant QA as QA Service
    participant Store as Revision / Approval Store
    participant Export as Export Service
    participant FS as Versioned Output
    UI->>QA: validate(render revision, profile)
    QA-->>UI: findings + technical result
    Reviewer->>UI: inspect / approve หรือ request changes
    alt ต้องแก้
        UI->>Store: CHANGES_REQUESTED + findings
    else อนุมัติ
        UI->>Store: approval(revision hash, reviewer, time)
        UI->>Export: export selected revisions + main/tab selection
        Export->>Store: ตรวจ approval และ revision ของทุกภาพ
        alt gate ไม่ผ่าน
            Export-->>UI: blocked พร้อมรายการเหตุผล
        else gate ผ่าน
            Export->>FS: สร้าง staging revision
            Export->>QA: validate stickers / main / tab / ZIP
            QA-->>Export: result
            Export->>Store: recheck revisions unchanged
            alt validation ผ่านและ revision ตรง
                Export->>FS: commit revision และเปลี่ยน latest pointer
                Export-->>UI: package + manifest + report
            else validation fail หรือ revision เปลี่ยน
                Export-->>UI: blocked; เก็บ latest สำเร็จเดิม
            end
        end
    end
```

## SQ-07 — TARGET: ทำต่อหลัง interruption

P-06; reuse ได้เฉพาะขั้นที่ source/config/engine/model version และ artifact hash ตรงทั้งหมด

```mermaid
sequenceDiagram
    actor User as ผู้ใช้
    participant App as Project App
    participant Store as Run Store
    participant Verify as Artifact Verifier
    participant Queue as Job Queue
    User->>App: Open project หลังหยุดกลางทาง
    App->>Store: load interrupted run
    App->>Verify: validate checkpoints + ownership
    Verify-->>App: reusable และ invalid stages
    App-->>User: แสดงขั้นที่ต้องทำใหม่
    User->>App: Resume
    App->>Queue: enqueue invalid stages และ dependents
    Queue->>Store: persist stage result / error
    Queue-->>App: progress และ outcome
```

## SQ-08 — TARGET process: เปลี่ยนข้อกำหนดถึงส่งมอบ

P-07; บทบาทเป็นความรับผิดชอบในการ review ไม่ได้ระบุว่าต้องใช้ agent หรือคนจำนวนเท่านี้

```mermaid
sequenceDiagram
    actor Requester as ผู้เสนอ
    participant PM as PM / Process
    participant Eng as Software / Graphic / AI
    participant QA as Tester / Designer
    participant Docs as Repository docs
    Requester->>PM: feature หรือ defect พร้อมตัวอย่าง
    PM->>Docs: requirement + acceptance + Kanban ID
    Eng->>Docs: Pipeline / Sequence / Contract impact
    QA->>Docs: test cases และ visual criteria
    PM->>PM: Ready เมื่อข้อกำหนดพร้อม
    Eng->>Eng: implement และ regression tests
    Eng->>QA: code + artifacts + evidence
    alt ไม่ผ่าน
        QA-->>Eng: findings อ้าง requirement
    else ผ่าน
        QA->>Docs: verification evidence
        PM->>Docs: update CURRENT / release notes / Done
    end
```


## SQ-NEW-01 — TARGET: แผ่นสติกเกอร์ไม่มีกริด

เส้นทางนี้เพิ่ม analyzer แบบ deterministic ในเครื่อง โดยไม่เปลี่ยนเส้นทางกริดเดิม ผู้ใช้ตรวจ mask/ขอบเขตก่อน commit; count mismatch หรือ confidence ต่ำต้อง block การตัด

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Desktop / CLI
    participant W as Workflow service
    participant A as Sheet analyzer
    participant S as Silhouette segmenter
    participant P as Preflight
    participant E as StickerEngine
    participant Q as QA
    participant F as Output
    U->>UI: Select unframed-sheet mode and source
    UI->>W: Analyze(source, config)
    W->>A: analyze(image, mode, hints)
    A->>A: Estimate border background; preserve source
    A->>S: Segment background-connected regions; retain white outline
    S-->>A: Candidate masks, bounds, confidence
    A-->>W: AnalysisResult (common region contract)
    W->>P: Count, overlap, bounds, confidence checks
    P-->>UI: Preview masks and warnings
    alt user edits or accepts all gates
        U->>UI: Confirm/edit regions
        UI->>W: Commit analysis result
        W->>E: Cut from committed masks and bounds
        E->>Q: Natural cuts and prepared PNGs
        Q-->>UI: Technical and visual review evidence
    else count mismatch or low confidence
        P-->>UI: Block processing; preserve edits and source
    end
```

## SQ-NEW-02 — TARGET: Existing framed-grid path

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Desktop / CLI
    participant W as Workflow service
    participant G as Frame detector
    participant P as Preflight
    participant E as Existing StickerEngine path
    U->>UI: Select framed-grid mode
    UI->>W: Analyze(source, grid settings)
    W->>G: detect_ink_frames_with_diagnostics(image)
    G-->>W: Rects and inferred rects
    W->>P: Count, geometry, crop-risk checks
    P-->>UI: Preview and inferred-frame warnings
    alt expected count valid and user accepts
        U->>UI: Confirm
        UI->>E: Process existing frame records
        E-->>UI: Natural cuts, canvas outputs, reports
    else mismatch or unsafe geometry
        P-->>UI: Block; do not weaken thresholds
    end
```
