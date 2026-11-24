"""Master a rendered reel's audio safely: two-pass loudnorm (-14 LUFS, TP -1.5), optional hard silences,
then VERIFY the whole timeline (every 2 s must have sound except declared silences) — fails loudly otherwise.
Usage: master_audio.py <in.mp4> <out.mp4> [--silence 53.47-53.98 ...] [--min-db -45]"""
import argparse, json, re, subprocess, sys

def run(cmd): return subprocess.run(cmd, capture_output=True, text=True)

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--silence", nargs="*", default=[], help="ranges a-b in seconds that must be silent")
ap.add_argument("--min-db", type=float, default=-45.0, help="any 2 s window quieter than this (outside silences) = error")
a = ap.parse_args()
sil = [tuple(map(float, r.split("-"))) for r in a.silence]

meas = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.inp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr
j = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
chain = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
         f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
if sil:  # volume expression mutes ONLY inside the ranges (never use afade here: afade in/out mutes everything before/after)
    cond = "+".join(f"between(t,{s0},{s1})" for s0, s1 in sil)
    chain += f",volume='if({cond},0,1)':eval=frame"
chain += ",alimiter=limit=0.84:level=false:attack=1:release=50"
r = run(["ffmpeg", "-v", "error", "-y", "-i", a.inp, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", chain,
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", a.out])
if r.returncode: sys.exit("ffmpeg failed: " + r.stderr[-400:])

dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.out]).stdout)
errs, t = [], 0.0
while t < dur - 0.5:
    w = min(2.0, dur - t)
    inside = any(s0 <= t + w / 2 <= s1 for s0, s1 in sil)
    m = re.search(r"mean_volume: (-?[\d.]+) dB", run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(t), "-t", str(w), "-i", a.out, "-af", "volumedetect", "-f", "null", "-"]).stderr)
    db = float(m.group(1)) if m else -99.0
    if not inside and db < a.min_db: errs.append(f"{t:5.1f}s {db:.1f} dB")
    t += 2.0
summ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.out, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", summ); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", summ)
print(f"master: {I[-1] if I else '?'} LUFS, peak {P[-1] if P else '?'} dBFS, {dur:.1f}s")
if errs:
    sys.exit("❌ SOUND MISSING at: " + ", ".join(errs))
print("✅ sound present across the whole timeline")
