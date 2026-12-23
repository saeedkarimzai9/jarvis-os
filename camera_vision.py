import base64
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import requests
import cv2
from PIL import Image, ImageTk

OLLAMA_TAGS = "http://127.0.0.1:11434/api/tags"
OLLAMA_CHAT = "http://127.0.0.1:11434/api/chat"
VISION_MODEL = "qwen2.5vl:3b"


class CameraAssistant:
    """Permission-controlled camera preview with on-demand local vision analysis."""

    def __init__(self, parent, speak_callback=None, status_callback=None):
        self.parent = parent
        self.speak_callback = speak_callback or (lambda text: None)
        self.status_callback = status_callback or (lambda text: None)
        self.window = tk.Toplevel(parent)
        self.window.title("JARVIS • Live Camera Vision")
        self.window.geometry("900x700")
        self.window.minsize(700, 560)
        self.window.configure(bg="#08111f")
        self.cap = None
        self.running = False
        self.current_frame = None
        self.photo = None
        self.analyzing = False
        self.pending = None
        self.model_ready = False
        self._build()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self._check_model()

    def _build(self):
        bg, panel, text, accent, muted = "#08111f", "#101d30", "#e8f3ff", "#28b8ff", "#8ea6bd"
        top = tk.Frame(self.window, bg=bg, padx=16, pady=12)
        top.pack(fill="x")
        tk.Label(top, text="JARVIS CAMERA VISION", bg=bg, fg=accent,
                 font=("Segoe UI", 17, "bold")).pack(side="left")
        self.camera_status = tk.Label(top, text="● CAMERA OFF", bg=bg, fg="#ff647c",
                                      font=("Segoe UI", 9, "bold"))
        self.camera_status.pack(side="right")
        self.preview = tk.Label(self.window, text="Camera is off.\nPress START CAMERA when you are ready.",
                                bg="#050b13", fg=muted, font=("Segoe UI", 12), compound="center")
        self.preview.pack(fill="both", expand=True, padx=16, pady=(0, 10))
        buttons = tk.Frame(self.window, bg=bg)
        buttons.pack(fill="x", padx=16)
        self.start_button = ttk.Button(buttons, text="START CAMERA", command=self.start_camera)
        self.start_button.pack(side="left", padx=(0, 7))
        self.stop_button = ttk.Button(buttons, text="STOP CAMERA", command=self.stop_camera, state="disabled")
        self.stop_button.pack(side="left")
        tk.Label(self.window, text="Ask about what the camera can currently see:", bg=bg, fg=text,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(13, 5))
        self.question = tk.Entry(self.window, bg="#14243a", fg=text, insertbackground=text,
                                 relief="flat", font=("Segoe UI", 11))
        self.question.pack(fill="x", padx=16, ipady=9)
        self.question.insert(0, "Describe what you see and read any visible label text.")
        actions = tk.Frame(self.window, bg=bg)
        actions.pack(fill="x", padx=16, pady=9)
        ttk.Button(actions, text="ANALYZE FRAME", command=self.ask).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="READ LABEL", command=lambda: self.quick_ask(
            "Read and transcribe all visible product label text, including ingredients and nutrition facts if legible.")).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="IDENTIFY OBJECT", command=lambda: self.quick_ask(
            "Identify the object or product. Describe its shape, colors, packaging, likely brand and flavor. Separate observations from guesses.")).pack(side="left")
        self.result = tk.Text(self.window, height=8, wrap="word", bg="#0b1727", fg=text,
                              insertbackground=text, relief="flat", font=("Segoe UI", 10), padx=12, pady=10)
        self.result.pack(fill="both", expand=False, padx=16, pady=(0, 14))
        self._show_result("Vision model: checking local Ollama installation. The camera is off.")

    def _show_result(self, text):
        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        self.result.insert("end", text)
        self.result.configure(state="disabled")

    def _check_model(self):
        def worker():
            try:
                response = requests.get(OLLAMA_TAGS, timeout=3)
                response.raise_for_status()
                names = [m.get("name", "") for m in response.json().get("models", [])]
                self.model_ready = any(n == VISION_MODEL or n.startswith(VISION_MODEL + "-") for n in names)
                message = ("Vision model ready: " + VISION_MODEL if self.model_ready else
                           "Vision model not installed. Press ANALYZE FRAME to install it after confirming.")
            except Exception as exc:
                message = "Ollama is not reachable. Start Ollama, then reopen this window. " + str(exc)[:120]
            self.window.after(0, lambda: self._show_result(message) if self.window.winfo_exists() else None)
        threading.Thread(target=worker, daemon=True).start()

    def start_camera(self):
        if self.running:
            return
        if not messagebox.askyesno("Camera permission",
                "Allow JARVIS to activate your webcam now?\n\nThe camera stays off until you approve. "
                "You can stop it at any time. Images are only sent to your local Ollama service when you press ANALYZE FRAME.",
                parent=self.window):
            return
        self._show_result("Connecting to your webcam…")
        cap = None
        for index in range(5):
            candidate = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            if candidate.isOpened():
                cap = candidate
                break
            candidate.release()
        if cap is None:
            self._show_result("No webcam was found. Check Windows Camera privacy permissions and try again.")
            return
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap = cap
        self.running = True
        self.camera_status.configure(text="● CAMERA ACTIVE", fg="#45dfad")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._update_frame()

    def _update_frame(self):
        if not self.running or self.cap is None or not self.window.winfo_exists():
            return
        ok, frame = self.cap.read()
        if ok:
            self.current_frame = frame.copy()
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(rgb)
            image.thumbnail((820, 460))
            self.photo = ImageTk.PhotoImage(image=image)
            self.preview.configure(image=self.photo, text="")
        self.window.after(60, self._update_frame)

    def stop_camera(self):
        self.running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.current_frame = None
        self.preview.configure(image="", text="Camera is off.\nPress START CAMERA when you are ready.")
        self.photo = None
        self.camera_status.configure(text="● CAMERA OFF", fg="#ff647c")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self._show_result("Camera stopped. No new frames are being captured.")

    def quick_ask(self, question):
        self.question.delete(0, "end")
        self.question.insert(0, question)
        self.ask()

    def ask_question(self, question):
        """Allow JARVIS voice or text commands to ask about the active camera frame."""
        if not self.running:
            return False
        self.question.delete(0, "end")
        self.question.insert(0, question)
        self.ask()
        return True

    def ask(self):
        if not self.running or self.current_frame is None:
            messagebox.showinfo("Camera is off", "Press START CAMERA first. The camera requires your approval.", parent=self.window)
            return
        if self.analyzing:
            return
        question = self.question.get().strip() or "Describe what you see."
        frame = self.current_frame.copy()
        height, width = frame.shape[:2]
        if width > 960:
            scale = 960 / width
            frame = cv2.resize(frame, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        if not ok:
            self._show_result("Could not capture this frame. Try again.")
            return
        image_b64 = base64.b64encode(encoded.tobytes()).decode("ascii")
        self.analyzing = True
        self._show_result("Analyzing the current frame locally…")
        threading.Thread(target=self._analyze_worker, args=(question, image_b64), daemon=True).start()

    def _analyze_worker(self, question, image_b64):
        try:
            response = requests.get(OLLAMA_TAGS, timeout=4)
            response.raise_for_status()
            names = [m.get("name", "") for m in response.json().get("models", [])]
            installed = any(n == VISION_MODEL or n.startswith(VISION_MODEL + "-") for n in names)
            if not installed:
                # Ask on the Tk thread and wait for the user's decision.
                decision = {"value": False}
                event = threading.Event()
                def ask_permission():
                    decision["value"] = messagebox.askyesno(
                        "Install local vision model",
                        "JARVIS needs the separate Qwen 2.5 VL 3B vision model (a few GB download) to understand images. "
                        "It runs locally through Ollama. Download it now?",
                        parent=self.window)
                    event.set()
                self.window.after(0, ask_permission)
                event.wait()
                if not decision["value"]:
                    self.window.after(0, lambda: self._finish("Vision model was not installed. No image was sent."))
                    return
                self.window.after(0, lambda: self._show_result("Downloading " + VISION_MODEL + "… This may take a while."))
                pull = subprocess.run(["ollama", "pull", VISION_MODEL], capture_output=True, text=True, timeout=1800)
                if pull.returncode != 0:
                    raise RuntimeError((pull.stderr or pull.stdout or "Ollama model download failed")[-900:])
            prompt = (
                "You are JARVIS, a careful visual assistant. Answer the user's question about this camera image. "
                "Describe visible objects, packaging shape, dominant colors and readable text. Transcribe label text "
                "only when it is actually legible. If a brand or flavor label is covered, infer a possible identity "
                "from remaining colors, design and text, but clearly mark it as a guess and give confidence. "
                "Never invent ingredients, nutrition facts, allergens or product claims. If the ingredients panel "
                "is not visible or readable, say that and ask the user to turn the item to that side. "
                "Distinguish what you can see from what you infer. Be concise but useful.\n\n"
                "User question: " + question
            )
            result = requests.post(OLLAMA_CHAT, json={
                "model": VISION_MODEL,
                "messages": [{"role": "user", "content": prompt, "images": [image_b64]}],
                "stream": False
            }, timeout=300)
            result.raise_for_status()
            answer = result.json().get("message", {}).get("content", "").strip()
            if not answer:
                answer = "The vision model returned an empty response. Try another frame."
            self.window.after(0, lambda answer=answer: self._finish(answer))
        except Exception as exc:
            error = str(exc)
            self.window.after(0, lambda error=error: self._finish("Vision error: " + error[:900]))

    def _finish(self, answer):
        self.analyzing = False
        if not self.window.winfo_exists():
            return
        self._show_result(answer)
        self.status_callback("Camera vision analysis complete")
        self.speak_callback(answer)

    def close(self):
        self.stop_camera()
        try:
            self.window.destroy()
        except tk.TclError:
            pass
