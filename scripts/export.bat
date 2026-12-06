@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PYTHONIOENCODING=utf-8"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
title Mark and Cut - Export
"%PY%" main.py --cut %*
echo.
pause
