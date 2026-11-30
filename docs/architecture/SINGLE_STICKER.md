# Single-sticker preview and reprocessing

2026-09-07. Plan: shared headless rendering first → result freshness contracts → UI actions → regression and native UI verification.

- Preview renders only the selected frame using defaults → sheet → frame settings. It returns an in-memory image; no result file or project output reference is changed. Display previous result and new preview side by side.
- Reprocess renders/validates one frame, writes a unique revision, then replaces only that frame's output reference. Require an existing complete sheet output list to preserve stable indexing; Preview works before first full run.
- Each output carries a render-key derived from effective config and source hash. Full runs populate all keys. After a single replacement, only declare sheet COMPLETED if every output matches current settings. Legacy project files without keys are conservative (stale until rebuilt).
- Invalid frame, changed source, cancelled task or failed validation must not replace output references. UI work runs off the main thread; disable edits while rendering. Native image inspection remains read-only.
- UI: choose Edit sticker properties → change values → Preview this sticker / Reprocess this sticker. A successful preview is not QA approval. Old PNGs remain available.

```mermaid
sequenceDiagram
    actor User
    participant UI
    participant Worker
    participant Engine
    participant Project
    User->>UI: Select sticker and edit properties
    UI->>Worker: Snapshot config + frame + action
    Worker->>Engine: Verify source, detect frames, render selected crop
    Engine-->>Worker: RGBA + render key
    alt Preview
        Worker-->>UI: In-memory image
        UI-->>User: Previous / preview comparison
    else Reprocess
        Worker->>Worker: Save unique PNG and validate
        Worker-->>UI: Output path + render key
        UI->>Project: Apply selected reference; check all freshness keys
        Project-->>UI: Completed or stale
    end
```

Clean edge (2026-09-08): optional strength 0–100, radius 1–5 source pixels. Fit background-to-white mixture only near transparent pixels and existing white outline. Preserve white and protected pixels; default off. This conservative white-outline mode does not repair arbitrary dark outlines. Shared engine runs before crop/resize; saved settings inherit per sheet/frame.
