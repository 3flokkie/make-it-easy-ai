"""One-command QA for a rendered reel: format, loudness, sound on the whole timeline, style numbers, contact sheet.
Usage: qa_reel.py <reel.mp4> [--silence a-b ...] [--size 1920x1080]   (default 1080x1920 = Shorts)   → exits non-zero on a hard failure."""
import argparse, json, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
def run(c): return subprocess.run(c, capture_output=True, text=True)

ap = argparse.ArgumentParser(); ap.add_argument("reel"); ap.add_argument("--silence", nargs="*", default=[]); ap.add_argument("--size", default="1080x1920"); a = ap.parse_args()
SW, SH = map(int, a.size.split("x")); long_form = SW > SH
sil = [tuple(map(float, r.split("-"))) for r in a.silence]
fails = []
p = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", a.reel]).stdout)
v = next(s for s in p["streams"] if s["codec_type"] == "video"); dur = float(p["format"]["duration"])
has_audio = any(s["codec_type"] == "audio" for s in p["streams"])
print(f"format: {v['width']}x{v['height']} @ {v['r_frame_rate']}, {dur:.1f}s, audio={'yes' if has_audio else 'NO'}")
if (v["width"], v["height"]) != (SW, SH): fails.append(f"not {a.size}")
if not has_audio: fails.append("no audio stream")
e = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.reel, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); P = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
print(f"loudness: {I} LUFS, peak {P} dBFS")
if abs(I + 14) > 1.0: fails.append(f"loudness {I} (target -14)")
if P > -1.0: fails.append(f"peak {P} dBFS (> -1)")
quiet, t = [], 0.0
while t < dur - 0.5:
    m = re.search(r"mean_volume: (-?[\d.]+) dB", run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(t), "-t", "2", "-i", a.reel, "-af", "volumedetect", "-f", "null", "-"]).stderr)
    db = float(m.group(1)) if m else -99
    if db < -45 and not any(s0 <= t + 1 <= s1 for s0, s1 in sil): quiet.append(f"{t:.0f}s")
    t += 2
print("sound on timeline:", "ok" if not quiet else f"MISSING at {', '.join(quiet)}")
if quiet: fails.append("sound missing")
m = run([sys.executable, str(HERE / "measure_reel.py"), a.reel, "reel"]).stdout
print("style:", m.strip()[:400])
sheet = Path(a.reel).with_suffix(".sheet.png")
run(["ffmpeg", "-v", "error", "-y", "-i", a.reel, "-vf", f"fps=1/{max(3, int(dur / 24))},scale=320:180,tile=6x4:padding=4:margin=4" if long_form else "fps=1/3,scale=180:320,tile=8x3:padding=4:margin=4", "-frames:v", "1", str(sheet)])
print("contact sheet:", sheet)
print("RESULT:", "PASS" if not fails else "FAIL → " + "; ".join(fails))
sys.exit(1 if fails else 0)
