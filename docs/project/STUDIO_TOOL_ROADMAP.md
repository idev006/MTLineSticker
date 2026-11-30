# Sticker workflow proposals — 2026-09-25

The user approved starting the first two priorities. Crop-risk overlay and revision-bound latest Path/Mask persistence are implemented; automatic replay after reprocess remains deliberately unsupported. Remaining rows are proposals, not implemented features. Priorities derive from actual 05–07 evidence and current repair limitations.

| Priority | Proposal | Use case and acceptance |
|---|---|---|
| P1 | Source edge/clipping overlay | Warn and show pixels where artwork touches crop/frame; distinguish source damage from engine crop. Never auto-delete to suppress warning. |
| P1 | Persistent vector paths and non-destructive masks | Save editable anchors and mask separately per sticker; reopen/reprocess without losing work. Bind edits to source hash and coordinates; reject incompatible replay. |
| P1 | Select and Mask refinement | Expand/contract selection, bounded fringe cleanup and alpha-only preview; Protect real white die-cut/artwork, test on multiple backgrounds. |
| P2 | Before/after QA at matching zoom | Synchronized source/cut/prepared views, alpha-only view and click-to-warning location; reduce false-positive review effort. Extend existing comparison tools. |
| P2 | Batch repair recipes with per-sticker exceptions | Preview recipe on selected images, apply only approved settings, preserve history and allow rollback; no automatic destructive propagation. |
| P2 | Deterministic sheet template generator | Generate exact rows/columns/frame/gutters as a separate transparent guide; validate incoming generated artwork against template, never assume image prompts guarantee geometry. |
| P3 | Export readiness dashboard | Aggregate missing/duplicate images, alpha/padding/dimensions and review decisions before export; retain warnings, do not equate technical validation with artistic approval. |

Recommended next iteration: source clipping overlay first; persistent paths/masks second. Existing manual repair, comparison and validation should be extended rather than duplicated. No AI reconstruction or automatic artwork approval proposed.
