# Evidence-backed frame-container recovery — 2026-09-23

## Reproduced defect
BIIIGBEE 03 sheet 4 contains a 2×5 layout, but detection returned 9 frames. A 419×729 candidate at (1708,5) enclosed two valid 406-pixel-wide cells at (1715,12,406,348) and (1715,378,406,349). Both children score 1.0 on every side. The area-descending containment filter kept the parent and discarded both children. Global projection fallback rejected 11 vertical strong-line runs (including an artwork run at x294–301), so it could not recover the cells. Count validation correctly blocked the sheet.

## Change boundary / acceptance
Retain original color/alpha/side-evidence thresholds. First collapse near-equivalent candidates. Reject a containing candidate only when two or more non-overlapping supported children form a regular row or column, cover at least 75% of its area, nearly span its bounds, and every child matches an external neighboring frame in size and row/column alignment. Without that corroboration retain conservative existing containment behavior. Do not lower thresholds, use expected counts to invent cells, depend on filenames, or hardcode sample coordinates.

Add synthetic 2×5 bridge/container reproduction and negative tests for nested artwork, gaps, irregularity and missing external peers. Re-run all detection/frame regressions, then the whole suite. Run the four BIIIGBEE 03 files to a new result directory, retaining the original failed run. Verify 10 per source, 40 prepared/cut pairs, source hashes and visual crop/edge evidence. Technical completion is separate from visual artwork approval.
