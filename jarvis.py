import os
import re
import json
import platform
import subprocess
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from difflib import get_close_matches
from datetime import datetime

import numpy as np
import sounddevice as sd
import requests
import pyttsx3
from faster_whisper import WhisperModel

APP_TITLE = "J.A.R.V.I.S"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = os.environ.get("JARVIS_MODEL", "qwen2.5-coder:7b")
WHISPER_MODEL = os.environ.get("JARVIS_WHISPER_MODEL", "base.en")
SAMPLE_RATE = 16000
WAKE_CHUNK_SECONDS = 3.0
COMMAND_SECONDS = 6

BG = "#08111f"
PANEL = "#101d30"
PANEL_2 = "#14243a"
ACCENT = "#28b8ff"
TEXT = "#e8f3ff"
MUTED = "#8ea6bd"
GREEN = "#45dfad"
RED = "#ff647c"

ALIASES = {
    "open road blocks": "open roblox", "open row blocks": "open roblox",
    "open woblox": "open roblox", "open note pad": "open notepad",
    "open file explorer": "open explorer", "show me da files": "open explorer",
    "open chrome": "open browser", "open google": "open browser",
    "open downloads folder": "open downloads", "show downloads": "open downloads",
    "open documents folder": "open documents", "show documents": "open documents",
    "open this code": "open discord", "open dis cord": "open discord",
    "open disk cord": "open discord", "open discord app": "open discord",
}
SYSTEM_PROMPT = """You are JARVIS, a concise local Windows assistant.
You run locally through Ollama. Answer clearly and helpfully.
Do not claim you performed a computer action unless the app actually did it.
You cannot execute arbitrary commands. Never ask for passwords or tell the user to disable Windows security.
"""

class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS 5.0")
        self.root.geometry("1120x760")
        self.root.minsize(820, 600)
        self.root.configure(bg=BG)
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.learning_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        self.learning_file = os.path.join(self.learning_dir, "jarvis_learning.json")
        self.chats_file = os.path.join(self.learning_dir, "chat_history.json")
        self.settings_file = os.path.join(self.learning_dir, "settings.json")
        self.settings = self._load_settings()
        self.chat_threads = self._load_chats()
        self.active_chat_id = next(iter(self.chat_threads), None)
        if not self.active_chat_id:
            self._new_chat_data()
        self.diagnostics_file = os.path.join(self.learning_dir, "diagnostics.jsonl")
        self.learning_data = self._load_learning_data()
        self.busy = False
        self.recording = False
        self.audio_chunks = []
        self.stream = None
        self.wake_enabled = True
        self.wake_busy = False
        self.closing = False
        self.status = tk.StringVar(value="INITIALIZING • Loading speech engine")
        self.wake_status = tk.StringVar(value="WAKE WORD: STARTING")
        self._build_ui()
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", 178)
        threading.Thread(target=self._load_whisper, daemon=True).start()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 23, "bold"))
        style.configure("Accent.TButton", background=ACCENT, foreground="#061321", borderwidth=0,
                        padding=(15, 9), font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#73d4ff")])
        style.configure("Dark.TButton", background=PANEL_2, foreground=TEXT, borderwidth=0,
                        padding=(12, 9), font=("Segoe UI", 9, "bold"))
        style.map("Dark.TButton", background=[("active", "#203955")])

        outer = tk.Frame(self.root, bg=BG, padx=22, pady=18)
        outer.pack(fill="both", expand=True)
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 15))
        logo = tk.Frame(header, bg=BG)
        logo.pack(side="left")
        tk.Label(logo, text="◉", fg=ACCENT, bg=BG, font=("Segoe UI Symbol", 28)).pack(side="left", padx=(0, 10))
        titles = tk.Frame(logo, bg=BG); titles.pack(side="left")
        ttk.Label(titles, text="J.A.R.V.I.S", style="Title.TLabel").pack(anchor="w")
        ttk.Label(titles, text="LOCAL INTELLIGENCE • WINDOWS CONTROL", style="Muted.TLabel").pack(anchor="w")
        self.wake_pill = tk.Label(header, textvariable=self.wake_status, bg=PANEL_2, fg=GREEN,
                                  padx=13, pady=8, font=("Segoe UI", 9, "bold"))
        self.wake_pill.pack(side="right", pady=8)

        statusbar = tk.Frame(outer, bg=PANEL, padx=14, pady=10)
        statusbar.pack(fill="x", pady=(0, 12))
        tk.Label(statusbar, text="●", fg=GREEN, bg=PANEL, font=("Segoe UI", 12)).pack(side="left")
        self.status_label = tk.Label(statusbar, textvariable=self.status, fg=MUTED, bg=PANEL,
                                     font=("Segoe UI", 9))
        self.status_label.pack(side="left", padx=8)
        tk.Label(statusbar, text="MICROPHONE STANDBY / ACTIVE", fg=MUTED, bg=PANEL,
                 font=("Segoe UI", 8, "bold")).pack(side="right")

        chat_area = tk.Frame(outer, bg=BG)
        chat_area.pack(fill="both", expand=True)
        sidebar = tk.Frame(chat_area, bg=PANEL, width=190, padx=10, pady=12)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="CHATS", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Button(sidebar, text="+ NEW CHAT", style="Dark.TButton",
                   command=self._new_chat).pack(fill="x", pady=(0, 8))
        self.chat_list = tk.Listbox(sidebar, bg="#0b1727", fg=TEXT, selectbackground="#1d5e85",
                                    selectforeground="white", relief="flat", borderwidth=0,
                                    highlightthickness=0, font=("Segoe UI", 9), activestyle="none")
        self.chat_list.pack(fill="both", expand=True)
        self.chat_list.bind("<<ListboxSelect>>", self._select_chat)
        ttk.Button(sidebar, text="⚙ PERSONALITY", style="Dark.TButton",
                   command=self._open_personality_settings).pack(fill="x", pady=(10, 0))

        chat_panel = tk.Frame(chat_area, bg=BG, padx=22, pady=16)
        chat_panel.pack(side="left", fill="both", expand=True)
        top_line = tk.Frame(chat_panel, bg=BG)
        top_line.pack(fill="x", pady=(0, 14))
        self.chat_title = tk.Label(top_line, text="NEW CONVERSATION", bg=BG, fg=TEXT,
                                   font=("Segoe UI", 13, "bold"))
        self.chat_title.pack(side="left")
        tk.Label(top_line, text="LOCAL MODEL  •  QWEN", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="right")
        self.chat = tk.Text(chat_panel, wrap="word", state="disabled", bg=BG, fg=TEXT,
                            insertbackground=TEXT, relief="flat", bd=0, padx=18, pady=14,
                            font=("Segoe UI", 11), spacing1=5, spacing3=12)
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_configure("user", foreground="#b8e6ff", background="#18334b",
                                font=("Segoe UI", 10, "bold"), justify="right",
                                lmargin1=180, lmargin2=180, rmargin=12, spacing1=12, spacing3=5)
        self.chat.tag_configure("jarvis", foreground=GREEN, font=("Segoe UI", 10, "bold"),
                                lmargin1=12, lmargin2=12, spacing1=12, spacing3=5)
        self.chat.tag_configure("userbody", foreground=TEXT, background="#18334b",
                                font=("Segoe UI", 11), lmargin1=180, lmargin2=180,
                                rmargin=12, spacing1=2, spacing3=14)
        self.chat.tag_configure("body", foreground=TEXT, font=("Segoe UI", 11),
                                lmargin1=12, lmargin2=12, rmargin=90, spacing1=2, spacing3=16)
        self._refresh_chat_list()
        self._render_active_chat()

        controls = tk.Frame(outer, bg=BG)
        controls.pack(fill="x", pady=(12, 0))
        self.entry = tk.Entry(controls, bg=PANEL_2, fg=TEXT, insertbackground=TEXT, relief="flat",
                              font=("Segoe UI", 11), bd=0)
        self.entry.pack(side="left", fill="x", expand=True, ipady=12, padx=(0, 8))
        self.entry.bind("<Return>", lambda event: self.send_text())
        ttk.Button(controls, text="SEND  ➤", style="Accent.TButton", command=self.send_text).pack(side="left", padx=(0, 7))
        self.wake_button = ttk.Button(controls, text="PAUSE WAKE", style="Dark.TButton", command=self.toggle_wake)
        self.wake_button.pack(side="left", padx=(0, 7))
        self.mic_button = ttk.Button(controls, text="PUSH TO TALK", style="Dark.TButton", command=self.toggle_recording)
        self.mic_button.pack(side="left")
        ttk.Label(outer, text="Voice wake-up is processed locally. The microphone can be paused at any time.",
                  style="Muted.TLabel").pack(anchor="w", pady=(9, 0))

    def _load_settings(self):
        try:
            with open(self.settings_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            value = int(data.get("personality", 0))
            return {"personality": max(-1000, min(1000, value))}
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return {"personality": 0}

    def _save_settings(self):
        os.makedirs(self.learning_dir, exist_ok=True)
        temp = self.settings_file + ".tmp"
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(self.settings, file, indent=2)
        os.replace(temp, self.settings_file)

    def _personality_instruction(self):
        value = int(self.settings.get("personality", 0))
        if value <= -700:
            style = "Very reserved, formal, concise, and strictly professional. Avoid jokes and expressive language."
        elif value <= -250:
            style = "Calm, direct, restrained, and professional. Keep humor low."
        elif value < 250:
            style = "Balanced, natural, clear, and helpful. Match the user's tone without overdoing it."
        elif value < 700:
            style = "Friendly, expressive, conversational, and lightly humorous when appropriate."
        else:
            style = "Highly energetic, playful, expressive, and creative, while remaining clear and respectful."
        return f"Personality slider: {value} on a scale from -1000 to +1000. Response style: {style}"

    def _open_personality_settings(self):
        window = tk.Toplevel(self.root)
        window.title("JARVIS Personality")
        window.configure(bg=PANEL)
        window.geometry("520x300")
        window.resizable(False, False)
        window.transient(self.root)
        tk.Label(window, text="PERSONALITY SETTINGS", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=22, pady=(20, 5))
        tk.Label(window, text="Adjust how JARVIS communicates. Changes are saved on this PC.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=22)
        value_var = tk.IntVar(value=int(self.settings.get("personality", 0)))
        value_label = tk.Label(window, text=str(value_var.get()), bg=PANEL, fg=ACCENT,
                               font=("Segoe UI", 18, "bold"))
        value_label.pack(pady=(18, 0))
        def update_label(value):
            value_label.configure(text=str(int(float(value))))
        slider = tk.Scale(window, from_=-1000, to=1000, orient="horizontal",
                          resolution=1, variable=value_var, command=update_label,
                          showvalue=False, length=450, bg=PANEL, fg=TEXT,
                          troughcolor="#263d55", highlightthickness=0,
                          activebackground=ACCENT, bd=0)
        slider.pack(padx=22, pady=8)
        labels = tk.Frame(window, bg=PANEL)
        labels.pack(fill="x", padx=28)
        tk.Label(labels, text="−1000  Reserved", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(side="left")
        tk.Label(labels, text="Balanced  0", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(side="left", expand=True)
        tk.Label(labels, text="Expressive  +1000", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(side="right")
        def save_and_close():
            self.settings["personality"] = max(-1000, min(1000, int(value_var.get())))
            self._save_settings()
            window.destroy()
            self.status.set(f"Personality saved: {self.settings['personality']:+d}")
        ttk.Button(window, text="SAVE PERSONALITY", style="Accent.TButton",
                   command=save_and_close).pack(pady=18)

    def _load_chats(self):
        os.makedirs(self.learning_dir, exist_ok=True)
        try:
            with open(self.chats_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {}

    def _save_chats(self):
        try:
            os.makedirs(self.learning_dir, exist_ok=True)
            temp = self.chats_file + ".tmp"
            with open(temp, "w", encoding="utf-8") as file:
                json.dump(self.chat_threads, file, ensure_ascii=False, indent=2)
            os.replace(temp, self.chats_file)
        except OSError as exc:
            self._record_diagnostic("chat_history_save_error", str(exc))

    def _new_chat_data(self):
        chat_id = datetime.now().strftime("%Y%m%d%H%M%S%f")
        self.chat_threads[chat_id] = {
            "title": "New conversation",
            "created": datetime.now().isoformat(timespec="seconds"),
            "messages": []
        }
        self.active_chat_id = chat_id
        self._save_chats()
        return chat_id

    def _new_chat(self):
        if self.busy:
            self.status.set("Wait for the current reply before starting another chat.")
            return
        self._new_chat_data()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._refresh_chat_list()
        self._render_active_chat()
        self.entry.focus_set()

    def _refresh_chat_list(self):
        if not hasattr(self, "chat_list"):
            return
        self.chat_list.delete(0, "end")
        self.chat_list_ids = sorted(
            self.chat_threads,
            key=lambda key: self.chat_threads[key].get("created", ""),
            reverse=True
        )
        for chat_id in self.chat_list_ids:
            title = self.chat_threads[chat_id].get("title", "Conversation")
            self.chat_list.insert("end", title[:25])
            if chat_id == self.active_chat_id:
                index = self.chat_list_ids.index(chat_id)
                self.chat_list.selection_set(index)
                self.chat_list.activate(index)

    def _select_chat(self, event=None):
        if self.busy:
            self._refresh_chat_list()
            return
        selection = self.chat_list.curselection()
        if not selection:
            return
        index = selection[0]
        if index >= len(self.chat_list_ids):
            return
        self.active_chat_id = self.chat_list_ids[index]
        history = self.chat_threads[self.active_chat_id].get("messages", [])
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}] + list(history)
        self._render_active_chat()

    def _render_active_chat(self):
        if not hasattr(self, "chat"):
            return
        thread = self.chat_threads.get(self.active_chat_id, {})
        self.chat_title.configure(text=thread.get("title", "CONVERSATION").upper()[:45])
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        history = thread.get("messages", [])
        if not history:
            self.chat.insert("end", "◉  JARVIS\n", "jarvis")
            self.chat.insert("end", "What would you like to work on?\n\nYour conversations are saved locally on this PC.", "body")
        else:
            for item in history:
                role = item.get("role")
                if role == "user":
                    self.chat.insert("end", "YOU\n", "user")
                    self.chat.insert("end", item.get("content", "") + "\n\n", "userbody")
                else:
                    self.chat.insert("end", "◉  JARVIS\n", "jarvis")
                    self.chat.insert("end", item.get("content", "") + "\n\n", "body")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _save_chat_line(self, role, content):
        thread = self.chat_threads.get(self.active_chat_id)
        if not thread:
            return
        history = thread.setdefault("messages", [])
        history.append({"role": role, "content": str(content), "time": datetime.now().isoformat(timespec="seconds")})
        thread["messages"] = history[-200:]
        if role == "user" and thread.get("title") == "New conversation":
            title = " ".join(str(content).split())[:28]
            thread["title"] = title + ("…" if len(str(content)) > 28 else "")
            self._refresh_chat_list()
            self.chat_title.configure(text=thread["title"].upper()[:45])
        self._save_chats()

    def _load_learning_data(self):
        """Load small local preferences and usage counters; never stores audio."""
        os.makedirs(self.learning_dir, exist_ok=True)
        try:
            with open(self.learning_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, dict):
                data.setdefault("notes", [])
                data.setdefault("command_counts", {})
                data.setdefault("feedback", [])
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {"notes": [], "command_counts": {}, "feedback": []}

    def _save_learning_data(self):
        os.makedirs(self.learning_dir, exist_ok=True)
        temp_path = self.learning_file + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(self.learning_data, file, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.learning_file)

    def _record_diagnostic(self, kind, detail):
        """Append a bounded, text-only diagnostic event. Microphone audio is never saved."""
        try:
            os.makedirs(self.learning_dir, exist_ok=True)
            event = {"time": datetime.now().isoformat(timespec="seconds"),
                     "type": str(kind)[:40], "detail": str(detail)[:700]}
            with open(self.diagnostics_file, "a", encoding="utf-8") as file:
                file.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _record_command_use(self, text):
        key = " ".join(text.lower().split())[:100]
        counts = self.learning_data.setdefault("command_counts", {})
        counts[key] = int(counts.get(key, 0)) + 1
        # Keep the profile small and local.
        if len(counts) > 100:
            least_used = sorted(counts, key=counts.get)[:len(counts) - 100]
            for item in least_used:
                counts.pop(item, None)
        self._save_learning_data()

    def _run_diagnostics(self):
        """Run read-only checks for JARVIS services; does not change PC settings."""
        results = []
        results.append(("Python", platform.python_version()))
        results.append(("Speech model", "Loaded" if hasattr(self, "whisper") else "Still loading or unavailable"))
        try:
            response = requests.get("http://127.0.0.1:11434/api/tags", timeout=2)
            response.raise_for_status()
            model_names = [item.get("name", "") for item in response.json().get("models", [])]
            model_state = "Ollama online"
            if OLLAMA_MODEL not in model_names:
                model_state += f"; configured model {OLLAMA_MODEL} not listed"
            results.append(("Local AI", model_state))
        except Exception as exc:
            results.append(("Local AI", "Ollama not reachable (" + str(exc)[:100] + ")"))
            self._record_diagnostic("ollama_health_check", str(exc))
        try:
            devices = sd.query_devices()
            inputs = [d.get("name", "Unknown") for d in devices if d.get("max_input_channels", 0) > 0]
            results.append(("Microphone", "Available: " + ", ".join(inputs[:3]) if inputs else "No input device detected"))
        except Exception as exc:
            results.append(("Microphone", "Check failed: " + str(exc)[:100]))
            self._record_diagnostic("microphone_health_check", str(exc))
        try:
            os.makedirs(self.learning_dir, exist_ok=True)
            probe = os.path.join(self.learning_dir, ".jarvis_write_test")
            with open(probe, "w", encoding="utf-8") as file:
                file.write("ok")
            os.remove(probe)
            results.append(("Local memory", "Readable and writable"))
        except Exception as exc:
            results.append(("Local memory", "Not writable: " + str(exc)[:100]))
        return "JARVIS SYSTEM CHECK\\n" + "\\n".join(f"{name}: {value}" for name, value in results)

    def _handle_learning_command(self, text):
        cleaned = text.strip()
        lower = cleaned.lower()
        if lower in ("system check", "run diagnostics", "check systems", "jarvis system check"):
            return self._run_diagnostics()
        if lower.startswith(("remember that ", "remember ")):
            note = cleaned.split(" ", 1)[1].strip()
            if note.lower().startswith("that "):
                note = note[5:].strip()
            if not note:
                return "Tell me what you want me to remember."
            notes = self.learning_data.setdefault("notes", [])
            notes.append({"text": note[:400], "saved": datetime.now().isoformat(timespec="seconds")})
            self.learning_data["notes"] = notes[-50:]
            self._save_learning_data()
            return "Saved that preference in my local learning file. You can inspect or delete data/jarvis_learning.json."
        if lower in ("what have you learned", "show what you learned", "show my preferences"):
            notes = self.learning_data.get("notes", [])
            if not notes:
                return "I haven't saved any preferences yet. Say: remember that I prefer short answers."
            return "Here is what I have saved locally:\n" + "\n".join("• " + n.get("text", "") for n in notes[-15:])
        if lower in ("review yourself", "review your performance", "how are you improving", "improve yourself"):
            counts = self.learning_data.get("command_counts", {})
            top = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:8]
            feedback = self.learning_data.get("feedback", [])
            summary = [f"Commands tracked: {sum(counts.values())}",
                       f"Saved preferences: {len(self.learning_data.get('notes', []))}",
                       f"Feedback reports: {len(feedback)}"]
            if top:
                summary.append("Most-used requests: " + ", ".join(f"{name} ({count})" for name, count in top))
            summary.append("I can learn preferences and track problems, but code upgrades are staged and must pass tests before they replace the app.")
            return "\n".join(summary)
        if lower in ("that was wrong", "you made a mistake", "that didn't work", "that did not work"):
            entry = {"time": datetime.now().isoformat(timespec="seconds"), "text": cleaned}
            feedback = self.learning_data.setdefault("feedback", [])
            feedback.append(entry)
            self.learning_data["feedback"] = feedback[-50:]
            self._save_learning_data()
            self._record_diagnostic("user_feedback", cleaned)
            return "I logged that feedback. Tell me what went wrong so I can record the specific problem."
        return None

    def _append(self, who, text, tag):
        self.chat.configure(state="normal")
        if tag == "user":
            self.chat.insert("end", "YOU\n", "user")
            self.chat.insert("end", text + "\n\n", "userbody")
        else:
            self.chat.insert("end", "◉  JARVIS\n", "jarvis")
            self.chat.insert("end", text + "\n\n", "body")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _set_status(self, text):
        self.root.after(0, lambda: self.status.set(text))

    def _load_whisper(self):
        try:
            self.whisper = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
            self._set_status(f"READY • Whisper {WHISPER_MODEL} • Ollama {OLLAMA_MODEL}")
            self.root.after(0, self._wake_ready)
        except Exception as exc:
            error = str(exc)
            self._set_status("Speech engine failed to load")
            self.root.after(0, lambda: messagebox.showerror("Speech engine error", error))

    def _wake_ready(self):
        if self.wake_enabled:
            self.wake_status.set("● WAKE WORD: LISTENING")
            self.wake_pill.configure(fg=GREEN)
            threading.Thread(target=self._wake_loop, daemon=True).start()

    def toggle_wake(self):
        self.wake_enabled = not self.wake_enabled
        if self.wake_enabled:
            self.wake_button.configure(text="PAUSE WAKE")
            if hasattr(self, "whisper") and not self.wake_busy:
                self.wake_status.set("● WAKE WORD: LISTENING")
                threading.Thread(target=self._wake_loop, daemon=True).start()
        else:
            self.wake_button.configure(text="RESUME WAKE")
            self.wake_status.set("○ WAKE WORD: PAUSED")
            self.wake_pill.configure(fg=RED)
            self._set_status("Wake-word listening paused")

    def _prepare_audio(self, audio):
        """Gently lift quiet speech without allowing unlimited microphone gain."""
        audio = np.asarray(audio, dtype=np.float32).flatten()
        if audio.size == 0:
            return audio
        audio = np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0)
        peak = float(np.max(np.abs(audio)))
        rms = float(np.sqrt(np.mean(np.square(audio)))) if audio.size else 0.0
        # Ignore near-silence; otherwise cap gain to avoid amplifying room hiss too much.
        if rms >= 0.003:
            gain = min(4.0, 0.10 / rms)
            audio = audio * gain
        # Keep the signal safely below digital clipping.
        peak = float(np.max(np.abs(audio)))
        if peak > 0.95:
            audio = audio * (0.95 / peak)
        return np.ascontiguousarray(audio, dtype=np.float32)

    def _transcribe_audio(self, audio, wake_mode=False):
        prepared = self._prepare_audio(audio)
        segments, _ = self.whisper.transcribe(
            prepared,
            language="en",
            beam_size=3,
            vad_filter=not wake_mode,
            condition_on_previous_text=False,
            no_speech_threshold=0.55,
            log_prob_threshold=-1.0,
            temperature=0.0,
            initial_prompt=(
                "JARVIS. Windows app names: Discord, Roblox, OBS Studio, "
                "Google Chrome, Microsoft Edge, Notepad, Calculator, "
                "File Explorer, Paint, Task Manager, Steam. "
                "Computer commands: open installed apps, switch window, previous window, "
                "show all windows, switch tab, previous tab, new tab, close tab, "
                "minimize window, maximize window, close window."
            ),
        )
        return " ".join(seg.text.strip() for seg in segments).strip()

    def _wake_loop(self):
        if self.wake_busy or not self.wake_enabled or self.closing:
            return
        self.wake_busy = True
        try:
            while self.wake_enabled and not self.closing:
                if self.busy or self.recording:
                    time.sleep(0.3)
                    continue
                chunk = sd.rec(int(WAKE_CHUNK_SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                               channels=1, dtype="float32")
                sd.wait()
                if not self.wake_enabled or self.closing:
                    break
                text = self._transcribe_audio(chunk.flatten(), wake_mode=True).lower()
                normalized = " ".join(text.replace(",", " ").replace(".", " ").split())
                # Do not require the user to pronounce the R in “Jarvis”. Whisper may
                # hear “Jayvis” or “Javis”, and may occasionally miss the name entirely.
                # Accept “wake up” on its own as the easiest wake phrase.
                wake_names = ("jarvis", "jayvis", "javis", "jerv is", "jarviss", "jarvies")
                has_name = any(name in normalized for name in wake_names)
                wake_detected = ("wake up" in normalized or
                                 (has_name and any(x in normalized for x in ("wake", "hey", "hello", "hi"))))
                if wake_detected:
                    self._set_status("WAKE WORD DETECTED • Listening for your command")
                    self.root.after(0, lambda: self.wake_status.set("● JARVIS: AWAKE"))
                    self.root.after(0, lambda: self.wake_pill.configure(fg=ACCENT))
                    self._speak("I'm listening.")
                    command_audio = sd.rec(int(COMMAND_SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                                           channels=1, dtype="float32")
                    sd.wait()
                    command = self._transcribe_audio(command_audio.flatten())
                    if command:
                        command = command.strip()
                        self.root.after(0, lambda command=command: self._process_message(command))
                    self._set_status("READY • Say “Jarvis, wake up”")
                    self.root.after(0, lambda: self.wake_status.set("● WAKE WORD: LISTENING"))
                    self.root.after(0, lambda: self.wake_pill.configure(fg=GREEN))
        except Exception as exc:
            error = str(exc)
            self._set_status("Microphone issue: " + error[:100])
            self.root.after(0, lambda: self.wake_status.set("○ WAKE WORD: MIC ERROR"))
            self.root.after(0, lambda: self.wake_pill.configure(fg=RED))
        finally:
            self.wake_busy = False
            if self.wake_enabled and not self.closing and hasattr(self, "whisper"):
                # Restart after a pause or a temporary microphone interruption.
                self.root.after(1200, lambda: threading.Thread(target=self._wake_loop, daemon=True).start()
                                if self.wake_enabled and not self.wake_busy else None)

    def toggle_recording(self):
        if self.busy:
            return
        if not hasattr(self, "whisper"):
            messagebox.showinfo("Please wait", "Speech recognition is still loading.")
            return
        if not self.recording:
            self.audio_chunks = []
            self.recording = True
            self.mic_button.configure(text="STOP RECORDING")
            self.status.set("Recording your message…")
            try:
                self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                             callback=self._audio_callback)
                self.stream.start()
            except Exception as exc:
                self.recording = False
                self.mic_button.configure(text="PUSH TO TALK")
                messagebox.showerror("Microphone error", str(exc))
        else:
            self.recording = False
            if self.stream:
                self.stream.stop(); self.stream.close(); self.stream = None
            self.mic_button.configure(text="PUSH TO TALK")
            audio = np.concatenate(self.audio_chunks).flatten() if self.audio_chunks else np.array([], dtype=np.float32)
            threading.Thread(target=self._manual_transcribe, args=(audio,), daemon=True).start()

    def _audio_callback(self, indata, frames, time_info, status):
        self.audio_chunks.append(indata.copy())

    def _manual_transcribe(self, audio):
        try:
            if len(audio) < SAMPLE_RATE // 2:
                self._set_status("Recording was too short")
                return
            recognized = self._transcribe_audio(audio)
            self.root.after(0, lambda: self._process_message(recognized) if recognized else self.status.set("I didn't catch that."))
        except Exception as exc:
            self._set_status("Transcription error: " + str(exc)[:120])

    def _normalize_command(self, text):
        cleaned = " ".join(text.lower().strip().split())
        if any(phrase in cleaned for phrase in ("open this code", "open dis cord", "open disk cord")):
            return "open discord"
        if "discord" in cleaned and any(w in cleaned for w in ("open", "launch", "start", "switch")):
            return "open discord"
        if "roblox" in cleaned and any(w in cleaned for w in ("open", "launch", "start")):
            return "open roblox"
        aliases = {
            "next window": "switch window", "switch windows": "switch window",
            "previous windows": "previous window", "go to next window": "switch window",
            "show windows": "show all windows", "task view": "show all windows",
            "next tab": "switch tab", "go to next tab": "switch tab",
            "previous browser tab": "previous tab", "go to previous tab": "previous tab",
            "close current tab": "close tab", "open another tab": "new tab",
            "minimize this window": "minimize window", "maximize this window": "maximize window",
        }
        if cleaned in aliases:
            return aliases[cleaned]
        if cleaned in ALIASES:
            return ALIASES[cleaned]
        match = get_close_matches(cleaned, ALIASES.keys(), n=1, cutoff=0.82)
        return ALIASES[match[0]] if match else cleaned

    def _confirm_action(self, description):
        return messagebox.askyesno("JARVIS permission request",
            f"JARVIS wants permission to:\n\n{description}\n\nAllow this action?")

    def _find_discord_installation(self):
        """Find the installed Discord desktop app without launching a browser."""
        local = os.environ.get("LOCALAPPDATA", "")
        candidates = []
        if local:
            discord_root = os.path.join(local, "Discord")
            update_exe = os.path.join(discord_root, "Update.exe")
            if os.path.isfile(update_exe):
                candidates.append((update_exe, ["--processStart", "Discord.exe"]))
            app_dirs = []
            if os.path.isdir(discord_root):
                try:
                    app_dirs = [
                        os.path.join(discord_root, name, "Discord.exe")
                        for name in os.listdir(discord_root)
                        if name.lower().startswith("app-")
                    ]
                except OSError:
                    pass
            for exe in sorted(app_dirs, key=lambda p: os.path.getmtime(p) if os.path.isfile(p) else 0, reverse=True):
                if os.path.isfile(exe):
                    candidates.append((exe, []))

        # Also check the user's and all-users' Start Menu shortcuts.
        start_menu_dirs = [
            os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
            os.path.join(os.environ.get("PROGRAMDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
        ]
        for base in start_menu_dirs:
            shortcut = os.path.join(base, "Discord.lnk") if base else ""
            if shortcut and os.path.isfile(shortcut):
                candidates.append((shortcut, []))
            if base and os.path.isdir(base):
                try:
                    for root, dirs, files in os.walk(base):
                        dirs[:] = [d for d in dirs if d.lower() not in ("node_modules",)]
                        for filename in files:
                            if filename.lower() == "discord.lnk":
                                candidates.append((os.path.join(root, filename), []))
                except OSError:
                    pass

        return candidates[0] if candidates else None

    def _open_discord(self):
        installed = self._find_discord_installation()
        if installed:
            choice = messagebox.askyesnocancel(
                "Discord found on this PC",
                "I found an installed Discord desktop app.\n\n"
                "Yes = Open the installed Discord app\n"
                "No = Open Discord in your browser\n"
                "Cancel = Do nothing"
            )
            if choice is None:
                return "Cancelled. Discord was not opened."
            if choice:
                if not self._confirm_action("Open the installed Discord desktop app"):
                    return "Cancelled. Discord was not opened."
                target, args = installed
                if target.lower().endswith(".lnk"):
                    os.startfile(target)
                else:
                    subprocess.Popen([target] + args, shell=False)
                return "Opening the installed Discord app."
            if not self._confirm_action("Open Discord in your default browser"):
                return "Cancelled. Discord was not opened."
            os.startfile("https://discord.com/app")
            return "Opening Discord in your browser."

        choice = messagebox.askyesnocancel(
            "Discord desktop app not found",
            "I couldn't find an installed Discord desktop app.\n\n"
            "Yes = Open Discord in your browser\n"
            "No or Cancel = Do nothing"
        )
        if choice:
            if not self._confirm_action("Open Discord in your default browser"):
                return "Cancelled. Discord was not opened."
            os.startfile("https://discord.com/app")
            return "Opening Discord in your browser."
        return "Cancelled. No installed Discord app was found, so nothing was opened."

    def _find_installed_app_shortcut(self, app_name):
        """Find an app's Start Menu shortcut. Only launch explicit installed-app shortcuts."""
        roots = [
            os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
            os.path.join(os.environ.get("PROGRAMDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
        ]
        wanted = re.sub(r"[^a-z0-9]", "", app_name.lower())
        matches = []
        for base in roots:
            if not base or not os.path.isdir(base):
                continue
            try:
                for folder, dirs, files in os.walk(base):
                    dirs[:] = [d for d in dirs if d.lower() not in ("node_modules",)]
                    for filename in files:
                        if not filename.lower().endswith(".lnk"):
                            continue
                        label = os.path.splitext(filename)[0]
                        normalized = re.sub(r"[^a-z0-9]", "", label.lower())
                        if normalized == wanted:
                            return os.path.join(folder, filename)
                        if wanted and (normalized.startswith(wanted) or wanted.startswith(normalized)) and len(normalized) >= 3:
                            matches.append(os.path.join(folder, filename))
            except OSError:
                continue
        return matches[0] if len(matches) == 1 else None

    def _open_installed_app(self, app_name):
        shortcut = self._find_installed_app_shortcut(app_name)
        if not shortcut:
            return f"I couldn't find a clear Start Menu shortcut for {app_name}. I didn't open anything."
        if not self._confirm_action(f"Open the installed {app_name} desktop app"):
            return f"Cancelled. {app_name} was not opened."
        try:
            os.startfile(shortcut)
            return f"Opening the installed {app_name} app."
        except OSError as exc:
            return f"I found {app_name}, but Windows couldn't open it: {exc}"

    def _press_keys(self, *keys):
        """Send a short, fixed keyboard shortcut; never executes typed shell commands."""
        import ctypes
        user32 = ctypes.windll.user32
        KEYUP = 0x0002
        for key in keys:
            user32.keybd_event(key, 0, 0, 0)
        time.sleep(0.06)
        for key in reversed(keys):
            user32.keybd_event(key, 0, KEYUP, 0)

    def _handle_window_command(self, command):
        VK_CONTROL, VK_SHIFT = 0x11, 0x10
        VK_MENU, VK_TAB, VK_W, VK_T = 0x12, 0x09, 0x57, 0x54
        VK_LWIN, VK_UP, VK_DOWN, VK_F4 = 0x5B, 0x26, 0x28, 0x73
        if command == "switch window":
            self._press_keys(VK_MENU, VK_TAB)
            return "Switching to the next open window."
        if command == "previous window":
            self._press_keys(VK_MENU, VK_SHIFT, VK_TAB)
            return "Switching to the previous open window."
        if command == "show all windows":
            self._press_keys(VK_LWIN, VK_TAB)
            return "Showing Windows Task View."
        if command == "switch tab":
            self._press_keys(VK_CONTROL, VK_TAB)
            return "Switching to the next tab."
        if command == "previous tab":
            self._press_keys(VK_CONTROL, VK_SHIFT, VK_TAB)
            return "Switching to the previous tab."
        if command == "new tab":
            self._press_keys(VK_CONTROL, VK_T)
            return "Opening a new tab."
        if command == "close tab":
            if not self._confirm_action("Close the current browser tab"):
                return "Cancelled. The tab was not closed."
            self._press_keys(VK_CONTROL, VK_W)
            return "Closing the current tab."
        if command == "minimize window":
            self._press_keys(VK_LWIN, VK_DOWN)
            return "Minimizing the current window."
        if command == "maximize window":
            self._press_keys(VK_LWIN, VK_UP)
            return "Maximizing the current window."
        if command == "close window":
            if not self._confirm_action("Close the current window"):
                return "Cancelled. The window was not closed."
            self._press_keys(VK_MENU, VK_F4)
            return "Closing the current window."
        return None

    def _launch_roblox(self):
        try:
            os.startfile("roblox-player:")
            return "Launching Roblox."
        except OSError:
            pass
        versions_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions")
        players = []
        if os.path.isdir(versions_dir):
            for folder in os.listdir(versions_dir):
                candidate = os.path.join(versions_dir, folder, "RobloxPlayerBeta.exe")
                if os.path.isfile(candidate):
                    players.append(candidate)
        if players:
            subprocess.Popen([max(players, key=os.path.getmtime)], shell=False)
            return "Launching Roblox Player."
        return "I couldn't find Roblox installed."

    def _handle_local_command(self, text):
        command = self._normalize_command(text)
        window_result = self._handle_window_command(command)
        if window_result is not None:
            return window_result
        app_match = re.match(r"^(?:open|launch|start|switch to)\s+(.+?)(?:\s+app)?$", command)
        fixed_commands = {"open notepad", "open calculator", "open explorer", "open paint",
                          "open discord", "open task manager", "open settings", "open downloads",
                          "open documents", "open browser", "open youtube", "open roblox"}
        if app_match and command not in fixed_commands:
            requested_app = app_match.group(1).strip()
            if requested_app and requested_app not in ("a new tab", "the browser", "google"):
                return self._open_installed_app(requested_app)
        app_actions = {
            "open notepad": ("Notepad", ["notepad.exe"]),
            "open calculator": ("Calculator", ["calc.exe"]),
            "open explorer": ("File Explorer", ["explorer.exe"]),
            "open paint": ("Microsoft Paint", ["mspaint.exe"]),
            "open discord": ("Discord", None),
            "open task manager": ("Task Manager", ["taskmgr.exe"]),
            "open settings": ("Windows Settings", ["cmd", "/c", "start", "", "ms-settings:"]),
            "open downloads": ("Downloads folder", ["explorer.exe", os.path.join(os.path.expanduser("~"), "Downloads")]),
            "open documents": ("Documents folder", ["explorer.exe", os.path.join(os.path.expanduser("~"), "Documents")]),
            "open browser": ("Google in your default browser", ["cmd", "/c", "start", "", "https://www.google.com"]),
            "open youtube": ("YouTube website", ["cmd", "/c", "start", "", "https://www.youtube.com"]),
        }
        if command == "open roblox":
            if not self._confirm_action("Open Roblox"):
                return "Cancelled. Roblox was not opened."
            return self._launch_roblox()
        if command == "open discord":
            return self._open_discord()
        if command in app_actions:
            name, args = app_actions[command]
            if not self._confirm_action("Open " + name):
                return "Cancelled. " + name + " was not opened."
            subprocess.Popen(args, shell=False)
            return "Opening " + name + "."
        if command in ("show pc information", "show system information", "pc information"):
            return (f"Windows PC: {platform.system()} {platform.release()} ({platform.machine()})\n"
                    f"Computer: {platform.node()}\nProcessor: {platform.processor() or 'Not reported'}\n"
                    f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        if command in ("go to sleep", "jarvis go to sleep", "sleep"):
            self.root.after(0, self.toggle_wake if self.wake_enabled else lambda: None)
            return "Going to standby. Say “Jarvis, wake up” after wake listening is resumed."
        return None

    def _process_message(self, text):
        text = text.strip()
        if not text or self.busy:
            return
        self._append("YOU", text, "user")
        self._save_chat_line("user", text)
        self._record_command_use(text)
        learning_result = self._handle_learning_command(text)
        if learning_result is not None:
            self._append("JARVIS", learning_result, "jarvis")
            self._save_chat_line("assistant", learning_result)
            threading.Thread(target=self._speak, args=(learning_result,), daemon=True).start()
            return
        action_result = self._handle_local_command(text)
        if action_result is not None:
            self._append("JARVIS", action_result, "jarvis")
            self._save_chat_line("assistant", action_result)
            threading.Thread(target=self._speak, args=(action_result,), daemon=True).start()
            return
        self.busy = True
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [
            {"role": item.get("role"), "content": item.get("content", "")}
            for item in self.chat_threads.get(self.active_chat_id, {}).get("messages", [])[:-1]
            if item.get("role") in ("user", "assistant")
        ]
        self.status.set("THINKING LOCALLY • OLLAMA")
        threading.Thread(target=self._ask_ollama, args=(text,), daemon=True).start()

    def send_text(self):
        text = self.entry.get().strip()
        if not text or self.busy:
            return
        self.entry.delete(0, "end")
        self._process_message(text)

    def _ask_ollama(self, text):
        try:
            # Feed saved preferences into the local model on each request.
            notes = [item.get("text", "") for item in self.learning_data.get("notes", []) if item.get("text")]
            self.messages[0]["content"] = SYSTEM_PROMPT + "\n" + self._personality_instruction()
            if notes:
                self.messages[0]["content"] += "\nUser preferences saved locally (follow when relevant):\n" + "\n".join("- " + note for note in notes[-15:])
            self.messages.append({"role": "user", "content": text})
            response = requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "messages": self.messages,
                                    "stream": False}, timeout=180)
            response.raise_for_status()
            answer = response.json()["message"]["content"].strip()
            self.messages.append({"role": "assistant", "content": answer})
        except Exception as exc:
            self._record_diagnostic("ollama_error", str(exc))
            if self.messages and self.messages[-1].get("role") == "user":
                self.messages.pop()
            answer = f"I couldn't reach Ollama. Check that Ollama is running and {OLLAMA_MODEL} is installed. {exc}"
        self.root.after(0, lambda answer=answer: self._finish_answer(answer))

    def _finish_answer(self, answer):
        self._append("JARVIS", answer, "jarvis")
        self._save_chat_line("assistant", answer)
        self.status.set("READY • Say “Jarvis, wake up”")
        self.busy = False
        threading.Thread(target=self._speak, args=(answer,), daemon=True).start()

    def _speak(self, text):
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception:
            pass

    def close(self):
        self.closing = True
        self.wake_enabled = False
        self.recording = False
        try:
            if self.stream:
                self.stream.stop()
                self.stream.close()
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisApp(root)
    root.mainloop()
