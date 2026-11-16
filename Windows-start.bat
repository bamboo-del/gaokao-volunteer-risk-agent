@echo off
setlocal
cd /d "%~dp0"
echo Starting Gaokao Advisor System...
echo API keys can be configured in the web UI: API Settings.

set "PYTHON_EXE="
set "PYTHON_ARGS="

if exist "%~dp0runtime\python\python.exe" (
  set "PYTHON_EXE=%~dp0runtime\python\python.exe"
  goto found_python
)

python -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_EXE=python"
  goto found_python
)

py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_EXE=py"
  set "PYTHON_ARGS=-3"
  goto found_python
)

python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_EXE=python3"
  goto found_python
)

echo.
echo Python runtime was not found in this folder.
echo Trying to download portable Python runtime automatically...
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $dest='%~dp0runtime\python'; $zip=Join-Path $env:TEMP 'gaokao-python-3.12.10-embed-amd64.zip'; New-Item -ItemType Directory -Force -Path $dest | Out-Null; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $zip; Expand-Archive -Path $zip -DestinationPath $dest -Force"
if exist "%~dp0runtime\python\python.exe" (
  set "PYTHON_EXE=%~dp0runtime\python\python.exe"
  goto found_python
)

echo.
echo Could not prepare Python runtime.
echo Please unzip the full package again and make sure runtime\python was not removed.
echo You can also install Python 3.11+ from:
echo https://www.python.org/downloads/windows/
echo.
pause
exit /b 1

:found_python
echo Using Python: %PYTHON_EXE% %PYTHON_ARGS%
if not exist "server.py" (
  echo Missing server.py. Please unzip the full package again.
  pause
  exit /b 1
)
if not exist "advisor_modules.py" (
  echo Missing advisor_modules.py. Please unzip the full package again.
  pause
  exit /b 1
)
if not exist "score_segments.py" (
  echo Missing score_segments.py. Please unzip the full package again.
  pause
  exit /b 1
)
echo The browser will open automatically after the local service is ready.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 5; Start-Process 'http://127.0.0.1:8765/'"
"%PYTHON_EXE%" %PYTHON_ARGS% -c "import os, runpy, sys; sys.path.insert(0, os.getcwd()); runpy.run_path('server.py', run_name='__main__')"
if errorlevel 1 (
  echo.
  echo Server failed to start. Keep this window open and send a screenshot.
  echo.
)
pause
