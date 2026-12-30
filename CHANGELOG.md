# Changelog

All notable changes to Faizi Offline are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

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

## [0.1.0] - Unreleased (early testing)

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
