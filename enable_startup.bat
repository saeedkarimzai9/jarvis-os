@echo off
setlocal
cd /d "%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT=%STARTUP_DIR%\JARVIS.lnk"
if not exist "%STARTUP_DIR%" mkdir "%STARTUP_DIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $shortcut = $ws.CreateShortcut('%SHORTCUT%'); $shortcut.TargetPath = '%~dp0run.bat'; $shortcut.WorkingDirectory = '%~dp0'; $shortcut.WindowStyle = 7; $shortcut.Description = 'Start JARVIS when I sign in to Windows'; $shortcut.Save()"
if errorlevel 1 (
  echo Could not create the JARVIS startup shortcut.
  pause
  exit /b 1
)
echo.
echo JARVIS will now start automatically when you sign in to Windows.
echo This does not start the PC; it starts JARVIS after Windows loads.
pause
