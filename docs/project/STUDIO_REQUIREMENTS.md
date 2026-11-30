# Sticker preparation studio — source of truth

Date: 2026-09-07. Scope: bordered static sticker sheets, local Windows desktop and CLI.
This document governs implementation together with QA_STANDARD.md. Update requirements before changing behavior.

Communication and architecture baseline: [architecture index](../architecture/README.md). CURRENT sections describe inspected code; TARGET sections are proposed future requirements and do not expand implemented R1–R7 automatically.

## Acceptance requirements
### Confirmed product scope — 2026-09-07
- Canonical environment: repository-root `.venv`, currently `F:\programming\python\MTLineSticker\.venv`. Run, test and build scripts must use its Python; do not create a second environment under `engine/`.
- Input: LINE sticker sheets containing multiple stickers, each enclosed in a frame.
- Primary deliverable: one transparent PNG per sticker that passes static LINE image technical checks, with artwork/text preserved and no sheet frame or numbering included. Frame crops are intermediate/debug outputs, not completion of the user's goal.
- Extract every detected sticker; do not discard images merely to reach a submission set count. Individual-file readiness and complete-set readiness are separate gates.
- Baseline from [official LINE static sticker guidelines](https://creator.line.me/en/guideline/sticker/), checked 2026-09-07: PNG, RGB with transparent background, dimensions at most 370 × 320 and even, at least 72 dpi, at most 1 MB per image; approximately 10 px margin is recommended. The application uses RGBA and a 370 × 320 canvas with 10 px minimum padding by default.
- Main/tab images and ZIP are secondary package deliverables. Missing package count must not prevent delivery of technically valid individual stickers. Technical compliance does not promise marketplace approval.

- R1: Detect separate rectangular frames without a fixed ten-frame limit; order left to right, then top to bottom despite small vertical offsets. Reject images without frames.
- R2: Every default line-sticker run exports two synchronized numbered RGBA PNG sets: natural-size transparent artwork in `stickers-cut`, and the same artwork proportionally fitted and centered on a transparent 370 × 320 canvas with 10 px minimum padding in `stickers-370x320`. Retain explicit original-size frame-crop mode.
- R3: Remove border-connected, approximately uniform backgrounds while retaining enclosed foreground textures and Thai captions. Crop the frame border exactly once. Expose background tolerance and border inset.
- R4: Number removal is explicit and defaults OFF to protect artwork. For the supplied numbered sample, enable removal of the top-left 55 × 42 px label area. This can erase artwork occupying that area; show this in the UI.
- R5: Desktop exposes modes and settings, runs processing off the UI thread, previews the current output mode and opens the output folder. CLI provides equivalent controls.
- R6: Preserve source files. Reject overlapping input/output folders. Isolate sheets with identical names in recursive batches. Include per-sheet source coordinates and hashes plus technical/visual reports. Automated visual checks do not constitute human artwork approval.
- R7: Test synthetic foreground preservation, varied frame counts/order, safe paths, and the supplied ten-frame sample; inspect generated contact sheets on light and dark backgrounds.

## Roles and quality gates

### Engine-first requirements E1–E5
See [ENGINE_FIRST.md](../architecture/ENGINE_FIRST.md) for current shared path/config services, headless tests, batch parallel verification and installation contract. Engines/business logic must not be implemented in UI. All future UI features must consume a tested service API.
PM/process engineering: maintain Kanban and requirement-to-test evidence, WIP limit 2.
Software/loop engineering: implement, run tests, inspect outputs, fix failures, repeat.
AI specialist: use deterministic color segmentation for these flat-background sheets; no model downloads or unsupported claims of universal AI removal. Complex backgrounds are outside this iteration.
Sticker/graphic design: preserve captions, outlines, pose and props; inspect light/dark composites.
QA: regression and sample verification; record limitations honestly.
Marketing: protect message readability at chat size; publishing and commercial approval remain outside this software delivery.

## Release boundaries
Visual iteration decision: aggressive legacy spill cleanup removes white outlines and blue decorative droplets. Disable both spill cleanup passes by default; retain explicit CLI tuning for legacy sheets.
No automatic publishing. Ten extracted stickers are valid processing output but not a complete submission count. Packaging remains gated. Windows source runtime is tested separately from a clean-machine executable release. User visual approval remains required before commercial submission.

Single-sticker workflow: preview before/after without writes; reprocess one existing output without changing sibling files; preserve revisions; mark partially refreshed sheets stale; run service outside UI thread.

Manual output editor: local connected selection preview, erase/restore brush, undo/redo, zoom/pan, proof colors, validated non-destructive revisions and per-output project update. See MASK_EDITOR.md.

UX controls: grouped per-target settings, exact numeric input alongside tuning sliders, commit on release, keyboard accessibility, contextual editing controls and preserved legacy values; see WORKFLOW_UX_REVIEW.md.

Post-process convenience: direct Edit image action per result card; selected-region solid color replacement with nonmutating preview, preserved alpha, RGBA undo/redo and revision reopening. Sheet-wide color rules remain separate future work.

Color UX: explicit source sample and destination, Replace/Remove operation choice, connected/all visible-pixel scope, nonmutating preview and operation-specific Apply. See MASK_EDITOR.md.
