# MTLineSticker

## Sticker preparation application
The Desktop now opens a resizable batch workbench with independent sheet settings and proof-background sticker cards. See [Batch workspace guide](docs/project/BATCH_WORKSPACE_GUIDE.md).
Windows quick start: use `Install.bat` once, then `Start.bat`. Setup requires Python Install Manager (`py`) and a compatible 64-bit Python 3.11+ runtime. Developer helper launchers live under `tools/launchers/`.
Input: sheets containing multiple framed LINE stickers. Primary output: individually validated transparent PNG stickers. Use the existing repository-root `.venv` for all Python commands; scripts do not create `engine/.venv`.
Current instructions: [Thai manual](docs/user/USER_MANUAL_TH.md). Development additions: sheet preflight/count checks, scoped color deletion, linked source/result comparison, revision history, and safe sheet-level cancel/resume. The published 0.3.1 ZIP predates these additions.
For another developer or AI taking over the Desktop application, start with the [AI development handoff](AI_HANDOFF.md).
In the current source workspace, Run selected processes highlighted enabled sheets, while Run all processes every enabled sheet, including completed sheets. Retry failed and Resume pending cover different states. Reviewed export requires completed sheets and approval of their current PNGs. Add folder previews recursive scan results before import, and Prepare canvas requires explicit opt-in for retained results from an earlier run.
See [user guide](docs/project/STUDIO_USER_GUIDE.md), [requirements](docs/project/STUDIO_REQUIREMENTS.md), and [Kanban](docs/project/STUDIO_KANBAN.md).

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
