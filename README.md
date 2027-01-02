# Faizi Offline

**A Jarvis-style voice assistant for your Windows PC that runs 100% offline — no API key, no cloud, no subscription.**

Faizi listens (or reads what you type), understands commands in **English and Roman Urdu**, and controls your PC: opens apps and websites, searches YouTube/Google, takes screenshots, adjusts volume, saves notes, and more. The "brain" is a local LLM running on your own machine through [Ollama](https://ollama.com), speech recognition runs locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), and replies can be spoken back with offline text-to-speech.

> **Status: early / testing stage (v0.5.0).** Faizi is a young personal project being opened up for testing and feedback. Expect rough edges, especially around microphone setup and voice recognition on different hardware. Bug reports are very welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

![Faizi Offline](docs/social-preview.png)

<p align="center">
  <img src="docs/faiznova-logo.jpg" width="90" alt="Faiznova Technologies logo">
</p>

<p align="center"><strong>Built by <a href="https://faiznova.pages.dev">Faiznova Technologies</a></strong> — we build websites, apps &amp; AI projects.<br>
Faizi is an AI project of Faiznova Technologies.</p>

![Faizi chat GUI](docs/gui-chat.png)

![Faizi one-click setup screen](docs/gui-setup.png)

![Customize the anime character](docs/gui-character.png)

## Why offline?

- **No API key, ever.** Nothing to sign up for, nothing to pay for.
- **Private by design.** Your voice and commands are processed on your PC. The only internet use is the one-time download of the AI models during setup — and, of course, when you ask Faizi to open a website or search the web.
- **Works without internet** once the models are downloaded. Basic commands work even without the LLM (see below).

## Features

- **Jarvis-style HUD interface with proper Japanese anime characters** — a dark orange HUD (live CPU/RAM/time telemetry) with 5 detailed anime characters to choose from (2 male, 3 female: Faizi, Sakura, Cyber, Neko, Yuki). Click one on the Character screen and Faizi becomes that character; your choice is saved.
- **Study/Focus mode** — start a 25-minute focus session and Faizi watches the active window (locally, only during focus mode). Open YouTube, Instagram, a game, or another distraction and Faizi warns you out loud, escalating each time; in strict mode it closes the distraction window after three warnings.
- **Screen vision** — press the Screen button or ask "screen par kya hai, dekho" and Faizi looks at your screen with a local vision model (`qwen2.5vl:3b`, downloaded during setup) and answers about what it sees — errors, assignments, anything. The screenshot never leaves your PC.
- **Camera vision** — press the Camera button or say "camera se dekho" and Faizi looks through your webcam with the local vision model (photo is never saved or uploaded).
- **Permanent memory** — say "yaad rakho mera naam ..." and Faizi remembers it across restarts; ask "kya yaad hai" anytime.
- **Reminders** — "10 minute baad remind karo paani peena hai" and Faizi speaks the reminder when due.
- **Website generation** — "ek restaurant ki website banao" and Faizi generates a complete website locally and opens it in your browser.
- **News headlines** — "aaj ki khabrein sunao" for BBC Urdu/English headlines (internet only for this command).
- **WhatsApp, brightness, file tools** — open a WhatsApp chat with the message pre-written (you press Send), control laptop brightness, and rename/move/search files, all behind the confirmation gate.
- **18 languages, English first** — switch the whole interface from the sidebar: English, Roman Urdu, Urdu, Hindi, Punjabi, Arabic, Bengali, Indonesian, Spanish, French, German, Portuguese, Russian, Turkish, Chinese, Japanese, Korean, Italian. Faizi also replies in the language you speak or type, and the voice-recognition language follows your selection.
- **One-click setup inside the GUI** — the Setup screen checks Python, packages, Ollama, the AI model, voice model, and microphone, then downloads and installs everything itself with a progress bar. No separate setup scripts to run.
- **English + Roman Urdu commands** — e.g. `open notepad`, `Chrome kholo`, `awaz barhao` (volume up), `screenshot lo`.
- **Fast local rules** — common commands (open/close apps and folders, volume, media keys, screenshot, lock, shutdown/restart, time/date, notes, web/YouTube search) run instantly without waiting for the LLM.
- **Local LLM for everything else** — questions and multi-step requests ("…aur phir…" / "…and then…") go to your Ollama model, which replies and can chain several PC actions in order.
- **PC control actions** — open/close apps, open websites and folders, web search, create folders and notes, type text, press keys, screenshot, volume/media control, lock/sleep/shutdown/restart, system info, clipboard read/write.
- **Safety confirm gate** — shutdown, restart, sleep, closing apps, typing, key presses, locking, deleting (to Recycle Bin), and running shell commands always ask for your confirmation first. A small set of destructive commands (format, recursive delete, registry deletion, …) is blocked outright, even with confirmation.
- **Optional EXE build** — PyInstaller recipes are included (`build_exe.bat`) to package Faizi as `Faizi.exe`. Ollama and the model stay outside the EXE and are installed separately.

## Requirements

| Component | Requirement |
|---|---|
| OS | Windows 10/11 (PC-control actions are Windows-specific) |
| Python | 3.11 or newer, with "Add python.exe to PATH" ticked during install |
| Ollama | Installed from [ollama.com/download](https://ollama.com/download) |
| Microphone | Only for voice input; typing works without one. Mic/speaker not working in Windows at all? See [docs/audio-troubleshooting.md](docs/audio-troubleshooting.md) |
| Disk | ~2–5 GB for the LLM model, ~150 MB for the Whisper `base` model |

### Which model for your RAM?

| Your RAM | Model | Download | Notes |
|---|---|---|---|
| 8 GB | `llama3.2:3b` | ~2.0 GB | Fastest |
| 16 GB | `qwen3:4b` | ~2.5 GB | Recommended; better Roman Urdu |
| 16 GB + GPU | `qwen3:8b` | ~5.2 GB | Smartest, slowest on CPU |

## Install

1. Install **Python 3.11+** from [python.org](https://www.python.org/downloads/) — tick **"Add python.exe to PATH"**. (This is the only manual install; everything else is automatic.)
2. Download/clone this repository and double-click **`run.bat`** — the Faizi GUI opens.
3. Open the **Setup** screen in the sidebar and click **"Sab setup karo (ek click)"**. Faizi itself installs the Python packages, downloads and installs Ollama (official installer, after your confirmation), downloads the AI model that fits your RAM, prepares the Whisper voice model, and writes `config.txt` — all with a progress bar and log. Internet is needed for this first setup only.
4. Go back to **Chat** and start talking or typing.

Prefer the terminal? `setup.bat` still works as an alternative, and `check.bat` verifies Python, packages, Ollama, models, and config.

## Usage examples

| You say / type | Faizi does |
|---|---|
| `open chrome` / `Chrome kholo` | Opens Chrome |
| `downloads kholo` | Opens your Downloads folder |
| `youtube par atif aslam search karo` | Searches YouTube |
| `screenshot lo` | Saves a screenshot to `Pictures/Faizi Screenshots` |
| `awaz barhao` / `volume down` / `mute` | Adjusts volume |
| `note banao: kal bazaar jana hai` | Saves a note to `Desktop/Faizi Notes` |
| `time kya hua hai` | Tells the time |
| `PC band karo` | Asks for confirmation, then shuts down |
| `mujhe ek study plan banao aur note save karo` | LLM writes the plan and saves it as a note |

## Configuration

`setup.bat` copies `config.example.txt` to `config.txt`. Edit `config.txt` to change:

- `OLLAMA_MODEL` — local LLM model (pull it first: `ollama pull <model>`)
- `OLLAMA_URL` — Ollama address (default `http://localhost:11434`; if you point this at another machine, your commands go to that machine)
- `WHISPER_MODEL` — `tiny` (fastest), `base` (recommended), or `small` (most accurate, slower)
- `VOICE_LANG` — `en`, `ur`, or `auto`

`config.txt` is git-ignored and never committed.

## Safety & privacy

- Dangerous actions always show a confirmation dialog describing exactly what will happen. If you click **No**, nothing runs.
- Shell commands are shown in full before running, and known-destructive patterns are blocked even after confirmation.
- Deleting sends files to the **Recycle Bin** (never permanent delete), and your home folder, drive roots, and top-level system folders cannot be deleted through Faizi.
- Faizi can only open known apps or programs found on your `PATH` — it will not open arbitrary file paths.
- No telemetry, no accounts, no cloud calls in the assistant itself. Voice audio is transcribed locally and the temporary WAV file is deleted right after.

Still, Faizi can control your PC — treat it like any automation tool: read confirmation dialogs before clicking Yes, and don't run builds from sources you don't trust.

## Development

```bat
python -m unittest discover -s tests -v
```

The test suite covers command parsing, the English/Roman Urdu local rules, and the safety gates. Windows-only actions (volume keys, lock, clipboard, …) are not exercised by the automated tests and need manual testing on Windows.

Project layout:

```
main.py               GUI (tkinter), mic/wake-word loop, text-to-speech
brain.py              Local rules + Ollama LLM client, reply parsing
pc_control.py         PC actions and the confirmation safety gate
config.example.txt    Settings template (copied to config.txt by setup)
setup.bat             One-click setup (packages + model download)
run.bat               Start Faizi
check.bat             Diagnose Python / packages / Ollama / config
build_exe.bat         Optional PyInstaller EXE build
tests/                Unit tests (unittest, no extra dependencies)
```

## Roadmap

- [ ] First public release after Windows hardware testing (microphones especially)
- [ ] Better Roman Urdu voice recognition tuning
- [ ] Screenshots and a short demo video in this README
- [ ] More local-rule commands so fewer requests need the LLM
- [ ] Signed EXE releases

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Muhammad Faizan.


---

## About Faiznova Technologies

**Faizi Offline is proudly built by [Faiznova Technologies](https://faiznova.pages.dev)**,
a software house building premium websites, mobile apps and AI projects
for clinics, salons, restaurants and businesses worldwide.

- 🌐 Website: https://faiznova.pages.dev
- ▶️ YouTube: https://www.youtube.com/@FaiznovaTechnologies
- 💬 Reddit: https://www.reddit.com/user/FaiznovaTechnologies/
- 🚀 Product Hunt: https://www.producthunt.com/@faiznovatechnologies
