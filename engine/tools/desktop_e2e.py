r"""Run every Desktop function on copies of a sticker set (end-to-end check).

Usage, from the repository root:
    .venv\Scripts\python.exe engine\tools\desktop_e2e.py WORKDIR SOURCE_FOLDER [EXPECTED_PER_SHEET]

SOURCE_FOLDER needs at least 5 sheet PNGs of unframed stickers (white outline
on a flat sheet colour). EXPECTED_PER_SHEET defaults to 8. WORKDIR is deleted
and recreated. Sources are copied, never modified, and the user's saved
settings are not touched. Prints one PASS/FAIL line per step and writes
WORKDIR/report.json. A 5-sheet set takes a few minutes.
"""
if __name__ == '__main__':
    import runpy, sys
    from pathlib import Path
    # Step lines are Thai; a redirected Windows console defaults to cp1252.
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    runpy.run_path(str(Path(__file__).with_name('desktop_e2e_steps.py')), run_name='desktop_e2e_steps')
