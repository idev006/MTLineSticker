# Pen selection — 2026-09-25

Scope: post-process pixel editor. Click creates corner anchors; drag creates symmetric cubic Bezier handles. Enter closes path into the existing selection; Escape cancels, Backspace removes the last anchor. Selection supports replace/add/subtract/intersect, inward feather, invert and undo/redo. Pixels remain unchanged until an explicit pixel operation. Invert protects the enclosed artwork when erasing outside it; this is not the separate source-sheet Protect guidance system.

Headless curve flattening (adaptive de Casteljau, tolerance 0.25 pixel, bounded depth) feeds existing polygon rasterization. UI renders cubic paths and handles in image coordinates. Reject invalid/degenerate paths before history mutation. Revisions preserve original files. Initial iteration excluded persistent vector paths and point/handle editing; the editing iteration below adds point/handle editing. Persistent vector paths and Photoshop feature parity remain outside this scope. Paths become raster selections at commit. No release rebuild in this task.

Acceptance: real curved geometry differs from straight polygons, selection-only preserves pixels, scoped erase/undo works, invalid paths leave history untouched, native mouse drag and Enter/Escape/Backspace work at different zoom levels. Update both manual formats.

## Editing iteration
Explicit Polygon/Bezier mode controls new nodes (switching preserves existing segments). Drag existing anchors to translate both handles; drag handle independently; Alt-click anchor converts to corner. Close via Ctrl-click first anchor or Make selection/Enter. Backspace removes latest node, Delete removes selected node. Draft Undo/Redo is independent of pixel history; preserve draft while panning, cancel explicitly. Bound paths to 1024 nodes. Existing selection operations and revision safety unchanged. No persistent vector project format or automatic contour tracing in this scope.


Persistence update: see CROP_RISK_AND_EDIT_STATE.md. Latest editable path and selection/feather are now saved per revision with image/state hashes. Earlier exclusions describe historical iterations. Multi-path libraries and automatic source-coordinate replay remain unsupported.


## Handle gestures and marching ants — 2026-09-25

Reference: Adobe Edit paths, https://helpx.adobe.com/photoshop/using/editing-paths.html (checked 2026-09-25). Photoshop distinguishes smooth and corner direction controls. Our explicit handle drag modes are Independent (existing default), Aligned (opposite direction, preserve other length) and Mirrored (equal opposite vector); this is a per-gesture option, not Photoshop per-anchor point types. Alt-drag overrides to independent. Alt-click one handle collapses only that handle; Alt-click anchor collapses both, Alt-drag anchor creates smooth handles. Preserve path/revision schema.

Display: raster selection gets cosmetic black/white animated dashed outline, generated from exact selected pixel cell edges including holes. Cache geometry; timer repaints only, stops when hidden/empty or animation disabled. Overlay never modifies image RGB/alpha; Pen draft stays a distinct editable line. The outline shows the binary selected region, not a Photoshop 50-percent feather isocontour. Tests: handle geometry/gestures/history, outline holes/single pixels, zoom, toggle/timer, pixel immutability and skip reasons.
