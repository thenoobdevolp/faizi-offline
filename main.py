"""Faizi - offline personal PC assistant (Jarvis style), GUI ke saath.

Chalao:  python main.py   (ya Faizi.exe)
- Chat screen: likh kar ya Mic button daba kar bolo
- Setup screen: ek click mein sab download/install khud ho jata hai,
  alag se setup.bat chalane ki zaroorat nahi
- "Wake word" on karo to "Faizi, ..." kehne se sunega
- Khatarnaak kaam se pehle hamesha tum se confirm karega
"""
import queue
import threading
import tkinter as tk
from tkinter import scrolledtext

import brain
import pc_control
import setup_manager

BG = "#0b1220"          # gehra navy background
SIDEBAR = "#0e1730"
PANEL = "#16223d"
PANEL2 = "#1c2b4d"
ACCENT = "#38bdf8"      # sky blue
ACCENT_DARK = "#06283d"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"
TEXT = "#e5eefc"
MUTED = "#8aa3c7"
FONT = "Segoe UI"

QUICK_COMMANDS = [
    ("📸 Screenshot lo", "screenshot lo"),
    ("🌐 Chrome kholo", "Chrome kholo"),
    ("🕐 Time kya hua", "time kya hua hai"),
    ("📁 Downloads kholo", "downloads kholo"),
    ("🔊 Awaz barhao", "awaz barhao"),
]


class FaiziApp:
    def __init__(self, root):
        self.root = root
        self.history = []          # [(role, text), ...]
        self.events = queue.Queue()
        self.busy = False
        self.listening = False
        self.setting_up = False
        self.wake_on = tk.BooleanVar(value=False)
        self.speak_on = tk.BooleanVar(value=True)
        self._wake_thread = None
        self._placeholder = True

        root.title("Faizi — Offline Personal Assistant")
        root.geometry("980x640")
        root.configure(bg=BG)
        root.minsize(780, 520)
        try:
            root.iconbitmap(str(brain.BASE / "faizi.ico"))
        except Exception:
            pass

        self._build_sidebar(root)
        self.main_area = tk.Frame(root, bg=BG)
        self.main_area.pack(side="left", fill="both", expand=True)
        self.chat_frame = tk.Frame(self.main_area, bg=BG)
        self.setup_frame = tk.Frame(self.main_area, bg=BG)
        self._build_chat(self.chat_frame)
        self._build_setup(self.setup_frame)

        self.say("sys", "Assalam-o-Alaikum, main Faizi hun. Bolo ya likho: "
                        "'Chrome kholo', 'YouTube par gaana search karo', "
                        "'screenshot lo', 'PC band karo'...")
        self.show_chat()
        self.root.after(100, self._poll_events)
        # Peeche setup check karo; kuch missing ho to banner dikhao.
        threading.Thread(target=self._refresh_setup_checks, daemon=True).start()

    # ------------------------------------------------------------ sidebar
    def _build_sidebar(self, root):
        bar = tk.Frame(root, bg=SIDEBAR, width=224)
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)

        logo = tk.Canvas(bar, width=64, height=64, bg=SIDEBAR,
                         highlightthickness=0)
        logo.pack(pady=(22, 2))
        logo.create_oval(4, 4, 60, 60, fill=PANEL2, outline=ACCENT, width=2)
        logo.create_text(32, 33, text="F", font=(FONT, 26, "bold"),
                         fill=ACCENT)
        tk.Label(bar, text="FAIZI", font=(FONT, 20, "bold"), fg=TEXT,
                 bg=SIDEBAR).pack()
        tk.Label(bar, text="offline personal assistant",
                 font=(FONT, 9), fg=MUTED, bg=SIDEBAR).pack(pady=(0, 16))

        self.nav_chat = self._nav_button(bar, "💬  Chat", self.show_chat)
        self.nav_setup = self._nav_button(bar, "⚙  Setup", self.show_setup)
        self.setup_badge = tk.Label(bar, text="", font=(FONT, 9, "bold"),
                                    fg=AMBER, bg=SIDEBAR)
        self.setup_badge.pack(pady=(2, 10))

        tk.Frame(bar, bg=PANEL2, height=1).pack(fill="x", padx=16, pady=6)
        tk.Label(bar, text="SETTINGS", font=(FONT, 8, "bold"), fg=MUTED,
                 bg=SIDEBAR).pack(anchor="w", padx=16, pady=(4, 2))
        for text, var, cmd in (
                ("Speak replies", self.speak_on, None),
                ("Wake word 'Faizi'", self.wake_on, self._on_wake_toggle)):
            tk.Checkbutton(bar, text=text, variable=var, fg=TEXT, bg=SIDEBAR,
                           selectcolor=PANEL, activebackground=SIDEBAR,
                           activeforeground=TEXT, font=(FONT, 10),
                           command=cmd).pack(anchor="w", padx=14, pady=1)

        tk.Frame(bar, bg=PANEL2, height=1).pack(fill="x", padx=16, pady=10)
        tk.Label(bar, text="QUICK COMMANDS", font=(FONT, 8, "bold"),
                 fg=MUTED, bg=SIDEBAR).pack(anchor="w", padx=16, pady=(0, 4))
        for label, command in QUICK_COMMANDS:
            tk.Button(bar, text=label, font=(FONT, 10), fg=TEXT, bg=PANEL,
                      activebackground=PANEL2, activeforeground=TEXT,
                      relief="flat", anchor="w", padx=10, pady=5,
                      command=lambda c=command: self.send(c)
                      ).pack(fill="x", padx=14, pady=2)

        tk.Label(bar, text="100% offline · no API key\nEnglish + Roman Urdu",
                 font=(FONT, 8), fg=MUTED, bg=SIDEBAR,
                 justify="left").pack(side="bottom", anchor="w",
                                      padx=16, pady=14)

    def _nav_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, font=(FONT, 12, "bold"), fg=TEXT,
                        bg=PANEL, activebackground=PANEL2,
                        activeforeground=TEXT, relief="flat", anchor="w",
                        padx=14, pady=8, command=command)
        btn.pack(fill="x", padx=14, pady=3)
        return btn

    def show_chat(self):
        self.setup_frame.pack_forget()
        self.chat_frame.pack(fill="both", expand=True)
        self.nav_chat.configure(bg=ACCENT, fg=ACCENT_DARK)
        self.nav_setup.configure(bg=PANEL, fg=TEXT)
        self.entry.focus_set()

    def show_setup(self):
        self.chat_frame.pack_forget()
        self.setup_frame.pack(fill="both", expand=True)
        self.nav_setup.configure(bg=ACCENT, fg=ACCENT_DARK)
        self.nav_chat.configure(bg=PANEL, fg=TEXT)
        threading.Thread(target=self._refresh_setup_checks,
                         daemon=True).start()

    # ------------------------------------------------------------ chat UI
    def _build_chat(self, frame):
        header = tk.Frame(frame, bg=BG)
        header.pack(fill="x", padx=18, pady=(16, 2))
        tk.Label(header, text="Assalam-o-Alaikum 👋", font=(FONT, 16, "bold"),
                 fg=TEXT, bg=BG).pack(side="left")
        self.pill = tk.Label(header, text="● Ready", font=(FONT, 10, "bold"),
                             fg=GREEN, bg=PANEL, padx=10, pady=3)
        self.pill.pack(side="right")
        tk.Button(header, text="Clear", font=(FONT, 9), fg=MUTED, bg=PANEL,
                  activebackground=PANEL2, activeforeground=TEXT,
                  relief="flat", padx=10, pady=3,
                  command=self._clear_chat).pack(side="right", padx=(0, 8))

        self.status = tk.Label(frame, text="Status check ho raha hai...",
                               font=(FONT, 9), fg=MUTED, bg=BG, anchor="w")
        self.status.pack(fill="x", padx=18)

        self.banner = tk.Button(
            frame, text="⚠  Kuch setup baqi hai — yahan click karo, "
                        "Faizi khud sab setup kar lega",
            font=(FONT, 10, "bold"), fg="#3a2a00", bg=AMBER,
            activebackground="#f59e0b", relief="flat", pady=7,
            command=self.show_setup)
        # banner sirf tab dikhta hai jab setup incomplete ho

        self._build_input_bar(frame)

        self.chat = scrolledtext.ScrolledText(
            frame, wrap="word", font=(FONT, 11), bg=BG, fg=TEXT,
            insertbackground=TEXT, relief="flat", padx=14, pady=10,
            state="disabled", cursor="arrow")
        self.chat.pack(fill="both", expand=True, padx=10, pady=8)
        self.chat.tag_config("you_label", foreground=AMBER,
                             font=(FONT, 8, "bold"), justify="right",
                             rmargin=14, spacing1=8)
        self.chat.tag_config("you", foreground=TEXT, background="#3b2f10",
                             justify="right", rmargin=14, lmargin1=180,
                             lmargin2=180, spacing1=4, spacing3=10)
        self.chat.tag_config("faizi_label", foreground=ACCENT,
                             font=(FONT, 8, "bold"), lmargin1=14,
                             spacing1=8)
        self.chat.tag_config("faizi", foreground=TEXT, background=PANEL,
                             lmargin1=14, lmargin2=14, rmargin=180,
                             spacing1=4, spacing3=10)
        self.chat.tag_config("sys", foreground=MUTED, font=(FONT, 9, "italic"),
                             justify="center", spacing1=6, spacing3=6)

    def _build_input_bar(self, frame):
        bottom = tk.Frame(frame, bg=PANEL, padx=6, pady=6)
        bottom.pack(side="bottom", fill="x", padx=16, pady=(2, 16))
        self.entry = tk.Entry(bottom, font=(FONT, 12), bg=PANEL, fg=MUTED,
                              insertbackground=TEXT, relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=8)
        self.entry.insert(0, "Bolo ya likho... masalan: Chrome kholo")
        self.entry.bind("<FocusIn>", self._entry_focus_in)
        self.entry.bind("<FocusOut>", self._entry_focus_out)
        self.entry.bind("<Return>", lambda _e: self.send())

        self.mic_btn = tk.Button(bottom, text="🎤 Mic", font=(FONT, 11, "bold"),
                                 bg=PANEL2, fg=ACCENT,
                                 activebackground=PANEL, relief="flat",
                                 padx=14, pady=7, command=self.listen_once)
        self.mic_btn.pack(side="left", padx=(0, 6))
        self.send_btn = tk.Button(bottom, text="Send ➤",
                                  font=(FONT, 11, "bold"), bg=ACCENT,
                                  fg=ACCENT_DARK, activebackground="#7dd3fc",
                                  relief="flat", padx=16, pady=7,
                                  command=self.send)
        self.send_btn.pack(side="left")


    def _entry_focus_in(self, _event):
        if self._placeholder:
            self.entry.delete(0, "end")
            self.entry.configure(fg=TEXT)
            self._placeholder = False

    def _entry_focus_out(self, _event):
        if not self.entry.get().strip():
            self.entry.insert(0, "Bolo ya likho... masalan: Chrome kholo")
            self.entry.configure(fg=MUTED)
            self._placeholder = True

    def _clear_chat(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self.history = []

    def _set_pill(self, text, color):
        self.pill.configure(text=f"● {text}", fg=color)

    def say(self, who, text):
        self.chat.configure(state="normal")
        if who == "you":
            self.chat.insert("end", "TUM\n", "you_label")
            self.chat.insert("end", f"  {text}  \n", "you")
        elif who == "faizi":
            self.chat.insert("end", "FAIZI\n", "faizi_label")
            self.chat.insert("end", f"  {text}  \n", "faizi")
        else:
            self.chat.insert("end", text + "\n", "sys")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def send(self, text=None):
        if text is None:
            text = "" if self._placeholder else self.entry.get()
        text = text.strip()
        if not text or self.busy:
            return
        self.show_chat()
        self.entry.delete(0, "end")
        self._placeholder = False
        self.say("you", text)
        self.busy = True
        self._set_pill("Soch raha hun...", AMBER)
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

    def _confirm_dialog(self, description):
        """Apna dark confirm dialog — Haan / Nahi."""
        result = {"yes": False}
        win = tk.Toplevel(self.root)
        win.title("Faizi — Confirm karo")
        win.configure(bg=PANEL)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        tk.Label(win, text="⚠  Confirm karo", font=(FONT, 14, "bold"),
                 fg=AMBER, bg=PANEL).pack(anchor="w", padx=20, pady=(16, 6))
        tk.Label(win, text=description, font=(FONT, 11), fg=TEXT, bg=PANEL,
                 wraplength=380, justify="left").pack(anchor="w", padx=20)
        row = tk.Frame(win, bg=PANEL)
        row.pack(fill="x", padx=20, pady=16)

        def close(yes):
            result["yes"] = yes
            win.destroy()

        tk.Button(row, text="Nahi, rehne do", font=(FONT, 11), fg=TEXT,
                  bg=PANEL2, relief="flat", padx=14, pady=7,
                  command=lambda: close(False)).pack(side="left")
        tk.Button(row, text="Haan, kar do", font=(FONT, 11, "bold"),
                  fg=ACCENT_DARK, bg=ACCENT, relief="flat", padx=14, pady=7,
                  command=lambda: close(True)).pack(side="right")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        self.root.wait_window(win)
        return result["yes"]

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
                    answer["yes"] = self._confirm_dialog(description)
                    done.set()
                elif kind == "heard":
                    self.listening = False
                    self.mic_btn.configure(text="🎤 Mic", fg=ACCENT)
                    self.send(payload)
                elif kind == "status":
                    self.status.configure(text=payload)
                elif kind == "setup_checks":
                    self._show_setup_checks(payload)
                elif kind == "setup_log":
                    self._setup_log(payload)
                elif kind == "setup_progress":
                    pct, text = payload
                    self._setup_progress(pct, text)
                elif kind == "setup_done":
                    self.setting_up = False
                    self.setup_btn.configure(
                        state="normal", text="✓ Sab setup karo (ek click)")
                    self._show_setup_checks(payload)
                    self.status.configure(text=brain.status_line())
                    self.say("sys", "Setup mukammal ho gaya. "
                                    "Ab bolo ya likho, main tayyar hun!")
                elif kind == "setup_error":
                    self.setting_up = False
                    self.setup_btn.configure(
                        state="normal", text="Dobara setup try karo")
                    self._setup_log(f"✗ {payload}")
                    self._setup_progress(0, "Setup ruk gaya — wajah neeche log mein hai.")
                elif kind == "done":
                    self.busy = False
                    self.listening = False
                    self.mic_btn.configure(text="🎤 Mic", fg=ACCENT)
                    self._set_pill("Ready", GREEN)
                    self.status.configure(text=payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    # ------------------------------------------------------------ setup UI
    def _build_setup(self, frame):
        tk.Label(frame, text="⚙  Setup — sab kuch yahin se",
                 font=(FONT, 16, "bold"), fg=TEXT, bg=BG
                 ).pack(anchor="w", padx=18, pady=(16, 2))
        tk.Label(frame, text="Ek click par Faizi khud packages, Ollama, "
                             "AI model aur voice model download/install kar "
                             "lega. Internet sirf pehli dafa chahiye, "
                             "phir sab offline.",
                 font=(FONT, 10), fg=MUTED, bg=BG, wraplength=640,
                 justify="left").pack(anchor="w", padx=18)

        self.checks_frame = tk.Frame(frame, bg=PANEL, padx=14, pady=10)
        self.checks_frame.pack(fill="x", padx=18, pady=12)
        self.check_rows = {}
        tk.Label(self.checks_frame, text="Check ho raha hai...",
                 font=(FONT, 10), fg=MUTED, bg=PANEL).pack(anchor="w")

        self.setup_btn = tk.Button(
            frame, text="✓ Sab setup karo (ek click)",
            font=(FONT, 13, "bold"), bg=ACCENT, fg=ACCENT_DARK,
            activebackground="#7dd3fc", relief="flat", pady=10,
            command=self._start_setup)
        self.setup_btn.pack(fill="x", padx=18, pady=(2, 10))

        self.progress_label = tk.Label(frame, text="", font=(FONT, 10),
                                       fg=TEXT, bg=BG, anchor="w")
        self.progress_label.pack(fill="x", padx=18)
        bar_bg = tk.Frame(frame, bg=PANEL, height=14)
        bar_bg.pack(fill="x", padx=18, pady=(4, 10))
        bar_bg.pack_propagate(False)
        self.progress_bar = tk.Frame(bar_bg, bg=ACCENT, height=14, width=0)
        self.progress_bar.place(x=0, y=0, relheight=1.0, width=0)
        self._progress_bg = bar_bg

        self.setup_log_box = scrolledtext.ScrolledText(
            frame, wrap="word", font=("Consolas", 9), bg=PANEL, fg=MUTED,
            relief="flat", padx=12, pady=8, state="disabled", height=9)
        self.setup_log_box.pack(fill="both", expand=True, padx=18,
                                pady=(0, 16))

    def _refresh_setup_checks(self):
        try:
            checks = setup_manager.check_all()
        except Exception:
            checks = []
        self.events.put(("setup_checks", checks))
        self.events.put(("status", brain.status_line()))

    def _show_setup_checks(self, checks):
        for child in self.checks_frame.winfo_children():
            child.destroy()
        for check in checks:
            row = tk.Frame(self.checks_frame, bg=PANEL)
            row.pack(fill="x", pady=2)
            tk.Label(row, text="✓" if check["ok"] else "✗",
                     font=(FONT, 12, "bold"),
                     fg=GREEN if check["ok"] else RED, bg=PANEL,
                     width=2).pack(side="left")
            tk.Label(row, text=check["label"], font=(FONT, 11, "bold"),
                     fg=TEXT, bg=PANEL).pack(side="left")
            tk.Label(row, text=f"  —  {check['detail']}", font=(FONT, 10),
                     fg=MUTED, bg=PANEL).pack(side="left")
        complete = setup_manager.setup_complete(checks)
        if complete:
            self.setup_badge.configure(text="✓ setup mukammal", fg=GREEN)
            self.banner.pack_forget()
        else:
            self.setup_badge.configure(text="⚠ setup baqi hai", fg=AMBER)
            if not self.banner.winfo_ismapped():
                self.banner.pack(fill="x", padx=16, pady=(8, 0),
                                 before=self.chat)

    def _setup_log(self, text):
        self.setup_log_box.configure(state="normal")
        self.setup_log_box.insert("end", text + "\n")
        self.setup_log_box.configure(state="disabled")
        self.setup_log_box.see("end")

    def _setup_progress(self, pct, text):
        self.progress_label.configure(text=text)
        width = self._progress_bg.winfo_width()
        self.progress_bar.place(x=0, y=0, relheight=1.0,
                                width=int(width * max(0, min(100, pct)) / 100))

    def _start_setup(self):
        if self.setting_up:
            return
        self.setting_up = True
        self.setup_btn.configure(state="disabled",
                                 text="Setup ho raha hai... band mat karna")
        self._setup_log("— Setup shuru —")

        def log(text):
            self.events.put(("setup_log", text))

        def percent(pct, text):
            self.events.put(("setup_progress", (pct, text)))

        def run():
            try:
                checks = setup_manager.run_full_setup(
                    log, percent, confirm=self._confirm)
                self.events.put(("setup_done", checks))
            except Exception as exc:
                self.events.put(("setup_error", str(exc)))

        threading.Thread(target=run, daemon=True).start()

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
        if self.busy or self.listening:
            return
        self.listening = True
        self.mic_btn.configure(text="🔴 Sun raha...", fg=RED)
        self._set_pill("Sun raha hun...", RED)
        self.status.configure(text="Sun raha hun... bolo")

        def run():
            try:
                text = self._listen()
                self.events.put(("heard", text))
            except ImportError:
                self.events.put(("sys", "Mic ke packages nahi lage. "
                                        "Setup screen se ek click mein "
                                        "sab setup kar lo."))
                self.events.put(("done", brain.status_line()))
            except Exception:
                self.events.put(("sys", "Awaz samajh nahi aayi, dobara bolo. "
                                        "Mic Windows mein chal raha hai? "
                                        "Setup screen par mic ki halat "
                                        "dekh sakte ho."))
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
