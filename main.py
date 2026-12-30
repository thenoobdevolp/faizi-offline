"""Faizi - offline personal PC assistant with an anime GUI.

Run:  python main.py   (or Faizi.exe)
- Anime character you can customize (hair, eyes, skin, outfit, style,
  accessory) from the Character screen; it blinks and reacts.
- Interface in 18 languages, English by default (sidebar selector);
  Faizi also replies in the language you speak/type.
- Setup screen: one click downloads/installs everything itself.
- Type or talk (Mic button), optional wake word "Faizi, ...".
- Dangerous actions always ask for confirmation first.
"""
import math
import queue
import threading
import time
import tkinter as tk
from tkinter import scrolledtext

import brain
import faizi_extras
import focus_guard
import i18n
import pc_control
import setup_manager

BG = "#070403"          # deep anime-night indigo
SIDEBAR = "#0d0603"
PANEL = "#1a0d05"
PANEL2 = "#2a1408"
PINK = "#ff6a00"
CYAN = "#ffb347"
VIOLET = "#ff3d00"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#fb7185"
TEXT = "#fff3e6"
MUTED = "#c99a76"
FONT = "Segoe UI"

QUICK_COMMANDS = [
    ("📸 Screenshot", "take a screenshot"),
    ("🌐 Open Chrome", "open chrome"),
    ("🕐 What time is it", "what time is it"),
    ("📁 Downloads", "open downloads"),
    ("👁 See my screen", "screen par kya hai, dekho"),
    ("📚 Assignment help", "mujhe assignment mein madad chahiye"),
    ("📰 News", "aaj ki khabrein sunao"),
    ("🌐 Website banao", "ek restaurant ki website banao"),
]

CHARACTERS = [
    ("faizi-boy.jpg", "Faizi ♂"),
    ("sakura-girl.jpg", "Sakura ♀"),
    ("cyber-boy.jpg", "Cyber ♂"),
    ("neko-girl.jpg", "Neko ♀"),
    ("yuki-girl.jpg", "Yuki ♀"),
]

HAIR_COLORS = ["#8b5cf6", "#37e6ff", "#ff5da2", "#fbbf24", "#34d399",
               "#f3efff", "#1f2430", "#ef4444", "#3b82f6", "#f97316"]
EYE_COLORS = ["#37e6ff", "#ff5da2", "#34d399", "#fbbf24", "#8b5cf6",
              "#3b82f6", "#ef4444", "#f3efff"]
SKIN_TONES = ["#ffe3d3", "#ffd7ba", "#f1c27d", "#e0ac69", "#c68642",
              "#8d5524"]
OUTFIT_COLORS = ["#2e1a66", "#ff5da2", "#0ea5e9", "#10b981", "#f59e0b",
                 "#ef4444", "#f3efff", "#1f2430"]
HAIR_STYLES = ["spiky", "long", "cap", "cat"]
ACCESSORIES = ["headset", "glasses", "star", "none"]

CHAR_DEFAULTS = {"hair": "#8b5cf6", "eyes": "#37e6ff", "skin": "#ffd7ba",
                 "outfit": "#2e1a66", "style": "spiky",
                 "accessory": "headset"}


def save_config_values(values):
    """config.txt mein keys update karo, baqi settings chhede baghair."""
    path = brain.BASE / "config.txt"
    text = path.read_text(encoding="utf-8", errors="ignore") \
        if path.exists() else ""
    lines = []
    remaining = dict(values)
    for line in text.splitlines():
        key = line.split("=", 1)[0].strip().upper() if "=" in line else ""
        if key in remaining:
            lines.append(f"{key}={remaining.pop(key)}")
        else:
            lines.append(line)
    for key, value in remaining.items():
        lines.append(f"{key}={value}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class FaiziApp:
    def __init__(self, root):
        self.root = root
        self.history = []
        self.events = queue.Queue()
        self.busy = False
        self.listening = False
        self.setting_up = False
        self.screen = "chat"
        self.wake_on = tk.BooleanVar(value=False)
        self.speak_on = tk.BooleanVar(value=True)
        self._wake_thread = None
        self._placeholder = True
        self._poll_started = False
        self._anim_started = False
        self._checks = []

        config = brain.load_config()
        self.lang = config.get("UI_LANG", "en").strip() or "en"
        if self.lang not in [c for c, _n, _w in i18n.LANGUAGES]:
            self.lang = "en"
        self.char = dict(CHAR_DEFAULTS)
        for key in self.char:
            value = config.get(f"CHAR_{key.upper()}", "").strip()
            if value:
                self.char[key] = value
        self.char_image = config.get("CHAR_IMAGE", "faizi-boy.jpg").strip() \
            or "faizi-boy.jpg"
        if self.char_image not in [c[0] for c in CHARACTERS]:
            self.char_image = "faizi-boy.jpg"
        self.focus_on = False
        self.focus_strict = tk.BooleanVar(value=False)
        self.focus_started = None
        self.focus_warnings = 0
        self._last_focus_check = 0
        self._last_telemetry = 0
        self._images = []

        root.title("Faizi — Offline Anime Assistant")
        root.geometry("1040x730")
        root.configure(bg=BG)
        root.minsize(840, 540)
        try:
            root.iconbitmap(str(brain.BASE / "faizi.ico"))
        except Exception:
            pass

        self._build_all(first=True)
        self.root.after(100, self._poll_events)
        self._poll_started = True
        self._animate()
        threading.Thread(target=self._refresh_setup_checks,
                         daemon=True).start()

    def t(self, key):
        return i18n.get(self.lang, key)

    # ------------------------------------------------------------ layout
    def _build_all(self, first=False):
        for child in self.root.winfo_children():
            child.destroy()
        self._build_sidebar(self.root)
        self.main_area = tk.Frame(self.root, bg=BG)
        self.main_area.pack(side="left", fill="both", expand=True)
        self.chat_frame = tk.Frame(self.main_area, bg=BG)
        self.setup_frame = tk.Frame(self.main_area, bg=BG)
        self.char_frame = tk.Frame(self.main_area, bg=BG)
        self._build_chat(self.chat_frame)
        self._build_setup(self.setup_frame)
        self._build_character(self.char_frame)
        if first:
            self.say("sys", self.t("welcome"))
        else:
            for role, text in self.history:
                self.say("you" if role == "user" else "faizi", text)
            if self._checks:
                self._show_setup_checks(self._checks)
        {"chat": self.show_chat, "setup": self.show_setup,
         "character": self.show_character}[self.screen]()

    def _build_sidebar(self, root):
        bar = tk.Frame(root, bg=SIDEBAR, width=232)
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)

        self.char_label = tk.Label(bar, bg=SIDEBAR, bd=0)
        self.char_label.pack(pady=(10, 0))
        self._set_sidebar_image()
        tk.Label(bar, text="FAIZI", font=(FONT, 18, "bold"), fg=PINK,
                 bg=SIDEBAR).pack()
        tk.Label(bar, text=self.t("subtitle"), font=(FONT, 9), fg=MUTED,
                 bg=SIDEBAR).pack(pady=(0, 10))

        self.nav_chat = self._nav_button(bar, self.t("chat"), self.show_chat)
        self.nav_setup = self._nav_button(bar, self.t("setup"),
                                          self.show_setup)
        self.nav_char = self._nav_button(bar, "🎨  Character",
                                         self.show_character)
        self.setup_badge = tk.Label(bar, text="", font=(FONT, 9, "bold"),
                                    fg=AMBER, bg=SIDEBAR)
        self.setup_badge.pack(pady=(2, 6))

        tk.Label(bar, text=self.t("language"), font=(FONT, 8, "bold"),
                 fg=MUTED, bg=SIDEBAR).pack(anchor="w", padx=16)
        names = [name for _c, name, _w in i18n.LANGUAGES]
        self.lang_var = tk.StringVar(
            value=next(n for c, n, _w in i18n.LANGUAGES if c == self.lang))
        menu = tk.OptionMenu(bar, self.lang_var, *names,
                             command=self._on_language_change)
        menu.configure(font=(FONT, 10), fg=TEXT, bg=PANEL,
                       activebackground=PANEL2, activeforeground=TEXT,
                       relief="flat", highlightthickness=0, anchor="w")
        menu["menu"].configure(font=(FONT, 10), fg=TEXT, bg=PANEL,
                               activebackground=VIOLET)
        menu.pack(fill="x", padx=14, pady=(2, 8))

        tk.Label(bar, text=self.t("settings"), font=(FONT, 8, "bold"),
                 fg=MUTED, bg=SIDEBAR).pack(anchor="w", padx=16)
        for text, var, cmd in (
                (self.t("speak"), self.speak_on, None),
                (self.t("wake"), self.wake_on, self._on_wake_toggle)):
            tk.Checkbutton(bar, text=text, variable=var, fg=TEXT, bg=SIDEBAR,
                           selectcolor=PANEL, activebackground=SIDEBAR,
                           activeforeground=TEXT, font=(FONT, 10),
                           command=cmd).pack(anchor="w", padx=14, pady=1)

        tk.Label(bar, text="STUDY / FOCUS MODE", font=(FONT, 8, "bold"),
                 fg=MUTED, bg=SIDEBAR).pack(anchor="w", padx=16, pady=(8, 2))
        self.focus_btn = tk.Button(
            bar, text="▶ Start Focus (25 min)", font=(FONT, 10, "bold"),
            fg=TEXT, bg=PANEL, activebackground=PINK, relief="flat",
            padx=10, pady=5, command=self._toggle_focus)
        self.focus_btn.pack(fill="x", padx=14, pady=2)
        tk.Checkbutton(bar, text="Strict: distraction band kar do",
                       variable=self.focus_strict, fg=TEXT, bg=SIDEBAR,
                       selectcolor=PANEL, activebackground=SIDEBAR,
                       activeforeground=TEXT, font=(FONT, 9)
                       ).pack(anchor="w", padx=14)
        self.focus_timer = tk.Label(bar, text="", font=(FONT, 10, "bold"),
                                    fg=CYAN, bg=SIDEBAR)
        self.focus_timer.pack(anchor="w", padx=16)

        tk.Label(bar, text=self.t("quick"), font=(FONT, 8, "bold"),
                 fg=MUTED, bg=SIDEBAR).pack(anchor="w", padx=16, pady=(8, 4))
        for label, command in QUICK_COMMANDS:
            tk.Button(bar, text=label, font=(FONT, 10), fg=TEXT, bg=PANEL,
                      activebackground=PANEL2, activeforeground=TEXT,
                      relief="flat", anchor="w", padx=10, pady=4,
                      command=lambda c=command: self.send(c)
                      ).pack(fill="x", padx=14, pady=2)

        tk.Label(bar, text=self.t("footer"), font=(FONT, 8), fg=MUTED,
                 bg=SIDEBAR).pack(side="bottom", anchor="w", padx=16,
                                  pady=10)

    def _nav_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, font=(FONT, 12, "bold"), fg=TEXT,
                        bg=PANEL, activebackground=PANEL2,
                        activeforeground=TEXT, relief="flat", anchor="w",
                        padx=14, pady=7, command=command)
        btn.pack(fill="x", padx=14, pady=3)
        return btn

    def _show(self, frame, active_btn):
        for f in (self.chat_frame, self.setup_frame, self.char_frame):
            f.pack_forget()
        frame.pack(fill="both", expand=True)
        for btn in (self.nav_chat, self.nav_setup, self.nav_char):
            btn.configure(bg=PANEL, fg=TEXT)
        active_btn.configure(bg=PINK, fg="#2b1400")

    def show_chat(self):
        self.screen = "chat"
        self._show(self.chat_frame, self.nav_chat)
        self.entry.focus_set()

    def show_setup(self):
        self.screen = "setup"
        self._show(self.setup_frame, self.nav_setup)
        threading.Thread(target=self._refresh_setup_checks,
                         daemon=True).start()

    def show_character(self):
        self.screen = "character"
        self._show(self.char_frame, self.nav_char)

    def _on_language_change(self, name):
        code = next(c for c, n, _w in i18n.LANGUAGES if n == name)
        if code == self.lang:
            return
        self.lang = code
        save_config_values({"UI_LANG": code,
                            "VOICE_LANG": i18n.whisper_code(code)})
        self._build_all()
        threading.Thread(target=self._refresh_setup_checks,
                         daemon=True).start()

    # ------------------------------------------------------------ character
    def _animate(self):
        """HUD telemetry (CPU/RAM/time) aur focus-mode check."""
        try:
            if time.time() - self._last_telemetry > 2:
                self._last_telemetry = time.time()
                self._update_telemetry()
            self._focus_tick()
            for item in faizi_extras.due_reminders():
                message = f"⏰ Reminder: {item['message']}"
                self.say("faizi", message)
                self._speak(message)
        except tk.TclError:
            return
        self.root.after(500, self._animate)

    def _update_telemetry(self):
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.telemetry.configure(
                text=f"CPU {cpu:.0f}%   RAM {ram:.0f}%   "
                     f"{time.strftime('%I:%M %p')}")
        except Exception:
            pass

    def _load_image(self, filename, size):
        try:
            from PIL import Image, ImageTk
            path = brain.BASE / "assets" / filename
            image = Image.open(path).convert("RGB").resize((size, size))
            photo = ImageTk.PhotoImage(image)
            self._images.append(photo)
            return photo
        except Exception:
            return None

    def _set_sidebar_image(self):
        photo = self._load_image(self.char_image, 156)
        if photo:
            self.char_label.configure(image=photo)

    def _build_character(self, frame):
        tk.Label(frame, text="🎨  Choose your anime character",
                 font=(FONT, 16, "bold"), fg=TEXT, bg=BG
                 ).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(frame, text="5 proper Japanese anime characters — "
                             "2 male, 3 female. Jo pasand aye click karo, "
                             "Faizi waisa hi ban jayega aur save ho jayega.",
                 font=(FONT, 10), fg=MUTED, bg=BG, wraplength=720,
                 justify="left").pack(anchor="w", padx=18)

        body = tk.Frame(frame, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=12)
        self.big_label = tk.Label(body, bg=BG, bd=0)
        self.big_label.pack(side="left", padx=(0, 16))
        photo = self._load_image(self.char_image, 340)
        if photo:
            self.big_label.configure(image=photo)

        grid = tk.Frame(body, bg=BG)
        grid.pack(side="left", anchor="n")
        for index, (filename, name) in enumerate(CHARACTERS):
            cell = tk.Frame(grid, bg=BG)
            cell.grid(row=index // 3, column=index % 3, padx=6, pady=6)
            thumb = self._load_image(filename, 118)
            btn = tk.Button(cell, image=thumb, bg=BG, relief="flat", bd=0,
                            activebackground=BG,
                            command=lambda f=filename: self._choose_character(f))
            btn.pack()
            tk.Label(cell, text=name + ("  ✓" if filename == self.char_image
                                        else ""),
                     font=(FONT, 10, "bold"),
                     fg=PINK if filename == self.char_image else TEXT,
                     bg=BG).pack(pady=(2, 0))

    def _choose_character(self, filename):
        self.char_image = filename
        save_config_values({"CHAR_IMAGE": filename})
        self._build_all()

    # ------------------------------------------------------------ focus mode
    def _toggle_focus(self):
        self.focus_on = not self.focus_on
        if self.focus_on:
            self.focus_started = time.time()
            self.focus_warnings = 0
            self.focus_btn.configure(text="⏹ Stop Focus", bg=PINK,
                                     fg="#2b1400")
            self.say("sys", "🎯 Focus mode ON — 25 minute parhai. "
                            "Distraction khola to main pakar lunga!")
            self._speak("Focus mode on. Ab parhai karo, main dekh raha hun.")
        else:
            self.focus_btn.configure(text="▶ Start Focus (25 min)", bg=PANEL,
                                     fg=TEXT)
            self.focus_timer.configure(text="")
            self.say("sys", "Focus mode OFF kar diya.")

    def _focus_tick(self):
        if not self.focus_on:
            return
        elapsed = int(time.time() - self.focus_started)
        remaining = max(0, 25 * 60 - elapsed)
        self.focus_timer.configure(
            text=f"⏳ {remaining // 60:02d}:{remaining % 60:02d}  "
                 f"warnings: {self.focus_warnings}")
        if remaining == 0:
            self._toggle_focus()
            self.say("faizi", "🎉 25 minute focus mukammal! "
                              "Ab 5 minute break le lo.")
            self._speak("Focus mukammal. Break le lo.")
            return
        if time.time() - self._last_focus_check < 5:
            return
        self._last_focus_check = time.time()
        title = focus_guard.active_window_title()
        if focus_guard.classify_window(title) != "distraction":
            return
        self.focus_warnings += 1
        index = min(self.focus_warnings, len(focus_guard.WARNINGS)) - 1
        short = title.split("-")[0].strip()[:40] or "distraction"
        warning = focus_guard.WARNINGS[index].format(title=short)
        self.say("faizi", "⚠ " + warning)
        self._speak(warning)
        self._set_pill("Focus!", RED)
        if self.focus_warnings >= 3 and self.focus_strict.get():
            if focus_guard.close_active_window():
                self.say("sys", "Strict mode: distraction window band "
                                "kar di.")
            self.focus_warnings = 0

    # ------------------------------------------------------------ chat UI
    def _build_chat(self, frame):
        header = tk.Frame(frame, bg=BG)
        header.pack(fill="x", padx=18, pady=(14, 2))
        tk.Label(header, text=self.t("greeting"), font=(FONT, 16, "bold"),
                 fg=TEXT, bg=BG).pack(side="left")
        self.pill = tk.Label(header, text=f"● {self.t('ready')}",
                             font=(FONT, 10, "bold"), fg=GREEN, bg=PANEL,
                             padx=10, pady=3)
        self.pill.pack(side="right")
        tk.Button(header, text=self.t("clear"), font=(FONT, 9), fg=MUTED,
                  bg=PANEL, activebackground=PANEL2, activeforeground=TEXT,
                  relief="flat", padx=10, pady=3,
                  command=self._clear_chat).pack(side="right", padx=(0, 8))

        self.telemetry = tk.Label(frame, text="CPU --  RAM --",
                                  font=("Consolas", 9, "bold"), fg=CYAN,
                                  bg=BG, anchor="e")
        self.telemetry.pack(fill="x", padx=18)
        self.status = tk.Label(frame, text=self.t("checking"),
                               font=(FONT, 9), fg=MUTED, bg=BG, anchor="w")
        self.status.pack(fill="x", padx=18)

        self.banner = tk.Button(
            frame, text=self.t("banner"), font=(FONT, 10, "bold"),
            fg="#3a2a00", bg=AMBER, activebackground="#f59e0b",
            relief="flat", pady=7, command=self.show_setup)

        self._build_input_bar(frame)

        self.chat = scrolledtext.ScrolledText(
            frame, wrap="word", font=(FONT, 11), bg=BG, fg=TEXT,
            insertbackground=TEXT, relief="flat", padx=14, pady=10,
            state="disabled", cursor="arrow")
        self.chat.pack(fill="both", expand=True, padx=10, pady=8)
        self.chat.tag_config("you_label", foreground=PINK,
                             font=(FONT, 8, "bold"), justify="right",
                             rmargin=14, spacing1=8)
        self.chat.tag_config("you", foreground=TEXT, background="#3d1a05",
                             justify="right", rmargin=14, lmargin1=180,
                             lmargin2=180, spacing1=4, spacing3=10)
        self.chat.tag_config("faizi_label", foreground=CYAN,
                             font=(FONT, 8, "bold"), lmargin1=14, spacing1=8)
        self.chat.tag_config("faizi", foreground=TEXT, background=PANEL,
                             lmargin1=14, lmargin2=14, rmargin=180,
                             spacing1=4, spacing3=10)
        self.chat.tag_config("sys", foreground=MUTED,
                             font=(FONT, 9, "italic"), justify="center",
                             spacing1=6, spacing3=6)

    def _build_input_bar(self, frame):
        bottom = tk.Frame(frame, bg=PANEL, padx=6, pady=6)
        bottom.pack(side="bottom", fill="x", padx=16, pady=(2, 16))
        self.entry = tk.Entry(bottom, font=(FONT, 12), bg=PANEL, fg=MUTED,
                              insertbackground=TEXT, relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=8)
        self.entry.insert(0, self.t("placeholder"))
        self._placeholder = True
        self.entry.bind("<FocusIn>", self._entry_focus_in)
        self.entry.bind("<FocusOut>", self._entry_focus_out)
        self.entry.bind("<Return>", lambda _e: self.send())
        tk.Button(bottom, text="👁 Screen", font=(FONT, 11, "bold"),
                  bg=PANEL2, fg=CYAN, activebackground=PANEL, relief="flat",
                  padx=12, pady=7,
                  command=lambda: self.send("screen par kya hai, dekho")
                  ).pack(side="left", padx=(0, 6))
        tk.Button(bottom, text="📷 Camera", font=(FONT, 11, "bold"),
                  bg=PANEL2, fg=CYAN, activebackground=PANEL, relief="flat",
                  padx=12, pady=7,
                  command=lambda: self.send("camera se dekho, saamne kya hai")
                  ).pack(side="left", padx=(0, 6))
        self.mic_btn = tk.Button(bottom, text=self.t("mic"),
                                 font=(FONT, 11, "bold"), bg=PANEL2, fg=CYAN,
                                 activebackground=PANEL, relief="flat",
                                 padx=14, pady=7, command=self.listen_once)
        self.mic_btn.pack(side="left", padx=(0, 6))
        self.send_btn = tk.Button(bottom, text=self.t("send"),
                                  font=(FONT, 11, "bold"), bg=PINK,
                                  fg="#2b1400", activebackground="#ff8fbc",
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
            self.entry.insert(0, self.t("placeholder"))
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
            self.chat.insert("end", self.t("you") + "\n", "you_label")
            self.chat.insert("end", f"  {text}  \n", "you")
        elif who == "faizi":
            self.chat.insert("end", "FAIZI ✨\n", "faizi_label")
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
        self._set_pill(self.t("thinking"), AMBER)
        self.status.configure(text=self.t("thinking"))
        low = text.lower()
        special = None
        if low.startswith(("yaad rakho", "remember")):
            fact = text.split(" ", 2)[-1] if low.startswith("yaad") else \
                text.split(" ", 1)[-1]
            faizi_extras.remember(fact)
            special = f"Yaad kar liya: {fact}"
        elif any(w in low for w in ("kya yaad hai", "what do you remember")):
            facts = faizi_extras.memories()
            special = ("Mujhe ye yaad hai:\n- " + "\n- ".join(facts)
                       if facts else "Abhi kuch yaad nahi. Bolo: "
                                     "'yaad rakho mera naam ...'")
        elif "remind" in low or "yaad dila" in low:
            parsed = faizi_extras.parse_reminder(text)
            if parsed:
                seconds, message = parsed
                faizi_extras.add_reminder(seconds, message)
                special = (f"Reminder laga diya: {seconds // 60} minute "
                           f"baad '{message}' yaad dilaunga.")
            else:
                special = ("Aise bolo: '10 minute baad remind karo "
                           "paani peena hai'")
        if special:
            self.busy = False
            self._set_pill(self.t("ready"), GREEN)
            self.say("faizi", special)
            self._speak(special)
            return
        if "camera" in low and any(w in low for w in
                                   ("dekho", "kya", "see", "look")):
            threading.Thread(target=self._work_camera, args=(text,),
                             daemon=True).start()
        elif ("website banao" in low or "website bana do" in low
              or "make a website" in low or "create a website" in low):
            threading.Thread(target=self._work_website, args=(text,),
                             daemon=True).start()
        elif any(w in low for w in ("news", "khabrein", "khabren",
                                    "headlines")):
            threading.Thread(target=self._work_news, args=(text,),
                             daemon=True).start()
        elif "screen" in low and any(w in low for w in
                                   ("dekho", "kya", "what", "see", "look",
                                    "error", "samjhao", "explain")):
            threading.Thread(target=self._work_screen, args=(text,),
                             daemon=True).start()
        else:
            threading.Thread(target=self._work, args=(text,),
                             daemon=True).start()

    def _work_screen(self, question):
        try:
            reply = brain.ask_screen(question)
            self.history.append(("user", question))
            self.history.append(("assistant", reply))
            self.history = self.history[-20:]
            self.events.put(("reply", reply))
        except Exception as exc:
            self.events.put(("sys", f"Screen nahi dekh saka: {exc}"))
        finally:
            self.events.put(("done",
                             brain.status_line(i18n.status_lang(self.lang))))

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
            self.events.put(("sys", f"Error: {exc}"))
        finally:
            self.events.put(("done",
                             brain.status_line(i18n.status_lang(self.lang))))

    def _finish_work(self, reply):
        self.events.put(("reply", reply))
        self.events.put(("done",
                         brain.status_line(i18n.status_lang(self.lang))))

    def _work_camera(self, question):
        try:
            self._finish_work(faizi_extras.ask_camera(question))
        except Exception as exc:
            self.events.put(("sys", f"Camera nahi dekh saka: {exc}"))
            self.events.put(("done",
                             brain.status_line(i18n.status_lang(self.lang))))

    def _work_website(self, text):
        try:
            self.events.put(("sys", "Website bana raha hun, thoda time "
                                    "lagega..."))
            path = faizi_extras.generate_website(text)
            import webbrowser
            webbrowser.open(path.as_uri())
            self._finish_work(f"Website bana di aur browser mein khol di: "
                              f"{path}")
        except Exception as exc:
            self.events.put(("sys", f"Website nahi bani: {exc}"))
            self.events.put(("done",
                             brain.status_line(i18n.status_lang(self.lang))))

    def _work_news(self, text):
        try:
            lang = "ur" if any(w in text.lower() for w in
                               ("khabr", "urdu")) else "en"
            titles = faizi_extras.news_headlines(lang=lang)
            self._finish_work("Aaj ki bari khabrein:\n• "
                              + "\n• ".join(titles))
        except Exception as exc:
            self.events.put(("sys", f"News nahi mili (internet chahiye): "
                                    f"{exc}"))
            self.events.put(("done",
                             brain.status_line(i18n.status_lang(self.lang))))

    def _confirm(self, description):
        answer = {}
        done = threading.Event()
        self.events.put(("confirm", (description, answer, done)))
        done.wait(timeout=120)
        return bool(answer.get("yes"))

    def _confirm_dialog(self, description):
        result = {"yes": False}
        win = tk.Toplevel(self.root)
        win.title("Faizi")
        win.configure(bg=PANEL)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        tk.Label(win, text=self.t("confirm"), font=(FONT, 14, "bold"),
                 fg=AMBER, bg=PANEL).pack(anchor="w", padx=20, pady=(16, 6))
        tk.Label(win, text=description, font=(FONT, 11), fg=TEXT, bg=PANEL,
                 wraplength=380, justify="left").pack(anchor="w", padx=20)
        row = tk.Frame(win, bg=PANEL)
        row.pack(fill="x", padx=20, pady=16)

        def close(yes):
            result["yes"] = yes
            win.destroy()

        tk.Button(row, text=self.t("no"), font=(FONT, 11), fg=TEXT,
                  bg=PANEL2, relief="flat", padx=14, pady=7,
                  command=lambda: close(False)).pack(side="left")
        tk.Button(row, text=self.t("yes"), font=(FONT, 11, "bold"),
                  fg="#2b1400", bg=PINK, relief="flat", padx=14, pady=7,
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
                    self.mic_btn.configure(text=self.t("mic"), fg=CYAN)
                    self.send(payload)
                elif kind == "status":
                    self.status.configure(text=payload)
                elif kind == "setup_checks":
                    self._checks = payload
                    self._show_setup_checks(payload)
                elif kind == "setup_log":
                    self._setup_log(payload)
                elif kind == "setup_progress":
                    pct, text = payload
                    self._setup_progress(pct, text)
                elif kind == "setup_done":
                    self.setting_up = False
                    self.setup_btn.configure(state="normal",
                                             text=self.t("setup_btn"))
                    self._checks = payload
                    self._show_setup_checks(payload)
                    self.say("sys", "✓ Setup complete! ✨")
                elif kind == "setup_error":
                    self.setting_up = False
                    self.setup_btn.configure(state="normal",
                                             text=self.t("setup_retry"))
                    self._setup_log(f"✗ {payload}")
                    self._setup_progress(0, "✗ " + str(payload))
                elif kind == "done":
                    self.busy = False
                    self.listening = False
                    self.mic_btn.configure(text=self.t("mic"), fg=CYAN)
                    self._set_pill(self.t("ready"), GREEN)
                    self.status.configure(text=payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    # ------------------------------------------------------------ setup UI
    def _build_setup(self, frame):
        tk.Label(frame, text=self.t("setup_title"), font=(FONT, 16, "bold"),
                 fg=TEXT, bg=BG).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(frame, text=self.t("setup_desc"), font=(FONT, 10),
                 fg=MUTED, bg=BG, wraplength=680, justify="left"
                 ).pack(anchor="w", padx=18)

        self.checks_frame = tk.Frame(frame, bg=PANEL, padx=14, pady=10)
        self.checks_frame.pack(fill="x", padx=18, pady=12)
        tk.Label(self.checks_frame, text=self.t("setup_checking"),
                 font=(FONT, 10), fg=MUTED, bg=PANEL).pack(anchor="w")

        self.setup_btn = tk.Button(
            frame, text=self.t("setup_btn"), font=(FONT, 13, "bold"),
            bg=PINK, fg="#2b1400", activebackground="#ff8fbc", relief="flat",
            pady=10, command=self._start_setup)
        self.setup_btn.pack(fill="x", padx=18, pady=(2, 10))

        self.progress_label = tk.Label(frame, text="", font=(FONT, 10),
                                       fg=TEXT, bg=BG, anchor="w")
        self.progress_label.pack(fill="x", padx=18)
        bar_bg = tk.Frame(frame, bg=PANEL, height=14)
        bar_bg.pack(fill="x", padx=18, pady=(4, 10))
        bar_bg.pack_propagate(False)
        self.progress_bar = tk.Frame(bar_bg, bg=CYAN, height=14, width=0)
        self.progress_bar.place(x=0, y=0, relheight=1.0, width=0)
        self._progress_bg = bar_bg

        self.setup_log_box = scrolledtext.ScrolledText(
            frame, wrap="word", font=("Consolas", 9), bg=PANEL, fg=MUTED,
            relief="flat", padx=12, pady=8, state="disabled", height=9)
        self.setup_log_box.pack(fill="both", expand=True, padx=18,
                                pady=(0, 16))

    def _refresh_setup_checks(self):
        lang = i18n.status_lang(self.lang)
        try:
            checks = setup_manager.check_all(lang)
        except Exception:
            checks = []
        self.events.put(("setup_checks", checks))
        self.events.put(("status", brain.status_line(lang)))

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
        if setup_manager.setup_complete(checks):
            self.setup_badge.configure(text=self.t("badge_ok"), fg=GREEN)
            self.banner.pack_forget()
        else:
            self.setup_badge.configure(text=self.t("badge_pending"), fg=AMBER)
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
                                 text=self.t("setup_running"))
        self._setup_log("— Setup —")
        lang = i18n.status_lang(self.lang)

        def log(text):
            self.events.put(("setup_log", text))

        def percent(pct, text):
            self.events.put(("setup_progress", (pct, text)))

        def run():
            try:
                checks = setup_manager.run_full_setup(
                    log, percent, confirm=self._confirm, lang=lang)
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
        self.mic_btn.configure(text="🔴 " + self.t("listening"), fg=RED)
        self._set_pill(self.t("listening"), RED)
        self.status.configure(text=self.t("listening"))

        def run():
            try:
                text = self._listen()
                self.events.put(("heard", text))
            except ImportError:
                self.events.put(("sys", "Voice packages are not installed "
                                        "yet. Open the Setup screen and "
                                        "click one-click setup."))
                self.events.put(("done", brain.status_line(
                    i18n.status_lang(self.lang))))
            except Exception:
                self.events.put(("sys", "I could not hear that clearly. "
                                        "Please try again, and check the "
                                        "microphone status on the Setup "
                                        "screen."))
                self.events.put(("done", brain.status_line(
                    i18n.status_lang(self.lang))))

        threading.Thread(target=run, daemon=True).start()

    def _on_wake_toggle(self):
        if self.wake_on.get() and (self._wake_thread is None
                                   or not self._wake_thread.is_alive()):
            self._wake_thread = threading.Thread(target=self._wake_loop,
                                                 daemon=True)
            self._wake_thread.start()
            self.say("sys", "Wake word ON. Say 'Faizi, open Chrome'.")
        elif not self.wake_on.get():
            self.say("sys", "Wake word OFF.")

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
                self.events.put(("status", self.t("listening")))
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
