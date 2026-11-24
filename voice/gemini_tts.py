"""Gemini TTS helper. Usage: gemini_tts.py <out.wav> <voice> <text>  (24 kHz mono PCM16 WAV)"""
import sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gemini_client import make_client, model

ROOT = Path(__file__).resolve().parents[1]
MODEL = model("tts")

def client():
    return make_client("v1beta")

def synth(c, text, voice, out):
    r = c.models.generate_content(
        model=MODEL, contents=text,
        config={"response_modalities": ["AUDIO"],
                "speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": voice}}}})
    pcm = r.candidates[0].content.parts[0].inline_data.data
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    return out

if __name__ == "__main__":
    synth(client(), sys.argv[3], sys.argv[2], Path(sys.argv[1]))
    print("saved", sys.argv[1])
