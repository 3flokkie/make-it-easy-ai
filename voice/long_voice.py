"""Long-form voice for one chapter of a «Was dann?» script: synthesise (Piper DE placeholder) or take a recorded wav,
level it, then word timings with faster-whisper mapped back onto the SCRIPT words (captions keep script spelling).
Usage: long_voice.py <script.md> <chapter-no> <out_dir> [--take rec.wav] [--model small] [--speed 1.0]
Script format: voice text under '## Text für die Stimme', chapters as '## Kapitel N — …', lines in '(…)' are picture
cues (not spoken). Writes voice.wav, words.json [{word,start,end}], cues.json [{i,text,word,t}], lines.json."""
import argparse, difflib, json, re, subprocess, wave
from pathlib import Path
import numpy as np

PIPER = Path.home() / "tools/piper"
ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("chapter", type=int); ap.add_argument("out")
ap.add_argument("--take", help="recorded wav of this chapter (the producer's voice) instead of Piper")
ap.add_argument("--model", default="small"); ap.add_argument("--speed", type=float, default=1.0)
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

# ---- parse the chapter: spoken lines + cues anchored to the next spoken word
md = Path(a.script).read_text(encoding="utf-8").split("## Text für die Stimme", 1)[1]
chs = re.split(r"\n## Kapitel (\d+)[^\n]*", md)
body = dict((int(chs[i]), chs[i + 1]) for i in range(1, len(chs), 2))[a.chapter]
lines, cues, nw = [], [], 0
for raw in body.splitlines():
    s = raw.strip()
    if not s: continue
    if s.startswith("("):
        cues.append({"i": len(cues), "text": s.strip("()"), "word": nw}); continue
    lines.append({"i": len(lines), "text": s, "word": nw}); nw += len(s.split())
script_words = [w for l in lines for w in l["text"].split()]
print(f"chapter {a.chapter}: {len(lines)} lines, {len(script_words)} words, {len(cues)} cues")

def lufs(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?\d+\.\d+) LUFS", e)[-1])

# ---- voice
raw = out / "voice_raw.wav"
if a.take:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.take, "-ac", "1", "-ar", "24000", str(raw)], check=True)
else:
    # one script line per input line; Piper puts sentence_silence between sentences
    txt = "\n".join(l["text"].replace("„", "\"").replace("“", "\"").replace("…", "...") for l in lines)
    subprocess.run([str(PIPER / "venv/bin/piper"), "-m", str(PIPER / "de_DE-thorsten-high.onnx"), "-f", str(raw),
                    "--sentence-silence", "0.45", "--length-scale", str(round(1.0 / a.speed, 3))], input=txt, text=True, check=True)
g = -16.0 - lufs(raw)
voice = out / "voice.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                f"volume={g:.2f}dB,alimiter=limit=0.75:level=false:attack=1:release=50", "-ar", "24000", "-ac", "1", str(voice)], check=True)
with wave.open(str(voice)) as w:
    sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
dur = len(x) / sr
print(f"voice {dur:.1f}s = {dur / 60:.2f} min, {len(script_words) / dur * 60:.0f} wpm")

# ---- timings: whisper words → script words by text, gaps interpolated
from faster_whisper import WhisperModel
x16 = np.interp(np.linspace(0, len(x) - 1, int(len(x) * 16000 / sr)), np.arange(len(x)), x).astype(np.float32)
segs, _ = WhisperModel(a.model, device="cpu", compute_type="int8").transcribe(x16, language="de", word_timestamps=True)
heard = [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in (s.words or []) if w.word.strip()]
norm = lambda t: re.sub(r"[^\wäöüß]", "", t.lower())
sm = difflib.SequenceMatcher(a=[norm(w) for w in script_words], b=[norm(h["w"]) for h in heard], autojunk=False)
anchor = {}
for blk in sm.get_matching_blocks():
    for k in range(blk.size): anchor[blk.a + k] = heard[blk.b + k]
known = sorted(anchor)
words = []
for k, sw in enumerate(script_words):
    if k in anchor:
        words.append({"word": sw, "start": round(anchor[k]["s"], 3), "end": round(anchor[k]["e"], 3)}); continue
    prev = max([i for i in known if i < k], default=None); nxt = min([i for i in known if i > k], default=None)
    t0 = anchor[prev]["e"] if prev is not None else 0.0
    t1 = anchor[nxt]["s"] if nxt is not None else dur
    lo = prev if prev is not None else -1; hi = nxt if nxt is not None else len(script_words)
    step = (t1 - t0) / max(1, hi - lo - 1); st = t0 + step * (k - lo - 1)
    words.append({"word": sw, "start": round(st, 3), "end": round(st + step, 3)})
print(f"aligned {len(anchor)}/{len(script_words)} words by text ({100 * len(anchor) / len(script_words):.0f} %), rest interpolated")
for c in cues: c["t"] = words[min(c["word"], len(words) - 1)]["start"] if c["word"] < len(words) else round(dur, 3)
for l in lines:
    n = len(l["text"].split()); l["start"] = words[l["word"]]["start"]; l["end"] = words[l["word"] + n - 1]["end"]
for name, obj in (("words", words), ("cues", cues), ("lines", lines)):
    (out / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "meta.json").write_text(json.dumps({"duration": round(dur, 3), "words": len(script_words), "aligned": len(anchor)}), encoding="utf-8")
raw.unlink(missing_ok=True)
for c in cues: print(f"cue {c['i']:2d} @ {c['t']:7.2f}s  {c['text'][:70]}")
