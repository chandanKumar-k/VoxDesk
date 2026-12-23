# VoxDesk

**A Windows voice assistant for launching apps, keeping notes and running focus routines.** Say an app’s name after “open” to launch it from the Windows Start menu. VoxDesk asks for clarification if it hears an uncertain command. Built with Python, SQLite and vanilla JavaScript. No API keys, paid services or pip installs required.

![Illustrated preview of the VoxDesk dashboard with a microphone, command bar, six quick actions and a focus timer](preview.svg)

## Run in VS Code

Use Python 3.10 or newer on Windows. Open the extracted project folder in VS Code, choose **Terminal → New Terminal**, and run

```powershell
python voice_assistant.py
```

The dashboard opens in your default browser. If it doesn't, open the local URL printed in the terminal. Keep the terminal running and press **Ctrl+C** to stop the server. The earlier `python voice_assistant4.py` command also launches VoxDesk.

1. Click the microphone or press **Ctrl+Space**. Wait for **Listening…** before speaking. Try **“Open YouTube”** or **“Open Spotify.”** A single, clear app or known site request can launch immediately.
2. If the recording is unclear or the command is unknown, VoxDesk offers one more listen. Say it again or click the command bar to type. Press **Esc** to cancel. The **Voice** switch controls spoken replies. When muted, prompts appear on screen.
3. Say **“Run study session.”** Review the two actions and say **“Confirm action”** or **“Cancel”** when prompted. You can also use the buttons. Pause the timer, reload the page and resume it.
4. To request Windows sleep, say **“Put my laptop to sleep.”** Wait for the separate confirmation prompt, then say **“Confirm sleep”** or click **Sleep now**. “Yes” alone does nothing. An unclear response, cancellation or expired request leaves the laptop awake.

The microphone only runs for a command you start, one possible retry and a separate confirmation when needed. There is no always-on wake word. Press **Ctrl+K** to browse examples or **/** for manual entry.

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
| `Open Spotify` | Looks for Spotify in the Start menu and can open its web player if the app is absent. |
| `Launch Discord` | Uses the installed app's Start menu name. No code edits required. |
| `Open Downloads` | Opens the Downloads folder in your home directory on Windows. |
| `Open python dot org` | Previews the HTTPS address and waits for confirmation. |
| `Go to sleep` | Asks Windows to suspend only after a separate confirmation within 30 seconds. |
| `Stop listening` | Turns off spoken replies and leaves the laptop awake. |

### Open apps beyond the examples

VoxDesk reads the current user's Start menu with `Get-StartApps` and keeps names and app IDs in memory. The index refreshes on demand after 90 seconds. Windows speech also uses those names as recognition hints. For ambiguous names such as “Teams”, say the full name shown in Start. Use “Open website Spotify” to prefer the web player or “Open app Spotify” to require the installed app.

If a program lacks a Start menu entry, use an explicit project shortcut below or add it to Start. Some maintenance entries are filtered out. Unknown names never become shell commands, file paths or guessed web addresses. For other websites, speak a full domain. Folder shortcuts use standard locations in the home directory.

### Build a routine

Open **Routines → New routine**. Name it **Deep work** and enter `Open Notepad then focus for 45 minutes then note review the test results`. Save it and say **“Run deep work.”** Put a note last because the note captures the remaining words. A routine supports up to six steps and one timer operation. Sleep must be requested on its own.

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
4. **Review.** High-confidence single voice launches can run immediately. Typed desktop commands, partial matches, screenshots, custom domains, routines and timer replacements require confirmation. The Python server keeps each plan behind a single-use ticket that expires after two minutes, or 30 seconds for sleep. Approval sends the ticket back, and the server rechecks availability.
5. **Execute.** The adapter launches fixed shortcuts and locally discovered app IDs. Sleep uses the Windows suspend API with normal wake events enabled. Windows power settings can refuse a request. Voice text never becomes a shell command. If a step fails, later steps stop. An app already launched stays open.

VoxDesk understands English command patterns with dynamic app names. A reported recognition score below 0.58 triggers a retry. A direct launch needs at least 0.80 and an exact eligible match. These are guardrails, not estimates of real-world accuracy. A missing score leads to a preview for app launches.

## Voice and privacy

- **Windows speech** is the default on Windows. It uses Windows PowerShell and an installed English System.Speech recognizer. Enable microphone access for desktop applications. Select your preferred English locale in Settings. If it is unavailable, Windows mode uses the first installed English recognizer. If the recognizer is unavailable, switch engines under **Settings** or use the text field.
- **Browser speech** depends on browser support and microphone permission. Browser transcription and speech synthesis can use online services. For private text-only use, leave spoken replies off and type your commands.
- **Storage** lives in `~/.voxdesk/voxdesk.sqlite3` on your computer. The database contains notes, routines, timer state, preferences and up to 50 action labels. Notes and routine definitions are stored as plain text. The activity log includes launched app names and web domains. It omits note contents and raw transcripts. The app writes no microphone recordings or speech files.
- **Local access** uses a loopback-only server, a per-launch request token and origin checks. Use a trusted computer. Other software with access to your user account can access local data. Keep the page open for the timer completion message.

For a clean demo with no persistent database, run `python voice_assistant.py --temporary`. Use `--no-browser` to print the URL without opening it or `--port 8765` to select a fixed port.

## Development

```powershell
python -m unittest -v
```

Tests exercise the parser, typo suggestions, confirmation expiry and replay, shortcut configuration, SQLite persistence, timer transitions and HTTP request validation. They use isolated databases and simulate desktop launches, speech recognition and sleep. They never put the test computer to sleep. To check your device manually, test a spoken greeting, dismiss a preview, then approve **Open Notepad**.

| File | Responsibility |
| --- | --- |
| [voice_assistant.py](voice_assistant.py) | Local HTTP server and startup |
| [commands.py](commands.py) | Grammar, durations and similarity index |
| [assistant.py](assistant.py) | SQLite state, routines and single-use action plans |
| [desktop.py](desktop.py) | Windows speech, sleep and fixed shortcuts |
| [targets.py](targets.py) | Start menu index, folder and website resolution |
| [index.html](index.html), [style.css](style.css), [app.js](app.js) | Responsive dashboard, themes and microphone controls |
| [test_voxdesk.py](test_voxdesk.py), [test_voice.py](test_voice.py) | Standard-library regression tests |
