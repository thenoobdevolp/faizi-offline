"""Study/Focus mode: Faizi watches the active window (only while focus
mode is ON) and reacts when a distraction app/site is opened, like the
assistant in the demo video that caught its user not studying.

Nothing is recorded or sent anywhere: only the active window title is
read locally, every few seconds, and only during focus mode.
"""

DISTRACTIONS = (
    "youtube", "instagram", "facebook", "tiktok", "netflix", "prime video",
    "hotstar", "twitch", "reddit", "twitter", " x.com", "snapchat",
    "whatsapp", "telegram", "discord", "spotify", "vlc", "steam",
    "epic games", "roblox", "minecraft", "valorant", "fortnite", "gta",
    "pubg", "free fire", "candy crush", "reels", "shorts",
)

STUDY = (
    "pdf", "word", "excel", "powerpoint", "onenote", "notepad", "vscode",
    "visual studio", "classroom", "coursera", "udemy", "khan academy",
    "wikipedia", "docs.google", "drive.google", "chatgpt", "faizi",
    "calculator", "paint", "explorer", "settings", "task manager",
)


def classify_window(title):
    """'distraction' | 'study' | 'unknown' from a window title."""
    low = f" {(title or '').lower()} "
    if any(word in low for word in DISTRACTIONS):
        return "distraction"
    if any(word in low for word in STUDY):
        return "study"
    return "unknown"


def active_window_title():
    """Windows par sab se upar wali window ka title (warna khaali)."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value
    except Exception:
        return ""


WARNINGS = [
    "Focus mode ON hai aur tum {title} par ho. Parhai ka time hai, wapas aao!",
    "Phir distraction? {title} band karo, study par dhyaan do.",
    "Aakhri warning! {title} abhi band karo warna main band kar dunga.",
]


def close_active_window():
    """Strict focus mode: distraction window band karo (WM_CLOSE)."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
        return True
    except Exception:
        return False
