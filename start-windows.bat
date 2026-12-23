@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" desk.py %*
) else (
  py -3 desk.py %*
)
if errorlevel 1 (
  echo FaraDesk stopped with an error. Read docs\GUIDE.platforms.md.
  pause
)
