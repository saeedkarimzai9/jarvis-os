@echo off
setlocal
title JARVIS 2.0
cd /d "%~dp0"

echo.
echo  JARVIS 2.0 - AUTOMATIC STARTUP
echo  ==============================

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found.
  echo Install Python 3.11 or newer and enable Add Python to PATH.
  echo Download: https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating JARVIS Python environment...
  python -m venv .venv
  if errorlevel 1 (
    echo Could not create the Python environment.
    pause
    exit /b 1
  )
)

echo.
echo Checking for JARVIS updates and installing any new dependencies...
".venv\Scripts\python.exe" update.py

echo.
echo Starting JARVIS...
".venv\Scripts\python.exe" jarvis.py
if errorlevel 1 (
  echo.
  echo JARVIS stopped with an error. Read the message above.
  pause
)
endlocal
