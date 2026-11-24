"""One-take voice-over: synthesise the WHOLE script in a single Gemini TTS call (natural prosody),
trim edge silence, level to -16 LUFS, then get word timings with faster-whisper.
Usage: one_take.py <script.md> <out_dir> [voice]
Reads the block under '## Текст для озвучки' up to the next '## '. Writes voice.wav, words.json, sentences.json."""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from gemini_tts import client, synth

src, out = Path(sys.argv[1]), Path(sys.argv[2]); voice = sys.argv[3] if len(sys.argv) > 3 else "Charon"
lang = sys.argv[4] if len(sys.argv) > 4 else "ru"  # whisper language: ru | en | de
out.mkdir(parents=True, exist_ok=True)
md = src.read_text(encoding="utf-8")
block = md.split("## Текст для озвучки", 1)[1].split("\n## ", 1)[0]
lines = [l.strip() for l in block.splitlines() if l.strip() and not l.strip().startswith("(")]
text = " ".join(lines)
print("words in script:", len(text.split()))

raw = out / "voice_raw.wav"
try:
    synth(client(), text, voice, raw)
except Exception as e:
    print("retry with quotes:", str(e)[:80]); synth(client(), f"«{text}»", voice, raw)

def lufs(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?\d+\.\d+) LUFS", e)[-1])
trim = out / "_trim.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse", str(trim)], check=True)
g = -16.0 - lufs(trim)
voice_wav = out / "voice.wav"
# alimiter level=false: its default auto-levels the output to 0 dBFS (clipped 45.93 s in ai_scams); 0.75 keeps true peak <= -1.5 dBTP
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(trim), "-af", f"volume={g:.2f}dB,alimiter=limit=0.75:level=false:attack=1:release=50", "-ar", "24000", "-ac", "1", str(voice_wav)], check=True)
trim.unlink()
with wave.open(str(voice_wav)) as w:
    sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
dur = len(x) / sr
print(f"voice: {dur:.2f}s, gain {g:+.1f} dB, now {lufs(voice_wav):.1f} LUFS")

from faster_whisper import WhisperModel
a16 = np.interp(np.linspace(0, len(x) - 1, int(len(x) * 16000 / sr)), np.arange(len(x)), x).astype(np.float32)
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a16, language=lang, word_timestamps=True)
heard = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words if w.word.strip()]
# map script words onto heard words by text (sequence matching); interpolate the rest
import difflib, re as _re
script_words = text.split()
if not heard:
    raise SystemExit("whisper heard nothing — check the voice file")
norm = lambda w: _re.sub(r"[^\w]", "", w.lower().replace("ё", "е"))
sm = difflib.SequenceMatcher(a=[norm(w) for w in script_words], b=[norm(h["w"]) for h in heard], autojunk=False)
anchor = {}
for blk in sm.get_matching_blocks():
    for d in range(blk.size):
        anchor[blk.a + d] = heard[blk.b + d]
words = []
known = sorted(anchor)
for k, sw in enumerate(script_words):
    if k in anchor:
        h = anchor[k]; words.append({"word": sw, "start": h["s"], "end": h["e"]}); continue
    prev = max([i for i in known if i < k], default=None); nxt = min([i for i in known if i > k], default=None)
    t0 = anchor[prev]["e"] if prev is not None else 0.0
    t1 = anchor[nxt]["s"] if nxt is not None else heard[-1]["e"]
    a = (k - (prev if prev is not None else -1)); b = ((nxt if nxt is not None else len(script_words)) - (prev if prev is not None else -1))
    st = t0 + (t1 - t0) * (a - 1) / max(1, b - 1)
    words.append({"word": sw, "start": round(st, 3), "end": round(st + (t1 - t0) / max(1, b - 1), 3)})
print(f"aligned {len(anchor)}/{len(script_words)} words by text, rest interpolated")
(out / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
# sentence boundaries per script line (used for scene timing)
sent, k = [], 0
for l in lines:
    n = len(l.split()); s0 = words[k]["start"]; s1 = words[min(k + n, len(words)) - 1]["end"]
    sent.append({"text": l, "start": s0, "end": s1}); k += n
(out / "sentences.json").write_text(json.dumps({"duration": round(dur, 3), "sentences": sent}, ensure_ascii=False, indent=1), encoding="utf-8")
print("heard:", " ".join(h["w"] for h in heard)[:400])
for s in sent: print(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['text'][:60]}")
