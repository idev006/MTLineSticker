$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $ProjectRoot
$Python = Join-Path $ProjectRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $Python)) { throw 'Project root .venv/Scripts/python.exe is required.' }
& $Python -m pip install -e './engine[desktop,build]'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python -m PyInstaller --noconfirm --clean --windowed --name MTLineStickerStudio --collect-all PySide6 --paths engine/src engine/src/line_sticker_pipeline/ui.py
exit $LASTEXITCODE
