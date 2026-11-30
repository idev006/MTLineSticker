# Manual sticker mask editing

2026-09-08. Deliver headless mask session → Qt adapter → regression/visual QA.

- Input is an existing exported sticker. RGB stays unchanged; edits change alpha only.
- Wand uses seed-color Euclidean RGB tolerance and 4-connected selection, bounded by visible pixels. Preview selected region before Apply erase; no global color deletion.
- Erase/restore brush uses original image alpha, with one undo record per stroke. Restore cannot recreate pixels already absent in the initial engine output.
- Undo/redo bounded to 50 snapshots; cancel leaves exports unchanged.
- Save validates a new PNG revision, stores original RGBA and alpha mask for reopening, then replaces one project output reference. Preserve prior render freshness, sibling outputs and prior files.
- Reprocessing from the sheet creates a new engine result without replaying manual edits. UI explains this before editor use.
- UI: Edit sticker pixels, wand/tolerance, preview/apply selection, erase/restore brush, size, pan, Ctrl-wheel, Fit/100%, proof colors, undo/redo, save/cancel.

```mermaid
sequenceDiagram
    actor User
    participant UI
    participant MaskSession
    participant Files
    participant Project
    User->>UI: Edit sticker pixels
    UI->>MaskSession: Open current output
    User->>UI: Select region / brush stroke
    UI->>MaskSession: Update alpha mask
    MaskSession-->>UI: Preview RGBA
    User->>UI: Save revision
    UI->>MaskSession: Save and validate
    MaskSession->>Files: New PNG + original + mask
    MaskSession-->>UI: Revision path
    UI->>Project: Replace selected output reference only
```

Post-process editing extension: direct Edit image card action. Shared history now snapshots RGB and alpha; connected selection can replace solid RGB while preserving alpha. Save stores edited PNG plus baseline, reopening keeps replaced colors. Optional replacement preview precedes Apply color. No sheet-level color rules or shading-preserving mode in this increment.

Click audit: selection coordinates map viewport → scene → image item. Select/brush use crosshair without hand-drag; Pan owns hand-drag. Each click reports source RGB/alpha or transparent/outside reason. Tolerance reselects last seed immediately; clear/apply/undo/brush invalidate seed. Actual viewport mouse regression covers zoom 121%, 301%, 800%, centered/scrolled views, preview and Apply color. Original user click failure not reproduced; do not claim a proven coordinate defect.

## Explicit color workflow (2026-09-08)
Plan: explicit operation → pick source pixel → choose connected/all scope → target color or transparent → preview → apply → revision. Replace defaults to connected region and preserves alpha. Remove maps selected alpha to zero while preserving RGB. Source panel displays sampled color, not proof background. Preview does not mutate pixels/history. Changing operation clears pending selection; brush remains separate. Two scopes ship: connected region and all matching visible pixels in this sticker; manual brush handles local refinements. Sheet processing remains background-guidance based, with no new batch color-rule schema in this increment. Acceptance: disconnected regions only selected in explicit all mode, preview equals applied result, undo works, transparent clicks rejected, source/target labels unambiguous.

Paint plan: headless stroke with source-over RGB/alpha composition, diameter 1–100 image px, opacity 0–100, hardness 0–100, alpha lock on by default. Coverage union per stroke prevents extra opacity from duplicate mouse events; separate strokes build color. One checkpoint per press/release. Cursor ring follows zoom. Paint color chooser and image eyedropper. Existing revision persistence stores painted RGBA; no pressure sensitivity in this version.
