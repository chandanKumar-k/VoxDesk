"""Resolve 'open …' against local app metadata, never against a command shell."""
from __future__ import annotations

from pathlib import Path
import json
import re
import subprocess
import threading
import time
import unicodedata
import webbrowser

from commands import Invalid, Step, normalize
import desktop

GET_APPS = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$apps = @(Get-StartApps | Select-Object Name, AppID)
[Console]::Write((ConvertTo-Json -InputObject $apps -Compress))
"""
# Prefer installed applications over these shortcuts unless the user asks for a website.
SITES = {
    "youtube": "www.youtube.com", "gmail": "mail.google.com", "google": "www.google.com",
    "google maps": "maps.google.com", "google drive": "drive.google.com",
    "google classroom": "classroom.google.com", "google meet": "meet.google.com",
    "google docs": "docs.google.com", "linkedin": "www.linkedin.com", "instagram": "www.instagram.com",
    "whatsapp": "web.whatsapp.com", "whatsapp web": "web.whatsapp.com", "spotify": "open.spotify.com",
    "chatgpt": "chatgpt.com", "github": "github.com", "leetcode": "leetcode.com",
    "stack overflow": "stackoverflow.com", "netflix": "www.netflix.com", "reddit": "www.reddit.com",
    "outlook": "outlook.live.com", "amazon": "www.amazon.in", "wikipedia": "www.wikipedia.org",
}
FOLDERS = {"downloads": "Downloads", "documents": "Documents", "pictures": "Pictures",
           "music": "Music", "videos": "Videos", "desktop folder": "Desktop"}
SPECIAL = {
    "notepad": "notepad", "calculator": "calculator", "file explorer": "explorer",
    "chrome": "chrome", "google chrome": "chrome", "visual studio code": "code",
    "vs code": "code", "browser": "browser", "github": "github",
}
# A Start-menu entry can be a maintenance task. Never launch those by voice.
MAINTENANCE = re.compile(r"\b(uninstall|remove|delete|reset|shutdown|restart|log off|format|repair|cleanup|install|setup|update)\b", re.I)
DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}")
UNSAFE_ID = re.compile(r'[\x00-\x1f"<>|?*]')
NO_AUTO = re.compile(r"\b(terminal|console|prompt|powershell|shell|admin|configuration|settings|registry|cmd)\b", re.I)


def key(text):
    plain = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in plain if c.isalnum())


def parse_apps(payload):
    rows = json.loads(payload)
    if isinstance(rows, dict):
        rows = [rows]
    apps = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        name, app_id = row.get("Name"), row.get("AppID")
        if not isinstance(name, str) or not isinstance(app_id, str):
            continue
        name, app_id = name.strip(), app_id.strip()
        if (not key(name) or not app_id or len(app_id) > 768 or len(name) > 150
                or MAINTENANCE.search(name) or UNSAFE_ID.search(app_id)
                or app_id.startswith(("/", "\\", "-")) or ".." in app_id):
            continue
        apps[app_id] = name
    return apps


class AppIndex:
    """Keep app identifiers in memory on the server. Refresh periodically."""

    def __init__(self):
        self.lock = threading.Lock()
        self.cache = {}
        self.expires = 0

    def read(self):
        if not desktop.WINDOWS:
            return {}
        with self.lock:
            if time.monotonic() >= self.expires:
                try:
                    output = desktop.powershell(GET_APPS)
                    self.cache = parse_apps(output)
                    self.expires = time.monotonic() + 90
                except (OSError, ValueError, subprocess.SubprocessError):
                    self.expires = time.monotonic() + 15
            return self.cache


INDEX = AppIndex()


def app_match(query, apps):
    needle = key(query)
    if not needle:
        return None
    exact = [(app_id, name) for app_id, name in apps.items() if key(name) == needle]
    # Speech often drops a vendor prefix or the installed version number.
    matches = exact or [(app_id, name) for app_id, name in apps.items()
                        if key(re.sub(r"^(microsoft|google|adobe)\s+", "", name, flags=re.I)) == needle]
    if not matches and len(needle) >= 3:
        matches = [(app_id, name) for app_id, name in apps.items()
                   if (" " + normalize(query) + " ") in (" " + normalize(name) + " ")]
    if len(matches) > 1:
        labels = ", ".join(sorted(set(name for _, name in matches))[:4])
        raise Invalid(f"More than one app matches. Say the full name, for example {labels}.")
    if matches:
        app_id, name = matches[0]
        return Step("app", name, target=app_id, direct=bool(exact) and not NO_AUTO.search(name))
    return None


def resolve(step):
    if step.kind in {"chrome", "code"} and desktop.WINDOWS and desktop.reason(step.kind):
        # Some installations only expose a Start menu identity.
        name = "Google Chrome" if step.kind == "chrome" else "Visual Studio Code"
        return app_match(name, INDEX.read()) or step
    if step.kind != "open":
        return step
    query = str(step.value).strip()
    website = re.match(r"^(?:the )?(?:website|site) (.+)$", query, re.I)
    app_only = re.match(r"^(?:the )?(?:app|application) (.+)$", query, re.I)
    if website or app_only:
        query = (website or app_only)[1]
    normalized = normalize(query)
    known = next((url for name, url in SITES.items() if key(name) == key(query)), None)
    if not website:
        if not app_only and normalized in FOLDERS:
            return Step("folder", FOLDERS[normalized], direct=True)
        if normalized in SPECIAL:
            return resolve(Step(SPECIAL[normalized]))
        apps = INDEX.read()
        if known and not app_only and not any(key(name) == key(query) for name in apps.values()):
            return Step("site", known, direct=True)
        found = app_match(query, apps)
        if found:
            return found
    if not app_only:
        if known:
            return Step("site", known, direct=True)
        host = re.sub(r"\s+dot\s+|\s*\.\s*", ".", query.lower())
        if (len(host) <= 253 and DOMAIN.fullmatch(host)
                and not host.endswith((".local", ".localhost", ".internal", ".exe", ".bat", ".cmd", ".ps"))):
            # Domains outside the built-in aliases always require a preview.
            return Step("site", host)
    raise Invalid("I couldn’t find that app or site. Say its full Start menu name or a domain like “python dot org”.")


def prepare(steps):
    return [resolve(step) for step in steps]


def problem(step):
    if step.kind == "app":
        if INDEX.read().get(step.target) != step.value:
            return "This app is no longer in your Start menu. Try again."
    elif step.kind == "folder":
        if not desktop.WINDOWS:
            return "Folder shortcuts require Windows."
        if not (Path.home() / step.value).is_dir():
            return "This folder isn’t in the usual location on your computer."
    elif step.kind != "site":
        return desktop.reason(step.kind)
    return ""


def execute(step):
    error = problem(step)
    if error:
        raise Invalid(error)
    try:
        if step.kind == "app":
            # The identifier came from Get-StartApps, never from the transcript.
            subprocess.Popen([str(desktop.WINDOWS_DIR / "explorer.exe"), "shell:AppsFolder\\" + step.target])
            return f"Opening {step.value}."
        if step.kind == "site":
            if not webbrowser.open_new_tab("https://" + step.value + "/"):
                raise Invalid("I couldn’t open your default browser.")
            return f"Opening {step.value}."
        if step.kind == "folder":
            path = Path.home() / step.value
            subprocess.Popen([str(desktop.WINDOWS_DIR / "explorer.exe"), str(path)])
            return f"Opening {step.value}."
        return desktop.launch(step.kind)
    except OSError as exc:
        raise Invalid("I couldn’t start that app. Check its Start menu shortcut.") from exc
