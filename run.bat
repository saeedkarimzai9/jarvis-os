@echo off
setlocal EnableExtensions
title JARVIS 2.0
cd /d "%~dp0"

echo.
echo  JARVIS 2.0 - ONE BUTTON STARTUP
echo  =================================

where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 or newer was not found.
  echo Install Python and enable "Add Python to PATH":
  echo https://www.python.org/downloads/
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
echo Checking for JARVIS updates and installing changed dependencies...
".venv\Scripts\python.exe" update.py

echo.
echo Locating Ollama...
set "OLLAMA_EXE="
for /f "delims=" %%I in ('where ollama 2^>nul') do if not defined OLLAMA_EXE set "OLLAMA_EXE=%%I"
if not defined OLLAMA_EXE if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not defined OLLAMA_EXE if exist "%ProgramFiles%\Ollama\ollama.exe" set "OLLAMA_EXE=%ProgramFiles%\Ollama\ollama.exe"

if not defined OLLAMA_EXE (
  echo Ollama is not installed.
  echo Install Ollama once from https://ollama.com/download/windows
  start "" "https://ollama.com/download/windows"
  echo After installation, run JARVIS again.
  pause
  exit /b 1
)

echo Checking the local Ollama service...
"%OLLAMA_EXE%" list >nul 2>nul
if errorlevel 1 (
  echo Ollama is installed but its service is not running. Starting it...
  start "" /min "%OLLAMA_EXE%" serve
)

set "OLLAMA_READY="
for /L %%N in (1,1,15) do (
  "%OLLAMA_EXE%" list > "%TEMP%\jarvis_ollama_models.txt" 2>nul
  if not errorlevel 1 set "OLLAMA_READY=1"
  if defined OLLAMA_READY goto :ollama_ready
  timeout /t 2 /nobreak >nul
)

echo Could not start the Ollama service.
echo Check that Ollama is installed correctly, then try again.
pause
exit /b 1

:ollama_ready
echo Ollama is running.
findstr /I /B /C:"qwen2.5-coder:7b " "%TEMP%\jarvis_ollama_models.txt" >nul
if errorlevel 1 (
  echo The main JARVIS model qwen2.5-coder:7b is missing.
  echo It is a several-GB download and is needed for chat.
  choice /C YN /M "Download the model now"
  if errorlevel 2 (
    echo Model download skipped. JARVIS cannot answer AI questions until it is installed.
    del "%TEMP%\jarvis_ollama_models.txt" >nul 2>nul
    pause
    exit /b 1
  )
  "%OLLAMA_EXE%" pull qwen2.5-coder:7b
  if errorlevel 1 (
    echo Model download failed. Check your internet connection and try again.
    del "%TEMP%\jarvis_ollama_models.txt" >nul 2>nul
    pause
    exit /b 1
  )
)

del "%TEMP%\jarvis_ollama_models.txt" >nul 2>nul
echo Local AI is ready.
echo.
echo Starting JARVIS...
".venv\Scripts\python.exe" jarvis.py
if errorlevel 1 (
  echo.
  echo JARVIS stopped with an error. Read the message above.
  pause
)
endlocal
