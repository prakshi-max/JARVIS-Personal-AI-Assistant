import os
import sounddevice as sd
from piper import PiperVoice
from pathlib import Path


# ─────────────────────────────
# 📢 Voice model paths
# ─────────────────────────────
# Hindi Piper model (already downloaded)
HINDI_VOICE_PATH = Path("C:\Users\ns448\coding\jarvis/voices/hi_IN-pratham-medium.onnx")

# English Piper model — download link given below
ENGLISH_VOICE_PATH = Path("jarvis")/ "voices" / "en_US-amy-low.onnx"

from pathlib import Path

print(Path("C:\Users\ns448\coding\jarvis/voices/hi_IN-pratham-medium.onnx").exists())
print(Path("C:\Users\ns448\coding\jarvis/voices/hi_IN-pratham-medium.onnx.json").exists())
# ─────────────────────────────
# 🧠 Load voice models at startup
# ─────────────────────────────
hindi_voice = None
english_voice = None

try:
    hindi_voice = PiperVoice.load(HINDI_VOICE_PATH)
    print(f"[TTS] ✅ Hindi voice loaded: {HINDI_VOICE_PATH}")
except Exception as e:
    print(f"[TTS] ❌ Failed to load Hindi voice: {e}")

if os.path.exists(ENGLISH_VOICE_PATH):
    try:
        english_voice = PiperVoice.load(ENGLISH_VOICE_PATH)
        print(f"[TTS] ✅ English voice loaded: {ENGLISH_VOICE_PATH}")
    except Exception as e:
        print(f"[TTS] ⚠️ Failed to load English voice: {e}")
else:
    print("[TTS] ⚠️ English voice model not found. Hindi will be used for all languages.")

# ─────────────────────────────
# 🗣️ Main Speak Function
# ─────────────────────────────
def speak(text: str, lang_hint: str = "en"):
    """
    Speak the given text using Piper TTS.
    - If lang_hint == 'hi' → Hindi voice.
    - If lang_hint == 'en' → English voice (if available).
    - Fallback to Hindi if English voice not loaded.
    """
    if not text or text.strip() == "":
        return

    voice = None
    if lang_hint.lower().startswith("hi") and hindi_voice:
        voice = hindi_voice
    elif lang_hint.lower().startswith("en") and english_voice:
        voice = english_voice
    elif hindi_voice:
        voice = hindi_voice
    elif english_voice:
        voice = english_voice

    if not voice:
        print("[TTS] ❌ No TTS voice model loaded.")
        return

    try:
        audio = voice.speak_text(text)
        sd.play(audio, samplerate=voice.config.sample_rate)
        sd.wait()
    except Exception as e:
        print(f"[TTS] ❌ Error speaking: {e}")
