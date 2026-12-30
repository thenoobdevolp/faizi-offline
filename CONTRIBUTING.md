# Contributing to Faizi Offline

Thanks for your interest! Faizi is an early-stage project, so the most
valuable contributions right now are **testing on real Windows hardware**
(especially microphones) and clear bug reports.

## Reporting bugs

Use the bug report template and include:

- Windows version, Python version, RAM, and which Ollama model you use
- Output of `check.bat`
- The exact command you typed/said, what you expected, and what happened
- For voice issues: your microphone model and `VOICE_LANG` / `WHISPER_MODEL` settings

Please **never** paste API keys, passwords, or personal file paths into an
issue. Faizi needs no API key, so if something asks you for one, that's a bug
worth reporting by itself.

## Suggesting features

Open a feature request describing the command you'd like Faizi to understand
(English and/or Roman Urdu phrasing helps a lot) and what it should do.

## Code contributions

1. Fork the repo and create a branch.
2. Keep changes focused; match the existing style. Comments may be in English
   or Roman Urdu — both are welcome, clarity matters more.
3. Safety first: any new action that can harm the user's PC or data **must**
   go through the confirmation gate in `pc_control.py` (`NEEDS_CONFIRM`),
   and destructive shell patterns belong in `BLOCKED_COMMAND_PATTERNS`.
4. Add or update tests in `tests/test_faizi.py` for parsing/rule/safety logic.
5. Run the tests before opening a pull request:

   ```bat
   python -m unittest discover -s tests -v
   ```

6. Note in your PR what you tested on Windows manually, since automated
   tests can't cover Windows-only actions (volume keys, lock, clipboard…).

## Ground rules

- No telemetry, accounts, or cloud calls in the assistant itself — offline
  and private is the whole point.
- No fake metrics or spammy promotion, please. Real users and honest
  feedback only.
