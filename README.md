# JARVIS 3.0

A local Windows voice assistant using faster-whisper for speech recognition and Ollama for local AI responses.

## Install and launch
1. Install Python 3.11 or newer.
2. Install Ollama and make sure `qwen2.5-coder:7b` is available.
3. Run `setup.bat` once.
4. Double-click `run.bat`.

The app checks GitHub for updates whenever it launches. It preserves the local virtual environment, speech models, and user data. Ollama must be running locally; if needed, start it with `ollama serve`.

## Voice wake-up
After Whisper finishes loading, JARVIS automatically enters wake-word standby. Say **"Jarvis, wake up"**, then speak your command after the spoken prompt. It listens for a short command window and processes it. Use **PAUSE WAKE** to stop background microphone listening or **RESUME WAKE** to enable it again. The microphone is used for local recognition; the wake phrase is not sent to a cloud service.

The wake listener uses the configured Whisper model on the CPU. On slower PCs, wake detection may take a few seconds. You can set `JARVIS_WHISPER_MODEL=tiny.en` in the environment to use a smaller, faster English model (it downloads the model the first time).

## Supported direct commands
- Open Roblox (including common speech variants such as "open road blocks")
- Open Notepad, Calculator, File Explorer, Paint, Task Manager, or Windows Settings
- Open Downloads or Documents
- Open Google in the default browser or open YouTube
- Show PC information
- "Jarvis, go to sleep" pauses wake listening

JARVIS asks for confirmation before opening applications, folders, or websites. General questions are sent to the local Ollama model. It does not execute arbitrary shell commands.

## Local data and safety
The updater preserves `.venv`, `models`, `jarvis_memory.json`, `settings.json`, `.env`, `data`, and `logs`. It does not delete personal files. Never put passwords or API keys in chat.
