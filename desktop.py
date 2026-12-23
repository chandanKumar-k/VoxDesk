"""Small, explicit OS adapter. No command text is passed to a shell."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import webbrowser

from commands import Invalid, PROJECTS

WINDOWS = sys.platform == "win32"
ROOT = Path(__file__).resolve().parent
WINDOWS_DIR = Path(os.environ.get("SystemRoot", r"C:\Windows"))
SHELL = WINDOWS_DIR / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
SLEEP = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$ok = [System.Windows.Forms.Application]::SetSuspendState(
    [System.Windows.Forms.PowerState]::Suspend, $false, $false)
if (-not $ok) { exit 4 }
"""
SPEECH = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$inputData = [Console]::In.ReadToEnd() | ConvertFrom-Json
Add-Type -AssemblyName System.Speech
$engines = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
$choice = $engines | Where-Object { $_.Culture.Name -eq $inputData.language } | Select-Object -First 1
if (-not $choice) {
    $choice = $engines | Where-Object { $_.Culture.Name -like 'en-*' } | Select-Object -First 1
}
if (-not $choice) { exit 3 }
$engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($choice)
try {
    $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    # Phrase hints complement free dictation. If a recognizer rejects the
    # additional grammar, retain normal dictation.
    try {
        $choices = [System.Speech.Recognition.Choices]::new([string[]]$inputData.phrases)
        $builder = [System.Speech.Recognition.GrammarBuilder]::new()
        $builder.Culture = $choice.Culture
        $builder.Append($choices)
        $engine.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
    } catch {}
    $engine.SetInputToDefaultAudioDevice()
    [Console]::WriteLine('READY')
    [Console]::Out.Flush()
    $answer = $engine.Recognize([TimeSpan]::FromSeconds(7))
    if ($null -ne $answer) {
        $result = @{text=$answer.Text;confidence=$answer.Confidence}
        [Console]::Write(($result | ConvertTo-Json -Compress))
    }
} finally { $engine.Dispose() }
"""


def powershell(script, timeout=8):
    result = subprocess.run(
        [str(SHELL), "-NoProfile", "-NonInteractive", "-Command", script],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True, timeout=timeout)
    return result.stdout.decode("utf-8-sig", errors="replace")


def suspend():
    if not WINDOWS or not SHELL.is_file():
        raise Invalid("Sleep requires Windows with Windows PowerShell.")
    try:
        # This call can return after wake. Never fall back to shutdown or hibernation.
        powershell(SLEEP, timeout=None)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Invalid("Windows couldn’t enter sleep. Check your device’s power settings.") from exc
    return "Windows accepted the sleep request."


class Listener:
    """One local capture at a time, with readiness and cancellation scoped to a session."""

    def __init__(self):
        self.lock = threading.Lock()
        self.active = None
        self.session = None
        self.ready = False
        self.cancelled = set()

    def status(self, session):
        with self.lock:
            return self.ready and self.session == session

    def stop(self, session=None):
        with self.lock:
            if session is not None and session != self.session:
                # A click on Stop can race the Start menu lookup.
                if len(self.cancelled) >= 32:
                    self.cancelled.clear()
                self.cancelled.add(session)
                return
            if self.active is not None and self.active.poll() is None:
                self.active.kill()

    def listen(self, session, language, phrases):
        if not WINDOWS or not SHELL.is_file():
            raise Invalid("Local speech needs Windows PowerShell. Choose browser speech in Settings or type.")
        payload = json.dumps({"language": language, "phrases": phrases}).encode("ascii")
        with self.lock:
            if session in self.cancelled:
                self.cancelled.discard(session)
                raise Invalid("Listening cancelled.")
            if self.active is not None:
                raise Invalid("The microphone is already in use. Try again in a moment.")
            try:
                process = subprocess.Popen(
                    [str(SHELL), "-NoProfile", "-NonInteractive", "-Command", SPEECH],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except OSError as exc:
                raise Invalid("Windows speech could not start. Try browser speech or type.") from exc
            self.active = process
            self.session = session
            self.ready = False
        # Bound both startup and recognition. Read a readiness line before waiting for the result.
        watchdog = threading.Timer(23, self.stop, (session,))
        watchdog.start()
        try:
            with process:
                process.stdin.write(payload)
                process.stdin.close()
                if process.stdout.readline().strip() == b"READY":
                    with self.lock:
                        self.ready = True
                raw = process.stdout.read().decode("utf-8-sig", errors="replace").strip()
            if process.returncode:
                raise Invalid("Check your Windows microphone and English speech pack, or select Browser speech in Settings.")
            if not raw:
                return {"text": "", "confidence": 0}
            value = json.loads(raw)
            return {"text": value["text"].strip(), "confidence": float(value["confidence"])}
        except (OSError, AttributeError, TypeError, ValueError, KeyError) as exc:
            raise Invalid("Windows speech was interrupted. Try again or select Browser speech in Settings.") from exc
        finally:
            watchdog.cancel()
            with self.lock:
                self.active = self.session = None
                self.ready = False


def project_files():
    """Only a user-edited file on disk can grant project launch access."""
    config = ROOT / "shortcuts.local.json"
    try:
        entries = json.loads(config.read_text(encoding="utf-8-sig")) if config.exists() else {}
    except (OSError, ValueError, UnicodeError):
        return {}
    valid = {}
    if isinstance(entries, dict):
        for key, raw in entries.items():
            if key not in PROJECTS or not isinstance(raw, str) or not raw.strip():
                continue
            if "\0" in raw:
                continue
            try:
                path = Path(raw).expanduser()
            except RuntimeError:
                continue
            if (path.is_absolute() and path.suffix.lower() in {".py", ".exe"}
                    and not str(path).startswith(("//", "\\\\")) and path.is_file()):
                valid[key] = path.resolve()
    return valid


def application(key):
    if key in PROJECTS:
        path = project_files().get(key)
        if path is None:
            raise Invalid(f"Set the “{key}” path in shortcuts.local.json first. See the README.")
        return path
    if not WINDOWS:
        raise Invalid("This shortcut needs Windows. Notes, timers and routines work on this system.")
    fixed = {"notepad": "System32/notepad.exe", "calculator": "System32/calc.exe",
             "explorer": "explorer.exe"}
    if key in fixed:
        return WINDOWS_DIR / fixed[key]
    subpath = {"chrome": "Google/Chrome/Application/chrome.exe",
               "code": "Microsoft VS Code/Code.exe"}[key]
    for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
        if env in os.environ:
            for base in (Path(os.environ[env]), Path(os.environ[env]) / "Programs"):
                path = base / subpath
                if path.is_file():
                    return path
    raise Invalid("Application not found. Check that Chrome or VS Code is installed in its usual folder.")


def reason(key):
    if key == "sleep":
        return "" if WINDOWS and SHELL.is_file() else "Sleep requires Windows with Windows PowerShell."
    if key in {"github", "browser"}:
        return ""
    if key in {"screenshot", "desktop"}:
        return "" if WINDOWS else "This shortcut requires Windows."
    try:
        path = application(key)
        if not path.is_file():
            return "The application is not installed."
        if path.suffix.lower() == ".exe" and not WINDOWS:
            return "Windows is required for this executable."
    except (Invalid, OSError, RuntimeError, ValueError) as exc:
        return str(exc) if isinstance(exc, Invalid) else "Check shortcuts.local.json."
    return ""


def launch(key):
    if key == "sleep":
        return suspend()
    error = reason(key)
    if error:
        raise Invalid(error)
    try:
        if key in {"github", "browser"}:
            url = "https://github.com/" if key == "github" else "about:blank"
            if not webbrowser.open_new_tab(url):
                raise Invalid("Couldn’t open your default browser.")
            return "Sent the link to your browser." if key == "github" else "Requested a new browser tab."
        if key in {"screenshot", "desktop"}:
            # Left Windows + Print Screen or D. Release both even if a key event fails.
            press = ctypes.windll.user32.keybd_event
            target = 0x2C if key == "screenshot" else 0x44
            try:
                press(0x5B, 0, 1, 0)
                press(target, 0, 1 if target == 0x2C else 0, 0)
            finally:
                press(target, 0, 3 if target == 0x2C else 2, 0)
                press(0x5B, 0, 3, 0)
            return ("Sent Windows + Print Screen. Check your Screenshots folder."
                    if key == "screenshot" else "Sent Windows + D.")
        path = application(key)
        args = [str(path)]
        if path.suffix.lower() == ".py":
            args.insert(0, sys.executable)
        subprocess.Popen(args, cwd=path.parent)
        return f"Started {path.name}."
    except OSError as exc:
        raise Invalid("Windows couldn’t start this action. Check installation and permissions.") from exc
