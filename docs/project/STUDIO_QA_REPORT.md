# Studio verification — 2026-09-07

This report is chronological evidence. Test counts from different runs are not additive; older limitations may be superseded only by explicit later evidence. The latest workflow source changes are not included in the previously tested 0.3.1 installer ZIP.

## Independent batch workspace iteration
- **58 tests passed in 54.42 s** in root `.venv`.
- Real sheet processed via saved project and headless batch CLI, 10 successful PNG outputs; state saved to `output/workbench-demo.project.json`.
- Native Qt smoke: sheet/frame setting changes mark old output stale; common Dark plus individual White card backgrounds remain isolated; original PNG bytes unchanged.
- Visually inspected wide/compact screenshots, corrected clipped inspector fields with stacked form rows and scrolling. Evidence `output/batch-workspace-final.png`, `output/batch-workspace-compact.png`.
- No non-Windows GUI or packaged executable UAT performed; no new assertion that existing image edge defects are fixed by the new UI.

## Background guidance iteration
- **50 tests passed in 34.87 s** in root `.venv`.
- Seven background colors, same-color enclosed foreground retention, explicit hole seed, protected pixels, local/sheet/batch scope, stale crop, median color sampling, v1-to-v2 preset migration, preview/export equality and legacy cleanup protection tested.
- Native Qt test click matched source coordinate near (520,310) on frame 02; threaded preview and preset save PASS.
- Real batch with guidance: 10 PNGs, zero technical failures. Manually opened original, UI screenshot and output 02: enclosed green patch removed while text/star remain. Residual fringe remains; no whole-set visual approval claimed.
- Evidence: `output/guided-sample/`, `output/guided-sample.json`, `output/background-picker-ui.png`. Existing user output directory was not overwritten.

## Engine-first iteration
- Root `.venv` regression: **36 passed in 38.67 s**.
- Added tests: preset roundtrip and explicit CLI overrides, rejected wrong types/ranges/schema, atomic-save failure preserves previous file, Windows/macOS/Linux config directory policy, core imports without Qt, serial versus parallel output hashes across three same-named sheets.
- Native Windows Desktop adapter save/load smoke preserves non-visible `fit_margin` and `bg_softness` values; PASS.
- Actual sample via CLI with `--save-config`: 10 outputs, zero technical failures; evidence `output/engine-first-check/production_report.json` and `output/engine-first-preset.json`.
- Whitespace check PASS. CI matrix added; Linux/macOS execution and packaged application UAT are not claimed.

## Root environment verification after user clarification
Existing `F:\programming\python\MTLineSticker\.venv` is now the canonical runtime. Installed editable `engine[desktop,test]` into it and ran `.venv/Scripts/python.exe -m pytest -c engine/pyproject.toml engine/tests -q`: **26 passed in 31.65 s**. Run/test/build PowerShell scripts parse successfully and reference the root interpreter. A new executable build was not performed.

## Results
- `python -m pytest -q` in engine: **26 passed in 27.38 s**.
- Actual user sheet: 10 frames detected and exported, 0 technical failures, PNG RGBA 370 × 320.
- Sample output: `output/sample-transparent/stickers/01.png` through `10.png`.
- Visual evidence: `output/sample-transparent/visual_qa_sheet.png`, examined on white, green and dark backgrounds. Thai captions, white sticker outlines, character props and blue droplets retained; corner numbers removed.
- Native Windows Qt widget render: PASS, Thai/English controls readable; evidence `output/desktop-windows.png`. Offscreen Qt plugin produced missing glyphs, so it was not used as Windows visual evidence.
- Git diff whitespace check: PASS (line-ending notices only).

## Traceability
| Requirement | Evidence |
|---|---|
| R1 | 18-frame jitter regression, real ten-frame sample, no-frame case |
| R2 | Default RGBA output, technical canvas/margin validator, explicit RGB frame-crop regression |
| R3 | No second crop regression, white/blue preservation regression, light/dark sample inspection |
| R4 | Number removal enabled for real sample, disabled by default; protected top-left caption regression |
| R5 | Native Windows widget construction/render and CLI end-to-end processing |
| R6 | Three overlap cases, same-name sheet isolation, human-review status regression |
| R7 | Full regression suite and generated sample reports |

## Iteration findings and fixes
1. Removing the old ten-frame cap exposed a nested character contour counted as an eleventh frame. Remove contained candidates rather than truncate output.
2. Legacy spill cleanup erased white outlines and blue decorative droplets. Disable aggressive cleanup by default.
3. Number erasure originally left bottom fragments. Extend explicit label region to 55 × 42 px.
4. Same-named sheets in recursive folders previously shared work paths. Isolate them by source-path hash and retain source identity.

## Limits
Automated checks cannot certify artwork quality. Sample status remains REVIEW_REQUIRED; 10 is not a submission count. Human commercial approval, live end-user desktop interaction/UAT, signed executable and clean-machine installation are not completed by this report. Complex backgrounds, connected grid borders and artwork touching borders require a future workflow. No universal AI matting claim is made.

### 2026-09-07 — Single-sticker preview / reprocess
- Root virtual environment regression: **60 passed in 56.29 s**.
- New service tests cover preview without writes, invalid/changed sources, cancellation, old-file preservation, sibling path/byte isolation, preview/export equality, stale-settings rejection, partial freshness, legacy keys and saved project roundtrip.
- Native Qt smoke passed: target button state, editing lock during work, comparison dialog, proof palette, zoom and worker result delivery.
- Visual inspection by the assistant of `output/single-sticker-preview.png`: before/after panes and controls readable; light-green background exposes residual fringes. This change adds inspection/reprocessing workflow, not a new fringe-removal algorithm. Remote OS CI not executed.

### 2026-09-08 — Clean white edge
64 tests passed in 64.31 seconds in root .venv. Synthetic mixtures cover green, purple and blue backgrounds; white/protected pixel preservation, default-off identity and unrelated art preservation verified. Native Qt controls, project roundtrip and legacy preset migration passed. Assistant visually inspected output/clean-edge-preview.png: white outlines and main artwork remain, residual fringe still visible; do not claim complete halo removal. No user exports overwritten.

### 2026-09-08 — Manual mask editor
Root .venv regression: 66 passed in 64.35 seconds. Tests verify disconnected same-color regions remain untouched, selection erase, undo/redo, RGB preservation, brush restore after reopening, old-file preservation, project reference isolation/roundtrip, empty-output validation rejection and external-change detection. Native Qt smoke verifies tools, save-enabled state, undo and zoom. Assistant inspected output/mask-editor-preview.png visually: editor tools and image render readable on bright green. No user exports modified. Manual masks are not replayed by engine reprocessing; hard brush and RGB-tolerance selection may require careful edge refinement.

### 2026-09-08 — Workflow and control UX
68 tests passed in 66.28 seconds. New Qt control tests verify slider/spin synchronization, single change emission, silent settings load, preserved out-of-common-range preset values and clean-edge radius enablement. Native desktop smoke verifies contextual mask radio modes and slider enablement. Assistant visually inspected output/workflow-controls.png and output/mask-controls.png: grouped inspector and tool controls readable; scrollable inspector retains lower actions. Workflow/use-case review and implementation decisions recorded in WORKFLOW_UX_REVIEW.md. No new engine behavior, manual-mask replay or packaging feature claimed. Cross-OS UI rendering not executed.

Spinner follow-up: native click reproduction at strength 5 and radius 1 passed both directions; reported nonresponse not reproduced. Replaced native arrows with explicit accessible −/+ buttons and boundary disablement. Numeric UI regression: 3 passed, including actual Qt mouse clicks.

Post-process editor extension: 70 tests passed in 81.20s. Regression covers selected-color isolation, preserved alpha, RGB undo/redo and saved-revision reopening with edited colors. Native Qt smoke passed and assistant visually inspected result cards with direct Edit image and editor replacement controls. No sheet-level replacement or manual-edit replay claimed.

Selection audit regression: 73 passed in 62.36s. New viewport mouse tests at 121/301/800 percent zoom cover scrolled/centered selection, live tolerance, source feedback, transparent rejection, replacement preview, Apply color and Undo. Native Qt click smoke passed; assistant visually inspected audit-click-feedback.png. Original user-reported failure still not reproduced; diagnostic UX improved without claiming confirmed root cause.

Explicit color workflow: 74 tests passed in 76.72s. Added real viewport test for Remove, connected vs all disconnected matching regions, source label, alpha-zero preview without mutation, Apply transparency, unchanged source file, Undo and operation-switch clearing. Existing Replace tests pass. Native screenshots color-workflow-replace.png and color-workflow-remove.png inspected visually; source swatch, target and operation-specific Apply visible. Sheet rule editing not implemented in this increment.

Review/export: full regression 75 passed in 98.36s; subsequent focused suite 6 passed in 4.00s including added Save & next test. Lifecycle test covers review persistence, blocked unreviewed export, correct latest revision bytes, sibling approval preservation, config invalidation and immutable old collection. Native workbench smoke passed; updated review cards/export action screenshot inspected visually. Export is reviewed PNG collection, not complete LINE submission package.

Compact header: native workbench smoke passed. Visually inspected refreshed workflow-controls.png: toolbar replaces title/subtitle and two action rows; results and inspector start near top, more vertical image/settings area visible. Processing code unchanged.

Native theme: removed workbench/toolbar/numeric QSS; native smoke passed and screenshot inspected. Eight focused UI tests passed in 1.90s. Theme rendering verified on current Windows session only; other OS/dark-mode transitions not tested.

Locale smoke: simulated th_TH/ar_EG defaults overridden to C; spin/double-spin display 1234 and 12.50, platform style unchanged.

About Us: native dialog credit check passed and screenshot visually reviewed; MT credit and version displayed. No processing changes.

### 2026-09-09 — Windows source installer release
Built allowlisted ZIP with Thai HTML/Markdown manual, prompt examples and BAT helpers. Extracted to a fresh path containing spaces. Setup successfully created a new Python 3.12 environment and installed desktop/test dependencies; Check reported Environment OK; native BatchWindow opened/closed successfully. Packaged test suite: 75 passed, 1 skipped in 95.73s. Skip is the private user-sheet sample, deliberately excluded from distribution. ZIP CRC and every SHA256 manifest entry verified. This is an online Python-based installer, not a bundled offline executable. No private sticker inputs, outputs or prebuilt .venv included.

Run selected audit: reproduced lost multi-selection before fix; now 8 focused tests passed in 24.02s. Real Qt button dispatch and process workers tested with two highlighted rows, enabled/disabled combinations, untouched unselected third job, preserved selection after refresh, empty selection and cancelled output picker. Current-item restoration uses NoUpdate.

Paint release: full regression 82 passed in 70.86s. Tests cover opacity blending, alpha lock, soft edges, unchanged transparent RGB, zero opacity, no accumulation from duplicate segments, single-stroke undo/redo and revision reopen. Actual viewport press/move/release smoke passed; screenshot inspected. Paint controls condensed after visual review and native smoke repeated. Pressure input not supported.

## 2026-09-20 — Background modes verification
Full suite: 85 passed before final UI/report refinements. Targeted regression after refinements: 10 passed (background modes, single-sticker processing, multi-sheet guidance). Includes transparent framed PNG, preserved partial alpha, white backing on colored background, uncertain white background, per-sheet/frame override isolation, preset roundtrip/legacy compatibility, and disabled Keep controls. Heuristic detection is not semantic segmentation; visual review remains required.


## 2026-09-21 — Printed frame cleanup
Full suite before final saturation safety guard: 100 passed, 4 private-fixture skips. After the guard and UI/preset checks: 16 targeted tests passed. Native SettingsForm screenshot inspected: independent frame checkbox remains enabled in Keep mode; C-locale numeric controls retained.
Real batch: Pong 40 outputs, Bua 40 outputs; final projects under each user result directory/verified. All eight contact sheets inspected visually on white, green and dark. Pong large vivid green rules removed; minor attached color remnants still require review. Bua pale rules deliberately preserved after visual trials showed risk to green clothing/leaves. Number badges remain. Experimental outputs are labeled DO NOT USE; no commercial approval claimed.


## 2026-09-21 — Dense 40-frame sheet
Adapted minimum candidate size to sheet dimensions; 993x1584 real sheet now detects 40 frames. Batch exported 40 technically valid PNGs to user result/Sep21-053816. Full overview and first output inspected visually: colored fragments remain from input; no approval claimed. Regression: 35 passed including existing private Bua fixtures, dense-grid synthetic, core and background modes.


## 2026-09-21 — Optional canvas preparation
Full suite: 109 passed, 4 private-fixture skips. Six canvas tests cover alpha-bounds centering, odd-size alignment, contain/aspect ratio, explicit upscale, solid-background source-over, invalid settings, preset roundtrip, unchanged source bytes, collision-free exports, preview/export parity and native dialog batch worker. Native dialog screenshot and real processed sample exported at 370x320 transparent and 500x500 pink inspected visually. Latest changes add save-error handling and isolated test settings; targeted canvas suite rerun. Canvas exports are not reviewed-project outputs and carry technical check results in their manifest.

Safe-area revision: default minimum padding is 10 px and Fit artwork to safe area is enabled. The full suite passed 112 tests with 4 private-fixture skips. A real processed sticker was exported to a 370×320 transparent canvas; the artwork was 310×300 and the recorded padding was L30/T10/R30/B10. The preview screenshot and exported PNG were inspected visually. Landscape, portrait and square parameterized tests verify that aspect ratio is preserved, the artwork is centered, one opposite pair reaches the requested padding, and no side is below it.

## 2026-09-21 — Requested real production rerun
Ran the specified `ChatGPT Image Sep 21, 2026, 05_38_16 AM.png` only, using a byte-identical isolated input, and exported 40 stickers to the requested Pong result directory. Technical failures: 0; automated visual QA: PASS. Ran all four PNG sheets in the requested Bua source directory and exported 40 stickers to its requested result directory. Technical failures: 0; automated visual QA: REVIEW_REQUIRED because `34.png` exceeded the strong edge-background-spill threshold. Both three-background contact sheets were inspected visually. Pong appeared clean at contact-sheet scale. Bua retains the source's green number badges and small green remnants; an isolated `remove_frame_numbers` trial removed the digit but left part of its green badge, so that trial was not used to replace the main outputs. Human edit/review remains required; no commercial approval is claimed.

## 2026-09-21 — Dual output sets
Each line-sticker run now derives two numbered sets from the same processed RGBA artwork: natural-size `stickers-cut` and proportional centered `stickers-370x320`. Default minimum padding was aligned to 10 px. Regression before the final real run: 112 passed, 4 private-fixture skips; focused dual-output/default-padding suite: 30 passed. Both requested destinations were regenerated with 40 numbered files in each folder. All prepared files were exactly 370×320 and their minimum measured content padding was 10 px; technical failures were zero. Cut and prepared contact sheets were inspected visually. Pong automated QA passed. Bua remained REVIEW_REQUIRED for `27.png` and `34.png`, where visible green source badge/frame remnants triggered strong edge-spill findings. No human approval is implied.

Final regression after aligning the preserved-alpha expectation with the documented trim-then-fit contract: 112 passed, 4 private-fixture skips in 83.05 seconds.

## 2026-09-21 — Paired revision synchronization
Batch project state now persists prepared and natural-size cut paths in frame order. Full runs and single-frame reprocessing create both from one engine render. Saving a manual canvas edit creates an immutable alpha-trimmed cut counterpart plus `pair.json`, invalidates that frame's review, and leaves prior files intact. Legacy projects load with an empty cut list and are explicitly UNSYNCED until reprocessed. Reviewed export blocks missing pairs and writes verified `stickers-370x320` and `stickers-cut` directories with both hashes in one manifest. Results UI switches between both sets and shows pair count/status. Focused engine/model/editor/review/UI tests passed (14 + 3); final full regression: 112 passed, 4 private-fixture skips in 79.26 seconds. Offscreen native UI screenshots for prepared and cut modes were inspected; the test environment lacked Thai glyphs, while layout, 40 cards, view control and native resizing rendered correctly.

## 2026-09-21 — Detached corner badge removal
Replaced fixed 55×42 corner painting with explicit alpha-component detection plus a compact chroma-enclosure fallback for badges connected by neutral/frame alpha. The operation runs only when requested, applies to preserved-alpha Auto and Remove, and is bypassed by Keep. Synthetic tests cover detached removal, connected artwork preservation, alpha bridging and mode behavior. Full regression: 116 passed, 4 private-fixture skips in 74.38 seconds. The four real Bua sheets were rerun with the option enabled: 40 of 40 corner badges were removed (97,708 visible source pixels), both 40-file output sets passed technical validation, and the three-background contact sheet was inspected visually. Character artwork and captions were retained. `27.png` and `34.png` remain REVIEW_REQUIRED for separate small green frame remnants; badge removal does not conceal that finding.

## 2026-09-21 — Safe pale-frame fragment cleanup

Added a post-matte cleanup that uses frame colors measured on all four sides, then limits deletion by topology. It removes compact detached perimeter fragments, sparse boundary rules, faint frame-colored boundary pixels, and remote alpha islands. The final support-zone pass can alter only pixels at alpha 16/255 or below and preserves a three-pixel band around meaningful artwork; opaque pixels and the source files are not modified. Synthetic coverage includes same-color interior artwork, neutral bridges, sparse rules, faint renderer-visible RGB, disconnected low-alpha islands and alpha threads.

The Bua sheets were processed again to the requested result directory. Output count is 40 in `stickers-cut` and 40 in `stickers-370x320`; technical failures are zero. Contact sheets on white, light green and dark plus full-size 27 and 34 were inspected visually. The detached green frame fragments are no longer visible; character, captions, white die-cut outline and main antialias are retained. Automated QA remains REVIEW_REQUIRED for 27 and 34 because its spill heuristic also matches legitimate blue/green artwork. Those pixels were deliberately kept to protect the main image. Full regression: 122 passed, 4 private-fixture skips in 91.10 seconds.

## 2026-09-21 — Tight 5×8 grid recovery (`สอ.ภ.6/s11.png`)

The first real engine run detected one 983×1529 outer frame and correctly failed count QA. Analysis found high-confidence repeated black rules, but artwork touching those rules destroyed the individual contour holes. Added a projection fallback with 70% line coverage, compact line runs, alternating side pairs, positive regular gutters, bounded cell-size variation, a 2×2 minimum and an 80-cell ceiling. No filename, fixed count or sample coordinates are used.

The corrected run in Auto mode detected 40 frames in reading order and exported 40 files to both `stickers-cut` and `stickers-370x320`. Technical failures: 0; automated visual QA: PASS; overall status remains REVIEW_REQUIRED until human approval. The three-background contact sheet, cut contact sheet and full-size sticker 40 were inspected visually; all captions and artwork were complete, including the taller final row. Full regression: 124 passed, 4 private-fixture skips in 77.62 seconds.

## 2026-09-22 — Four `ChatGPT Image ... 09_48` sheets

Ran the four requested 1983×793 RGBA sheets together with Auto background mode and four workers. Each sheet produced 10 frames in reading order, for 40 natural cut PNGs and 40 prepared 370×320 PNGs. Technical failures: 0. Automated visual QA is REVIEW_REQUIRED: 16 files exceeded the edge-spill thresholds (`03`, `08`, `13`, `14`, `16`, `20`, `23`, `24`, `25`, `28`, `29`, `31`, `33`, `34`, `35`, `36`). The three-background contact sheet, cut sheet, and representative flagged images were inspected visually. Detection and cropping are correct, but cyan/green source fringe remains around parts of the white die-cut outline. These files are valid technical PNGs but are not approved for release without edge cleanup and human review. The original four inputs were not modified.


## Selectable frame cutting — 2026-09-22

Full regression after engine/CLI changes: **137 passed, 4 skipped**. After adding CLI/migration coverage and tooltip changes, focused frame suite: **15 passed**. These are separate runs, not additive test counts. Tests cover inner clearance 1/2/3, matching-color text preservation, frame-connected spurs, disconnected straight rules, protected guidance, invalid values, native controls and old preset migration.

Real engine run: four ChatGPT 09_48 sheets, inner_connected, clearance 2, Auto background, four workers, no package. Destination: `G:/My Drive/tee/lineSticker/สอ.ภ.6-result/ChatGPT-09_48-connected-edge-v2`. Produced 40 cut + 40 prepared PNGs; 0 technical failures. Automated visual QA flags 17 and returns REVIEW_REQUIRED. Four original source hashes match the staging copies used for testing; source files were not modified.

Direct visual inspection of 06, 11 and 19: green lettering is more complete than legacy output and most straight green frame rules are removed. Residual green/yellow fringe remains near artwork/feet; 11 still has small detached top remnants. **These outputs are comparison/review artifacts, not certified clean production artwork.** Automated absence of a spill flag (e.g. 06) does not establish visual cleanliness. Pure inner_edge outputs are also preserved in ChatGPT-09_48-inner-edge for comparison. No installer ZIP was built.

## Per-sheet tuning verification — 2026-09-22

- Full suite during this iteration: 139 passed, 4 skipped. After final changes, targeted frame tuning / background modes / single-sticker / geometry suite: 32 passed. Separate native target/run checks: 27 passed before the final opaque-background fix; counts are not additive.
- Added tests for asymmetric crops across four methods; empty-crop rejection; local protection; narrow cleanup bands; saved presets and per-frame inheritance; source crop overlay; locked per-frame guidance target; exact pixel equality between tuned Preview and exported cut/prepared PNGs.
- The export-parity test exposed a duplicate alpha-mask application after background extraction had already trimmed dimensions. Removed that duplicate step: extraction already combines input alpha before trimming. The regression now exercises an opaque input and passes.
- Real frame 06 from ChatGPT Image Sep 21, 2026, 09_48_33 PM (1).png previewed with inner_connected, clearance 1, top/right/bottom/left = 1/1/2/0 and cleanup band 24. Exact relative crop bounds: (7, 8, 365, 356). This is a tuning demonstration, not universal recommended settings.
- Visual UI evidence: output/frame-tuning-review/preview-ui.png and settings-ui.png. Inspected these images directly: readable controls, cyan crop boundary, discarded-area overlay, two resizable preview panels when no old output exists, and tabbed settings. Offscreen QA loaded Segoe UI explicitly for readable captures; shipping app retains platform font/style behavior.
- Preview artifacts and sample project are in output/frame-tuning-review. Source sheets are read-only in this flow. No installer or production-output overwrite performed. Existing residual-color limitations remain; use proof backgrounds and manual review.

## Selection-constrained repair — 2026-09-22

Full suite: 157 passed, 4 skipped. Following contextual-control and preview/undo refinements, repair selection and native editor tests: 13 passed (separate run). New coverage includes freehand/polygon selection at 121% and 301% zoom, eyedropper preserving selection, empty selection blocking paint, add/subtract/intersect/invert, inward feather, soft eraser buildup between strokes, stable opacity within a stroke, alpha restore, undo/redo including selection state, and save/reopen without source changes.

Inspected output/pixel-repair-review/editor-ui.png directly after rendering the native dialog with Segoe UI available in the offscreen QA environment. Brush controls are visible; unrelated color replacement controls are hidden in brush mode. Selection boundary is visible without obscuring the image. Screenshot is a UI demonstration, not an artwork cleanup approval. Thai manual HTML regenerated independently of packaging; no ZIP created.

## Windows source installer and portability — 2026-09-23

0.3.0 installed successfully in a fresh venv under a relocated Thai/space-containing temporary directory. Start.bat smoke test from an unrelated cwd passed; missing-venv case returned 1 with an actionable message. Packaged regression: 156 passed, 5 skipped. All 83 payload hashes matched archive and extracted files; no user data, venv, internal project documents or hardcoded drive paths in launcher scripts.

User then required Install Manager and ASCII digits on all machines. 0.3.1 makes Python Install Manager's py command a Setup prerequisite, probes all available py.exe commands via `list --format=json` to avoid legacy-launcher collisions, and offers one bounded retry for cold app aliases. It does not change machine PATH or uninstall launchers. Runtime must be Python 3.11+ 64-bit; existing virtual environments are local to their installation.

Portability tests: 22 passed (including scalar/settings UI and config tests). Simulated th_TH, ar_EG and fa_IR locale defaults still render ASCII digits after application initialization; standalone NumericControl explicitly uses C locale. Resource resolution is centralized and tested independent of cwd, relocated Unicode directory, and rejection of absolute/traversing resource keys. Current UI icons are user-image thumbnails/native styling; no external custom icon files are currently required. Future assets/icons are included by an explicit visual-asset allowlist. User-selected image paths may resolve to absolute paths at runtime; this is not a hardcoded developer resource dependency. No Linux/macOS runtime certification is implied by the Windows BAT installer.

0.3.1 final archive: installed with Python Install Manager in a new venv under a Unicode/space-containing directory; pip check and desktop smoke test passed. Updated archive extracted files match all 84 payload SHA256 entries. Final Check action locates the manager even with the legacy py launcher earlier in PATH. Start.bat launched successfully from an unrelated cwd. Thai/Arabic/Persian numeric tests and relocated-resource tests passed as recorded above. Archive checksum is provided beside the ZIP.

## 2026-09-23 — Six-item safety workflow (WF1–WF6)

- Baseline before changes: 39 passed (frame tuning/geometry, repair selection, paint and selected-run UI). Initial full integration: 173 passed, 4 skipped in 197.65 s. These are separate runs, not additive counts.
- Final source-coordinate comparison refinement: 29 targeted tests passed in 27.38 s. Coverage includes native source-comparison button/modal interaction, shared zoom/center, full-canvas Fit, before/after toggle, unchanged image arrays, Keep/Remove/Auto source coordinates, explicit deletion preserving same-color artwork elsewhere, source/crop mismatch rejection, preview/export equality and project/preset persistence.
- A diagnostic test initially expected the reconstructed source-extent image to have the same transparent guard dimensions as an already alpha-trimmed natural cut. Corrected that expectation: assert preserved content pixels and absolute source-coordinate samples, while keeping the independent exact preview/export parity regression. No rendering algorithm was changed to satisfy that test.
- Visual inspection uncovered Qt fitting to an alpha-dependent item shape, clipping the full canvas. Fit now uses the full picture rectangle. Final images inspected directly: `output/safety-workflow-delivery-review/linked-comparison.png`, `source-coordinate-comparison.png`, `source-coordinate-magenta.png`, `preview-with-source-action.png`, plus sheet/cleanup/workspace captures from this iteration. Source-coordinate panels retain the same face/lettering position while the selected detached green fragment disappears; same-color interior detail remains.
- Offscreen captures initially lacked glyphs. The QA capture tool now explicitly loads the system Segoe UI font on Windows; the application still uses native platform styling/fonts. No custom application theme introduced. Captures are synthetic UI/processing evidence, not certification of production artwork or cross-platform GUI behavior.
- Manual revision tests cover warning cancellation, old paired-file retention, edit provenance, history roundtrip with relative paths and legacy project defaults. Real worker tests cover bounded scheduling, cancellation before start, retaining active-sheet completion, resuming a saved project and skipping completed/disabled sheets. Resume is sheet-level, not an inside-sheet checkpoint.
- Current README/engine guide and Thai manual were corrected for launchers, Python Install Manager, saved-selection behavior, batch versus folder-pipeline architecture and historical scope. Thai HTML is generated from Markdown for F1. No release ZIP was rebuilt or overwritten; published 0.3.1 remains the prior tested installer.

Final full regression: **180 passed, 4 skipped in 118.24 s**, using the repository `.venv`, recorded in `output/safety-workflow-final-review/pytest-full.txt`. Skips are private-fixture-dependent tests. Current-document relative links, F1 resource resolution, required workflow text and deterministic Markdown-to-HTML generation passed. Tracked diff whitespace check retains an existing trailing-blank warning in DECISION_LOG.md, which this iteration did not edit.

## 2026-09-23 — BIIIGBEE 03 engine test (paused for WF3/WF6 completion)

Four 2132×738 RGBA inputs were read from the user-requested SOURCE/BIIIGBEE 03 directory. Configuration: Auto background, inner_edge, clearance 1, 10 px canvas padding, four workers, expected 10 per sheet, no badge removal and no submission package. Three sheets completed; the fourth detected 9 instead of 10, with an anomalously tall fifth rectangle (419×729) joining the two rightmost-column cells. Preflight rejected that sheet instead of silently accepting a missing sticker.

`RESULT2/BIIIGBEE 03/test_summary.json` records 30 prepared + 30 natural cut outputs, zero technical failures among those exported files, and INCOMPLETE_REVIEW_REQUIRED. All four before/after source hashes match. No per-file cyan-spill flags were raised, but the incomplete 30-image set requires review and is not an approved complete result. Original sources were viewed; full output visual review is pending because the user redirected work to WF3/WF6. No BIIIGBEE 04–07 processing started. This detection defect is a separate follow-up, not claimed fixed by the workflow delivery.

## 2026-09-23 — BIIIGBEE 03 sheet 4 containment recovery

Root cause reproduced with diagnostic candidate/side-score evidence: the two valid right-column child frames were suppressed by a larger containing contour; the global projection fallback had an odd count of vertical runs due to artwork evidence. Implemented corroborated regular child-partition selection before generic containment suppression. Existing thresholds, expected-count enforcement and original source bytes remain unchanged. See [Lessons Learned](LESSONS_LEARNED.md) and [design](../architecture/FRAME_CONTAINER_RECOVERY.md).

- Focused detection/geometry/tuning regression with actual BIIIGBEE fixtures enabled: **41 passed, 4 skipped in 6.95 s**. Synthetic reproduction demonstrates the old 9-frame result and the fixed 10-frame result. Negative cases cover insufficient peers, nested smaller details, overlapping and irregular children; horizontal partitions are covered too.
- Final full regression: **184 passed, 4 skipped in 150.18 s**. Log: `output/biiigbee03-detection-investigation/pytest-full.txt`. The four skipped tests require the older private colored-sheet fixture set; BIIIGBEE 03 fixture verification ran and passed.
- Real four-sheet rerun: each detects 10, total **40 natural cut + 40 prepared 370×320**, four workers, Auto, inner_edge, clearance 1, 10 px padding, no badge removal and no package. Technical failures: **0**. All source before/after hashes match. Re-evaluation with the legacy containment decision shows first three sheet geometries identical and only the fourth changed.
- Current results: `G:/My Drive/tee/BIIIGBEE-LINESTICKERS/RESULT2/BIIIGBEE 03/verified-frame-recovery-20260923`. The rerun used a new subdirectory and did not issue removal/overwrite operations against the earlier partial run. At final filesystem inspection the earlier partial-run files were no longer present in the parent folder; their current preservation cannot be claimed. Local before-diagnostics and this chronological record remain available.
- Visually inspected prepared contact sheets for all four sources on white/light-green/dark, natural-cut contact sheet for source 4, its numbered 10-frame overlay, and prepared 35/40 at full size on white/magenta/dark. The two right-column stickers are separate and complete in the inspected views; no missing cell or crop clipping observed there. Automated visual QA PASS, zero per-file spill flags, but overall remains REVIEW_REQUIRED for human artwork approval. This change fixes frame selection; it does not introduce a universal fringe cleanup guarantee.
- No 04–07 test started and no release installer rebuilt. Current manual Markdown/HTML and lessons record updated.

## 2026-09-24 — BIIIGBEE 04 only: engine and visual verification

Scope: user-authorized set 04 only. No applicable AGENTS.md was found in the workspace/ancestor locations. Existing dirty tracked and untracked work was preserved. WF1–WF6 are Done in the current Kanban; the historical full-run logs were read and confirm 180 passed/4 skipped for workflow delivery and 184 passed/4 skipped after container recovery. Those are historical runs, not this run. No release ZIP was rebuilt or used as evidence for current code.

Before processing, SOURCE/BIIIGBEE 04 contained 4 PNGs; RESULT2/BIIIGBEE 04 did not exist. All four source sheets were visually inspected: each contains 2 rows × 5 columns, so expected count was fixed at 10 before processing. Dimensions in filename order: 2132×738, 2134×737, 2135×737, 2132×738; all RGBA. No root-level SOURCE PNG or set 05–07 was processed.

New run: `G:/My Drive/tee/BIIIGBEE-LINESTICKERS/RESULT2/BIIIGBEE 04/engine-verification-20260924-0515`. Configuration: Auto background, inner_edge, clearance 1, 10 px padding, 4 requested/effective workers, no badge removal, no submission package. Existing test_real_set.py uses PathManager and refuses an existing destination. Preflight found 10 on each sheet, without changing thresholds or expected counts.

- Actual outputs: **40 natural cuts + 40 prepared RGBA PNGs, all 370×320**. Natural dimensions range from 402–413 px wide and 340–355 px high. Production technical failures: **0**. Automated visual status: PASS, 0 flagged files; overall status remains **REVIEW_REQUIRED**, human_approved=false.
- All 4 SHA256 source hashes match before/after and on independent verification. Every collected prepared/cut file matches its per-sheet report hash. Independent reconstruction of alpha bounds confirms every natural cut equals the source crop after the documented alpha trims, with no internal recoloring/deletion. Each prepared image is pixel-identical to proportional fitting of its corresponding cut. Rounded fit dimensions preserve aspect ratio within integer rounding; actual alpha L/T/R/B padding is at least **10 px** for every output, recorded per file.
- Current targeted regression: **63 passed, 5 skipped in 41.33 s**. Command: `.venv/Scripts/python.exe -m pytest engine/tests/test_safety_workflow.py engine/tests/test_frame_container.py engine/tests/test_frame_detection.py engine/tests/test_frame_geometry.py engine/tests/test_frame_tuning.py engine/tests/test_canvas.py -q`. Five skips require private fixtures: 4 older frame fixtures plus the opt-in BIIIGBEE 03 fixture. Set 03 was deliberately not enabled for this set-04-only task. No full-suite rerun is claimed; no runtime code changed.
- Visual inspection covered all 40 prepared and all 40 natural images on white/light-green/dark contact sheets, plus the four larger dark/magenta prepared proof sheets. Faces, gestures, lettering and 40 separate cells are present in these views. Larger proofs were displayed with slight viewer downsampling (1950×1400 to 1872×1344), so this is not a claim of exhaustive native-pixel inspection. Additional native-scale source/cut comparisons and enlarged edge strips were inspected for 01/22/28/34, 26/32 and 29.

### Boundary investigation and limitations

29/40 source crops have at least one boundary pixel with alpha >24 (diagnostic flag, not 29 confirmed clipped stickers). Most sampled boundary pixels are semi-transparent gray/dark fringe. Output 29 is the exception with 141 right-edge pixels having alpha >200, RGB range 223–246 / 219–243 / 216–241: its white outline sits very close to the crop. The immediately excluded right column has no alpha >200 pixels, and the source already has a tight straight right boundary, but loss of fine antialiasing/outline cannot be ruled out. Do not label this output clipping-free.

The first discarded right column contains 23 light pixels at alpha 25–32 for 26 and 1 at alpha 25 for 32. These are low-opacity edge samples, not evidence that opaque clothing or text was removed. The investigation retains this evidence instead of increasing the inset to hide gray fringe. No obvious missing main artwork or lettering was observed, but faint fringe, tight borders and potential fine crop clipping remain review items, especially 29. The cyan-spill heuristic does not detect all gray/black frame residue. Connected frame-colored artwork remains a general engine limitation; this run used geometric inner_edge, not connected-color deletion, and does not validate that cleanup mode.

Evidence: run `source_inventory.json`, `effective-preset.json`, `production_report.json`, `.work/processed/*/sheet_report.json`, and `verification-v3/verification.json`, `boundary-diagnostics.json`, `edge-alpha-investigation.json`, PNG proof sheets and boundary comparisons. Local logs/scripts: `output/biiigbee04-review-20260924/`. The evidence helper initially used the wrong per-sheet report filename, then omitted the initial alpha>0 trim when independently reconstructing natural images. Both helper assumptions were corrected after inspecting the implementation; engine code and outputs were unchanged. Empty `verification` and `verification-v2` directories are retained from these failed helper attempts; completed evidence is in `verification-v3`.

No user-facing behavior changed, so manual Markdown and generated HTML were left together unchanged. Kanban and lessons updated. Stop after BIIIGBEE 04; **05–07 remain unstarted**.

## 2026-09-24 — Opt-in alpha haze inspection and cleanup

User subsequently authorized team design and development of transparency repair, superseding the earlier stop for this feature scope only. Design: [ALPHA_HAZE_CLEANUP.md](../architecture/ALPHA_HAZE_CLEANUP.md). Two bounded agents reviewed algorithm and UI; UI work was delegated, then engine/integration/verification/documentation completed locally. One subsequent agent test request failed on usage limits; no independent post-implementation agent audit is claimed. WIP limit 2 maintained across implementation and verification/documentation. No original artwork or previous results were overwritten.

Delivered headless alpha_haze.py and shared engine integration with default-off settings, strict preset migration, per-sheet/frame persistence, preview and sheet report metrics, advisory preflight and native controls. Cleanup applies only in Auto. Four-connected low-alpha exterior selection excludes a guard around higher-alpha pixels and frame-local Protect. Without a sufficient opaque core it does nothing. RGB is unchanged, threshold never increases automatically, and Keep/Remove retain their previous behavior. Other independently enabled cleanup passes keep their existing semantics.

### Tests and reproducible evidence

- Focused new tests: **19 passed in 11.49 s**, covering native controls/report, exterior/guard selection, protected and enclosed regions, diagonal-only negative, RGB/no-core/opaque/transparent no-ops, nonmutation, idempotence, invalid settings, preset migration, scope/project roundtrip, aligned Protect, preview/export pair equality and 1-worker/2-worker hash parity. Existing default-alpha-preservation and workflow regressions also passed in the full suite.
- Full suite: **202 passed, 5 skipped in 114.30 s**. Command: `.venv/Scripts/python.exe -m pytest engine/tests -q`. Log: `output/alpha-haze-full-tests-20260924.txt`. Skips are the opt-in BIIIGBEE 03 fixture and four older private fixtures; no unsupported full-private-fixture pass claimed.
- Generic evidence tool: `engine/tools/verify_alpha_haze.py`, explicit --source/--expected pairs and a new --destination. No developer-machine input paths embedded in runtime or tool. Outputs: `output/alpha-haze-real-verification-20260924`, with effective preset, per-source project and sheet reports, source-coordinate before/after PNGs, removal masks, proofs and verification.json.
- Attached 1639×960 sheet: expected/detected **6**. Removed **57,380** source pixels at threshold 48/guard 2; **22,506** low-alpha pixels remain after this pass. Current BIIIGBEE 05 named file: expected/detected **10**; removed **45,758**, remaining low alpha **29,889**. Both produced all 16 natural/prepared pairs. Prepared images are RGBA 370×320 with at least 10 px actual alpha padding; per-file technical failures **0**. Above-threshold source RGBA is exactly unchanged in aligned processing; all mask-selected alpha becomes zero; every preview matches its exported natural and prepared image.
- Before/after hashes match for both actual input files during this run. Visual QA reports REVIEW_REQUIRED because 6 and 10 individually are not allowed submission-pack counts; per-file visual flags are 0. Expected source counts stayed 6/10; no package was requested, no thresholds/counts were weakened to obtain approval.
- Inspected all before/after prepared and after natural proof sheets on dark/magenta backgrounds, source-coordinate detail/mask for current 05 frame 1, and native settings/preview/source-comparison captures under `ui/`. No obvious missing text, faces, props or white die-cut body was observed. Fine fringe remains, including guard-adjacent pixels; this is not pixel-perfect commercial artwork approval.

### Source-version change is material

Earlier inspection of the same 05 path reported 2132×738, SHA256 `87401b04c3d007ae190efacf2414fa19866d4445d1baf19d2ebc202a1929a47c` and only 5 alpha-zero pixels. At this feature run it was **2109×746**, SHA256 `3651d1c0faad24dc6eb78a6158b216367bf3fd234017b321d173c0c00cd44701` with **372,533** alpha-zero pixels. No task operation wrote to that source. The input was changed outside this work between inspections; current before/after hashes agree. Consequently these results do not establish cleanup success on the original heavily hazy bytes. Preliminary agent candidate estimates for the old input must not be substituted for this run's measured counts.

### Limits and release status

Default-off avoids changing existing artwork automatically. Detached translucent decoration can be selected as possible haze and needs Protect/manual review. The guard intentionally retains some fringe; closed pockets and alpha above the chosen ceiling can remain. A no-candidate result is not proof of a clean background. Geometry clipping and artwork connected to frame-colored strokes are separate unresolved concerns. Metrics describe the haze pass before later processing, trimming and canvas resampling, not a final cleanliness score.

Thai manual Markdown/HTML synchronized using the verified existing generator convention. UI remains native with ASCII numeric controls. No release version bump or 0.3.1 ZIP rebuild. This was a feature test using the attached image and one specified current 05 file, not a full BIIIGBEE 05 run; remaining 05 files and sets 06–07 were not processed.


## Real sets 05–07 — 2026-09-25

Evidence: `output/sets-05-07-20260924-233538`. Observed 12 source sheets, 2 rows × 5 columns each: expected 40 per set, 120 total. Each run detected 10 per sheet, produced 40 natural cuts and 40 prepared 370×320 PNGs. No technical failures. Auto/inner_edge, opt-in alpha ceiling 48, guard 2, padding 10, 4 workers; expected counts and safety thresholds unchanged. Independent verification checked source hashes, all output hashes, exact source/cleanup/trim parity, unchanged RGB and above-threshold pixels, proportional paired fit, and minimum alpha-bounds padding 10.

| Set | Natural/prepared pairs | Removed haze pixels | Remaining low alpha pixels | Automated visual QA |
|---|---:|---:|---:|---|
| 05 | 40 | 203312 | 115873 | REVIEW_REQUIRED: 23.png strong spill 89 |
| 06 | 40 | 592704 | 130858 | PASS |
| 07 | 40 | 596623 | 122359 | PASS |

All 120 natural and 120 prepared images reviewed in white/green/dark contact sheets. Source overviews also reviewed. Detailed 05/23 inspection maps all 89 flagged pixels to x=358–359, y=199–302 on authentic blue shirt at right crop edge; source already extends to frame. Evidence: `run-05/verification/flag-23.png` and `flag-23-source.png`. Retain warning, do not delete shirt or weaken QA. Technical processing accepted with source-artwork limitations, not blanket artwork approval. 05 sheet 3 includes source-touching edges (21,23,25,27,28); potential crop clipping and missing original detail remain. Guarded fringe/enclosed haze/connected frame-colored artwork may require manual repair. Source parity does not prove semantic cleanliness.

Full workspace regression: **205 passed, 5 skipped in 107.61s**, `full-tests.log`. Skips remain explicit; optional BIIIGBEE03 fixture tests require MT_BIIIGBEE03_FIXTURES. New packaging tests verify allowlist/checksums and refusal to overwrite ZIP or checksum.

Delivery and release completed: all 12 source files and 773 pre-existing output files verified unchanged (`preservation.json`). New matching RESULT2 subfolders: `BIIIGBEE 05/verified-alpha-haze-20260924-233538`, likewise 06 and 07. Copies verified against local files: 188/186/186 respectively (`delivery-manifest.json`).

ZIP: `output/releases/rebuild-20260925-sets05-07/MT-Line-Sticker-Studio-0.3.1-Windows-Setup.zip`, 197238 bytes, 94 archive entries including manifest, SHA256 `03646d33b044af459eb01a220bf8119d5599dc6b4c025d3a98a60df7d1ad82b1`. All 93 manifest files verified. New directory preserves previous ZIP. Markdown and generated HTML synchronized. Extracted under a Thai/spaced path; import log confirms code from extracted ZIP. Extracted suite **204 passed, 6 skipped in 104.89s** (one additional skip: private user sample intentionally excluded from package, test_studio.py). Desktop smoke test passed including manual lookup. Used existing interpreter/dependencies, not a fresh-machine installation. Initial evidence-script path print hit console cp1252 encoding after successful extraction/checksums; subsequent test commands use UTF-8.


## Pen selection — 2026-09-25

Headless adaptive cubic Bezier flattening integrated with existing selection modes and history; native Pen click/drag/Enter/Escape/Backspace. 14 focused pen/repair tests passed; full regression **211 passed, 5 skipped in 121.13s**, `output/pen-selection-full-tests-20260925.log`. Tests include curved area vs polygon, pixel preservation, scoped erase/undo, invalid-path atomicity and native input at zoom 1.21/3.01.

Native Windows screenshot `output/pen-selection-native-20260925.png` inspected with real 06/01 artwork: curve/handles, controls and feedback visible. Illustration path is a UI proof, not a production-approved cut. Offscreen capture has missing font glyphs; native capture is readable. No original artwork changed. Manual Markdown/HTML updated. No ZIP rebuild: release 0.3.1 rebuild from earlier remains without Pen. Initial scope excludes persistent/editable vector paths, dragging old anchors and asymmetric handles. Invert selection protects enclosed artwork during outside edits; separate source-sheet Protect guidance is not changed.


## Pen Polygon/editing — 2026-09-25

Explicit Polygon/Bezier new-anchor modes, translate anchors with handles, independent handle drag, Alt-click corner conversion, selected-point Delete, Backspace, draft Undo/Redo, Pan preservation and commit/cancel controls. Unfinished paths block saving. Native screenshot `output/pen-polygon-native-20260925.png` inspected: readable controls, straight polygon, selected anchor highlight; uses existing real artwork without saving modifications.

Full tests **213 passed, 5 skipped in 103.37s**, `output/pen-editing-full-tests-20260925.log`. Final small fix cancels old Lasso/Polygon draft when entering Pen while preserving Pen↔Pan; focused tests rerun **16 passed in 3.15s**. Native gesture tests at 1.21 and 3.01 zoom cover polygon drag staying straight, point movement, independent handles, corner conversion, history, delete, pan and commit. Local 370×320 4-anchor polygon benchmark: 100 headless selections including history in 0.236s, mean 2.36ms; not an interactive or worst-case guarantee (`output/pen-editing-performance-20260925.json`).

Manual MD/HTML updated. No ZIP rebuild. Vector persistence, insertion on existing segments and automatic contour tracing remain outside this iteration; committed paths become raster selections. Proposed workflow extensions in STUDIO_TOOL_ROADMAP.md are not implemented or approved development tasks.


## Crop-risk overlay and persistent Path/Mask — 2026-09-25

Implemented read-only alpha>200 crop-edge diagnostic in source coordinates, with unique edge-pixel counts, immediate outside continuation and source-boundary sides. Preflight and single preview expose toggleable magenta segments; reports persist in sheet/single-sticker output. RGB status is indeterminate; frame ink can trigger, translucent detail can be missed. No detection count, crop setting or pixel changed by diagnostic.

Persistent editor state stores latest editable Pen path, raster selection, active-empty state, feather and existing alpha/original images. New revision metadata binds state JSON and all PNGs by hashes and dimensions. State-only save creates a new revision; UI can reopen/Edit saved path, save unfinished draft, and warns before discarding state. Existing project manual-edit history and paired cut regeneration are preserved. Legacy revisions still open; replay on a changed/reprocessed source is not attempted. One latest path per revision, not multiple named paths or persisted undo history.

Full regression: **225 passed, 5 skipped in 105.04s**, `output/crop-edit-state-full-tests-20260925.log`. Later additional project/overlay tests and a reserved-filename guard verified with **18 focused tests passed in 5.46s** (crop-risk/edit-state/mask-editor); these are separate runs, not summed. UI gesture-test teardown now accepts dialogs because unsaved selection has its own discard prompt; a dedicated test verifies Cancel retains the dialog. Initial hash-mutation tests accidentally wrote identical zero pixels; corrected to actual mutations. Overlay fixture was made contiguous to match the production cvtColor array contract.

Actual-source read-only evidence: `output/crop-edit-state-20260925-224813/summary.json`, `real-crop-risk.json`, `crop-risk-preview.png`, `path-reopened.png`. All 12 original 05–07 source hashes match the previous run; 120 existing crop rectangles inspected, 33 warning frames. No new full-set export or overwrite of prior results. 05/23: 178 opaque edge pixels, 177 with immediate outside continuation, source segment x=1269 y=177–354. Native screenshot shows right-shirt source edge; warning is not proof that those pixels should be removed.

Real 06/01 copied into the new evidence directory; state-only path/mask save and reopen preserved RGBA exactly, original production output hash unchanged. Native controls, saved path and feather inspected. Example polygon is a UI proof, not an approved production mask. MD/HTML manuals synchronized. ZIP 0.3.1 rebuild from earlier was not rebuilt and contains none of these newer Pen/state/risk changes.


## Pen handles / marching ants — completed 2026-09-26

Added Independent/Aligned/Mirrored handle drag geometry, Alt-drag independent override, Alt-click handle collapse of one side, Alt-click anchor corner conversion and Alt-drag anchor symmetric handles. Per-gesture control differs from Photoshop per-anchor smooth/corner state; no full Photoshop parity claimed. Reference: https://helpx.adobe.com/photoshop/using/editing-paths.html.

Selection outline now renders as cosmetic white/black animated dashes in foreground rather than modifying pixmap pixels. Exact pixel-cell edges include holes and isolated pixels; cache invalidates on mask change. Timer stops when hidden, empty, disabled or result-preview hides selection. Binary mask boundary is not the feather 50-percent contour. Native screenshots at phases 0 and 4 inspected: `output/pen-ants-20260925-230340/phase-0.png` and `phase-4.png`. Illustrative paths were not saved over artwork. Manual MD/HTML synchronized; existing ZIP unchanged.

Focused new tests: 6 passed (handle modes, Alt gestures, holes/single pixels, animation lifecycle and unchanged image data). Full suite: **235 passed, 4 skipped in 112.46s**, `output/pen-ants-full-tests-20260925.log`. Enabled MT_BIIIGBEE03_FIXTURES only in test command environment; its real four-sheet detection test passed. No batch output regenerated.

Explanation of earlier 225/5: `pytest -rs` confirmed one skip in test_frame_container.py:69 because MT_BIIIGBEE03_FIXTURES was unset, plus four parameterized skips in test_frame_detection.py:71 because MT_STICKER_FRAME_FIXTURES was unset. Those five were not executed in that earlier run, not failures or passes. Current four skips still require the older private colored-sheet fixture directory with 1.png–4.png; no substitute dataset or relaxed assertions used.


## BIIIGBEE 11 faint-line investigation — 2026-09-26

Reprocessed all 4 source sheets in SOURCE/BIIIGBEE 11/ok: 10 per sheet, 40 natural cuts and 40 proportional 370×320 PNGs. Minimum transparent padding 10 px. Existing opt-in alpha haze cleanup enabled in Auto mode, threshold 48, guard 2; no engine algorithm changes or safety relaxation.

Evidence: output/b11-fringe-20260926-093944 (run.log, verify.log, alpha-tests.log, preservation.json, haze-on-off.png, 08-warning.png). Actual results: RESULT2/BIIIGBEE 11/verified-haze-20260926-093944, with effective-preset.json and verification/verification.json.

Four source hashes unchanged; all 177 previously existing output files unchanged, including manual revisions. New run is from original sheets and does not replay prior manual edits. Independent verifier confirmed 40 pairs, exact natural crop/cleanup processing, proportional canvas fit and padding. Focused alpha haze/UI regression: 19 passed. This is not a new full-suite result.

Prior reports had haze removed_pixels=0. Example sheet 1/frame 10 contains a dark source row with alpha 1–11. Guarded cleanup reduced its nonzero pixels from 382 to 11, retaining small segments near protected artwork. Total removed 192364 low-alpha pixels; remaining low-alpha 189183 includes legitimate antialiasing and is not a dirt count. Inspected natural/prepared contact sheets for all 40 on white/green/dark backgrounds.

Status: TECHNICAL_VERIFIED_VISUAL_REVIEW_REQUIRED. Automated visual QA retains one warning, 08.png, 26 strong cyan edge pixels. Annotated inspection localizes these to book edges and the lower boundary; do not erase automatically to force PASS. Source artwork is tight to/cut at some crop boundaries. Short fringe near art, enclosed haze, connected frame-colored artwork and existing source clipping are not solved by this pass. No assertion of 100% visual cleanliness; no release ZIP rebuild.


## B08-ROOT completed — 2026-09-26
Processed only 4 direct files of SOURCE/BIIIGBEE 08, 10 stickers each. Explicit --no-recursive added to test_real_set.py, used for both preflight and production. Synthetic scanner check excluded child/nested.png. No other set processed. Result: RESULT2/BIIIGBEE 08/root-only-20260926-01; 40 natural cuts, 40 proportional 370x320 PNGs, minimum padding 10 px; all 4 source hashes unchanged, technical failures 0, automated visual issues 0. Enabled guarded haze threshold 48/guard 2; removed 210969 pixels. Remaining low-alpha pixels are not a dirt metric.
Independent verification passed after production completed. First verification was started prematurely and failed on missing sha256_after; retained log and empty verification-early-incomplete, then successfully verified completed inventory. Logs: output/b08-root-review/run.log and verify-complete.log. Inspected all 40 prepared images on white/green/dark per-sheet contact proofs; no obvious frame remnants at proof scale. Tight source crop warnings remain: source clipping/near-art fringe cannot be ruled out or recovered by haze cleanup. Do not claim pixel-perfect visual cleanliness.
User approval gate: STOP after 08; 09–11 await explicit approval. No ZIP rebuilt.


## B09-ROOT completed — 2026-09-26
User approved 08 and authorized 09 only. Processed 4 direct source PNGs, visually counted and detected 10 each; no child folders. New run: RESULT2/BIIIGBEE 09/root-only-20260926-01. Engine produced 40 natural cuts and 40 proportional 370x320 images, minimum transparent padding 10 px. Four source hashes unchanged. Independent source/cut/canvas verification passed; automated visual QA PASS with 0 issues (human approval remains required). Guarded haze threshold 48/guard 2 removed 295016 pixels; remaining low-alpha 109269 is not a dirt count.
Inspected all 40 prepared outputs using four per-sheet white/green/dark proofs. No obvious frame residue at proof scale. Source scenery intentionally remains in some stickers; tight-crop warnings and possible near-art fringe remain limitations, no guarantee of pixel-perfect cleanliness or recovery of source clipping. Evidence output/b09-root-review/run.log and verify.log; run verification/ contains pixel audit and proofs. No engine changes or ZIP rebuild. STOP before 10 pending user approval.


## B10-ROOT completed — 2026-09-26
User approved 09 and authorized 10 only. Processed 4 direct source PNGs, visually counted/detected 10 each; no child directories. New run RESULT2/BIIIGBEE 10/root-only-20260926-01: 40 natural cuts and 40 proportional 370x320 images, minimum transparent padding 10 px. Four source hashes unchanged, technical failures 0. Independent source/cut/canvas verification passed. Guarded haze threshold 48/guard 2 removed 205765 pixels; remaining low-alpha 115196 is not a dirt count.
Inspected all 40 prepared outputs on white/green/dark per-sheet proofs. Automated visual QA retains REVIEW_REQUIRED for 30.png: 55 strong cyan edge pixels. Annotated inspection localizes these to blue gift box at lower left, bounds x19–53/y270–309 in prepared image; retained artwork and warning, did not erase by color or relax threshold. Evidence output/b10-root-review/30-warning.png. No obvious remaining frame at proof scale; some source artwork has flat/tight boundaries, so source clipping and near-art fringe remain limitations. No guarantee of pixel-perfect cleanliness.
Logs output/b10-root-review/run.log and verify.log; pixel audit and proofs in run verification/. No engine changes or ZIP rebuild. STOP before 11 pending user approval.


## B11-ROOT completed — 2026-09-26
User approved 10 and authorized 11. Processed only 4 direct source PNGs; excluded ok and nok subfolders. Visually counted/detected 10 per sheet. Destination RESULT2/BIIIGBEE 11 did not exist at initial inspection; prior historical runs were not assumed present. Created root-only-20260926-01 without overwriting results.
Produced 40 natural cuts and 40 proportional 370x320 PNGs, minimum transparent padding 10 px. All four source hashes unchanged. Independent source/cut/canvas audit passed; technical failures 0. Guarded haze threshold 48/guard 2 removed 192364 pixels, remaining low-alpha 189183 is not a dirt count.
Inspected all 40 prepared outputs on white/green/dark per-sheet proofs. Automated visual QA retains one warning: 08.png, 26 strong cyan edge pixels. Annotated inspection localizes these to book edges and lower boundary (x13–255/y278–308), preserved as artwork rather than erased to force a pass. Evidence output/b11-root-review/08-warning.png. Near-art fringe, enclosed haze, source clipping and tight boundaries remain limitations; no assertion of 100% visual cleanliness. Logs output/b11-root-review/run.log and verify.log; independent audit and contact proofs in verification/.
No engine changes or ZIP rebuild. All authorized root-only runs 08–11 now produced; 08–10 approved by user, 11 delivered awaiting review. Stop, no additional set processing.


## Edge localization and measured performance — 2026-09-26
Design: docs/architecture/EDGE_REVIEW_PERFORMANCE.md. Added headless edge_review masks/report with exact existing cyan/alpha thresholds; vectorized the 5x5 transparency-neighborhood lookup without changing decisions. QA JSON now records exclusive pixel bounds and artwork caveat. Native comparison preview has optional magenta candidate overlay and Focus suspect edges; hides/disables it when showing previous result. Image pixels are never edited by the overlay. Use existing Edit image tools for selective repair. This identifies cyan-edge candidates, not all possible haze or clipping.
Validation: 237 passed, 4 skipped (private MT_STICKER_FRAME_FIXTURES not configured); available BIIIGBEE03 fixture enabled. Log output/edge-performance-full-tests.log. Random/boundary masks match independent scalar reference; native toggle/focus/blink preserves image pixels. All 40 actual B11 candidate masks match reference; all 80 natural/prepared PNGs byte-identical to prior root-only run. Independent real-output audit confirms 40 pairs, 370x320, minimum padding 10, source hashes unchanged. Native UI screenshot inspected: output/edge-performance-20260926-01/edge-review-ui.png. Existing warning on B11 08 remains, no threshold relaxation.
Benchmark: explicit root-only B11, 4 workers, new local F: output, optional psutil dependency. Wall 17.025942 s including preflight/IO/QA; sampled process-tree CPU 31.890625 s (~187.3% of one core), peak summed RSS 460111872 bytes (~438.8 MiB), requested sampling interval 0.1 s. CPU can miss short-lived workers/final intervals; summed RSS can double-count shared pages; sampling interval includes collection overhead. One run and different output drive cannot establish whole-pipeline speedup over prior G: runs. Event timestamps in benchmark.json; visual QA stage about 2.77 s. Independent scalar kernel sample 0.21681 s vs vectorized mean 0.002489 s (100 repeats), kernel-only measurement, not end-to-end speedup.
Evidence: output/edge-performance-20260926-01/{benchmark.json,benchmark.log,edge-parity-benchmark.json,output-parity.json,verification/}; output/edge-performance-verification.log. CLI engine/tools/benchmark_real_set.py requires a new destination, excludes child folders, retains run failure code and logs. No original/prior output overwritten. No release ZIP rebuilt.


## Installer ZIP rebuild 2026-09-26
User-authorized release: output/releases/rebuild-20260926-edge-review/MT-Line-Sticker-Studio-0.3.1-Windows-Setup.zip. 109 files, 227940 bytes. SHA256 b0e9f06b0835b24419cb8422364da98a08aa9999d8c155640c3eb2a9813f7291. Latest Pen/edge review and benchmark tools included; private artwork excluded. Packaging regression 3 passed. Archive integrity and per-file workspace hashes verified. Fresh extracted Install.bat -NoPause succeeded, pip check passed and desktop smoke passed; Start.bat -SmokeTest -NoPause tested separately. Logs beside ZIP. Online source installer requiring Python Install Manager; not offline EXE. Earlier ZIPs preserved.


## CHAICHAT NO.1 — 2026-10-22
Processed five direct RGBA sheets (1911x823), visually counted and detected 8 each, total 40. Original inner-edge run stopped on ambiguous measurements; retained run-20261022-01. Fixed inset 8 trial retained visible frame lines on sheets 2–4; rejected visually despite technical pass. Source pixel profiles showed 9–10 px frame thickness. Final run-20261022-03-fixed11 uses explicit supported Fixed inset 11, Auto, guarded haze threshold48/guard2, fit margin10. No safety checks or expected counts weakened, no engine changes.
Final independent audit: 40 natural/prepared pairs, proportional 370x320, minimum transparent padding10, source hashes unchanged. Local verifier explicitly asserts fixed11 and crop=(frame x+11,y+11,w-22,h-22), exact source cleanup/trim and canvas fit. All 40 prepared images reviewed on white/green/dark. Obvious rectangular traces from fixed8 no longer visible at contact-proof scale. Source art touches/crosses borders: hats, umbrella, arms and lower body can be clipped by frame cropping; this run does not recover outside-frame artwork. Residual near-art fringe possible; not certified pixel-perfect. Review especially 25,27,28,29. Prior trials and originals preserved.
Evidence: output/chaichat-review-20261022/run-fixed11.log, verify-fixed11.log, verify_fixed11.py; final run verification/ proofs and JSON. No ZIP rebuild.


## Team advenger increment — 2026-10-22
Delivered: public pipeline refuses existing published artifacts before writes, across output modes, and never deletes old final output folders. Unpublished work/preflight remains supported. Preview linked Fit survives resize/unlink; manual zoom stays manual. Cyan-only diagnostic wording, wrapped summary and 1024px layout clarify that zero candidates does not establish cleanliness. Official verifier supports fixed inset (including independent sides formula), new --evidence-dir without overwriting, and refuses python -O to avoid disabled assertions.
Team evidence: QA/release and UX agents completed independent code/test work; engine agent unavailable due usage limit; root inspected implementation and handled verifier. QA agent read-only review confirmed geometry and identified -O risk, now guarded. User's explicit development request authorized repository edits.
Gates: design PASS (docs/architecture/TEAM_ADVENGER_20261022.md); full regression PASS 257 passed/4 skipped in 82.93s; fixture coverage BLOCKED for four MT_STICKER_FRAME_FIXTURES cases only, available BIIIGBEE03 enabled. Native UI PASS screenshot output/advenger-20261022-preview.png. Real run PASS: 5 sheets x8, 40 natural/prepared pairs, 370x320 minpadding10, source hashes unchanged; final 80 PNGs byte-identical to delivered CHAICHAT output. Logs output/advenger-20261022-full.log, run.log and verify.log; new output/advenger-20261022-run. -O guard PASS, fails before output creation. CI NOT RUN. Release rebuild NOT RUN; September ZIP does not contain this increment.
Audit of existing CHAICHAT folder correctly FAILED strict count: 43 prepared PNGs now include main.png, tab.png and another sprite PNG; originals untouched. Fresh isolated rerun was verified instead; no thresholds/counts weakened. Partial published runs require new folder; no whole-run transaction. Frame clipping/fringe limitations unchanged and user accepted prior crop limitations.

## CHAICHAT LOVE LOVE NO.1 — missing frame reproduction, 2026-10-22
Tested only `ChatGPT Image Oct 22, 2026, 11_27_44 AM-2.png` from the user-named source folder. The sheet is RGBA 1911×823, visually an intended 4×2 layout (8 cells). SHA256 before and after: `6eae0ee76cceb9cc19fa1a298b8dbd146bfea4f1de112dd44d114ef7ed6c8557` (unchanged).

The normal expected-count-8 preflight detected 7 and correctly stopped before publishing a complete set. A separate explicitly incomplete diagnostic run, with no expected count asserted, produced 7 natural cuts and 7 prepared 370×320 PNGs. All seven prepared outputs were inspected on white, light-green and dark backgrounds; individual detected stickers look clean at proof scale. This does not make the sheet pass: the eighth sticker, at top row/column 2, is missing. Its frame bounds are geometrically consistent with neighboring peers (approximately x=485,y=4,w=465,h=403), but the dark contour is fragmented where artwork meets the lower rule; contour extraction yields fragments `(485,4,465,283)` and `(485,284,465,122)`, while the bottom cell remains a separate frame. Existing projection recovery does not infer the complete grid on this sheet. Do not lower expected count or accept these seven as a complete set.

Independent output checks in `output/love-love-frame-investigation-20261022/seven-detected-diagnostic/quality-audit.json`: 7 natural/prepared pairs; natural cuts preserve their detected crop proportions; every prepared PNG is 370×320 with at least 10 px transparent padding; automated QA says REVIEW_REQUIRED because the sticker count is 7, with 0 individual sticker failures. Crop-risk and alpha-haze review flags exist for detected stickers; these are evidence flags, not proof of clipping or dirt. Source hash unchanged. The seven images are suitable only as individual diagnostic crops pending completion and boundary review, not as a deliverable set.

Evidence: `preflight.json`, `engine-run-expected-8.log`, `source-inventory.txt`, `missing-frame-region.png`, `seven-detected-run.log`, `seven-detected-diagnostic/{quality-audit.json,visual_qa_report.json,natural-contact.png,prepared-contact.png}`, and `.work/processed/.../sheet_report.json`. The folder-wide inventory reports counts 8,7,8,8,8; only the named second sheet is blocked. No engine code was changed. Recovery needs a design that corroborates a partially interrupted rule from neighboring grid peers and sufficient side geometry without inventing arbitrary rectangles; it must add negative fixtures and be rechecked on actual artwork before any complete-set claim.

## Interrupted frame-border recovery — 2026-10-23
Implemented peer-supported lattice-hole recovery in the frame engine. It uses only detected peer geometry plus >=70% dark support on each candidate side, requires a regular grid, at least three orthogonal neighbors, no overlap and no more than 12.5% missing cells. It does not use expected sticker count or sample-specific coordinates. Design: `docs/architecture/FRAME_GAP_RECOVERY.md`.

Real target regression: the LOVE LOVE NO.1 sheet previously detected as 7 now detects 8. A fresh isolated production run yielded 8 natural cuts and 8 proportional 370×320 PNGs, all source-to-cut trim and paired canvas-fit checks exact, minimum transparent padding 10 px, zero technical failures, and unchanged source SHA256 `6eae0ee76cceb9cc19fa1a298b8dbd146bfea4f1de112dd44d114ef7ed6c8557`. Inspected natural/prepared outputs on white, light-green and dark proof backgrounds; no obvious rectangular frame remnants at contact-sheet scale. Automated result remains `TECHNICAL_VERIFIED_VISUAL_REVIEW_REQUIRED`: all eight have tight-crop edge evidence and the haze heuristic removed 62007 low-alpha candidates while 25028 low-alpha pixels remain. These warnings do not prove clipping or dirt, and do require human review; the tool cannot restore artwork that was already clipped in the source.

Regression command: `.venv\\Scripts\\python.exe -m pytest engine/tests -q` — the initial suite passed 263 tests with 6 skips before the final size-variation guard; final rerun details follow below. Target frame tests with the real fixture configured: 23 passed, 5 private-fixture skips. First production evidence (retained): `output/love-love-frame-investigation-20261022/recovered-eight-20261023-01/`; the final hardened-code run and audit are recorded below. No original/prior result was overwritten; no release ZIP rebuilt.

Final hardened-code retest (2026-10-23): after adding the global frame-size variation guard, full suite again passed 263/6 skipped; captured output is `output/love-love-frame-investigation-20261022/full-tests-20261023.log`. Final isolated production is `recovered-eight-20261023-02/` with audit in `recovered-eight-20261023-02-verification/`; both natural and prepared sets contain 8 PNGs and are byte-identical to reviewed run `-01`. Final detector regression also asserts the restored target frame `(485, 6, 464, 401)`. This confirms deterministic outputs after the final code change.

Preflight recovery transparency: the inferred rectangle is explicitly identified in `sheet_report.json` (`inferred_frame_rects` and per-sticker `frame_inferred`) and preflight warns the user. The UI outlines the recovered frame in purple dashes with a legend. UI regression verifies the warning and outline. The user should inspect inferred geometry before processing and continue to review crop-risk/haze warnings.

Final UX/report verification after inference labeling (2026-10-23): `engine/tests/test_frame_gap_recovery.py` plus the preflight UI regression ran with the real sheet configured: 9 passed. Full suite after all Engine, preflight, and UI changes: 264 passed, 6 skipped in 49.33s (`output/love-love-frame-investigation-20261022/full-tests-final-20261023.log`). Final run `recovered-eight-20261023-03/` has 8 natural cuts and 8 prepared PNGs; report marks only frame 2 as inferred and records `[485,6,464,401]`. Independent verification is technical PASS with human visual review required; images are byte-identical to the reviewed earlier run. Source SHA remains unchanged. Preflight displays the warning and purple dashed outline for that frame. No release ZIP rebuilt.

Batch-path safety follow-up (2026-10-23): role-based review identified that batch processing could drop inferred-frame warnings. `_run_sheet` now carries inferred frame numbers and warnings into the run manifest/outcome; `BatchProject` persists them across save/load; progress and sheet details expose the review notice. Real-sheet batch integration verifies frame 2, warning delivery, and project roundtrip. After this fix, full suite: 264 passed/6 skipped in 50.05s (`full-tests-final-20261023-02.log`); target + UI + batch focused suite with the real fixture configured: 14 passed. The single-sheet production outputs remain unchanged and verified in `recovered-eight-20261023-03/`; the batch test used a separate temporary output folder.

## Batch review status controls — 2026-10-23

Replaced the per-sticker status dropdown with three visible exclusive native radio choices: Unreviewed, Needs fix, and Approved. Unreviewed is the initial/default choice and can be selected to clear a prior review. Status changes retain the existing project API and export approval gate; the result card is no longer rebuilt after each click, preserving proof-background overrides and review position. Choices and group have accessible names/tooltips.

Verification: `.venv\\Scripts\\python.exe -m pytest engine/tests/test_batch_review_ui.py engine/tests/test_review_export.py engine/tests/test_batch_project.py -q` — 7 passed. Full suite `.venv\\Scripts\\python.exe -m pytest engine/tests -q` — 265 passed, 6 skipped in 53.97s. The first focused run exposed that Qt radio groups have no checked initial state automatically; set Unreviewed explicitly and reran successfully. No visual approval or image-engine behavior changed.

## เข้น้อยกลับบ้านครั้งแรก — real-source test — 2026-10-25

Tested only direct source files `1.png` and `2.png` (no child files), copied to an isolated workspace staging folder with SHA256 parity before running. Sources are RGBA: 1.png 1919×820, SHA256 `dc539900e3906400849da83506055563f7e71ed23a5e65d7aa3372fb527f5f2c`; 2.png 1911×823, SHA256 `4b261e63f4bab8d8f8566f8afa4bafb03dd06f1be674625f5b69ea9d991e731f`. User-visible layout is 4×2 (8 cells) per sheet.

Command: `.venv\\Scripts\\python.exe engine/tools/test_real_set.py <isolated-two-file-stage> G:/My Drive/tee/MT-LINESTICKERS/results/เข้น้อยกลับบ้านครั้งแรก/run-engine-20261025-01 --expected-per-sheet 8 --no-recursive`. Default method was `inner_edge`, background `auto`, haze cleanup disabled. Preflight detected 6 on `1.png` and 7 on `2.png`; expected-count guard blocked the production run, producing **no natural cuts and no prepared 370×320 outputs**. Existing result folders were inspected and preserved; new failed-run evidence folder contains only inventory/project/preset metadata. Original-source hashes were checked after the run and remain unchanged.

Visual overlays show detections for cells 1–6 on `1.png` (bottom row, columns 3–4 missed) and 7 cells on `2.png` (top row, column 2 missed). The active gap-recovery path requires dark side support and limits holes to 12.5%; this sheet uses pale green frame lines, and the first sheet has two missing candidates, so the present safety evidence does not allow automatic recovery. Preflight also reports possible alpha haze on detected crops and a 609-pixel opaque crop-edge signal on `1.png` sticker 5; these are advisory and no image was changed. Do not claim visual cleanliness without successful cuts and output inspection.

Evidence: `output/khen-noi-first-home-20261025-01/run.log`, `preflight-1-detected.png`, `preflight-2-detected.png`, and G: run inventory. Current Engine is **not yet able to process these two sheets as complete 8-sticker sheets**. Track color-aware, evidence-bounded gap recovery as `KNOI-COLOR-GAP`; do not reduce expected count or weaken safety rules to force outputs.


## เข้น้อยกลับบ้านครั้งแรก — bounded chromatic recovery follow-up — 2026-10-25

The original issue on `1.png` was reproduced at 6/8; `2.png` detected 7/8. A separate conservative chromatic-rule recovery path was implemented in `engine/src/line_sticker_pipeline/frame_detection.py`, preserving the dark-ink recovery thresholds. It requires a regular grid with at least six direct peer frames, matching hue evidence across at least 80% (minimum five) of peers, >=70% support on all four sides of each candidate, a direct orthogonal peer, and limits inference to two cells and 25% of the grid. Recovered frames remain explicitly marked inferred. Synthetic negative tests and optional real-source tests were added in `engine/tests/test_frame_gap_recovery.py`.

Real-source result: `1.png` now detects all 8 cells; two lower-right cells are inferred from same-hue green frame support. With the Engine's supported `fixed_inset=4` fallback (inner-edge measurement was uncertain on the inferred frame), run `G:/My Drive/tee/MT-LINESTICKERS/results/เข้น้อยกลับบ้านครั้งแรก/run-engine-20261025-03-1-fixed4/` produced 8 natural cuts and 8 prepared PNGs at 370×320. Independent evidence is in `output/khen-noi-first-home-20261025-01/verification-1-fixed4/verification.json`: 8 output pairs, exact source-trim and prepared-fit correspondence, exact output dimensions, minimum 10 px padding, and source integrity unchanged. Source hashes remain `dc539900e3906400849da83506055563f7e71ed23a5e65d7aa3372fb527f5f2c` (`1.png`) and `4b261e63f4bab8d8f8566f8afa4bafb03dd06f1be674625f5b69ea9d991e731f` (`2.png`).

White, light-green and dark QA contact sheets were visually inspected: all eight stickers are present; no obvious green rectangular sheet frame remains in the cuts. This is not a pixel-perfect cleanliness approval. The independent check retains tight-crop flags for `01`, `02`, `05`, `07`, and `08`; possible low-alpha haze remains (249,004 low-alpha pixels across outputs; no haze pixels removed); sticker 05 has 183 high-alpha crop-edge pixels, and sticker 04 has 39 strong cyan-like edge candidates which may be artwork. These signals need human review; automatic cleanup was not applied. Connected frame-colored artwork can still resemble a grid rule, and crop-boundary artwork may be clipped by fixed inset.

`2.png` was rerun with expected count 8 and remains at 7/8. Its missing top-row cell lacks reliable support on all four sides (notably bottom-side evidence is weak), so preflight blocks production and no cuts were created. Do not lower the expected count or force inference; seek a corrected source or user-guided frame adjustment.

Full regression after the change: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **271 passed, 6 skipped in 69.10s**; log: `output/khen-noi-first-home-20261025-01/full-tests-color-recovery.log`. No release ZIP was rebuilt.


## Unframed flat-background sheets — 2026-11-08

Implemented deterministic no-grid analysis in `engine/src/line_sticker_pipeline/unframed_detection.py`. The analyzer estimates a flat border color, removes near-background pixels connected to the sheet edge, keeps enclosed foreground (including white die-cut outlines), orders connected regions by rows, and rejects nonuniform backgrounds. Integrated `analysis_mode` into Engine config, old preset migration (defaults to grid), CLI (`--analysis-mode`), desktop selector, preflight, and actual crop alpha masks. Grid mode remains the default. No AI/network call is used.

Real fixture: `Thai Grandmother Weekly Greeting Stickers.png` (1910×823 RGB) analyzed as 8 nonoverlapping regions, then generated 8 natural cuts and 8 PNGs at 370×320. Independent verification: source unchanged; 0 technical failures; automated visual QA PASS. Contact sheets on white, light green, and dark backgrounds were visually inspected. Overall QA remains `REVIEW_REQUIRED` because human approval is required; do not treat automated pass as final artwork approval.

KPI results: count 8/8; bounds overlap 0; invalid bounds 0; output dimensions 370×320 for all 8; source integrity preserved; default path incurs no model/API cost. Foreground mask accuracy is not claimed against pixel-annotated ground truth; this single real fixture is not sufficient to claim general quality. Synthetic tests: 2 passed, including rejection of textured borders. Full regression: 271 passed, 8 skipped in 70.99s.

Limitations: touching/connected stickers may merge; background-like colors touching the exterior may be removed; textured or nonuniform backgrounds fail closed; visual fringe and silhouette integrity require human inspection. OpenRouter key/model configuration is not called by this feature.


## OpenRouter assist modes and pink-caption mask follow-up — 2026-11-08

Added `ai_mode` (`off|on|auto`) to engine settings, CLI, desktop selector, and old-preset migration. Added `openrouter_client.py`: loads the git-ignored root `openrouter.toml`, sends a resized JPEG to OpenRouter Chat Completions only when selected by policy, and returns advisory text with `pixels_changed=0`. On fails visibly if credentials/service are unavailable; Auto calls only when local confidence signals are weak and continues local processing with an unavailable warning if the API fails. Off does not load credentials or call the network. No live OpenRouter request was made because the key remains blank; API spend/latency and provider behavior are not verified.

Senior Image Processing Engineer compared source sticker 03 `(983,17,440,368)` against mask evidence. At the 32 RGB-distance threshold, 20,775 pink-caption-like pixels were retained and zero lost; at threshold 50, 19,481 retained and zero lost. Only five pixels nearly identical to the magenta sheet border (distance <=16) were removed. Source remains intact; no source regeneration is indicated. Latest `run4` visual review showed the caption intact; the user's screenshot appears consistent with the earlier `run2` result, not the current mask. Retain warning that colors nearly identical to the background cannot be safely distinguished without local mask edits or another source.

Regression after adding assist policy and pink-caption fixture: **272 passed, 8 skipped in 51.50s**. Synthetic pink-caption test passes. Real no-grid export evidence remains 8 natural cuts and 8 prepared 370×320 images, source unchanged and technical QA 0 failures; visual QA still requires human approval. OpenRouter behavior is code-reviewed but not live-integrated-tested.


## OpenRouter policy test update — 2026-11-08

Added explicit `should_invoke` decision table tests for Off/On/Auto, credential loading tests, a mocked OpenRouter image request proving advisory-only output (`pixels_changed=0`), and an integration test that Auto reviews an uncertain sheet before the Engine fails closed. UI adds accessible names and explains that On/Auto send sheet images off-device. Off makes no request; On review errors block; Auto records an unavailable warning and retains local processing. Mock tests do not verify actual provider billing, model response schema or latency. Interactive candidate-boundary editing remains backlog (`UFS-REVIEW-UI`).

Targeted test command `pytest engine/tests/test_openrouter_client.py engine/tests/test_unframed_detection.py engine/tests/test_config_paths.py engine/tests/test_studio.py -q`: 35 passed. Full regression command `.venv\Scripts\python.exe -m pytest engine/tests -q`: **284 passed, 8 skipped in 97.17s**; log: `output/unframed-real-qa-20261108/full-tests-ai-modes-final.log`.

## Integration QA follow-up — 2026-11-08

Added `engine/tests/test_unframed_pipeline_integration.py` to exercise legacy preset migration, CLI mode selection, and a complete no-grid pipeline run through spawned worker, region masks, natural cuts, prepared canvases, and technical validation. Synthetic integration results: 2 new tests passed; targeted integration/config/OpenRouter/detector run: **27 passed**. The new pipeline test checks eight outputs in each folder, RGBA mode, 370×320 prepared dimensions, >=10 px transparent padding, source SHA256 unchanged, zero technical failures, and that automated QA still requires a human review.

Fresh real-source rerun: `output/unframed-real-qa-20261108/run5/`, invoked with `--analysis-mode unframed --ai-mode off --workers 1 --no-package`. The source hash `b06b9db581e0a859e4fe37a0e758358dbe8efa2b963be58d4c0ec7cb29596f22` matches the previously verified source hash. The analyzer found 8 regions; exports contain 8 proportional RGBA natural cuts (408×364 through 445×371) and 8 prepared RGBA images at 370×320. Measured transparent padding is 10–19 px on each side; minimum 10 px. Technical failures: 0; automated QA: PASS; human visual approval remains required. The contact sheet `run5/visual_qa_cut_sheet.png` was reviewed on white, light-green, and dark proof backgrounds; the eight stickers are present and no obvious rectangular sheet background is visible at contact-sheet scale. Machine-readable audit: `run5/verification.json`.

Full suite after adding the integration coverage: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **286 passed, 8 skipped in 91.50s**. The skipped tests are fixture-conditional real-sheet regressions; they are not failures. Existing `git diff --check` still reports only the previously known trailing blank line in `docs/project/DECISION_LOG.md:113`; this unrelated pre-existing condition was left untouched.

Diagnosis and remaining limits: the new no-grid flow now has end-to-end evidence on a controlled fixture and one real sheet, but that is not broad generalization proof. There is no pixel-annotated segmentation ground truth; touching/connected stickers can merge, background-like foreground that reaches the sheet edge can be removed, and visually subtle fringe/crop clipping still needs per-sticker human inspection. OpenRouter Off/On/Auto policy and request handling are unit/mock tested; no live provider request, billing, latency, model response stability, or key-expiry behavior was tested because no nonempty key is configured. Interactive boundary editing remains backlog (`UFS-REVIEW-UI`).

## Production tolerance and live OpenRouter integration — 2026-11-08

Clarified acceptance of the user's ±5% tolerance in `docs/standards/QA_STANDARD.md` and `docs/architecture/UNFRAMED_SHEET_ANALYSIS.md`: false-positive segmented area and missed foreground area each may be at most 5% of annotated sticker area. This tolerance does not waive exact sticker-count completeness, source integrity, output dimensions, safe bounds, or silent loss of protected interior artwork.

Added an annotated synthetic-mask KPI integration test. On the controlled 8-sticker fixture, regions matched the exact expected count; false-positive mask area = 0% and missed foreground area = 0%, within the 5% tolerance. This is synthetic ground truth only and does not replace visual audit of varied real artwork.

Added opt-in `engine/tests/test_openrouter_live.py` (requires `MT_OPENROUTER_LIVE_TEST=1`, intentionally skipped in default CI). Three actual OpenRouter requests were made against `google/gemini-2.5-flash` using generated 5×2 synthetic sheets only; no user art was transmitted. One direct client request validated connectivity. Two exercised `StickerEngine.process_sheet()`: On calls for every sheet; Auto was triggered by >500 ambiguous foreground pixels. All three responses were valid JSON inside Markdown fences, reported 10/10 (0% count error), no concerns, and high confidence. Source SHA stayed unchanged and client returned `pixels_changed=0`. Latency was 2.824 seconds (direct On), 2.863 seconds (Engine On), and 3.170 seconds (Engine Auto); each response reported 349 tokens. Combined provider-reported cost was `$0.0005226903`; this is provider telemetry, not an independent billing statement. Evidence: `output/openrouter-live-20261108/live-test-engine-20261108.json`, timestamped `live-test-*.json`, and `live-test-history-3calls.json`. The integration validates auth/model reachability, image upload, both Engine routing modes, local output generation, response contract, and usage telemetry three times; it does not prove repeated service availability or billing accuracy.

Client now returns provider-reported usage when present and measured request latency. Added deterministic routing/failure regressions: Off does not call the provider; On provider failure stops processing; Auto provider failure retains the local result and stores an unavailable warning. Focused suite: 18 passed, 1 skipped; live-enabled OpenRouter + client suite: 13 passed. Full suite after these changes: **290 passed, 9 skipped in 95.45s**; log `output/unframed-real-qa-20261108/full-tests-openrouter-live-20261108.log`. Eight skips are optional/private real-sheet fixtures and one is the live-network test skipped by default. The live test now writes timestamped evidence files to preserve earlier runs.

Historical notes above stating no live call/no key were accurate at their timestamps and are superseded by this section. Still unverified: key expiry/revocation, repeated live reliability, alternate models, provider cost accuracy across calls, and Auto mode with a real model response routed by the engine. OpenRouter output remains advisory only and cannot change pixels or masks.

## User-provided grandmother sheet — three-mode real integration — 2026-11-08

Processed only `Thai Grandmother Weekly Greeting Stickers.png` from the user's source folder. Before processing, copied it into a new results workspace and verified byte hash parity; source and staged-copy SHA256 were `b06b9db581e0a859e4fe37a0e758358dbe8efa2b963be58d4c0ec7cb29596f22`. Rechecked the original after all runs; hash unchanged.

Ran ProductionPipeline separately with `analysis_mode=unframed` and `ai_mode=off`, `on`, and `auto`; no child source files were included. Each run detected 8/8, exported 8 natural cuts and 8 RGBA 370×320 prepared images, measured at least 10 px transparent padding on all sides (10–19 px observed), and reported zero technical failures / automated QA PASS. Visual QA correctly remains `REVIEW_REQUIRED` for human signoff. The contact sheet was inspected on white, light-green, and dark backgrounds; all 8 stickers are visible and no obvious rectangular sheet backdrop is present at contact scale. Subtle fringe or local clipping still needs per-image review.

On sent the sheet to OpenRouter and returned 8/8, high confidence, no visible clipping/background concerns; reported latency 4.862 s, 348 tokens, usage cost `$0.000194832`. Auto was invoked because local analysis recorded 13,229 ambiguous background pixels (threshold 500); it likewise returned 8/8, high confidence, no concerns; latency 3.091 s, 348 tokens, usage cost `$0.0001256013`. These are provider-reported usage values, not an independent invoice. Off did not call the provider. Every natural-cut and prepared-image SHA256 matched exactly across all three runs, confirming AI advisory does not mutate output pixels.

Evidence and deliverables: `results/ThaiGrandmother-20261108/README-TH.md`, `verification.json`, `ai-{off,on,auto}/` outputs and contact sheets, and per-mode console logs. This real test verifies one source and one current model/key only; the model's visual statement is advisory and does not replace human inspection. Do not generalize 8/8 from one sheet to all image styles.

## Active Batch UI first implementation slice — 2026-11-08

Implemented UI-ENGINE-GATE and UI-MODE-CONTROLS in the active `BatchWindow`: Grid/Unframed and OpenRouter Off/On/Auto controls are available in the Analysis / AI tab; analysis and AI settings are sheet-scoped; preset values at a sticker target cannot overwrite sheet modes. Batch projects fill missing Engine fields with Grid + Off and strip legacy sticker-level mode values with a warning. Before any selected On/Auto run creates a worker, the UI lists the sheet filenames/modes, discloses possible upload/provider charges, and requires consent. Cancel returns before the output-folder picker or worker starts. Engine `process_sheet()` now rejects every non-`ok` unframed report before writing PNGs, even when the analyzer returned nonempty regions; AI advice cannot override this gate.

Focused command `.venv\\Scripts\\python.exe -m pytest engine/tests/test_batch_project.py engine/tests/test_run_selected_ui.py engine/tests/test_unframed_pipeline_integration.py -q`: **15 passed** (27.04s after the per-sticker copy-scope regression). Full command `.venv\\Scripts\\python.exe -m pytest engine/tests -q`: **294 passed, 9 skipped in 94.98s**. The nine skips are opt-in/private fixtures or live network coverage; no OpenRouter call was made in this UI change. Tests include Off and mocked On fail-closed paths, old-project migration, scope restrictions, active Qt mode controls, and cancel-before-worker consent.

Updated `docs/architecture/SEQUENCES.md`, `docs/architecture/UI_ENGINE_INTEGRATION_PLAN.md`, Kanban, this QA report, and Thai manual Markdown plus generated HTML. `git diff --check` reports the pre-existing trailing blank line at `docs/project/DECISION_LOG.md:113`; it was not changed. Remaining work: visible unframed mask preflight/region selection, carrying AI decision/trigger/usage into Batch result UI, wider UI integration and interactive visual review. The current release ZIP was not rebuilt, so these changes are workspace-only until packaging is authorized in the next scoped task.

## UI mask preflight and analysis report integration — 2026-11-08

`inspect_sheet()` now exposes ordered unframed candidate masks and analysis diagnostics without failing before the user can inspect them. The active preflight view draws each cyan silhouette over the original sheet, shows dashed candidate bounds, detected count and local status, lets users toggle the mask overlay, and opens a candidate crop on double-click. Changing Expected stickers recalculates the status through the Engine-owned unframed policy helper; mismatch is visibly blocking. Grid preflight keeps its prior crop-risk overlays.

Fixed single-sticker preview/reprocess for Unframed mode to apply the exact candidate alpha mask before background and canvas rendering. Pixel-parity integration test confirms both natural cut and prepared canvas from preview are byte-for-byte equal to `StickerEngine.process_sheet()` outputs for the same source/config/count fixture. The test uses synthetic two-sticker art; it is not a broad real-art quality benchmark.

Engine analysis and AI reports (including Off/not-requested, Auto trigger reasons, advice, latency, provider usage/cost, and Engine fail-closed diagnostics) now flow through spawned Batch workers, run manifests, project persistence and active result/property text. UI text labels AI output as advisory and does not display API-key fields. A worker test proves failed unframed diagnostics survive process serialization.

Focused command spanning `test_unframed_pipeline_integration.py`, `test_single_sticker.py`, `test_safety_workflow.py`, `test_batch_project.py`, `test_batch_review_ui.py`, and `test_openrouter_client.py`: **48 passed**. A follow-up after moving preflight status policy into the Engine helper: **25 passed** across `test_safety_workflow.py`, `test_unframed_detection.py`, and `test_unframed_pipeline_integration.py`. Final full command `.venv\\Scripts\\python.exe -m pytest engine/tests -q`: **298 passed, 9 skipped in 59.27s**.

Rendered offscreen Qt screenshots from a synthetic fixture. Mask silhouettes and bounds appear correctly; this machine's offscreen Qt font environment rendered all UI text as empty-glyph boxes, so typography/layout wording needs a manual interactive check on the user's Windows desktop. The Computer Use helper could not initialize its Node kernel due to a missing system path; no native desktop action was taken. No live OpenRouter call was made. Remaining: compare source/config signatures between Inspect and Run, test broader production parity/privacy and representative real-source UI, and conduct interactive visual review. ZIP 0.3.1 remains unreconstructed.

## Active Desktop / improved Engine integration audit — 2026-11-08

**Finding: UI integration is incomplete.** The registered desktop entry point calls `ui.main()`, which constructs `BatchWindow`; the Grid/Unframed and AI Off/On/Auto controls are only in the separate `MainWindow` class, which repository search did not find instantiated elsewhere. The active Batch `SettingsForm` omits both mode fields. Therefore the latest Engine capabilities are usable by CLI/project config but are not selectable or clearly reviewable in the running Batch UI.

Additional traceability gaps: the active sheet preflight draws rectangular frame/crop geometry and does not return/display the no-grid silhouette masks; `_run_sheet()` discards `analysis`/`ai_review` from the Engine report while building reduced outcomes, so AI advice, Auto-unavailable warnings and provider usage are not surfaced in Batch results. `BatchProject.load()` strictly instantiates `EngineConfig` without migration defaults; old project compatibility needs a fixture test. Existing integration tests cover pipeline/config/CLI but no active-UI test for these controls, mask overlays, consent or report propagation was found.

Critical Engine-path discrepancy: `detect_frame_diagnostics()` raises when unframed analysis is not `ok`, but `process_sheet()` does not check `analysis_report['status']` if it has non-empty regions. BatchProject preflights and blocks; `ProductionPipeline` reaches `process_sheet()` directly. This may permit CLI/production output on a review-required overlap/diagnostic state. Fix and cross-adapter regression-test this before UI relies on the shared safety contract.

Risk: because On/Auto transmit selected sheet images, a future UI must show effective mode loaded from presets and require explicit per-run consent before any request. A loaded On/Auto preset can currently remain hidden in BatchWindow's controls and cause a request on the whole-sheet override. Mode choices should be sheet-scoped; disabling them for sticker-only targets avoids implying per-sticker AI or analysis when Engine semantics are per sheet. Grid mode/AI Off remain safe defaults. Existing per-sheet and per-sticker rendering overrides must remain independent.

Plan and target sequence/KPIs are in `docs/architecture/UI_ENGINE_INTEGRATION_PLAN.md`; cards `UI-ENG-AUDIT` and `UI-ENG-CONTRACT` are Done, implementation cards remain Backlog. Audit scope was source/docs/test inventory only: no Qt session, screenshots, UI tests, or code changes were performed. After implementation, update both Thai Markdown and generated HTML manuals.

## Final UI integration verification — 2026-11-08

After the mode/preflight/report changes, an opt-in real-source Batch worker test ran the previously staged `Thai Grandmother Weekly Greeting Stickers.png` with Unframed + AI Off and expected count 8. **1 passed.** It verified 8 paired natural cuts and RGBA 370×320 prepared PNGs, at least 10 px transparent padding on each prepared image, Engine status `ok`, AI `not_requested`, and unchanged source SHA256. This test wrote under pytest's fresh temporary folder and did not overwrite prior result sets. The regression is retained as `MT_BATCH_REAL_SOURCE` opt-in coverage.

Final default suite after the Batch fix: `.venv\\Scripts\\python.exe -m pytest engine/tests -q` — **298 passed, 10 skipped in 56.58s**. The skips include the opt-in real Batch fixture and network/private fixtures. The real-source Batch test was separately run and passed. Focused UI/Engine reporting and mask-preview test group: 48 passed; status-helper follow-up group: 25 passed.

A live OpenRouter UI test was attempted with only a generated two-sticker fixture and a configured `google/gemini-2.5-flash` model. It hung without returning a test result; the run was interrupted and not repeated to avoid a duplicate request. Its provider request status is unverified. Separate Engine-level OpenRouter live evidence from earlier QA remains in this report, but this turn does not claim a successful affirmative-consent UI live round-trip.

Offscreen Qt render confirms mask silhouettes and candidate bounds appear, while text glyphs are boxes in the offscreen environment. Native interactive layout/typography remains unverified because the Computer Use Node kernel failed initialization. At this checkpoint, Inspect stored the source/config/count signature but not a mask hash; the then-current suite was 298 passed, 10 skipped in 56.58s. This checkpoint is superseded by the Inspect-to-Run mask parity gate documented below. The 0.3.1 release ZIP remains unreconstructed.


## Inspect-to-Run mask parity gate — 2026-11-08

The unframed Inspect report now fingerprints ordered binary masks using SHA-256 over each mask's shape and pixel bytes. Batch project persists this value. When Run reanalyzes the same sheet, `StickerEngine.process_sheet()` compares the new fingerprint before any OpenRouter request or PNG export; mismatch raises `EngineProcessingError` with the fresh diagnostic fingerprint. This keeps deterministic reanalysis while making the preview-to-export mask contract explicit. Older project files migrate the new field as empty, preserving their prior no-Inspect workflow; the gate applies when a mask fingerprint was recorded by Inspect.

Focused verification: `.venv\\Scripts\\python.exe -m pytest engine/tests/test_unframed_pipeline_integration.py engine/tests/test_safety_workflow.py engine/tests/test_batch_project.py engine/tests/test_run_selected_ui.py -q` — **34 passed, 1 skipped in 25.87s**. Tests verify inspected mask fingerprint, project migration, stale-settings block, and that a mask mismatch blocks before AI and PNG writes. The synthetic Unframed Batch Inspect→worker→manifest E2E passed, verifying 8 mask-hash-matched pairs, prepared RGBA 370×320 images with at least 10 px padding, natural cuts, report persistence and unchanged source hash. The affirmative-consent Qt regression uses a recording worker; it verifies the selected On sheet is dispatched after consent but does not contact OpenRouter. Final full suite: **301 passed, 10 skipped in 64.00s**.
## 2026-11-30 — Batch toolbar and reviewed-export regression

Repository-root `.venv` full suite: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **321 passed, 10 skipped in 99.43 s**. New focused Qt tests exercise Run all with disabled rows, Run selected with multiple selections, folder import preview, remove confirmation, Canvas previous-result opt-in and current/previous scope separation. Export regression rejects retained approved PNGs when the latest sheet state is FAILED, STALE, CANCELLED or INTERRUPTED. The skipped cases remain opt-in or environment-dependent; this run does not claim manual visual approval of sticker artwork or a rebuilt release ZIP.

## 2026-11-30 — Cutting speed: PNG writer, frame cleanup, parallel-sheet default

Baseline `e80da01`. Profiling 10 real 8-sticker Unframed sheets (คุณย่าของเรา No.1 `1–5.png`, BIIIGBEE-ครูน่ารัก 1 `-1…-5.png`, copied to a temporary folder; Auto background, alpha-haze cleanup, remove frame numbers, AI Off) showed 37.4 s in `_run_sheet` with one worker. Of that, 13.6 s was Pillow `optimize=True` PNG encoding and 7.8 s was legacy frame cleanup (frame colors measured twice per frame and per-row/column Python scans).

Changes:
- New `png_io.save_png()` writes every sticker PNG (engine prepared/cut, paired cut, single-sticker reprocess, mask-editor save, canvas export) once at zlib level 6 and returns size and SHA-256 from the written bytes, so the engine no longer rereads outputs to hash them. The PNG files are lossless and pixel-identical. They are about 3.7% larger: 34.66 → 35.93 MB for 160 files, with the largest at 380 KB. New runs therefore have different file hashes than earlier runs of the same pixels.
- `frame_cleanup`: the engine measures frame colors once and passes them to both cleanup passes. The outside-rule scan is vectorized, and component checks use bounding-box windows. A frozen copy of the previous module (`engine/tests/frame_cleanup_reference.py`) is the parity oracle in `test_frame_cleanup_parity.py`.
- New Batch projects default **Parallel sheets** to `min(4, logical CPUs − 1)` instead of 2. Saved projects keep their stored value. The legacy single-folder UI uses the same helper.

Verification:
- Real-sheet parity (`output/cut-performance-20261130/parity.json`): 160 prepared/cut PNGs have identical decoded RGBA and mode. `sheet_report.json` is identical apart from hash/size fields. 40 of the 80 frames had frame-cleanup activity, so the optimized cleanup path was exercised. Source hashes are unchanged.
- Focused: `.venv\Scripts\python.exe -m pytest engine/tests/test_performance_defaults.py engine/tests/test_frame_cleanup_parity.py engine/tests/test_frame_cleanup.py engine/tests/test_batch_project.py engine/tests/test_core.py -q` — **87 passed, 1 skipped**.
- Full: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **372 passed, 10 skipped in 113.89 s**. The skips are the same opt-in/private/live cases as before.
- Wall time for the same 10 sheets with spawned workers (`scale_before.txt`, `scale_after.txt`; one run each on an 8-logical-CPU Windows machine with output on C:):

| Workers | Before | After |
|---|---|---|
| 1 | 38.6 s | 23.4 s |
| 2 | 21.9 s | 14.0 s |
| 4 | 14.2 s | 9.9 s |
| 6 | 13.2 s | 10.3 s |

  The old default of 2 took 21.9 s; the new default of 4 takes 9.9 s.

Limits: these are single runs, not a controlled benchmark. Disk speed (F:, Google Drive G:) and antivirus scanning will change absolute times. Grid-mode sheets were covered by the suite but not benchmarked. Pixel parity means no new visual-approval claim: earlier artwork-review status is unchanged. No installer was rebuilt.

### Addendum — real Batch run on คุณย่าของเรา No.1 (2026-11-30)

Correction to the entry above: the Desktop Batch default is `frame_cut_method='inner_edge'`. The legacy printed-frame cleanup only runs for `legacy_color`, so the frame-cleanup optimization does not affect default Batch runs. For default runs the gain comes from the PNG writer and the Parallel sheets default. The 10-sheet benchmark above used the `legacy_color` engine default.

Run: `run_project` with Batch defaults, Unframed, Auto background, AI Off and Expected count 8, reading the five sources directly from `G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.1` and writing to the ignored `results/Grandma-No1-20261130-speed/`. Result: 5/5 COMPLETED, 40 prepared + 40 cut PNGs, source SHA-256 unchanged (`output/cut-performance-20261130/grandma-summary.json`).

- Pixel parity: all 80 outputs have identical RGBA and mode compared with the old code (`e80da01`, run at the same time) and with the delivered `results/Grandma-No1-20261129-unframed`.
- Speed: CPU was 99–100% busy with other processes, so wall times varied about 2× between rounds. Interleaved in-process runs of `_run_sheet`, with 5 sheets per run and imports warmed, measured CPU time old 28.62 / 35.94 / 26.75 s versus new 17.31 / 12.17 / 16.50 s, about 50% less CPU. Batch wall time with the old default of 2 workers and old code was 30.59 / 17.27 s; with the new default of 4 workers and new code it was 15.26 / 9.71 s.
- Visual: all 16 prepared stickers were checked on the white/green/dark contact sheets for sheets 1 and 5, and captions and artwork are complete. A faint pink/magenta fringe is visible on the outer white die-cut edge on white backgrounds (`zoom.png`; for example, sheet 1 `02.png` has 1,257 partial-alpha pinkish pixels). The fringe already existed: it is pixel-identical in the 2026-11-29 delivery. Automated edge review targets cyan spill and does not flag it. It is not approved artwork.

## 2026-11-30 — Unframed edge unmix (pink fringe on magenta sheets)

Diagnosis: the คุณย่าของเรา No.1 sheets are opaque RGB on a flat magenta background (229, 0, 136). Unframed segmentation keeps every pixel more than 72 away from the background as a hard 0/255 mask. The outermost anti-aliased ring of the white die-cut outline was already blended with magenta in the source (median 247, 159, 211), so it stayed fully opaque. Because the masked crop carries alpha, Auto chooses "preserve" and no matting runs. Resizing then spread the rim into a pink halo visible on white. All 40 stickers were affected: a median of 1,298 tinted edge pixels per cut and 1,851 per prepared image.

Change: new `edge_unmix.py` applies the Unframed mask for both Run (`engine.process_sheet`) and single-sticker Preview through one helper. When the analysis measured a flat `background_rgb`, edge pixels within 3 px of the silhouette edge are modelled as a mix of the nearest interior colour F and the background B. A pixel changes only when it lies near the F–B line (residual ≤ 30) and F differs from B by at least 120. Alpha is set from the mix share and never increased, and the colour is un-premixed. The per-sticker report records `edge_unmix_pixels`. New setting `unframed_edge_unmix` defaults to on, appears in the Desktop under Canvas / edges (enabled for Unframed only), and can be overridden per sheet or sticker. Old presets and projects load with it on. It is excluded from grid render keys, so grid reviews keep their freshness, and from the Inspect signature, since masks are unchanged. Unframed render keys include it, so earlier Unframed results show as needing a rerun or review.

Design note: an early prototype estimated F with a blurred average. A synthetic test with pink artwork touching the edge showed white outline colour leaking into F, which whitened the pink. F now uses the nearest interior pixel.

Verification:
- `.venv\Scripts\python.exe -m pytest engine/tests/test_edge_unmix.py -q` — **10 passed**. Covers anti-aliased white-on-magenta sheets, pink edge artwork preserved (≥95% of opaque tab pixels), interior unchanged, alpha never increased, switch-off output equal to mask-only, grid output identical, Preview equal to Run, render-key/Inspect-signature behaviour, preset/project migration and value validation.
- Full: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **382 passed, 10 skipped in 129.11 s**.
- Real Batch run, reading directly from `G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.1` (Batch defaults, Unframed, Auto, AI Off, Expected 8) into ignored `results/Grandma-No1-20261130-edge-unmix/`: 5/5 COMPLETED, 40 + 40 PNGs, sources unchanged. Compared with the previous run, tinted edge pixels dropped 96.7% in cut images (median 1,298 → 25, max 281) and 93.8% in prepared images (median 1,851 → 90, max 361). Interior pixels more than 4 px inside the silhouette: 0 changed. Pixels with increased alpha: 0. One cut image is slightly smaller because faint outer pixels became transparent.
- Visual: before/after prepared images for sheet 1 #02, sheet 5 #07 and sheet 3 #04 were reviewed on white, green and dark, plus 2× zooms on white and dark (`output/fringe-investigation-20261130/`). The pink rim is gone, and the outline and artwork remain intact.

Limits: sheet 5 #07 still has magenta lines inside an enclosed gap near the left arm. That is background trapped inside the silhouette, not an edge fringe, and edge unmix does not change it. Artwork that is very thin and meets the edge with a colour on the white–background line could still be lightened; turn the switch off for that sheet. Not all 40 outputs were inspected at full size, and this is not artwork approval.

## 2026-11-30 — Unframed: enclosed background pockets and closing refill

Diagnosis (คุณย่าของเรา No.1 sheet 5 #07): a magenta pocket fully enclosed by the white outlines of the hair, star and fist. RGB Unframed segmentation flood-fills near-background (≤72) only from the sheet border. Enclosed areas lost only their exact-colour pixels (≤16), and the later 5×5 closing refilled narrow necks and 1 px strands. The seal step also deliberately excludes background pixels next to strong artwork from the flood. The result was opaque magenta specks and lines inside pockets and in narrow concave edges. A naive "remove enclosed sheet-colour regions" rule would also erase near-magenta captions (เอนหลัง พัก สักหน่อย, ZZZ, ไม่เป็นไร). Measured on the real sheets: pockets are 83–94% exact colour with median distance 6–11; caption letters are 4–30% exact with median 21–39.

Change (`unframed_detection.py`):
- A near-background component not touching the border is a pocket only if it has ≥30 exact-colour pixels, ≥60% exact colour and median distance ≤16.
- Pockets are background.
- After closing, foreground excludes exterior near-background, pockets, and exact-colour pixels joined to either. Isolated exact-colour pinholes inside artwork keep the closing refill.
- The report adds `enclosed_background_pixels`, `enclosed_background_refill_prevented` and `background_refill_prevented`.
- Masks change, so a project inspected before this change is blocked at Run by the existing mask-hash gate until the sheet is inspected again.

Verification:
- New `test_enclosed_sheet_colour_pocket_is_removed_but_near_colour_caption_kept`: pocket bodies and a 2 px neck become transparent, while shaded near-magenta caption bars with exact-colour specks stay (>99%). It fails on the previous segmentation code and passes now. `test_unframed_detection.py`: **12 passed**.
- Full: `.venv\Scripts\python.exe -m pytest engine/tests -q` — **383 passed, 10 skipped in 107.16 s**.
- Real Batch from `G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.1` into ignored `results/Grandma-No1-20261130-pockets/`: 5/5 COMPLETED, 8 regions per sheet, status ok, sources unchanged. Against the edge-unmix run, 682 opaque cut pixels across all 40 stickers became transparent (largest: sheet 5 #07 with 134 and #08 with 92). 175 of them are pocket rim blends that edge unmix now softens; the rest are sheet colour. Exact-colour pixels left in masks are mainly the near-magenta captions in sheet 2 #02/#08 and sheet 4 #05, kept on purpose.
- Visual: sheet 5 #07, #08, #03 and sheet 2 #06 were compared on white and dark across three runs (before fixes / edge unmix / pockets) in `output/pocket-investigation-20261130/pocket_real_zoom.png`. The magenta specks and pocket rims are gone; captions and artwork are unchanged at zoom scale.

Limits: thresholds are calibrated on one set with a magenta sheet. A caption printed in the exact sheet colour with flat fill would be treated as a pocket and removed, so check captions after Run. Not all 40 outputs were inspected at full size, and this is not artwork approval.

## 2026-11-30 — Desktop UI audit and fixes (B1–B4, U1–U3)

The real Desktop app was audited with the root `.venv` on copies of the 5 "คุณย่าของเรา No.1" sheets. Findings are in `output/ui-audit-20261130/FINDINGS.md` (git-ignored). Fixed in this change:

- **B1 F1 manual was stale.** `docs/user/*.html` had not been regenerated since d1247dd, so today's manual edits were not in the page F1 opens. Added `line_sticker_pipeline.user_docs` (reproduces the earlier hand-generated HTML byte-for-byte for both documents) and `test_user_docs.py`, which fails when an HTML page differs from its Markdown. After editing a manual run `.venv\Scripts\python.exe -m line_sticker_pipeline.user_docs`.
- **B2 About showed 0.2.0.** The editable install kept old metadata. About now reads `engine/pyproject.toml` (0.3.1) and falls back to package metadata.
- **B3 tests overwrote the user's settings.** Batch window tests used the real `QSettings('MTDEV','BatchWorkspace')`, so the output-folder picker opened in a pytest temp folder. `engine/tests/conftest.py` now redirects QSettings in the UI modules to a per-test INI file. The registry `output_root` was unchanged after a full suite run.
- **B4 "Edit sticker pixels" stayed disabled after Reprocess.** Its state was copied from `isEnabled()` while the inspector was disabled by the running worker; it now uses the same condition as Reprocess.
- **U1 Grid on an unframed sheet gave no hint.** Inspect (Grid mode) now runs a local Unframed analysis and, when it is confident, finds a different count and matches Expected stickers if set, explains this and offers "Switch this sheet to Unframed stickers … and inspect again" (a sheet override; the Grid inspection is not recorded). Real data: Grandma sheets 1–4 suggest 8 (Grid found 4, 5, 2, 4); sheet 5 (Grid also 8) does not; no suggestion on 6 green-framed เข้น้อย sheets or the SET-001 sheet, with Expected 0 or 8.
- **U2 Export asked for a folder before reporting a block.** Readiness is checked first (`review_export.reviewed_rows`), and the warning includes how many stickers are not yet Approved.
- **U3 output folder asked on every Run/Reprocess.** Asked once per opened project, then reused (status bar shows it); new toolbar button **Output folder…** changes it; opening another project asks again.

Tests: new `test_ui_audit_fixes.py` (8) and `test_user_docs.py` (3); the new tests fail at collection on the old source. One existing stub in `test_safety_workflow.py` was updated for the new `inspect_sheet(..., suggest_mode=)` keyword. Full suite: **394 passed, 10 skipped** (`.venv\Scripts\python.exe -m pytest engine/tests -q`); skips are the same private-fixture/live-provider cases.

Visual check in the running app: About shows 0.3.1; the Output folder… button is present; Inspect on Grandma sheet 1 in Grid mode shows the suggestion and the switch button, and after switching it shows 8 Unframed regions; Export on an unrun sheet shows "Export blocked" without opening a folder picker. The remaining usability items (U4–U9) and the unused `ui.py MainWindow` are not changed.

## 2026-11-30 — Thai interface with Arabic digits; image-editor audit

**Image editor audit (before translation).** Every tool was driven offscreen with real mouse events on a copy of a Grandma output: Lasso and Polygon selection, Pen path → selection, Paint inside a selection, Pick paint color, Erase, Restore, Undo, Replace color with "all matching", Remove background (4536 px made transparent), Next with unsaved edits (discard prompt), Save new revision. All worked. Restore with a soft brush (hardness 80) returns alpha only partly in one pass (120 px left below original); this is how a soft brush works, and the editor note now says a second pass may be needed.

**Thai UI.** All user-facing text in the Desktop windows and dialogs is Thai: main window, settings tabs, result cards, Inspect, scoped frame-colour deletion, image editor, preview/compare, background picker, sticker viewer, prepare canvas, About. New `thai_ui.py` holds shared wording: status and review names, editor tool names, a Qt translator for built-in buttons (OK/Cancel/Yes/No/Save/Discard/Close, colour dialog) — it returns `None` for unlisted text so Qt keeps its own wording — and `thai_message()`, which translates known processing-layer messages (block reasons, progress, export errors) at display time. Engine reports, JSON, project files and test-facing internal values stay English, so old projects load unchanged. Combo boxes that previously used their English text as a key (editor operation, Pen mode, handle mode, cleanup mode, background-picker tool/scope) now carry the key as item data. Proof colour names are Thai keys in `proof_colors.py`.

Digits: the application locale remains `QLocale.C`; `test_thai_ui.py` checks a spin box shows `1234` even with a Thai default locale, and that no UI source file contains Thai digits. Long hint labels wrap so Thai text does not widen dialogs (Inspect had grown to 1320 px).

Not translated: native Windows file/folder pickers (Windows language), technical names (PNG, AI, OpenRouter, LINE, px), raw mode/status codes inside "system details", and rare project-file validation errors.

Tests: 26 existing UI tests asserted English wording or selected combo items by English text; they now assert the Thai wording or select by data. New `test_thai_ui.py` (5). Full suite **399 passed, 10 skipped**. Renders with the real Windows platform (windows not shown) are in `output/ui-audit-20261130/thai-ui/` (git-ignored); the Thai manual labels were renamed to match the screens and the F1 HTML regenerated. Not yet checked by the owner in the running app.

## 2026-11-30 — UI audit U5–U8

- **U5 history comparison mislabelled.** Compare revision history opened the generic preview dialog: title "ดูตัวอย่างการเปลี่ยนแปลง", right pane "ตัวอย่างตามค่าปัจจุบัน", note prefixed "พื้นหลัง:". It now says "เทียบประวัติการแก้ไข", panes "ฉบับก่อนหน้าที่เลือก" / "ผลที่บันทึกปัจจุบัน", and no background prefix (the source-pixel comparison also gets its own title). Revision entries already show date and time.
- **U6 stale status bar.** Adding sheets, removing sheets, opening and saving a project, and changing a review state now replace the status message (e.g. "เพิ่ม 1 ชีตแล้ว", "บันทึกโปรเจกต์แล้ว: …"); a review message appears only when the change succeeded (`perform` now returns success).
- **U7 settings tabs cut off.** The tab bar needed 367 px in a ~330 px panel. Two tabs were shortened ("ขอบภาพ", "แยกชีต / AI"; now 336 px), the property panel starts at 400 px with a 380 px minimum so a narrower saved layout cannot hide tabs again.
- **U8 dialogs taller than the screen.** New `window_fit.fit_to_screen` sizes the main window and every large dialog (image editor, Inspect, scoped cleanup, preview/compare, background picker, sticker viewer, prepare canvas) to at most 92 % of the available screen. On this machine (1536×816 available) the editor opens at 1050×750; its minimum content height is 574 px.

Tests: 4 new tests in `test_ui_audit_fixes.py`. Full suite **403 passed, 10 skipped**. Manual tab names updated and F1 HTML regenerated. Real-platform renders (windows not shown) confirm all five settings tabs visible without scroll arrows. Not yet checked by the owner in the running app.

## 2026-11-30 — End-to-end check of every Desktop function

A driver (`output/ui-e2e-20261130/drive_all.py`, git-ignored, run via `run_e2e.py`) opened the real BatchWindow and real dialogs offscreen and used every function on fresh copies of the 5 "คุณย่าของเรา No.1" sheets. Native Windows pickers and message boxes were answered by the script; settings went to a private INI (the user's registry value was unchanged afterwards). **26/26 steps passed**:

add folder (scan + choose dialog); add a duplicate file (refused); remove and re-add; Inspect in Grid mode → Unframed suggestion → switch → re-Inspect; project defaults (analysis mode, parallel sheets); Inspect all sheets with expected count 8; Run all (5 × 8, output folder asked once); Run all again + Cancel mid-run (3 sheets CANCELLED) → Resume pending; forced failure (expected 7) → Retry failed; results view switch, proof backgrounds, card size, large viewer; Preview this sticker; Reprocess this sticker (no second folder prompt; edit button stays enabled); image editor erase + save new revision (manual flag, review reset); compare revision history (correct title); reprocess a hand-edited sticker → warning → No keeps the edit; copy properties to selected + reset; background picker protect mark + reset; scoped frame-colour deletion rule + reset; save target preset → load on another sheet; Resume after setting changes (warns about the manual edit first); save project → open project (same jobs and outputs); export before approval (blocked, no folder prompt, 40 not approved); approve all 40 → export (40 prepared + 40 cut, manifest 40 items); prepare canvas export (40 files); open result folder, F1 manual, prompt examples, About; close with unsaved changes (Cancel keeps the window, Discard closes).

Earlier failing runs were driver errors, not app defects: the batch worker processes re-imported the driver script (fixed with a `__main__` guard), `project.update()` replaces job objects so stale references read old values, and one queued folder answer too many. No application change was needed. Image-editor tools were exercised separately (see the Thai UI entry). Not covered by this driver: the native Windows file dialogs themselves and on-screen mouse interaction in the visible window.

## 2026-11-30 — UI audit U9 and removal of the old single-folder window

- **U9 duplicate editor entry.** The property panel's "แก้ไขภาพสติกเกอร์นี้" button opened the same editor as each result card's "แก้ไขภาพ". The panel button was removed; the card button is the one way in (`edit_sticker_pixels` remains as the card's handler).
- **U9 empty Source view.** It was filled with the bright-green proof colour and kept showing the last sheet after that sheet was removed. The opaque source sheet now sits on neutral grey (#E8E8E8), the empty view shows "เลือกชีตทางซ้ายเพื่อดูภาพต้นฉบับ …", and the image clears when no sheet is selected.
- **Old `MainWindow` removed.** `ui.py` (336 lines) held the former single-folder window with `PipelineWorker` and `MetricCard`; nothing reached them since `ui.main()` opens `BatchWindow`. `ui.py` is now only the entry point (`main()`, `--smoke-test`), which Start.bat, `run_desktop_windows.ps1` and the `mt-line-sticker-desktop` script still call. The CLI folder pipeline (`ProductionPipeline`) is unchanged. `SYSTEM_OVERVIEW.md` now describes the current Desktop chain.

Tests: the B4 test now checks Reprocess (the panel button no longer exists); new U9 test; `conftest.py` no longer patches `ui.QSettings`. Full suite **404 passed, 10 skipped**; desktop `--smoke-test` passed; end-to-end driver **26/26**. Real-platform render of the empty start screen: `output/ui-audit-20261130/thai-ui/10-empty-start.png`.

## 2026-11-30 — U4 texture selection; full-size review of all 40 stickers and two edge fixes

**U4.** The image editor's colour pick ("เลือกสีต้นทาง") now has a **ลายละเอียด** option (`MaskSession.select(..., texture=True)`): colours are compared on a 5 px median-smoothed copy, so patterned cloth connects. On a Grandma output the gold dress went from 1 px (raw, tolerance 25/40/60) to 238/565/3257 px; at 80 it starts reaching skin, so the hint recommends 40–60. Off by default (flat-colour picks stay pixel-exact). When a connected pick selects fewer than 30 px, the editor suggests the option. Manual editor section updated (its old English labels were also replaced).

**Full-size review.** A fresh run of the 5 sheet copies (default Unframed, `output/review-40-20261130`, then `output/review-40-fixed2`) was rendered on dark and white and inspected. Two edge defects were found and fixed in `edge_unmix.py`:

1. *Pink line on the outermost row.* Every one of the 40 stickers had an opaque sheet-colour line (e.g. rgb 237,69,155, alpha 255) on its first or last row. Unframed crops end exactly at the silhouette, and the edge band was computed only from transparent pixels *inside* the crop, so those rows were never treated as edge. Outside the crop now counts as transparent. Outer tinted pixels: 1949 → 209 → 72.
2. *Off-line halo.* Sheet 5 rings its white outlines with a darker/greyer magenta (≈210,66,149) that is not a clean white–magenta blend, so the mixing test rejected it (≈70 dots per sticker). Edge-band pixels within 72 of the sheet colour whose local artwork differs from the sheet by ≥160 are now made transparent; pink artwork at the edge (difference ≤ ~110) is protected. Sheet 5 dots: 541 → 127; other sheets 0–8.

Every changed pixel in the 40 cut images lies within 2.9 px of the outline (none deeper); two cuts lost one outer row. The pink-tab regression test now counts pink pixels at alpha ≥ 200: the blended tab-edge rows are now unmixed to pure pink at alpha 224+, which is the intended result. New tests: outermost-row cleaning, halo removal with pink protection, 3 texture-selection tests.

Full suite **409 passed, 10 skipped**; end-to-end driver **26/26**. Remaining: a few faint dots on sheet 5 (127 px over 8 stickers); outputs already exported are unchanged until reprocessed.

## 2026-11-30 — Real-set test: "คุณย่าของเรา No.2"

Five sheets (1619–1910 px wide) on a purple-magenta sheet (≈240,31,201 to 249,9,235; slightly noisy, sheet 4 border uniformity 0.885). Copies in `output/grandma2-20261130/`.

- **Detection:** Unframed finds 8 regions on every sheet (status ok). Grid finds 7, 5, 8, 8, 8.
- **Grid trap:** on sheets 3–5 Grid also finds 8, so the U1 suggestion stayed silent; processing sheet 3 in Grid mode "completed" with 8 rectangles that keep the purple sheet colour and pass technical checks. Geometric tests could not separate this from real framed sheets (crop-border sheet share 0.59–0.66 vs 0.41–0.71 on green-framed เข้น้อย; frame-line continuity ≤0.20 vs ≥0.24), and Unframed analysis also succeeds on framed sheets. Inspect therefore now offers the switch whenever Unframed is confident and matches the expected count; with equal counts it is phrased as a question asking the user to look for printed frame lines (`unframed_suggestion(...)['certain']`).
- **Unframed results:** sheets 1–4 clean on dark and white. Sheet 5 (sticker style with a soft drop shadow under the white outline) showed a purple rim and enclosed purple pockets: the shadow darkens the sheet to k≈0.68–0.80 × bg (e.g. 173,6,151), 74–83 from the sheet colour, beyond the 72 near-background limit.
- **Fix (rim only):** shaded sheet colour (k 0.45–0.97, residual ≤22) is background when within 6 px of, and connected to, background already found outside (`shaded_rim_pixels` in the report). A shaded-pocket rule was tried and **rejected**: on No.1 sheet 2 it erased part of a pink caption ("อยู่"), because a pink caption on a magenta sheet is also k×bg. With the rim rule only, No.1 has 0 visibly changed pixels; No.2 sheet 5 edge residue 973 → 550 px and the rim is visibly gone; captions on No.2 sheets 1/4 unchanged. Enclosed shaded pockets on sheet 5 (stickers 1 and 4 mainly) remain and need manual cleanup; the manual says so.

Tests: drop-shadow regression test (fails on the previous detector); suggestion test updated for the equal-count case. Full suite **410 passed, 10 skipped**; end-to-end **26/26**.

## 2026-11-30 — Documentation refresh for continued use

- `AI_HANDOFF.md` rewritten for the current baseline: implementation map including `thai_ui.py`, `window_fit.py`, `user_docs.py` and the editor; conventions that are easy to break (English internals with Thai display, QSettings isolation, `project.update()` replacing jobs, `__main__` guard for batch scripts, Qt translator returning `None`); the measured Unframed rules; the current evidence table; and open work.
- Thai manual: new top sections "เริ่มใช้งานเร็ว" (current 9-step workflow, including choosing Unframed, manual pocket cleanup and export) and "ข้อจำกัดที่รู้แล้ว"; F1 HTML regenerated.
- `README-TH.txt`: Thai menu and button names, corrected digit wording (0–9 are Arabic digits), pointer to the quick start, and a note that the 0.3.1 ZIP predates this work. `README.md` and `engine/README.md`: current input types, Thai Desktop, modules and evidence.
- Kanban: dated section with done and open cards.
- New `engine/tools/desktop_e2e.py` (with `desktop_e2e_steps.py`): the end-to-end driver, generalised to any folder of at least 5 unframed sheets and an expected count. The repo copy passed **26/26** on คุณย่าของเรา No.1 copies; it contains no machine-specific paths.

## 2026-11-30 — User controls when Unframed cutting removes artwork

The owner reported that cutting sometimes bites into sticker artwork. Before this change the only Unframed control was the edge-unmix switch. Segmentation thresholds were fixed, and the editor's restore brush could not bring back pixels that segmentation had already removed. Three controls were added:

1. **Restore-from-source brush ("คืนจากต้นฉบับ").**
   - The Engine now records the final artwork box in crop coordinates (`trim_box`, `artwork_box`). For each prepared output it writes `underlay/NN.png`: the unmasked crop, with the same box, scale and placement as the output (`render_underlay`, `canvas_geometry`). Single-sticker reprocess writes one too.
   - `MaskSession.underlay` loads it and carries it into each revision (`underlay.png`). `PaintStroke(mode='source')` blends colour and opacity toward it, premultiplied.
   - On a real No.2 output the underlay matched the output exactly where artwork is kept (median and p95 difference 0). Outputs made before this change have no underlay; the tool is disabled for them with an explanation.
   - `underlay` was added to the folder names that Add folder treats as output.
2. **Protect marks in Unframed segmentation.**
   - `detect_unframed_regions(..., protect=[(x, y, r)])` forces discs (radius ≥ 4) to foreground after every background rule.
   - `engine.unframed_options` collects protect marks from the sheet and every sticker override. It hashes the sheet file only when marks exist. All callers are wired: Run, Inspect, Preview/Reprocess, and the background picker via `engine.source_sha256`.
   - `resolve_guidance` now places protect marks by sheet position in whichever crop contains them, instead of raising "Guidance crop changed". A protect mark can legitimately enlarge an Unframed region.
3. **Per-sheet switches** `unframed_pocket_cleanup` and `unframed_shadow_rim` (default on).
   - They are whole-sheet settings (`SHEET_SCOPED_CONFIG_FIELDS`), with preset migration, and are dropped from Grid render keys.
   - They appear as checkboxes in the "แยกชีต / AI" tab, enabled only for Unframed sheets with the whole sheet targeted.
   - Turning pockets off also stops the global exact-colour removal, so sheet-coloured artwork inside an outline stays.

Tests: new `test_cut_controls.py` (10): pocket switch, protect mark, shadow switch, option collection, crop-change tolerance, validation and scope, underlay alignment, source brush incl. revision carry-over, disabled tool without an underlay, and form enablement. Stubs in `test_openrouter_client.py` and `test_unframed_pipeline_integration.py` now accept the new keywords; the Grid render-key test drops the new Unframed-only fields. Full suite **420 passed, 10 skipped** (see below); end-to-end on No.2 **26/26**. Manual section "เมื่อโปรแกรมตัดเนื้อสติกเกอร์หายไป" added; F1 regenerated.

No specific bitten sticker was supplied, so the controls were verified on synthetic cases and on real No.2 outputs (alignment), not on a reported bite.

## 2026-11-30 — Settings UX restructure (analysis, design, implementation)

The owner asked to group the settings coherently and then to analyse, design, plan and implement it. The design, sources and group table are in `docs/architecture/SETTINGS_UX_DESIGN.md`. Sources: LINE Creators Market sticker guidelines, NN/g progressive disclosure, Moodle progressive-disclosure guidance.

1. **Property panel** (`settings_layout.py`, `SettingsForm`):
   - Four tabs in workflow order: ชีต / แยกตัวงาน / พื้นหลังและขอบ / ผลลัพธ์, replacing five mechanism tabs. The tab bar is narrower: 283 px vs 336 px with Windows fonts.
   - Rows that do not apply to the sheet type are hidden (`QFormLayout.setRowVisible`). Grid-only rows are hidden for Unframed sheets and the reverse.
   - Nine rarely changed settings sit behind one "แสดงค่าขั้นสูง" switch, remembered in QSettings. When hidden advanced values are set specifically for the target, a note under the tabs names them.
   - "รูปแบบชีต" presets (ขอบขาวบนพื้นสี, ขอบขาวมีเงา, มีกรอบพิมพ์) write several whole-sheet values in one change. The control shows "กำหนดเอง" when the values match no preset and is disabled for sticker targets.
   - The item panel shows counts of protect marks, background marks and scoped frame-colour rules.
2. **Approve the whole sheet:**
   - "อนุมัติทุกดวงในชีตนี้" approves the sheet's UNREVIEWED stickers after a confirmation.
   - NEEDS_FIX is left unchanged. Technical-check failures are listed and stay unapproved.
3. **Background marks in Unframed segmentation:**
   - `detect_unframed_regions(..., background_seeds=…)` makes the clicked connected area of sheet colour or its shade (≤72 or k×bg, never >110) background. Protect marks still win.
   - `unframed_options` collects same-sheet background marks.
   - In Unframed mode `resolve_guidance(by_position=True)` places every same-sheet mark by sheet position instead of raising "Guidance crop changed". Grid keeps the raise, because its crops are fixed.
   - Real check on คุณย่าของเรา No.2 sheet 5 (copy): seeding the 5 enclosed shaded pockets left by the rules removed 7,160 px. No confident-foreground pixel was removed, the status stayed ok with 8 regions, and captions and pink hearts were unchanged visually (`output/settings-ux-20261130/seed/5-small.png`). The pockets were seeded by script at their component centres, not by hand in the picker.
4. **LINE output:**
   - The prepare-canvas dialog has presets for sticker 370×320, main 240×240 and tab 96×74.
   - `canvas.line_validator` checks main and tab against their own size. The tab is checked without the 10 px margin. The manifest records `line_kind`.
   - Export of approved stickers asks first when the count is not 8/16/24/32/40.
5. `engine/tools/desktop_e2e.py` now writes UTF-8. A redirected Windows console (cp1252) had crashed while printing a Thai step line.

Tests:
- New `test_settings_layout.py` (8 tests). `test_cut_controls.py` gained 3 tests: background mark incl. protect-wins and no-op on white, by-position marks, and approve-all skipping NEEDS_FIX.
- The tab test now checks the four tabs and that they are no wider than the old five.
- Full suite **431 passed, 10 skipped** (`.venv\Scripts\python.exe -m pytest engine/tests -q`). End-to-end on No.2 copies **26/26**.
- The panel was rendered with real Windows fonts in Grid and Unframed, basic and advanced (`output/settings-ux-20261130/*.png`), and reviewed visually.

Limits:
- A background mark on an area connected to a caption of near-sheet colour also removes the caption; the manual says to add a protect mark.
- The presets were checked against the owner's two sets only.
- Not done: a separate program-settings dialog and file-name prefixes.

## 2026-11-30 — Install.bat workflow

Design: `docs/architecture/INSTALL_WORKFLOW_DESIGN.md`, revision 3, chosen by the owner. The script never installs Python; the PC must have the `py` command. The implementation is in `engine/tools/studio_launcher.ps1` (UTF-8 with BOM).

Changes:
- **Five numbered Thai steps:** machine check, Python, `.venv`, packages, verification. Every run writes `logs/install-*.log` and keeps the last 10. Failures name the step, the likely cause (no internet, disk full, file in use) and the log path.
- **Python selection:** only runtimes listed by `py -0p` (or `py list --format=json` on Install Manager) are probed directly. Selection picks 3.14 first, else the newest 64-bit 3.12+. Both the classic launcher and Install Manager are accepted. `py` is never asked to run a version it might install on demand.
- **Minimum is 3.12, not 3.11:** the pinned numpy 2.5.3 has no 3.11 wheels (checked with `pip install --dry-run`; 3.12 and 3.13 resolve).
- **Pinned packages:** `engine/constraints-windows.txt`. `-Upgrade` ignores it for testing newer releases.
- **Broken `.venv`:** renamed to `.venv-broken-<time>` (never deleted) and rebuilt.
- **Install marker:** `.venv/mt-install.json` stores the hashes of `pyproject.toml` and the constraints. `Start.bat` asks to run setup when `.venv` is missing or broken, or when those hashes changed. With `-NoPause` it stops with a message instead.
- **Sync-folder warning** for Google Drive, OneDrive and Dropbox paths.
- **Found on this PC:** a stray extensionless file `C:\Windows\System32\py` shadowed `py.exe`, so the first fresh run found no Python. The launcher now accepts only `.exe`, `.cmd` and `.bat` commands named `py`.

Evidence:
- New `test_install_launcher.py`: **6 passed**. It covers the BOM; missing `py` with the sync warning and log; classic, Install Manager and escaped-JSON listings; no suitable runtime; a broken `.venv` kept and rebuilt; Start detecting a changed `pyproject.toml`; and pip cause messages.
- Real runs in a fresh project copy, `output/install-check/app`, using the real `py`:

  | Run | Result |
  |---|---|
  | Fresh install | Exit 0 in 935 s. Most of that was downloading about 230 MB at 140–490 kB/s. Python 3.14.1 was selected, pinned versions were installed, `pip check` passed and the smoke test passed. |
  | Start, current | Exit 0, 7 s |
  | Re-run Install | Reused `.venv`; exit 0, 35 s |
  | Start after editing `pyproject.toml` | Stopped with "โค้ดถูกอัปเดต…" and the instruction to run Install.bat |
  | `python.exe` removed from `.venv` | Renamed and rebuilt; exit 0, 135 s |
  | Start after the repair | Exit 0 |

  The copy (1.66 GB) was deleted afterwards at the owner's request.
- Not verified: the interactive "Enter = install now" path of Start.bat (only the `-NoPause` stop was run), and a PC without `py` (covered by a stubbed test only). The owner's own root `.venv` was not touched; its first Start will ask once to record the install.

## 2026-12-01 — About dialog: developer, version, release time, text manual

Owner request: a modal About screen showing the developer, a user-manual button that opens a text file, the software version and the release date-time ("เวลาที่ออกรุ่นนี้").

- `about_ui.AboutDialog` is modal and shows ผู้พัฒนา (MT (Masteriii)), เวอร์ชัน (from `engine/pyproject.toml`), ออกรุ่นเมื่อ and a button "เปิดคู่มือการใช้งาน (ไฟล์ข้อความ)".
- ออกรุ่นเมื่อ comes from `release.RELEASED` (YYYY-MM-DD HH:MM), set by hand before each shared ZIP (step 2 of `docs/user/SHARE_WITH_OTHERS_TH.md`). It is not in `pyproject.toml`, so changing it does not make Start.bat reinstall. An unreadable value shows ไม่ทราบ.
- The button opens `docs/user/USER_MANUAL_TH.md` (owner's choice: the full manual) in Notepad on Windows; a missing file shows a Thai warning.

Tests: new `test_about_dialog.py` (4). The version test in `test_ui_audit_fixes.py` now reads the version field. The dialog was rendered with Windows fonts and the Thai Qt translator (`output/about-20261201/about-thai.png`) and reviewed; the Close button reads ปิด. Notepad was opened once for real with the manual and closed.

## 2026-12-01 — Follow the Windows light/dark theme

Owner request: the program should use the theme set in the OS.

- Qt 6.11 already uses the `windows11` style, which follows the Windows light/dark setting and live switches. The program sets no style, palette or colour scheme of its own.
- Rendering the main window in dark mode showed one problem: the original-sheet preview stayed a fixed light grey (`#E8E8E8`). It now uses `ProofCanvas.THEME`: `#E8E8E8` on a light palette, `#2B2B2B` on a dark one, with the theme's placeholder-text colour.
- Unchanged on purpose: user-chosen proof backgrounds (white, black, checker, custom) and overlay colours drawn on images (guides, selections), which must look the same in both themes.

Tests: new `test_os_theme.py` (3). `test_ui_audit_fixes.py` now expects the theme panel. Rendered with Windows fonts in light, dark and a live light→dark switch (`output/theme-20261201/`) and reviewed. Not checked: every secondary dialog in dark mode with real sheets loaded (mask editor, compare, canvas export).

## 2026-12-10 — Launcher review for a PC with Python Install Manager

Owner request: check the install and start scripts for another PC that has `py` (Python Install Manager). Reviewed by reading the code; the owner asked not to run installs for reviews. (An earlier ZIP install in a Thai-named, internet-marked folder had already passed in 146 s before that request.)

Changes from the review:
1. `Start.bat` opens the program with `pythonw.exe` through `Start-DesktopWindow` and lets its console close, so closing the console no longer closes the program. If the program exits non-zero within 3 s, the console stays with the error text; stderr is kept in `logs/desktop-*.log` (last 5).
2. "No usable Python" now also suggests `py install 3.14` for Install Manager users. The script still installs nothing itself.
3. The sharing guide tells recipients to Unblock the ZIP, or to use More info → Run anyway, and to send `logs/desktop-*.log` if the program does not open.

Tests: `test_install_launcher.py` 8 (new: detached start keeps running, early crash shows the error and log; the no-runtime message names `py install`).
Not verified: a real double-click of Start.bat in Explorer (SmartScreen prompt, console closing). The detached launch was checked with a stand-in Python process, not the GUI.

## 2026-12-16 — Phase 1: protect unsaved work, show unexpected errors

Owner request: start phase 1 of the feature review (lost-work protections before new features).

1. **Recovery copies** (`recovery.py`). Two seconds after a project change, the window writes a copy to `%APPDATA%\MTLineSticker\recovery`, never to the project file. Saving or discarding removes it. At start, work left by a program that is gone is offered: restore, delete (confirmed) or later. A lock keeps a second open window from offering work still in use. If the project file was saved after the copy, or its folder is gone, the restored project asks for a new file.
2. **Approval warning.** A whole-sheet run now says how many approved stickers would return to unreviewed, and points to ทำต่อที่ค้าง. Reprocessing one chosen sticker is unchanged.
3. **Unexpected errors** (`problem_report.py`). Uncaught exceptions, including those in worker threads, go to `logs/errors.log` and show one Thai dialog per distinct error. แจ้งปัญหา… (Help and About) shows the same text to copy. Home paths are shortened to `~` and OpenRouter-style keys are masked. Nothing is sent. Native crashes go to `logs/crash.log`.

Tests: new `test_recovery.py` (11) and `test_problem_report.py` (6). Full suite: `463 passed, 10 skipped`. `output/phase1-20261216/e2e.py` runs the real `ui.main()` offscreen with private settings: work, hard kill, restart, click กู้งานคืน, approval still APPROVED, planned error shown, save, close, no copy left. The recovery, error and About dialogs were rendered with Windows fonts in light and dark and reviewed.

Not covered: strokes in the image editor before บันทึกเป็นฉบับใหม่; results of a batch run that had not finished; a real power cut; a visible on-screen run with a real sticker set.

## 2026-12-16 — OpenRouter settings window

Owner request: users must be able to set up OpenRouter easily (model, key).

- New window ตั้งค่า OpenRouter… (ชีต tab and Help): paste a key, pick a model from the live list of models that read images, see price and end date, test, save. The saved key is never displayed; only its last four characters.
- The key moves to `%APPDATA%\MTLineSticker\openrouter.toml` (plain text, outside the program folder). The old file in the program folder is still read; after saving, the user is asked whether to delete it.
- An AI run without a usable key or model offers this window before asking for consent. Off still makes no request.
- Service failures (401, 402, 404, 429, offline, error body, empty answer) are plain Thai. An error or empty answer is no longer shown as advice.

Found while testing:
1. `google/gemini-2.5-flash`, the model in the owner's file, has no provider left on OpenRouter (checked 2026-12-16). AI runs with it fail until another model is chosen.
2. This network has broken IPv6. Python waited 21 s for each of two addresses, so each request took about 42 s; `openrouter_client._connect` now tries IPv4 first (1–2 s). This may explain the hang recorded earlier for the live UI; not proven.
3. The first version crashed at interpreter shutdown in about 40% of runs after the model list had been loaded. The dialog is now deleted after use: 0 of 60 runs.

Tests: new `test_openrouter_settings.py` (30); `conftest.py` now isolates every test from the real key. Full suite: `493 passed, 10 skipped`. The window was rendered in light and dark with the live public model list and an invalid key, and reviewed. No request was made with the owner's key, and no image was sent. Not verified: a real key through the window, and review quality of the suggested models.

## 2026-12-17 — OpenRouter key in the program's own .env

Owner decision: every project on this PC keeps its key in its own `.env`, with the same name `OPENROUTER_API_KEY`. This replaces the `%APPDATA%` location above.

- The window saves `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` to `.env` in the program folder and keeps other lines. The folder is found from the program, not from the current folder.
- The Windows variable `OPENROUTER_API_KEY` is never read, not even as a fallback.
- `openrouter.toml` of earlier versions is read until `.env` has an entry; after saving, the user is asked whether to delete it.
- `.env` and `.env.*` are git-ignored; `.env.example` has no key. The ZIP command in the sharing guide copies named files only. Compressing the whole folder by hand would include the key.

Tests: full suite `500 passed, 10 skipped`. No request was made with a real key, and the owner's key file was not changed.

## 2026-12-17 — First live AI review, joined shadows and leftover warnings

**Live AI review.** On the owner's request, one sheet copy (No.2 sheet 5) was sent once through the window with `google/gemini-3.5-flash-lite`: consent asked, "No" started nothing, 3.0 s, $0.0005, count 8 correct, pixels identical to the run without AI. It answered "none detected, high confidence" although sheet colour was visibly left between the parts. One sheet and one model only.

**Local fix** (rules and limits in AI_HANDOFF.md). Compared old and new masks on 16 real sheets:

| Sheets | Result |
|---|---|
| No.2 sheet 5 | 4,030 px of leftover sheet colour removed |
| No.1 sheet 2 | holes in the caption "ยายอยู่" closed (169 px); they existed before this change. A first version of the new rule enlarged them and was corrected |
| Other 8 grandmother sheets | 0–155 scattered px changed, no patch above 9 px |
| เข้น้อย (grey, alpha and black sheets) | unchanged |

Leftover warning: 7 stickers on No.2 sheet 5, where small patches were seen. Two warnings on No.1 (sheet 1 #02 with 54 px; sheet 2 #02, whose caption has the sheet's colour) look like false alarms. A pinhole of 17 px in "เอนหลัง" on No.1 sheet 2 was there before and remains.

Tests: new `test_shadow_pockets.py` (6). Full suite: `506 passed, 10 skipped`. `desktop_e2e.py` on a copy of No.2: 26/26. Visual check: before/after of No.2 sheet 5 and the No.1 sheet 2 captions. Not covered: other sheet colours with a real set. Evidence: `output/pockets-20261217/`, `output/ai-live-20261217/`.

## 2026-12-17 — Settings kept in the program folder

Owner decision. Window settings moved from the registry to `settings/settings.ini`, recovery copies from `%APPDATA%` to `settings/recovery`; the folder is git-ignored. On first start the registry values are copied once and the registry is left as it was. Recovery copies left by an earlier version are still offered.

Checked on this PC: the output folder, advanced switch, splitter and canvas values were copied unchanged; the test-made file was then removed so the owner's first start copies again. Not covered: a program folder that cannot be written to.

`test_killed_program_leaves_work_that_can_be_restored` failed 4 of 12 repeats. Cause: `.venv\Scripts\python.exe` is only a launcher; the real program lived up to 0.9 s after it was killed and still held its lock. The same delay was measured with the previous code. The test now waits for the lock. Evidence for the window flow: `output/pockets-20261217/e2e-settings/`.

## 2026-12-17 — Portable program folder (except .venv)

- **Copied folder ran the original's code.** `.venv` points to the folder it was installed from, so a copy on the same PC opened the original's code and settings. Reproduced with the old launcher in a copy at a path with Thai letters and a space: settings were written in the original folder. With the new launcher they are written in the copy.
- Output folder and recovery project path are stored relative to the program folder when inside it. A recovery copy also finds pictures that did not move with the folder.

Not covered: another PC, and a fresh `.venv` installation (read only, not run).

Full suite: `513 passed, 10 skipped`. `desktop_e2e.py` on a copy of No.2: 26/26 (`output/pockets-20261217/e2e-portable/`). In one earlier run two `test_problem_report.py` tests failed: they waited only 150 ms. Slowing the log write by 200 ms reproduced both failures; the tests now wait for the result.

## 2026-12-27 — Team review, group 1 fixes

Four read-only reviewers (settings change, engine, workflow and manual, install and maintenance). Reproduced here before fixing:
- One mouse-wheel step over the sheet-style list in the defaults tab made all 5 sheets of a finished project STALE.
- A synthetic white sheet: the die-cut border and white eyes were cut away, status ok (0 opaque white pixels, 17,612 on magenta).
- Touching stickers: 2 regions of 4 faces each, status ok, because the expected count was 0.

Fixed: focus-only wheel on lists; STALE only when render keys change; new sheets expect 8 (setting); light sheets blocked in Unframed; confirmation before reset and copy to other sheets; Thai text in system details; export folders named by date and time; launcher pins setuptools, accepts Python 3.12–3.14 only, clears PYTHONHOME/PYTHONPATH/PYTHONSTARTUP, removes the install mark before pip, and the batch files pause when the script cannot run; unused ZIP builder removed.

Not covered: Grid sheets with white cells (manual says to check borders); setuptools pin and `--build-constraint` checked by reading and on this PC's pip 26.2.1 only, no fresh install was run.

Full suite: `523 passed, 10 skipped, 1 failed` (11 min). The failure, `test_desktop_opens_detached_and_reports_an_early_crash`, is unchanged code (`Start-DesktopWindow`); it then passed 19 of 20 runs alone. The same 3-second window can miss a slow crash for users; fixing it needs a ready signal from the program (open). `desktop_e2e.py` on a copy of No.2: 26/26.
