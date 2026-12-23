"""State, preview tickets and execution policy for VoxDesk."""
from __future__ import annotations

import json
import random
import re
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import datetime

import commands
from commands import DESKTOP, Invalid, Step
import desktop
import targets

DEFAULTS = {
    "theme": "dark", "speak": True,
    "engine": "windows" if desktop.WINDOWS else "browser",
    "language": "en-IN",
}
EXAMPLES = (
    ("Study session", "Focus for 25 minutes then tell me the time"),
    ("Code review", "Open GitHub then open VS Code then focus for 45 minutes"),
)
JOKES = (
    "Why did the developer go broke? They used up all their cache.",
    "There are 10 kinds of people. Those who understand binary and those who don’t.",
    "A SQL query walks into a bar, sees two tables and asks, “Can I join you?”",
)


@dataclass
class Ticket:
    expires: float
    steps: list[Step]
    source: str


class Assistant:
    def __init__(self, database, clock=time.time):
        self.db = sqlite3.connect(database, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.clock = clock
        self.pending = {}
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, body TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS routines(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, body TEXT);
            CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, kind TEXT, source TEXT, created REAL);
            CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT);
        """)
        with self.db:
            if self.get("seeded") is None:
                self.db.executemany("INSERT OR IGNORE INTO routines(name,body) VALUES(?,?)", EXAMPLES)
                self.put("seeded", True)

    def get(self, key, default=None):
        row = self.db.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (key, json.dumps(value)))

    def timer(self):
        timer = self.get("timer", {"state": "idle", "seconds": 1500})
        if timer["state"] == "running" and self.clock() >= timer["end"]:
            timer = {"state": "done", "seconds": timer["seconds"]}
            self.put("timer", timer)
        return timer

    def state(self):
        def rows(sql):
            return [dict(row) for row in self.db.execute(sql)]
        return {
            "notes": rows("SELECT * FROM notes ORDER BY id DESC"),
            "routines": rows("SELECT * FROM routines ORDER BY id"),
            "activity": rows("SELECT * FROM activity ORDER BY id DESC LIMIT 50"),
            "prefs": self.get("prefs", DEFAULTS),
            "timer": self.timer(), "now": self.clock(),
            "windows": desktop.WINDOWS, "catalog": commands.catalog(),
        }

    def remember(self, kind, source):
        self.db.execute("INSERT INTO activity(kind,source,created) VALUES(?,?,?)", (kind, source, self.clock()))
        self.db.execute("DELETE FROM activity WHERE id <= (SELECT max(id) - 50 FROM activity)")

    def vocabulary(self, confirming=False):
        if confirming:
            return ["confirm sleep", "confirm action", "cancel", "no", "stop", "do not proceed"]
        with self.lock:
            phrases = ["run " + row["name"] for row in self.db.execute("SELECT name FROM routines")]
        phrases += [p for examples in commands.PHRASES.values() for p in examples]
        phrases += ["open " + name for name in (*targets.SITES, *targets.FOLDERS)]
        phrases += ["open " + name for name in targets.INDEX.read().values() if len(name) < 65]
        phrases += [f"focus for {n} minutes" for n in (5, 10, 15, 20, 25, 30, 45, 60)]
        return list(dict.fromkeys(commands.normalize(p) for p in phrases))[:700]

    def prepare(self, steps, source):
        now = time.monotonic()
        self.pending = {k: t for k, t in self.pending.items() if t.expires > now}
        if len(self.pending) >= 32:
            del self.pending[next(iter(self.pending))]
        ticket = secrets.token_urlsafe(24)
        sleep = steps[0].kind == "sleep"
        self.pending[ticket] = Ticket(now + (30 if sleep else 120), steps, source)
        return {"preview": [{"label": s.label, "problem": targets.problem(s) if s.kind in DESKTOP else ""}
                            for s in steps], "ticket": ticket, "sleep": sleep, "source": source}

    def validate(self, steps):
        for step in steps:
            if step.kind in DESKTOP:
                error = targets.problem(step)
                if error:
                    raise Invalid(error)
            if step.kind in ("pause", "resume"):
                needed = "running" if step.kind == "pause" else "paused"
                if self.timer()["state"] != needed:
                    raise Invalid(f"The timer must be {needed} first.")

    def execute(self, step):
        key = step.kind
        now = datetime.fromtimestamp(self.clock())
        if key in DESKTOP:
            return targets.execute(step), None
        if key == "note":
            self.db.execute("INSERT INTO notes(body,created) VALUES(?,?)", (step.value, self.clock()))
            return "Saved to your notes.", None
        if key in {"timer", "pause", "resume", "reset"}:
            t = self.timer()
            if key == "timer":
                seconds = int(step.value) * 60
                t = {"seconds": seconds, "end": self.clock()+seconds, "state": "running"}
                reply = f"Started a {step.value}-minute timer."
            elif key == "pause":
                t.update(state="paused", remaining=max(0, t.pop("end")-self.clock()))
                reply = "Timer paused."
            elif key == "resume":
                t.update(state="running", end=self.clock()+t.pop("remaining"))
                reply = "Timer resumed."
            else:
                t = {"state": "idle", "seconds": t["seconds"]}
                reply = "Timer reset."
            self.put("timer", t)
            return reply, None
        replies = {
            "greet": "Hello! What can I help you with?",
            "status": "Ready. I can open apps, save notes or start a focus timer.",
            "author": "Chandan Kumar built VoxDesk.",
            "joke": random.choice(JOKES), "time": now.strftime("It’s %I:%M %p.").replace(" 0", " "),
            "date": now.strftime("Today is %A, %d %B %Y."), "help": "Here are the available commands.",
            "notes": "Here are your notes.", "routines": "Here are your routines.",
            "quiet": "Listening stopped. Spoken replies are off.",
        }
        if key == "quiet":
            self.put("prefs", {**self.get("prefs", DEFAULTS), "speak": False})
        return replies[key], key if key in {"help", "notes", "routines"} else None

    def run(self, steps, source):
        self.validate(steps)
        messages, destination = [], None
        for i, step in enumerate(steps):
            try:
                reply, view = self.execute(step)
            except (Invalid, OSError) as exc:
                return {"error": f"Stopped at step {i+1}. {exc}", "reply": " ".join(messages)}
            label = "Saved a note" if step.kind == "note" else step.label
            self.remember(label, source)
            messages.append(reply)
            destination = view or destination
        return {"reply": " ".join(messages), "view": destination}

    def dispatch(self, data):
        op = data.get("op")
        if op == "state":
            return {}
        if op == "prefs":
            key, value = data.get("key"), data.get("value")
            allowed = {"theme": ["light", "dark"], "speak": [True, False],
                       "engine": ["windows", "browser"], "language": ["en-IN", "en-US", "en-GB"]}
            if (not isinstance(key, str) or key not in allowed or type(value) is not type(DEFAULTS[key])
                    or value not in allowed[key] or (value == "windows" and not desktop.WINDOWS)):
                raise Invalid("Unsupported preference.")
            self.put("prefs", {**self.get("prefs", DEFAULTS), key: value})
            return {}
        if op == "save-note":
            body = data.get("body")
            if not isinstance(body, str) or not 1 <= len(body.strip()) <= 2000:
                raise Invalid("Notes must contain 1 to 2,000 characters.")
            self.db.execute("INSERT INTO notes(body,created) VALUES(?,?)", (body.strip(), self.clock()))
            self.remember("Saved a note", "Button")
            return {"reply": "Saved to your notes."}
        if op == "save-routine":
            name = data.get("name")
            if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 \-]{0,31}", name):
                raise Invalid("Choose a short name using letters, numbers, spaces or hyphens.")
            name = " ".join(name.split())
            body = commands.clean(data.get("body"))
            steps = targets.prepare(commands.parse(body))
            if any(step.kind == "sleep" for step in steps):
                raise Invalid("Sleep must be requested separately, outside a routine.")
            try:
                self.db.execute("INSERT INTO routines(name,body) VALUES(?,?)", (name, body))
            except sqlite3.IntegrityError as exc:
                raise Invalid("That routine already exists. Choose a new name.") from exc
            return {"reply": "Routine saved."}
        if op in ("delete-note", "delete-routine"):
            target = "notes" if op == "delete-note" else "routines"
            if type(data.get("id")) is not int or not 0 < data["id"] < 2**63:
                raise Invalid("Invalid entry.")
            self.db.execute(f"DELETE FROM {target} WHERE id=?", (data["id"],))
            return {"reply": "Removed."}
        if op == "clear":
            self.db.execute("DELETE FROM activity")
            return {"reply": "Activity cleared."}
        if op in ("confirm", "discard"):
            token = data.get("ticket")
            item = self.pending.pop(token, None) if isinstance(token, str) else None
            if op == "discard":
                return {}
            if not item or time.monotonic() >= item.expires:
                raise Invalid("This preview has expired or was used. Run the command again.")
            if data.get("via") == "voice":
                phrase = "confirm sleep" if item.steps[0].kind == "sleep" else "confirm action"
                heard = data.get("heard")
                score = data.get("confidence")
                if (not isinstance(heard, str) or heard.strip().lower().rstrip(".!?") != phrase
                        or (score is not None and (type(score) not in (int, float) or not .78 <= score <= 1))):
                    raise Invalid("I didn’t hear a clear confirmation. Cancelled.")
            elif item.steps[0].kind == "sleep" and data.get("via") != "sleep-button":
                raise Invalid("Sleep needs a separate confirmation.")
            return self.run(item.steps, item.source)
        if op != "command":
            raise Invalid("Unknown request.")
        source = data.get("source", "Typed")
        if source not in ("Voice", "Typed", "Button"):
            raise Invalid("Invalid input method.")
        confidence = data.get("confidence")
        if source == "Voice" and confidence is not None:
            if type(confidence) not in (float, int) or not .58 <= confidence <= 1:
                return {"error": "I didn’t hear that clearly.", "retry": True}
        raw = commands.clean(data.get("text"))
        routine = re.fullmatch(r"run (.+?)[.!?]?", raw, re.I)
        if routine:
            row = self.db.execute("SELECT body FROM routines WHERE name=? COLLATE NOCASE", (routine[1],)).fetchone()
            if row:
                steps = targets.prepare(commands.parse(row[0]))
                if any(step.kind == "sleep" for step in steps):
                    raise Invalid("Ask for sleep separately, outside a routine.")
                return self.prepare(steps, source)
        try:
            steps = targets.prepare(commands.parse(raw))
        except Invalid as exc:
            return {"error": str(exc), "suggestion": exc.suggestion, "retry": source == "Voice"}
        first = steps[0].kind
        # Immediate launch is limited to a single clear, exact voice match.
        trusted = {"notepad", "calculator", "explorer", "browser", "chrome", "code", "github"}
        if (source == "Voice" and confidence is not None and confidence >= .80
                and len(steps) == 1 and (first in trusted or steps[0].direct)
                and not data.get("preview")):
            return self.run(steps, source)
        replacing = first == "timer" and self.timer()["state"] in {"running", "paused"}
        if len(steps) > 1 or first in DESKTOP or replacing or data.get("preview") is True:
            return self.prepare(steps, source)
        return self.run(steps, source)

    def request(self, data):
        with self.lock, self.db:
            try:
                result = self.dispatch(data)
            except Invalid as exc:
                result = {"error": str(exc), "suggestion": exc.suggestion}
            return {**result, "state": self.state()}
