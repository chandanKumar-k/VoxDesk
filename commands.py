"""Parse requests without side effects. A fuzzy match is only a suggestion."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

# The first phrase is also the canonical example in the command palette.
PHRASES = {
    "greet": ("Hello", "hi", "hi there", "hey", "hey there", "good morning", "good afternoon", "good evening"),
    "status": ("How are you", "how is it going", "system status", "are you online"),
    "author": ("Who made you", "who created you", "who built you"),
    "joke": ("Tell me a joke", "joke", "make me laugh", "say something funny"),
    "time": ("What time is it", "tell me the time", "current time", "time", "what is the time"),
    "date": ("What day is it", "today's date", "what is the date", "date", "what is today's date"),
    "help": ("Show commands", "what can you do", "help", "show shortcuts", "list commands"),
    "notes": ("Show my notes", "show notes", "read my notes", "open notes"),
    "routines": ("Show routines", "my routines", "open routines"),
    "pause": ("Pause timer", "pause the timer", "pause focus", "stop timer"),
    "resume": ("Resume timer", "resume the timer", "continue focus", "resume focus"),
    "reset": ("Reset timer", "cancel timer", "cancel the timer", "reset the timer", "cancel focus"),
    "notepad": ("Open Notepad", "notepad", "start notepad", "launch notepad", "open note pad"),
    "calculator": ("Open calculator", "calculator", "start calculator", "launch calculator", "open calc"),
    "explorer": ("Open File Explorer", "open explorer", "show files", "open my files"),
    "browser": ("Open browser", "open my browser", "open the browser", "launch browser", "browser"),
    "chrome": ("Open Chrome", "open google chrome", "launch chrome", "chrome"),
    "code": ("Open VS Code", "open visual studio code", "open vscode", "launch vs code"),
    "github": ("Open GitHub", "open git hub", "go to github", "launch github", "show github"),
    "desktop": ("Show desktop", "show the desktop", "hide windows", "minimize", "minimize all windows",
                "show my desktop", "hide all windows", "minimise all windows"),
    "screenshot": ("Take a screenshot", "take screenshot", "screenshot", "capture the screen",
                   "take a screen shot", "capture screen", "save a screenshot"),
    "trading": ("Open trading dashboard", "stock", "open stock app", "trading", "open stock engine"),
    "map": ("Open route planner", "open map", "uber", "open uber app", "map"),
    "server": ("Start chat server", "chat server", "start server", "open chat server"),
    "quiet": ("Stop listening", "mute replies", "be quiet", "exit", "quit"),
    "sleep": ("Put my laptop to sleep", "put laptop to sleep", "put the laptop to sleep",
              "put my pc to sleep", "put the pc to sleep", "put my computer to sleep",
              "put the computer to sleep", "put computer to sleep", "sleep my laptop",
              "sleep my pc", "sleep my computer", "sleep mode", "go to sleep", "sleep",
              "make my laptop sleep", "make my computer sleep", "make my pc sleep",
              "put my laptop in sleep mode", "put my computer in sleep mode"),
}
PROJECTS = {"trading", "map", "server"}
DESKTOP = PROJECTS | {"notepad", "calculator", "explorer", "browser", "chrome", "code",
                      "github", "desktop", "screenshot", "sleep", "app", "site", "folder"}
ACTIONS = {
    "timer": "Start a focus timer", "pause": "Pause the timer", "reset": "Reset the timer",
    "resume": "Resume the timer", "note": "Save a private note",
    "sleep": "Put this computer to sleep",
    "desktop": "Toggle the desktop with Windows + D",
    "screenshot": "Send Windows + Print Screen to save a full-screen capture",
    "browser": "Open a new browser tab", "quiet": "Mute spoken replies in this tab",
}
MAX_STEPS = 6
MAX_INPUT = 500
MAX_MINUTES = 180


def normalize(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


LOOKUP = {normalize(phrase): key for key, examples in PHRASES.items() for phrase in examples}
NUMBERS = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),
    range(20)))
NUMBERS.update({"a": 1, "an": 1})
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))


def number(s):
    if s.isdecimal():
        return int(s)
    first, _, rest = s.partition(" ")
    if first in TENS and (not rest or 1 <= NUMBERS.get(rest, 0) <= 9):
        return TENS[first] + NUMBERS.get(rest, 0)
    return NUMBERS.get(s, 0)


def features(text):
    # Use both whole tokens and character trigrams, so small spelling errors
    # share evidence with the original example.
    padded = f"  {text}  "
    return Counter(["w:" + w for w in text.split()] +
                   [padded[i:i+3] for i in range(len(padded)-2)])


class PhraseIndex:
    """TF-IDF nearest-neighbour retrieval over example utterances."""

    def __init__(self, phrases):
        corpus = [(key, features(phrase)) for phrase, key in phrases.items()]
        df = Counter(token for _, row in corpus for token in row)
        self.idf = {k: 1 + math.log((1 + len(corpus))/(1 + v)) for k, v in df.items()}
        self.rows = [(key, self.vector(row)) for key, row in corpus]

    def vector(self, counts):
        weights = {k: v * self.idf.get(k, 4.0) for k, v in counts.items()}
        size = math.sqrt(sum(w*w for w in weights.values())) or 1
        return {k: v/size for k, v in weights.items()}

    def nearest(self, text):
        query = self.vector(features(text))
        scores = {}
        for key, vec in self.rows:
            dot = sum(v * query.get(k, 0) for k, v in vec.items())
            scores[key] = max(dot, scores.get(key, 0))
        first, second = sorted(scores, key=scores.get, reverse=True)[:2]
        if scores[first] < .44 or scores[first] - scores[second] < .07:
            return None
        return {"text": PHRASES[first][0], "similarity": round(scores[first], 2)}


@lru_cache(maxsize=1)
def index():
    return PhraseIndex(LOOKUP)


class Invalid(ValueError):
    def __init__(self, message, suggestion=None):
        super().__init__(message)
        self.suggestion = suggestion


@dataclass(frozen=True)
class Step:
    kind: str
    value: str | int = ""
    target: str = ""
    direct: bool = False

    @property
    def label(self):
        if self.kind in {"app", "site", "open", "folder"}:
            return f"Open {self.value}"
        if self.kind == "timer":
            return f"Start a {self.value}-minute focus timer"
        if self.kind == "note":
            return "Save note · " + str(self.value)
        return ACTIONS.get(self.kind) or PHRASES[self.kind][0]


NOTE = re.compile(r"^(?:take (?:a )?note|make (?:a )?note|add (?:a )?note|note(?: down)?|remember(?: that)?)(?:\s*[:,]\s*|\s+)(.+)$", re.I)
CHAIN = re.compile(r"\s*,?\s+(?:and\s+)?then\s+", re.I)
PREFIX = re.compile(r"^(?:(?:hey )?(?:vox ?desk|jarvis)[, ]+|please |(?:could|can|would) you )+", re.I)
NEGATIVE = re.compile(r"\b(?:do not|don t|dont|never|not|avoid|no|without|instead|except)\b")
DURATION = re.compile(
    r"(?:(?:set|start|begin) )?(?:(?:a|the) )?(?:(?:focus|timer|focus timer) (?:for )?)?"
    r"([a-z0-9]+(?: [a-z]+)?) (min|mins|minute|minutes|hour|hours|hr|hrs)(?: (?:focus )?(?:session|timer))?")


def clean(value):
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_INPUT:
        raise Invalid(f"Enter a command of 1 to {MAX_INPUT} characters.")
    return PREFIX.sub("", " ".join(value.split())).strip()


def parse_one(raw):
    raw = clean(raw)
    note = NOTE.fullmatch(raw)
    if note:
        return Step("note", note.group(1).strip())
    text = normalize(raw)
    text = re.sub(r" please$", "", text)
    if text in LOOKUP:
        return Step(LOOKUP[text])
    if text in {"start focus", "focus mode", "start timer", "start a timer", "focus"}:
        return Step("timer", 25)
    match = DURATION.fullmatch(text)
    if match:
        minutes = number(match[1]) * (60 if match[2].startswith("h") else 1)
        if not 1 <= minutes <= MAX_MINUTES or re.search(r"\-\d|\d[.,]\d", raw):
            raise Invalid("Choose a whole duration from 1 to 180 minutes.")
        return Step("timer", minutes)
    if text in {"note", "take a note", "remember", "add note"}:
        raise Invalid("Include the note text, for example “Note review binary trees”.")
    if not text or NEGATIVE.search(text):
        raise Invalid("Nothing ran. Try a direct command such as “Show commands”.")
    launch = re.fullmatch(
        r"(?:open|launch|start|run|go to|bring up|pull up|show me) (?:up )?(?:the |my )?(.+?)",
        re.sub(r"(?:[, ]+please)?[.!?]*$", "", raw, flags=re.I), re.I)
    if launch:
        name = re.sub(r" (?:for me|please)$", "", launch[1], flags=re.I).strip()
        if (not name or len(name) > 150 or not re.fullmatch(r"[\w .+()'’#-]+", name)
                or re.search(r"\b(?:and|then|or)\b", name, re.I) or ".." in name):
            raise Invalid("Say just one app name or website after “open”.")
        return Step("open", name)
    raise Invalid("I couldn’t match that command. Nothing ran.", index().nearest(text))


def parse(text):
    """A note takes the entire remaining sentence, even when it contains 'then'."""
    text = clean(text)
    steps = []
    while text:
        if len(steps) == MAX_STEPS:
            raise Invalid("Use at most six steps in a single request.")
        if NOTE.fullmatch(clean(text)):
            steps.append(parse_one(text))
            break
        parts = CHAIN.split(text, maxsplit=1)
        try:
            steps.append(parse_one(parts[0]))
        except Invalid as exc:
            if steps or len(parts) > 1:
                raise Invalid(f"Check step {len(steps)+1}. " + str(exc)) from exc
            raise
        text = parts[1] if len(parts) > 1 else ""
    if not steps:
        raise Invalid("Say or type a command first.")
    if len(steps) > 1 and any(step.kind == "sleep" for step in steps):
        raise Invalid("Ask for sleep on its own so you can confirm it separately.")
    if sum(s.kind in {"timer", "pause", "resume", "reset"} for s in steps) > 1:
        raise Invalid("Use one timer action at a time.")
    return steps


def catalog():
    return [v[0] for v in PHRASES.values()] + [
        "Focus for 25 minutes", "Note review the pull request", "Run study session",
        "Open Notepad then focus for 15 minutes"]
