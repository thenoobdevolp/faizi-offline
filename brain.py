"""Faizi ka dimagh (brain) - 100% OFFLINE, no API key.

Roman Urdu comments are intentional: Faizi understands English and
Roman Urdu commands. See README.md for English documentation.

Dimagh tumhare apne PC par chalta hai:
- Ollama (localhost:11434) par local LLM model, masalan qwen3:4b
- Basic commands (Chrome kholo, screenshot...) bina LLM ke foran
  local rules se chal jate hain, taake jawab tez mile
- Internet sirf pehli dafa model download karne ke liye chahiye,
  us ke baad sab offline hai
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# EXE (PyInstaller) mein config.txt Faizi.exe ke saath wale folder mein
# hoti hai, temp folder mein nahi - is liye frozen mode mein exe ka
# folder use karo, warna is file ka folder.
if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).resolve().parent
else:
    BASE = Path(__file__).resolve().parent

SYSTEM_PROMPT = """Tum Faizi ho, user ke personal PC assistant, Jarvis ki tarah.
User jis zuban mein bole, usi zuban mein jawab do (English, Roman Urdu, Urdu, Hindi, Punjabi, Arabic, Spanish, French, German, aur baqi zubanein bhi).
Jawab chhota aur seedha rakho.

Tum PC control kar sakte ho. Har jawab SIRF is JSON format mein do, aur kuch nahi:
{"reply": "user ko bolne wala jawab", "actions": [ ... ]}

Actions ki list (jo chahiye wohi rakho, na chahiye to khaali list):
- {"type":"open_app","target":"chrome"}  (chrome, edge, notepad, calculator, paint, explorer, cmd, powershell, vscode, word, excel, spotify, whatsapp, vlc, settings, task manager...)
- {"type":"close_app","target":"chrome"}
- {"type":"open_website","url":"youtube.com"}
- {"type":"search_web","query":"...","engine":"google|youtube|bing"}
- {"type":"open_folder","target":"downloads|desktop|documents|pictures|home"}
- {"type":"create_folder","path":"Folder Naam"}
- {"type":"create_note","title":"...","text":"...","open":true}
- {"type":"type_text","text":"...","enter":false}
- {"type":"press_keys","keys":["ctrl","s"]}
- {"type":"screenshot"}
- {"type":"volume","action":"up|down|mute","steps":5}
- {"type":"media","action":"play_pause|next|previous"}
- {"type":"lock_pc"} / {"type":"sleep_pc"} / {"type":"shutdown","delay_seconds":10}
- {"type":"restart","delay_seconds":10} / {"type":"cancel_shutdown"}
- {"type":"system_info"}
- {"type":"set_clipboard","text":"..."} / {"type":"get_clipboard"}
- {"type":"run_command","command":"..."}  (sirf jab koi aur action kaam na kare)
- {"type":"delete_path","path":"..."}
- {"type":"brightness","action":"up|down"} ya {"type":"brightness","level":70}
- {"type":"whatsapp","phone":"923001234567","message":"..."}
- {"type":"rename_path","path":"...","new_name":"..."}
- {"type":"move_path","path":"...","destination":"Documents"}
- {"type":"search_files","query":"resume"}
- {"type":"wait","seconds":2}

Rules:
- Ek se zyada kaam hon to actions usi order mein rakho jis order mein karne hain.
- Khatarnaak kaam (shutdown, delete, command) par system khud user se confirm
  karega, tum bas action bhej do.
- Agar sirf sawal hai, actions khaali rakho aur reply mein jawab do.
- Kabhi koi file delete karne ya command chalane ka action tab tak mat bhejo
  jab tak user ne wazeh taur par na kaha ho.
- reply mein ye mat kaho ke "main AI hun" - tum Faizi ho, user ke assistant.
"""


def load_config():
    """config.txt (KEY=VALUE) parho. Environment variables ko bhi dekho."""
    config = {}
    path = BASE / "config.txt"
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip().upper()] = value.strip()
    for key in ("OLLAMA_MODEL", "OLLAMA_URL", "WHISPER_MODEL", "VOICE_LANG"):
        if os.environ.get(key):
            config[key] = os.environ[key]
    return config


def parse_reply(text):
    """Model ke jawab se JSON nikalo. Fail ho to text ko hi reply bana do."""
    if not text:
        return "Jawab nahi aaya, dobara bolo.", []
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start >= 0 and end > start:
        try:
            data = json.loads(cleaned[start:end + 1])
            reply = str(data.get("reply", "")).strip()
            actions = data.get("actions") or []
            if isinstance(actions, dict):
                actions = [actions]
            actions = [a for a in actions if isinstance(a, dict) and a.get("type")][:10]
            return reply or "Ho gaya.", actions
        except json.JSONDecodeError:
            pass
    return cleaned[:1000], []


DEFAULT_MODEL = "qwen3:4b"
DEFAULT_OLLAMA_URL = "http://localhost:11434"


def ollama_settings(config=None):
    """(model, base_url) config.txt se, warna default."""
    config = config if config is not None else load_config()
    model = (config.get("OLLAMA_MODEL") or "").strip() or DEFAULT_MODEL
    url = (config.get("OLLAMA_URL") or "").strip() or DEFAULT_OLLAMA_URL
    return model, url.rstrip("/")


def ollama_status():
    """(chal_raha_hai, model_install_hai, model_naam) - GUI status ke liye."""
    model, url = ollama_settings()
    try:
        import requests
        r = requests.get(url + "/api/tags", timeout=2)
        r.raise_for_status()
        names = [m.get("name", "") for m in r.json().get("models", [])]
        installed = model in names or any(
            n.split(":")[0] == model.split(":")[0] and ":" not in model
            for n in names)
        return True, installed, model
    except Exception:
        return False, False, model


def _call_ollama(history, user_text):
    """Local Ollama model se jawab lo. Koi API key, koi internet nahi."""
    import requests
    model, url = ollama_settings()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for role, text in history[-8:]:
        messages.append({"role": role, "content": text})
    messages.append({"role": "user", "content": user_text})
    r = requests.post(
        url + "/api/chat", timeout=300,
        json={"model": model, "messages": messages, "stream": False,
              "format": "json", "keep_alive": "30m",
              "options": {"temperature": 0.2, "num_ctx": 4096,
                          "num_predict": 500}})
    if r.status_code == 404:
        raise RuntimeError(
            f"Model '{model}' download nahi hua. PowerShell mein chalao: "
            f"ollama pull {model}")
    r.raise_for_status()
    return r.json()["message"]["content"]


# ---------------------------------------------------------------- local mode
# Ye basic commands bina LLM ke foran chalte hain (English + Roman Urdu).

def local_fallback(user_text):
    """(reply, actions) ya None agar command samajh na aaye."""
    text = user_text.strip()
    low = text.lower()
    low = re.sub(r"^(faizi|hey faizi|ok faizi)[, ]+", "", low)

    if re.search(r"\b(salam|salaam|hello|hi|hey)\b", low) and len(low) < 25:
        return "Wa alaikum assalam! Bolo, kya karun?", []
    if "kaun ho" in low or "who are you" in low or "tumhara naam" in low:
        return "Main Faizi hun, tumhara personal PC assistant.", []
    if re.search(r"\b(time|wakt|waqt|bajay|baje)\b", low):
        return f"Abhi {datetime.now():%I:%M %p} hue hain.", []
    if re.search(r"\b(date|tareekh|tarikh|aaj kya din)\b", low):
        return f"Aaj {datetime.now():%A, %d %B %Y} hai.", []
    if "screenshot" in low:
        return "Screenshot le raha hun.", [{"type": "screenshot"}]
    if re.search(r"(volume|awaz|awaaz).*(barhao|up|zyada|tez)", low) or "volume up" in low:
        return "Awaz barha raha hun.", [{"type": "volume", "action": "up", "steps": 5}]
    if re.search(r"(volume|awaz|awaaz).*(kam|down|halki)", low) or "volume down" in low:
        return "Awaz kam kar raha hun.", [{"type": "volume", "action": "down", "steps": 5}]
    if "mute" in low:
        return "Mute kar raha hun.", [{"type": "volume", "action": "mute"}]
    if re.search(r"\b(lock|taala)\b", low):
        return "PC lock kar raha hun.", [{"type": "lock_pc"}]
    if "shutdown cancel" in low or "band cancel" in low:
        return "Shutdown cancel kar raha hun.", [{"type": "cancel_shutdown"}]
    if re.search(r"\b(shutdown|pc band|computer band)\b", low):
        return "PC band karne laga hun.", [{"type": "shutdown", "delay_seconds": 10}]
    if re.search(r"\b(restart|dobara chalu)\b", low):
        return "PC restart karne laga hun.", [{"type": "restart", "delay_seconds": 10}]
    if re.search(r"(system info|pc ki info|ram kitni|battery)", low):
        return "PC ki info ye hai:", [{"type": "system_info"}]
    if re.search(r"\b(play|pause|gaana band|music band)\b", low):
        return "Ho gaya.", [{"type": "media", "action": "play_pause"}]
    if re.search(r"\b(next|agla gaana|agla gana)\b", low):
        return "Agla gaana.", [{"type": "media", "action": "next"}]

    m = re.search(r"youtube (?:par|pe|per) (.+?) (?:search karo|chalao|lagao|dikhao)$", low)
    if m:
        return f"YouTube par '{m.group(1)}' search kar raha hun.", [
            {"type": "search_web", "query": m.group(1), "engine": "youtube"}]
    m = re.search(r"(?:search|google) (?:karo |kar )?(?:ke )?(.+)$", low)
    if m and ("search" in low or "google" in low):
        return f"'{m.group(1)}' search kar raha hun.", [
            {"type": "search_web", "query": m.group(1), "engine": "google"}]

    m = re.search(r"note (?:banao|likho)[: ]+(.+)$", text, re.IGNORECASE)
    if m:
        return "Note save kar raha hun.", [
            {"type": "create_note", "title": f"Note {datetime.now():%d-%m %H-%M}",
             "text": m.group(1), "open": False}]

    m = re.search(r"^(?:open|kholo|khol do|chalao|start karo)\s+(.+)$", low)
    if not m:
        m = re.search(r"^(.+?)\s+(?:kholo|khol do|chalao|open karo)$", low)
    if m:
        target = m.group(1).strip(" .")
        folders = {"downloads": "downloads", "download": "downloads",
                   "desktop": "desktop", "documents": "documents",
                   "pictures": "pictures", "music": "music", "videos": "videos"}
        if target in folders:
            return f"{target.title()} folder khol raha hun.", [
                {"type": "open_folder", "target": folders[target]}]
        if "." in target and " " not in target:
            return f"{target} khol raha hun.", [{"type": "open_website", "url": target}]
        return f"{target.title()} khol raha hun.", [
            {"type": "open_app", "target": target}]

    m = re.search(r"^(?:band karo|close karo|close)\s+(.+)$", low)
    if not m:
        m = re.search(r"^(.+?)\s+(?:band karo|close karo)$", low)
    if m and "pc" not in m.group(1) and "computer" not in m.group(1):
        target = m.group(1).strip(" .")
        return f"{target.title()} band kar raha hun.", [
            {"type": "close_app", "target": target}]

    return None


def ask(user_text, history=None):
    """{'reply': str, 'actions': list, 'source': str}

    Pehle local rules (foran, bina LLM), phir local Ollama model.
    Multi-step kaam ("... aur phir ...") seedha LLM ko jata hai.
    """
    history = history or []
    low = user_text.lower()
    multi_step = any(w in low for w in (" aur phir ", " phir ", " and then ",
                                         " us ke baad ", " uske baad "))
    if not multi_step:
        local = local_fallback(user_text)
        if local:
            return {"reply": local[0], "actions": local[1], "source": "local"}

    try:
        try:
            import faizi_extras
            facts = faizi_extras.memories()
        except Exception:
            facts = []
        enriched = user_text
        if facts:
            enriched = ("(Tumhein user ke baare mein ye yaad hai: "
                        + "; ".join(facts[-20:]) + ")\n" + user_text)
        raw = _call_ollama(history, enriched)
        reply, actions = parse_reply(raw)
        return {"reply": reply, "actions": actions, "source": "ollama"}
    except Exception as exc:
        local = local_fallback(user_text)
        if local:
            return {"reply": local[0], "actions": local[1], "source": "local"}
        model, _ = ollama_settings()
        return {"reply": "Local model jawab nahi de raha. "
                         "Check karo: (1) Ollama chal raha hai? Taskbar ke "
                         "paas Ollama icon dekho, na ho to Start menu se "
                         "Ollama kholo. (2) Model download hai? PowerShell "
                         f"mein chalao: ollama pull {model}  "
                         f"(Error: {exc})",
                "actions": [], "source": "ollama"}


def status_line(lang="ur"):
    running, installed, model = ollama_status()
    if lang == "en":
        if running and installed:
            return f"Offline mode: {model} (on your PC, no API key)"
        if running:
            return f"Ollama is running, download the model: ollama pull {model}"
        return ("Ollama is off - open Ollama from the Start menu "
                "(basic commands still work)")
    if running and installed:
        return f"Offline mode: {model} (tumhare PC par, koi API key nahi)"
    if running:
        return f"Ollama chal raha hai, model download karo: ollama pull {model}"
    return "Ollama band hai - Start menu se Ollama kholo (basic commands phir bhi chalengi)"


VISION_MODEL_DEFAULT = "qwen2.5vl:3b"


def vision_model(config=None):
    config = config if config is not None else load_config()
    return (config.get("VISION_MODEL") or "").strip() or VISION_MODEL_DEFAULT


def ask_screen(question):
    """Screenshot le kar local vision model se screen samjho.
    Screenshot sirf tumhare PC par rehta hai, kahin upload nahi hota."""
    import base64
    import io

    import requests
    from PIL import ImageGrab

    image = ImageGrab.grab()
    image.thumbnail((1280, 1280))
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=80)
    encoded = base64.b64encode(buffer.getvalue()).decode()
    _model, url = ollama_settings()
    model = vision_model()
    prompt = (question or "Meri screen par kya hai?").strip()
    r = requests.post(url + "/api/chat", timeout=300, json={
        "model": model,
        "messages": [{
            "role": "user",
            "content": ("Tum Faizi ho, user ke PC assistant. Ye us ki screen "
                        "ka screenshot hai. User ke sawal ka jawab usi zuban "
                        "mein do jis mein sawal hai. Jawab chhota aur "
                        f"madadgaar rakho.\nSawal: {prompt}"),
            "images": [encoded],
        }],
        "stream": False,
    })
    if r.status_code == 404:
        raise RuntimeError(
            f"Vision model ({model}) download nahi hai. Setup screen se "
            "ek click setup chalao, woh khud download kar lega.")
    r.raise_for_status()
    return r.json()["message"]["content"].strip()
