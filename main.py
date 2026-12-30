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
import i18n
import pc_control
import setup_manager

BG = "#14092e"          # deep anime-night indigo
SIDEBAR = "#1b0f3d"
PANEL = "#241452"
PANEL2 = "#2e1a66"
PINK = "#ff5da2"
CYAN = "#37e6ff"
VIOLET = "#8b5cf6"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#fb7185"
TEXT = "#f3efff"
MUTED = "#b3a6e0"
FONT = "Segoe UI"

QUICK_COMMANDS = [
    ("📸 Screenshot", "take a screenshot"),
    ("🌐 Open Chrome", "open chrome"),
    ("🕐 What time is it", "what time is it"),
    ("📁 Downloads", "open downloads"),
    ("🔊 Volume up", "volume up"),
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

        self.char_canvas = tk.Canvas(bar, width=158, height=158,
                                     bg=SIDEBAR, highlightthickness=0)
        self.char_canvas.pack(pady=(10, 0))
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
        active_btn.configure(bg=PINK, fg="#2b0a1a")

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
        """Character blink + halka bob; state ke hisaab se expression."""
        try:
            bob = int(3 * math.sin(time.time() * 2.2))
            blink = (time.time() % 3.6) > 3.45
            state = ("listening" if self.listening else
                     "thinking" if self.busy else "ready")
            self._draw_character(self.char_canvas, 158, bob, blink, state)
            if self.screen == "character" and hasattr(self, "big_canvas"):
                self._draw_character(self.big_canvas, 320, bob * 2, blink,
                                     state)
        except tk.TclError:
            return
        self.root.after(120, self._animate)

    def _draw_character(self, cv, size, bob=0, blink=False, state="ready"):
        """Chibi anime character canvas par banao. size = canvas width."""
        cv.delete("all")
        s = size / 190.0
        cx = size / 2
        cy = size / 2 + bob
        hair, eyes = self.char["hair"], self.char["eyes"]
        skin, outfit = self.char["skin"], self.char["outfit"]
        style, accessory = self.char["style"], self.char["accessory"]

        def X(v):
            return cx + v * s

        def Y(v):
            return cy + v * s

        # sparkles + glow ring
        for dx, dy, r, col in ((-78, -70, 3, CYAN), (80, -58, 4, PINK),
                               (-84, 30, 3, PINK), (84, 42, 3, CYAN),
                               (62, -84, 2, AMBER), (-58, -86, 2, AMBER)):
            cv.create_text(X(dx), Y(dy), text="✦", fill=col,
                           font=(FONT, int(r * 4 * s) + 6))
        cv.create_oval(X(-86), Y(-86), X(86), Y(86), outline=VIOLET,
                       width=max(2, int(3 * s)))
        cv.create_oval(X(-80), Y(-80), X(80), Y(80), outline=PINK,
                       width=1, dash=(4, 6))

        # long hair peeche
        if style == "long":
            cv.create_oval(X(-58), Y(-62), X(58), Y(78), fill=hair,
                           outline="")
        # body / hoodie
        cv.create_polygon(X(-42), Y(88), X(-34), Y(48), X(34), Y(48),
                          X(42), Y(88), fill=outfit, outline="")
        cv.create_polygon(X(-14), Y(50), X(14), Y(50), X(0), Y(72),
                          fill=PINK, outline="")
        cv.create_text(X(0), Y(80), text="F", fill="#ffffff",
                       font=(FONT, int(13 * s) + 4, "bold"))
        # neck + face
        cv.create_rectangle(X(-9), Y(34), X(9), Y(52), fill=skin, outline="")
        cv.create_oval(X(-46), Y(-52), X(46), Y(48), fill=skin, outline="")
        # ears
        cv.create_oval(X(-52), Y(-8), X(-40), Y(14), fill=skin, outline="")
        cv.create_oval(X(40), Y(-8), X(52), Y(14), fill=skin, outline="")

        # hair styles
        if style == "spiky":
            spikes = [(-48, -18), (-52, -58), (-30, -42), (-26, -78),
                      (-6, -52), (4, -84), (16, -54), (34, -76),
                      (36, -44), (54, -56), (48, -16), (30, -34),
                      (12, -26), (-8, -34), (-28, -26)]
            cv.create_polygon(*[coord for x, y in spikes
                                for coord in (X(x), Y(y))],
                              fill=hair, outline="")
        elif style == "long":
            cv.create_arc(X(-50), Y(-66), X(50), Y(6), start=0, extent=180,
                          fill=hair, outline="")
            cv.create_polygon(X(-50), Y(-30), X(-18), Y(-44), X(-30), Y(-14),
                              X(-6), Y(-40), X(4), Y(-16), X(24), Y(-42),
                              X(38), Y(-18), X(50), Y(-34), X(50), Y(-52),
                              X(-50), Y(-52), fill=hair, outline="")
        elif style == "cap":
            cv.create_arc(X(-48), Y(-70), X(48), Y(-6), start=0, extent=180,
                          fill=hair, outline="")
            cv.create_oval(X(-58), Y(-38), X(58), Y(-24), fill=hair,
                           outline="")
            cv.create_text(X(0), Y(-52), text="F", fill="#ffffff",
                           font=(FONT, int(14 * s) + 4, "bold"))
        elif style == "cat":
            for sign in (-1, 1):
                cv.create_polygon(X(sign * 44), Y(-34), X(sign * 50), Y(-76),
                                  X(sign * 16), Y(-52), fill=hair,
                                  outline="")
                cv.create_polygon(X(sign * 40), Y(-42), X(sign * 44), Y(-64),
                                  X(sign * 24), Y(-50), fill=PINK,
                                  outline="")
            cv.create_arc(X(-48), Y(-66), X(48), Y(2), start=0, extent=180,
                          fill=hair, outline="")
            cv.create_polygon(X(-48), Y(-28), X(-16), Y(-42), X(-26), Y(-14),
                              X(0), Y(-38), X(14), Y(-14), X(34), Y(-40),
                              X(48), Y(-26), X(48), Y(-50), X(-48), Y(-50),
                              fill=hair, outline="")

        # eyes (anime bade, chamak ke saath)
        for sign in (-1, 1):
            ex = sign * 19
            if blink or state == "listening":
                cv.create_arc(X(ex - 11), Y(-6), X(ex + 11), Y(12),
                              start=200, extent=140, style="arc",
                              outline="#241452", width=max(2, int(3 * s)))
            else:
                cv.create_oval(X(ex - 10), Y(-12), X(ex + 10), Y(14),
                               fill="#ffffff", outline="")
                cv.create_oval(X(ex - 7), Y(-9), X(ex + 7), Y(12),
                               fill=eyes, outline="")
                cv.create_oval(X(ex - 3.5), Y(-4), X(ex + 3.5), Y(8),
                               fill="#14092e", outline="")
                cv.create_oval(X(ex - 4), Y(-7), X(ex + 1), Y(-2),
                               fill="#ffffff", outline="")
                cv.create_oval(X(ex + 2), Y(4), X(ex + 5), Y(7),
                               fill="#ffffff", outline="")
            # eyelash / brow
            cv.create_arc(X(ex - 12), Y(-16), X(ex + 12), Y(8), start=25,
                          extent=130, style="arc", outline="#241452",
                          width=max(2, int(3 * s)))
        # nose, mouth, blush
        cv.create_line(X(0), Y(12), X(-2), Y(18), fill="#d99a76",
                       width=max(1, int(2 * s)))
        if state == "thinking":
            cv.create_oval(X(-5), Y(24), X(5), Y(34), fill="#b3546e",
                           outline="")
        elif state == "listening":
            cv.create_arc(X(-12), Y(16), X(12), Y(38), start=200,
                          extent=140, style="arc", outline="#b3546e",
                          width=max(2, int(3 * s)))
        else:
            cv.create_arc(X(-11), Y(14), X(11), Y(36), start=200,
                          extent=140, style="arc", outline="#b3546e",
                          width=max(2, int(3 * s)))
        for sign in (-1, 1):
            cv.create_oval(X(sign * 38 - 9), Y(12), X(sign * 38 + 9), Y(22),
                           fill="#ffb3cd", outline="")

        # accessories
        if accessory == "headset":
            cv.create_arc(X(-54), Y(-58), X(54), Y(30), start=0, extent=180,
                          style="arc", outline=CYAN,
                          width=max(3, int(6 * s)))
            for sign in (-1, 1):
                cv.create_oval(X(sign * 54 - 8), Y(-16), X(sign * 54 + 8),
                               Y(16), fill=PANEL2, outline=CYAN,
                               width=max(2, int(2 * s)))
            cv.create_line(X(52), Y(14), X(30), Y(34), fill=CYAN,
                           width=max(2, int(3 * s)))
            cv.create_oval(X(24), Y(30), X(36), Y(42), fill=PINK,
                           outline="")
        elif accessory == "glasses":
            for sign in (-1, 1):
                cv.create_oval(X(sign * 19 - 16), Y(-16), X(sign * 19 + 16),
                               Y(18), outline="#241452",
                               width=max(2, int(3 * s)))
            cv.create_line(X(-3), Y(-2), X(3), Y(-2), fill="#241452",
                           width=max(2, int(3 * s)))
        elif accessory == "star":
            cv.create_text(X(38), Y(-46), text="★", fill=AMBER,
                           font=(FONT, int(22 * s) + 6, "bold"))

    def _build_character(self, frame):
        tk.Label(frame, text="🎨  Customize Faizi",
                 font=(FONT, 16, "bold"), fg=TEXT, bg=BG
                 ).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(frame, text="Hair, eyes, skin, outfit, style aur accessory "
                             "apne hisaab se badlo — sab save ho jata hai.",
                 font=(FONT, 10), fg=MUTED, bg=BG).pack(anchor="w", padx=18)

        body = tk.Frame(frame, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=10)
        self.big_canvas = tk.Canvas(body, width=320, height=320, bg=BG,
                                    highlightthickness=0)
        self.big_canvas.pack(side="left", padx=(0, 10))

        options = tk.Frame(body, bg=BG)
        options.pack(side="left", fill="both", expand=True)
        self._swatch_row(options, "Hair color", "hair", HAIR_COLORS)
        self._swatch_row(options, "Eye color", "eyes", EYE_COLORS)
        self._swatch_row(options, "Skin tone", "skin", SKIN_TONES)
        self._swatch_row(options, "Outfit color", "outfit", OUTFIT_COLORS)
        self._choice_row(options, "Hair style", "style", HAIR_STYLES)
        self._choice_row(options, "Accessory", "accessory", ACCESSORIES)

        presets = tk.Frame(options, bg=BG)
        presets.pack(anchor="w", pady=(14, 0))
        tk.Label(presets, text="Presets:", font=(FONT, 10, "bold"),
                 fg=TEXT, bg=BG).pack(side="left", padx=(0, 8))
        for name, preset in (
                ("Neon", dict(CHAR_DEFAULTS)),
                ("Sakura", {"hair": "#ff5da2", "eyes": "#ff5da2",
                            "skin": "#ffe3d3", "outfit": "#ff5da2",
                            "style": "long", "accessory": "star"}),
                ("Cyber", {"hair": "#37e6ff", "eyes": "#37e6ff",
                           "skin": "#f1c27d", "outfit": "#1f2430",
                           "style": "cap", "accessory": "headset"}),
                ("Neko", {"hair": "#fbbf24", "eyes": "#34d399",
                          "skin": "#ffd7ba", "outfit": "#10b981",
                          "style": "cat", "accessory": "glasses"})):
            tk.Button(presets, text=name, font=(FONT, 10, "bold"), fg=TEXT,
                      bg=PANEL, activebackground=PINK, relief="flat",
                      padx=12, pady=5,
                      command=lambda p=preset: self._apply_char(p)
                      ).pack(side="left", padx=3)

    def _swatch_row(self, parent, label, key, colors):
        row = tk.Frame(parent, bg=BG)
        row.pack(anchor="w", pady=5)
        tk.Label(row, text=label, font=(FONT, 10, "bold"), fg=TEXT, bg=BG,
                 width=13, anchor="w").pack(side="left")
        for color in colors:
            tk.Button(row, bg=color, activebackground=color, relief="flat",
                      width=3, height=1, bd=0,
                      command=lambda c=color: self._set_char(key, c)
                      ).pack(side="left", padx=2)

    def _choice_row(self, parent, label, key, choices):
        row = tk.Frame(parent, bg=BG)
        row.pack(anchor="w", pady=5)
        tk.Label(row, text=label, font=(FONT, 10, "bold"), fg=TEXT, bg=BG,
                 width=13, anchor="w").pack(side="left")
        for choice in choices:
            tk.Button(row, text=choice.title(), font=(FONT, 10), fg=TEXT,
                      bg=PANEL, activebackground=PINK, relief="flat",
                      padx=10, pady=4,
                      command=lambda c=choice: self._set_char(key, c)
                      ).pack(side="left", padx=2)

    def _set_char(self, key, value):
        self.char[key] = value
        save_config_values({f"CHAR_{key.upper()}": value})

    def _apply_char(self, preset):
        self.char.update(preset)
        save_config_values({f"CHAR_{k.upper()}": v
                            for k, v in preset.items()})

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
        self.chat.tag_config("you", foreground=TEXT, background="#4a1030",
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
        self.mic_btn = tk.Button(bottom, text=self.t("mic"),
                                 font=(FONT, 11, "bold"), bg=PANEL2, fg=CYAN,
                                 activebackground=PANEL, relief="flat",
                                 padx=14, pady=7, command=self.listen_once)
        self.mic_btn.pack(side="left", padx=(0, 6))
        self.send_btn = tk.Button(bottom, text=self.t("send"),
                                  font=(FONT, 11, "bold"), bg=PINK,
                                  fg="#2b0a1a", activebackground="#ff8fbc",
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
            self.events.put(("sys", f"Error: {exc}"))
        finally:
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
                  fg="#2b0a1a", bg=PINK, relief="flat", padx=14, pady=7,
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
            bg=PINK, fg="#2b0a1a", activebackground="#ff8fbc", relief="flat",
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
