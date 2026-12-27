# MTLineSticker

## Sticker preparation application
Windows quick start: double-click `Start.bat`; the first time it asks to install (Enter) and then opens the program. `Install.bat` is only for reinstalling or repairing without opening the program. Setup requires the `py` command (Python Install Manager or the classic launcher) with a 64-bit Python 3.12+ (3.14 preferred); it never installs Python. Packages are pinned by `engine/constraints-windows.txt`, `Start.bat` re-runs setup when they change, and each setup writes `logs/install-*.log` ([design](docs/architecture/INSTALL_WORKFLOW_DESIGN.md)). Use the existing repository-root `.venv` for all Python commands; scripts do not create `engine/.venv`. Developer helper launchers live under `tools/launchers/`.

Input: sticker sheets either with printed frames (Grid mode) or without frames, i.e. white die-cut outlines on a flat sheet colour (Unframed mode). Output: individually validated transparent PNG stickers, prepared 370×320 plus natural cut, exported as a reviewed collection after per-sticker approval.

The Desktop is a Thai-language batch workspace (Arabic digits throughout). Guides (Thai): [user manual](docs/user/USER_MANUAL_TH.md) (also opened by F1; start at "เริ่มใช้งานเร็ว"), [install guide](docs/user/INSTALL_TH.md), [sharing with others](docs/user/SHARE_WITH_OTHERS_TH.md) and the [technical guide](docs/TECHNICAL_GUIDE.md). Behaviour in brief:
- Run selected / Run all, Retry failed, Resume pending, Cancel at sheet boundaries; the output folder is asked once per project.
- Inspect shows counts and Unframed masks, and offers switching a sheet to Unframed.
- The image editor has selection, brush, colour replacement, transparency, a Pen path and a "ลายละเอียด" (texture) colour pick; saving creates a new revision.
- Export requires every enabled sheet to be completed and every sticker approved.

Real-set results, limits and evidence are in the [QA report](docs/project/STUDIO_QA_REPORT.md). For another developer or AI taking over, start with the [AI development handoff](AI_HANDOFF.md). See also the [Batch workspace guide](docs/project/BATCH_WORKSPACE_GUIDE.md), [requirements](docs/project/STUDIO_REQUIREMENTS.md) and [Kanban](docs/project/STUDIO_KANBAN.md).

Team and external communication: [Architecture, pipelines, sequence diagrams and data contracts](docs/architecture/README.md) (CURRENT implementation and TARGET design are explicitly separated).

SSOT repository for a multi-set LINE sticker product family.

## Start Here
If you want to create a sticker set and do not want to read the whole repository first:

- [START HERE — simple user roadmap](docs/workflow/START_HERE.md)
- [Copy-paste Prompt Library](docs/workflow/COPY_PASTE_PROMPT_LIBRARY.md)

These two documents are the recommended entry point for normal operators.

## Architecture
- docs/project/ — project, brand, audience, product architecture, marketing, roadmap, decisions
- docs/characters/ — reusable character bibles and production standards
- docs/standards/ — LINE, caption, visual, QA and naming standards
- docs/workflow/ — user roadmap, end-to-end production pipeline, AI/tool usage guide, gates and operator runbook
- sets/ — one product folder per sticker set
- assets/shared/ — reusable character and texture masters
- assets/sets/ — set-specific source/candidate/approved/export assets
- data/ — registries across sets, characters, captions and assets
- scripts/ — project-level validation/build entry points
- engine/ — implementation of the production/QA pipeline

## Production Workflow
For deeper detail:

- [Workflow index](docs/workflow/README.md)
- [End-to-end LINE Sticker Pipeline](docs/workflow/LINE_STICKER_END_TO_END_PIPELINE.md)
- [AI & Tool Usage Guide](docs/workflow/AI_TOOL_USAGE_GUIDE.md)
- [Production Runbook & Gates](docs/workflow/PRODUCTION_RUNBOOK_AND_GATES.md)
- [Gem Operational Playbook](docs/gems/GEM_OPERATIONAL_PLAYBOOK.md)

Product model: Brand → Characters → Sticker Sets → Individual Stickers

Current sets:
- SET-001-EVERYDAY-ADMIN (active)
- SET-002-MEETING (planned)
- SET-003-FOLLOWUP (planned)
- SET-004-DOCUMENT (planned)
- SET-005-OFFICE-LIFE (planned)
- SET-006-HOUSEHUSBAND-HOUSEWORK (documentation complete / ready for hero production)
- SET-007-KIND-RETIRED-GENTLEMAN (in development)
- SET-008-PONGSATHORN — พงศธร (**documentation complete / ready for Character Sheet Candidate**)

Primary existing character family: Phi Prom (พี่พร้อม), torn-paper administrative police mascot.

Additional character IP in development: พ่อบ้านสายวินัย / Disciplined Househusband, ผู้ใหญ่ใจดีหลังเกษียณ, และ พงศธร.
