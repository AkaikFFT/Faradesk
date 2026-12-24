@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || goto failed

rem Portable release contains its own Python and dependencies.
if exist "FaraDesk.exe" goto portable
if exist "runtime\FaraDesk.exe" goto portable_runtime

rem Source archive requires native Windows Python, never WSL.
rem Prefer an existing local venv.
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
echo Создание локального окружения Python...
"%PY_EXE%" %PY_ARGS% -m venv .venv
if errorlevel 1 goto failed

:use_venv
set "PY_EXE=.venv\Scripts\python.exe"
set "PY_ARGS="
rem Reinstall only if imports fail or requirements changed since last setup.
"%PY_EXE%" -c "import mss; from PIL import Image" >nul 2>nul
if errorlevel 1 goto install
if not exist ".venv\faradesk-requirements.txt" goto install
fc /b "requirements-native.txt" ".venv\faradesk-requirements.txt" >nul 2>nul
if not errorlevel 1 goto run

:install
echo Installing screen-capture packages into this local folder...
echo Установка зависимостей захвата экрана...
echo First launch needs an internet connection. No administrator rights needed.
echo При первом запуске нужен интернет. Права администратора не нужны.
"%PY_EXE%" -m pip --disable-pip-version-check install -r requirements-native.txt
if errorlevel 1 goto install_failed
"%PY_EXE%" -c "import mss; from PIL import Image"
if errorlevel 1 goto install_failed
copy /y "requirements-native.txt" ".venv\faradesk-requirements.txt" >nul
if errorlevel 1 goto failed
goto run

:portable
"FaraDesk.exe" --backend windows %*
if errorlevel 1 goto failed
exit /b 0

:portable_runtime
"runtime\FaraDesk.exe" --backend windows %*
if errorlevel 1 goto failed
exit /b 0

:run
"%PY_EXE%" %PY_ARGS% desk.py --backend windows %*
if errorlevel 1 goto failed
exit /b 0

:no_python
echo FaraDesk requires native Windows Python 3.10 or newer (not WSL).
echo Для исходников нужен Python 3.10+ в Windows (не WSL).
echo Download the portable Windows release, or install Python from
echo Скачай портативный релиз Windows или установи Python:
echo https://www.python.org/downloads/windows/ and retry.
goto failed

:install_failed
echo Dependency setup failed. Check your internet connection and folder write permissions.
echo Ошибка установки. Проверь интернет и права записи папки.
echo Retry start-windows.bat or download the portable Windows release.
echo Повтори запуск или скачай портативный архив Windows.
goto failed

:failed
echo FaraDesk stopped with an error. Read docs\GUIDE.platforms.md.
echo FaraDesk завершился с ошибкой. См. docs\GUIDE.platforms.md.
if /i "%~1"=="--version" exit /b 1
if /i "%~1"=="--help" exit /b 1
pause
exit /b 1
