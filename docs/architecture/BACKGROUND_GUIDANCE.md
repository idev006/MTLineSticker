# Background guidance — contract and execution plan

2026-09-07. Scope: multi-color background guidance, eyedropper, protected marks and preview, implemented engine-first. This iteration does not claim universal matting or remove every halo automatically.

## Acceptance G-BG1–G-BG7
1. Sample the median RGB of a small patch on the original crop; multiple points allowed. Never hardcode green as background.
2. A sample records source SHA-256, 1-based frame order, source-space x/y, RGB, scope (frame/sheet/batch), kind (background/protect), radius and crop rectangle. Default scope is frame. Protect marks are always frame-local.
3. Applicable colors supplement border-connected segmentation. Only explicit local background seed points may remove enclosed candidate regions. Matching colors alone must not delete every enclosed foreground pixel. Protected disks block traversal and restore source RGB/opaque alpha.
4. Frame/source/crop identity guards coordinate reuse. Foreign batch colors are hints only, never spatial seeds. Changed source/inset must not silently reuse local coordinates. Preview and final export use exactly the same rendering function.
5. Desktop provides original-frame view, click/drag sample/protect marks, multiple samples, Undo, Clear frame, tolerance, scope, and preview against light/dark/checkerboard. Image processing and sampling live in a headless service; the dialog maps screen coordinates and displays images only. Cancel discards changes; Apply transfers settings.
6. JSON schema v2 persists guidance; v1 presets migrate with an empty guidance list. CLI and parallel processing use the same config without GUI.
7. Tests cover white/black/gray/green/blue/pink/yellow, enclosed same-color foreground, explicit hole removal, protection, scope, changed crop identity, median sampling, schema migration and preview/export parity. Visually inspect real exports using image viewing, not scripted visual scoring.

## Pipeline
Source → detect/inset frames → select sample/protect points → resolve applicable hints → estimate automatic BG + nearest sampled-color distance → candidate mask → edge-connected components + explicit local seeded components → alpha → protected pixels → shared canvas renderer → preview/export.

Color distance remains the existing RGB metric in this iteration so tolerance is consistent with old presets. A calibrated Lab/matting/decontamination engine remains a separate experiment; no untested color-space switch or global hole removal. Aggressive legacy cleanup stays off by default.

## Delivery plan / Kanban
| ID | Task | Status |
|---|---|---|
| BG1 | Headless sample validation, guidance mask and shared render | Done |
| BG2 | Versioned preset migration and engine tests | Done |
| BG3 | Eyedropper dialog adapter, preview, Undo/protection | Done |
| BG4 | Real sample visual inspection and user guide | Done |

Automatic approval is not enabled. If white foreground and white background have no visible separating boundary, a click cannot infer intent; use protection and inspect before Apply.

## Current modules and limits
`background.py`: sample validation, median RGB, scoped guidance resolution and mask components.
`guidance_service.py`: isolated edit session, original crops, sampling and shared render preview.
`guidance_ui.py`: Qt adapter with scaled source-coordinate clicks and background preview worker.
Config v2 stores marks; v1 migrates to no marks. Source-local marks apply only to identical source hashes. They do not transfer to edited source files. Scope sheet/batch explicitly transfers color hints, not hole coordinates. A changed crop on an otherwise identical frame raises an error; clear/resample the frame. Clear frame removes all marks created on that frame, including its sheet/batch color hints.

Protect disks restore original pixels before resizing; final legacy color cleanup is disabled for protected frames to avoid deleting protected artwork. Large or wrongly placed protection can preserve unwanted background. Eyedropper preview uses the LINE renderer even if the main window is currently in frame-crop mode; select transparent output for production.

No automatic enclosed-region removal, Lab conversion, halo-free guarantee, AI model or full mask/Undo-Redo editor is claimed. Visible residual fringe remains a separate decontamination backlog item. Preview is manual (Update preview); Apply stores edits even if the user has not refreshed every frame. Only explicit visual review can approve a result.

## Verification evidence
Root `.venv`: 50 tests passed in 34.87 s. Native Qt synthetic mouse click verified scaled source-coordinate mapping; threaded preview and config save succeeded. Real sheet point near source (520,310) on sticker 02 removes the trapped background between thumb and face. Manually viewed original, dialog screenshot and exported PNG; white outline, text and star remain visible, residual fringe still visible elsewhere. Evidence: `output/background-picker-ui.png`, `output/guided-sample/stickers/02.png`, `output/guided-sample/production_report.json` (10 outputs, zero technical failures). No scripted visual score substituted for human-visible inspection. Cross-OS GUI UAT not performed.
