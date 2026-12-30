"""Faizi tests. Run: python -m unittest discover -s tests -v

These tests cover the platform-independent logic (command parsing,
local rules, safety gates). Windows-only actions (volume keys, lock,
shutdown, clipboard, ...) are not exercised here.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import brain
import pc_control


class TestParseReply(unittest.TestCase):
    def test_json(self):
        reply, actions = brain.parse_reply(
            '{"reply":"Chrome khol diya",'
            '"actions":[{"type":"open_app","target":"chrome"}]}')
        self.assertEqual(reply, "Chrome khol diya")
        self.assertEqual(actions[0]["target"], "chrome")

    def test_code_fence(self):
        reply, actions = brain.parse_reply('```json\n{"reply":"ok","actions":[]}\n```')
        self.assertEqual((reply, actions), ("ok", []))

    def test_plain_text_fallback(self):
        reply, actions = brain.parse_reply("sirf text jawab")
        self.assertEqual((reply, actions), ("sirf text jawab", []))

    def test_action_list_capped(self):
        many = ",".join('{"type":"wait","seconds":0}' for _ in range(25))
        _reply, actions = brain.parse_reply(
            '{"reply":"ok","actions":[' + many + "]}")
        self.assertLessEqual(len(actions), 10)


class TestLocalFallback(unittest.TestCase):
    def test_commands(self):
        cases = [
            ("Chrome kholo", "open_app"),
            ("open notepad", "open_app"),
            ("downloads kholo", "open_folder"),
            ("youtube par atif aslam search karo", "search_web"),
            ("screenshot lo", "screenshot"),
            ("awaz barhao", "volume"),
            ("PC band karo", "shutdown"),
            ("chrome band karo", "close_app"),
            ("note banao: kal bazaar jana hai", "create_note"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                result = brain.local_fallback(text)
                self.assertIsNotNone(result)
                self.assertEqual(result[1][0]["type"], expected)

    def test_time_and_unknown(self):
        self.assertIsNotNone(brain.local_fallback("time kya hua hai"))
        self.assertIsNone(brain.local_fallback("quantum physics samjhao"))

    def test_ask_local_first(self):
        result = brain.ask("Chrome kholo")
        self.assertEqual(result["source"], "local")
        self.assertEqual(result["actions"][0]["type"], "open_app")


class TestSafetyGates(unittest.TestCase):
    def test_shutdown_needs_confirm(self):
        res = pc_control.execute({"type": "shutdown"}, confirm_fn=lambda d: False)
        self.assertFalse(res.ok)

    def test_no_confirm_fn_means_no_dangerous_action(self):
        res = pc_control.execute({"type": "shutdown"})
        self.assertFalse(res.ok)

    def test_type_text_and_lock_need_confirm(self):
        for action in ({"type": "type_text", "text": "hello"},
                       {"type": "press_keys", "keys": ["ctrl", "s"]},
                       {"type": "lock_pc"}):
            with self.subTest(action=action["type"]):
                res = pc_control.execute(action, confirm_fn=lambda d: False)
                self.assertFalse(res.ok)

    def test_blocked_command_even_with_confirm(self):
        res = pc_control.execute(
            {"type": "run_command", "command": "format C:"},
            confirm_fn=lambda d: True)
        self.assertFalse(res.ok)

    def test_safe_command_runs_after_confirm(self):
        res = pc_control.execute(
            {"type": "run_command", "command": "echo faizi-test"},
            confirm_fn=lambda d: True)
        self.assertTrue(res.ok)
        self.assertIn("faizi-test", res.message)

    def test_unknown_action_rejected(self):
        self.assertFalse(pc_control.execute({"type": "koi_ajeeb_action"}).ok)

    def test_open_app_rejects_arbitrary_paths(self):
        for target in (r"C:\Windows\System32\cmd.exe", "../../etc/passwd",
                       "https://example.com"):
            with self.subTest(target=target):
                res = pc_control.execute({"type": "open_app", "target": target})
                self.assertFalse(res.ok)

    def test_delete_home_folder_blocked(self):
        res = pc_control.execute(
            {"type": "delete_path", "path": str(Path.home())},
            confirm_fn=lambda d: True)
        self.assertFalse(res.ok)


class TestOllamaSettings(unittest.TestCase):
    def test_model_config(self):
        model, url = brain.ollama_settings({"OLLAMA_MODEL": "llama3.2:3b"})
        self.assertEqual(model, "llama3.2:3b")
        self.assertIn("11434", url)

    def test_default_model(self):
        model, _url = brain.ollama_settings({})
        self.assertEqual(model, brain.DEFAULT_MODEL)


class TestSystemInfo(unittest.TestCase):
    def test_system_info(self):
        res = pc_control.execute({"type": "system_info"})
        self.assertTrue(res.ok)
        self.assertIn("System", res.message)


if __name__ == "__main__":
    unittest.main()


class TestSetupManager(unittest.TestCase):
    def test_recommended_model_by_ram(self):
        import setup_manager
        self.assertEqual(setup_manager.recommended_model(8), "llama3.2:3b")
        self.assertEqual(setup_manager.recommended_model(16), "qwen3:4b")

    def test_parse_pull_line(self):
        import setup_manager
        status, pct = setup_manager.parse_pull_line(
            '{"status":"downloading","total":200,"completed":50}')
        self.assertEqual((status, pct), ("downloading", 25))
        self.assertEqual(setup_manager.parse_pull_line("not json"),
                         (None, None))

    def test_write_config_keeps_other_settings(self):
        import tempfile
        from pathlib import Path
        import setup_manager
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "config.txt").write_text(
                "OLLAMA_MODEL=old\nVOICE_LANG=ur\n", encoding="utf-8")
            setup_manager.write_config("qwen3:4b", base=tmp)
            text = Path(tmp, "config.txt").read_text(encoding="utf-8")
            self.assertIn("OLLAMA_MODEL=qwen3:4b", text)
            self.assertIn("VOICE_LANG=ur", text)

    def test_check_all_shape(self):
        import setup_manager
        checks = setup_manager.check_all()
        keys = [c["key"] for c in checks]
        self.assertEqual(keys, ["python", "core", "voice",
                                "ollama", "model", "mic"])
        for check in checks:
            self.assertIn("ok", check)
            self.assertIn("detail", check)


class TestFocusGuard(unittest.TestCase):
    def test_classify(self):
        import focus_guard
        self.assertEqual(
            focus_guard.classify_window("Funny video - YouTube - Chrome"),
            "distraction")
        self.assertEqual(
            focus_guard.classify_window("notes.pdf - Adobe Acrobat"),
            "study")
        self.assertEqual(focus_guard.classify_window("Untitled"), "unknown")


class TestI18n(unittest.TestCase):
    def test_english_default_and_fallback(self):
        import i18n
        self.assertEqual(i18n.get("en", "ready"), "Ready")
        self.assertEqual(i18n.get("ur-roman", "ready"), "Ready")
        self.assertTrue(i18n.get("ja", "setup_desc"))  # English fallback
        self.assertEqual(len(i18n.LANGUAGES), 18)


class TestExtras(unittest.TestCase):
    def test_memory_and_reminders(self):
        import tempfile
        from pathlib import Path
        import faizi_extras
        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "mem.json"
            faizi_extras.remember("mera naam Faizan hai", path=mem)
            faizi_extras.remember("mera naam Faizan hai", path=mem)
            self.assertEqual(faizi_extras.memories(path=mem),
                             ["mera naam Faizan hai"])
            rem = Path(tmp) / "rem.json"
            faizi_extras.add_reminder(60, "paani peena", path=rem, now=1000)
            self.assertEqual(faizi_extras.due_reminders(path=rem, now=1050),
                             [])
            due = faizi_extras.due_reminders(path=rem, now=1061)
            self.assertEqual(due[0]["message"], "paani peena")

    def test_parse_reminder(self):
        import faizi_extras
        seconds, message = faizi_extras.parse_reminder(
            "10 minute baad remind karo paani peena hai")
        self.assertEqual(seconds, 600)
        self.assertIn("paani", message)

    def test_new_actions_need_confirm(self):
        import pc_control
        for action in ({"type": "whatsapp", "phone": "923001234567",
                        "message": "hi"},
                       {"type": "rename_path", "path": "a.txt",
                        "new_name": "b.txt"},
                       {"type": "move_path", "path": "a.txt",
                        "destination": "Documents"}):
            result = pc_control.execute(action, confirm_fn=lambda d: False)
            self.assertFalse(result.ok)
