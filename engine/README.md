# MT LINE Sticker Studio — Engine + Desktop

This directory is the canonical Python implementation for the MTLineSticker project.

Background guidance: `background.py` and `guidance_service.py` implement headless median sampling, scoped color hints, local enclosed-background seeds and protected marks. `guidance_ui.py` adapts those services to the Background picker dialog. Presets v2 store guidance and load v1 presets through migration. See [background guidance contract](../docs/architecture/BACKGROUND_GUIDANCE.md).

Engine-first additions: `paths.py` owns path policy, `config.py` provides validated versioned JSON presets, and `options.py` defines UI-independent application options. Install base `./engine` for CLI/engines or add `[desktop]` for Qt. See [engine-first architecture and cross-OS install guide](../docs/architecture/ENGINE_FIRST.md). Repository development uses the root `.venv`.

## Current source layout
- `src/line_sticker_pipeline/` — engine, pipeline, parallel runner, validator, packaging, job state, locking, CLI and PySide6 desktop UI
- `pyproject.toml` — package/dependency definition
- `tools/` — Windows run/test/build scripts

## Architecture
Current batch desktop: PySide6 -> QThread snapshot -> `run_project` bounded process workers -> StickerEngine -> technical checks -> immutable prepared/cut references -> reviewed collection export. The separate folder CLI uses ProductionPipeline, SQLite state and package staging; those facilities are not automatically shared by the batch workspace.

The UI contains no image-processing business logic; the engine remains reusable by CLI and future API adapters.

## Reliability model
- SHA-256 folder scanning/deduplication
- batch project state in JSON; separate folder-pipeline job state in SQLite
- folder-pipeline lock with stale-lock recovery (not a batch-project multi-user lock)
- configurable 1–32 workers
- batch cancellation at sheet boundaries; completed active sheets are retained and Resume pending skips completed jobs
- transactional final output
- technical validation before packaging
- Visual QA is mandatory and cannot be replaced by technical PASS

## Background-removal safety
The current engine uses border-connected background matting rather than destructive global threshold removal. Enclosed foreground pixels are preserved, transparent RGB is neutralized, and RGBA resizing uses premultiplied alpha to reduce color fringe.

## Desktop status
Entry point `line_sticker_pipeline.ui:main` opens `BatchWindow` (`batch_ui.py`); the former single-folder window was removed on 2026-11-30. All UI text is Thai: shared wording, status names, the Qt button translator and display-time translation of processing messages live in `thai_ui.py`. Engine messages, reports and project files stay English. Numbers use `QLocale.C`. Large dialogs are sized by `window_fit.py`. The F1 HTML pages are generated from `docs/user/*.md` by `user_docs.py`; a test fails when they drift.

Unframed processing: `unframed_detection.py` segments the sheet. It handles enclosed flat pockets and a drop-shadow rim within 6 px of the outside. `edge_unmix.py` removes sheet colour blended into the edge band, including the crop's outermost rows and off-line halo. Enclosed pockets under a drop shadow are deliberately left for manual editing, because colour cannot separate them from pink captions.

Evidence: full suite and an end-to-end function driver (26 steps, results in `docs/project/STUDIO_QA_REPORT.md`) on real sets คุณย่าของเรา No.1 and No.2. Visual approval of each sticker is still required. A fresh installer ZIP for the current source has not been built; the 0.3.1 ZIP predates this work.
