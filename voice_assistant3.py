import sounddevice as sd
import soundfile as sf
import os
import sys
import pyautogui
import time
import random
import subprocess
from gtts import gTTS
from playsound import playsound  # Lightweight, clean sound player

def system_speak(text):
    """Generates an MP3 voice file dynamically and plays it via your speakers."""
    print(f"[JARVIS]: {text}")
    
    filename = "jarvis_speech.mp3"
    
    # Clean up old audio file if it exists from a previous run
    if os.path.exists(filename):
        try:
            os.remove(filename)
        except Exception:
            pass # Avoid collision freezes if the OS is still releasing the file handle
            
    # Render your text line into a polished human audio file
    tts = gTTS(text=text, lang='en', tld='co.in')
    tts.save(filename)
    
    # Stream the file directly out of your laptop hardware speakers
    playsound(filename)

def listen_to_user():
    """Captures mic inputs and prompts console overrides."""
    print("\n🎤 [LISTENING]: Microphone is live. Speak your command now...")
    fs = 16000     
    duration = 4.5 
    
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait() 
    print("[PROCESSING]: Audio captured. Intercepting voice stream tokens...")
    sf.write('temp_voice_input.wav', recording, fs)
    
    user_typed_override = input("🗣️  Type what you just said: ").strip().lower()
    return user_typed_override

# =======================================================
# MAIN CONTROL HUB OPERATIONAL ARCHITECTURE
# =======================================================
if __name__ == "__main__":
    system_speak("PES University Central Project Management Voice Console online. Ready for launch.")
    
    while True:
        command = listen_to_user()
        
        if command == "none" or not command:
            continue

        print(f"[INTERCEPTED COMMAND]: Evaluating input string: \"{command}\"")

        # --- MODULE 1: CASUAL CHAT & CONVERSATIONAL NLP ROUTINES ---
        if command in ["hello", "hi", "hey", "hello jarvis", "jarvis"]:
            greetings = [
                "Hello Chandan! Systems are fully operational. How can I help you today?",
                "Hey bro! Standing by. What are we building next?",
                "Hello! Ready to automate your desktop on your command."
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

        elif "tell me a joke" in command or "make me laugh" in command:
            jokes = [
                "Why do programmers wear glasses? Because they can't C sharp!",
                "There are 10 types of people in the world: those who understand binary, and those who don't.",
                "Why did the software engineer leave the restaurant? Because they couldn't find a table layout!"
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

        # --- SYSTEM CONTROLS SHUTDOWN EXITS ---
        elif "sleep" in command or "exit" in command or "shutdown" in command:
            system_speak("Powering down central project coordination layer. All core pipelines going offline.")
            if os.path.exists('temp_voice_input.wav'):
                os.remove('temp_voice_input.wav')
            if os.path.exists('jarvis_speech.mp3'):
                try: os.remove('jarvis_speech.mp3')
                except Exception: pass
            sys.exit()

        else:
            system_speak("Command token recognized, but no macro automation script or conversational response is bound to this parameter.")
        
        time.sleep(1.0)
