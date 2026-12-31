@echo off
setlocal
chcp 65001 >nul
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Не найдено окружение .venv. Выполните шаги из раздела «Подготовка» в CONTRIBUTING.md.
  pause
  exit /b 1
)
"%PY%" -X utf8 -B "%~dp0..\office.py" "%~1"
if errorlevel 1 (echo ERROR & pause & exit /b 1)
pause
