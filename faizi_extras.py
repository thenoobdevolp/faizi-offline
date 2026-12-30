"""Faizi ke extra features (MYRA-style, lekin 100% offline-first):
permanent memory, reminders, news headlines, website generation,
camera vision. Sab data tumhare PC par rehta hai.
"""
import json
import re
import time
from pathlib import Path

import brain

MEMORY_FILE = brain.BASE / "faizi_memory.json"
REMINDERS_FILE = brain.BASE / "faizi_reminders.json"


# ------------------------------------------------------------ memory
def _load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                          encoding="utf-8")


def remember(fact, path=None):
    facts = _load(path or MEMORY_FILE, [])
    fact = fact.strip()
    if fact and fact not in facts:
        facts.append(fact)
        _save(path or MEMORY_FILE, facts[-100:])
    return facts


def memories(path=None):
    return _load(path or MEMORY_FILE, [])


def forget_all(path=None):
    _save(path or MEMORY_FILE, [])


# ------------------------------------------------------------ reminders
def parse_reminder(text):
    """'10 minute baad paani pilana' -> (seconds, message) ya None."""
    low = text.lower()
    match = re.search(r"(\d+)\s*(minute|min|second|sec|ghanta|hour|hr)", low)
    if not match:
        return None
    amount = int(match.group(1))
    unit = match.group(2)
    seconds = amount * (3600 if unit in ("ghanta", "hour", "hr")
                        else 60 if unit in ("minute", "min") else 1)
    message = re.sub(r".*?(remind(?:er)?|yaad dilana|yaad dila do)\s*",
                     "", text, flags=re.I).strip(" :,-")
    message = re.sub(r"^\d+\s*(minute|min|second|sec|ghanta|hour|hr)"
                     r"\s*(baad|mein|later)?\s*", "", message,
                     flags=re.I).strip(" :,-")
    return seconds, message or "Reminder!"


def add_reminder(seconds, message, path=None, now=None):
    items = _load(path or REMINDERS_FILE, [])
    items.append({"at": (now or time.time()) + seconds, "message": message})
    _save(path or REMINDERS_FILE, items)
    return items


def due_reminders(path=None, now=None):
    now = now or time.time()
    items = _load(path or REMINDERS_FILE, [])
    due = [i for i in items if i.get("at", 0) <= now]
    if due:
        _save(path or REMINDERS_FILE,
              [i for i in items if i.get("at", 0) > now])
    return due


# ------------------------------------------------------------ news
def news_headlines(limit=5, lang="en"):
    """BBC RSS se taza headlines (internet sirf is command par)."""
    import urllib.request
    import xml.etree.ElementTree as ET
    url = ("https://feeds.bbci.co.uk/urdu/rss.xml" if lang == "ur"
           else "https://feeds.bbci.co.uk/news/world/rss.xml")
    request = urllib.request.Request(url, headers={"User-Agent": "Faizi"})
    with urllib.request.urlopen(request, timeout=15) as response:
        root = ET.fromstring(response.read())
    titles = []
    for item in root.iter("item"):
        title = item.findtext("title", "").strip()
        if title:
            titles.append(title)
        if len(titles) >= limit:
            break
    return titles


# ------------------------------------------------------------ website
def generate_website(description, name=None):
    """Local model se ek khoobsurat single-page website banao aur save karo.
    Returns index.html ka Path."""
    import requests
    model, url = brain.ollama_settings()
    r = requests.post(url + "/api/chat", timeout=600, json={
        "model": model,
        "messages": [{
            "role": "user",
            "content": ("Create ONE complete, modern, beautiful single-file "
                        "HTML website (inline CSS, no external files) for: "
                        f"{description}. Proper English content, premium "
                        "design, responsive. Reply with ONLY the HTML code, "
                        "starting with <!DOCTYPE html>."),
        }],
        "stream": False,
    })
    r.raise_for_status()
    html = r.json()["message"]["content"]
    start = html.lower().find("<!doctype html")
    if start > 0:
        html = html[start:]
    html = re.sub(r"```(?:html)?\s*$", "", html.strip())
    if "<html" not in html.lower():
        raise RuntimeError("Model ne sahi HTML nahi diya, dobara try karo.")
    slug = re.sub(r"[^a-z0-9]+", "-",
                  (name or description).lower()).strip("-")[:40] or "website"
    folder = Path.home() / "FaiziWebsites" / slug
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "index.html"
    path.write_text(html, encoding="utf-8")
    return path


# ------------------------------------------------------------ camera
def ask_camera(question):
    """Camera se ek photo lo aur local vision model se samjho.
    Photo PC se bahar nahi jati, save bhi nahi hoti."""
    import base64

    import cv2
    import requests

    camera = cv2.VideoCapture(0)
    try:
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError("Camera se photo nahi mili. Camera laga "
                               "hai aur kisi aur app mein to nahi khula?")
        ok, encoded_image = cv2.imencode(
            ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ok:
            raise RuntimeError("Camera photo process nahi hui.")
    finally:
        camera.release()
    encoded = base64.b64encode(encoded_image.tobytes()).decode()
    _model, url = brain.ollama_settings()
    model = brain.vision_model()
    r = requests.post(url + "/api/chat", timeout=300, json={
        "model": model,
        "messages": [{
            "role": "user",
            "content": ("Tum Faizi ho. Ye user ke camera ki photo hai. "
                        "Sawal ka jawab usi zuban mein do jis mein sawal "
                        f"hai, chhota aur madadgaar.\nSawal: {question}"),
            "images": [encoded],
        }],
        "stream": False,
    })
    if r.status_code == 404:
        raise RuntimeError(f"Vision model ({model}) download nahi hai. "
                           "Setup screen se ek click setup chalao.")
    r.raise_for_status()
    return r.json()["message"]["content"].strip()
