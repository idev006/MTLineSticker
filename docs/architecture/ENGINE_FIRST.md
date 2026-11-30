# Engine-first architecture — implementation contract

2026-09-07. User-directed scope: headless engines first, UI as adapter, portable paths, batch/parallel and reusable configuration.

## Dependencies
UI/CLI → configuration service + ProductionPipeline → scanner / parallel runner / StickerEngine / validators / packaging.
PathManager owns application/work path policy. Engines must never import Qt, CLI or UI. UI owns widgets and mapping values only; validation, persistence and image processing belong to shared services.

## This iteration acceptance
- E1: Central PathManager resolves user paths with pathlib, rejects overlapping input/output, names collision-safe sheet work folders, and chooses user config directory for Windows/macOS/Linux. No hardcoded drive or repository location in runtime code.
- E2: Versioned JSON presets persist every EngineConfig and PipelineOptions field. Reject unknown fields, unsupported versions, wrong types and invalid ranges before processing. Atomic file replacement; paths to input/output are deliberately not part of portable presets.
- E3: CLI supports --config and --save-config; explicit flags override loaded values, then defaults. Desktop save/load invokes the same service; no JSON/business validation in UI.
- E4: Existing batch process pool remains sheet-level spawn, deterministic output order independent of completion order. Verify multiple different sheets including identical filenames, serial/parallel equivalence and no UI import.
- E5: Base installation supports headless processing; desktop/test/build remain optional extras. Provide Windows/macOS/Linux install commands and CI matrix; local Windows success alone is not cross-OS certification.

## Sequence — shared preset service
```mermaid
sequenceDiagram
    actor User
    participant Adapter as CLI or UI
    participant Config as StudioConfig
    participant Paths as PathManager
    participant Engine as ProductionPipeline
    User->>Adapter: Load preset
    Adapter->>Config: load(path)
    Config->>Paths: resolve path
    Config->>Config: schema and value validation
    Config-->>Adapter: engine and pipeline settings
    User->>Adapter: Start
    Adapter->>Engine: config + input/output + callbacks
    Engine->>Paths: validate folders and compute work paths
    Engine-->>Adapter: report
```

Mask editor, revision store, resume and human approval in earlier TARGET diagrams remain Backlog. This iteration establishes shared boundaries without claiming those features implemented.

## CURRENT implementation map
| Responsibility | Module |
|---|---|
| Image operations | `engine.py` |
| Batch orchestration, progress, cancellation | `pipeline.py` |
| Sheet-level spawn workers | `parallel.py` |
| Path policy and output layout | `paths.py` (`PathManager`, `JobPaths`) |
| Preset validation and atomic JSON persistence | `config.py` (`StudioConfig`) |
| Plain application options | `options.py` (`PipelineOptions`) |
| Presentation adapters | `cli.py`, `ui.py` |

Settings precedence: explicit CLI values → loaded preset → application defaults. JSON schema version 2 includes background guidance; version 1 migrates with no marks, while invalid/future schemas fail explicitly. Presets include processing/package options and content-bound guidance, not workstation input/output paths. UI preserves loaded fields that have no widget. Named Save/Load is implemented; automatic restoration of the full last-used preset is not yet implemented (existing QSettings remembers only selected UI fields).

Path portability means native paths on each OS; a Windows drive path is not automatically translated to a Linux mount. Work-directory hash is local-source identity, not a cross-machine stable asset ID. Engines still own artifact filenames such as reports; shared filesystem location policy lives in PathManager.

## Installation and automated tests
From repository root on Windows (existing project environment):
```powershell
& .\.venv\Scripts\python.exe -m pip install -e './engine[test]'
& .\.venv\Scripts\python.exe -m pytest -c engine/pyproject.toml engine/tests -q
```

On a new Linux/macOS checkout:
```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e './engine[test]'
.venv/bin/python -m pytest -c engine/pyproject.toml engine/tests -q
```

Use `./engine` for engine/CLI only, `./engine[desktop]` to add the UI. Installed entrypoints are `mt-line-sticker` and `mt-line-sticker-desktop`. No Qt is required by the engine. Runtime does not rely on working directory being the repository; relative user inputs resolve from the caller's working directory.

CI definition: `.github/workflows/engine-tests.yml`, Windows/Linux/macOS × Python 3.11/3.12, installs headless test extras. The workflow has not been run remotely by this local edit; local tests are not a claim of cross-OS certification.
