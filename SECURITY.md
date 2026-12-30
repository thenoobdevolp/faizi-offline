# Security Policy

Faizi Offline controls the user's PC (apps, files, shell commands), so
security reports are taken seriously even though this is a small,
early-stage project.

## Supported versions

Only the latest code on the main branch is supported. There are no
released versions yet (v0.1.0 is unreleased).

## Reporting a vulnerability

Please **do not** open a public issue for security problems — for example,
a way to make Faizi run a dangerous action without the confirmation dialog,
bypass the blocked-command list, or delete protected folders.

Instead, contact the maintainer privately through GitHub (for example via
the repository's private vulnerability reporting, if enabled, or a direct
message to the maintainer's GitHub account) with:

- What you found and how to reproduce it
- The exact command/action involved
- Your Windows/Python versions

You'll get an acknowledgement as soon as possible, and a fix or mitigation
will be prioritized over feature work.

## Safety design (for reviewers)

- Dangerous actions (shutdown, restart, sleep, close app, type text, press
  keys, lock, delete, run shell command) require explicit user confirmation
  via `NEEDS_CONFIRM` in `pc_control.py`. With no confirmation handler,
  they refuse to run.
- Known-destructive shell patterns are blocked even after confirmation
  (`BLOCKED_COMMAND_PATTERNS`).
- Deletion goes to the Recycle Bin; home folder, drive roots, and
  top-level system folders are refused.
- `open_app` only launches known apps or programs on `PATH`, never
  arbitrary file paths.
- The LLM's action list is capped, and every action type is allow-listed.
- No API keys, telemetry, or cloud calls. The default Ollama endpoint is
  `http://localhost:11434`; changing `OLLAMA_URL` to a remote machine
  sends commands there — that's the user's explicit choice.
