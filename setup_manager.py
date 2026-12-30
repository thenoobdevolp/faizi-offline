"""Faizi ka andar-wala setup engine.

GUI ke "Setup" screen ke peeche ka kaam yahan hai taake user ko alag se
setup.bat, downloads aur installs ki khap na karni pare:
- Python packages (pip) khud install
- Ollama na ho to official installer download karke (confirm ke baad) chalana
- RAM ke hisaab se local AI model download (progress ke saath)
- Whisper voice model pehle se download
- config.txt khud banana

Internet sirf pehli dafa setup ke liye chahiye. Us ke baad sab offline.
Downloads sirf official jagahon se: PyPI (pip) aur ollama.com.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import brain

BASE = brain.BASE
OLLAMA_INSTALLER_URL = "https://ollama.com/download/OllamaSetup.exe"

CORE_PACKAGES = {
    "requests": "requests",
    "pyttsx3": "pyttsx3",
    "PIL": "Pillow",
    "psutil": "psutil",
    "pyautogui": "pyautogui",
    "send2trash": "send2trash",
}
VOICE_PACKAGES = {
    "speech_recognition": "SpeechRecognition",
    "pyaudio": "PyAudio",
    "faster_whisper": "faster-whisper",
}


def _installed(module):
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def ram_gb():
    try:
        import psutil
        return psutil.virtual_memory().total / (1024 ** 3)
    except Exception:
        return 0


def recommended_model(ram=None):
    """RAM ke hisaab se model: 8 GB par halka, 16 GB par behtar."""
    ram = ram_gb() if ram is None else ram
    if ram and ram < 12:
        return "llama3.2:3b"
    return "qwen3:4b"


def ollama_exe():
    found = shutil.which("ollama")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA", "")
    candidate = Path(local) / "Programs" / "Ollama" / "ollama.exe"
    return str(candidate) if candidate.exists() else None


def mic_names():
    try:
        import speech_recognition as sr
        return [n for n in sr.Microphone.list_microphone_names() if n.strip()]
    except Exception:
        return []


def check_all(lang="ur"):
    """Setup checklist: [{key, label, ok, detail}, ...] GUI ke liye."""
    running, model_ok, model = brain.ollama_status()
    core_missing = [name for mod, name in CORE_PACKAGES.items()
                    if not _installed(mod)]
    voice_missing = [name for mod, name in VOICE_PACKAGES.items()
                     if not _installed(mod)]
    mics = mic_names()
    if lang == "en":
        return [
            {"key": "python", "label": "Python",
             "ok": sys.version_info >= (3, 11),
             "detail": f"{sys.version_info.major}.{sys.version_info.minor} running"},
            {"key": "core", "label": "Core packages",
             "ok": not core_missing,
             "detail": "all installed" if not core_missing
                       else "missing: " + ", ".join(core_missing)},
            {"key": "voice", "label": "Voice packages (mic + Whisper)",
             "ok": not voice_missing,
             "detail": "all installed" if not voice_missing
                       else "missing: " + ", ".join(voice_missing)},
            {"key": "ollama", "label": "Ollama (offline brain)",
             "ok": running,
             "detail": "running" if running else
                       ("installed, not running" if ollama_exe()
                        else "not installed - setup will download it")},
            {"key": "model", "label": f"AI model ({model})",
             "ok": model_ok,
             "detail": "downloaded" if model_ok else "download pending"},
            {"key": "mic", "label": "Microphone",
             "ok": bool(mics),
             "detail": mics[0] if mics else
                       "no mic found (typing still works)"},
        ]
    return [
        {"key": "python", "label": "Python",
         "ok": sys.version_info >= (3, 11),
         "detail": f"{sys.version_info.major}.{sys.version_info.minor} chal raha hai"},
        {"key": "core", "label": "Core packages",
         "ok": not core_missing,
         "detail": "sab lage hue hain" if not core_missing
                   else "missing: " + ", ".join(core_missing)},
        {"key": "voice", "label": "Voice packages (mic + Whisper)",
         "ok": not voice_missing,
         "detail": "sab lage hue hain" if not voice_missing
                   else "missing: " + ", ".join(voice_missing)},
        {"key": "ollama", "label": "Ollama (offline dimagh)",
         "ok": running,
         "detail": "chal raha hai" if running else
                   ("install hai, band hai" if ollama_exe()
                    else "install nahi hai — setup khud download karega")},
        {"key": "model", "label": f"AI model ({model})",
         "ok": model_ok,
         "detail": "download hai" if model_ok else "download baqi hai"},
        {"key": "mic", "label": "Microphone",
         "ok": bool(mics),
         "detail": mics[0] if mics else
                   "koi mic nahi mila (typing phir bhi chalegi)"},
    ]


def setup_complete(checks=None):
    checks = checks if checks is not None else check_all()
    return all(c["ok"] for c in checks if c["key"] != "mic")


def write_config(model, base=None):
    """config.txt banao/update karo, baqi settings chhede baghair."""
    base = Path(base) if base else BASE
    path = base / "config.txt"
    if path.exists():
        text = path.read_text(encoding="utf-8", errors="ignore")
    elif (base / "config.example.txt").exists():
        text = (base / "config.example.txt").read_text(
            encoding="utf-8", errors="ignore")
    else:
        text = "OLLAMA_URL=http://localhost:11434\nWHISPER_MODEL=base\nVOICE_LANG=en\n"
    lines, done = [], False
    for line in text.splitlines():
        if line.strip().upper().startswith("OLLAMA_MODEL="):
            lines.append(f"OLLAMA_MODEL={model}")
            done = True
        else:
            lines.append(line)
    if not done:
        lines.append(f"OLLAMA_MODEL={model}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _run_stream(cmd, log):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            errors="replace")
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            log(line)
    proc.wait()
    return proc.returncode


def install_packages(log, percent):
    percent(5, "Packages install ho rahe hain (pip)...")
    for req in ("requirements.txt", "requirements-voice.txt"):
        path = BASE / req
        if not path.exists():
            continue
        code = _run_stream(
            [sys.executable, "-m", "pip", "install", "-r", str(path)], log)
        if code != 0 and req == "requirements.txt":
            raise RuntimeError("Core packages install nahi hue. "
                               "Internet check karke dobara try karo.")
        if code != 0:
            log("Voice packages nahi lage — Faizi typing se chalega, "
                "mic baad mein setup ho jayega.")
    percent(25, "Packages tayyar hain.")


def _wait_for_ollama(seconds=60):
    for _ in range(seconds):
        running, _ok, _model = brain.ollama_status()
        if running:
            return True
        time.sleep(1)
    return False


def ensure_ollama(log, percent, confirm):
    running, _ok, _model = brain.ollama_status()
    if running:
        percent(35, "Ollama pehle se chal raha hai.")
        return
    exe = ollama_exe()
    if exe:
        percent(30, "Ollama start kar raha hun...")
        subprocess.Popen([exe, "serve"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if _wait_for_ollama(30):
            percent(35, "Ollama chal gaya.")
            return
    if sys.platform != "win32":
        raise RuntimeError("Ollama install nahi hai. ollama.com/download se "
                           "install karke dobara setup chalao.")
    percent(28, "Ollama official website se download ho raha hai...")
    import requests
    import tempfile
    dest = Path(tempfile.gettempdir()) / "OllamaSetup.exe"
    with requests.get(OLLAMA_INSTALLER_URL, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or 0)
        done = 0
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                fh.write(chunk)
                done += len(chunk)
                if total:
                    percent(28 + int(7 * done / total),
                            f"Ollama download: {done // 1048576} / "
                            f"{total // 1048576} MB")
    if not confirm("Ollama ka official installer download ho gaya hai.\n"
                   "Ab usay chala kar Ollama install karun?"):
        raise RuntimeError("Ollama install roka gaya. Jab chaho Setup se "
                           "dobara kar sakte ho.")
    percent(36, "Ollama install ho raha hai, window aye to Install dabao...")
    subprocess.run([str(dest)], check=False)
    if not _wait_for_ollama(90):
        # Installer ke baad app khud start ho jati hai; na ho to exe chalao.
        exe = ollama_exe()
        if exe:
            subprocess.Popen([exe, "serve"], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    if not _wait_for_ollama(60):
        raise RuntimeError("Ollama install ke baad bhi nahi chala. "
                           "Start menu se Ollama khol kar dobara try karo.")
    percent(40, "Ollama tayyar hai.")


def parse_pull_line(line):
    """Ollama /api/pull ki ek JSON line se (status, percent|None) nikalo."""
    try:
        data = json.loads(line)
    except (ValueError, TypeError):
        return None, None
    status = data.get("status", "")
    total, done = data.get("total"), data.get("completed")
    pct = int(100 * done / total) if total and done is not None else None
    return status, pct


def pull_model(model, log, percent):
    _running, installed, _m = brain.ollama_status()
    if installed:
        percent(85, f"Model {model} pehle se download hai.")
        return
    import requests
    _model, url = brain.ollama_settings()
    percent(42, f"AI model {model} download ho raha hai "
                "(pehli dafa time lagega)...")
    with requests.post(url + "/api/pull", json={"model": model},
                       stream=True, timeout=3600) as r:
        r.raise_for_status()
        for raw in r.iter_lines():
            if not raw:
                continue
            status, pct = parse_pull_line(raw.decode("utf-8", "replace"))
            if pct is not None:
                percent(42 + int(43 * pct / 100),
                        f"Model download: {pct}%")
            elif status:
                log(status)
    percent(85, "Model tayyar hai.")


def download_whisper(log, percent):
    config = brain.load_config()
    size = (config.get("WHISPER_MODEL") or "base").strip() or "base"
    percent(88, f"Voice model (Whisper {size}) tayyar kar raha hun...")
    try:
        from faster_whisper import WhisperModel
        WhisperModel(size, device="cpu", compute_type="int8")
        percent(97, "Voice model bhi tayyar hai.")
    except Exception as exc:
        log(f"Voice model abhi download nahi hua ({exc}). "
            "Pehli dafa Mic dabane par khud ho jayega.")


def run_full_setup(log, percent, confirm, lang="ur"):
    """Poora setup ek click mein. log(text), percent(0-100, text),
    confirm(sawal) -> bool. Aakhir mein summary lines ki list."""
    model = recommended_model()
    log(f"Tumhari RAM ke hisaab se model: {model}")
    install_packages(log, percent)
    write_config(model)
    log("config.txt bana di hai.")
    ensure_ollama(log, percent, confirm)
    pull_model(model, log, percent)
    download_vision(log, percent)
    download_whisper(log, percent)
    percent(100, "Setup mukammal! Ab internet band karke bhi Faizi chalega.")
    return check_all(lang)


def download_vision(log, percent):
    """Screen dekhne wala vision model (qwen2.5vl:3b) pehle se download."""
    percent(86, "Vision model (screen dekhne ke liye) tayyar kar raha hun...")
    try:
        import requests
        model = brain.vision_model()
        _m, url = brain.ollama_settings()
        with requests.post(url + "/api/pull", json={"model": model},
                           stream=True, timeout=3600) as r:
            r.raise_for_status()
            for raw in r.iter_lines():
                if not raw:
                    continue
                status, pct = parse_pull_line(raw.decode("utf-8", "replace"))
                if pct is not None:
                    percent(86 + int(6 * pct / 100),
                            f"Vision model download: {pct}%")
        log("Vision model tayyar hai — ab Faizi screen dekh sakta hai.")
    except Exception as exc:
        log(f"Vision model abhi download nahi hua ({exc}). "
            "Screen wala feature baad mein setup ho jayega.")
