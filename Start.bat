@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0engine\tools\studio_launcher.ps1" -Action Desktop %*
exit /b %errorlevel%
