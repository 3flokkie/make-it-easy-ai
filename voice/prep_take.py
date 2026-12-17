"""Post-process an existing local TTS take (Voicebox): speed up, trim, level to -16 LUFS, 48 kHz mono,
then word timings by text-matched faster-whisper alignment, with «—» glued to the previous token (diorama reels' TOK rule).
usage: prep_take.py <raw.wav> <reel_dir> [tempo=1.1]   (reads <reel_dir>/script.md; writes voice_raw.wav, voice.wav, words.json, dur.json)"""
import json, re, subprocess, sys, wave, difflib
from pathlib import Path
import numpy as np
raw, d = Path(sys.argv[1]), Path(sys.argv[2]); tempo = float(sys.argv[3]) if len(sys.argv) > 3 else 1.1
text = (d / "script.md").read_text(encoding="utf-8").split("## Текст для озвучки", 1)[1].split("\n## ", 1)[0].strip()
toks = []
for w in text.split():
    if w == "—": toks[-1] += " —"
    else: toks.append(w)
def lufs(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?\d+\.\d+) LUFS", e)[-1])
sped = d / "voice_raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"atempo={tempo},silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse", str(sped)], check=True)
g = -16.0 - lufs(sped)
vo = d / "voice.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(sped), "-af", f"volume={g:.2f}dB,alimiter=limit=0.75:level=false:attack=1:release=50", "-ar", "48000", "-ac", "1", str(vo)], check=True)
with wave.open(str(vo)) as w:
    sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
dur = len(x) / sr
from faster_whisper import WhisperModel
a16 = np.interp(np.linspace(0, len(x) - 1, int(len(x) * 16000 / sr)), np.arange(len(x)), x).astype(np.float32)
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a16, language=__import__("os").environ.get("VLANG", "ru"), word_timestamps=True)
heard = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words if w.word.strip()]
norm = lambda w: re.sub(r"[^\w]", "", w.lower().replace("ё", "е").replace("ß", "ss"))
sm = difflib.SequenceMatcher(a=[norm(w) for w in toks], b=[norm(h["w"]) for h in heard], autojunk=False)
anchor = {}
for blk in sm.get_matching_blocks():
    for k in range(blk.size): anchor[blk.a + k] = heard[blk.b + k]
known = sorted(anchor); words = []
for k, sw in enumerate(toks):
    if k in anchor: words.append({"word": sw, "start": anchor[k]["s"], "end": anchor[k]["e"]}); continue
    prev = max([i for i in known if i < k], default=None); nxt = min([i for i in known if i > k], default=None)
    t0 = anchor[prev]["e"] if prev is not None else 0.0; t1 = anchor[nxt]["s"] if nxt is not None else heard[-1]["e"]
    a = k - (prev if prev is not None else -1); b = (nxt if nxt is not None else len(toks)) - (prev if prev is not None else -1)
    st = t0 + (t1 - t0) * (a - 1) / max(1, b - 1)
    words.append({"word": sw, "start": round(st, 3), "end": round(st + (t1 - t0) / max(1, b - 1), 3)})
(d / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
(d / "dur.json").write_text(json.dumps({"dur": round(dur, 2)}))
print(f"voice {dur:.2f}s, {len(toks)} tokens, aligned {len(anchor)} by text; heard: {' '.join(h['w'] for h in heard)[:300]}")
