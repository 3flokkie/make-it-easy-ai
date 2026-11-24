"""Gemini TTS helper. Usage: gemini_tts.py <out.wav> <voice> <text>  (24 kHz mono PCM16 WAV)"""
import sys, wave
from pathlib import Path
from google import genai

ROOT = Path(__file__).resolve().parents[1]
MODEL = "gemini-2.5-flash-preview-tts"

def client():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
            return genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    raise SystemExit("GEMINI_API_KEY missing")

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
