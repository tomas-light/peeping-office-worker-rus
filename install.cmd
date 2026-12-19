@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%PY%" (
  "%PY%" -B "%~dp0office.py" install
) else (
  py -3.12 -B "%~dp0office.py" install
)
if errorlevel 1 (echo ERROR & pause & exit /b 1)
pause
