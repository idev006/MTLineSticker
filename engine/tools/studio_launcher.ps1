param(
    [ValidateSet('Menu', 'Desktop', 'Process', 'Setup', 'Test', 'Check')]
    [string]$Action = 'Menu',
    [switch]$NoPause,
    [switch]$SmokeTest
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Python = Join-Path $ProjectRoot '.venv/Scripts/python.exe'
Set-Location -LiteralPath $ProjectRoot

function Find-PythonManager {
    $commands = @(Get-Command py.exe -All -CommandType Application -ErrorAction SilentlyContinue)
    foreach ($command in $commands) {
        # App execution aliases can take a first launch to initialize.
        foreach ($attempt in 1..2) {
        try {
            $raw = & $command.Source list --format=json 2>$null
            if ($LASTEXITCODE -ne 0) { continue }
            $listing = ($raw -join "`n") | ConvertFrom-Json
            if ($listing.PSObject.Properties.Name -contains 'versions') { return $command.Source }
        } catch { continue }
        }
    }
    throw 'Python Install Manager with a working py command is required. Install it from python.org/downloads, enable its app execution aliases, and run py install --configure. If an older py launcher takes precedence, resolve that alias conflict first.'
}

function Invoke-StudioPython {
    param([string[]]$PythonArgs)
    if (-not (Test-Path -LiteralPath $Python)) {
        throw 'Root .venv is missing. Run Install.bat first.'
    }
    & $Python @PythonArgs
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE. See the error above." }
}

function Read-PathValue {
    param([string]$Prompt, [string]$Default)
    $value = Read-Host "$Prompt [$Default]"
    if ([string]::IsNullOrWhiteSpace($value)) { return $Default }
    return $value.Trim().Trim('"')
}

function Invoke-StudioAction {
    param([string]$Selected)
    switch ($Selected) {
        'Setup' {
            $manager = Find-PythonManager
            Write-Host ('Using Python Install Manager: ' + $manager)
            if (-not (Test-Path -LiteralPath $Python)) {
                if (Test-Path -LiteralPath (Join-Path $ProjectRoot '.venv')) {
                    throw 'Root .venv exists but has no Windows Python. Repair it before setup.'
                }
                $bootstrapCommand = $manager
                $bootstrapArgs = @('-3')
                $probe = & $bootstrapCommand @bootstrapArgs -c "import sys, struct; print('MT_PYTHON_OK' if sys.version_info >= (3,11) and struct.calcsize('P') == 8 else 'UNSUPPORTED')"
                if ($LASTEXITCODE -ne 0 -or $probe -notcontains 'MT_PYTHON_OK') {
                    throw 'A 64-bit Python 3.11+ runtime is required. Run py install 3.14 using Python Install Manager, then retry Install.bat.'
                }
                & $bootstrapCommand @bootstrapArgs -m venv (Join-Path $ProjectRoot '.venv')
                if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 or newer, then retry setup.' }
            }
            Invoke-StudioPython -PythonArgs @('-c', "import sys, struct; assert sys.version_info >= (3,11) and struct.calcsize('P') == 8, '64-bit Python 3.11 or newer is required'")
            Invoke-StudioPython -PythonArgs @('-m', 'pip', 'install', '-e', './engine[desktop]')
            Invoke-StudioPython -PythonArgs @('-m', 'pip', 'check')
            Invoke-StudioPython -PythonArgs @('-m', 'line_sticker_pipeline.ui', '--smoke-test')
            Write-Host 'Setup complete.' -ForegroundColor Green
        }
        'Check' {
            Write-Host ('Python Install Manager: ' + (Find-PythonManager))
            Invoke-StudioPython -PythonArgs @('-c', "import sys, cv2, PIL, numpy, PySide6; import line_sticker_pipeline.config; print(sys.executable); print('Environment OK')")
        }
        'Desktop' {
            Write-Host 'Opening Sticker Studio. If dependencies are missing, run Setup once.'
            $desktopArgs = @('-m', 'line_sticker_pipeline.ui')
            if ($SmokeTest) { $desktopArgs += '--smoke-test' }
            Invoke-StudioPython -PythonArgs $desktopArgs
        }
        'Test' {
            Invoke-StudioPython -PythonArgs @('-m', 'pip', 'install', '-e', './engine[test]')
            Invoke-StudioPython -PythonArgs @('-m', 'pytest', '-c', 'engine/pyproject.toml', 'engine/tests', '-q')
        }
        'Process' {
            $sample = Join-Path $ProjectRoot 'input'
            $inputFolder = Read-PathValue 'Input sheet folder' $sample
            $runName = 'run-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 6))
            $outputFolder = Read-PathValue 'Output folder' (Join-Path $ProjectRoot "output/$runName")
            $preset = Read-Host 'Load config JSON path (Enter = default settings)'
            $cliArgs = @('-m', 'line_sticker_pipeline.cli', $inputFolder, $outputFolder)
            if (-not [string]::IsNullOrWhiteSpace($preset)) {
                $cliArgs += @('--config', $preset.Trim().Trim('"'))
            } else {
                $workerCount = Read-Host 'Parallel workers 1-32 [2]'
                if ([string]::IsNullOrWhiteSpace($workerCount)) { $workerCount = '2' }
                $cliArgs += @('--workers', $workerCount)
                $recursive = Read-Host 'Include subfolders? [y/N]'
                if ($recursive -match '^(y|yes)$') { $cliArgs += '--recursive' }
                Write-Host 'Number removal erases the top-left 55 x 42 pixels inside each frame.'
                $removeNumbers = Read-Host 'Remove frame numbers? [y/N] (use y for the supplied sample)'
                if ($removeNumbers -match '^(y|yes)$') { $cliArgs += '--remove-frame-numbers' }
            }
            # This shortcut always produces individual transparent stickers, not a submission ZIP.
            $cliArgs += @('--mode', 'line-sticker', '--no-package')
            $savePreset = Read-Host 'Save effective config to JSON path (Enter = skip)'
            if (-not [string]::IsNullOrWhiteSpace($savePreset)) {
                $cliArgs += @('--save-config', $savePreset.Trim().Trim('"'))
            }
            Invoke-StudioPython -PythonArgs $cliArgs
            Write-Host "Finished. Output: $outputFolder" -ForegroundColor Green
        }
    }
}

$resultCode = 0
try {
    if ($Action -eq 'Menu') {
        do {
            Write-Host "`nMT LINE Sticker Studio" -ForegroundColor Cyan
            Write-Host '1. Open desktop'
            Write-Host '2. Process sticker sheets (batch / parallel)'
            Write-Host '3. Setup / install dependencies'
            Write-Host '4. Test engines'
            Write-Host '5. Check environment'
            Write-Host '0. Exit'
            $choice = Read-Host 'Choose'
            $selected = @{ '1'='Desktop'; '2'='Process'; '3'='Setup'; '4'='Test'; '5'='Check' }[$choice]
            if ($selected) {
                try { Invoke-StudioAction $selected }
                catch { Write-Host $_.Exception.Message -ForegroundColor Red }
            } elseif ($choice -ne '0') { Write-Host 'Choose 0-5.' }
        } while ($choice -ne '0')
    } else {
        Invoke-StudioAction $Action
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    $resultCode = 1
} finally {
    if (-not $NoPause -and $Action -ne 'Menu' -and ($Action -ne 'Desktop' -or $resultCode -ne 0)) { [void](Read-Host 'Press Enter to close') }
}
exit $resultCode
