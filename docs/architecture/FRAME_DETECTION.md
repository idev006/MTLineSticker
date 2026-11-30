# Frame detection correction — 2026-09-20

## Contract

Detect framed artwork independently of background removal. Search dark ink and chromatic ink across hue families; ignore hidden RGB under transparent pixels. Accept candidates only when all four sides have sustained line support. Do not infer frames from an arbitrary foreground bounding box. Deduplicate nested strokes and preserve reading order. No filename, sample coordinates, or fixed 5×2 grid may be embedded in the engine.

2026-09-23: before suppressing contained candidates, reject a group container only when supported non-overlapping child cells form a regular partition and match external peer cells. This recovers the two right-column cells in BIIIGBEE 03 sheet 4 without relaxing detection thresholds or inventing missing rectangles. See [container recovery contract](FRAME_CONTAINER_RECOVERY.md) and [Lessons Learned](../project/LESSONS_LEARNED.md).

When artwork touches the black rule and contour topology collapses many cells into one outer rectangle, use a projection fallback. It accepts only compact dark-line runs covering at least 70% of the opposite sheet dimension, pairs alternating sides, requires at least a 2×2 grid, regular positive gutters, bounded cell-size variation and at most 80 cells. The inferred row/column count comes from the image; it is not fixed to a known sample. Prefer the grid only when it yields at least as many valid frames as contour detection.

When one or a few contours are fragmented but surrounding cells establish a regular 2D lattice, peer-supported gap recovery may add a missing cell. It requires at least two rows and three columns, regular spacing and dimensions, at least three present orthogonal neighbors, a low hole ratio, no overlap and >=70% dark-ink support on each of the four inferred sides. The expected sticker count is never used to invent a cell. If evidence is incomplete, keep the conservative detections and let expected-count preflight block the sheet. See [peer-supported recovery design and evidence](FRAME_GAP_RECOVERY.md).

## Verification plan

Synthetic dark/light colored rectangular sheets, transparent hidden RGB, multiple grid sizes, rounded corners, foreground-only negative fixtures, artwork merged into frame sides, and irregular full-length lines that must not become a grid. Existing pipeline regressions must pass. Run real sheets through the batch service and inspect outputs visually. Background alpha preservation and decorative frame/number cleanup remain separate concerns: do not erase artwork merely to conceal leftover frame marks.

## Scope

2026-09-21: Minimum candidate dimensions now scale down with sheet dimensions (width: 10%, bounded 40–200 px; height: 5%, bounded 40–150 px; area: 0.5%, bounded 1600–30000 px²). This supports dense 5×8 sheets whose frames are about 174 px wide, while keeping four-side evidence and the aspect-ratio checks. No resizing of source data is used for detection.

This change repairs automatic detection. User-defined grid/expected-count controls are future work. Unframed sheets remain unsupported. All processing stays in the engine; preview and batch share detection.

2026-09-21 follow-up: `สอ.ภ.6/s11.png` (992×1586 RGBA) originally collapsed to one frame because internal artwork merged with the black rules. The projection fallback detected 5 columns × 8 rows and produced 40 ordered crops. Auto background mode preserved source transparency. Both natural cut and 370×320 prepared sets contain 40 files, technical failures are zero, automated visual QA passes, and the white/light-green/dark contact sheet plus sticker 40 were inspected visually. Full regression: 124 passed, 4 private-fixture skips.
