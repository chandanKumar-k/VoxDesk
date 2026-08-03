# Voice Assistant Project

Welcome to the `Project_10` voice assistant — a Windows-native virtual helper powered by Python, speech recognition, and high-quality text-to-speech.

## 🚀 What it is

This project turns your microphone into a voice command interface that can:
- listen to spoken commands
- convert them into text with Google Speech Recognition
- respond using `gTTS` speech synthesis
- launch desktop apps like Notepad and Chrome
- control simple Windows actions like minimize and screenshot
- trigger custom project shortcuts for dashboards, maps, and chat servers
- handle chatty responses like greetings, status checks, and jokes

## ✨ Why it’s cool

- Uses real microphone capture with `sounddevice`
- Saves voice input to `temp_voice_input.wav` and transcribes it
- Replies through a polished spoken voice track in `jarvis_speech.mp3`
- Auto-installs missing dependencies at runtime if needed
- Works as a personal “JARVIS” automation hub with customizable macros

## 🎯 Key features

- Conversational responses to:
  - `hello`, `hi`, `hey`
  - `how are you`, `how is it going`
  - `who made you`, `who created you`
  - `joke`, `make me laugh`
- Windows command support for:
  - opening `Notepad`
  - launching `Google Chrome`
  - minimizing windows / showing desktop
  - taking a screenshot
- Custom app shortcuts for:
  - `dashboard.py` stock/trading UI
  - `app.py` map/uber routing demo
  - building or launching `Server.exe` for chat/server commands
- Shutdown commands:
  - `sleep`, `exit`, `shutdown`

## 🧩 Dependencies

This project requires:

- Python 3.x
- `sounddevice`
- `soundfile`
- `speech_recognition`
- `gTTS`
- `pyautogui`

## 💻 Setup

1. Open a terminal in this project folder.
2. Create and activate a virtual environment (recommended):
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install sounddevice soundfile SpeechRecognition gTTS pyautogui
   ```

> Note: The script is designed for Windows and uses `start` commands to launch applications.

## ▶️ Run it

```powershell
python voice_assistant4.py
```

Speak clearly when prompted, and your assistant will process the audio and respond.

## 🛠️ Customization

You can extend the assistant by editing `voice_assistant4.py`:
- Add new voice commands in the `while True` command loop
- Change greetings, jokes, or response text
- Add new app launch macros or custom automation scripts

## 📁 Files

- `voice_assistant4.py` — main voice assistant application
- `voice_assistant.py` / `voice_assistant2.py` / `voice_assistant3.py` — earlier versions and experiments
- `jarvis_speech.mp3` — generated speech output file
- `temp_voice_input.wav` — temporary voice recording file

## 💡 Tips

- Keep your microphone noise low for better recognition
- Make sure `chrome` is installed if you want browser commands
- Create `dashboard.py` or `app.py` in the same folder to enable custom app commands

## 🔐 Cleanup

When the assistant exits, it removes temporary audio files to keep the folder tidy.

---

Build your own Jarvis-style automation hub by adding new commands, integrating APIs, or connecting it to a GUI.
Have fun building!