@echo off
REM Aura Radar — desktop launcher (Windows)
REM Opens the dashboard in a native window using Edge WebView2.
REM The Flask server is started in the background if it isn't already running.

setlocal
cd /d "%~dp0"

REM The Microsoft Store `python` alias silently does nothing, so prefer a real
REM interpreter install first, then fall back to whatever is on PATH.
set "PY=C:\Users\26430\AppData\Local\Python\pythoncore-3.14-64\python.exe"
if exist "%PY%" goto run

where py >nul 2>nul && (
  set "PY=py"
  goto run
)
where python >nul 2>nul && (
  set "PY=python"
  goto run
)

echo [aura-desktop] Python not found. Install Python 3 and try again.
pause
exit /b 1

:run
"%PY%" desktop_app.py %*
endlocal
