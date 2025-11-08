import threading
import os
import re
import time
import json
import subprocess
import psutil
import pyautogui
import sounddevice as sd
import numpy as np
import wave
import pvporcupine
import whisper
import win32gui
import win32process
from langchain_agent import run_agent

# Optional GUI hooks
try:
    from jarvis_dashboard import update_chat, launch_gui
except Exception:
    def update_chat(who, text): print(f"[{who}] {text}")
    def launch_gui(): pass

# CONFIG
WAKE_WORDS = ["jarvis"]
WHISPER_MODEL = "small"
PORCUPINE_ACCESS_KEY = "smHwjN8L/o/NuhC/qwkMf+h99Ogpiw+LVxIr6UJEKMjERAZ45YziEg=="
pyautogui.FAILSAFE = False

# TTS fallback (PowerShell)
def speak_local(text, lang_hint=None):
    try:
        from core import tts
        tts.speak(text)
        return
    except Exception:
        pass
    try:
        culture = "hi-IN" if (lang_hint and str(lang_hint).startswith("hi")) or bool(re.search(r'[\u0900-\u097F]', text)) else "en-US"
        safe = text.replace("'", "''").replace("\n", " ")
        subprocess.run([
            "powershell", "-Command",
            ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
             f"$s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male, [System.Speech.Synthesis.VoiceAge]::Adult, 0, (New-Object System.Globalization.CultureInfo('{culture}'))); $s.Speak('{safe}')")
        ], shell=True, check=True)
    except Exception as e:
        print("[TTS fallback failed]", e)

# Audio + ASR

print("[Jarvis] Loading Whisper model...")
whisper_model = whisper.load_model(WHISPER_MODEL)
print("[Jarvis] Whisper ready ✅")

def record_audio(duration=4, filename="last_record.wav", samplerate=16000):
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype=np.int16)
    sd.wait()
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        wf.writeframes(audio.tobytes())
    return filename

def transcribe(filename="last_record.wav"):
    try:
        res = whisper_model.transcribe(filename, fp16=False)
        text = res.get("text", "").strip()
        lang = res.get("language", "unknown")
        return text, lang
    except Exception as e:
        print("[ASR] error:", e)
        return "", "unknown"

# Wake-word
print("[Jarvis] Initializing Porcupine...")
porcupine = pvporcupine.create(access_key=PORCUPINE_ACCESS_KEY, keywords=WAKE_WORDS)
print("[Jarvis] Porcupine ready ✅")

def get_active_app():
    try:
        hwnd = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        p = psutil.Process(pid)
        return p.name().lower()
    except:
        return ""

# Action executor
def execute_action(action: dict, user_lang_hint=None):
    act = action.get("action", "")
    if act == "open_app":
        target = action.get("target", "")
        try:
            if "chrome" in target.lower():
                subprocess.Popen("start chrome", shell=True)
            elif "notepad" in target.lower():
                subprocess.Popen("notepad.exe", shell=True)
            else:
                os.system(f"start {target}")
            msg = f"Opened {target}."
            update_chat("Jarvis", msg)
            speak_local(msg, lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] open_app:", e)
            speak_local("I couldn't open that app.", lang_hint=user_lang_hint)

    elif act == "type_text":
        txt = action.get("text", "")
        try:
            time.sleep(0.25)
            pyautogui.typewrite(txt, interval=0.03)
            msg = "Typed your text."
            update_chat("Jarvis", msg)
            speak_local(msg, lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] type_text:", e)
            speak_local("I couldn't type that.", lang_hint=user_lang_hint)

    elif act == "search_text":
        txt = action.get("text", "")
        try:
            pyautogui.hotkey("ctrl", "l")
            pyautogui.typewrite(txt, interval=0.03)
            pyautogui.press("enter")
            msg = f"Searching for {txt}."
            update_chat("Jarvis", msg)
            speak_local(msg, lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] search_text:", e)
            speak_local("I couldn't perform the search.", lang_hint=user_lang_hint)

    elif act == "search_web":
        q = action.get("query", "")
        try:
            os.system(f'start msedge "https://www.google.com/search?q={q}"')
            msg = f"Searching web for {q}."
            update_chat("Jarvis", msg)
            speak_local(msg, lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] search_web:", e)
            speak_local("I couldn't open the browser.", lang_hint=user_lang_hint)

    elif act == "answer":
        txt = action.get("text", "")
        update_chat("Jarvis", txt)
        speak_local(txt, lang_hint=user_lang_hint)

    else:
        speak_local("I didn't understand what to do.", lang_hint=user_lang_hint)

# GUI thread
try:
    threading.Thread(target=launch_gui, daemon=True).start()
except Exception:
    pass

# Safety wrapper
def ensure_action_dict(action_data, reply_text):
    if not isinstance(action_data, dict) or "action" not in action_data:
        print("[Agent] Invalid action_data:", action_data)
        return {"action": "answer", "text": reply_text}
    return action_data

# Main loop
def main():
    print("[Jarvis] Online — say 'Jarvis' to wake me.")
    pa = sd.RawInputStream(samplerate=16000, blocksize=512, dtype=np.int16, channels=1)
    pa.start()
    while True:
        data, _ = pa.read(512)
        pcm = np.frombuffer(data, dtype=np.int16)
        try:
            kw_idx = porcupine.process(pcm)
        except Exception as e:
            print("[Wake error]", e)
            kw_idx = -1

        if kw_idx >= 0:
            print("[Wake] Detected")
            speak_local("जी सर, बोलिये।", lang_hint="hi")

            record_audio(duration=5, filename="last_record.wav")
            text, detected_lang = transcribe("last_record.wav")
            print(f"[You said] {text}  (lang={detected_lang})")
            update_chat("You", text)

            if not text.strip():
                speak_local("मैंने कुछ नहीं सुना, कृपया दोहराएँ।", lang_hint=detected_lang)
                continue

            active_app = get_active_app()
            try:
                reply_text, raw_action_data = run_agent(text, active_app=active_app, lang_hint=detected_lang)
            except Exception as e:
                print("[Agent] runtime error:", e)
                reply_text, raw_action_data = run_agent("I said: " + text, active_app=active_app, lang_hint=detected_lang)

            action_data = ensure_action_dict(raw_action_data, reply_text)
            print("[DEBUG] Agent reply:", reply_text)
            print("[DEBUG] Agent action_data:", action_data)

            update_chat("Jarvis", reply_text)

            if action_data.get("action") != "answer":
                execute_action(action_data, user_lang_hint=detected_lang)
            else:
                speak_local(action_data.get("text", reply_text), lang_hint=detected_lang)

if __name__ == "__main__":
    main()