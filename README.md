# JARVIS 2.0

A local Windows voice assistant using Whisper for speech recognition and Ollama for local AI responses.

## First installation
1. Install Python 3.11 or newer.
2. Install Ollama and make sure the model `qwen2.5-coder:7b` is available.
3. Download this repository as a ZIP and extract it.
4. Run `setup.bat` once.
5. Double-click `run.bat` to launch JARVIS.

The first launch downloads the Whisper `base.en` speech model. After that, speech recognition can work offline. Ollama must be running locally; if needed, start it with `ollama serve`.

## Automatic updates
Every time `run.bat` starts, `update.py` checks this GitHub repository and downloads the latest application files. It preserves the local virtual environment, downloaded speech models, and local user data. Python packages are installed only when `requirements.txt` changes. If the network is unavailable, the updater reports the issue and tries to start the currently installed version.

## Supported direct commands
- Open Roblox (also recognizes common variants such as "open road blocks")
- Open Notepad
- Open Calculator
- Open File Explorer
- Open browser

Other requests are sent to the local Ollama model.

## Local data and safety
The updater preserves `.venv`, `models`, `jarvis_memory.json`, `settings.json`, `.env`, `data`, and `logs`. It does not delete personal files. The app does not run arbitrary shell commands.
