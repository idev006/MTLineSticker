# Peer-supported recovery of interrupted frame borders

## Problem and observed evidence

On 2026-10-22 the LOVE LOVE NO.1 sheet `ChatGPT Image Oct 22, 2026, 11_27_44 AM-2.png` contained an intended 4×2 layout. Contour detection returned seven cells because artwork joined and fragmented the lower border of the top-row, second-column cell. The cell's position and size are independently represented by the complete bottom row and the other top-row cells. On the inferred rectangle `(485, 6, 464, 400)`, dark-line support across the top, bottom, left and right sides measured 0.921, 1.000, 1.000 and 0.822 respectively using the existing side scoring geometry. Existing global projection did not yield a grid.

## Design

Frame detection may propose a missing grid cell only after the already detected, four-sided frames establish a regular two-dimensional lattice. This is local geometry recovery, separate from user expected counts and unrelated to background cleanup.

1. Cluster detected frame origins into row and column axes using a tolerance derived from median frame size. Require at least two rows, three columns, repeatable positive pitch and bounded width/height variation.
2. Consider only unoccupied intersections inside the detected lattice. A candidate needs all available orthogonal adjacent cells: both left and right peers for an interior column, plus the above and/or below peer when that row exists. Require at least three independent peers.
3. Derive the candidate rectangle from the median size of neighboring cells and the row/column coordinates; never use expected sticker count, filename, or sample-specific coordinates.
4. Reuse four-side dark-ink support scoring on the original visible-pixel mask. Every side must meet the current 0.70 coverage threshold. Reject candidates that overlap detected frames or fall outside image bounds.
5. Limit inferred cells to at most 12.5% of the lattice (at least one for small lattices); if the number of holes exceeds the limit, infer none. Existing detections remain unchanged.
6. Union only geometrically corroborated and locally supported cells with contour/projection results, then keep reading order. Normal expected-count preflight remains active and must still block incomplete sheets.

The algorithm intentionally rejects a blank cell even if its expected count would fill the grid. A genuine frame-colored sticker touching the rule can contribute side support; visual review remains necessary. Low confidence leaves the sheet blocked for user correction.

### Chromatic-rule recovery extension

The dark-ink recovery path above remains unchanged. A separate conservative path may recover at most two holes (and no more than 25% of the grid) when the established peers and every candidate share a chromatic rule mask. Require at least six directly detected peer frames on a regular grid, with at least 80% (minimum five) of those peers showing >=70% support on all four sides for the same hue mask. Every inferred rectangle must also show >=70% support on each of its four sides for that same mask, lie in an unoccupied grid intersection, have at least one direct orthogonal peer, remain in bounds, and not overlap another frame. The hue mask is derived from the existing detector's chromatic bands over visible pixels; expected count and file identity are never inputs.

This is a separate evidence path, not a relaxation of the dark recovery path's 12.5% hole cap and three-neighbor rule. It permits a small number of colored-rule candidates only when direct color evidence closes all four sides and peer frames independently establish that color as the grid rule. Candidates remain marked inferred for visual review. Hue-colored artwork connected to a frame could still pass these geometric checks, so the warning and human review remain mandatory.

Recovered rectangles remain distinguishable from directly detected frames. Per-sheet JSON records `inferred_frame_rects`; each sticker record carries `frame_inferred`; preflight gives a review warning and displays inferred rectangles with a purple dashed outline. Detection/reconstruction stays in the engine. The UI only presents the review state and geometry.

## Acceptance and regression

- Reproduce the target sheet's eight ordered frames without embedding its dimensions, coordinates, file name or expected count in the engine.
- Recover synthetic regular grids with one interrupted frame border; cover top, bottom, left and right missing slots and artwork touching sides.
- Reject geometrically plausible holes with a missing side, weak side support, no complete orthogonal peer set, irregular pitch, too many holes, overlap, or outside-image geometry.
- Recover the real `เข้น้อยกลับบ้านครั้งแรก/1.png` two bottom-row holes only from matching four-sided green-rule support and peer geometry; keep `2.png`'s top-row gap blocked while its fourth-side evidence remains weak.
- Preserve current colored/rounded frames, 5×8 dense grids, BIIIGBEE 03 container recovery, transparency handling, ordering and all unrelated engine regressions.
- Run expected-count-8 preflight and processing on the target source to a fresh output folder, verify eight natural and 370×320 prepared images, source hash parity, and visual proofs on white/light-green/dark.
- Verify preflight and production reports identify the inferred frame, and the native preflight marks it for visual review.
- Never weaken existing safety checks to obtain a passing count.

## Risks and limitations

Geometric consistency cannot establish semantic sticker completeness by itself. A very regular decorative grid inside artwork might resemble cells, so all four side support checks and adjacent peers are mandatory. Connected frame-colored artwork may still satisfy these checks, and crop-risk/alpha-haze flags still need review. The engine must expose only the inferred rectangle geometry in its existing detection report; this design does not add a UI override or claim clean artwork.
