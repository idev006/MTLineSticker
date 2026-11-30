# Optional canvas preparation

User flow: process sheets → edit/inspect stickers → Prepare canvas → choose one sticker, selected sheets, or all enabled sheets with results → set dimensions/background/margin → preview → export new PNG set. Cancel or do not invoke the command to leave the normal workflow unchanged.

Scopes separate current results from COMPLETED sheets and previous results retained by non-COMPLETED sheets. Previous-result scopes show their latest sheet statuses and require an explicit checkbox before export. The preview remains available without opting in. A scope never silently mixes current and previous results.

This is a post-processing engine over the latest result PNGs, not a sheet reprocess. Manual edits remain intact. Trim transparent padding to the alpha bounding box; contain the artwork preserving aspect ratio and center on both axes. Default 370×320, transparent, 10 px minimum padding, Fit to safe area enabled (scales up or down). Solid background is composited with correct source-over alpha. Arbitrary dimensions are supported up to 4096 px per side; no claim that custom/opaque exports satisfy LINE requirements.

Safe-area invariant: `available = (canvas width − 2×padding, canvas height − 2×padding)` and `scale = min(available width/artwork width, available height/artwork height)`. Apply one scale factor to both axes, then center using integer floor on the leading side. Every side is at least the requested padding. One opposite pair reaches the padding; both pairs can reach it only when artwork and available area have the same aspect ratio. Preview displays final artwork dimensions and actual L/T/R/B padding; the export manifest records the same layout for every file.

Save/load independent JSON canvas presets. Export uses an immutable canvas-UUID directory and records source hashes, configuration and existing LINE-validator results in manifest.json. Invalid LINE dimensions/background are warnings, not failed general-purpose image exports. No project outputs/reviews are replaced. Preview and export share the same engine. Export runs off the UI thread; one image at a time bounds batch memory.

Tests: exact center placement, odd pixel rounding, landscape/portrait/square safe-area invariants, aspect fit, partial-alpha compositing, optional no-upscale behavior, transparent source, JSON validation/roundtrip, unchanged sources/manual pixels, duplicate source names and UI export selection.
