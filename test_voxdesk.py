"""Run with python -m unittest -v. No microphone, installed apps or network needed."""
import json
import re
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import commands
import desktop
from assistant import Assistant
from commands import Invalid, Step, parse
from voice_assistant import LocalApp


class Commands(unittest.TestCase):
    def test_catalog(self):
        for text in commands.catalog():
            if not text.startswith("Run "):
                with self.subTest(text=text):
                    self.assertTrue(parse(text))

    def test_whole_phrase(self):
        self.assertEqual(parse("Hide windows!"), [Step("desktop")])
        self.assertEqual(parse("Hey VoxDesk, please open note pad."), [Step("notepad")])
        for text in ("this", "do not open Notepad", "open Chrome & calc", "never open VS Code"):
            with self.subTest(text=text), self.assertRaises(Invalid):
                parse(text)

    def test_typo_is_never_execution(self):
        with self.assertRaises(Invalid) as caught:
            parse("opn notepad")
        self.assertEqual(caught.exception.suggestion["text"], "Open Notepad")
        with self.assertRaises(Invalid) as caught:
            parse("xyzzy quux")
        self.assertIsNone(caught.exception.suggestion)

    def test_voice_duration(self):
        cases = {"Start a 25-minute timer": 25, "set a timer for ten minutes": 10,
                 "Focus for twenty-five minutes.": 25, "start a timer for an hour": 60}
        for phrase, minutes in cases.items():
            self.assertEqual(parse(phrase), [Step("timer", minutes)])

    def test_reject_bad_durations(self):
        for value in ("181", "0", "twenty ten", "-5", "1.5"):
            with self.subTest(value=value), self.assertRaises(Invalid):
                parse(f"Focus for {value} minutes")

    def test_boundaries(self):
        for value in ("", [], 10, "a"*501, " then ".join(["hi"]*7), "pause timer then reset timer"):
            with self.subTest(value=value), self.assertRaises(Invalid):
                parse(value)

    def test_note_payload(self):
        self.assertEqual(parse("Note: deploy then open Chrome!"), [Step("note", "deploy then open Chrome!")])
        self.assertEqual(parse("Hello and then remember that A then B"),
                         [Step("greet"), Step("note", "A then B")])


class Engine(unittest.TestCase):
    def setUp(self):
        self.now = 10_000
        self.app = Assistant(":memory:", clock=lambda: self.now)
        self.addCleanup(self.app.db.close)

    def cmd(self, text):
        return self.app.request(dict(op="command", text=text))

    def test_compound_preview_once(self):
        result = self.cmd("Hello then focus for 15 minutes")
        self.assertEqual(result["state"]["timer"]["state"], "idle")
        request = dict(op="confirm", ticket=result["ticket"])
        self.assertEqual(self.app.request(request)["state"]["timer"]["seconds"], 900)
        self.assertIn("error", self.app.request(request))

    def test_discard(self):
        token = self.cmd("run Study session")["ticket"]
        self.app.request(dict(op="discard", ticket=token))
        self.assertIn("error", self.app.request(dict(op="confirm", ticket=token)))

    def test_expiry(self):
        with patch("assistant.time.monotonic", return_value=1):
            token = self.cmd("run Study session")["ticket"]
        with patch("assistant.time.monotonic", return_value=122):
            self.assertIn("error", self.app.request(dict(op="confirm", ticket=token)))

    @patch("desktop.launch")
    @patch("desktop.reason", return_value="")
    def test_single_desktop_needs_confirmation(self, reason, launch):
        launch.return_value = "Launched."
        r = self.cmd("open Notepad")
        launch.assert_not_called()
        self.app.request(dict(op="confirm", ticket=r["ticket"], steps=["chrome"]))
        launch.assert_called_once_with("notepad")

    @patch("desktop.launch")
    def test_invalid_second_step_prevents_first(self, launch):
        self.assertIn("error", self.cmd("Open browser then format everything"))
        launch.assert_not_called()
        self.assertEqual(self.app.state()["activity"], [])

    @patch("desktop.reason", return_value="Missing app.")
    def test_preflight_blocks_unavailable_routine(self, reason):
        t = self.cmd("Focus for 25 minutes then open Notepad")["ticket"]
        result = self.app.request(dict(op="confirm", ticket=t))
        self.assertIn("error", result)
        self.assertEqual(result["state"]["timer"]["state"], "idle")

    def test_timer_pause_resume_and_expire(self):
        self.cmd("focus for 1 minute")
        self.now += 20
        self.assertEqual(self.cmd("pause timer")["state"]["timer"]["remaining"], 40)
        self.now += 300
        self.cmd("resume timer")
        self.now += 40
        self.assertEqual(self.app.state()["timer"]["state"], "done")
        self.assertIn("error", self.cmd("pause timer"))
        self.assertEqual(self.cmd("reset timer")["state"]["timer"]["state"], "idle")

    def test_replacing_timer_requires_confirm(self):
        self.cmd("focus for 5 minutes")
        result = self.cmd("focus for 15 minutes")
        self.assertIn("ticket", result)
        self.assertEqual(result["state"]["timer"]["seconds"], 300)

    def test_storage_and_privacy(self):
        r = self.cmd("Note: confidential memo")
        self.assertNotIn("confidential", str(r["state"]["activity"]))
        self.assertEqual(r["state"]["notes"][0]["body"], "confidential memo")
        self.app.request({"op": "clear"})
        self.assertEqual(len(self.app.state()["notes"]), 1)
        self.app.request({"op": "delete-note", "id": 1})
        self.assertEqual(len(self.app.state()["notes"]), 0)

    def test_custom_routine(self):
        request = dict(op="save-routine", name="Morning", body="tell me the time then focus for 5 minutes")
        self.assertNotIn("error", self.app.request(request))
        self.assertIn("error", self.app.request(request))
        self.assertEqual(len(self.cmd("run morning.")["preview"]), 2)
        self.app.request(dict(op="delete-routine", id=3))
        self.assertIn("error", self.cmd("run morning"))

    def test_persistent_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "demo.db"
            app = Assistant(db)
            app.request({"op": "prefs", "key": "theme", "value": "light"})
            app.request({"op": "save-note", "body": "Keep me"})
            app.request({"op": "delete-routine", "id": 1})
            app.db.close()
            again = Assistant(db)
            try:
                self.assertEqual(again.state()["prefs"]["theme"], "light")
                self.assertEqual(again.state()["notes"][0]["body"], "Keep me")
                self.assertEqual(len(again.state()["routines"]), 1)
            finally:
                again.db.close()

    def test_recent_activity_limit(self):
        for _ in range(55):
            self.cmd("hello")
        self.assertEqual(len(self.app.state()["activity"]), 50)

    def test_bad_prefs(self):
        self.assertIn("error", self.app.request({"op": "prefs", "key": "speak", "value": 1}))

    def test_fixed_shortcuts(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(desktop, "ROOT", Path(tmp)):
            file = Path(tmp) / "My Project.py"
            file.touch()
            (Path(tmp) / "shortcuts.local.json").write_text(json.dumps({
                "trading": str(file), "map": "untrusted.bat", "other": str(file)
            }))
            self.assertEqual(desktop.project_files(), {"trading": file.resolve()})
            with patch.object(desktop.subprocess, "Popen") as popen:
                desktop.launch("trading")
                popen.assert_called_once_with([desktop.sys.executable, str(file.resolve())], cwd=file.resolve().parent)


class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = LocalApp(":memory:")
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def http(self, method, path, data=None, headers=None):
        conn = HTTPConnection(self.server.host, timeout=3)
        self.addCleanup(conn.close)
        conn.request(method, path, body=data, headers=headers or {})
        response = conn.getresponse()
        return response.status, response.read().decode()

    def headers(self):
        return {"Origin": self.server.origin, "X-VoxDesk": self.server.nonce, "Content-Type": "application/json"}

    def test_assets_only(self):
        for path in ["/", "/style.css", "/app.js", "/mark.svg"]:
            self.assertEqual(self.http("GET", path)[0], 200)
        for path in ["/shortcuts.local.json", "/voice_assistant.py", "/../README.md"]:
            self.assertEqual(self.http("GET", path)[0], 404)

    def test_dom_assets_and_command(self):
        html = self.http("GET", "/")[1]
        script = self.http("GET", "/app.js")[1]
        self.assertIn(self.server.nonce, html)
        for id_ in re.findall(r"\$\('([a-zA-Z]+)'\)", script):
            self.assertIn(f'id="{id_}"', html)
        status, body = self.http("POST", "/api", '{"op":"command","text":"hello"}', self.headers())
        self.assertEqual(status, 200)
        self.assertIn("Hello", json.loads(body)["reply"])

    def test_origin_and_nonce(self):
        for key in ("Host", "Origin", "X-VoxDesk", "Content-Type"):
            headers = {**self.headers(), key: "wrong"}
            self.assertEqual(self.http("POST", "/api", "{}", headers)[0], 403)

    def test_invalid_requests(self):
        for body in ("null", "1", "[]", "broken"):
            self.assertEqual(self.http("POST", "/api", body, self.headers())[0], 400)
        self.assertEqual(self.http("POST", "/api", "a"*32769, self.headers())[0], 413)


if __name__ == "__main__":
    unittest.main()
