@echo off
cd /d "%~dp0"
set /p VERSION="Enter version (e.g., 0.2.0): "
echo Processing version %VERSION%...

powershell -ExecutionPolicy Bypass -File "%~dp0scripts\release.ps1" %VERSION%
pause
