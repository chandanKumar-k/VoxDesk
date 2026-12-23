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
SPEECH = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$engines = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
$choice = $engines | Where-Object { $_.Culture.Name -like 'en-*' } | Select-Object -First 1
if (-not $choice) { exit 3 }
$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine -ArgumentList $choice
try {
    $engine.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
    $engine.SetInputToDefaultAudioDevice()
    $answer = $engine.Recognize([TimeSpan]::FromSeconds(7))
    if ($null -ne $answer) { [Console]::Write($answer.Text) }
} finally { $engine.Dispose() }
"""


class Listener:
    """Own at most one microphone session. Cancellation never targets another process."""

    def __init__(self):
        self.lock = threading.Lock()
        self.active = None

    def stop(self):
        with self.lock:
            if self.active is not None and self.active.poll() is None:
                self.active.kill()

    def listen(self):
        if not WINDOWS or not SHELL.is_file():
            raise Invalid("Local speech needs Windows PowerShell. Choose browser speech in Settings or type.")
        with self.lock:
            if self.active is not None:
                raise Invalid("The microphone is already in use. Try again in a moment.")
            try:
                process = subprocess.Popen(
                    [str(SHELL), "-NoProfile", "-NonInteractive", "-Command", SPEECH],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            except OSError as exc:
                raise Invalid("Windows speech could not start. Try browser speech or type.") from exc
            self.active = process
        try:
            output, _ = process.communicate(timeout=18)
            if process.returncode:
                raise Invalid("Check Windows microphone access and the English speech pack, or choose browser speech in Settings.")
            text = output.decode("utf-8-sig", errors="replace").strip()
            if not text:
                raise Invalid("I didn’t hear a command. Try again or type below.")
            return text
        except subprocess.TimeoutExpired as exc:
            process.kill()
            process.communicate()
            raise Invalid("Listening timed out. Try a shorter phrase or type it instead.") from exc
        finally:
            with self.lock:
                self.active = None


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
