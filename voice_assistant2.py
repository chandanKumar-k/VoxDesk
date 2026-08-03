import sounddevice as sd
import soundfile as sf
import pyttsx3
import os
import sys
import pyautogui
import time
import random
import speech_recognition as sr  # Used strictly as an internal parsing token provider here

# Initialize Jarvis speech synthesis drivers
engine = pyttsx3.init()
engine.setProperty('rate', 175)

def system_speak(text):
    """Jarvis speaks and forces the system to pause until the audio is done playing."""
    print(f"[JARVIS]: {text}")
    engine.say(text)
    engine.runAndWait()

def process_wav_to_text():
    """Pipes your recorded wav file directly into an open AI engine to extract text."""
    recognizer = sr.Recognizer()
    filename = 'temp_voice_input.wav'
    
    if not os.path.exists(filename):
        return "none"
        
    try:
        # Load your fresh local voice file into the recognizer structure
        with sr.AudioFile(filename) as source:
            audio_data = recognizer.record(source)
        
        # Convert audio waves to text using Google's cloud pipeline (No PyAudio required!)
        print("[AI ENGINE]: Running acoustic frequency synthesis matrix...")
        text_output = recognizer.recognize_google(audio_data, language='en-IN')
        print(f"[TRANSCRIPT]: \"{text_output}\"")
        return text_output.lower()
    except Exception as e:
        print("[AI LOG]: Audio cloud synthesis matched zero valid text tokens.")
        return "none"

def listen_to_user():
    """Captures true hardware microphone waveforms using sounddevice securely."""
    print("\n🎤 [LISTENING]: Microphone is live. Speak your command now...")
    fs = 16000     # Standard frequency required by speech processing models
    duration = 4.0 # Gives you a clean 4-second window to speak clearly
    
    try:
        # Intercept live microphone signals directly into a numpy matrix array
        recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait() # Freeze thread execution until hardware mic finishes tracking
        print("[PROCESSING]: Audio captured. Passing stream to cloud translation modules...")
        
        # Save the audio as a clean local file
        sf.write('temp_voice_input.wav', recording, fs)
        
        # Process the file into strings automatically without typing!
        return process_wav_to_text()
    except Exception as e:
        print(f"[HARDWARE ERROR]: Microphone channel block: {str(e)}")
        return "none"

# =======================================================
# CORE CONTROL OPERATIONS HUB
# =======================================================
if __name__ == "__main__":
    system_speak("PES University voice automation network online. Awaiting vocal command.")
    
    while True:
        # This will actively listen to your physical voice waves on every single loop!
        command = listen_to_user()
        
        if command == "none" or not command:
            continue

        print(f"[INTERCEPTED COMMAND]: Executing macro logic for: \"{command}\"")

        # --- MODULE 1: CASUAL CONVERSATIONAL NLP CHAT ROUTINES ---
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
        elif "notepad" in command or "open notepad" in command:
            system_speak("Opening a blank notepad layout matrix.")
            os.system("start notepad")
            
        elif "browser" in command or "chrome" in command or "open chrome" in command:
            system_speak("Launching Google Chrome browser windows.")
            os.system("start chrome")
            
        elif "minimize" in command or "hide" in command or "desktop" in command:
            system_speak("Clearing workspace geometry grid arrays.")
            pyautogui.hotkey('win', 'd')
            
        elif "screenshot" in command:
            system_speak("Capturing active screen display buffers.")
            pyautogui.hotkey('win', 'prtscr')

        # --- MODULE 3: AUTOMATED APP SHORTCUT TRIGGERS ---
        elif "stock app" in command or "trading dashboard" in command or "stock engine" in command:
            system_speak("Initializing high-frequency stock matching engine. Loading Python CustomTkinter layout...")
            if os.path.exists("dashboard.py"):
                os.system("start python dashboard.py")
            else:
                system_speak("Error locating dashboard.py source footprint inside this folder repository path.")

        elif "uber app" in command or "map engine" in command or "uber dispatch" in command:
            system_speak("Initializing geographic routing cores. Embedding interactive OpenStreetMap viewport panels...")
            if os.path.exists("app.py"):
                os.system("start python app.py")
            else:
                system_speak("Error locating app.py map simulation engine inside this directory.")

        elif "chat server" in command or "broker core" in command:
            system_speak("Booting distributed pub-sub messaging broker. Opening asynchronous TCP listener port 8080...")
            if os.path.exists("Server.exe"):
                os.system("start Server.exe")
            elif os.path.exists("chat_server.cpp"):
                system_speak("Server executable missing. Running automatic background compiler routines...")
                os.system("g++ chat_server.cpp -o Server -lws2_32")
                os.system("start Server.exe")
            else:
                system_speak("Error locating chat server source configurations.")

        # --- SYSTEM CONTROLS SHUTDOWN EXITS ---
        elif "sleep" in command or "exit" in command or "shutdown" in command:
            system_speak("Powering down central project coordination layer. All core pipelines going offline.")
            if os.path.exists('temp_voice_input.wav'):
                os.remove('temp_voice_input.wav')
            sys.exit()

        else:
            system_speak("Command token recognized, but no macro automation script or conversational response is bound to this parameter.")
        
        # Clear data pipeline before next loop triggers
        time.sleep(1.5)
