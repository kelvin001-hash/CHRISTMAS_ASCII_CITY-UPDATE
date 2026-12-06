@echo off
setlocal
cd /d "%~dp0"
title Christmas Night City 3D
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY (
  echo Python 3 was not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup, then run this file again.
  pause & exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo First run: creating a private Python environment...
  %PY% -m venv .venv || ( echo Could not create the environment. & pause & exit /b 1 )
)
if not exist ".venv\installed.flag" (
  echo Installing pygame-ce and numpy ^(needs internet, once only^)...
  ".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
  ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt || ( echo Install failed. Check your internet. & pause & exit /b 1 )
  echo ok> ".venv\installed.flag"
)
start "" ".venv\Scripts\pythonw.exe" city_v8.py %*
