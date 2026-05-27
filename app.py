import threading
import os
import re
import time
import json
import subprocess
import tempfile
import platform
import psutil
import pyautogui
import pyperclip
import sounddevice as sd
import numpy as np
import wave
import pvporcupine
import whisper
import win32gui
import win32process
from typing import Optional, Tuple

# local agent (LLM) wrapper
from langchain_agent import run_agent

# ----------------------
# CONFIG (edit these)
# ----------------------
WAKE_WORDS = ["jarvis"]

WHISPER_MODEL = "small"        # tiny/base/small/medium as you prefer
PORCUPINE_ACCESS_KEY = "/iP+xR7C5ILPkauFpsAchFwypVxYwgMSswKoQyxWlRdWkFuaXsPkPg=="
VOICE_DIR = os.path.join(os.path.dirname(__file__), "voices")
HINDI_ONNX = os.path.join(VOICE_DIR, "hi_IN-pratham-medium.onnx")
ENGLISH_ONNX = os.path.join(VOICE_DIR, "en_US-amy-low.onnx")  # optional
DANGEROUS_MODE = False# set True only if you want full OS automation without prompts
PYTTS_FALLBACK = True   # use pyttsx3 fallback if ONNX or Edge fail

pyautogui.FAILSAFE = False

# ----------------------
# ONNX TTS wrapper (best-effort)
# ----------------------
try:
    import onnxruntime as ort
except Exception:
    ort = None

def load_onnx_tts_model(path: str):
    """Try to create an ONNX runtime session. Returns session or None."""
    if not ort:
        return None
    if not os.path.exists(path):
        return None
    try:
        sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        print(f"[TTS] Loaded ONNX model: {path}")
        return sess
    except Exception as e:
        print("[TTS] Failed to load ONNX:", e)
        return None

HINDI_TTS_SESS = load_onnx_tts_model(HINDI_ONNX)
EN_TTS_SESS = load_onnx_tts_model(ENGLISH_ONNX) if os.path.exists(ENGLISH_ONNX) else None

def synthesize_onnx(sess, text: str, out_wav: str):
    """
    Very small generic wrapper: most ONNX TTS models differ in interface.
    This function attempts some common signatures. If the model has a custom
    signature you'll need to adapt this to map text -> input token ids or
    encode phonemes etc.

    If it fails, it raises Exception.
    """
    # Attempt to detect signature
    inputs = {i.name: i for i in sess.get_inputs()}
    outputs = [o.name for o in sess.get_outputs()]

    # Heuristic: some TTS onnx models accept 'TEXT' or 'input_text' or 'input'
    # and output 'audio' or 'wave' as floats.
    try_inputs = ["TEXT", "text", "input_text", "input_ids", "input"]
    in_name = None
    for n in try_inputs:
        if n in inputs:
            in_name = n
            break
    if in_name is None:
        # fallback to first input (risky)
        in_name = list(inputs.keys())[0]

    # Build a naive input. Many models require tokenization; if so, this won't work.
    # Try raw text first (some models accept string tensor)
    try:
        feed = {in_name: np.array([text], dtype=object)}
        out = sess.run(None, feed)
        # look for float audio-like output
        for arr in out:
            if isinstance(arr, np.ndarray) and np.issubdtype(arr.dtype, np.floating):
                audio = arr
                break
        else:
            audio = out[0]
    except Exception as e:
        raise RuntimeError("ONNX model requires tokenization or different inputs") from e

    # Normalize and write to wav (expecting float32 -1..1)
    audio = np.asarray(audio).astype(np.float32)
    # If shape (N, ) use single channel, if (1, N) squeeze.
    if audio.ndim > 1:
        audio = audio.reshape(-1)
    # scale if necessary
    if audio.dtype != np.int16:
        # Clip and convert
        audio = np.clip(audio, -1.0, 1.0)
        pcm = (audio * 32767).astype(np.int16)
    else:
        pcm = audio
    # save wav
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)  # common sample rate; adapt if model uses different
        wf.writeframes(pcm.tobytes())

def tts_play_wav(path):
    # cross-platform simple WAV playback
    if platform.system() == "Windows":
        # use powershell's PlaySound? simpler: use playsound if available
        try:
            import playsound
            playsound.playsound(path)
            return True
        except Exception:
            pass
        # fallback: use powershell
        subprocess.run(["powershell", "-c", f"(New-Object Media.SoundPlayer '{path}').PlaySync();"], shell=True)
        return True
    else:
        # linux/mac - try aplay/afplay
        if shutil.which("aplay"):
            subprocess.run(["aplay", path])
            return True
        if shutil.which("afplay"):
            subprocess.run(["afplay", path])
            return True
    return False

# Unified speak function: prefer ONNX, then Edge (online), then PowerShell/pyttsx3.
def speak(text: str, lang_hint: str = "en"):
    text = (text or "").strip()
    if not text:
        return
    # choose Hindi if lang_hint startswith 'hi' or contains Devanagari
    is_hi = str(lang_hint).lower().startswith("hi") or bool(re.search(r'[\u0900-\u097F]', text))
    # try ONNX
    sess = HINDI_TTS_SESS if is_hi and HINDI_TTS_SESS else (EN_TTS_SESS or None)
    if sess:
        try:
            out_wav = os.path.join(tempfile.gettempdir(), "jarvis_tts.wav")
            synthesize_onnx(sess, text, out_wav)
            tts_play_wav(out_wav)
            try:
                os.remove(out_wav)
            except:
                pass
            return
        except Exception as e:
            print("[TTS] ONNX TTS failed:", e)

    # try edge-tts (online) if installed
    try:
        import asyncio, edge_tts, playsound
        voice = "hi-IN-MadhurNeural" if is_hi else "en-US-AriaNeural"
        out_file = os.path.join(tempfile.gettempdir(), "jarvis_tts_edge.mp3")
        async def _edge():
            comm = edge_tts.Communicate(text, voice)
            await comm.save(out_file)
        asyncio.run(_edge())
        playsound.playsound(out_file)
        try: os.remove(out_file)
        except: pass
        return
    except Exception as e:
        # print("[TTS] edge-tts not available or failed:", e)
        pass

    # try PowerShell system.speech (Windows)
    try:
        culture = "hi-IN" if is_hi else "en-US"
        safe_text = text.replace("'", "''").replace("\n", " ")
        subprocess.run([
            "powershell", "-Command",
            ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
             f"$s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male, "
             f"[System.Speech.Synthesis.VoiceAge]::Adult, 0, (New-Object System.Globalization.CultureInfo('{culture}'))); "
             f"$s.Speak('{safe_text}')")
        ], shell=True, check=True)
        return
    except Exception:
        pass

    # fallback pyttsx3
    if PYTTS_FALLBACK:
        try:
            import pyttsx3
            engine = pyttsx3.init()
            if is_hi:
                # pyttsx3 voice selection for hindi is platform-dependent
                pass
            engine.say(text)
            engine.runAndWait()
            return
        except Exception:
            pass

    print("[TTS] No TTS available. (text was):", text)

# ----------------------
# Whisper ASR helpers
# ----------------------
print("[Jarvis] Loading Whisper model...")
whisper_model = whisper.load_model(WHISPER_MODEL)
print("[Jarvis] Whisper ready ✅")

def record_audio(filename="last_record.wav", duration=4, samplerate=16000):
    print(f"[DEBUG] Recording {duration}s → {filename}")
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype=np.int16)
    sd.wait()
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        wf.writeframes(audio.tobytes())
    return filename

def transcribe(filename="last_record.wav") -> Tuple[str, str]:
    print(f"[DEBUG] Transcribing {filename}")
    try:
        res = whisper_model.transcribe(filename, fp16=False)
        text = res.get("text", "").strip()
        lang = res.get("language", "unknown")
        return text, lang
    except Exception as e:
        print("[ASR] transcription error:", e)
        return "", "unknown"

# ----------------------
# Wake-word (Porcupine)
# ----------------------
print("[Jarvis] Initializing Porcupine...")
porcupine = pvporcupine.create(access_key=PORCUPINE_ACCESS_KEY, keywords=WAKE_WORDS)
print("[Jarvis] Porcupine ready ✅")

def get_active_window_info():
    """Return tuple (process_name, window_title, hwnd)"""
    try:
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        p = psutil.Process(pid)
        return p.name().lower(), title, hwnd
    except Exception:
        return "", "", None

# ----------------------
# Action executor: improved copy_text, safe typing (focus target window)
# ----------------------
def focus_and_type(target_hwnd, text):
    """Bring window to foreground and type text"""
    try:
        if target_hwnd:
            win32gui.SetForegroundWindow(target_hwnd)
            time.sleep(0.15)
        pyautogui.typewrite(text, interval=0.02)
        return True
    except Exception as e:
        print("[ERR] focus_and_type:", e)
        return False

def execute_action(action: dict, user_lang_hint=None):
    act = action.get("action", "")
    # get active window info for context when needed
    proc, title, hwnd = get_active_window_info()

    if act == "open_app":
        target = action.get("target", "")
        try:
            if "chrome" in target.lower():
                subprocess.Popen("start chrome", shell=True)
            elif "notepad" in target.lower():
                subprocess.Popen("notepad.exe", shell=True)
            else:
                os.system(f"start {target}")
            msg = action.get("text", f"Opened {target}.")
            update_chat("Jarvis", msg)
            speak(msg, lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] open_app:", e)
            speak("I couldn't open that app.", lang_hint=user_lang_hint)

    elif act == "type_text":
        txt = action.get("text", "")
        # if action provides a target window name, try to find and focus it
        target = action.get("target", "")
        if target and hwnd and target.lower() not in proc.lower():
            # try to find window by title
            try:
                def cb(hwnd_i, results):
                    results.append((hwnd_i, win32gui.GetWindowText(hwnd_i)))
                    return True
                results = []
                win32gui.EnumWindows(cb, results)
                for h, t in results:
                    if target.lower() in (t or "").lower():
                        target_hwnd = h
                        break
                else:
                    target_hwnd = hwnd
            except Exception:
                target_hwnd = hwnd
        else:
            target_hwnd = hwnd

        ok = focus_and_type(target_hwnd, txt)
        msg = "Typed your text." if ok else "Failed to type text."
        update_chat("Jarvis", msg)
        speak(msg, lang_hint=user_lang_hint)

    elif act == "copy_text":
        # Bring target to front, select all, copy to clipboard
        try:
            if hwnd:
                win32gui.SetForegroundWindow(hwnd)
                time.sleep(0.1)
            # send Ctrl+A then Ctrl+C
            pyautogui.hotkey("ctrl", "a")
            time.sleep(0.05)
            pyautogui.hotkey("ctrl", "c")
            time.sleep(0.05)
            content = pyperclip.paste()
            # return or place in memory
            update_chat("Jarvis", "Copied text to clipboard.")
            speak("Copied the text. I have it in clipboard.", lang_hint=user_lang_hint)
            return content
        except Exception as e:
            print("[ERR] copy_text:", e)
            speak("I couldn't copy text.", lang_hint=user_lang_hint)

    elif act == "search_text":
        txt = action.get("text", "")
        # focus default browser and type
        try:
            subprocess.Popen("start msedge \"https://www.google.com/search?q=%s\"" % (txt.replace(" ", "+")), shell=True)
            speak(f"Searching for {txt}", lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] search_text:", e)
            speak("I couldn't perform the search.", lang_hint=user_lang_hint)

    elif act == "search_web":
        q = action.get("query", "")
        try:
            subprocess.Popen(f'start msedge "https://www.google.com/search?q={q}"', shell=True)
            speak(f"Searching web for {q}", lang_hint=user_lang_hint)
        except Exception as e:
            print("[ERR] search_web:", e)
            speak("I couldn't open the browser.", lang_hint=user_lang_hint)

    elif act == "answer":
        txt = action.get("text", "")
        # speak only the "text" field — strip any "Answer:" or JSON duplication
        # Clean up common prefixes
        txt = re.sub(r'^\s*Answer:\s*', '', txt, flags=re.IGNORECASE)
        # If text contains JSON block, drop it
        txt = re.sub(r'\{.*\}$', '', txt, flags=re.DOTALL).strip()
        update_chat("Jarvis", txt)
        speak(txt, lang_hint=user_lang_hint)

    else:
        speak("I didn't understand that command.", lang_hint=user_lang_hint)

# optional GUI thread stub
try:
    from jarvis_dashboard import launch_gui
    threading.Thread(target=launch_gui, daemon=True).start()
except Exception:
    pass

# ----------------------
# Main loop
# ----------------------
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
            # quick listening prompt
            speak("मैं सुन रहा हूँ", lang_hint="hi")

            record_audio(duration=4, filename="last_record.wav")
            text, detected_lang = transcribe("last_record.wav")
            print(f"[You said] {text}  (lang={detected_lang})")
            update_chat("You", text)

            if not text.strip():
                speak("मैंने कुछ नहीं सुना, कृपया दोहराइए।", lang_hint=detected_lang)
                continue

            active_proc, active_title, active_hwnd = get_active_window_info()
            try:
                # request agent to act
                reply_text, action_data = run_agent(text, active_app=active_proc, lang_hint=detected_lang)
            except Exception as e:
                print("[Agent] runtime error:", e)
                reply_text, action_data = "Sorry, I had an error.", {"action":"answer","text":"Sorry, I had an error."}

            # ensure safe action dict
            if not isinstance(action_data, dict) or "action" not in action_data:
                action_data = {"action":"answer","text": str(reply_text)}

            print("[DEBUG] Agent reply:", reply_text)
            print("[DEBUG] Agent action_data:", action_data)

            # execute or speak
            if action_data.get("action") != "answer":
                # optionally enforce safe mode (DANGEROUS_MODE false prevents destructive commands)
                if not DANGEROUS_MODE and action_data.get("action") in ("run_command", "write_file", "delete_file"):
                    speak("This action is potentially dangerous. Enable dangerous mode to allow it.", lang_hint=detected_lang)
                else:
                    execute_action(action_data, user_lang_hint=detected_lang)
            else:
                # speak only the answer text (not JSON)
                execute_action(action_data, user_lang_hint=detected_lang)

if __name__ == "__main__":
    main()
