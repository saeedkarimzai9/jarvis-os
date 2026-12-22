import os
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from difflib import get_close_matches

import numpy as np
import sounddevice as sd
import requests
import pyttsx3
from faster_whisper import WhisperModel

APP_TITLE = "JARVIS 2.0"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = os.environ.get("JARVIS_MODEL", "qwen2.5-coder:7b")
WHISPER_MODEL = os.environ.get("JARVIS_WHISPER_MODEL", "base.en")
SAMPLE_RATE = 16000

ALIASES = {
    "open road blocks": "open roblox",
    "open row blocks": "open roblox",
    "open woblox": "open roblox",
    "open da browser": "open browser",
    "open the browser": "open browser",
    "open notepad": "open notepad",
    "open note pad": "open notepad",
    "open file explorer": "open explorer",
    "show me da files": "open explorer",
}

SYSTEM_PROMPT = """You are JARVIS, a concise local Windows assistant.
You are running locally through Ollama. Answer clearly and helpfully.
Do not claim you performed a computer action unless the app actually did it.
If a request requires an action not supported by this version, explain that.
Never ask for passwords, and never instruct the user to disable Windows security.
"""

class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("760x560")
        self.root.minsize(620, 460)
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.recording = False
        self.audio_chunks = []
        self.stream = None
        self.busy = False
        self.status = tk.StringVar(value="Loading offline speech recognition…")
        self._build_ui()
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", 178)
        threading.Thread(target=self._load_whisper, daemon=True).start()

    def _build_ui(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="JARVIS 2.0", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Local voice assistant • Whisper + Ollama", foreground="#666").pack(anchor="w", pady=(0, 8))
        self.chat = tk.Text(frame, wrap="word", state="disabled", font=("Segoe UI", 10))
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_configure("user", foreground="#1769aa")
        self.chat.tag_configure("jarvis", foreground="#16803c")
        row = ttk.Frame(frame); row.pack(fill="x", pady=10)
        self.entry = ttk.Entry(row); self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", lambda event: self.send_text())
        ttk.Button(row, text="Send", command=self.send_text).pack(side="left", padx=(0, 8))
        self.mic_button = ttk.Button(row, text="🎙 Start speaking", command=self.toggle_recording)
        self.mic_button.pack(side="left")
        ttk.Label(frame, textvariable=self.status).pack(anchor="w")
        self._append("JARVIS", "Ready. Type a message or press Start speaking.", "jarvis")

    def _append(self, who, text, tag):
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{who}: {text}\n\n", tag)
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _load_whisper(self):
        try:
            self.whisper = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
            self.root.after(0, lambda: self.status.set(f"Ready • Whisper {WHISPER_MODEL} • Ollama {OLLAMA_MODEL}"))
        except Exception as exc:
            error = str(exc)
            self.root.after(0, lambda error=error: self.status.set("Whisper failed to load; see setup notes."))
            self.root.after(0, lambda error=error: messagebox.showerror("Whisper error", error))

    def toggle_recording(self):
        if self.busy: return
        if not hasattr(self, "whisper"):
            messagebox.showinfo("Please wait", "Whisper is still loading."); return
        if not self.recording:
            self.audio_chunks = []; self.recording = True
            self.mic_button.configure(text="■ Stop recording")
            self.status.set("Listening… press Stop recording when finished.")
            try:
                self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=self._audio_callback)
                self.stream.start()
            except Exception as exc:
                self.recording = False; self.mic_button.configure(text="🎙 Start speaking")
                messagebox.showerror("Microphone error", str(exc))
        else:
            self.recording = False
            if self.stream:
                self.stream.stop(); self.stream.close(); self.stream = None
            self.mic_button.configure(text="🎙 Start speaking")
            self.status.set("Transcribing…")
            audio = np.concatenate(self.audio_chunks).flatten() if self.audio_chunks else np.array([], dtype=np.float32)
            threading.Thread(target=self._transcribe, args=(audio,), daemon=True).start()

    def _audio_callback(self, indata, frames, time_info, status):
        self.audio_chunks.append(indata.copy())

    def _transcribe(self, audio):
        try:
            if len(audio) < SAMPLE_RATE // 2:
                self.root.after(0, lambda: self.status.set("Recording was too short.")); return
            segments, info = self.whisper.transcribe(audio, language="en", beam_size=5, vad_filter=True)
            recognized = " ".join(seg.text.strip() for seg in segments).strip()
            self.root.after(0, lambda recognized=recognized: self._use_transcription(recognized))
        except Exception as exc:
            error = str(exc)
            self.root.after(0, lambda error=error: self.status.set(f"Transcription error: {error}"))

    def _use_transcription(self, text):
        if not text:
            self.status.set("I didn't catch that. Try again."); return
        self.entry.delete(0, "end"); self.entry.insert(0, text)
        self.status.set("Speech recognized. Press Send to continue.")

    def _normalize_command(self, text):
        cleaned = " ".join(text.lower().strip().split())
        if "roblox" in cleaned and any(word in cleaned for word in ("open", "launch", "start")):
            return "open roblox"
        if cleaned in ALIASES: return ALIASES[cleaned]
        match = get_close_matches(cleaned, ALIASES.keys(), n=1, cutoff=0.82)
        return ALIASES[match[0]] if match else cleaned

    def _launch_roblox(self):
        try:
            os.startfile("roblox-player:")
            return "Launching Roblox."
        except OSError:
            pass
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        versions_dir = os.path.join(local_app_data, "Roblox", "Versions")
        player_files = []
        if os.path.isdir(versions_dir):
            for folder in os.listdir(versions_dir):
                candidate = os.path.join(versions_dir, folder, "RobloxPlayerBeta.exe")
                if os.path.isfile(candidate): player_files.append(candidate)
        if player_files:
            newest_player = max(player_files, key=os.path.getmtime)
            subprocess.Popen([newest_player], shell=False)
            return "Launching the installed Roblox Player."
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "$app = Get-StartApps | Where-Object { $_.Name -match 'Roblox' } | Select-Object -First 1; "
                 "if ($app) { Start-Process ('shell:AppsFolder\\' + $app.AppID); exit 0 } else { exit 1 }"],
                capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0: return "Launching the Roblox app."
        except (OSError, subprocess.SubprocessError):
            pass
        return "I couldn't find Roblox installed on this Windows account. Install Roblox, then try again."

    def _confirm_open(self, target):
        """Require explicit approval before starting an app or opening a website."""
        return messagebox.askyesno(
            "JARVIS permission request",
            f"JARVIS wants to open:\n\n{target}\n\nAllow this action?"
        )

    def _handle_local_command(self, text):
        command = self._normalize_command(text)
        actions = {
            "open notepad": ["notepad.exe"],
            "open calculator": ["calc.exe"],
            "open explorer": ["explorer.exe"],
            "open browser": ["cmd", "/c", "start", "", "https://www.google.com"],
        }
        if command == "open roblox":
            if not self._confirm_open("Roblox"):
                return "Cancelled. I did not open Roblox."
            return self._launch_roblox()
        if command in actions:
            target = {
                "open notepad": "Notepad",
                "open calculator": "Calculator",
                "open explorer": "File Explorer",
                "open browser": "Google in your default browser",
            }[command]
            if not self._confirm_open(target):
                return f"Cancelled. I did not open {target}."
            subprocess.Popen(actions[command], shell=False)
            return f"Opening {target}."
        return None

    def send_text(self):
        text = self.entry.get().strip()
        if not text or self.busy: return
        self.entry.delete(0, "end"); self._append("You", text, "user")
        action_result = self._handle_local_command(text)
        if action_result:
            self._append("JARVIS", action_result, "jarvis"); self._speak(action_result); return
        self.busy = True; self.status.set("Thinking locally with Ollama…")
        threading.Thread(target=self._ask_ollama, args=(text,), daemon=True).start()

    def _ask_ollama(self, text):
        try:
            self.messages.append({"role": "user", "content": text})
            response = requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "messages": self.messages, "stream": False}, timeout=180)
            response.raise_for_status()
            answer = response.json()["message"]["content"].strip()
            self.messages.append({"role": "assistant", "content": answer})
            self.root.after(0, lambda answer=answer: self._finish_answer(answer))
        except Exception as exc:
            if self.messages and self.messages[-1].get("role") == "user": self.messages.pop()
            answer = f"I couldn't reach Ollama. Make sure Ollama is running and model '{OLLAMA_MODEL}' is installed. Details: {exc}"
            self.root.after(0, lambda answer=answer: self._finish_answer(answer))

    def _finish_answer(self, answer):
        self._append("JARVIS", answer, "jarvis"); self.status.set("Ready."); self.busy = False
        threading.Thread(target=self._speak, args=(answer,), daemon=True).start()

    def _speak(self, text):
        try: self.engine.say(text); self.engine.runAndWait()
        except Exception: pass

if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisApp(root)
    root.mainloop()
