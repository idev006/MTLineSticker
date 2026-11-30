# Selectable frame cutting — 2026-09-22

## Problem and acceptance
Green frame cleanup previously erased matching green lettering by treating matching edge pixels as a boundary and clearing scanline exteriors. Cutting must precede background removal and canvas placement. Never overwrite source sheets. Users select the method per sheet or sticker, and save it with the project/preset.

## Implemented methods
- `inner_edge`: measure four straight inner edges, then crop inward by `frame_clearance` (1–3 source pixels). No frame-color deletion inside that rectangle. Default for new desktop projects.
- `inner_connected`: same geometry, then remove only chromatic components connected to the measured outer rule or supported long straight perimeter rules. Restricted to the outer 12%, capped at 48 source pixels. White backing or transparent gaps isolate matching-color text. Explicit protected guidance disables this optional cleanup. It cannot guarantee protection when same-color artwork actually joins the frame. Gray/black residual cleanup is not implemented by this optional color pass.
- `fixed_inset`: crop each detected rectangle by `inner_border_crop`; no color cleanup. Zero retains the detected frame rectangle. Users must preview to avoid clipping artwork.
- `legacy_color`: retain existing inset and optional old color removal for compatibility; may erase matching artwork at the edge.

Old presets/projects retain legacy behavior until users choose a new method. Existing exports are not changed automatically. Direct EngineConfig/CLI defaults remain legacy for compatibility; new desktop projects choose inner_edge. Invalid method or clearance fails validation.

## Workflow / pipeline
Select sheet → choose frame method → adjust source-pixel clearance/inset → Preview selected sticker → inspect on dark, white and magenta proof backgrounds → Run selected → review both natural cut and prepared canvas → save project.

Detect full frame → measure/crop → optional connected-rule cleanup → preserve existing alpha or remove background → trim transparent bounds → save cut PNG → proportional canvas fit → save prepared PNG → QA/review.

Preview, single-sticker reprocessing, guidance coordinates and batch share `StickerEngine.crop_rect`. Reports record method, clearance and measured crop rectangle. If any side cannot be measured confidently, stop with an actionable error requesting Fixed inset and Preview; never silently switch to destructive color cleanup.

```mermaid
sequenceDiagram
    actor User
    participant UI
    participant Engine
    participant Geometry
    participant Outputs
    User->>UI: Choose method and clearance per sheet
    UI->>Engine: Preview or Run with saved configuration
    Engine->>Geometry: Detect rectangle and measure inner edge
    alt Four sides supported
        Geometry-->>Engine: Crop coordinates
        Engine->>Engine: Optional connected-rule cleanup and background step
        Engine->>Outputs: Cut PNG + proportional canvas PNG + report
        Outputs-->>UI: Review results
    else Ambiguous border
        Geometry-->>UI: Error: use Fixed inset and inspect preview
    end
```

## Limits / remaining work
Cropping removes geometric borders, not arbitrary detached background debris. Rounded corners, ragged spill and artwork touching a boundary may need manual pixel editing. Increasing clearance is not a universal solution: it can clip artwork. Real sample 06/11/19 lettering is visibly more complete than legacy output, but residual green/yellow fringe remains; these samples are not certified production-clean. Keep automated cleanup conservative rather than erase artwork to satisfy a QA score.

## Per-sheet tuning iteration — plan and acceptance
1. Add optional independent top/right/bottom/left crop values (source pixels). Linked mode retains existing settings; independent values replace fixed inset, or add to measured inner bounds after standard clearance. Reject empty crops.
2. Pass exact final crop bounds into connected cleanup so Preview, batch and guidance agree. Add hue tolerance and cleanup band controls, used only by connected cleanup.
3. Show full source frame with crop boundary and shaded discarded area in the read-only preview. This overlay never changes image pixels. Keep previous-result comparison and zoom/pan.
4. Use existing Background picker → Protect marks for local protection; protect only marked pixels rather than disabling all connected cleanup. Cropping cannot be undone by protection: user must inspect the boundary first. Existing stale-guidance validation stays active after changing crop coordinates.
5. Preserve project/preset compatibility, per-sheet/frame inheritance and defaults; validate with geometry, preview/persistence and native-control tests. No source overwrite or installer build.

### Implemented tuning contract
`crop_separate_sides` defaults false; crop_top/right/bottom/left default 0, validated integer 0–1000. For measured methods these add after standard clearance; for fixed/legacy they replace common inset. No silent empty-crop clamp. `frame_hue_tolerance` defaults 12 (0–45 OpenCV hue steps), `frame_cleanup_band` defaults 48 (1–48 source pixels, additionally capped at 12% of frame short side). These affect connected cleanup only.

Connected cleanup receives the same per-side offsets as cropping, seeds from the measured original frame, then maps its removal mask to the final crop. Local Protect circles now exclude marked pixels from that mask; this supersedes the earlier all-or-nothing protection behavior. Source-coordinate guidance mismatch remains an explicit error after a crop change.

Preview service returns source_frame and crop_bounds in frame-local source coordinates. UI adds scene overlays only, with resizable panes and zoom. No overlays are baked into PNG outputs. Native settings are grouped in tabs; target presets can now be saved and loaded for a sheet or frame.

2026-09-23 development addition: manual RGB picking and polygon allowed-delete regions are implemented as an explicit separate pass (`scoped_cleanup.py`), not a replacement for automatic frame hue measurement. Empty regions do nothing; source/crop mismatches fail. Existing Protect marks take precedence. The restriction applies to this pass, not to independent background/frame cleanup options. See STUDIO_SAFETY_WORKFLOW.md. Freehand/raster allowed-delete painting is not part of this increment.
