@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0engine\tools\studio_launcher.ps1" -Action Desktop %*
set "code=%errorlevel%"
rem 0 = done, 3 = the script already showed its message. Anything else: the script could not run at all.
if not "%code%"=="0" if not "%code%"=="3" (
    echo.
    echo The setup script could not run ^(code %code%^). Security software or a Windows policy may block PowerShell scripts.
    echo Read the lines above, or send a photo of this window to whoever gave you the program.
    echo %* | "%SystemRoot%\System32\find.exe" /i "-NoPause" >nul || pause
)
exit /b %code%
