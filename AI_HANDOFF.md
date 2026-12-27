# AI development handoff — MT LINE Sticker Studio

**Updated:** 2026-12-27 (Asia/Bangkok)

**Baseline:** `main` at or after `3293ab0` (2026-12-27: settings in the program folder, portable folder, review safety fixes), plus the four guides listed below. Confirm the current commit and worktree before continuing.

**Scope:** the Python sticker preparation application in `engine/`. The repository also holds sticker-set production documents and assets. A set's creative approval is not an Engine release decision.

## Start here

1. Read this file, the [technical guide](docs/TECHNICAL_GUIDE.md) (Thai: data flow, files, settings, launcher, tests, release), and the most recent entries of the [QA report](docs/project/STUDIO_QA_REPORT.md). The user-facing guides are the [user manual](docs/user/USER_MANUAL_TH.md) (F1; start at "เริ่มใช้งานเร็ว" and "ข้อจำกัดที่รู้แล้ว"), the [install guide](docs/user/INSTALL_TH.md) and [sharing with others](docs/user/SHARE_WITH_OTHERS_TH.md).
2. Run `git status --short --branch` and `git log -1 --oneline` before editing. Preserve unrelated changes and user artwork.
3. Use the repository-root `.venv`. On Windows, `Install.bat` sets up the application and `Start.bat` opens the Desktop. The owner runs the program through `Start.bat` and does not want an installer built unless asked.
   - Setup (`engine/tools/studio_launcher.ps1`, [design](docs/architecture/INSTALL_WORKFLOW_DESIGN.md)) never installs Python. It needs the `py` command with a 64-bit Python 3.12–3.14 (`$MaxMinor`) and installs the versions pinned in `engine/constraints-windows.txt`; setuptools is pinned in `engine/build-constraints-windows.txt`. A handled failure exits 3; Start.bat/Install.bat pause on any other non-zero code, which means the script could not run.
   - It writes `.venv/mt-install.json`. `Start.bat` re-runs setup when `pyproject.toml` or the constraints change.
   - Keep the launcher UTF-8 **with BOM** (Windows PowerShell 5.1 Thai). Ask for `py` programs only: this PC has a stray extensionless `C:\Windows\System32\py`.
   - When adding or upgrading a dependency, update the constraints file. Test it with `Install.bat -Upgrade`, the suite and e2e.
4. Reproduce the requested behaviour, change the owning layer, then run focused tests and the full suite. Record exact commands and counts in the QA report when behaviour changes. Report technical PASS, visual review and release readiness separately.
5. The owner writes in Thai; reply in Thai.

## Implementation map

| Concern | Owner |
|---|---|
| Entry point (`Start.bat` → `line_sticker_pipeline.ui:main`), Qt Thai translator install, `--smoke-test` | `ui.py` |
| Main window: toolbar, sheet list, results cards, review state (incl. approve whole sheet), output folder (asked once per project), export gate UI and LINE set-count prompt | `batch_ui.py` |
| Settings panel grouping: tab, basic/advanced, sheet type per key; sheet-style presets ([design](docs/architecture/SETTINGS_UX_DESIGN.md)) | `settings_layout.py`, used by `batch_ui.SettingsForm` |
| Thai wording: status/tool names, Qt built-in button texts, `thai_message()` display translation of Engine messages, `wrapped_label` | `thai_ui.py` |
| Inspect dialog (counts, Unframed masks, switch-to-Unframed button) and scoped frame-colour deletion | `workflow_ui.py`, `sheet_preflight.py` (`unframed_suggestion`) |
| Image editor UI and session (selection, brushes, Pen path, texture pick, restore-from-source via `underlay/NN.png`, revisions) | `mask_editor_ui.py`, `mask_editor.py`, `paint.py` |
| Recovery copies of unsaved projects: one locked folder per window in `settings/recovery` (copies left in `%APPDATA%\MTLineSticker\recovery` by earlier versions are still offered), written 2 s after `mark_dirty()`, offered at start | `recovery.py`; used by `BatchWindow.enable_recovery()` / `offer_recovery()`, called only from `ui.main` |
| Uncaught errors: `sys.excepthook` + `threading.excepthook` → `logs/errors.log` + one Thai dialog per distinct error; problem report text; `faulthandler` → `logs/crash.log` | `problem_report.py` |
| About dialog (modal): developer, version from pyproject, release time = `release.RELEASED` (kept out of pyproject so it does not change the install fingerprint; set it before each shared ZIP), button opens `docs/user/USER_MANUAL_TH.md` in Notepad | `about_ui.py` |
| Preview / compare dialogs, background picker, sticker viewer, canvas export (LINE kinds sticker / main / tab, `line_validator`) | `sticker_task_ui.py`, `guidance_ui.py`, `inspection_ui.py`, `canvas_ui.py`, `canvas.py` |
| Dialog sizing to the screen | `window_fit.py` |
| Project state, overrides, review freshness, scheduling, cancellation | `batch_project.py` |
| Engine: crop, background, frame cleanup, paired outputs | `engine.py`, `frame_cleanup.py`, `paired_outputs.py`, `png_io.py` |
| Unframed segmentation (exterior, flat pockets, drop-shadow rim, protect and background marks, per-sheet switches) | `unframed_detection.py`; options built by `engine.unframed_options` |
| Unframed edge unmix (blend removal, outermost crop rows, off-line halo) | `edge_unmix.py` |
| Reviewed collection export | `review_export.py` |
| F1 manual HTML generated from Markdown | `user_docs.py` (`python -m line_sticker_pipeline.user_docs`; a test fails on drift) |
| Optional OpenRouter advisory; key and model storage (`.env` in the program folder, then `openrouter.toml` of earlier versions; never the Windows variable `OPENROUTER_API_KEY`); IPv4-first connection | `openrouter_client.py` |
| OpenRouter settings window (key, live model list, connection test) | `openrouter_ui.py`, opened by `BatchWindow.open_openrouter_settings()`; `openrouter_ready()` gates AI runs |
| Saved-project CLI | `batch_cli.py` |

Batch processing copies a project snapshot into a Qt worker and dispatches enabled sheets to spawned worker processes. The Engine owns segmentation and pixel decisions; OpenRouter advice never edits masks or pixels. The UI must not bypass the local count, overlap, source-hash or Inspect-to-Run gates.

## Conventions that are easy to break

- **UI text is Thai; internals stay English.**
  - Job statuses, review states, config keys, Engine messages, reports and project JSON stay English, so old projects load and tests stay stable.
  - Add Thai display text in `thai_ui.py`: a `STATUS_TEXT`/`TOOL_TEXT` entry, or a `_MESSAGES` pattern for an Engine message.
  - Combo boxes carry their key as item data; never compare `currentText()` with English.
- **Numbers:** the locale is `QLocale.C`, so digits are always 0–9. `test_thai_ui.py` fails if a Thai digit appears in UI source.
- **Qt translator:** `translate()` must return `None` for unknown text. Returning `''` blanks every unlisted Qt string.
- **Guides:** after editing `docs/user/USER_MANUAL_TH.md` or `STICKER_PROMPTS_TH.md`, regenerate the HTML (`python -m line_sticker_pipeline.user_docs`). Manual labels must match the Thai screen text; check a label exists in the source before naming it. The manual has one changelog ("มีอะไรใหม่") instead of dated headings. Install facts live in `INSTALL_TH.md`, internals in `docs/TECHNICAL_GUIDE.md`; keep all three in step when behaviour changes.
- **Tests and the user's settings:** `engine/tests/conftest.py` redirects QSettings to a per-test INI. New UI modules that create QSettings must be added to its `_UI_MODULES` list.
- **`project.update()` replaces job objects.** Re-fetch with `project.job(id)` after updating; stale references read old values.
- **Scripts that start batch processing need an `if __name__ == '__main__':` guard.** Spawned workers re-import the main script; without the guard the script runs again inside every worker.
- **Start.bat opens the program with `.venv\Scripts\pythonw.exe`** (`Start-DesktopWindow`), so the console closes and cannot take the program down. stderr goes to `logs/desktop-*.log` (last 5); a crash within 3 s is shown in the console. `-SmokeTest` still runs `python.exe` in the foreground.
- **Unsaved work:** every change to the project must call `mark_dirty()`; that is what starts the recovery copy. Windows made by tests or tools have no recovery, so they never write to the user's `settings/`. Window settings go through `app_settings.open_settings()` (`settings/settings.ini`); registry values of earlier versions are copied once and never changed.
- **No silent loss:** combo boxes in the main window are `FocusCombo` (wheel only when focused). `set_defaults`/`update` mark a sheet STALE only when its render keys change. New sheets get `expected_count` from the `expected_count` setting (default 8). Unframed sheets whose colour is within `NEAR_BACKGROUND` of white stop with status `light_background`.
- **Portable folder:** everything except `.venv` must keep working after the program folder is moved or copied. Store paths with `PathManager.to_portable()` / `from_portable()`. The launcher sets `PYTHONPATH` to its own `engine/src` (`Use-OwnCode`), because `.venv` remembers the folder it was installed from.
- **Dialogs with long lists:** call `deleteLater()` after `exec()`. A closed OpenRouter dialog kept until exit made Python crash at shutdown in about 40% of runs.
- **Testing slot errors:** use a real `exec()` loop. `QTest.qWait` re-raises slot exceptions in the test instead of passing them to `sys.excepthook`.
- **OS light/dark theme:** Qt's default `windows11` style follows the Windows setting, including live switches. Never call `setStyle`, `setPalette` or `setColorScheme` on the app (`test_os_theme.py` checks). Panels drawn by hand use the widget palette (see `ProofCanvas.THEME`); user-chosen proof backgrounds stay fixed.
- **New settings:** add the key to `settings_layout.LAYOUT` (tab, advanced, sheet type) and to the `names` dict in `SettingsForm`; the form asserts both match. Whole-sheet keys also go in `SHEET_SCOPED_CONFIG_FIELDS`.

## Unframed quality rules (measured, do not loosen without real-set evidence)

- **Near background:** max channel difference ≤ 72 from the sheet colour, connected to the border; exact is ≤ 16. A confident-foreground seal (> 110, dilated 1 px) protects captions.
- **Flat enclosed pockets:** at least 30 exact pixels, at least 60% exact, median ≤ 16. Near-magenta captions measured 4–30% exact, so they stay.
- **Drop-shadow rim:** a pixel equal to k × sheet colour (k 0.45–0.97, residual ≤ 22) is background only within 6 px of, and connected to, the outside background.
- **Joined shadow:** after all other rules, a shade of the sheet (also darker: k ≥ 0.35 with residual ≤ 16) is background when 4-connected to cleared background of ≥ 30 px, within 60 px. Runs only with both switches on and a sheet chroma ≥ 80: on a grey sheet every grey is k × sheet colour.
- **Caption areas:** an enclosed area ≥ 300 px with < 50% exact and < 75% exact-or-shade pixels is lettering; its exact pixels are not punched out and it never seeds the shadow rule. Measured: letters at most 40% / 56%, shaded pockets 46% / 96%. This also closed holes in "ยายอยู่" on No.1 sheet 2.
- **Leftover warning:** solid patches ≥ 50 px of the sheet colour or its shade are reported per sticker (`leftover_background`), never removed.
- **Isolated shaded pockets are deliberately NOT removed.** The rule was tried and erased part of a pink caption on คุณย่าของเรา No.1 sheet 2, because a pink caption on a magenta sheet is also k × sheet colour. They stay a manual edit; the manual says so.
- **Edge unmix:**
  - Only a 3 px band changes, and pixels outside the crop count as transparent.
  - A blend is removed when it lies on the line between the artwork colour and the sheet colour (residual ≤ 30).
  - Off-line halo (≤ 72 from the sheet, artwork behind it ≥ 160 from the sheet) is removed; pink artwork at the edge is protected.
- **User controls when artwork is cut:**
  - The restore-from-source brush needs `underlay/NN.png`. Outputs made before 2026-11-30 have none, so the tool is disabled for them.
  - Protect marks (sheet coordinates) force discs of radius ≥ 4 to foreground, and apply to whichever crop contains them.
  - Background marks (Unframed) turn the clicked connected area of sheet colour or its shade (never > 110 from the sheet) into background; protect wins. In Unframed mode every same-sheet mark is placed by position (`resolve_guidance(by_position=True)`); Grid still raises when a crop moved.
  - `unframed_pocket_cleanup` and `unframed_shadow_rim` are whole-sheet switches.
- **Grid vs Unframed:**
  - Grid mode on a frameless sheet can "complete" with rectangles that keep the sheet colour; this happened on No.2 sheets 3–5.
  - Simple geometric tests could not separate this from real framed sheets (green-framed เข้น้อย).
  - Inspect therefore always offers the switch when Unframed is confident. With equal counts it asks the user to look for printed frame lines.

## Evidence and release state (2026-12-27)

| Gate | Status | Evidence / limit |
|---|---|---|
| Engine test suite | **PASS** | `523 passed, 10 skipped` plus one timing-dependent launcher test (see QA report 2026-12-27) from `.venv\Scripts\python.exe -m pytest engine/tests -q`. The skips need private fixtures or a live OpenRouter call; they are not claimed as verified. |
| Every Desktop function, real sets | **PASS 26/26** | `engine\tools\desktop_e2e.py` on คุณย่าของเรา No.1 and No.2. It covers: import, Inspect / Unframed switch, run, cancel / resume / retry, preview, reprocess, editor, history, presets, background picker, scoped cleanup, save / open, blocked and full export (40 + 40), canvas export, help, about, and the close prompt. |
| Image editor tools | **PASS** | Every tool driven with real mouse events offscreen; manual pocket removal also done in the visible app on No.2. |
| Thai interface on screen | **PASS (rendered + live app)** | Real Windows renders in `output/ui-audit-20261130/thai-ui/`; the owner's app shows Thai menus, dialogs and Qt buttons. |
| Visual review, คุณย่าของเรา No.1 (40) | **Reviewed** | Edge fixes applied; a few faint dots may remain on sheet 5. |
| Visual review, คุณย่าของเรา No.2 (40) | **Reviewed, needs manual cleanup** | Sheets 1–4 clean. Sheet 5 (drop-shadow style): rim and joined shadows fixed (2026-12-17); small isolated shaded pockets remain and are reported for stickers 1, 2 and 4–8. |
| Other sheet colours (green, blue…) | **NOT RUN** | Only magenta and purple-magenta sheets were tested with real sets. |
| Live OpenRouter UI round-trip | **NOT CONCLUSIVE** | Mock / consent tests and Engine-level synthetic calls only. |
| Fresh install on another PC | **NOT RUN** | The launcher was reviewed by reading and tested on this PC; the setuptools build pin and `--build-constraint` path have not run on a clean machine. No ZIP is built (by request); the 0.3.1 ZIP of 2026-09 is obsolete. |
| Release time in About | `2026-12-17 08:45` | `release.RELEASED`; set it again before sharing this version. |
| Human approval of sticker artwork | **Owner's decision** | Technical PASS never equals visual approval. |

Useful commands, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest engine/tests -q
.\.venv\Scripts\python.exe engine\tools\desktop_e2e.py output\e2e-check "G:\My Drive\tee\MT-LINESTICKERS\คุณย่าของเรา No.2" 8
.\.venv\Scripts\python.exe -m line_sticker_pipeline.user_docs --check
.\.venv\Scripts\python.exe -m line_sticker_pipeline.ui --smoke-test
```

`desktop_e2e.py` copies the sources, deletes and recreates WORKDIR, and never touches the user's settings. For a saved project, `batch_cli` accepts `PROJECT.json OUTPUT_FOLDER [--workers N] [--resume] [--save-project PATH]`.

## Open work

From the team review of 2026-12-27 (group 1 is done in `3293ab0`); ask the owner before starting a group.

1. **Group 2 — speed and convenience.**
   - Keyboard shortcuts in the results view (approve / needs fix / next).
   - Review progress such as "อนุมัติ 5/8" per sheet.
   - A new project should start in the sheet style of the last project, not Grid.
   - Editor defaults.
   - Speed: 10–13 s per sheet; importing `openrouter_client` costs about 2.3 s even with AI off.
   - Launcher: the 3 s early-crash window. A slow PC that crashes later shows nothing. Needs a ready signal from the program.
2. **Group 3 — features.**
   - LINE package export from the UI (`packaging.py` exists but is not wired). Main/tab are currently made from the 370×320 image, and a manifest ends up inside the ZIP.
   - Set overview screen and chat-background preview.
   - Optional automatic white outline.
   - Restore an older revision.
3. **Group 4 — housekeeping.**
   - Manual cleanup is done (2026-12-27).
   - Move `.env` into `settings/`, which needs a migration.
   - Windows CI on Python 3.14.
   - Docs that are out of scope for the program.
   - Old scripts `engine/tools/build_windows.ps1` (PyInstaller), `run_desktop_windows.ps1` and `test_windows.ps1`.
4. **Engine quality.**
   - Grid mode leaves a sheet-colour fringe (`edge_spill_radius=0`).
   - Grid sheets with white cells are not stopped the way white Unframed sheets are.
   - `edge_review.py` only flags a cyan fringe.
5. **Isolated shaded pockets (No.2 sheet 5).** They are reported per sticker, and the user can click them away with a background mark. Automatic removal needs a signal beyond colour; do not reintroduce colour-only pocket removal.
6. **Test other sheet colours** (green, blue) with a real set before claiming the edge rules are general.
7. **Smaller items.**
   - Unframed region editing before commit (`UFS-REVIEW-UI`).
   - Status bar text after closing the editor without saving.
   - Untranslated rare project-file errors.
   - Conclusive live OpenRouter UI evidence (`UI-INTEGRATION-QA`).
   - The historical `2.png` of เข้น้อยกลับบ้านครั้งแรก stays blocked at 7 of 8. Investigate with source evidence; do not relax the guards.

## Workspace and safety boundaries

- `preset.json` and `sets/SET-001-EVERYDAY-ADMIN/New folder/` are the owner's untracked files; never stage or modify them. `output/`, `results/`, `sets/*/out/`, `settings/`, `.env` and `openrouter.toml` are ignored local data.
- Real sets live on Google Drive (`G:\My Drive\tee\MT-LINESTICKERS\…`). Copy them into `output/` before testing; never write into the owner's folders. The owner's chosen output root is in `settings/settings.ini` (before 2026-12-17: `HKCU\Software\MTDEV\BatchWorkspace`) and tests must not change either.
- Keep source sheets immutable and preserve earlier output revisions. Stage explicit paths only; never commit keys, user images or result folders.
- AI mode: `off` must not make a provider request; keep per-run consent and keep advice visibly separate from local safety decisions.
- Publishing: fetch `origin/main` first, integrate without force pushing, stage explicit paths, and report the exact commit and test evidence.

## Short prompt to give the next AI

> Continue the MTLineSticker Desktop application from the current repository `main`. Read `AI_HANDOFF.md` first, then check Git status, the current code and the latest QA entries. Reply in Thai. Preserve my source images, previous results and untracked files. Use the repository-root `.venv`, reproduce the task I give you on copies of my sheets, and run targeted tests, the full suite and `engine\tools\desktop_e2e.py` when behaviour changes. Distinguish technical PASS from visual approval. Tell me the exact files, tests and remaining limits when finished.
