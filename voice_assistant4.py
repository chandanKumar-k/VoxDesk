import sounddevice as sd
import soundfile as sf
import os
import sys
import pyautogui
import time
import random
import speech_recognition as sr
from gtts import gTTS  # Import high-fidelity voice generator engine

def system_speak(text):
    """Generates a high-quality MP3 voice track on the fly and plays it via system hardware."""
    print(f"[JARVIS]: {text}")
    
    filename = "jarvis_speech.mp3"
    
    # Safely clear old audio tracking file if it exists
    if os.path.exists(filename):
        try: os.remove(filename)
        except Exception: pass
            
    # Render your text line into a polished human audio file
    # tld='co.in' formats the voice signature with a natural Indian-accented English
    tts = gTTS(text=text, lang='en', tld='co.in')
    tts.save(filename)
    
    # Invoke Windows native media command directly to blast sound out of your speakers!
    # 'start /min' opens the player completely hidden in the taskbar so it doesn't pop up on your screen
    os.system(f'start /min "" "{filename}"')
    
    # Brief sleep padding buffer to let the audio stream clear through your sound card
    time.sleep(len(text) * 0.08 + 1.0)

def process_wav_to_text():
    """Pipes your recorded wav file directly into the AI engine to extract text strings."""
    recognizer = sr.Recognizer()
    filename = 'temp_voice_input.wav'
    
    if not os.path.exists(filename):
        return "none"
        
    try:
        with sr.AudioFile(filename) as source:
            audio_data = recognizer.record(source)
        
        print("[AI ENGINE]: Running acoustic frequency synthesis matrix...")
        text_output = recognizer.recognize_google(audio_data, language='en-IN')
        print(f"[TRANSCRIPT]: \"{text_output}\"")
        return text_output.lower()
    except Exception:
        print("[AI LOG]: Audio cloud synthesis matched zero valid text tokens.")
        return "none"

def listen_to_user():
    """Captures true hardware microphone waveforms using sounddevice securely."""
    print("\n🎤 [LISTENING]: Microphone is live. Speak your command now...")
    fs = 16000     
    duration = 4.0 
    
    try:
        recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait() 
        print("[PROCESSING]: Audio captured. Passing stream to cloud translation modules...")
        
        sf.write('temp_voice_input.wav', recording, fs)
        return process_wav_to_text()
    except Exception as e:
        print(f"[HARDWARE ERROR]: Microphone channel block: {str(e)}")
        return "none"

# =======================================================
# CORE CONTROL OPERATIONS HUB WITH AUDIO FIX
# =======================================================
if __name__ == "__main__":
    # Install dependency helper variables on the fly if needed
    try:
        import gtts
    except ImportError:
        print("[SETUP]: Installing required audio extensions. Please hold...")
        os.system("pip install gTTS")
        
    system_speak("PES University voice automation network online. Awaiting vocal command.")
    
    while True:
        command = listen_to_user()
        
        if command == "none" or not command:
            continue

        print(f"[INTERCEPTED COMMAND]: Executing macro logic for: \"{command}\"")

        # --- MODULE 1: CASUAL CONVERSATIONAL NLP CHAT ROUTINES ---
        if "hello" in command or "hi" in command or "hey" in command:
            greetings = [
                "Hello Chandan! Systems are fully operational. How can I help you today?",
            ]
            system_speak(random.choice(greetings))

        elif "how are you" in command or "how is it going" in command:
            statuses = [
                "I am running perfectly at maximum processing speed. Thanks for asking, bro!",
                "All memory banks are stable and my CPU cores are cool. Ready for action.",
                "Doing great! Ready to crush some code and run your C++ applications."
            ]
            system_speak(random.choice(statuses))

        elif "who made you" in command or "who created you" in command:
            system_speak("I was engineered by Chandan Kumar as part of an elite backend automation portfolio track.")

        elif "joke" in command or "make me laugh" in command:
            jokes = [
                "VANITHA  FIT  HAIN !!!",
            ]
            system_speak(random.choice(jokes))

        # --- MODULE 2: NATIVE WINDOWS ACCESSIBILITY COMMANDS ---
        elif "notepad" in command:
            system_speak("Opening a blank notepad layout matrix.")
            os.system("start notepad")
            
        elif "browser" in command or "chrome" in command:
            system_speak("Launching Google Chrome browser windows.")
            os.system("start chrome")
            
        elif "minimize" in command or "hide" in command or "desktop" in command:
            system_speak("Clearing workspace geometry grid arrays.")
            pyautogui.hotkey('win', 'd')
            
        elif "screenshot" in command:
            system_speak("Capturing active screen display buffers.")
            pyautogui.hotkey('win', 'prtscr')

        # --- MODULE 3: AUTOMATED APP REPO SHORTCUTS ---
        elif "stock" in command or "trading" in command:
            system_speak("Initializing high-frequency stock matching engine. Loading Python CustomTkinter layout...")
            if os.path.exists("dashboard.py"): os.system("start python dashboard.py")
            else: system_speak("Error locating dashboard.py source footprint.")

        elif "uber" in command or "map" in command:
            system_speak("Initializing geographic routing cores. Embedding interactive OpenStreetMap viewport panels...")
            if os.path.exists("app.py"): os.system("start python app.py")
            else: system_speak("Error locating app.py map simulation engine.")

        elif "chat" in command or "server" in command:
            system_speak("Booting distributed pub-sub messaging broker. Opening asynchronous TCP listener port 8080...")
            if os.system("start Server.exe") != 0:
                os.system("g++ chat_server.cpp -o Server -lws2_32")
                os.system("start Server.exe")

        # --- SYSTEM CONTROLS SHUTDOWN EXITS ---
        elif "sleep" in command or "exit" in command or "shutdown" in command:
            system_speak("Powering down central project coordination layer. All core pipelines going offline.")
            if os.path.exists('temp_voice_input.wav'): os.remove('temp_voice_input.wav')
            if os.path.exists('jarvis_speech.mp3'):
                try: os.remove('jarvis_speech.mp3')
                except Exception: pass
            sys.exit()

        else:
            system_speak("Command token recognized, but no macro automation script or conversational response is bound to this parameter.")
        
        time.sleep(1.5)
