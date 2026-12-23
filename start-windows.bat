@echo off
setlocal
cd /d "%~dp0" || goto failed

rem Require native Windows Python, never WSL. Prefer an existing local venv.
set "PY_EXE=.venv\Scripts\python.exe"
set "PY_ARGS="
if exist "%PY_EXE%" goto validate
set "PY_EXE=py.exe"
set "PY_ARGS=-3"
where py.exe >nul 2>nul
if errorlevel 1 goto use_path_python
"%PY_EXE%" %PY_ARGS% -c "import sys; sys.exit(0 if sys.platform == 'win32' and sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto use_path_python
goto validate

:use_path_python
set "PY_EXE=python.exe"
set "PY_ARGS="
where python.exe >nul 2>nul
if errorlevel 1 goto no_python

:validate
"%PY_EXE%" %PY_ARGS% -c "import sys; sys.exit(0 if sys.platform == 'win32' and sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto no_python

rem version/help must work without installing packages (for diagnostics and CI).
if /i "%~1"=="--version" goto run
if /i "%~1"=="--help" goto run
if /i "%~1"=="-h" goto run

if exist ".venv\Scripts\python.exe" goto use_venv
echo Creating private Python environment in this folder...
"%PY_EXE%" %PY_ARGS% -m venv .venv
if errorlevel 1 goto failed

:use_venv
set "PY_EXE=.venv\Scripts\python.exe"
set "PY_ARGS="
"%PY_EXE%" -c "import mss; from PIL import Image" >nul 2>nul
if not errorlevel 1 goto run

echo Native Windows screen-capture packages are missing.
echo Install the dependencies in this project's .venv? No administrator rights needed.
choice /C YN /N /M "Download requirements from PyPI [Y/N]? "
if errorlevel 2 goto dependency_declined
if errorlevel 1 goto install
goto failed

:install
"%PY_EXE%" -m pip install -r requirements-native.txt
if errorlevel 1 goto failed
"%PY_EXE%" -c "import mss; from PIL import Image"
if errorlevel 1 goto failed

:run
"%PY_EXE%" %PY_ARGS% desk.py --backend windows %*
if errorlevel 1 goto failed
exit /b 0

:no_python
echo FaraDesk requires native Windows Python 3.10 or newer (not WSL).
echo Install it from https://www.python.org/downloads/windows/ and retry.
goto failed

:dependency_declined
echo Installation cancelled. You can install requirements-native.txt manually in .venv.
exit /b 1

:failed
echo FaraDesk stopped with an error. Read docs\GUIDE.platforms.md.
if /i "%~1"=="--version" exit /b 1
if /i "%~1"=="--help" exit /b 1
pause
exit /b 1
