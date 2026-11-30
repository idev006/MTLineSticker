# Decision Log

## 2026-09-13 — CPDF 1.2 modular specialist / Blackbox architecture
- The project formally adopts an end-to-end production model from concept to individual LINE submission-ready sticker files.
- The workflow is split into specialist components with explicit quality boundaries rather than one all-purpose AI.
- Gem A = Sticker Product Architect. It owns concept development, product meaning, Character/Style requirements, caption/use-case architecture, Hero planning, Frame briefs, Sticker Sheet planning, QA criteria, and the Production Document Package.
- Gem B = Sticker Visual Producer. It owns high-resolution visual Master Frames / Master Sticker Sheets and must follow locked upstream SSOT without silently redefining strategy, captions, or Character identity.
- The repository Program/Engine owns deterministic technical work such as Sheet splitting, resize/normalize, approved alpha/background processing, validation, naming, manifest generation, export, and packaging.
- Every specialist component is treated as a Blackbox with Input Contract, Definition of Ready, authority boundary, internal QA, Exit Gate / Definition of Done, Output Contract, and defect return path.
- New quality rule: **Quality at Source**. Each stage must correct defects it owns before handoff; downstream stages are not repair stages for upstream defects.
- New handoff rule: only artifacts with passed Exit Gate and `READY_FOR_HANDOFF` status are trusted downstream inputs.
- New Frame/Sheet rule: default high-resolution working profile is 512×512 px per Frame, 5×2 Grid, 10 Frames per Master Sticker Sheet, unless set-specific SSOT overrides it.
- Master Sticker Sheets are upstream production/review assets. Final LINE submission preparation remains a downstream deterministic process that produces individual files.
- The framework is intentionally designed for future implementation as multiple specialist Gemini Gems connected by structured handoff packages.

## 2026-09-12 — Communication-first corrective framework upgrade
- SET-006 Hero round 1 exposed a process defect: visually attractive outputs could still drift into chibi/infographic/scene illustration and fail as LINE communication assets.
- Root cause: character lock existed, but the project framework did not make communication intent, chat use case, 1-second readability, individual-master production and Golden Reference control explicit enough.
- Corrective action: CPDF upgraded to v1.1; Sticker Communication Standard and QA Standard upgraded; SET-006 Hero/QA/Visual/Production documents revised.
- New mandatory rule: **one sticker = one primary communication intent** with exact caption, sender intent, likely chat situation, expression/action, minimum useful prop and active character reference defined before generation.
- New mandatory test: **1-second communication test** at chat-preview scale.
- New production rule: approved **individual sticker masters are SSOT**; multi-panel/contact sheets are QA artifacts and must not substitute for individual production approval.
- New typography rule: AI-rendered Thai is candidate-level only until verified; deterministic typography is required when exact wording cannot be guaranteed.
- Character correction rule: unapproved adult-to-chibi conversion is a blocking defect.
- Owner approved H01 / “ล้างจานอยู่ครับ” as SET-006 Hero Golden Reference. H02–H06 must now be produced sequentially as standalone stickers and pass QA individually before the full Hero Gate can pass.
- Full 40-sticker production remains blocked until Hero Fit Gate = PASS.

## 2026-09-07 — Read-only inspection zoom
- Result image modal now supports Ctrl+wheel zoom, drag panning, Fit/100%, zoom percentage, proof palette and optional display smoothing. Ctrl+0/1 shortcuts and Escape supported.
- Native Qt smoke dispatched wheel events to the viewport and verified zoom-in/out, limits, Fit, palette changes and unchanged source PNG bytes.

## 2026-09-07 — Proof background palette
- User requested light green as the default, plus pink and other inspection colors. Shared presentation palette now supplies light green, pink, light blue, gray, white, dark and checkerboard to result cards and guidance preview; result cards retain Custom color selection.
- Qt smoke verified palette switching, inherited light-green default and unchanged PNG bytes. Processing configuration and image pixels are unaffected.

## 2026-09-07 — Independent batch workbench
- Default Desktop now uses BatchWindow: resizable sheet/source-results/inspector panels, project persistence and per-sheet/frame overrides. Business policy is in batch_project; UI maps widgets to services.
- Effective settings follow defaults → sheet → frame. Applying displayed properties to selected sheets is explicit. Background hints remain contained within each job.
- Result proof colors are presentation-only, common or per-card, with large inspection dialog. Colors do not modify PNG bytes and are not yet persisted.
- New runner creates unique job/run output directories, continues unaffected sheets after a failure and records individual outcomes. Existing folder CLI remains supported; batch_cli runs saved projects headlessly.
- Evidence: 58 tests, native wide/compact UI inspection and a real ten-sticker project run. Commercial visual approval remains separate.

## 2026-09-07 — Per-sheet guidance inventory
- Added Sheet backgrounds table with source paths, local guidance counts/colors, status and batch/stale warnings. Headless catalog derives state; UI only renders and routes selection.
- Undo is isolated to the active sheet. Applying edits preserves marks belonging to other sources.
- AUTO/SAMPLED are guidance states, not artwork approval. Shared tolerance remains global and is explicitly labelled.
- Verification: 53 tests, including mixed green/pink parallel-versus-individual parity and cross-sheet edit isolation; Windows UI routing smoke passed.

## 2026-09-07 — Background guidance and eyedropper
- Implement scoped median color samples plus explicit local seeds for enclosed backgrounds. Never remove every enclosed color match globally.
- Protected disks are frame-local. Shared renderer is used for Desktop preview and final export; Qt contains no segmentation logic.
- Config schema v2 persists guidance; v1 migrates. SHA-256 and crop identity prevent spatial marks from being applied to a different source/crop.
- RGB tolerance remains compatible with prior processing. General Lab/matting/decontamination remains a separate backlog item pending visual validation.

## 2026-09-07 — Windows launch shortcuts
- Added a BAT menu and separate Desktop/Process/Setup/Test shortcuts, backed by one PowerShell launcher. No image processing logic is duplicated in launchers.
- Setup installs into root `.venv`; ordinary Desktop launch no longer installs dependencies every time. Existing CMD shortcut routes to the same launcher.
- Batch shortcut collects folder/preset options, calls CLI with argument arrays, defaults to a unique output directory, and explicitly exports individual transparent stickers without submission packaging.

## 2026-09-07 — Engine-first services and reusable presets
- Added shared PathManager/JobPaths, StudioConfig JSON service and plain PipelineOptions module. Both adapters call the same services; core imports do not load Qt.
- CLI explicit flags override loaded preset settings. Desktop named save/load preserves non-visible config values and leaves workstation input/output outside portable presets.
- Batch keeps sheet-level spawn workers and deterministic source order. Added serial/parallel parity checks with same-named sources in different folders.
- Added headless OS CI matrix; remote jobs and non-Windows runtime certification remain unverified locally.

## 2026-09-07 — Confirmed input, outcome and environment
- User confirmed repository-root `.venv` as the environment for this project; run/test/build scripts now reference it explicitly.
- Input is a multi-sticker sheet with a frame around each sticker. Primary output is individual transparent sticker PNGs meeting LINE static image requirements.
- Frame-only output does not fulfill the primary outcome. Set-count/package checks are separate and must not suppress valid individual outputs.
- Official static sticker image guidelines rechecked; requirements and user commands updated accordingly.

## 2026-09-07 — Studio architecture communication baseline v1.0
- Added `docs/architecture/` with stakeholder overview, seven pipelines, eight sequence diagrams, artifact/state contracts and implementation gaps.
- CURRENT is grounded in inspected Python source; TARGET is proposed design, not an implemented or externally approved feature claim.
- Processing completion, automated QA, human approval and export readiness must be communicated separately.
- Proposed future design binds approval to image revision and uses versioned exports/checkpoints; corresponding implementation remains in Kanban Backlog.
- Current cancellation latency, export replacement risk, missing generic failure finalization and package-gate override are explicitly documented for accurate handoff.
- Documentation-only iteration: does not modify engine behavior or publish documents externally.

## 2026-08-27 — Caption review v0.9
- Set 01 remains focused on Thai police administrative/work-support personnel and everyday work communication.
- The 40-caption list was re-reviewed for workflow relevance, redundancy, practical frequency, clarity, emotional value, brand distinctiveness, and safety.
- Replaced overlapping or weaker phrases with higher-value utility phrases including “เดี๋ยวแจ้งกลับครับ”, “รบกวนตรวจสอบครับ”, and “ขอบคุณครับ”.
- “ติดประชุมครับ” replaces “เข้าประชุมครับ” because it communicates availability more usefully in chat.
- “กำลังติดตามครับ” replaces “ตามให้อยู่นะครับ” for broader professional use.
- “ขอเชิญประชุมครับ” replaces “เชิญประชุมครับ” for tone consistency.
- Urgency trio remains: “ด่วนครับ!”, “ด่วนมากครับ!”, “ด่วนที่สุดครับ!” and should form a visual escalation trilogy.
- Signature humor “รับทราบ...แต่ไม่รับเรื่อง” remains, but must be visually framed as peer-context deadpan humor and not as dereliction of duty.
- Status: Content Candidate v0.9. Not final production lock.
- Full 40-sticker production remains blocked until Character Master Sheet + Prop Sheet + material/readability gates pass.

## 2026-08-27 — Paper-Tear Character Direction
- Generic chibi police directions were rejected for weak distinctiveness and low memorability.
- The project moved to “พี่พร้อม: Paper-Tear Mascot”.
- The character itself must be built from deliberately rough torn-paper collage; torn paper is not merely a background treatment.
- Character identity must survive removal of uniform, text and props.
- Working character hook: “ตัวเล็ก งานใหญ่ หน้านิ่ง แต่เอาอยู่”.
- Internal brand DNA: “พร้อมครับ...ประมาณหนึ่ง”.
- Full sticker production is blocked until the character passes silhouette, de-uniform, face-crop, behavior and tiny-size recognition tests.

## 2026-08-27 — Repository Destination
- GitHub SSOT destination confirmed as `idev006/MTLineSticker`.
- Project documents and future approved reference artifacts should be stored in this repository.

### 2026-09-07 — Single-sticker actions
Preview renders in memory. Reprocess validates and saves an immutable revision before replacing one project output reference. UI delegates to a worker/service. Source hash and effective settings identify freshness; missing legacy keys remain conservative. No automatic deletion of older PNGs.

2026-09-08: Clean edge defaults off; background/white mixture model limited to a narrow boundary near white outlines. No blanket erosion. Protected and white pixels preserved. Arbitrary outline cleanup and mask brushes remain future work.

2026-09-08: Post-export edits use alpha-only masks, seed-relative RGB selection with four-connectivity and hard brushes. Save original+mask beside immutable revisions for reopening. Preserve engine freshness; rerendering does not replay manual masks. No global color deletion.

2026-09-08: Use synchronized scalar slider + spin input for image tuning; checkbox for boolean, radio for mutually exclusive editing modes. No range slider without a two-bound parameter contract. Preserve explicit preview and existing engine policies. Review documented in WORKFLOW_UX_REVIEW.md.

Post-process editor: add direct card entry and RGB replacement over connected selected pixels. Undo history stores RGBA; save/reopen preserves replaced RGB. Brush restore remains alpha-only. Sheet rules deferred; no automatic replay during engine reprocess.

Selection audit: original no-selection report not reproduced by actual viewport clicks. Add source/transparent/outside feedback, image-local mapping, separate Pan cursor and immediate tolerance reselection. Regression tests assert real mouse events and Apply color/Undo rather than service-only selection.

Color workflow: separate operation and destination. Source comes from visible image pixels. All-matching scope requires explicit selection; default remains connected. Remove previews alpha zero, Replace previews target RGB. Switching operation clears pending selection. Scope is current sticker only.

Review approval binds current file hash and effective config. Manual edit/new render clears relevant review. Export uses approved current project references, not filesystem scans, and produces an immutable PNG collection with manifest. LINE submission packaging remains separate.

Installer delivery: source ZIP with online setup into local .venv, Python 3.11+ prerequisite. Probe working py/python; no bundled user data or environment. Allowlisted source/docs/tests/BAT files and SHA256 manifest. Thai manual delivered as Markdown and offline HTML. Prompts aligned to current detector geometry, not a guarantee of AI output.

Run selected audit: reproduced refresh_tree clearing earlier selected rows when restoring current item. Restore current with QItemSelectionModel.NoUpdate, preserve all selected IDs, and guard against overlapping runs. Checked means enabled; highlighted means selected.

## 2026-09-20 — Background modes
New batch projects default to Auto detect; legacy configs without a mode retain Remove bg. Existing alpha is preserved in Auto. Only a uniform non-white crop border triggers automatic removal; uncertain crops are preserved for review. White die-cut backing is artwork. See ../architecture/BACKGROUND_MODES.md.


## 2026-09-21 — Conservative printed rule cleanup
Use measured vivid rule hue/brightness and local perimeter geometry, independent of alpha/background mode. Preserve pale ambiguous rules after real Bua visual regression revealed damage to similarly colored clothing and text. Expose per-item checkbox and honor protection. Existing frames are still detected irrespective of cleanup eligibility. Final evaluated outputs live under verified/.


## 2026-09-21 — Optional canvas preparation
Implement as opt-in post-processing of latest result PNGs so manual edits survive and arbitrary canvas sizes/backgrounds do not weaken the existing reviewed LINE export gate. Keep settings in independent portable canvas presets; remember last exported settings locally. Default 370x320 transparent with 20px margin; no upscale unless selected. Export separate immutable sets with source hashes and technical-check manifest.

Revision 2026-09-21: user confirmed the normal operation is maximum proportional fit inside a hard safe area. New default is 370×320, 10 px minimum padding, scale up/down enabled. Preview and manifest expose actual padding on all four sides. An opposite pair can exceed 10 px when aspect ratios differ; no side may be below 10 px.

## 2026-11-30 — Batch toolbar and export safety
- Run selected uses highlighted, enabled sheet rows; Run all uses every enabled sheet, including COMPLETED. A rerun creates a new revision and requires review again. Focused real-worker UI tests cover both buttons and disabled rows.
- Retry failed handles FAILED; Resume pending handles READY, STALE, CANCELLED and INTERRUPTED. Cancel stops new sheet dispatch while active sheets finish.
- Add folder presents recursively found images before import, with output-folder, duplicate-image and already imported files initially unchecked. Remove selected confirms project-row removal and preserves files on disk.
- Reviewed export requires each enabled sheet's latest status to be COMPLETED; retained approved PNGs from failed/stale/cancelled work cannot be exported as current. Prepare canvas separates current and previous result scopes and requires explicit opt-in to export previous results.
- System analysis and OpenRouter advice can be expanded or collapsed in the Results panel. These controls affect presentation only.
