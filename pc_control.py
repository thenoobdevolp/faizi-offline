"""Faizi - PC control actions (Windows).

Har action ek dict hai: {"type": "...", ...params}
Dangerous actions (shutdown, restart, close_app, run_command, delete)
se pehle confirm_fn(description) -> bool call hota hai. User No bole to
action nahi chalta.
"""
import os
import platform
import re
import shutil
import subprocess
import time
import urllib.parse
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

IS_WINDOWS = platform.system() == "Windows"
HOME = Path.home()

ALLOWED_ACTIONS = {
    "open_app", "close_app", "open_website", "search_web", "open_folder",
    "create_folder", "create_note", "type_text", "press_keys", "screenshot",
    "volume", "media", "lock_pc", "sleep_pc", "shutdown", "restart",
    "cancel_shutdown", "system_info", "set_clipboard", "get_clipboard",
    "run_command", "delete_path", "wait", "none", "brightness",
    "whatsapp", "rename_path", "move_path", "search_files",
}

NEEDS_CONFIRM = {"shutdown", "restart", "sleep_pc", "close_app",
                 "run_command", "delete_path", "type_text", "press_keys",
                 "lock_pc", "whatsapp", "rename_path", "move_path"}

# run_command mein ye patterns kabhi allow nahi, confirm ke baad bhi nahi.
BLOCKED_COMMAND_PATTERNS = [
    r"\bformat\b", r"\bdel\b.*\/s", r"\brmdir\b.*\/s", r"\brd\b.*\/s",
    r"rm\s+-rf", r"\breg\s+delete\b", r"\bdiskpart\b", r"\bbcdedit\b",
    r"\bcipher\b.*\/w", r"\bvssadmin\b.*delete", r"\bshutdown\b",
    r"Remove-Item", r"\bmkfs\b", r"\bdd\s+if=", r"\bnet\s+user\b",
    r"\bsc\s+(delete|stop)\b", r"\btakeown\b", r"\bicacls\b.*\/grant",
]

APP_MAP = {
    "chrome": "chrome", "google chrome": "chrome",
    "edge": "msedge", "microsoft edge": "msedge",
    "firefox": "firefox", "brave": "brave", "opera": "opera",
    "notepad": "notepad", "calculator": "calc", "calc": "calc",
    "paint": "mspaint", "explorer": "explorer", "file explorer": "explorer",
    "cmd": "cmd", "command prompt": "cmd", "powershell": "powershell",
    "vscode": "code", "vs code": "code", "visual studio code": "code",
    "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
    "spotify": "spotify", "whatsapp": "whatsapp", "telegram": "telegram",
    "vlc": "vlc", "task manager": "taskmgr", "control panel": "control",
    "snipping tool": "snippingtool", "camera": "microsoft.windows.camera:",
    "settings": "ms-settings:", "store": "ms-windows-store:",
}

FOLDER_MAP = {
    "desktop": HOME / "Desktop",
    "downloads": HOME / "Downloads",
    "documents": HOME / "Documents",
    "pictures": HOME / "Pictures",
    "music": HOME / "Music",
    "videos": HOME / "Videos",
    "home": HOME,
}

# Windows virtual-key codes
VK = {"volume_up": 0xAF, "volume_down": 0xAE, "mute": 0xAD,
      "play_pause": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}


@dataclass
class Result:
    ok: bool
    message: str


def _press_vk(code, times=1):
    if not IS_WINDOWS:
        return Result(False, "Ye action sirf Windows par chalta hai.")
    import ctypes
    for _ in range(max(1, min(times, 50))):
        ctypes.windll.user32.keybd_event(code, 0, 0, 0)
        ctypes.windll.user32.keybd_event(code, 0, 2, 0)  # key up
        time.sleep(0.05)
    return Result(True, "Ho gaya.")


def _start(target):
    """Windows par os.startfile, warna subprocess."""
    if IS_WINDOWS:
        os.startfile(target)  # noqa: S606 - user ke apne PC ka assistant hai
    else:
        subprocess.Popen([target], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)


def describe(action):
    t = action.get("type", "?")
    if t == "shutdown":
        return "PC band (shutdown) kar dun?"
    if t == "restart":
        return "PC restart kar dun?"
    if t == "sleep_pc":
        return "PC ko sleep par daal dun?"
    if t == "close_app":
        return f"'{action.get('target', '')}' band kar dun? Unsaved kaam zaya ho sakta hai."
    if t == "run_command":
        return f"Ye command chalaun?\n\n{action.get('command', '')}"
    if t == "type_text":
        return f"Ye text type karun?\n\n{action.get('text', '')}"
    if t == "press_keys":
        return f"Ye keys dabaun: {action.get('keys', '')}?"
    if t == "lock_pc":
        return "PC lock kar dun?"
    if t == "whatsapp":
        return (f"WhatsApp par {action.get('phone', '')} ko ye message "
                f"bhejne ke liye chat kholun?\n\n{action.get('message', '')}"
                "\n\n(Send tum khud dabao ge)")
    if t == "rename_path":
        return f"'{action.get('path', '')}' ka naam '{action.get('new_name', '')}' kar dun?"
    if t == "move_path":
        return f"'{action.get('path', '')}' ko '{action.get('destination', '')}' mein move kar dun?"
    if t == "delete_path":
        return f"'{action.get('path', '')}' Recycle Bin mein bhej dun?"
    return f"{t} kar dun?"


def execute(action, confirm_fn=None):
    """Ek action chalao. confirm_fn(description)->bool dangerous actions ke liye."""
    if not isinstance(action, dict):
        return Result(False, "Action samajh nahi aaya.")
    t = str(action.get("type", "none")).strip().lower()
    if t not in ALLOWED_ACTIONS or t == "none":
        return Result(False, f"Ye action mujhe nahi aata: {t}")

    if t in NEEDS_CONFIRM:
        if confirm_fn is None or not confirm_fn(describe(action)):
            return Result(False, "Theek hai, cancel kar diya.")

    try:
        return _execute_inner(t, action)
    except Exception as exc:  # har error user ko saaf batao, crash nahi
        return Result(False, f"Masla ho gaya ({t}): {exc}")


def _execute_inner(t, a):
    if t == "open_app":
        name = str(a.get("target", "")).strip().lower()
        if not name:
            return Result(False, "Kaun si app kholun?")
        if name in APP_MAP:
            target = APP_MAP[name]
        elif re.fullmatch(r"[a-z0-9][a-z0-9 ._-]*", name):
            # Sirf PATH par mojood program; arbitrary file/path kabhi nahi.
            target = shutil.which(name)
            if not target:
                return Result(False, f"'{name}' nahi mili. Shayad install nahi hai.")
        else:
            return Result(False, f"'{name}' kholna allowed nahi hai.")
        try:
            _start(target)
        except Exception:
            return Result(False, f"'{name}' nahi khuli. Shayad install nahi hai.")
        return Result(True, f"{name.title()} khol diya.")

    if t == "close_app":
        name = str(a.get("target", "")).strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9 ._-]*", name):
            return Result(False, f"'{name}' band karna allowed nahi hai.")
        exe = APP_MAP.get(name, name)
        if not exe.endswith(".exe"):
            exe += ".exe"
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        r = subprocess.run(["taskkill", "/IM", exe, "/F"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return Result(True, f"{name.title()} band kar diya.")
        return Result(False, f"{name.title()} chalti hui nahi mili.")

    if t == "open_website":
        url = str(a.get("url", "")).strip()
        if not url:
            return Result(False, "Kaun si website kholun?")
        if not re.match(r"^https?://", url):
            url = "https://" + url
        webbrowser.open(url)
        return Result(True, f"{url} khol diya.")

    if t == "search_web":
        query = str(a.get("query", "")).strip()
        engine = str(a.get("engine", "google")).strip().lower()
        if not query:
            return Result(False, "Kya search karun?")
        q = urllib.parse.quote_plus(query)
        urls = {
            "google": f"https://www.google.com/search?q={q}",
            "youtube": f"https://www.youtube.com/results?search_query={q}",
            "bing": f"https://www.bing.com/search?q={q}",
        }
        webbrowser.open(urls.get(engine, urls["google"]))
        return Result(True, f"{engine.title()} par '{query}' search kar diya.")

    if t == "open_folder":
        name = str(a.get("target", "")).strip().lower()
        path = FOLDER_MAP.get(name) or Path(str(a.get("target", ""))).expanduser()
        if not path.exists():
            return Result(False, f"Folder nahi mila: {path}")
        _start(str(path))
        return Result(True, f"{path.name or path} folder khol diya.")

    if t == "create_folder":
        path = Path(str(a.get("path", ""))).expanduser()
        if not str(path):
            return Result(False, "Folder ka naam/path batao.")
        if not path.is_absolute():
            path = HOME / "Desktop" / path
        path.mkdir(parents=True, exist_ok=True)
        return Result(True, f"Folder bana diya: {path}")

    if t == "create_note":
        title = re.sub(r'[\\/:*?"<>|]', "", str(a.get("title", "Note"))).strip() or "Note"
        text = str(a.get("text", ""))
        folder = HOME / "Desktop" / "Faizi Notes"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{title}.txt"
        n = 2
        while path.exists():
            path = folder / f"{title} ({n}).txt"
            n += 1
        path.write_text(text, encoding="utf-8")
        if a.get("open"):
            _start(str(path))
        return Result(True, f"Note save kar diya: {path}")

    if t == "type_text":
        text = str(a.get("text", ""))
        if not text:
            return Result(False, "Kya likhun?")
        try:
            import pyautogui
        except ImportError:
            return Result(False, "Typing ke liye pyautogui chahiye. setup.bat dobara chalao.")
        time.sleep(0.4)
        pyautogui.write(text, interval=0.02)
        if a.get("enter"):
            pyautogui.press("enter")
        return Result(True, "Likh diya.")

    if t == "press_keys":
        keys = a.get("keys") or []
        if isinstance(keys, str):
            keys = [k.strip() for k in keys.split("+") if k.strip()]
        if not keys:
            return Result(False, "Kaun si keys dabaun?")
        try:
            import pyautogui
        except ImportError:
            return Result(False, "Keys ke liye pyautogui chahiye. setup.bat dobara chalao.")
        if len(keys) == 1:
            pyautogui.press(keys[0])
        else:
            pyautogui.hotkey(*keys)
        return Result(True, f"{'+'.join(keys)} daba diya.")

    if t == "screenshot":
        folder = HOME / "Pictures" / "Faizi Screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"screenshot-{datetime.now():%Y%m%d-%H%M%S}.png"
        try:
            from PIL import ImageGrab
            ImageGrab.grab().save(path)
        except ImportError:
            try:
                import pyautogui
                pyautogui.screenshot(str(path))
            except ImportError:
                return Result(False, "Screenshot ke liye Pillow chahiye. setup.bat chalao.")
        return Result(True, f"Screenshot save ho gaya: {path}")

    if t == "volume":
        what = str(a.get("action", "up")).strip().lower()
        steps = int(a.get("steps", 5))
        if what in ("up", "increase", "barhao"):
            r = _press_vk(VK["volume_up"], steps)
            return Result(r.ok, "Awaz barha di." if r.ok else r.message)
        if what in ("down", "decrease", "kam"):
            r = _press_vk(VK["volume_down"], steps)
            return Result(r.ok, "Awaz kam kar di." if r.ok else r.message)
        r = _press_vk(VK["mute"])
        return Result(r.ok, "Mute on/off kar diya." if r.ok else r.message)

    if t == "media":
        what = str(a.get("action", "play_pause")).strip().lower()
        code = VK.get(what, VK["play_pause"])
        r = _press_vk(code)
        return Result(r.ok, "Ho gaya." if r.ok else r.message)

    if t == "lock_pc":
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return Result(True, "PC lock kar diya.")

    if t == "sleep_pc":
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
        return Result(True, "PC sleep par ja raha hai.")

    if t == "shutdown":
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        delay = max(0, min(int(a.get("delay_seconds", 10)), 3600))
        subprocess.run(["shutdown", "/s", "/t", str(delay)])
        return Result(True, f"PC {delay} second mein band ho jayega. "
                            "Cancel karna ho to bolo: shutdown cancel karo.")

    if t == "restart":
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        delay = max(0, min(int(a.get("delay_seconds", 10)), 3600))
        subprocess.run(["shutdown", "/r", "/t", str(delay)])
        return Result(True, f"PC {delay} second mein restart ho jayega.")

    if t == "cancel_shutdown":
        if not IS_WINDOWS:
            return Result(False, "Ye action sirf Windows par chalta hai.")
        subprocess.run(["shutdown", "/a"])
        return Result(True, "Shutdown cancel kar diya.")

    if t == "system_info":
        lines = [f"System: {platform.system()} {platform.release()}",
                 f"PC naam: {platform.node()}",
                 f"CPU cores: {os.cpu_count()}"]
        try:
            import psutil
            ram = psutil.virtual_memory()
            lines.append(f"RAM: {ram.used / 1e9:.1f} / {ram.total / 1e9:.1f} GB istemal")
            disk = psutil.disk_usage(str(HOME.anchor or "/"))
            lines.append(f"Disk free: {disk.free / 1e9:.0f} GB")
            lines.append(f"Battery: {psutil.sensors_battery().percent:.0f}%"
                         if psutil.sensors_battery() else "Battery: nahi (desktop)")
        except ImportError:
            pass
        return Result(True, "\n".join(lines))

    if t == "set_clipboard":
        text = str(a.get("text", ""))
        if IS_WINDOWS:
            subprocess.run("clip", input=text.encode("utf-16le"), check=False)
            return Result(True, "Clipboard par copy kar diya.")
        return Result(False, "Ye action sirf Windows par chalta hai.")

    if t == "get_clipboard":
        if IS_WINDOWS:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                capture_output=True, text=True)
            return Result(True, "Clipboard: " + (r.stdout.strip() or "(khaali)"))
        return Result(False, "Ye action sirf Windows par chalta hai.")

    if t == "run_command":
        command = str(a.get("command", "")).strip()
        if not command:
            return Result(False, "Command khaali hai.")
        for pattern in BLOCKED_COMMAND_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                return Result(False, "Ye command khatarnaak hai, main nahi chalaunga.")
        r = subprocess.run(command, shell=True, capture_output=True,
                           text=True, timeout=60)
        out = (r.stdout or r.stderr or "").strip()
        if len(out) > 1500:
            out = out[:1500] + "\n...(aur output kata gaya)"
        return Result(r.returncode == 0,
                      out or f"Command chal gayi (code {r.returncode}).")

    if t == "whatsapp":
        return (f"WhatsApp par {action.get('phone', '')} ko ye message "
                f"bhejne ke liye chat kholun?\n\n{action.get('message', '')}"
                "\n\n(Send tum khud dabao ge)")
    if t == "rename_path":
        return f"'{action.get('path', '')}' ka naam '{action.get('new_name', '')}' kar dun?"
    if t == "move_path":
        return f"'{action.get('path', '')}' ko '{action.get('destination', '')}' mein move kar dun?"
    if t == "delete_path":
        path = Path(str(a.get("path", ""))).expanduser()
        if not path.exists():
            return Result(False, f"Ye nahi mila: {path}")
        resolved = path.resolve()
        protected = {HOME.resolve(), Path(resolved.anchor)}
        if resolved in protected or len(resolved.parts) <= 2:
            return Result(False, "Ye folder delete karna allowed nahi hai.")
        try:
            from send2trash import send2trash
            send2trash(str(path))
        except ImportError:
            return Result(False, "Delete ke liye send2trash chahiye. setup.bat chalao.")
        return Result(True, f"Recycle Bin mein bhej diya: {path.name}")


    if t == "brightness":
        if not IS_WINDOWS:
            return Result(False, "Brightness sirf Windows laptop par chalti hai.")
        level = a.get("level")
        direction = str(a.get("action", "")).lower()
        if level is None:
            current = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-WmiObject -Namespace root/WMI -Class "
                 "WmiMonitorBrightness).CurrentBrightness"],
                capture_output=True, text=True)
            try:
                level = int(current.stdout.strip().splitlines()[0])
            except Exception:
                return Result(False, "Brightness parh nahi saka "
                                     "(desktop monitor par ye nahi chalta).")
            level += 20 if direction == "up" else -20
        level = max(0, min(100, int(level)))
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-WmiObject -Namespace root/WMI -Class "
             "WmiMonitorBrightnessMethods).WmiSetBrightness(1,"
             f"{level})"], capture_output=True, text=True)
        if r.returncode == 0:
            return Result(True, f"Brightness {level}% kar di.")
        return Result(False, "Brightness change nahi hui.")

    if t == "whatsapp":
        phone = re.sub(r"\D", "", str(a.get("phone", "")))
        message = str(a.get("message", "")).strip()
        if not phone:
            return Result(False, "WhatsApp number batao (country code ke saath).")
        url = (f"https://web.whatsapp.com/send?phone={phone}"
               f"&text={urllib.parse.quote(message)}")
        webbrowser.open(url)
        return Result(True, "WhatsApp chat khol di hai, message likha hua "
                            "hai — Send tum khud dabao.")

    if t in ("rename_path", "move_path"):
        source = Path(str(a.get("path", ""))).expanduser()
        if not source.is_absolute():
            source = HOME / "Desktop" / source
        if not source.exists():
            return Result(False, f"File/folder nahi mila: {source}")
        if t == "rename_path":
            new_name = re.sub(r'[\\/:*?"<>|]', "",
                              str(a.get("new_name", ""))).strip()
            if not new_name:
                return Result(False, "Naya naam batao.")
            destination = source.with_name(new_name)
        else:
            destination = Path(str(a.get("destination", ""))).expanduser()
            if not destination.is_absolute():
                destination = HOME / destination
            destination.mkdir(parents=True, exist_ok=True)
            destination = destination / source.name
        if destination.exists():
            return Result(False, f"Wahan pehle se hai: {destination.name}")
        shutil.move(str(source), str(destination))
        return Result(True, f"Ho gaya: {destination}")

    if t == "search_files":
        query = str(a.get("query", "")).strip().lower()
        if not query:
            return Result(False, "Kya search karun?")
        found = []
        for folder in (HOME / "Desktop", HOME / "Documents",
                       HOME / "Downloads", HOME / "Pictures"):
            if not folder.exists():
                continue
            for path in folder.rglob("*"):
                if query in path.name.lower():
                    found.append(str(path))
                    if len(found) >= 10:
                        break
            if len(found) >= 10:
                break
        if not found:
            return Result(False, f"'{query}' naam ki koi file nahi mili.")
        return Result(True, "Ye mili hain:\n" + "\n".join(found))

    if t == "wait":
        seconds = max(0, min(float(a.get("seconds", 1)), 10))
        time.sleep(seconds)
        return Result(True, f"{seconds} second ruk gaya.")

    return Result(False, f"Ye action mujhe nahi aata: {t}")
