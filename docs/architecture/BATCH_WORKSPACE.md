# Batch workspace — design and acceptance

2026-09-07. Subject: a production workbench for framed LINE sticker sheets; primary task is selecting, preparing and inspecting each independent sheet.

## Design direction
Cool ink #203047, slate #607087, pale blue #EEF3F8, white #FFFFFF, action blue #255FAD, warning amber #A46312. Segoe UI body and Semibold section headings; Consolas only for file/technical data. Quiet workbench chrome; the signature is a configurable proofing surface on every sticker card, with shared and individual color overrides. No decorative dashboard metrics.

Layout selected: resizable three-panel workbench, not multiple modal setup forms.
```
Project / import / save                 Run selected / Run all / Cancel
Sheets (multi-select) | Source / Results / Log tabs | Item / Defaults tabs
thumbnail + state    | resizable proofing area    | overrides and reset
                     | adjustable card size/color| frame override selector
Status and actionable errors
```
Review: a full-screen card grid would hide sheet-specific settings. Keep the inspector visible and results local to the selected sheet; allow splitter resizing and persist layout. Empty states explain the next action. Colored proof backgrounds never modify PNG pixels.

## Acceptance BW1–BW8
1. Headless BatchProject/SheetJob model with stable IDs, selected/enabled state, own override dictionaries, frame override dictionaries, status/error/output list. Effective config = defaults → sheet → frame. Resolve/validate centrally, never in UI.
2. Versioned project JSON stores relative paths and config; save atomically; load validates types and reopens items. Inputs changed since import fail explicitly. Output revision folders preserve earlier results.
3. Batch runner uses one spawn worker per sheet with its effective config. Fail one sheet without losing others; report per-item outcome. Cancel pending work cooperatively, no forced termination promise.
4. New Desktop uses horizontal QSplitter, source/results/log tabs, item/defaults inspector tabs, multi-selection, add files/folder, remove, open/save, Run selected/all and Retry failed. UI only translates widget values and invokes services.
5. Settings show inherited versus overridden state; reset sheet/frame; apply selected properties to selected sheets explicitly. Workers remain project-level. Existing background picker edits the chosen sheet only.
6. Result cards show PNG filename, full image, proof background selector (checker/white/dark/chat/custom), per-card overrides and common background; double-click opens large inspection view. Background painting must not write PNGs.
7. Dirty project protection, source missing/changed errors, stale results after settings changes, responsive empty states and keyboard focus. QSettings remembers splitter/window layout, not business configuration.
8. Headless tests: distinct configs, frame precedence, project roundtrip, failures, mixed batch; native Qt smoke and visual layout inspection. Windows evidence only; other OS GUI execution not claimed.

Kanban: BW-model In progress; BW-UI Ready; BW-tests Ready. Package submission, brush/matting extensions and restart-resume remain separate backlog. This workspace produces individual technically checked PNGs and visual QA, not automatic commercial approval.

## Implementation status and evidence
BW-model/BW-UI/BW-tests complete. `batch_project.py` provides BatchProject/SheetJob, frame overrides, atomic portable project save/load and per-sheet process dispatch. `batch_cli.py` runs saved projects without Qt. `batch_ui.py` is the new default Desktop adapter; original folder pipeline/CLI remains available.

Verified root `.venv`: **58 tests passed in 54.42 s**. Includes inheritance, isolated changes, frame override sizing, relative project roundtrip, rejected malformed project, independent errors and preservation of earlier output revisions. Native Qt smoke verified per-card versus common proof color and unchanged PNG bytes, property edits and stale status. UI visually inspected at 1440×900 and 1100×720 logical window sizes; evidence `output/batch-workspace-final.png`, `output/batch-workspace-compact.png`.

Actual source sheet ran through `batch_cli` to `output/workbench-demo`, generated 10 technically validated stickers and saved `output/workbench-demo.project.json`. Existing user exports were not overwritten. Image content quality has not been newly approved by this UI iteration.

Limits: result proof colors are session-only; source view fits the sheet without editable frame overlays; frame targets are numeric or chosen from result cards; no approval workflow or new halo correction. Background picker in the new workbench offers frame/sheet scope only; old presets containing batch hints are contained within that job's config. Per-frame inset overrides may require resampling. Cancel waits for active workers; output artifacts from cancelled/failed runs can remain in their unique revision directories, but are not recorded as successful results.
