# VoxDesk

VoxDesk is a Windows voice assistant with local Whisper recognition, spoken approval, app discovery, browser controls, notes and focus routines. It works on a CPU without an API key or paid subscription.

![VoxDesk dashboard with a microphone, quick actions and a focus timer](preview.svg)

## Start in VS Code

1. Extract the ZIP. Open the **VoxDesk** folder that contains **start.py** in VS Code.
2. Use 64-bit Python 3.10 or later. Python 3.14 on Windows x64 is supported by the selected package builds. Open **Terminal → New Terminal**.
3. Run this command for a practice session. It creates an isolated environment, installs dependencies, downloads the model and opens a local webpage.

```powershell
python start.py --practice
```

The initial download requires internet access. The default model is Whisper Large v3 Turbo, about 1.62 GB plus Python packages. Keep the terminal open while it downloads. A free Hugging Face account or token is optional. The model stays in your local Hugging Face cache across launches.

4. Open the displayed local link in Edge or Chrome if the page doesn't open automatically. Click the microphone, grant microphone permission, and wait for **Listening…** before speaking. Say **“Open Notepad.”**
5. Check the transcript and preview. After the prompt, wait until the dialog shows **Listening…** again. Say just **“yes”** or **“no.”** Practice mode reports what it recognized and skips execution. It uses a temporary database.
6. Press **Ctrl+C** in the terminal and close the practice tab. To run actions, start a regular session.

```powershell
python start.py
```

Use **Ctrl+Space** to start a request while VoxDesk is active. **Esc** stops listening or dismisses a review. **Ctrl+K** browses commands. The Voice switch mutes spoken prompts and replies. Even with replies muted, wait for the on-screen listening cue and confirm by voice. There is no typed command box.

### Choose a speech model

| Launch command | When to use it |
| --- | --- |
| `python start.py` | Whisper Large v3 Turbo. The default for accuracy, especially with background noise. |
| `python start.py --model small.en` | Whisper Small English. About 485 MB, with faster CPU recognition on the sample machine. |
| `python start.py --model small.en --practice` | Try the smaller model without performing actions. |

Use your chosen flag on each launch. Each model downloads separately the first time it is selected. The default uses local CPU inference in INT8 mode through [faster-whisper](https://github.com/SYSTRAN/faster-whisper). The installer stores packages in `.voxdesk-env` in the project folder. Once set up, the same launch command uses cached packages and model files.

## Voice commands

| Say | What VoxDesk will review |
| --- | --- |
| Open WhatsApp | Launch WhatsApp from Start, with WhatsApp Web as a fallback. “Watsapp” also works. |
| Open Notepad | Open Windows Notepad. |
| Show desktop | Send Windows+D, which toggles the desktop. |
| Open YouTube from the browser | Open youtube.com in the default browser. |
| Open Instagram from the browser | Open instagram.com in the default browser. |
| Open LinkedIn from the browser | Open linkedin.com in the default browser. |
| Open Spotify | Use the installed Spotify app when available or open its web player. |
| Open ChatGPT from the browser | Open chatgpt.com in the default browser. |
| Open VS Code | Find Visual Studio Code on disk or in the Start menu. |
| Laptop sleep | Ask Windows to suspend. Request sleep by itself. |
| Open the previous tab | Switch one tab to the left with Ctrl+Shift+Tab. |
| Take a screenshot | Send Windows+Print Screen to capture the full screen. Check your Windows Screenshots folder. |
| Open the previous tab and take a screenshot | Review both steps together. Switch tabs, wait for a different active page, then request the screenshot. |
| Open GitHub from the browser | Open github.com in the default browser. |
| Close all the tabs including VoxDesk | Review the browser name and number of windows, then request normal closes for the same browser process. VoxDesk closes last. |

Use a normal Windows browser window with VoxDesk in front for tab commands. “Previous” means the tab to the left, wrapping at the beginning. Keep the browser focused. If the tab change cannot be verified from the window title, VoxDesk skips the screenshot. Windows can redirect screenshots to OneDrive or block captures in certain apps.

**Closing tabs** affects visible, top-level browser windows in the same process, which can include other profiles or private windows sharing that process. It leaves other browsers and separate processes alone. Check the count and save unsaved work first. Browser save prompts may keep a window open. Closing the VoxDesk tab leaves the Python server running until you press Ctrl+C.

### More ways to use VoxDesk

- **Apps and sites.** Say “Open” and the Start menu name, for example “Open Discord.” Say “Open app Spotify” to require the desktop app. Say “Open python dot org” for a domain. App resolution uses Windows Get-StartApps and refreshes on demand. Unknown speech cannot supply a shell command or file path.
- **Notes.** “Note review Dijkstra then write tests” saves everything after “Note” after your approval. Search or manage entries on the Notes page.
- **Timers.** Try “Focus for twenty five minutes,” “Pause timer,” “Resume timer” or “Reset timer.”
- **Routines.** Open Routines → New routine, add up to six steps separated by “then,” and say “Run” followed by its name. Keep notes last. Sleep is excluded from routines.
- **Local projects.** Copy `shortcuts.example.json` to `shortcuts.local.json` and use absolute paths to trusted Python scripts or executables. The keys are `trading`, `map` and `server`. Say “Open trading dashboard,” “Open route planner” or “Start chat server.” Keep your local configuration private.

## How recognition and approval work

1. A click or shortcut starts a single microphone turn. The browser captures 16 kHz mono samples with echo cancellation, noise suppression and automatic gain where supported. A pause of just over a second ends a command. The microphone stops before local inference begins.
2. A local speech detector filters silence. Whisper transcribes the English speech using brand names as spelling hints. Unclear commands get up to two spoken retries. A local similarity index can suggest a phrase for review. It cannot approve a task.
3. The parser resolves actions and displays a plan. Desktop tasks, notes, timers and routines require separate spoken approval. Read-only questions like “What time is it?” can be answered immediately.
4. The approval recording is decoded separately without the command hints. Only a clear standalone “yes” can issue a one-use approval for the current plan. “No,” “cancel,” or “stop” cancels it. The browser discards the review if you hide the tab before approving. Reviews expire in 30 seconds for sleep or closing windows, and two minutes otherwise.
5. The server rechecks targets before starting. A failure stops the remaining steps. Windows sleep uses the suspend API and follows your power settings.

### Privacy and storage

VoxDesk sends microphone samples to the Python service on 127.0.0.1. Whisper runs on this computer. Audio and raw command transcripts are not written to files. The model weights, voice recordings and local database are excluded from the distribution. The dashboard uses a per-launch session token and checks the request origin. Spoken prompts use your browser's speech synthesis service, which may use a network voice. Voice confirmation is an interaction safeguard, not speaker authentication.

The local database at `~/.voxdesk/voxdesk.sqlite3` contains notes, routines, preferences, timers and up to 50 activity labels. Labels can include apps and sites. Use `--temporary` for an in-memory database with real actions enabled, or `--practice` to skip command execution.

## Troubleshooting

- **No microphone activity** — Check Settings → System → Sound → Input in Windows, allow microphone access for desktop apps, then allow this site in your browser. Wait for “Listening…” each time.
- **Slow recognition** — Try `python start.py --model small.en`. During “Recognizing…” the recording has ended. Speak again only after the next listening cue.
- **Model download interrupted** — Run the same command again with internet access and sufficient free disk space. The model comes from Hugging Face. If a network blocks the download, try another network.
- **Windows DLL error** — Check that Python is 64-bit and Microsoft's x64 Visual C++ runtime is installed.
- **Missing app** — Check its Start menu name or use a website command. Enable Windows PowerShell for Start menu discovery and sleep.
- **Older installation** — Use a fresh extracted folder. Settings and notes stay in your home directory. To deliberately use the old Windows or browser speech engine without downloading Whisper, run `python voice_assistant.py --model legacy`. Browser recognition may use an online service. The Whisper approval and audio features above apply to the normal launch.

## Development

Run `python -m unittest -q` for local tests with simulated desktop actions. Run `python start.py --practice` to check the actual microphone and model. Keep voice samples, the Python environment and local shortcut files out of version control.

| File | Responsibility |
| --- | --- |
| [start.py](start.py) | Isolated environment and startup |
| [voice_assistant.py](voice_assistant.py) | Local HTTP server, launch flags and audio requests |
| [capture.js](capture.js) and [samples.js](samples.js) | Microphone capture, phrase boundaries and cleanup |
| [recognizer.py](recognizer.py) | Speech detection, local Whisper inference and confirmation handling |
| [commands.py](commands.py) and [targets.py](targets.py) | Parsing, app discovery and websites |
| [assistant.py](assistant.py) | SQLite, action plans and spoken approvals |
| [browser_control.py](browser_control.py) and [desktop.py](desktop.py) | Browser focus, window selection, shortcuts and sleep |
| [app.js](app.js), [index.html](index.html) and [style.css](style.css) | Dashboard, themes and interaction flow |
