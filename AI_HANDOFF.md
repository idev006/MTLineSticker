# AI development handoff — MT LINE Sticker Studio

**Prepared:** 2026-11-30 (Asia/Bangkok)

**Inspected baseline:** `d1247dd` on `main`; confirm the current commit and worktree before continuing.

**Scope:** the Python sticker preparation application in `engine/`. This repository also contains sticker-set production documents and assets. Do not treat a set's creative approval as an Engine release decision.

## Start here

1. Read this file, [README](README.md), the [current Thai user manual](docs/user/USER_MANUAL_TH.md), [Batch workspace guide](docs/project/BATCH_WORKSPACE_GUIDE.md), and [latest QA entry](docs/project/STUDIO_QA_REPORT.md).
2. Inspect `git status --short --branch`, `git log -1 --oneline`, and any `AGENTS.md` before editing. Preserve unrelated changes and user artwork.
3. Use the repository-root `.venv`. On Windows, `Install.bat` sets up the application and `Start.bat` opens the Desktop. The installed Desktop entry point is `line_sticker_pipeline.ui:main`, which constructs `BatchWindow`.
4. Reproduce the requested behavior with a focused test, change the owning layer, then run focused and full regression. Record exact commands and counts in the QA report when behavior changes.

## Current implementation map

| Concern | Owner |
|---|---|
| Desktop toolbar, selection, preflight, review cards and result details | `engine/src/line_sticker_pipeline/batch_ui.py` |
| Project state, overrides, review freshness, per-sheet scheduling and cancellation | `engine/src/line_sticker_pipeline/batch_project.py` |
| Sheet analysis, crop/background/mask processing and paired outputs | `engine/src/line_sticker_pipeline/engine.py`, `unframed_detection.py`, `sheet_preflight.py` |
| Unframed mask application and sheet-colour edge unmix (shared by Run and Preview) | `engine/src/line_sticker_pipeline/edge_unmix.py` |
| Lossless PNG writing for every sticker output | `engine/src/line_sticker_pipeline/png_io.py` (pixel parity oracle for frame cleanup: `engine/tests/frame_cleanup_reference.py`) |
| Reviewed collection export gate | `engine/src/line_sticker_pipeline/review_export.py` |
| Optional canvas export UI and renderer | `engine/src/line_sticker_pipeline/canvas_ui.py`, `canvas.py` |
| Optional OpenRouter advisory | `engine/src/line_sticker_pipeline/openrouter_client.py` |
| Saved-project CLI and source installer | `engine/src/line_sticker_pipeline/batch_cli.py`, `tools/build_source_installer.py` |

Batch processing copies a project snapshot into a Qt worker, then dispatches enabled sheets through bounded spawned process workers. Each sheet has independent settings and a unique job/run output directory. The Engine owns segmentation and pixel decisions; OpenRouter advice never edits masks or pixels. The UI must not bypass local count, overlap, source-hash or Inspect-to-Run mask gates.

## User-visible behavior at the inspected baseline

- **Run selected** runs highlighted **and enabled** rows. **Run all** runs every enabled row, including `COMPLETED`; a successful rerun creates new output references and clears prior review approvals. Manual edits trigger a warning before reprocessing.
- **Retry failed** targets enabled `FAILED` rows. **Resume pending** targets enabled `READY`, `STALE`, `CANCELLED` and `INTERRUPTED` rows; it skips `FAILED` and `COMPLETED`. **Cancel** stops dispatching new sheets while active sheets finish.
- **Add folder** previews recursively found images; output-folder images, duplicate content and already imported paths start unchecked. **Remove selected** confirms removal of project rows and does not delete source/output files.
- Results have a show/hide control for system analysis and OpenRouter advice. These details are advisory and presentation only.
- **Export reviewed PNGs** requires every enabled sheet's latest state to be `COMPLETED`, synchronized prepared/cut outputs, current source hash and `APPROVED` review for every frame. A failed/stale/cancelled sheet can retain older files, but those files cannot pass the reviewed export gate as current work.
- **Prepare canvas** separates current results from retained previous results. A previous-result scope can be previewed, but exporting it requires an explicit checkbox. It creates a separate PNG set and does not replace project outputs or reviews.

## Evidence and release state

| Gate | Status | Evidence / limit |
|---|---|---|
| Focused toolbar/review tests | **PASS** | `16 passed` on 2026-11-30 with `test_run_selected_ui.py`, `test_toolbar_safety_ui.py`, `test_review_export.py`. |
| Engine test suite | **PASS after U4 and Unframed edge fixes** | `409 passed, 10 skipped` from `.venv\Scripts\python.exe -m pytest engine/tests -q` on 2026-11-30 (UI audit B1–B4, U1–U3, Thai UI); see the latest QA report. UI text is Thai via `thai_ui.py`; keep engine messages English and add Thai display text there. After editing `docs/user/*.md`, regenerate the F1 HTML with `python -m line_sticker_pipeline.user_docs` (a test enforces it). The ten skipped cases are not claimed as verified. |
| Cutting speed / pixel parity | **PASS (technical)** | PNG level-6 writer, single frame-color measurement, vectorized cleanup and `min(4, CPUs-1)` default Parallel sheets. 160 real outputs were pixel-identical to `e80da01`; 10 real sheets took 23.4 s instead of 38.6 s on 1 worker, and 9.9 s on the new default of 4 versus 21.9 s on the old default of 2. Default Batch (`inner_edge`) does not use the legacy frame cleanup. A real คุณย่าของเรา No.1 Batch run was pixel-identical to the old code and the 2026-11-29 delivery, with about 50% less CPU. A pre-existing pink fringe on the white edge remains (see QA addendum). |
| Unframed edge fringe (magenta sheets) | **PASS (technical) + partial visual review** | `edge_unmix.py` (setting `unframed_edge_unmix`, default on). คุณย่าของเรา No.1: tinted edge pixels reduced 96.7% in cut and 93.8% in prepared images, interior unchanged. The enclosed magenta pockets (sheet 5 #07/#08) are fixed by the strict pocket rule in `unframed_detection.py`, while near-magenta captions are kept. Previously inspected Unframed sheets need a new Inspect. |
| Native interactive Desktop layout/Thai typography | **NOT RUN for this handoff** | Prior offscreen evidence could not establish interactive typography. Test on the target Windows Desktop before release. |
| Live OpenRouter UI round-trip | **BLOCKED by missing conclusive evidence** | Earlier UI live attempt did not return a result. Deterministic mock/consent tests and separate Engine-level synthetic calls exist; they do not prove a live UI round-trip. |
| Fresh installer for current source | **NOT RUN** | Existing `output/releases/MT-Line-Sticker-Studio-0.3.1-Windows-Setup.zip` is dated 2026-09-23, before later workflow changes. Do not present it as containing this source revision. |
| Human approval of all real sticker artwork | **NOT RUN for this handoff** | Technical PASS and PNG creation never equal visual approval. |

Useful commands from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest engine/tests/test_run_selected_ui.py engine/tests/test_toolbar_safety_ui.py engine/tests/test_review_export.py -q
.\.venv\Scripts\python.exe -m pytest engine/tests -q
.\.venv\Scripts\python.exe -m line_sticker_pipeline.batch_cli --help
```

For a saved project, the batch CLI accepts `PROJECT.json OUTPUT_FOLDER [--workers N] [--resume] [--save-project PATH]`. `--resume` excludes failed sheets. Use a destination outside every selected source folder; the path policy rejects overlaps. No test should write into an existing user's export directory.

## Open work and known boundaries

1. `UI-INTEGRATION-QA` remains open in [Kanban](docs/project/STUDIO_KANBAN.md): broader active-window parity/privacy/real-source coverage, conclusive live consent-path evidence if needed, and native interactive Desktop review. Use synthetic artwork for provider tests unless the user explicitly authorizes real-source transmission.
2. Unframed candidate-mask editing before committing a sheet remains backlog. Low-confidence, overlapping or count-mismatched analysis must fail closed; an AI count suggestion is not authority to force an export.
3. The historical `2.png` case for เข้น้อยกลับบ้านครั้งแรก remained safely blocked at 7/8 in the last recorded QA. Investigate with source evidence rather than relaxing expected count or overlap guards.
4. Earlier user-reported sheets included `G:\My Drive\tee\BIIIGBEE-LINESTICKERS\BIIIGBEE-ครูน่ารัก 1` and `G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.1\3.png` / `5.png`. These are user data outside Git. Do not assume they are available on another machine or claim visual correctness without rerunning exact sources and reviewing outputs.
5. Several dated architecture/QA pages preserve historical plans and old test counts. In particular, early `UNFRAMED_SHEET_ANALYSIS.md` and `STUDIO_SAFETY_WORKFLOW.md` text is not a current feature inventory. Use the current source, latest manual/QA entry and targeted tests to resolve discrepancies; update historical pages only with clear dated addenda.

## Workspace and safety boundaries

- At handoff preparation, `preset.json` and `sets/SET-001-EVERYDAY-ADMIN/New folder/` were untracked local files. They were not part of the prior push; inspect before touching them. `results/`, `sets/*/out/`, `output/` and `openrouter.toml` are ignored local data/artifacts.
- Keep source sheets immutable, preserve earlier output revisions, and use fresh temporary/output directories for tests. Never commit provider keys, user images or generated result folders by a broad `git add .`.
- If the task changes AI mode or network behavior, preserve per-run consent in the Desktop. `off` must not make a provider request. Advice must remain visibly separate from deterministic safety decisions.
- When publishing, fetch and inspect `origin/main` first. It advanced substantially during the previous delivery. Integrate without force pushing, stage explicit paths, and report the exact commit and test evidence.

## Short prompt to give the next AI

> Continue the MTLineSticker Desktop application from the current repository `main`. Read `AI_HANDOFF.md` first, then inspect Git status, the current code and latest QA evidence. Preserve my source images, previous results and untracked files. Use the repository-root `.venv`, reproduce the specific task I give you, run targeted and relevant regression tests, and distinguish technical PASS from visual approval and release readiness. Tell me the exact files, tests and remaining limits when finished.
