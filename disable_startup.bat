@echo off
setlocal
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.lnk"
if exist "%SHORTCUT%" (
  del "%SHORTCUT%"
  echo JARVIS automatic startup has been disabled.
) else (
  echo No JARVIS startup shortcut was found.
)
pause
