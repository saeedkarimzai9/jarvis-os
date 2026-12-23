# JARVIS 5.0

A local Windows desktop and voice assistant. JARVIS uses **Ollama + Qwen** for local AI responses and **faster-whisper** for local speech recognition. It does not require a paid API key.

## What is included

- JARVIS desktop console with text input and speech output.
- Local AI chat through Ollama.
- Wake phrase and push-to-talk voice input.
- Windows app and folder actions with confirmation prompts.
- Window and browser-tab shortcuts.
- Local preferences, personality setting, and basic diagnostics.
- Permission-controlled webcam preview with on-demand local AI image analysis, object identification, color description, and visible-label reading.
- Launch-time GitHub updater that preserves local settings, memory, models, logs, and the Python virtual environment.
- Optional Windows sign-in startup shortcut.

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.11 or newer.
- Ollama for Windows.
- Internet access for first-time Python package, speech model, and AI model downloads.

The chat Qwen model (`qwen2.5-coder:7b`) is approximately 4.7 GB. The optional camera vision model (`qwen2.5vl:3b`) is a separate multi-GB download. JARVIS asks before downloading either missing model. Models are downloaded by Ollama and are not included in the source ZIP.

## First-time setup

1. Install Python 3.11 or newer from https://www.python.org/downloads/ . During installation, enable **Add Python to PATH**.
2. Install Ollama once from https://ollama.com/download/windows .
3. Extract the JARVIS ZIP into a normal folder, such as `C:\\JARVIS`.
4. Double-click `run.bat`.

That is the normal one-button workflow. `run.bat` automatically:
- Creates JARVIS's Python virtual environment if it does not exist.
- Checks GitHub for the latest JARVIS files.
- Installs or updates Python packages when the requirements change.
- Finds Ollama, starts its local service if it is not already running, and checks the chat model.
- Offers to download the chat model if it is missing.
- Starts JARVIS.

You do not need to open Ollama manually or run `setup_ai.bat` for normal startup. The first-time installation of Python and Ollama themselves is still a separate step; JARVIS cannot run without those programs installed. Keep `setup.bat` as a manual repair option if the Python environment becomes damaged.

The optional camera vision model is checked when you first ask JARVIS to analyze a camera frame. JARVIS asks before its multi-GB download. Webcam activation also remains permission-controlled.

## Everyday use

- Double-click `run.bat` to launch JARVIS. It updates the app and prepares its local AI automatically.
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

JARVIS stores its learning notes, preferences, and diagnostics locally in the `data` folder. The microphone audio is used for local recognition and is not saved as a recording by the wake listener. Ollama runs on your PC at `http://127.0.0.1:11434`. The webcam remains off until you open the camera assistant and approve activation. Camera frames are sent only to your local Ollama service when you press **ANALYZE FRAME**; JARVIS does not continuously upload or record video.

The updater preserves `.venv`, `models`, `data`, `logs`, `.env`, and local settings/memory files. It updates application source files from this repository. If the update check fails, it continues with the installed version.

JARVIS asks for confirmation before supported desktop actions. It does not provide unrestricted arbitrary shell-command execution. Keep Windows security features enabled.
