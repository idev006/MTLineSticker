# Multi-sheet background workflow

2026-09-07. Engine-first extension; scope is sheet selection and guidance visibility, not automatic visual approval.

Acceptance MS1–MS5:
- Scan lists every source with relative path, guidance state, local sample/protection counts and RGB hints. Identical filenames remain distinguishable by path; duplicate content is indicated.
- Default state AUTO means per-frame background estimation, not QA PASS. SAMPLED means local background marks exist. REVIEW means batch hints affect this sheet or local crop marks are stale/invalid. Guidance for missing source hashes is reported separately.
- Double-click/select a sheet to open its picker. Save/Apply preserves other sheets' marks; Clear and Undo in a sheet session must not remove another sheet's marks.
- State derivation lives in a headless catalog service. UI only displays results and opens the selected path. Tolerance is still a shared config value, explicitly labelled in the picker.
- Validate mixed-color sheets together with workers=2 against individual processing. Local hints must not appear on unrelated sheets. Test catalog states, stale inset, duplicate names, preset reload and edit isolation.

Workflow: Scan → sheet list → choose sheet → frame/sheet color samples → Apply → updated list → repeat if needed → Save config → batch process. Batch scope is explicit and visibly flagged. No source is marked visually approved by choosing a color.

## Implementation and verification
Completed: `guidance_catalog.py` derives inventory without Qt; Desktop displays Sheet backgrounds and opens the selected source. Undo now searches only the active source's marks. Global tolerance is labelled Shared tolerance. Changing inset refreshes stale status; changing input/recursive requires rescan.

Root `.venv`: 53 tests passed in 39.97 s. Mixed green/pink sheets with independent local guidance produced the same per-file hashes in workers=2 batch as independent runs. Tests cover save/reload, same filenames under distinct folders, AUTO/SAMPLED/REVIEW, stale crop, absent sources and cross-sheet undo/clear isolation. Native Windows sheet table and selected-path routing smoke PASS; UI image inspected at `output/sheet-backgrounds-ui.png`. No new claim of automatic visual approval, halo elimination or non-Windows GUI UAT.
