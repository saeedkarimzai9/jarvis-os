# JARVIS 5.0

A local Windows desktop and voice assistant. JARVIS uses **Ollama + Qwen** for local AI responses and **faster-whisper** for local speech recognition. It does not require a paid API key.

## What is included

- JARVIS desktop console with text input and speech output.
- Local AI chat through Ollama.
- Wake phrase and push-to-talk voice input.
- Windows app and folder actions with confirmation prompts.
- Window and browser-tab shortcuts.
- Local preferences, personality setting, and basic diagnostics.
- Launch-time GitHub updater that preserves local settings, memory, models, logs, and the Python virtual environment.
- Optional Windows sign-in startup shortcut.

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.11 or newer.
- Ollama for Windows.
- Internet access for the first setup (Python packages, Whisper model, and the Qwen model download).

The Qwen model is approximately 4.7 GB. It is downloaded separately by Ollama and is not included in the source ZIP.

## First-time setup

1. Install Python 3.11 or newer from https://www.python.org/downloads/ . During installation, enable **Add Python to PATH**.
2. Install Ollama from https://ollama.com/download/windows .
3. Extract the JARVIS ZIP into a normal folder, such as `C:\JARVIS`.
4. Double-click `setup.bat` once to install the Python environment and dependencies.
5. Double-click `setup_ai.bat` to check Ollama and install `qwen2.5-coder:7b` if it is missing. The script asks before downloading the model.
6. Double-click `run.bat` to update and launch JARVIS.

If the Ollama service is not running, open the **Ollama** app from the Windows Start menu, then run `setup_ai.bat` again.

## Everyday use

- Double-click `run.bat` to launch JARVIS. It checks GitHub for updates first.
- Say **"Jarvis, wake up"**, then speak a command after JARVIS responds.
- Use **PAUSE WAKE** to pause background microphone listening.
- Use **PUSH TO TALK** when you want to activate the microphone manually.
- Type questions into the command box for local Qwen responses.

On slower computers, set `JARVIS_WHISPER_MODEL=tiny.en` in Windows environment variables to use a smaller English speech model. The selected Whisper model downloads the first time it is used.

## Optional Windows startup

- Run `enable_startup.bat` to start JARVIS after you sign in to Windows.
- Run `disable_startup.bat` to remove the startup shortcut.

Startup runs JARVIS minimized. It does not start before Windows sign-in.

## Local files and privacy

JARVIS stores its learning notes, preferences, and diagnostics locally in the `data` folder. The microphone audio is used for local recognition and is not saved as a recording by the wake listener. Ollama runs on your PC at `http://127.0.0.1:11434`.

The updater preserves `.venv`, `models`, `data`, `logs`, `.env`, and local settings/memory files. It updates application source files from this repository. If the update check fails, it continues with the installed version.

JARVIS asks for confirmation before supported desktop actions. It does not provide unrestricted arbitrary shell-command execution. Keep Windows security features enabled.
