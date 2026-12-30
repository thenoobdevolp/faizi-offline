# Changelog

All notable changes to Faizi Offline are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.5.0] - 2026-12-30

### Added
- Camera vision (webcam photo understood by the local vision model,
  never saved/uploaded) with a Camera button.
- Permanent memory (`faizi_memory.json`): "yaad rakho ..." facts are
  remembered across restarts and used in replies.
- Reminders with spoken alerts ("10 minute baad remind karo ...").
- Local website generation: describe a site, Faizi writes a complete
  HTML page to `~/FaiziWebsites/` and opens it.
- News headlines from BBC Urdu/English RSS on request.
- New PC actions behind the confirmation gate: WhatsApp chat with
  pre-written message (user presses Send), laptop brightness control,
  file rename/move/search.
- Extras unit tests (27 tests total); `opencv-python-headless` added to
  requirements for the camera.

## [0.4.0] - 2026-12-30

### Added
- Jarvis/MJ-style dark orange HUD interface with live CPU/RAM/time
  telemetry.
- 5 proper Japanese anime characters (2 male, 3 female) in `assets/`,
  selectable on the Character screen and saved to `config.txt`.
- Study/Focus mode (`focus_guard.py`): 25-minute Pomodoro timer, active
  window watching during focus mode only, escalating spoken warnings on
  distractions (YouTube, social media, games, ...), optional strict mode
  that closes the distraction window after three warnings.
- Screen vision: Screen button / "screen par kya hai" sends a screenshot
  to a local Ollama vision model (`qwen2.5vl:3b`) and answers about the
  screen; the vision model downloads during one-click setup.
- Assignment-help and screen quick commands; focus/i18n unit tests
  (24 tests total).

### Changed
- Replaced the drawn chibi character and color customization with the
  anime character selector.

## [0.3.0] - 2026-12-30

### Added
- Unique anime GUI: neon theme with a chibi anime character who blinks,
  bobs, and changes expression with state (ready / thinking / listening).
- Character customization screen: hair color/style (spiky, long, cap, cat
  ears), eye color, skin tone, outfit color, accessory (headset, glasses,
  star), and presets (Neon, Sakura, Cyber, Neko); saved to `config.txt`.
- 18 interface languages with English as the default (`i18n.py`): English,
  Roman Urdu, Urdu, Hindi, Punjabi, Arabic, Bengali, Indonesian, Spanish,
  French, German, Portuguese, Russian, Turkish, Chinese, Japanese, Korean,
  Italian. Voice-recognition language follows the selection, and the model
  is instructed to reply in the user's language.

## [0.2.0] - 2026-12-30

### Added
- Full graphical interface: sidebar navigation, chat bubbles, quick-command
  buttons, settings toggles, status indicator, and a custom confirmation
  dialog.
- One-click setup inside the GUI (`setup_manager.py`): live checklist for
  Python, packages, Ollama, AI model, voice model, and microphone; installs
  packages, downloads/installs Ollama (official installer, after
  confirmation), pulls the RAM-appropriate model with progress, prepares the
  Whisper voice model, and writes `config.txt` — no separate setup scripts.
- GUI screenshots in the README (`docs/gui-chat.png`, `docs/gui-setup.png`)
  and an audio troubleshooting guide (`docs/audio-troubleshooting.md`).
- Setup-manager unit tests (22 tests total).

## [0.1.0] - 2026-12-30

### Added
- Repository prepared for open-source release: English README, MIT license,
  contributing/security docs, issue templates, and CI test workflow.
- Unit test suite (`tests/test_faizi.py`, 18 tests) covering reply parsing,
  English/Roman Urdu local rules, and safety gates.

### Changed
- System prompt and UI greetings generalized (no personal details).
- Confirmation gate now also covers typing text, pressing keys, and
  locking the PC.
- `open_app` refuses arbitrary file paths; only known apps or programs on
  `PATH` can be launched.
- `delete_path` refuses the home folder, drive roots, and top-level
  system folders even after confirmation.
- Notes are never overwritten; a numbered copy is created instead.
- The LLM action list is capped at 10 actions per reply.
- GUI worker thread always releases the busy state, even on errors.

First packaged version of Faizi Offline:

- Offline Jarvis-style assistant for Windows: tkinter GUI, type or talk.
- Local LLM brain via Ollama (`qwen3:4b` default, `llama3.2:3b` for 8 GB RAM).
- Offline speech recognition with faster-whisper; spoken replies with pyttsx3.
- Optional wake word ("Faizi, …").
- Fast local rules for common English/Roman Urdu commands (no LLM wait).
- PC control: apps, websites, folders, search, notes, typing, keys,
  screenshot, volume/media, lock/sleep/shutdown/restart, system info,
  clipboard.
- Confirmation gate for dangerous actions; destructive shell commands
  blocked outright; deletes go to the Recycle Bin.
- `setup.bat` / `run.bat` / `check.bat` one-click setup and diagnostics.
- Optional PyInstaller EXE build (`build_exe.bat`, folder and one-file modes).

Known limitations: not yet tested across varied Windows hardware and
microphones; voice recognition quality depends on mic and model size.
