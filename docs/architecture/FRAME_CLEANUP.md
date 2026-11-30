# Printed color frame cleanup — 2026-09-20

Problem: a fixed 8 px inset does not remove thick/rounded printed rules. Auto preserves existing alpha, including unwanted printed rules. Increasing inset globally can cut off artwork.

Pipeline: detect full frame → retain full-frame color evidence → inset → remove supported chromatic rule pixels in a narrow perimeter band → preserve alpha or remove background → resize. Preview, picker and batch must use the same full-frame reference. A checkbox enables this operation independently of background mode; save it per sheet/frame/preset.

Safety contract: require a consistent chromatic rule on all four sides and reject solid backdrop masks. Match measured BGR color, hue and brightness only in the outer 8% band, capped at 32 source pixels. Broad rule removal still requires vivid evidence. Pale evidence may remove only small detached perimeter components, sparse boundary rules, and almost-transparent matte residue. The residue pass preserves every alpha value above 16/255 and keeps a three-pixel support zone around meaningful artwork, so it cannot erode opaque artwork. Preserve explicit protected marks and interior pixels. No blanket erosion. This does not claim semantic knowledge when artwork uses the same color at the edge; disable the checkbox or add protection when needed.

Configuration: remove_printed_frame defaults true, including migration of older presets. Independent of auto/remove/keep. Render keys include the option; saved old outputs may need reprocessing. Frame-crop debug output remains unmodified. sheet_report.json records frame_pixels_removed.

Conservative eligibility: broad deletion of a continuous rule requires measured saturation of at least 140/255. Pale frames can supply evidence for topology-limited cleanup, but never authorize broad color deletion. Components attached to the main artwork with meaningful opacity remain intact. A viewer may expose vivid RGB stored below very low alpha; the cleanup evaluates topology after scheduled frame removal and discards only remote alpha residue at 16/255 or below. `sheet_report.json` records removed component and pixel counts. Visual QA remains a gate and may deliberately report false positives when legitimate clothing shares the frame hue.

Verification: synthetic colored rounded rules, white backing, same-color interior objects, disabled option, protection and alpha preservation; shared preview/export regression; real Pong and Bua sheets inspected visually. Keep previous outputs and save corrected runs separately.

Real Bua verification on 2026-09-21: all four sheets produced 40 natural cut PNGs and 40 prepared 370×320 PNGs. Detached badges and visible perimeter fragments were removed. The main character, text, white die-cut outline and meaningful antialias remained intact on white, light-green and dark proof backgrounds. Automated QA still flags 27 and 34 because legitimate blue/green artwork overlaps its spill-color heuristic; the engine keeps those pixels and requires human review instead of deleting artwork to force a pass. Full regression: 122 passed, 4 private-fixture skips.
## Corner badge cleanup

The explicit `remove_frame_numbers` option now removes a compact top-left badge as a complete object. It first accepts a small detached visible-alpha component anchored at the corner. If low-saturation antialiasing or a printed rule connects the badge to the main alpha component, it detects a compact saturated enclosure and clears its expanded bounding box, including the number inside. Size, position, area and fill constraints reject large or central artwork. Keep mode bypasses this operation. The sheet report records component and pixel counts; visual review remains required.

## Superseding selectable-method contract — 2026-09-22

See [FRAME_CUT_METHODS.md](FRAME_CUT_METHODS.md). The earlier color-band safety assumptions do not protect same-color lettering near a frame: real outputs 06/11/19 demonstrate erosion. Legacy remains selectable only for compatibility. Measured inner-edge cropping and optional connected-rule cleanup now provide alternatives. No claim of universally clean or damage-free output is made.
