@echo off
setlocal
cd /d "%~dp0"
title IntelliCore AI - Enterprise Knowledge and Decision Assistant
if exist .venv\Scripts\python.exe goto setup
py -3 -m venv .venv
if errorlevel 1 python -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
:setup
.venv\Scripts\python.exe -c "import sys; assert (3,11) <= sys.version_info[:2] <= (3,14)"
if errorlevel 1 goto fail
if exist .venv\installed-v1 goto launch
echo First launch - installing Python packages...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo ok > .venv\installed-v1
:launch
echo Starting IntelliCore AI at http://127.0.0.1:8770
.venv\Scripts\python.exe app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Check the error above. Use Python 3.11 to 3.14 and internet for initial setup.
echo Open README.md for help.
pause
exit /b 1
