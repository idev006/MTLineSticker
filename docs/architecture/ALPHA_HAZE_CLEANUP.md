# Conservative alpha haze inspection and cleanup — 2026-09-24

## Problem and delivery contract

AI-generated RGBA sheets can have low-opacity background haze. Existing Auto deliberately preserves alpha; presence of an alpha channel is not proof of clean transparency. User authorized team analysis, design and implementation. Keep originals, old results, frame detection/count safety, native UI, per-sheet/frame settings and paired outputs intact.

## Algorithm and boundaries

Pure headless alpha_haze module operates on the cropped frame before alpha trimming. Inspect possible haze even when cleanup is off. Opt-in alpha_haze_cleanup defaults false; alpha_haze_threshold defaults 48 (1–96), alpha_haze_guard defaults 2 source px (1–12). Never escalate thresholds automatically. Apply only in Auto mode with existing alpha; Keep and Remove retain their existing semantics.

Require an opaque foreground core (alpha >=224, at least 64 pixels and 1% of crop); otherwise report insufficient evidence and do not modify. Guard every pixel above the selected threshold by the selected radius. Exclude existing frame-local Protect circles before four-connected flood selection from crop edges. Set only nonzero alpha at/below threshold in those reachable unguarded regions to zero. RGB, protected pixels and all other pixels remain byte-identical. Disconnected/enclosed haze and guarded fringe remain. All-low-alpha pictures are not inferred to be empty backgrounds.

Candidate masks are heuristics: detached translucent decorations can be indistinguishable from haze. Warn before use; Protect and source-coordinate comparison remain necessary. No automatic visual approval, no claim to fix connected frame-colored artwork or recover clipped source detail. Fully transparent/opaque/RGB sources are safe no-ops.

## Integration / acceptance

Shared engine pass feeds batch, preview, single reprocess and natural/prepared pairs. Reports contain status, possible candidate count, removed count, remaining low-alpha count and warning. Preflight reports possible haze without changing count validation. Native settings use existing project/preset scope and source-bound Protect. Preview exposes the report beside existing linked source comparison.

Acceptance: meaningful synthetic negatives (white outline, antialias edge, protected translucent art, enclosed holes, diagonal-only connectivity, no opaque core), exact disabled/Keep parity, no source mutation or RGB edits, idempotence, strict config migration, scope/persistence, preview/export and serial/parallel parity. Inspect the attached 6-frame image and only the already-authorized single BIIIGBEE 05 source, with expected 6/10 unchanged. This is not a full set 05 batch audit; sets 06–07 remain out of scope. New output directories only. Update Thai Markdown and generated HTML; no installer build requested.
