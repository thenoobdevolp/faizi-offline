"""Faizi - offline personal PC assistant (Jarvis style).

Chalao:  python main.py
- Likh kar ya Mic button daba kar bolo
- "Wake word" on karo to "Faizi, ..." kehne se sunega
- Khatarnaak kaam se pehle hamesha tum se confirm karega
"""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext

import brain
import pc_control

BG = "#0b1220"
PANEL = "#111a2e"
ACCENT = "#38bdf8"
TEXT = "#e5eefc"
MUTED = "#8aa3c7"


class FaiziApp:
    def __init__(self, root):
        self.root = root
        self.history = []          # [(role, text), ...]
        self.events = queue.Queue()
        self.busy = False
        self.wake_on = tk.BooleanVar(value=False)
        self.speak_on = tk.BooleanVar(value=True)
        self._wake_thread = None

        root.title("Faizi - Personal Assistant")
        root.geometry("760x560")
        root.configure(bg=BG)
        root.minsize(560, 420)

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(header, text="FAIZI", font=("Segoe UI", 22, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left")
        tk.Label(header, text="  your offline personal PC assistant",
                 font=("Segoe UI", 11), fg=MUTED, bg=BG).pack(side="left", pady=(8, 0))

        self.status = tk.Label(root, text=brain.status_line(),
                               font=("Segoe UI", 9), fg=MUTED, bg=BG, anchor="w")
        self.status.pack(fill="x", padx=16)

        self.chat = scrolledtext.ScrolledText(
            root, wrap="word", font=("Segoe UI", 11), bg=PANEL, fg=TEXT,
            insertbackground=TEXT, relief="flat", padx=12, pady=10,
            state="disabled")
        self.chat.pack(fill="both", expand=True, padx=16, pady=10)
        self.chat.tag_config("you", foreground="#fbbf24")
        self.chat.tag_config("faizi", foreground=ACCENT)
        self.chat.tag_config("sys", foreground=MUTED)

        controls = tk.Frame(root, bg=BG)
        controls.pack(fill="x", padx=16, pady=(0, 6))
        for text, var in (("Speak replies", self.speak_on),
                          ("Wake word: listen for 'Faizi'", self.wake_on)):
            tk.Checkbutton(controls, text=text, variable=var, fg=TEXT, bg=BG,
                           selectcolor=PANEL, activebackground=BG,
                           activeforeground=TEXT, font=("Segoe UI", 9),
                           command=self._on_wake_toggle).pack(side="left", padx=(0, 14))

        bottom = tk.Frame(root, bg=BG)
        bottom.pack(fill="x", padx=16, pady=(0, 16))
        self.entry = tk.Entry(bottom, font=("Segoe UI", 12), bg=PANEL, fg=TEXT,
                              insertbackground=TEXT, relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self.send())
        self.entry.focus_set()

        tk.Button(bottom, text="Mic", font=("Segoe UI", 11, "bold"),
                  bg=PANEL, fg=ACCENT, relief="flat", padx=14, pady=6,
                  command=self.listen_once).pack(side="left", padx=(0, 8))
        tk.Button(bottom, text="Send", font=("Segoe UI", 11, "bold"),
                  bg=ACCENT, fg="#06283d", relief="flat", padx=16, pady=6,
                  command=self.send).pack(side="left")

        self.say("sys", "Assalam-o-Alaikum, main Faizi hun. "
                        "Bolo ya likho: 'Chrome kholo', 'YouTube par gaana search karo', "
                        "'screenshot lo', 'PC band karo'...")
        self.root.after(100, self._poll_events)

    # ------------------------------------------------------------ chat UI
    def say(self, who, text):
        self.chat.configure(state="normal")
        label = {"you": "Tum:  ", "faizi": "Faizi:  ", "sys": ""}[who]
        if label:
            self.chat.insert("end", label, who)
        self.chat.insert("end", text + "\n\n")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def send(self, text=None):
        text = (text or self.entry.get()).strip()
        if not text or self.busy:
            return
        self.entry.delete(0, "end")
        self.say("you", text)
        self.busy = True
        self.status.configure(text="Soch raha hun...")
        threading.Thread(target=self._work, args=(text,), daemon=True).start()

    def _work(self, user_text):
        try:
            result = brain.ask(user_text, self.history)
            self.history.append(("user", user_text))
            self.history.append(("assistant", result["reply"]))
            self.history = self.history[-20:]
            self.events.put(("reply", result["reply"]))
            for action in result["actions"]:
                res = pc_control.execute(action, confirm_fn=self._confirm)
                self.events.put(("sys", ("✓ " if res.ok else "✗ ") + res.message))
        except Exception as exc:
            self.events.put(("sys", f"Masla ho gaya: {exc}"))
        finally:
            self.events.put(("done", brain.status_line()))

    def _confirm(self, description):
        """Worker thread se GUI confirm maango, jawab ka intezaar karo."""
        answer = {}
        done = threading.Event()
        self.events.put(("confirm", (description, answer, done)))
        done.wait(timeout=120)
        return bool(answer.get("yes"))

    def _poll_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "reply":
                    self.say("faizi", payload)
                    self._speak(payload)
                elif kind == "sys":
                    self.say("sys", payload)
                elif kind == "confirm":
                    description, answer, done = payload
                    answer["yes"] = messagebox.askyesno("Faizi - Confirm karo",
                                                        description)
                    done.set()
                elif kind == "heard":
                    self.send(payload)
                elif kind == "status":
                    self.status.configure(text=payload)
                elif kind == "done":
                    self.busy = False
                    self.status.configure(text=payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    # ------------------------------------------------------------ awaz
    def _speak(self, text):
        if not self.speak_on.get() or not text:
            return

        def run():
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.setProperty("rate", 175)
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            except Exception:
                pass  # awaz na chale to text jawab phir bhi hai

        threading.Thread(target=run, daemon=True).start()

    _whisper_models = {}

    def _whisper(self, size):
        """faster-whisper model ek dafa load karo, phir cache se chalao.
        Pehli dafa model download hoga (base ~150 MB), phir 100% offline."""
        if size not in self._whisper_models:
            from faster_whisper import WhisperModel
            self._whisper_models[size] = WhisperModel(
                size, device="cpu", compute_type="int8")
        return self._whisper_models[size]

    def _listen(self, timeout=6, phrase_limit=12, whisper_size=None):
        """Ek jumla suno aur OFFLINE text banao (koi Google, koi internet)."""
        import os
        import tempfile

        import speech_recognition as sr
        recognizer = sr.Recognizer()
        config = brain.load_config()
        size = whisper_size or config.get("WHISPER_MODEL", "base").strip() or "base"
        lang_cfg = config.get("VOICE_LANG", "en").strip().lower()
        language = None if lang_cfg in ("auto", "") else lang_cfg.split("-")[0]
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=timeout,
                                      phrase_time_limit=phrase_limit)
        wav = audio.get_wav_data(convert_rate=16000, convert_width=2)
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        try:
            tmp.write(wav)
            tmp.close()
            segments, _info = self._whisper(size).transcribe(
                tmp.name, language=language, beam_size=1, vad_filter=True,
                initial_prompt="Faizi, open Chrome. Faizi, screenshot lo.")
            text = " ".join(seg.text for seg in segments).strip()
        finally:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass
        if not text:
            raise ValueError("awaz samajh nahi aayi")
        return text

    def listen_once(self):
        if self.busy:
            return
        self.status.configure(text="Sun raha hun... bolo")

        def run():
            try:
                text = self._listen()
                self.events.put(("heard", text))
            except ImportError:
                self.events.put(("sys", "Mic ke liye voice packages chahiye. "
                                        "setup.bat chalao, phir dobara try karo."))
                self.events.put(("done", brain.status_line()))
            except Exception:
                self.events.put(("sys", "Awaz samajh nahi aayi, dobara bolo."))
                self.events.put(("done", brain.status_line()))

        threading.Thread(target=run, daemon=True).start()

    def _on_wake_toggle(self):
        if self.wake_on.get() and (self._wake_thread is None
                                   or not self._wake_thread.is_alive()):
            self._wake_thread = threading.Thread(target=self._wake_loop,
                                                 daemon=True)
            self._wake_thread.start()
            self.say("sys", "Wake word ON hai. 'Faizi' keh kar command bolo, "
                            "masalan: 'Faizi, open Chrome'.")
        elif not self.wake_on.get():
            self.say("sys", "Wake word OFF kar diya.")

    def _wake_loop(self):
        while self.wake_on.get():
            if self.busy:
                threading.Event().wait(0.5)
                continue
            try:
                heard = self._listen(timeout=4, phrase_limit=8, whisper_size='tiny')
            except Exception:
                continue
            low = heard.lower()
            if "faizi" not in low and "fazi" not in low:
                continue
            command = low.split("faizi", 1)[-1].strip(" ,.")
            if not command:
                self.events.put(("status", "Ji, sun raha hun..."))
                try:
                    command = self._listen(timeout=6, phrase_limit=12)
                except Exception:
                    continue
            if command:
                self.events.put(("heard", command))


def main():
    root = tk.Tk()
    FaiziApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
