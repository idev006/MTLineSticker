# Workflow and control review — 2026-09-08

## Findings and implementation scope
The batch workbench is sheet-led, but settings were undifferentiated spin boxes. Scope 0 was cryptic, manual modes were hidden in a dropdown, and unused brush/tolerance settings remained enabled. Implement bounded numeric sliders with exact input, grouped settings, explicit scope text, visible exclusive manual modes, contextual enabled controls and workflow guidance. Keep immutable outputs and engine services unchanged.

## Workflow and use cases
| Use case | Steps | Result / boundary |
|---|---|---|
| New batch | Import → select sheet → defaults/sheet settings → pick background → Run selected/all | Parallel sheet outputs; independent failure |
| Correct one sticker | Select result → frame overrides → Preview → Reprocess | One new output reference; siblings preserved |
| Remove enclosed background | Edit pixels → select region → preview red mask → Apply erase → Save revision | Alpha-only edit; original preserved |
| Fine correction | Erase/Restore → Undo/Redo → inspect colors → Save | Restore limited to editor baseline |
| Continue later | Save project → Open project | Config hierarchy and latest references restored |
| Reprocess edited image | Return to engine render | Manual mask is NOT replayed; old revision remains |

## Control contract
- Background tolerance/softness: slider + exact numeric input; 0–255 common range, preserve larger existing config values without clamping on load.
- Inset: 0–100 source px common slider range; margin 0–150 canvas px. Engine validation remains authoritative.
- Clean white edge strength: 0–100%, 0 off; radius 1–5 source px disabled when strength is zero.
- Boolean removal: checkbox. Sheet/frame index and workers: spin boxes (discrete identities/counts).
- Mask modes: exclusive radio buttons (select/erase/restore/pan); tolerance active only for selection, radius only for brushes.
- Sliders commit after drag release; spin input commits on Enter/focus loss. Ignore wheel unless explicitly focused, to avoid changing values while scrolling the inspector.
- No range slider: no independently editable lower/upper-bound engine parameter exists. Do not reinterpret tolerance+softness as arbitrary endpoints.
- All numeric controls have accessible names and units where applicable. Preview stays explicit; parameter changes never start an expensive engine render.

## Visual plan
Keep batch splitter and tabs. Group inspector by Background → Crop & canvas → Edge cleanup. Existing palette: paper #EEF3F8, ink #203047, muted #607087, action #255FAD, divider #D4DFEB. Segoe UI for controls/headings; numeric values in fixed-width fields. Signature is a persistent workflow instruction tied to sheet status, not decoration. Preserve proof colors separately from workspace styling.

## Pipeline
```mermaid
flowchart LR
  Import --> Configure --> Run --> Inspect
  Inspect -->|parameter correction| Preview --> Reprocess --> Inspect
  Inspect -->|local pixel correction| Mask --> Validate --> Revision
  Inspect --> SaveProject
  Revision --> SaveProject
```

## Verification
Control signal synchronization, silent config loading, legacy numeric values, contextual enablement and keyboard behavior; engine regression; native screenshots at compact/wide sizes. Remote OS execution remains unverified.

References: https://doc.qt.io/qt-6/qslider.html and https://doc.qt.io/qt-6/qtwidgets-widgets-sliders-example.html (Qt primary documentation).

Header density revision: remove redundant large in-window title and workflow subtitle; move import/project/run/export controls into one native toolbar with separators. Keep window title, tabs and status guidance. Reduce central margins to 8/6 px so image workspace starts directly below toolbar.

OS-theme revision: platform-default Qt style/palette/font replaces application QSS. No forced Fusion or Windows style; use the platform plugin default. Bold headings inherit system font. Only image proof backgrounds and sampled-color swatches retain explicit colors.

Application locale is explicitly C (ASCII digits 0–9, dot decimal, no grouping), configured before QApplication and before workbench construction. This is independent of system style/font/palette.
