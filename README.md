# VoxDesk

**A Windows voice assistant for launching apps, keeping notes and running focus routines.** Speak or type a request, review the actions it selects, then decide whether to run them. Built with Python, SQLite and vanilla JavaScript. No API keys, paid services or pip installs required.

![Illustrated preview of the VoxDesk dashboard with a microphone, command bar, six quick actions and a focus timer](preview.svg)

## Run in VS Code

Use Python 3.10 or newer on Windows. Open the extracted project folder in VS Code, choose **Terminal → New Terminal**, and run

```powershell
python voice_assistant.py
```

The dashboard opens in your default browser. If it doesn't, open the local URL printed in the terminal. Keep the terminal running and press **Ctrl+C** to stop the server. The earlier `python voice_assistant4.py` command also launches VoxDesk.

- **Try it without a microphone.** Type `Run study session`, review both steps and select **Run 2 steps**. Pause the 25-minute timer, reload the page and resume it.
- **Try voice input.** Click the microphone or press **Ctrl+Space**. Say “Open Notepad then focus for fifteen minutes.” Check the transcript and preview before approving. Press **Esc** to cancel listening or dismiss a preview.
- **Explore.** Press **Ctrl+K** to browse examples or **/** to focus the command bar. Use the speaker button for spoken replies and the sun or moon to switch themes.

The dashboard, notes, timer and command parser also work on macOS and Linux. Windows-specific shortcuts show a reason when unavailable. The wave is decorative and responds to the listening state.

## Commands to try

| Request | Result |
| --- | --- |
| `What time is it?` | Reports the computer's local time. |
| `Note review Dijkstra then write tests` | Saves the entire sentence after “Note” as one searchable note. |
| `Open GitHub then open VS Code` | Previews two actions and checks app availability. |
| `Focus for twenty five minutes` | Starts a timer. Use `Pause timer`, `Resume timer` or `Reset timer` to control it. |
| `Take a screenshot` | Requests confirmation before sending Windows + Print Screen. |
| `Show desktop` | Requests confirmation before toggling Windows + D. |
| `Opn Notepad` | Suggests a correction. Selecting it fills the input for review. |
| `Go to sleep` | Switches off spoken replies. The computer stays on. |

### Build a routine

Open **Routines → New routine**. Name it **Deep work** and enter `Open Notepad then focus for 45 minutes then note review the test results`. Save it and say **“Run deep work.”** Put a note last because the note captures the remaining words. A routine supports up to six steps and one timer operation.

### Launch a project from disk

Copy the example file once, then replace the example paths with absolute paths to your own trusted Python scripts or Windows executables.

```powershell
Copy-Item shortcuts.example.json shortcuts.local.json
```

| Configuration key | Example voice command |
| --- | --- |
| `trading` | Open trading dashboard |
| `map` | Open route planner |
| `server` | Start chat server |

VoxDesk uses its current Python interpreter for scripts and starts each project in its own directory. The target project must have its own dependencies installed. Keep the local configuration private. Review any script or executable before adding it.

## How a command runs

1. **Capture.** One microphone session or typed input supplies a request. Both use the same parser.
2. **Interpret.** The parser recognizes complete phrases, extracts durations and splits sequences on “then”. This prevents “hide windows” from matching the greeting “hi”.
3. **Suggest.** For unknown phrases, a local TF-IDF index compares words and character trigrams with the command catalog using cosine similarity. Weak matches and near ties are discarded. The score measures phrase similarity. Only an explicit command can select an action.
4. **Review.** Desktop commands, routines, multi-step requests and timer replacements require confirmation. The Python server keeps the plan behind a single-use ticket that expires after two minutes. Approval sends the ticket back, and the server rechecks availability.
5. **Execute.** The adapter launches predefined applications or fixed keyboard shortcuts. Voice text never becomes a shell command. If a step fails, later steps stop. An app already launched stays open.

VoxDesk has a bounded English command vocabulary. It can answer simple greetings and questions about the time or date, and suggests similar commands when possible.

## Voice and privacy

- **Windows speech** is the default on Windows. It uses Windows PowerShell and an installed English System.Speech recognizer. Enable microphone access for desktop applications. If the recognizer is unavailable, switch engines under **Settings** or use the text field.
- **Browser speech** depends on browser support and microphone permission. Browser transcription and speech synthesis can use online services. For private text-only use, leave spoken replies off and type your commands.
- **Storage** lives in `~/.voxdesk/voxdesk.sqlite3` on your computer. The database contains notes, routines, timer state, preferences and up to 50 action labels. Notes and routine definitions are stored as plain text. The activity log omits note contents. The app writes no microphone recordings or speech files.
- **Local access** uses a loopback-only server, a per-launch request token and origin checks. Use a trusted computer. Other software with access to your user account can access local data. Keep the page open for the timer completion message.

For a clean demo with no persistent database, run `python voice_assistant.py --temporary`. Use `--no-browser` to print the URL without opening it or `--port 8765` to select a fixed port.

## Development

```powershell
python -m unittest -v
```

Tests exercise the parser, typo suggestions, confirmation expiry and replay, shortcut configuration, SQLite persistence, timer transitions and HTTP request validation. They use isolated databases and mock desktop launches. To check your device manually, test a spoken greeting, dismiss a preview, then approve **Open Notepad**.

| File | Responsibility |
| --- | --- |
| [voice_assistant.py](voice_assistant.py) | Local HTTP server and startup |
| [commands.py](commands.py) | Grammar, durations and similarity index |
| [assistant.py](assistant.py) | SQLite state, routines and single-use action plans |
| [desktop.py](desktop.py) | Windows speech, shortcuts and process launching |
| [index.html](index.html), [style.css](style.css), [app.js](app.js) | Responsive dashboard, themes and microphone controls |
| [test_voxdesk.py](test_voxdesk.py) | Standard-library regression tests |
