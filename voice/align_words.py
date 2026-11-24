"""Word-level timings for each voiced line with faster-whisper. Usage: align_words.py <dir>
Writes <dir>/words_<i>.json: [{word,start,end}] relative to line start."""
import sys, json, wave
import numpy as np
from pathlib import Path
from faster_whisper import WhisperModel
d = Path(sys.argv[1])
lines = json.loads((d / "lines.json").read_text(encoding="utf-8"))
def load16k(p):
    w = wave.open(str(p)); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    n = int(round(len(x) * 16000 / sr))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
model = WhisperModel("base", device="cpu", compute_type="int8")
allw = {}
for l in lines:
    audio = load16k(d / f"line_{l['i']}.wav")
    segs, _ = model.transcribe(audio, language=(sys.argv[2] if len(sys.argv) > 2 else "ru"), word_timestamps=True, vad_filter=False)
    words = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for s in segs for w in (s.words or []) if w.word.strip()]
    allw[l["i"]] = words
    print(l["i"], " ".join(w["word"] for w in words))
(d / "words.json").write_text(json.dumps(allw, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved words.json")
