# Studio Kanban

Current status is summarized in the latest dated iteration at the end. Older tables preserve delivery history and must not be read as a single current backlog. BG3 was reused historically for background modes; those are separate completed iterations. S5's original manual editor sub-scope is implemented; its optional AI adapter remains backlog. S11's broader checkpoint/lock design remains backlog beyond the sheet-boundary WF5 delivery.

Workflow: Backlog → Ready → In progress → Verification → Done. WIP limit: 2.
Definition of Done: requirement documented, implementation complete, relevant tests pass, sample evidence recorded, user instructions updated.

| ID | Work | Requirements | Status |
|---|---|---|---|
| S1 | Inspect repository/sample and document scope | R1–R7 | Done |
| S2 | Correct extraction and expose desktop/CLI controls | R1–R5 | Done |
| S3 | Folder safety and automated QA semantics | R6 | Done |
| S4 | Regression, sample visual verification, run guide | R7 | Done |
| S5 | Complex-background AI segmentation and manual mask editor | Future | Backlog |
| S6 | Signed executable and clean Windows machine UAT | Future | Backlog |

Evidence: STUDIO_QA_REPORT.md. Iteration completed with 26 tests passing; commercial artwork approval is separate from software delivery.

## Architecture documentation and next iteration — 2026-09-07

Architecture source: [document index](../architecture/README.md). TARGET diagrams are design proposals; implementation cards remain Backlog until acceptance criteria are ready. WIP limit remains 2.

| ID | Work | Traceability | Status |
|---|---|---|---|
| D1 | Document current/target pipelines, sequences, contracts and external overview | P-01–P-07, SQ-01–SQ-08 | Done |
| D2 | Align scope with framed-sheet input, individual LINE-ready PNG output, and root virtual environment | Confirmed scope / runtime | Done |
| E1 | Shared PathManager and portable work/config paths | ENGINE_FIRST E1 | Done |
| E2 | Validated JSON presets shared by CLI/Desktop | ENGINE_FIRST E2/E3 | Done |
| E3 | Headless serial/parallel parity tests and OS CI matrix | ENGINE_FIRST E4/E5 | Done |
| L1 | Windows BAT menu and shortcuts for setup, desktop, batch processing and tests | Easy installation/use; root .venv | Done |
| BG1 | Multi-color guided background engine and protected regions | BACKGROUND_GUIDANCE G-BG1–4 | Done |
| BG2 | Config v2 guidance persistence and v1 migration | G-BG6 | Done |
| BG3 | Native eyedropper dialog and shared preview renderer | G-BG5 | Done |
| BG4 | Automated + sample visual verification and guide | G-BG7 | Done |
| BG5 | Color-neutral edge decontamination and matte refinement | Residual visual fringe | Backlog |
| MS1 | Per-sheet guidance list and explicit status | MULTI_SHEET_GUIDANCE MS1/MS2 | Done |
| MS2 | Selected sheet picker and isolated Undo/Clear | MS3/MS4 | Done |
| MS3 | Mixed-color parallel parity, UI smoke and guide | MS5 | Done |
| BW1 | Independent project/job model, frame overrides and atomic persistence | BATCH_WORKSPACE BW1–3 | Done |
| BW2 | Resizable workbench and common/per-card proof colors | BW4–7 | Done |
| BW3 | Headless project runner, regression, native UI and guide | BW8 | Done |
| S7 | Editable frames and versioned project sources | P-03, SQ-04, G7 | Backlog |
| S8 | Revision-bound human approval and stale invalidation | P-04, SQ-06, G3 | Backlog |
| S9 | Versioned export, recovery and stale package handling | P-05, SQ-06, G1/G8 | Backlog |
| S10 | Run identities, enforced states and generic failure finalization | P-06, SQ-03/SQ-07, G2/G5 | Backlog |
| S11 | Stage cancellation, checkpoint resume and owner-aware locks | P-06, SQ-07, G4/G6 | Backlog |

S5 includes the mask editor in SQ-05; the AI adapter is optional future work, not a prerequisite for manual correction.

D1 evidence: five architecture documents, thirteen Mermaid blocks; source comparison and link/fence/sequence-block checks completed. See architecture index for verification limits. No implementation cards were closed by this documentation work.

D2 evidence: existing root `.venv` populated with desktop/test dependencies; all three PowerShell scripts parse successfully and use that interpreter. Root-environment regression: 26 passed in 31.65 s. Build script target corrected; executable build not run in this scope.

E1–E3 evidence: 36 tests passed in 38.67 s in root `.venv`; native Desktop preset roundtrip including hidden fields PASS; sample CLI with saved preset produced 10 stickers, zero technical failures. CI definition added only; remote OS runs not yet executed. Full last-used preset auto-restore remains future work; named Save/Load is complete.

L1 evidence: launcher environment check PASS; BAT menu launch/exit PASS; Process action with loaded preset and spaced output path produced 10 stickers and zero technical failures. Fresh-machine setup not claimed.

| SS1 | Shared single-sticker preview/reprocess engine, revision freshness, comparison UI | SINGLE_STICKER.md | Done |
| PC1 | Add pure black, bright green and magenta to shared proof palette; retain light-green default | Batch workspace guide | Done |
| PC2 | Add Magenta and Checkerboard to shared proof palette; retain bright-green default | Batch workspace guide | Done |
| CE1 | Conservative white-outline decontamination, per-frame controls and preset compatibility | SINGLE_STICKER.md | Done |
| ME1 | Manual alpha editor: connected selection, erase/restore, history, revision save | MASK_EDITOR.md | Done |
| UX1 | Review workflows/use cases; grouped scalar sliders, precise inputs, contextual mask radio controls | WORKFLOW_UX_REVIEW.md | Done |
| UX2 | Explicit numeric step buttons and visible disabled limits | Numeric UI regression | Done |
| PE1 | Direct result-card editor and local color replacement with RGBA history | MASK_EDITOR.md | Done |
| AU1 | Audit actual viewport clicks; source feedback, live tolerance and tool cursors | test_editor_clicks.py | Done |
| CW1 | Explicit replace/remove operations, source swatch, connected/all scope and preview | MASK_EDITOR.md | Done |
| RE1 | Persisted review, sequential editor and validated latest-output collection | REVIEW_EXPORT.md | Done |
| UX3 | Compact single-row workspace toolbar and reduced header margins | Native screenshot review | Done |
| UX4 | Use platform Qt style, palette and fonts instead of application QSS | Native UI smoke + 8 tests | Done |
| AB1 | Native About Us dialog with MT credit and package version | Native dialog smoke | Done |
| PK1 | Thai manual, engine-aligned sheet prompts, allowlisted installer ZIP and BAT helpers | Release audit: 75 passed, 1 private-sample skip | Done |

| PK2 | Two root launchers Install/Start; move helpers, refresh docs/ZIP | Path and ZIP checks | Done |
| RS1 | Fix multi-selection loss during refresh; Run selected actual-worker regression | test_run_selected_ui.py | Done |
| PA1 | Paint: size, opacity, hardness, alpha lock, eyedropper and one-stroke undo | Paint regressions + viewport smoke | Done |
| BG3 | Auto/remove/keep modes, alpha-preserving decode and white die-cut regressions | BACKGROUND_MODES.md | Done |
# Real-input audit follow-up (2026-09-20)

- [x] P1: Colored/light frame detection with four-side geometry evidence — real sample 40 crops; see BUA_PHUEAN_AUDIT.md.
- [ ] P1: User-confirmed grid overlay.
- [ ] P1: Expected sticker count and frame geometry validation before processing.
- [ ] P1: Separate frame/number cleanup from background removal for transparent sheets.
- [ ] P2: Unicode-safe CLI progress on Windows legacy console encodings.

- [x] Separate vivid printed color frame cleanup from background mode; checkbox, presets, protected marks, batch/preview parity — FRAME_CLEANUP.md.
- [x] FRAG1: Pale/ambiguous frame remnants via four-side color evidence, perimeter topology, alpha-island cleanup and 3 px artwork support zone; retain meaningful-opacity artwork and keep QA warnings.


- [x] CAN1: Optional post-process canvas engine; dimensions, transparent/solid background, center X/Y, proportional safe-area fit, 10 px default minimum padding, scope selection, preview with actual L/T/R/B padding, JSON presets and immutable export — CANVAS_PREPARATION.md. Verification: 112 passed, 4 private-fixture skips; real 370×320 sample produced 310×300 artwork with L30/T10/R30/B10.
- [x] OUT2: Every line-sticker run publishes two derived sets from one processed artwork: `stickers-cut` at natural transparent size and `stickers-370x320` centered with preserved aspect ratio. Both counts and paths are recorded in the production report.
- [x] PAIR1: Persist prepared/cut paths per frame; synchronize full run, single reprocess and manual edit; invalidate review; dual Results view; block/export both reviewed sets — PAIRED_OUTPUTS.md.
- [x] BADGE1: Replace fixed corner rectangle with explicit detached-component/chroma-enclosure badge removal; support preserved-alpha Auto; Keep bypass; real Bua sheet-4 visual verification.
- [x] GRID1: Recover tight regular dark-frame grids from row/column projections when artwork merges contour boundaries; validate regular gutters and cell sizes; real s11 5×8 verification.
- [ ] EDGE2: Improve cyan/green defringe on already-transparent AI artwork without thinning the opaque white die-cut outline; 16/40 files in the 09_48 real batch currently require review.


## Frame-cut selection — 2026-09-22

| Work | Status | Evidence |
|---|---|---|
| Document method choices, compatibility and source safety | Done | FRAME_CUT_METHODS.md |
| Shared geometry engine, UI controls, persistence, CLI, reports | Done | frame_geometry.py, engine.py, SettingsForm |
| Same-color lettering regression and four-sheet real sample review | Done (residue documented) | STUDIO_QA_REPORT.md |
| Fully automatic arbitrary detached spill removal without artwork loss | Backlog | Real fringe still needs manual review |

## Per-sheet frame tuning — 2026-09-22

| Work | Status | Evidence |
|---|---|---|
| Four independent crop sides with shared engine validation | Done | test_frame_tuning.py |
| Connected cleanup hue/band controls and local protection | Done | test_frame_tuning.py |
| Source crop overlay, resizable preview panes, tabbed settings | Done | output/frame-tuning-review/preview-ui.png |
| Per-frame picker targeting and save/load target preset | Done | test_protect_picker_uses_sticker_override |
| User manual and compatibility contract | Done | USER_MANUAL_TH.md / FRAME_CUT_METHODS.md |
| Manual frame-color picker and allowed-delete masks | Backlog | Current frame color is auto measured |

## Selection-constrained repair tools — 2026-09-22

| Work | Status | Evidence |
|---|---|---|
| Headless selection modes, inward feather, explicit empty-selection guard | Done | test_repair_selection.py |
| Shared soft paint / erase / alpha-restore strokes | Done | paint.py and tests |
| Persistent selection through tool changes, eyedropper and undo/redo | Done | Native zoom tests at 121% and 301% |
| Contextual controls, visible boundaries, Lasso/Polygon keyboard controls | Done | output/pixel-repair-review/editor-ui.png |
| Thai manual and F1 HTML updated | Done | USER_MANUAL_TH.md/html |

## Windows installer 0.3.0 — 2026-09-22

User requested a distributable ZIP again, superseding the previous no-ZIP instruction for this release. Scope: source installer, Python 3.11+ 64-bit prerequisite, online dependencies, relative entry points and no bundled user data.

| Work | Status |
|---|---|
| Audit BAT/PowerShell relative path handling and native argument quoting | Done |
| Narrow archive allowlist to runtime, tests, user manuals and launcher helpers | Done |
| Install in a newly created venv under a Thai/space-containing directory | Done |
| Start.bat smoke test from an unrelated current directory, help-file checks | Done |
| Missing-venv error path and archive checksums / extraction parity | Done |
| Run packaged regression tests | Done: 156 passed, 5 skipped |

## Install Manager / numeric locale / resources — 2026-09-23

| Work | Status |
|---|---|
| Enforce ASCII numeric UI and locale regression coverage | Done |
| Central bundle-relative resources and asset allowlist | Done |
| Detect Python Install Manager py command, excluding legacy-only launchers | Done |
| Build and smoke-test revised 0.3.1 ZIP | Done |

## Six-item workflow iteration — 2026-09-23

Design: [STUDIO_SAFETY_WORKFLOW.md](../architecture/STUDIO_SAFETY_WORKFLOW.md). WIP limit 2.

| Card | Work | State |
|---|---|---|
| WF1 | Sheet preflight and count | Done — geometry/count/persistence tests and numbered overlay inspected |
| WF2 | Scoped color deletion | Done — viewport, protection, stale bounds and export parity tested; synthetic removal inspected |
| WF3 | Linked comparison | Done — source-coordinate modal, linked zoom/pan, blink, full-canvas Fit and visual inspection |
| WF4 | Manual revision protection/history | Done — warning, immutable old pairs, portable history roundtrip tested |
| WF5 | Safe cancel/resume | Done — real worker cancellation and saved-project resume tested |
| WF6 | Documentation consistency | Done — current Markdown/HTML, launcher/architecture corrections, link checks and final QA evidence |

Delivery sequence: WF1/WF2 services and targeted tests → WF3/WF4 comparison and revision tests → WF5 scheduler and integration → final WF3 source-coordinate refinement/WF6 documentation. Initial baseline 39 passed; WF1/WF2 targeted acceptance 4 passed; combined workflow/single/review/selected-run suite 13 passed; final source-comparison focused suite 29 passed. Counts refer to separate runs, not totals. Final full regression: **180 passed, 4 skipped**. Visual evidence and exact limitations are recorded in STUDIO_QA_REPORT.md. All six scoped cards are complete in source; published installer 0.3.1 is unchanged.

### Newly observed follow-up (not part of the completed six workflow cards)

| Card | Work | State |
|---|---|---|
| DETECT-B03 | Investigate BIIIGBEE 03 sheet 4 merging the two rightmost cells into one tall rectangle; add a representative regression before any detection change | Done — 184 passed/4 skipped; all 4 sources detect 10; 40 pairs, source hashes and visual inspection verified; LESSONS_LEARNED.md |
| TEST-B04–07 | Test remaining user sets one at a time, report and stop after each | Waiting for user instruction; not started |

## BIIIGBEE 04 verification — 2026-09-24

| Card | Work | State |
|---|---|---|
| TEST-B04 | Inspect 4 source sheets, enforce visually confirmed 10 cells each, run into new folder, verify hashes/pairs/padding and inspect all outputs | Done — 40 cut + 40 prepared; hashes/pixel parity/padding verified; 63 passed, 5 private-fixture skips; visual limitations recorded in QA; artwork REVIEW_REQUIRED |
| TEST-B05–07 | Remaining sets | Waiting for explicit instruction; not started |

Plan: Auto alpha, inner_edge clearance 1, padding 10 px, 4 workers; retain safety thresholds and all existing files. Separate technical checks from artwork approval. No installer rebuild.


## Alpha haze cleanup — 2026-09-24

Design: ../architecture/ALPHA_HAZE_CLEANUP.md. WIP limit 2; team analysis completed before implementation.

| Card | Work | State |
|---|---|---|
| AH1 | Headless inspection/guarded opt-in cleanup, engine/config/preflight, safety regressions | Done — 19 focused tests including UI; core/Protect/guard/no-op/config/parity verified |
| AH2 | Native settings, preview report, UI acceptance | Done — native controls, Auto-only opt-in, report and source comparison inspected |
| AH3 | Real 6-frame + one specified 05 file, parity/full tests and visual review | Done — 16 pairs; 202 passed/5 skipped; source version change documented; REVIEW_REQUIRED |
| AH4 | Thai manual/HTML, QA evidence and lessons | Done — synchronized Markdown/HTML and evidence paths recorded |

Execution: AH1/AH2 implemented concurrently after design; verification completed before AH3/AH4 closure. Real evidence: output/alpha-haze-real-verification-20260924. The specified 05 path now holds different bytes than the earlier haze inspection; this is a feature test on its current version, not completion of the whole BIIIGBEE 05 set. No 06–07 processing or installer build.


## Sets 05–07 and 0.3.1 rebuild — 2026-09-24

User authorized all three real sets and a rebuild after successful verification. WIP limit 2.

| Card | Work | State |
|---|---|---|
| REAL-05-07 | Inventory existing output/source hashes, visually establish counts, new runs with opt-in haze, investigate failures, verify all pairs and images | Done — 120 pairs; 12 sources/773 old files unchanged; visual source limitations retained |
| RELEASE-031R | Safe new-directory packaging, inclusion/overwrite regressions; build only after real verification | Done — rebuilt 0.3.1; workspace 205/5, extracted ZIP 204/6, desktop smoke passed |

Acceptance: all observed source cells present, no technical failures, natural and prepared pairs/padding/proportional fit confirmed, source and prior outputs unchanged, visual review with explicit fringe/clipping limitations. Counts and safety thresholds must not be weakened. Treat artwork approval separately from technical release acceptance; preserve old ZIP.



## Pen selection — 2026-09-25

| Card | Work | State |
|---|---|---|
| PEN-1 | Headless cubic path selection + native editing gestures + regressions | Done — 14 focused tests; 211 passed/5 skipped full regression |
| PEN-2 | Manual/HTML and QA evidence | Done — native screenshot inspected; initial-scope limitations documented |

Design: ../architecture/PEN_SELECTION.md. WIP 1. Existing release remains unchanged.


## Pen editing completion
| Card | Work | State |
|---|---|---|
| PEN-3 | Polygon/Bezier modes, editable anchors/handles, draft history, explicit commit/cancel, tests | Done — 213 passed/5 skipped; final tool-switch focused 16 passed |
| ROADMAP-1 | Prioritize sticker-specific workflow proposals | Done — STUDIO_TOOL_ROADMAP.md; proposals only |


## Crop risk + persistent edit state — 2026-09-25
| Card | Work | State |
|---|---|---|
| CROP-RISK | Headless diagnostic, preflight/preview overlays, reports | Done — 120 real crops inspected; advisory only |
| EDIT-STATE | Hash-bound Path/Mask revision state and reopening | Done — portable revision roundtrip, hash rejection and project history verified |
| VERIFY-STATE | Regression, actual-source read-only proof, manuals | Done — full 225/5; final focused 18 passed; native UI and MD/HTML verified |
Design: ../architecture/CROP_RISK_AND_EDIT_STATE.md. WIP 1.


## Handle gestures + marching ants
| Card | Work | State |
|---|---|---|
| PEN-4 | Explicit handle modes / Alt conversion and animated selection overlay | Done — native UI proof; 235 passed/4 skipped |
| QA-SKIPS | Explain 5 private-fixture skips; verify available fixture without changing expectations | Done — BIIIGBEE03 real fixture passed; 4 older colored fixtures remain unconfigured |


## BIIIGBEE 11 faint frame traces — 2026-09-26
| Card | Work | State |
|---|---|---|
| B11-HAZE | Diagnose source vs existing outputs, compare opt-in haze, new 40-pair run and visual/pixel audit | Done — diagnosis and guarded rerun verified; visual limitations retained |

Initial finding: all four source sheets have partial alpha; prior reports show possible_haze/removed_pixels=0. Sheet1/frame10 source top crop has alpha 0–11 with dark RGB, matching faint straight line. Test existing guarded cleanup first; do not lower count or erase high-alpha art. Preserve prior manual revisions. Evidence output/b11-fringe-20260926-093944.

B11-HAZE evidence: 40 pairs, 4 source hashes and 177 prior files unchanged, focused 19 passed. Visual review remains required; see QA report and new run review-notes.md. No algorithm change.

## Sequential root-only runs 08–11
B08-ROOT: Done; awaiting user approval for 09. Process only direct source files; 4 sheets visually confirmed, 10 stickers each. New result folder, guarded haze removal, 370x320 canvas with 10 px minimum padding. Stop for user approval after 08; do not start 09–11.


Evidence: output/b08-root-review/verify-complete.log; 40 verified pairs, source hashes unchanged, automated visual issues 0.

B08-ROOT: User approved. B09-ROOT: Done, awaiting user approval for 10; 4 direct sheets visually counted as 10 each. Guarded haze cleanup, new run, stop before 10.


B09 evidence: output/b09-root-review/verify.log; 40 pairs verified, four source hashes unchanged, automated visual issues 0.

B09-ROOT: User approved. B10-ROOT: Done, awaiting user approval for 11; 4 direct source sheets visually counted as 10 each. Non-recursive, guarded haze cleanup, new output run, stop before 11.


B10 evidence: output/b10-root-review/verify.log; 40 pairs verified, four source hashes unchanged, visual warning 30.png retained after gift-box edge inspection.

B10-ROOT: User approved. B11-ROOT: Done, awaiting final user review; 4 direct source files, 10 stickers each visually. Exclude ok and nok. Destination folder absent at inspection (prior historical output not assumed present). New run with guarded haze, stop after 11.


B11 evidence: output/b11-root-review/verify.log; 40 pairs verified, source hashes unchanged, book-edge warning retained. Root-only 08–11 production complete; no further runs authorized.

## Edge review and measured performance
EDGE-LOC: Done — exact candidate masks, preview overlay/focus, preserve existing thresholds.
PERF-MEASURE: Done — stage timing and sampled process tree CPU/RAM, real B11 local run.
VERIFY-EDGE-PERF: Done — parity/UI/real audit and MD+HTML documentation.
Design: ../architecture/EDGE_REVIEW_PERFORMANCE.md

Evidence: output/edge-performance-full-tests.log (237 passed/4 private-fixture skips), real 40 mask parity/80 identical PNGs, benchmark.json and native preview proof. No full-pipeline speedup claim.

RELEASE-031-20260926: Done — user authorized fresh installer ZIP, latest Pen/edge diagnostics, manifest and isolated install/smoke verification.

CHAICHAT-01: Done — final fixed11 outputs ready for review (2026-10-22). Five direct sheets, visually 8 each. New sibling RESULT2/CHAICHAT NO.1/run-20261022-01, Auto guarded haze, natural cuts and 370x320, 10 px padding. Check source integrity and tight artwork boundaries.


CHAICHAT final evidence: run-20261022-03-fixed11, 40 verified pairs, original hashes unchanged; source clipping limitations recorded. Earlier trials are not delivery outputs.

## Team advenger — 2026-10-22
ADV-SAFE: Done — verified pipeline prior-result guard.
ADV-UX: Done — verified linked Fit and honest compact cyan controls.
ADV-AUDIT: Done — official fixed-inset verifier and actual CHAICHAT audit.
ADV-QA: Done — full regression, native UI proof, MD/HTML.
Design: ../architecture/TEAM_ADVENGER_20261022.md

## Batch sticker review status controls — 2026-10-23
| Card | Work | State |
|---|---|---|
| REVIEW-RADIO | Replace per-sticker status dropdown with visible exclusive review choices; preserve review/export behavior | Done — three native radio choices, state persists through existing project API; targeted UI/export/batch tests pass |

Design: ../architecture/REVIEW_STATUS_RADIO.md. Full-suite and final QA evidence recorded in STUDIO_QA_REPORT.md.

## เข้น้อยกลับบ้านครั้งแรก — real-source test — 2026-10-25
| Card | Work | State |
|---|---|---|
| KNOI-REAL-TEST | Run current workspace Engine on only `1.png` and `2.png`; preserve count guard and source files | Done — initial 6/8 and 7/8 reproduced; after bounded color recovery, 1.png passed 8/8 and completed an isolated run; 2.png remains safely blocked at 7/8 |
| KNOI-COLOR-GAP | Design, implement and verify evidence-based recovery for incomplete colored/green frame rules | Done for current scope — 1.png recovered two cells from same-hue, four-side frame support; synthetic and real fixture regressions added; 2.png remains unresolved because one candidate side lacks sufficient evidence |
| KNOI-2-GAP | Investigate 2.png top-row second cell without count relaxation or weakening side-support safety | Blocked pending stronger source evidence or manual correction; Engine remains 7/8 and produced no cuts |

Evidence: `output/khen-noi-first-home-20261025-01/` (source-copy hash parity, run log, detected-frame overlays); failed run record `G:/My Drive/tee/MT-LINESTICKERS/results/เข้น้อยกลับบ้านครั้งแรก/run-engine-20261025-01/`. Both source hashes unchanged. No natural cuts or 370×320 outputs were produced. See QA report for missed-cell locations and advisories.

Evidence: 257 passed/4 fixture skips; fresh CHAICHAT fixed11 audit 40 pairs and 80 byte-identical PNGs. CI and release rebuild not run.

## LOVE LOVE NO.1 single-sheet frame recovery — 2026-10-22
LL01: Done — reproduced and diagnosed the 7-of-8 source defect; isolated diagnostic and evidence are recorded below. Source and prior results preserved; expected count and safety thresholds unchanged.


LL01: Done — reproduced the reported defect on the exact source. Expected-count-8 preflight correctly blocked at 7; isolated diagnostic produced 7 natural and 7 prepared outputs for visual assessment only. All detected crops looked clean at proof scale, but the sheet is incomplete because top row/column 2 was missed. Source SHA unchanged. The missing border is fragmented where artwork touches the lower rule; current projection fallback does not reconstruct this grid. Evidence and limitations: docs/project/STUDIO_QA_REPORT.md and output/love-love-frame-investigation-20261022/. At that point peer-supported recovery was the next action; it is now tracked as FRAME-GAP below.

## Interrupted-border grid recovery — 2026-10-23
FRAME-GAP: Done — peer-supported lattice recovery requires regular two-dimensional peer geometry, at least three orthogonal neighboring cells, <=12.5% holes, no overlap and >=70% visible dark-ink support on every side. Expected sticker count is not used to create frames.


FRAME-GAP evidence: design docs/architecture/FRAME_GAP_RECOVERY.md; tests engine/tests/test_frame_gap_recovery.py plus frame detection/container tests. Full suite final: 264 passed/6 skipped. LOVE LOVE target: 8 frames; fresh isolated run produced 8 natural + 8 prepared outputs, exact source/canvas pairing, 370×320, minimum padding 10, source unchanged. Inferred frame 2 flagged in JSON and preflight UI; visual proofs on white/light-green/dark reviewed. Residual haze and tight-crop flags retained for human review. Final evidence output/love-love-frame-investigation-20261022/recovered-eight-20261023-03/ and sibling verification/. Release ZIP not rebuilt.

Final verification: after the size-variation guard was added, full regression was repeated: 263 passed/6 skipped (log: `output/love-love-frame-investigation-20261022/full-tests-20261023.log`). The final `recovered-eight-20261023-02` natural and prepared PNGs are byte-identical to the visually reviewed `-01` outputs; independent final audit again confirms 8 pairs and unchanged source. No ZIP rebuild.

Final quality gate after inference UI/report work: full suite 264 passed/6 skipped (`full-tests-final-20261023.log`); real fixture + preflight test 9 passed. Production run `recovered-eight-20261023-03` is technically verified and source unchanged; per-sheet report identifies only frame 2 as inferred. The three proof images are byte-identical to earlier reviewed output. UI now labels inferred geometry; crop boundary and haze review remain required. ZIP not rebuilt.

Batch review finding resolved: inferred frames and warning strings travel through `_run_sheet`, run progress, the checkpoint manifest, project save/load, and selected sheet details. Real sheet integration test confirmed inferred frame `[2]` is retained. Final regression after this change is 264 passed/6 skipped in 50.05s; focused real fixture/UI/batch tests 14 passed. Production output `recovered-eight-20261023-03` unchanged; no ZIP rebuilt.


KNOI final verification (2026-10-25): `1.png` produced 8 natural cuts plus 8 prepared 370×320 images in `G:/My Drive/tee/MT-LINESTICKERS/results/เข้น้อยกลับบ้านครั้งแรก/run-engine-20261025-03-1-fixed4/`. Independent verification confirms 8 pairs, exact crop/source pairing, exact 370×320 sizing and minimum 10 px padding; source hashes unchanged. White, light-green and dark visual proofs reviewed. Five files have tight-crop flags; possible alpha haze remains, and the review report flags 39 strong cyan-like candidate pixels on sticker 04 that may be artwork. Human review remains required. `2.png` still detects 7/8 and correctly produces no cuts. Full regression result is recorded in QA report after completion.


## Unframed flat-background sticker sheets — 2026-11-08
| Card | Work | State |
|---|---|---|
| UFS-DESIGN | Define pipeline/workflow contracts, sequence diagrams and measurable KPI | Done — see `../architecture/UNFRAMED_SHEET_ANALYSIS.md` and `../architecture/SEQUENCES.md` |
| UFS-ENGINE | Add deterministic no-grid analysis, silhouette masks, config/CLI/UI selection and legacy preset migration | Done — local segmentation, shared crop/export path, config/CLI/UI mode, legacy preset default and synthetic safety tests implemented |
| UFS-REAL-QA | Run source image through natural cuts and LINE canvas; inspect white/light/dark proofs and source hash | Done — 8 paired outputs, 370×320, source hash unchanged, automated QA pass; human review remains required |
| UFS-INTEGRATION-QA | Exercise preset migration + CLI selection + full no-grid production pipeline, then rerun real source and full regression | Done — synthetic E2E/mask KPI and real 8-sticker source passed; latest regression 290 passed/9 skipped; see QA report |
| GRANDMA-REAL-MODES | Process the user-provided grandmother sheet under AI Off/On/Auto, inspect outputs, record source integrity and live API usage | Done — all modes yielded 8 pairs with identical hashes; source unchanged; On/Auto API calls succeeded; see `results/ThaiGrandmother-20261108/` |

Evidence: `output/unframed-real-qa-20261108/verification.json`, `run2/visual_qa_cut_sheet.png`; tests: `output/unframed-real-qa-20261108/full-tests.log`. OpenRouter remains optional and unused by this local run.


| AI-ASSIST-3MODE | Add OpenRouter Off/On/Auto policies, local TOML loading, advisory-only review, deterministic triggers and tests | Done — Off/On/Auto policy and failure paths tested; On made one successful live call using synthetic artwork; usage/latency capture added |
| MASK-PINK-EDGE | Verify pink-caption retention beside magenta background; compare source and latest natural cut | Done — senior review and pink-caption regression confirm latest `run4` preserves sampled caption pixels; earlier `run2` was obsolete. Source regeneration not indicated for this sample |

| UFS-REVIEW-UI | Interactive region preview/edit before export; confidence visualization and per-region re-run | Backlog — current mode selector and output preview exist; edit-before-commit workflow not yet implemented |
| AI-LIVE-VERIFY | Live OpenRouter call, model/key expiry/error and spend/latency validation | Done for three synthetic calls (direct On + Engine On + Engine Auto) — all 10/10; Auto 3.170 s, 349 tokens, provider-reported cost $0.000197307; expiry/reliability/model comparisons remain unverified |

## UI and improved Engine integration — 2026-11-08

| Card | Work | State |
|---|---|---|
| UI-ENG-AUDIT | Compare active desktop entry point, Batch UI, preflight, project adapter and tests against new Engine modes | Done — documented that active BatchWindow lacks mode controls, mask preview and AI result propagation |
| UI-ENG-CONTRACT | Define scope, persistence, migration, privacy, sequence, UI architecture and acceptance KPIs | Done — see `../architecture/UI_ENGINE_INTEGRATION_PLAN.md`; implementation remains separate |
| UI-ENGINE-GATE | Align non-`ok` unframed blocking across `process_sheet`, CLI ProductionPipeline and BatchProject | Done — direct Engine gate blocks nonempty `review_required` regions before output writes; Off and mocked On advice tests pass |
| UI-MODE-CONTROLS | Add sheet-scoped Grid/Unframed and AI Off/On/Auto controls to active BatchWindow, with per-run remote consent | Done — active controls, sticker-scope disable/filter, legacy project migration, and cancel-before-worker consent covered by Qt/project tests |
| UI-UNFRAMED-PREFLIGHT | Show candidate masks, counts, bounds and uncertainty in preflight; block unsafe runs without weakening Engine thresholds | Done — Inspect overlays masks and stores source/config/count signature; Run blocks stale previews; worker still rechecks source hash and Engine reanalyzes |
| UI-AI-RESULTS | Propagate and display AI decisions, advice, failure state, latency and provider usage from worker to project/result UI | Done — sanitized Engine reports survive spawned workers/projects and appear in Batch properties/results, including Auto trigger reasons and provider telemetry |
| UI-INTEGRATION-QA | Add active-window, worker, migration, privacy, parity and opt-in live UI integration coverage | Backlog |
| UI-DOCS | Update Thai Markdown guide and generated HTML after UI behavior ships | Done — documented mode semantics/consent, scope/migration, cyan mask Inspect, AI result telemetry and limitations in Markdown; generated HTML refreshed |

| ARCH-DIAGRAM-GATE | Require CURRENT/TARGET diagrams, data boundaries and test traceability for complex workflow changes | Done — rule added to architecture governance and applied to UI/Engine integration plan |

WIP limit 2. Done: UI-ENGINE-GATE, UI-MODE-CONTROLS, UI-UNFRAMED-PREFLIGHT, UI-AI-RESULTS and UI-DOCS. Remaining: broader parity/privacy/real-source UI QA, affirmative-consent live UI evidence, and manual desktop review. Focused tests: 48 passed; one real-source Batch test passed; stale-signature and Inspect/Run mask-hash guard pass. Focused mask-hash group: 34 passed, 1 skipped. Synthetic Unframed Batch Inspect→worker→manifest E2E passed: 8 paired outputs, 370×320 canvases, >=10 px transparent padding, mask hash parity and unchanged source hash. Full suite: 301 passed, 10 skipped in 64.00s. Offscreen visual snapshot showed cyan masks/bounds, but environment fonts rendered UI text as tofu; interactive desktop typography is unverified. A live UI test attempt hung without a result and was not repeated. The 0.3.1 release ZIP has not been rebuilt.

## Speed, Unframed edges, UI audit and Thai interface — 2026-11-30

| Card | Work | State |
|---|---|---|
| PERF-CUT | Faster cutting: PNG level-6 writer, single frame-colour measurement, vectorised cleanup, default Parallel sheets `min(4, CPUs-1)` | Done — pixel-identical outputs; 10 sheets 21.9 s → 9.9 s at defaults |
| UFS-EDGE-UNMIX | Remove sheet colour blended into Unframed edges (switch, default on); outermost crop rows; off-line halo | Done — 40/40 No.1 stickers had a top/bottom sheet-colour line, now cleaned; all changes within 2.9 px of the outline |
| UFS-POCKETS | Clear enclosed flat sheet-colour pockets without eating near-magenta captions | Done |
| UFS-SHADOW-RIM | Drop-shadow rim (k×sheet colour) next to the outside background | Done — No.2 sheet 5 rim removed; No.1 has no visible change |
| UFS-SHADOW-POCKET | Enclosed pockets under a drop shadow | Partly done — shadow joined to cleared background is removed, isolated pockets are reported per sticker (`test_shadow_pockets.py`); isolated pockets still need a user click |
| UI-AUDIT-B1-B4 | F1 manual drift (generator + test), About version, tests overwriting user QSettings, Reprocess button state | Done |
| UI-AUDIT-U1-U9 | Unframed suggestion (also on equal counts), export block before folder picker, output folder once per project, history labels, status bar, tabs fit, dialogs fit screen, single editor entry, neutral empty source view, texture colour pick | Done |
| UI-THAI | Thai interface, Qt built-in buttons, display-time Thai for Engine messages, Arabic digits | Done — `thai_ui.py`, `test_thai_ui.py` |
| UI-LEGACY-REMOVE | Remove unreachable single-folder `MainWindow` | Done |
| UI-E2E-TOOL | Repeatable end-to-end check of every Desktop function on a real set | Done — `engine/tools/desktop_e2e.py`, 26/26 on No.1 and No.2 |
| CUT-CONTROLS | Restore-from-source brush, protect marks in Unframed segmentation, per-sheet pocket/shadow switches | Done — `test_cut_controls.py`; verified on synthetic bites and real No.2 alignment, not yet on a reported bite |
| SETTINGS-UX | Four workflow tabs, hide by sheet type, one advanced level, sheet-style presets, mark counts | Done — `test_settings_layout.py`; rendered with Windows fonts |
| APPROVE-SHEET | Approve every unreviewed sticker of a sheet with confirmation; NEEDS_FIX kept | Done — `test_cut_controls.py` |
| UNFRAMED-BG-MARKS | Background marks remove the clicked enclosed pocket in Unframed segmentation; protect wins; marks placed by position | Done — synthetic tests + No.2 sheet 5 check (scripted seeds) |
| LINE-OUTPUT-KINDS | Canvas presets main 240×240 / tab 96×74 with per-kind validation; export asks when the count is not 8/16/24/32/40 | Done — `test_settings_layout.py` |
| INSTALL-WORKFLOW | Install.bat: 5 Thai steps + log, py required (no Python install), Python 3.12+, pinned packages, broken .venv repair, Start.bat update check | Done — `test_install_launcher.py` + real fresh/reuse/stale/broken runs |
| SAFE-PHASE1 | Recovery copies, warning before approvals are cleared, visible unexpected errors + problem report | Done — `test_recovery.py`, `test_problem_report.py`, hard-kill/restart run through `ui.main` |
| OPENROUTER-SETUP | Settings window for key and model, key in the program's own `.env`, check before AI runs, plain Thai service errors | Done — `test_openrouter_settings.py`; a live call with a real key is not run |
| REALSET-OTHER-COLOURS | Run a green/blue sheet set through Unframed and review edges | Backlog |
| UI-SMALL-STATUS | Status text after closing the editor without saving | Backlog |

Evidence for each card is in `STUDIO_QA_REPORT.md` (2026-11-30 entries). The installer ZIP was not rebuilt; the owner uses `Start.bat`.
