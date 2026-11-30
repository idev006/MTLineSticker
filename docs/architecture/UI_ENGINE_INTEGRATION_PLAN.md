# UI and Engine integration plan

Status: ENGINE / UI INTEGRATION IMPLEMENTED · FINAL QA OPEN · 2026-11-08

Scope: connect the current desktop Batch workspace to the Engine's `grid` / `unframed` analysis and OpenRouter `off` / `on` / `auto` review modes. The Engine gate, active mode controls, migration, consent, mask preflight, AI result propagation, stale-inspect guard and Inspect/Run mask parity gate are implemented. Native interactive review and affirmative-consent live UI verification remain open.

## Pre-implementation audit snapshot

| Observation | Evidence | Impact |
|---|---|---|
| The desktop entry point launches `BatchWindow`. | `engine/src/line_sticker_pipeline/ui.py:main()` instantiates `BatchWindow`; the installed desktop script points to this entry point. | The Batch workspace is the UI users actually run. |
| Active Batch `SettingsForm` exposes Grid/Unframed and AI Off/On/Auto. | `batch_ui.py` adds both selectors to the Analysis / AI tab on defaults and whole-sheet forms. | The user can view and choose effective modes in the desktop entry point. |
| Analysis and AI modes are sheet-scoped; sticker targets disable these controls. | `BatchProject.update()` rejects mode fields at sticker scope; preset loading filters them at sticker scope. | Existing per-sticker render overrides remain separate from sheet analysis. |
| On/Auto runs require per-run remote consent before worker creation. | `BatchWindow.start()` prompts based on effective modes of selected enabled sheets; Cancel returns before output selection or worker creation. | A loaded On/Auto project is visible and cannot silently start network work. |
| Batch sheet preflight only renders frame/crop geometry. | `workflow_ui.PreflightDialog` uses `inspect_sheet`; `sheet_preflight.inspect_sheet()` calls `detect_frame_diagnostics()` and `geometry_report()`; neither returns or draws unframed masks. | A no-grid user cannot visually verify the silhouette segmentation that will determine alpha. |
| The batch adapter drops Engine analysis/AI diagnostics. | `batch_project._run_sheet()` receives the `process_sheet()` report but returns only paths, inferred frames and grid warnings. `run_project()` persists those reduced outcomes. | AI advice, Auto-unavailable warnings, ambiguity counts, latency and cost are absent from the Batch workspace result view. |
| Unframed fail-closed behavior differs by entry path. | `StickerEngine.detect_frame_diagnostics()` raises when analyzer status is non-`ok`, but `process_sheet()` only checks whether `rects` is empty and does not reject a non-`ok` status if rectangles exist. `run_project()` preflights through `detect_frame_diagnostics()`; `ProductionPipeline` calls `process_sheet()` directly. | CLI/production and Batch adapters can disagree on whether a review-required analysis may export. Unify this safety gate before relying on preflight-only UI blocking. |
| Project migration needs an explicit compatibility test. | `BatchProject.load()` constructs `EngineConfig(**data['defaults'])` with strict fields and has no defaults migration; current round-trip tests only cover newly saved projects. | Older Batch project files created before new Engine fields may fail to load; this is a compatibility risk pending a fixture test. |
| Existing tests prove Engine/CLI behavior but not the running Batch UI integration. | `test_unframed_pipeline_integration.py` covers preset/CLI and production pipeline; search of Batch UI tests finds no mode controls, no mask-preview test and no AI-report propagation test. | UI-to-Engine regressions can pass the current headless suite. |

The audit observations above describe the pre-implementation state. Implementation has since added active Batch controls, sheet-scope enforcement, project migration, per-run consent, a shared Engine fail-closed gate, silhouette-mask preflight, and AI result propagation. See the current implementation table below. The earlier `MainWindow` remains a parallel legacy adapter.

### Current implementation state

| Capability | State | Evidence |
|---|---|---|
| Engine blocks unframed non-`ok` analyses before writing output | Done | Parametrized Engine regression covers AI Off and mocked On advice. |
| Active Batch mode controls, sheet-only scope, legacy migration and On/Auto consent | Done | Qt and BatchProject regressions; full automated suite passed. |
| Unframed preflight mask overlay, bounds, status and count | Done | `inspect_sheet()` returns candidate masks/diagnostics/signature; `PreflightDialog` displays cyan fill and visibility toggle; count mismatch is shown as blocking. |
| AI decision/trigger/usage and Engine diagnostics persisted/displayed | Done | Batch outcomes and `SheetJob.analysis_report` retain Engine diagnostics, including fail-closed errors; active properties/results show status, triggers, advice, latency and provider usage. |
| Manual interactive UI review | Backlog | Automated Qt coverage is offscreen; manual layout/usability review remains open. |
| Inspect/Run mask parity | Done | Ordered shape+pixel SHA-256 is stored after Inspect and checked before AI or PNG writes; mismatch fails closed. |

## Design decisions

1. Keep analysis, segmentation, OpenRouter policy, config validation and image processing in Engine/service modules. Qt widgets select options, render returned analysis overlays, gather consent and show reports; they do not implement segmentation or decide AI triggers. The Engine's non-`ok` fail-closed gate is implemented.
2. Make `analysis_mode` and `ai_mode` **sheet-scoped**. They belong in project defaults and whole-sheet overrides. Disable them when the settings target is a sticker number because detection and AI review operate once per sheet. Existing per-sticker rendering overrides remain intact.
3. Make the selected modes visible in the active Batch workspace and summary. Defaults remain Grid + AI Off. A loaded project or preset must show its effective mode explicitly.
4. The local unframed Inspect preflight returns ordered regions, alpha masks, count, bounds, local diagnostics and warnings. The UI overlays masks and displays status/count. A source hash + expected count + effective sheet/sticker config signature and ordered mask SHA-256 are stored after Inspect; BatchWindow blocks Run if source/config/count inputs changed. The worker checks source integrity and the Engine deterministically reanalyzes. Before AI review or PNG writes, Engine compares the freshly computed ordered mask SHA-256 with the inspected hash and fails closed on any difference. Count mismatch and non-`ok` Engine status block export; expected count is never relaxed automatically.
5. No network request occurs from opening a sheet, changing a control, loading a project or previewing local masks. The active UI now asks for per-run confirmation if selected sheets use On/Auto, before it creates a worker. Off requires no consent and makes no request. Auto sends only when an Engine local trigger matches.
6. AI remains advisory. Batch results surface `not requested`, advisory, unavailable or failed, trigger reasons, advice, latency and provider usage/cost when returned. Auto preserves local outputs if the API fails; unframed safety failures remain blocked regardless of advice. AI never mutates masks or pixels.
7. Persist mode selection and AI review metadata with the owning sheet/run while keeping API keys out of project files and reports. Migrate older projects to Grid + Off and preserve existing per-sheet and per-sticker rendering settings.

## Component boundaries

```mermaid
flowchart LR
    User[User]
    UI[BatchWindow Qt adapter]
    Consent[Per-run upload consent]
    Project[BatchProject / StudioConfig]
    Preflight[SheetAnalysisService]
    Grid[Grid detector]
    Flat[Unframed segmenter]
    Worker[BatchWorker]
    Engine[StickerEngine / ProductionPipeline]
    Router[OpenRouterClient]
    QA[Validator / VisualQaInspector]
    Store[Run manifest / project / reports]

    User --> UI
    UI --> Project
    UI --> Preflight
    Preflight --> Grid
    Preflight --> Flat
    Preflight --> UI
    UI --> Consent
    Consent --> Worker
    Project --> Worker
    Worker --> Engine
    Engine --> Router
    Engine --> QA
    Engine --> Store
    QA --> Store
    Store --> UI
```

Boundary rule: detectors return geometry/masks/diagnostics; Engine services own policy and pixels; Pipeline/BatchProject own scheduling, persistence and path safety; Qt owns selection, consent, visualization and result presentation. All API, analysis and render work stays off the UI thread.

## Target sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as BatchWindow
    participant Project as BatchProject / Preset
    participant Preflight as Sheet Analysis Service
    participant Engine as StickerEngine / Pipeline
    participant Router as OpenRouter client
    participant QA as Technical and Visual QA

    User->>UI: Select sheet analysis mode and AI mode
    UI->>Project: Save sheet-scoped config; show effective values
    User->>UI: Inspect sheet
    UI->>Preflight: Analyze locally (source hash + config)
    Preflight-->>UI: Regions, masks, count, uncertainty and bounds
    UI-->>User: Overlay masks and show proof preview / blocking findings
    User->>UI: Confirm run
    alt AI mode On or Auto
        UI-->>User: Show remote-data notice and sheets to be uploaded
        User->>UI: Confirm this run's remote review
    else Off
        Note over UI,Router: No request and no key access
    end
    UI->>Engine: Run selected sheets with immutable effective config
    Engine->>Preflight: Verify / reuse source-bound analysis
    alt Mode On
        Engine->>Router: Review every selected sheet
    else Mode Auto and trigger true
        Engine->>Router: Review uncertain sheet; record trigger
    else Mode Off or Auto trigger false
        Note over Engine,Router: Local-only path for this sheet
    end
    Router-->>Engine: Advisory + provider usage (if returned)
    Engine->>QA: Local cuts, prepared canvas and report
    QA-->>UI: Technical result, visual-review requirement, AI status
    UI-->>User: Per-sheet result; visual approval remains human
```

The preflight service should avoid doing expensive analysis twice. The implementation should choose either an immutable in-memory/run artifact keyed by source hash + effective config, or deterministic re-analysis with an explicit equality check before commit. Do not silently use stale masks after source/settings change.

## Kanban plan and gates

WIP limit: 2 implementation cards at a time. Sequence: UI contract → Engine fail-closed consistency + active UI controls/privacy → mask preflight → result propagation → UI integration and real review. Manuals update after UI behavior stabilizes; update both Thai Markdown and generated HTML.

Diagram change gate: every card that changes an actor boundary, decision order, data contract, or error path must update its CURRENT and TARGET Mermaid sequence/component diagrams before the card can enter Ready. Acceptance tests should name the diagram step/branch they exercise; Done requires the CURRENT diagram to match the merged code.

### UI-ENG-CONTRACT — Done (design only)

- Define sheet-scoped mode precedence, project/preset migration, analysis-result schema and AI-result schema.
- Update the CURRENT/TARGET sequence diagram and UI guide language.
- Acceptance evidence: project tests cover Grid + Off migration, sheet mode persistence, sticker scope rejection, preservation of other sticker overrides, and older report-field migration.

### UI-ENGINE-GATE — Done

- Make non-`ok` unframed analysis block output through `process_sheet()` / ProductionPipeline as it already does through `detect_frame_diagnostics()` / BatchProject.
- Acceptance evidence: `test_unframed_review_required_fails_closed_even_with_regions_and_ai_advice` covers Off and mocked On advice; both block before writing PNGs. Existing valid production integration remains green. Full suite: 294 passed, 9 skipped.

### UI-MODE-CONTROLS — Done

- Add analysis and AI mode controls to the actual `BatchWindow` defaults and whole-sheet settings; disable them in sticker-specific settings.
- Show data-transfer warning and require confirmation immediately before a run that can send selected images.
- A loaded preset/project showing On/Auto must be visibly labeled and cannot start a remote request until the current run receives consent.
- Acceptance evidence: active-window Qt test reads both modes, disables them at sticker scope, and cancels Auto consent before output selection or worker creation. Project migration/scope tests pass; preset loading filters modes at sticker scope. Defaults remain Grid + Off.

### UI-UNFRAMED-PREFLIGHT — Done

- Show candidate mask overlays, bounds, expected-count comparison, confidence/status and a visibility toggle. Candidate selection opens crop preview; proofing of actual exported PNGs remains in Results.
- Engine blocks unsafe/mismatched results; Inspect remains read-only and grid preflight is preserved.
- Acceptance evidence: unframed fixture returns two masks; Qt test verifies mask visibility, toggle, count mismatch note and stale-signature Run block. Worker test checks source integrity; Engine test blocks non-`ok` before PNG writes. Preview/Run rerun the deterministic analyzer; ordered shape+pixel mask SHA-256 is persisted and compared before AI or PNG output.

### UI-AI-RESULTS — Done

- Carry Engine diagnostics and AI result/trigger/error/usage through `_run_sheet()`, `run_project()`, project persistence and result UI.
- Acceptance evidence: Off/not-requested and local trigger reasons survive worker outcomes; the UI renders status, advice, latency and usage if present; advice is labeled non-authoritative; missing fields are omitted; summary test excludes secret-like fields. Engine failure diagnostics survive a spawned worker.

### UI-INTEGRATION-QA — Backlog

- Automated worker, migration, selected-sheet/per-sticker settings, mask visibility, stale settings and mask parity paths are covered. Remaining: affirmative-consent live UI request/response evidence and manual native desktop layout/usability review.
- The opt-in live UI attempt with a generated fixture hung without a result and was interrupted; request status is unverified and was not retried. Existing Engine-level live OpenRouter evidence is separate and does not close this UI gate.
- Acceptance: full regression passes; 0 requests in Off/canceled-consent cases; AI On call count equals selected sheets; Auto call count matches recorded trigger decisions; source hash unchanged; output groups and AI reports reconcile exactly; native typography/layout is reviewed.

### UI-DOCS — Done

- Update `docs/user/USER_MANUAL_TH.md`, `docs/project/BATCH_WORKSPACE_GUIDE.md`, and generated `docs/user/USER_MANUAL_TH.html` after implementation.
- Acceptance: manual steps match the shipped BatchWindow; generated HTML is rebuilt and checked against Markdown; screenshots/proofs use current UI.

## KPI and severity

| KPI | Acceptance |
|---|---|
| Mode discoverability | Both analysis modes and all three AI modes are exposed in active BatchWindow and mapped to EngineConfig |
| Consent safety | On/Auto cannot create a worker until consent; Off does not call the provider; cancellation creates no worker |
| Preflight correctness | Exact expected item count; 100% candidate regions shown; 0 unsafe export on non-`ok` status, overlap or out-of-bounds |
| Report traceability | 100% of jobs reaching Engine preserve local analysis and AI state, including Engine fail-closed errors |
| Output parity | UI path produces the same natural/canvas hashes as the headless path for pinned fixtures under the same config |
| Responsiveness | Image analysis, process work and network requests never block the Qt main thread |
| Preservation | Source hashes unchanged; prior outputs retained; existing per-sheet and per-sticker settings remain independent |

Critical: hidden upload, exporting non-`ok` unframed results, silent missing sticker or stale/unshown segmentation mask. High: report loss, wrong mode/preset, UI freeze or output mismatch. Medium: poor grouping/accessibility or unhelpful copy. Do not lower Engine safety thresholds to improve UI pass rate.

## Implementation and QA evidence

Initial second-slice focused command across preflight, Batch report persistence/UI, Engine, OpenRouter and single-sticker preview: `.venv\\Scripts\\python.exe -m pytest engine/tests/test_unframed_pipeline_integration.py engine/tests/test_single_sticker.py engine/tests/test_safety_workflow.py engine/tests/test_batch_project.py engine/tests/test_batch_review_ui.py engine/tests/test_openrouter_client.py -q` — 48 passed. Stale-preview guarding has an additional focused Qt/project run. The opt-in real-source Batch Off test passed separately and verified 8 paired outputs and source integrity. The stale-signature checkpoint suite passed 298 passed, 10 skipped in 56.58s; it was superseded after the mask-parity gate below. Preview/Run use a source/config signature plus source-hash check and compare the ordered binary mask hash before any AI call or output write. Offscreen Qt visual review confirms mask/bounds rendering but not typography. A live OpenRouter UI attempt did not yield a result and was not repeated; no successful UI live call is claimed. Manual desktop review remains open. UI-INTEGRATION-QA remains open pending affirmative-consent live UI evidence and native typography/layout review. After adding the mask-parity gate, focused suite passed 34 passed, 1 skipped in 25.87s. An affirmative-consent Qt test verifies the UI passes the selected On job to a recording worker without contacting OpenRouter; `test_run_selected_ui.py` passes 5 tests. A synthetic Unframed Batch Inspect→worker→manifest E2E verifies eight paired outputs, canvas size/padding, mask-hash parity, report persistence and source integrity. Final suite: 301 passed, 10 skipped in 64.00s.
