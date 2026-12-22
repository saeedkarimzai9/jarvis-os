@echo off
title JARVIS 2.0
cd /d "%~dp0"
echo.
echo  JARVIS 2.0 - UPDATE CHECK
echo  ========================
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" update.py
  ".venv\Scripts\python.exe" jarvis.py
) else (
  python update.py
  python jarvis.py
)
if errorlevel 1 (
  echo.
  echo JARVIS stopped with an error. Read the message above.
  pause
)
