# Settings UX design — Desktop property panel (2026-11-30)

Status: **implemented 2026-11-30** (phases 1–3 below; evidence in the QA report entry "Settings UX restructure"). Owner request: group the settings coherently so the UI/UX follows one model. Code: `settings_layout.py` (grouping and presets), `batch_ui.SettingsForm`.

## 1. Analysis

### Problems found in the current panel
- Tabs follow internal mechanisms (crop, frame cleanup, background, edges, analysis). A user has to know which algorithm caused a problem before knowing where to look.
- Grid-only and Unframed-only settings are shown together; most are just greyed out.
- All 26 settings are equally visible; rarely used numeric thresholds sit beside the main choices.
- The sheet type is decided in the last tab, though everything else depends on it. Leaving it at Grid on a frameless sheet produced rectangles that kept the sheet colour (คุณย่าของเรา No.2, sheets 3–5).
- Things the user does repeatedly have no shortcut: choosing the same combination of switches for a sheet style, approving 8–40 stickers one by one, and removing an enclosed sheet-colour pocket the program left behind.
- LINE output types other than the 370×320 sticker (main image, tab icon) and the set-count rule were not in the workflow.

### Reliable references used
- LINE Creators Market, static sticker guidelines: sticker images at most 370×320 px, main image 240×240, chat tab icon 96×74. Each file 1 MB or less. Even width and height, transparent background, RGB, at least 72 dpi. A set has 8, 16, 24, 32 or 40 stickers. <https://creator.line.me/en/guideline/sticker/>
- Nielsen Norman Group, progressive disclosure: show primary options and defer advanced ones; keep a single secondary level, because designs beyond two disclosure levels usually have low usability. <https://www.nngroup.com/articles/progressive-disclosure/>
- Moodle UX guidelines on progressive disclosure: hidden options need safe defaults. <https://docs.moodle.org/31/en/Development:Progressive_Disclosure>

## 2. Design principles
1. Group by the user's question, in workflow order: *what kind of sheet* → *what to keep* → *how clean the edges are* → *what files come out*.
2. Show the scope of every value. Values are project defaults, sheet or sticker overrides; the existing "ตั้งเฉพาะ / ใช้ค่าตั้งต้น" label suffix stays. Whole-sheet-only values are disabled when a sticker is targeted.
3. Hide what does not apply to the chosen sheet type (Grid vs Unframed).
4. One advanced level: a single "แสดงค่าขั้นสูง" switch, remembered between sessions. Hidden values keep safe defaults. When advanced values are hidden but some are set specifically for the target, the panel says so (discoverability).
5. Commands are not settings. Inspect, approve, export and pick-background are buttons; they never sit in the settings form.

## 3. Groups

| Tab | User question | Basic | Advanced | Scope |
|---|---|---|---|---|
| **ชีต** | What kind of sheet is this? | Sheet style preset; sheet analysis (Grid / Unframed); OpenRouter assist | — | Whole sheet |
| **แยกตัวงาน** | What is artwork, what is sheet? | *Unframed:* remove enclosed sheet-colour pockets; remove drop-shadow rim. *Grid:* frame cutting method; extra inside border; remove corner badge | *Grid:* per-side crop and fixed inset; connected-cleanup hue/band; legacy printed-frame removal | Unframed switches: whole sheet. Grid values: sheet or sticker |
| **พื้นหลังและขอบ** | How clean are the edges? | Background mode; background tolerance; *Unframed:* remove sheet colour on edges; clean white edge | Background softness; clean-edge radius; faint-haze removal with ceiling and guard | Sheet or sticker |
| **ผลลัพธ์** | What files come out? | Canvas margin; LINE size note | — | Sheet or sticker |

Point marks (protect artwork / mark as sheet background / scoped frame-colour rules) are tools. The item panel shows their count, and they are edited in their dialogs. Program-wide values (parallel sheets) stay on the Defaults tab.

### Sheet style presets
| Preset | Sets |
|---|---|
| ขอบขาวบนพื้นสี | Unframed, pockets on, shadow rim off, edge unmix on, background auto |
| ขอบขาวมีเงา | Unframed, pockets on, shadow rim on, edge unmix on, background auto |
| มีกรอบพิมพ์ | Grid, measured inner edge, background auto |

The control shows the matching preset, or "กำหนดเอง" when the values differ. Choosing a preset writes all of its values in one change.

## 4. Plan and status
1. **Phase 1 — layout:** four tabs, rows hidden by sheet type, one advanced switch with a hidden-override note, point-mark summary. No processing change. — Done.
2. **Phase 2 — repeated work:**
   - Sheet style presets.
   - "อนุมัติทุกดวงในชีตนี้" with a confirmation.
   - Background marks ("พื้นหลัง" in the picker) remove the clicked enclosed area in Unframed segmentation; protect marks still win. Marks are placed by sheet position (no "Guidance crop changed" error).

   Done.
3. **Phase 3 — LINE output:**
   - Prepare-canvas presets for main 240×240 and tab 96×74. The tab is validated without the 10 px sticker margin.
   - Export warns when the approved count is not 8/16/24/32/40.
   - Per-file rules (size, 1 MB, even, margin) were already enforced by the validator.

   Done.

Not done: a program-settings dialog (only "parallel sheets" would move there today), and file-name prefixes (export already numbers 01–N continuously across sheets).
