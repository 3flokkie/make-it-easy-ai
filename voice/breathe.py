"""Dramatic pauses after alignment: insert silence before chosen lines of voice.wav and shift words/lines/cues.
Usage: breathe.py <dir> '{"61": 0.9, "62": 1.0, "end": 2.5}'   (line index → extra seconds before that line; "slow": {"61": 0.86} = tempo of one line, needs a cut before it and before the next line)
Always starts from the untouched copy in <dir>/dry/, so it can be run again with other numbers."""
import json, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
d = Path(sys.argv[1]); P = json.loads(sys.argv[2]); SLOW = {int(k): v for k, v in P.pop("slow", {}).items()}; dry = d / "dry"; F = ["voice.wav", "words.json", "lines.json", "cues.json", "meta.json"]
if not dry.exists(): dry.mkdir(); [shutil.copy(d / f, dry / f) for f in F]
with wave.open(str(dry / "voice.wav")) as w: sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
words, lines, cues, meta = (json.loads((dry / f).read_text(encoding="utf-8")) for f in F[1:])
cuts = []
for k, sec in P.items():
    if k == "end": continue
    i = int(k); a = max(0, lines[i - 1]["end"] - .12); b = lines[i]["start"] + .06; b = max(b, a + .1); h = int(.02 * sr)
    quiet = lambda b: min(range(int(a * sr), int(b * sr), h // 2), key=lambda p: float(np.mean(x[p:p + h] ** 2)) if len(x[p:p + h]) else 9e9) + h // 2
    level = lambda p: 20 * np.log10(np.sqrt(np.mean(x[p - h // 2:p + h // 2] ** 2)) / 32768 + 1e-9)
    pos = quiet(b)
    if level(pos) > -60: pos = quiet(b + .3)                          # the aligner put the line start inside the previous word
    if pos / sr > lines[i]["start"]: lines[i]["start"] = words[lines[i]["word"]]["start"] = round(pos / sr + .02, 3)
    lvl = 20 * np.log10(np.sqrt(np.mean(x[pos - h // 2:pos + h // 2] ** 2)) / 32768 + 1e-9); cuts.append((pos, sec, i)); print(f"line {i:2d} cut {pos / sr:7.2f}s  {lvl:6.1f} dB  +{sec}s  {lines[i]['text'][:50]}")
cuts.sort(); out, last = [], 0; f = int(.008 * sr); cur = None; grow = {}
def tempo(s, k):
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={k}", "-f", "f32le", "-"], input=(s / 32768).astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).copy() * 32768
for pos, sec, li in cuts:
    s = x[last:pos].copy()
    if cur in SLOW: n0 = len(s); s = tempo(s, SLOW[cur]); grow[cur] = ((len(s) - n0) / sr, last / sr, SLOW[cur])
    cur = li; s[-f:] *= np.linspace(1, 0, f); s[:f] *= np.linspace(0, 1, f) if last else 1; out += [s, np.zeros(int(sec * sr), np.float32)]; last = pos
s = x[last:].copy(); s[:f] *= np.linspace(0, 1, f); out += [s, np.zeros(int(P.get("end", 0) * sr), np.float32)]; y = np.concatenate(out)
line_word = {l["word"]: l["i"] for l in lines}
add_l = [sum(int(q * sr) / sr for _, q, i in cuts if i <= l["i"]) for l in lines]
for li, (dt, t0, k) in grow.items():                              # stretch the words of the slowed line, shift what follows
    for w in words[lines[li]["word"]:lines[li + 1]["word"]]: w["start"] = t0 + (w["start"] - t0) / k; w["end"] = t0 + (w["end"] - t0) / k
    lines[li]["start"] = t0 + (lines[li]["start"] - t0) / k; lines[li]["end"] = t0 + (lines[li]["end"] - t0) / k
    add_l = [a + (dt if j > li else 0) for j, a in enumerate(add_l)]
def line_of(w): return max(l["i"] for l in lines if l["word"] <= w)
for i, w in enumerate(words): a = add_l[line_of(i)]; w["start"] = round(w["start"] + a, 3); w["end"] = round(w["end"] + a, 3)
for l, a in zip(lines, add_l): l["start"] = round(l["start"] + a, 3); l["end"] = round(l["end"] + a, 3)
for c in cues: c["t"] = round(c["t"] + add_l[line_of(c["word"])], 3)
meta["duration"] = round(len(y) / sr, 3)
with wave.open(str(d / "voice.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(y, -32767, 32767).astype(np.int16).tobytes())
for n, o in zip(F[1:], (words, lines, cues, meta)): (d / n).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
print("duration", meta["duration"])
