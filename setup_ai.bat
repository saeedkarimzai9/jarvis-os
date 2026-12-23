@echo off
setlocal
title JARVIS - Local AI Setup
cd /d "%~dp0"

echo.
echo  JARVIS LOCAL AI SETUP
echo  =====================
echo  This checks for Ollama and the Qwen model.
echo.

where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama was not found.
  echo Install Ollama for Windows from:
  echo https://ollama.com/download/windows
  start "" "https://ollama.com/download/windows"
  echo.
  echo After installing Ollama, open it from the Start menu and run this file again.
  pause
  exit /b 1
)

echo Checking whether the Ollama service is running...
ollama list > "%TEMP%\jarvis_ollama_list.txt" 2>nul
if errorlevel 1 (
  del "%TEMP%\jarvis_ollama_list.txt" >nul 2>nul
  echo.
  echo Ollama is installed, but its local service did not respond.
  echo Open the Ollama app from the Windows Start menu, wait a few seconds,
  echo and run setup_ai.bat again.
  pause
  exit /b 1
)

findstr /I /C:"qwen2.5-coder:7b" "%TEMP%\jarvis_ollama_list.txt" >nul
if not errorlevel 1 (
  del "%TEMP%\jarvis_ollama_list.txt" >nul 2>nul
  echo Qwen is already installed. No model download is needed.
  echo.
  echo You can now double-click run.bat.
  pause
  exit /b 0
)

del "%TEMP%\jarvis_ollama_list.txt" >nul 2>nul
echo Qwen qwen2.5-coder:7b is not installed.
echo The download is approximately 4.7 GB and may take some time.
choice /C YN /M "Download the local AI model now"
if errorlevel 2 (
  echo Skipped. You can run setup_ai.bat later.
  pause
  exit /b 0
)

ollama pull qwen2.5-coder:7b
if errorlevel 1 (
  echo.
  echo The model download failed. Check your internet connection and Ollama,
  echo then run setup_ai.bat again.
  pause
  exit /b 1
)

echo.
echo Local AI model installed successfully.
echo Double-click run.bat to launch JARVIS.
pause
endlocal
