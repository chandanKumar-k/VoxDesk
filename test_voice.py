"""Regression checks for voice input. No real app or power command is executed."""
import io
import json
from pathlib import Path
import subprocess
from unittest import TestCase
from unittest.mock import MagicMock, patch

from assistant import Assistant
import commands
import desktop
import targets


class VoiceTests(TestCase):
    def setUp(self):
        self.app = Assistant(":memory:")
        self.addCleanup(self.app.db.close)
        apps = {"sample.notes!App": "StudyPad", "Test.Excel": "Microsoft Excel",
                "teams.a": "Teams Personal", "teams.b": "Teams Work"}
        self.patched = patch.object(targets.INDEX, "read", return_value=apps)
        self.read = self.patched.start()
        self.addCleanup(self.patched.stop)

    def say(self, text, confidence=.94):
        return self.app.request(dict(op="command", source="Voice", text=text, confidence=confidence))

    def confirm(self, result, heard="confirm sleep", confidence=.95):
        return self.app.request(dict(op="confirm", via="voice", heard=heard,
                                     confidence=confidence, ticket=result["ticket"]))

    @patch("targets.subprocess.Popen")
    def test_new_app_by_exact_name(self, launch):
        r = self.say("Can you open Study Pad for me?")
        self.assertIn("StudyPad", r["reply"])
        launch.assert_called_once_with([str(desktop.WINDOWS_DIR / "explorer.exe"),
                                        r"shell:AppsFolder\sample.notes!App"])

    @patch("targets.subprocess.Popen")
    def test_partial_name_and_ambiguity(self, launch):
        preview = self.say("Launch Excel")
        self.assertIn("Microsoft Excel", preview["preview"][0]["label"])
        self.assertIn("Teams Personal", self.say("Open Teams")["error"])
        launch.assert_not_called()
        self.confirm(preview, "confirm action")
        launch.assert_called_once()

    @patch("targets.subprocess.Popen")
    def test_changed_mapping_is_rechecked(self, launch):
        preview = self.say("Open StudyPad", .71)
        self.read.return_value = {"sample.notes!App": "Other"}
        self.assertIn("error", self.confirm(preview, "confirm action"))
        launch.assert_not_called()

    @patch("targets.subprocess.Popen")
    def test_screenshot_transcript_and_uncertain_speech(self, launch):
        for text, score in [("But who", .96), ("Open StudyPad", .25), ("Open StudyPad", 0),
                            ("I said do not open StudyPad", .9), ("Sleep", .25),
                            ("Open StudyPad", 2), ("Open StudyPad", True)]:
            with self.subTest(text=text, score=score):
                r = self.say(text, score)
                self.assertTrue(r["retry"])
                self.assertNotIn("ticket", r)
                self.assertEqual(r["state"]["activity"], [])
        launch.assert_not_called()

    @patch("targets.subprocess.Popen")
    def test_unknown_score_or_typed_app_gets_preview(self, launch):
        self.assertIn("preview", self.say("Open StudyPad", None))
        self.assertIn("preview", self.app.request(dict(op="command", text="Open StudyPad")))
        launch.assert_not_called()

    def test_untrusted_targets(self):
        for text in ("Open cmd /c hello", "Open ../private", r"Open C:\\test.exe",
                     "Open something && echo secrets", "Open example.com/path", "open mail@example.com",
                     "open fake.exe", "open xyzzy", "open powershell -command test"):
            with self.subTest(text=text):
                result = self.say(text)
                self.assertIn("error", result)
                self.assertNotIn("ticket", result)

    @patch("webbrowser.open_new_tab", return_value=True)
    def test_web_grammar(self, browser):
        r = self.say("Please open You Tube")
        self.assertIn("youtube.com", r["reply"])
        browser.assert_called_once_with("https://www.youtube.com/")
        r = self.say("Open python dot org.")
        self.assertIn("python.org", r["preview"][0]["label"])
        self.assertEqual(browser.call_count, 1)
        self.confirm(r, "confirm action")
        browser.assert_called_with("https://python.org/")

    def test_voice_hints(self):
        hints = self.app.vocabulary()
        self.assertIn("open studypad", hints)
        self.assertIn("open youtube", hints)
        self.assertIn("run study session", hints)
        self.assertNotIn("confirm sleep", hints)
        self.assertIn("confirm sleep", self.app.vocabulary(True))
        self.assertFalse(any("!" in x for x in hints))

    @patch("desktop.suspend", return_value="Sleep requested.")
    @patch("desktop.reason", return_value="")
    def test_sleep_needs_fresh_explicit_confirmation(self, _, sleep):
        for phrase in ("put my laptop to sleep", "Make my laptop sleep", "go to sleep", "sleep"):
            r = self.say(phrase)
            self.assertTrue(r["sleep"])
            self.assertIn("error", self.app.request(dict(op="confirm", ticket=r["ticket"])))
        for answer, score in [("yes", .99), ("cancel", 1), ("do not confirm sleep", .98),
                              ("confirm sleep", .5), ("confirm action", .97)]:
            self.assertIn("error", self.confirm(self.say("sleep"), answer, score))
        sleep.assert_not_called()
        r = self.say("sleep")
        self.assertIn("reply", self.confirm(r, "Confirm sleep."))
        self.assertIn("error", self.confirm(r))
        sleep.assert_called_once()

    @patch("desktop.suspend")
    @patch("desktop.reason", return_value="")
    def test_sleep_expires_after_thirty_seconds(self, _, sleep):
        with patch("assistant.time.monotonic", return_value=10):
            r = self.say("sleep")
        with patch("assistant.time.monotonic", return_value=41):
            self.assertIn("error", self.confirm(r))
        sleep.assert_not_called()

    @patch("desktop.suspend", return_value="OK")
    @patch("desktop.reason", return_value="")
    def test_click_approval_and_muting(self, _, sleep):
        r = self.say("stop listening")
        self.assertFalse(r["state"]["prefs"]["speak"])
        sleep.assert_not_called()
        r = self.say("sleep")
        self.app.request(dict(op="confirm", via="sleep-button", ticket=r["ticket"]))
        sleep.assert_called_once()

    @patch("desktop.suspend")
    def test_no_sleep_in_routines_or_notes(self, sleep):
        for command in ("sleep then open chrome", "hello then sleep", "don't go to sleep"):
            self.assertIn("error", self.say(command))
        self.assertIn("error", self.app.request(dict(op="save-routine", name="Break", body="sleep")))
        r = self.say("Note put my laptop to sleep")
        self.assertIn("Saved", r["reply"])
        sleep.assert_not_called()


class WindowsAdapter(TestCase):
    def test_parse_application_records(self):
        rows = [{"Name": "Photo Editor", "AppID": "com.example.App!Main"},
                {"Name": "Uninstall Editor", "AppID": "remove"},
                {"Name": "Unknown", "AppID": "unsafe\nidentifier"}, None]
        self.assertEqual(targets.parse_apps(json.dumps(rows)), {"com.example.App!Main": "Photo Editor"})

    @patch("desktop.WINDOWS", True)
    @patch("desktop.powershell", return_value='[{"Name":"Signal","AppID":"org.Signal"}]')
    def test_cache(self, run):
        idx = targets.AppIndex()
        self.assertEqual(idx.read(), {"org.Signal": "Signal"})
        self.assertEqual(idx.read(), {"org.Signal": "Signal"})
        run.assert_called_once_with(targets.GET_APPS)

    @patch("desktop.WINDOWS", True)
    @patch.object(Path, "is_file", return_value=True)
    @patch("desktop.powershell", side_effect=subprocess.CalledProcessError(4, "sleep"))
    def test_no_shutdown_fallback(self, run, _):
        with self.assertRaises(commands.Invalid):
            desktop.suspend()
        run.assert_called_once_with(desktop.SLEEP, timeout=None)
        self.assertIn("::Suspend, $false, $false", desktop.SLEEP)

    @patch("desktop.WINDOWS", True)
    @patch.object(Path, "is_file", return_value=True)
    @patch("desktop.subprocess.Popen")
    def test_local_speech_output(self, start, _):
        p = start.return_value
        p.stdin = MagicMock()
        p.stdout = io.BytesIO(b'READY\r\n{"text":"Open Zoom","confidence":0.91}')
        p.returncode = 0
        mic = desktop.Listener()
        r = mic.listen("session1", "en-IN", ["open zoom"])
        self.assertEqual(r, {"text": "Open Zoom", "confidence": .91})
        self.assertFalse(mic.status("session1"))
        self.assertEqual(json.loads(p.stdin.write.call_args.args[0])["phrases"], ["open zoom"])
        self.assertNotIn("open zoom", str(start.call_args.args).lower())

    @patch("desktop.WINDOWS", True)
    @patch.object(Path, "is_file", return_value=True)
    @patch("desktop.subprocess.Popen")
    def test_cancel_before_start(self, start, _):
        mic = desktop.Listener()
        mic.stop("session1")
        with self.assertRaises(commands.Invalid):
            mic.listen("session1", "en-IN", [])
        start.assert_not_called()
