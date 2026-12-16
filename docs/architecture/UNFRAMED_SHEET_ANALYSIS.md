# Unframed sticker-sheet analysis — design and KPI

Status: TARGET; implementation must not be claimed until code, UI, and tests meet these gates.

## Observed gap

`StickerEngine.process_sheet()` currently obtains rectangles only from `detect_frame_diagnostics()`. `inspect_sheet()` shares that frame detector. The project requirements already call for deterministic color segmentation on flat backgrounds, but the production workflow has no analysis-mode contract or mask-review gate.

## Design

Add a strategy boundary before cropping: `grid` delegates unchanged to the frame detector; `unframed` estimates the dominant background from image borders, segments only connected background pixels, retains enclosed white die-cut contours as foreground, and returns the same ordered region records plus per-region masks/confidence. Keep detection, segmentation, and UI separate. An analysis result is immutable/source-hash-bound until the user accepts or edits it. Reuse existing crop, background, canvas, paired-output, batch, and QA services after acceptance.

Do not infer a fixed sticker count/layout from filename or sample dimensions. Optional expected count is a validation constraint only. Low confidence, overlap, bounds violations, or count mismatch block export and show preview/edit guidance. AI is an opt-in fallback only for unresolved cases, disabled by default; never send an image remotely without explicit user action.

## KPI / acceptance gates

| KPI | Gate | Measurement |
|---|---|---|
| Item completeness | Exact count; 0 missing or extra stickers | detected vs annotated truth; a whole-sticker miss/extra is a blocking defect, not a fractional tolerance |
| Segmentation area error | False-positive area and missed foreground area each <=5% of annotated sticker area | mask comparison against synthetic/approved annotated truth; report both rates, not only aggregate IoU |
| Background removal | <=5% of annotated exterior-background area remains in alpha, 0 protected interior pixels silently removed | alpha mask against annotated truth; protected-detail loss remains blocking |
| Bounds safety | 0 out-of-bounds, overlapping, or silently truncated regions | preflight invariants |
| Uncertainty safety | 100% low-confidence/count-mismatch cases blocked | negative integration tests |
| Grid regression | Existing test suite passes; grid outputs byte-identical on pinned fixtures | regression output hashes |
| Output compliance | 370x320 (or configured even dimensions <= LINE max), PNG, paired natural cut | independent output audit |
| Cost | $0 for default local path | assert no network client invocation in local mode |

The user's production tolerance is ±5% for measurable visual/pixel-area quality metrics. It does not relax integer sticker completeness, source preservation, output dimensions, bounds safety, or protected-detail loss. KPI thresholds remain provisional until more fixtures receive pixel annotations; synthetic pass does not establish real-world visual cleanliness.

## Rollout

Kanban cards: (1) document contracts and diagrams; (2) implement analyzer and synthetic tests; (3) add UI mode/preview/edit/accept and preset persistence; (4) real fixture audit; (5) full regression and update manuals if UI changes. WIP limit 2. Existing grid mode remains default and unchanged.

## Limitations

Connected or touching stickers may merge into one component; white outlines may be interrupted; similar background colors inside artwork can confuse segmentation; halo/fringe may remain. Such cases require mask correction or explicit opt-in AI fallback.


## OpenRouter assist modes

`ai_mode` is independent of local `analysis_mode`. Default is `off`.

- **Off:** never reads the key or makes a network request; local analysis only.
- **On:** sends a resized JPEG copy of each sheet to the model chosen in ตั้งค่า OpenRouter…; missing key or service errors fail the run visibly. The model may report count/likely clipping as advisory text. It never supplies or edits pixel masks.
- **Auto:** local processing runs first; call OpenRouter only when local analysis reports nonuniform/low-confidence borders, overlap, inferred grid geometry, or more than 500 ambiguous near-background pixels. If the API is unavailable, retain local output and add an `unavailable` warning.

A request sends image content outside the computer and may incur provider charges. UI labels disclose this; users must select On/Auto to enable calls. AI text is untrusted and is stored only in the sheet report. Local segmentation and accepted masks remain authoritative. The client records provider-reported token/cost usage when present and request latency; it never logs the API key. The opt-in live test sends only a synthetic 5×2 image. A single successful live call verifies connectivity and response contract, not sustained availability, billing accuracy, or performance across images/models.
