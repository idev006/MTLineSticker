# Team advenger improvement increment — 2026-10-22

User authorized analysis, design and implementation. Preserve existing uncommitted work and source artwork. Reuse completed QA/release and UX agent findings, inspect changes, run integration tests. Engine agent unavailable due usage limit; root covers engine verification, not an independent engine review.

Acceptance:
- Public production pipeline rejects published destination before mutation, across modes; no automatic deletion of prior final files. New runs and unpublished preflight metadata remain supported.
- Linked Preview Fit remains responsive on resize; manual zoom remains manual. Review controls fit 1024px window, explicitly describe cyan-only candidates and cannot imply clean output when count is zero. Overlay stays read-only.
- Official verifier supports fixed_inset with independently asserted crop geometry (linked and separate sides), retains exact source/trim/canvas/hash checks, writes evidence only to a new directory. Validate real CHAICHAT fixed11 without reprocessing originals.
- Full tests and current real fixture verification, native preview proof, Thai manual MD+HTML, QA evidence. No new image reconstruction and no automatic frame-color removal. Release rebuild deferred; previous ZIP remains unchanged.
Rollback: revert only this increment's guard/UI/verifier changes, preserving earlier dirty work; no resetting entire checkout.
