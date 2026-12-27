param(
    [ValidateSet('Menu', 'Desktop', 'Process', 'Setup', 'Test', 'Check')]
    [string]$Action = 'Menu',
    [switch]$NoPause,
    [switch]$SmokeTest,
    [switch]$Upgrade
)
# Design: docs/architecture/INSTALL_WORKFLOW_DESIGN.md (revision 3).
# The script never installs Python. The PC must have the py command
# (Python Install Manager or the classic launcher) with a 64-bit Python 3.12+.
# This file must stay UTF-8 with BOM: Windows PowerShell 5.1 reads Thai text only then.
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
# Python settings of other software on this PC must not reach our Python.
foreach ($name in 'PYTHONHOME', 'PYTHONPATH', 'PYTHONSTARTUP') { Remove-Item -Path "Env:$name" -ErrorAction SilentlyContinue }
$env:PYTHONNOUSERSITE = '1'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Venv = Join-Path $ProjectRoot '.venv'
$Python = Join-Path $Venv 'Scripts/python.exe'
$Marker = Join-Path $Venv 'mt-install.json'
$Constraints = Join-Path $ProjectRoot 'engine/constraints-windows.txt'
$BuildConstraints = Join-Path $ProjectRoot 'engine/build-constraints-windows.txt'
$Pyproject = Join-Path $ProjectRoot 'engine/pyproject.toml'
$MinMinor = 12          # pinned numpy has no Python 3.11 wheels
$PreferredMinor = 14
$MaxMinor = 14          # newest Python the pinned packages were tested with
$HandledExit = 3        # the script showed its own message and waited; Start.bat must not pause again
$Steps = 5
$script:LogPath = $null
Set-Location -LiteralPath $ProjectRoot

class StudioStop : System.Exception { StudioStop([string]$m) : base($m) {} }

function Stop-Studio([string]$Message) {
    if ($script:LogPath) { $Message += "`nบันทึกการติดตั้ง: $script:LogPath" }
    throw [StudioStop]::new($Message)
}

function Write-Step([int]$Number, [string]$Text) { Write-Host "`n[$Number/$Steps] $Text" -ForegroundColor Cyan }

function Ask-YesNo([string]$Question, [bool]$Default) {
    if ($NoPause) { return $Default }
    $hint = if ($Default) { '[Y/n]' } else { '[y/N]' }
    $answer = Read-Host "$Question $hint"
    if ([string]::IsNullOrWhiteSpace($answer)) { return $Default }
    return $answer.Trim() -match '^(y|yes|ใช่)$'
}

function Invoke-Native {
    # Runs a program, echoes and returns its output, and keeps the exit code.
    param([string]$Exe, [string[]]$Arguments)
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try {
        # Echo each line as it arrives (pip runs for minutes) and keep it for diagnosis.
        $lines = @(& $Exe @Arguments 2>&1 | ForEach-Object { $line = "$_"; Write-Host $line; $line })
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $old }
    return [pscustomobject]@{ Code = $code; Text = ($lines -join "`n") }
}

function Test-Probe([string]$Exe) {
    # Returns version info of a Python executable, or $null.
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try {
        $out = & $Exe -c "import sys,struct;print('MT_PY',sys.version_info[0],sys.version_info[1],sys.version_info[2],struct.calcsize('P')*8)" 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
    } catch { return $null } finally { $ErrorActionPreference = $old }
    $line = @($out | Where-Object { "$_" -like 'MT_PY *' })[0]
    if (-not $line) { return $null }
    $p = "$line".Split(' ')
    return [pscustomobject]@{ Path = $Exe; Major = [int]$p[1]; Minor = [int]$p[2]; Micro = [int]$p[3]; Bits = [int]$p[4];
                              Text = "$($p[1]).$($p[2]).$($p[3]) ($($p[4])-bit)" }
}

function Find-PyCommand {
    # Every py.exe on PATH (classic launcher, Install Manager alias). Ask for
    # programs only: a stray extensionless file named py can shadow py.exe.
    $commands = @(Get-Command py -All -CommandType Application -ErrorAction SilentlyContinue |
                  Where-Object { $_.Extension -in '.exe', '.cmd', '.bat' } |
                  ForEach-Object { $_.Source } | Select-Object -Unique)
    if (-not $commands) {
        Stop-Studio ("ไม่พบคำสั่ง py`n" +
            "เครื่องนี้ต้องมี Python แบบ 64 บิต รุ่น 3.$MinMinor ขึ้นไป ที่ติดตั้งพร้อมคำสั่ง py (ตัวติดตั้งนี้ไม่ติดตั้ง Python ให้)`n" +
            "1. ติดตั้ง Python จาก https://www.python.org/downloads/`n" +
            "2. เปิด PowerShell ใหม่ แล้วพิมพ์ py -0 ต้องเห็นรุ่น 3.$MinMinor ขึ้นไป`n" +
            "3. ดับเบิลคลิก Install.bat อีกครั้ง")
    }
    return $commands
}

function Get-PyRuntimes([string]$Py) {
    # Ask the launcher for installed runtimes only; never ask it to run a
    # version that may not exist (Python Install Manager can install on demand).
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    # -0p works on both launchers. `list --format=json` is asked only when -0p
    # gave nothing: the classic launcher would treat `list` as a script name.
    $raw = @(); $paths = @()
    foreach ($arguments in @(@('-0p'), @('list', '--format=json'))) {
        try { $raw += @(& $Py @arguments 2>$null | ForEach-Object { "$_" }) } catch {}
        $text = ($raw -join "`n") -replace '\\\\', '\'
        $paths = @([regex]::Matches($text, '[A-Za-z]:\\[^"\r\n*]*?python\.exe') | ForEach-Object { $_.Value.Trim() } | Select-Object -Unique)
        if ($paths) { break }
    }
    $ErrorActionPreference = $old
    $found = @()
    foreach ($path in $paths) {
        if (Test-Path -LiteralPath $path) { $probe = Test-Probe $path; if ($probe) { $found += $probe } }
    }
    return [pscustomobject]@{ Runtimes = $found; Listing = ($raw -join "`n").Trim() }
}

function Select-Runtime($Runtimes) {
    $ok = @($Runtimes | Where-Object { $_.Bits -eq 64 -and $_.Major -eq 3 -and $_.Minor -ge $MinMinor -and $_.Minor -le $MaxMinor })
    $preferred = @($ok | Where-Object { $_.Minor -eq $PreferredMinor } | Sort-Object Micro -Descending)
    if ($preferred) { return $preferred[0] }
    return @($ok | Sort-Object Minor, Micro -Descending)[0]
}

function Get-VenvState {
    if (-not (Test-Path -LiteralPath $Venv)) { return 'missing' }
    if (-not (Test-Path -LiteralPath $Python)) { return 'broken' }
    $probe = Test-Probe $Python
    if (-not $probe -or $probe.Bits -ne 64 -or $probe.Minor -lt $MinMinor -or $probe.Minor -gt $MaxMinor) { return 'broken' }
    return 'ok'
}

function Get-InstallFingerprint {
    $c = (@($Constraints, $BuildConstraints) | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { (Get-FileHash -LiteralPath $_).Hash }) -join ','
    return [pscustomobject]@{ pyproject = (Get-FileHash -LiteralPath $Pyproject).Hash; constraints = $c }
}

function Test-InstallCurrent {
    # 'ok', or a Thai reason why Install.bat must run first.
    $state = Get-VenvState
    if ($state -eq 'missing') { return 'ยังไม่ได้ติดตั้งโปรแกรมบนเครื่องนี้' }
    if ($state -eq 'broken') { return 'สภาพแวดล้อม .venv เสีย (เช่น ย้ายมาจากเครื่องอื่น หรือถอน Python ออกแล้ว)' }
    if (-not (Test-Path -LiteralPath $Marker)) { return 'ยังไม่มีบันทึกการติดตั้งรุ่นใหม่ ต้องตรวจแพ็กเกจหนึ่งครั้ง' }
    try { $saved = Get-Content -LiteralPath $Marker -Raw -Encoding UTF8 | ConvertFrom-Json } catch { return 'บันทึกการติดตั้งอ่านไม่ได้' }
    $now = Get-InstallFingerprint
    if ($saved.pyproject -ne $now.pyproject -or $saved.constraints -ne $now.constraints) {
        return 'โค้ดถูกอัปเดตและต้องใช้แพ็กเกจที่เปลี่ยนไป'
    }
    return 'ok'
}

function Start-InstallLog {
    $logs = Join-Path $ProjectRoot 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    Get-ChildItem -LiteralPath $logs -Filter 'install-*.log' | Sort-Object Name -Descending | Select-Object -Skip 9 |
        Remove-Item -Force -ErrorAction SilentlyContinue
    $script:LogPath = Join-Path $logs ('install-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
    try { Start-Transcript -LiteralPath $script:LogPath -Force | Out-Null } catch { $script:LogPath = $null }
}

function Get-PipCause([string]$Text) {
    if ($Text -match 'Errno 28|No space left|not enough space') { return 'ดิสก์เต็ม ให้ลบไฟล์ที่ไม่ใช้แล้วลองใหม่' }
    if ($Text -match 'NewConnectionError|Failed to establish|getaddrinfo|ProxyError|ConnectTimeout|ReadTimeout|SSLError|Temporary failure') {
        return 'เชื่อมต่ออินเทอร์เน็ตไม่ได้ ตรวจอินเทอร์เน็ตหรือพร็อกซี แล้วลองใหม่' }
    if ($Text -match 'No matching distribution|Could not find a version') {
        return 'ไม่พบแพ็กเกจรุ่นที่ต้องใช้สำหรับ Python รุ่นนี้ หรือเชื่อมต่ออินเทอร์เน็ตไม่ได้' }
    if ($Text -match 'Permission denied|Access is denied|WinError 5') { return 'ไฟล์ถูกใช้อยู่หรือไม่มีสิทธิ์เขียน ปิดโปรแกรม MT LINE Sticker Studio ทุกหน้าต่างแล้วลองใหม่' }
    return 'ดูรายละเอียดด้านบนหรือในบันทึกการติดตั้ง'
}

function Invoke-Setup {
    # -FromStart: Start.bat opens the program right after setup.
    param([switch]$FromStart)
    Start-InstallLog
    Write-Host 'ติดตั้ง / อัปเดต MT LINE Sticker Studio' -ForegroundColor Green
    Write-Host "โฟลเดอร์: $ProjectRoot"

    Write-Step 1 'ตรวจเครื่อง'
    if (-not [Environment]::Is64BitOperatingSystem) { Stop-Studio 'ต้องใช้ Windows แบบ 64 บิต' }
    try { $probe = Join-Path $ProjectRoot ('.write-test-' + [guid]::NewGuid().ToString('N')); Set-Content -LiteralPath $probe -Value 'x'; Remove-Item -LiteralPath $probe }
    catch { Stop-Studio "เขียนไฟล์ในโฟลเดอร์นี้ไม่ได้: $ProjectRoot`nย้ายโฟลเดอร์โปรแกรมไปไว้ที่ที่เขียนได้ (เช่น D:\MTLineSticker) ไม่ต้อง Run as administrator" }
    $synced = $ProjectRoot -match '(?i)\\(OneDrive[^\\]*|Google ?Drive|My Drive|Dropbox)(\\|$)' -or
              ($env:OneDrive -and $ProjectRoot.StartsWith($env:OneDrive, [StringComparison]::OrdinalIgnoreCase))
    if ($synced) {
        Write-Host 'คำเตือน: โฟลเดอร์นี้อยู่ในโฟลเดอร์ที่ซิงก์ขึ้นคลาวด์ (Google Drive / OneDrive / Dropbox)' -ForegroundColor Yellow
        Write-Host '.venv มีไฟล์หลายพันไฟล์ การซิงก์จะช้าและอาจทำให้ไฟล์เสีย แนะนำให้ย้ายโฟลเดอร์โปรแกรมไปไว้บนไดรฟ์ในเครื่อง' -ForegroundColor Yellow
        if (-not (Ask-YesNo 'ติดตั้งต่อในโฟลเดอร์นี้หรือไม่?' $true)) { Stop-Studio 'ยกเลิกการติดตั้งแล้ว' }
    }
    Write-Host 'ผ่าน'

    Write-Step 2 'ตรวจ Python (ต้องมีคำสั่ง py)'
    $state = Get-VenvState
    $runtime = $null
    if ($state -ne 'ok') {
        $all = @()
        foreach ($py in Find-PyCommand) {
            Write-Host "พบคำสั่ง py: $py"
            $all += @((Get-PyRuntimes $py).Runtimes)
        }
        $result = [pscustomobject]@{ Runtimes = @($all | Sort-Object Path -Unique) }
        $runtime = Select-Runtime $result.Runtimes
        if (-not $runtime) {
            $seen = if ($result.Runtimes) { ($result.Runtimes | ForEach-Object { '  ' + $_.Text + '  ' + $_.Path }) -join "`n" } else { '  (ไม่พบ)' }
            Stop-Studio ("ไม่พบ Python ที่ใช้ได้ ต้องเป็นแบบ 64 บิต รุ่น 3.$MinMinor ถึง 3.$MaxMinor (แนะนำ 3.$PreferredMinor)`n" +
                "Python ที่พบในเครื่อง:`n$seen`n" +
                "วิธีแก้:`n" +
                "- ถ้าเครื่องมี Python Install Manager: เปิด PowerShell แล้วพิมพ์ py install 3.$PreferredMinor`n" +
                "- หรือติดตั้ง Python จาก https://www.python.org/downloads/`n" +
                "ตรวจด้วย py -0 ต้องเห็นรุ่น 3.$MinMinor ขึ้นไป จากนั้นดับเบิลคลิก Start.bat อีกครั้ง")
        }
        Write-Host ('ใช้ Python ' + $runtime.Text + ': ' + $runtime.Path)
    } else {
        Write-Host ('ใช้ Python ใน .venv: ' + (Test-Probe $Python).Text)
    }

    Write-Step 3 'เตรียมสภาพแวดล้อม .venv'
    if ($state -eq 'broken') {
        $backup = $Venv + '-broken-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
        try { Rename-Item -LiteralPath $Venv -NewName (Split-Path -Leaf $backup) }
        catch { Stop-Studio "เปลี่ยนชื่อ .venv ที่เสียไม่ได้ (อาจมีโปรแกรมเปิดใช้อยู่) ปิดโปรแกรมทุกหน้าต่างแล้วลองใหม่" }
        Write-Host "พบ .venv ที่เสีย เก็บไว้เป็น $(Split-Path -Leaf $backup) (ลบทิ้งเองได้ภายหลัง) และสร้างใหม่" -ForegroundColor Yellow
        $state = 'missing'
    }
    if ($state -eq 'missing') {
        $r = Invoke-Native $runtime.Path @('-m', 'venv', $Venv)
        if ($r.Code -ne 0 -or (Get-VenvState) -ne 'ok') { Stop-Studio 'สร้าง .venv ไม่สำเร็จ ดูรายละเอียดด้านบน' }
        Write-Host 'สร้าง .venv ใหม่แล้ว'
    } else {
        Write-Host 'มี .venv อยู่แล้ว ใช้ต่อและอัปเดตแพ็กเกจ'
    }

    Write-Step 4 'ติดตั้งแพ็กเกจ (ครั้งแรกใช้เวลาหลายนาที ต้องต่ออินเทอร์เน็ต)'
    # A failed install below must not leave the old "installed" mark behind.
    Remove-Item -LiteralPath $Marker -ErrorAction SilentlyContinue
    $pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '-e', './engine[desktop]')
    if (-not $Upgrade -and (Test-Path -LiteralPath $BuildConstraints)) {
        # Tools that build this program (setuptools) are pinned too. Older pip
        # has no --build-constraint, but then PIP_CONSTRAINT reaches the build.
        $help = (& $Python -m pip install --help 2>$null) -join "`n"
        if ($help -match '--build-constraint') { $pipArgs += @('--build-constraint', $BuildConstraints) }
        else { $env:PIP_CONSTRAINT = $BuildConstraints }
    }
    if ($Upgrade) {
        $pipArgs += '--upgrade'
        Write-Host 'โหมด -Upgrade: ใช้แพ็กเกจรุ่นใหม่ล่าสุด ไม่ใช้รุ่นที่ล็อกไว้ (สำหรับทดสอบเท่านั้น)' -ForegroundColor Yellow
    } elseif (Test-Path -LiteralPath $Constraints) {
        $pipArgs += @('-c', $Constraints)
    }
    $r = Invoke-Native $Python $pipArgs
    Remove-Item -Path Env:PIP_CONSTRAINT -ErrorAction SilentlyContinue
    if ($r.Code -ne 0) { Stop-Studio ('ติดตั้งแพ็กเกจไม่สำเร็จ: ' + (Get-PipCause $r.Text) + "`nแก้แล้วดับเบิลคลิก Install.bat อีกครั้ง ข้อมูลเดิมไม่หาย") }

    Write-Step 5 'ตรวจการติดตั้ง'
    $r = Invoke-Native $Python @('-m', 'pip', 'check', '--disable-pip-version-check')
    if ($r.Code -ne 0) { Stop-Studio 'แพ็กเกจไม่เข้ากัน (pip check) ดูรายละเอียดด้านบน' }
    $r = Invoke-Native $Python @('-m', 'line_sticker_pipeline.ui', '--smoke-test')
    if ($r.Code -ne 0) { Stop-Studio 'ทดสอบเปิดหน้าต่างโปรแกรมไม่ผ่าน ดูรายละเอียดด้านบน' }
    $fingerprint = Get-InstallFingerprint
    $info = [ordered]@{ python = (Test-Probe $Python).Text; pyproject = $fingerprint.pyproject; constraints = $fingerprint.constraints;
                        upgrade = [bool]$Upgrade; installed = (Get-Date).ToString('s') }
    $info | ConvertTo-Json | Set-Content -LiteralPath $Marker -Encoding UTF8
    if ($Upgrade) {
        Write-Host "`nติดตั้งรุ่นใหม่ล่าสุดแล้ว ถ้าทดสอบผ่าน ให้บันทึกรุ่นใหม่ลง engine\constraints-windows.txt ตามคู่มือผู้พัฒนา" -ForegroundColor Yellow
    }
    $done = if ($FromStart) { 'ติดตั้งเสร็จ กำลังเปิดโปรแกรมต่อ' } else { 'ติดตั้งเสร็จ เปิดโปรแกรมด้วย Start.bat' }
    Write-Host "`n$done" -ForegroundColor Green
    if ($script:LogPath) { Write-Host "บันทึกการติดตั้ง: $script:LogPath" }
}

function Use-OwnCode {
    # .venv remembers the folder it was installed from. After the program folder
    # is moved or copied, the code next to this script must run, not that one.
    $env:PYTHONPATH = Join-Path $ProjectRoot 'engine/src'
}

function Invoke-StudioPython {
    param([string[]]$PythonArgs)
    if ((Get-VenvState) -ne 'ok') { Stop-Studio 'ยังไม่ได้ติดตั้ง หรือ .venv เสีย ให้ดับเบิลคลิก Install.bat' }
    & $Python @PythonArgs
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE. See the error above." }
}

function Start-DesktopWindow {
    # Opens the program with pythonw (no console), so this window can close
    # and cannot take the program down with it. If the program stops within
    # $WaitMs, its error output is shown here instead.
    param([string]$Exe, [string[]]$Arguments, [int]$WaitMs = 3000)
    $logs = Join-Path $ProjectRoot 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    # One file per launch: a second open copy of the program keeps its own file in use.
    Get-ChildItem -LiteralPath $logs -Filter 'desktop-*.log' | Sort-Object Name -Descending | Select-Object -Skip 4 |
        Remove-Item -Force -ErrorAction SilentlyContinue
    $errorLog = Join-Path $logs ('desktop-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.log')
    $quoted = @($Arguments | ForEach-Object { '"' + ($_ -replace '"', '\"') + '"' })
    $process = Start-Process -FilePath $Exe -ArgumentList $quoted -WorkingDirectory $ProjectRoot `
        -RedirectStandardError $errorLog -PassThru
    [void]$process.Handle                         # keeps ExitCode readable on Windows PowerShell 5.1
    if (-not $process.WaitForExit($WaitMs)) { return $process }
    if ($process.ExitCode -eq 0) { return $process }
    $text = if (Test-Path -LiteralPath $errorLog) { (Get-Content -LiteralPath $errorLog -Raw -Encoding UTF8) } else { '' }
    Stop-Studio ("โปรแกรมเปิดไม่ขึ้น (รหัส $($process.ExitCode))`n" + "$text".Trim() +
        "`nบันทึกข้อผิดพลาด: $errorLog`nลองดับเบิลคลิก Install.bat เพื่อซ่อมการติดตั้ง")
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
        'Setup' { Invoke-Setup }
        'Check' {
            Use-OwnCode
            Write-Host ('คำสั่ง py: ' + ((Find-PyCommand) -join ', '))
            Write-Host ('สถานะการติดตั้ง: ' + (Test-InstallCurrent))
            Invoke-StudioPython -PythonArgs @('-c', "import sys, cv2, PIL, numpy, PySide6; import line_sticker_pipeline.config; print(sys.executable); print('Environment OK')")
        }
        'Desktop' {
            $reason = Test-InstallCurrent
            if ($reason -ne 'ok') {
                Write-Host "ต้องติดตั้ง / อัปเดตก่อนเปิดโปรแกรม: $reason" -ForegroundColor Yellow
                if ($NoPause) { Stop-Studio 'ให้ดับเบิลคลิก Install.bat ก่อน' }
                if (-not (Ask-YesNo 'ติดตั้ง / อัปเดตตอนนี้เลยหรือไม่?' $true)) { Stop-Studio 'ยังไม่ได้เปิดโปรแกรม ให้ดับเบิลคลิก Install.bat ก่อน' }
                Invoke-Setup -FromStart
                try { Stop-Transcript | Out-Null } catch {}
                $script:LogPath = $null
            }
            Use-OwnCode
            Write-Host 'กำลังเปิด MT LINE Sticker Studio…'
            if ($SmokeTest) {                     # checks print to this console
                Invoke-StudioPython -PythonArgs @('-m', 'line_sticker_pipeline.ui', '--smoke-test')
            } else {
                if ((Get-VenvState) -ne 'ok') { Stop-Studio 'ยังไม่ได้ติดตั้ง หรือ .venv เสีย ให้ดับเบิลคลิก Install.bat' }
                [void](Start-DesktopWindow (Join-Path $Venv 'Scripts/pythonw.exe') @('-m', 'line_sticker_pipeline.ui'))
                Write-Host 'เปิดโปรแกรมแล้ว หน้าต่างนี้จะปิดเอง'
            }
        }
        'Test' {
            Invoke-StudioPython -PythonArgs @('-m', 'pip', 'install', '-e', './engine[test]', '-c', $Constraints)
            Invoke-StudioPython -PythonArgs @('-m', 'pytest', '-c', 'engine/pyproject.toml', 'engine/tests', '-q')
        }
        'Process' {
            Use-OwnCode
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

# Dot-sourcing (tests) loads the functions only.
if ($MyInvocation.InvocationName -eq '.') { return }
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
    Write-Host ''
    if ($_.Exception -is [StudioStop]) { Write-Host $_.Exception.Message -ForegroundColor Red }
    else {
        Write-Host ('เกิดข้อผิดพลาด: ' + $_.Exception.Message) -ForegroundColor Red
        if ($script:LogPath) { Write-Host "บันทึกการติดตั้ง: $script:LogPath" }
    }
    $resultCode = $HandledExit
} finally {
    if ($script:LogPath) { try { Stop-Transcript | Out-Null } catch {} }
    if (-not $NoPause -and $Action -ne 'Menu' -and ($Action -ne 'Desktop' -or $resultCode -ne 0)) { [void](Read-Host 'กด Enter เพื่อปิดหน้าต่างนี้') }
}
exit $resultCode
