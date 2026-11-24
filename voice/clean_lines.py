"""Tighten and level TTS lines: trim edge silence, shorten long inner pauses, equal loudness.
Usage: clean_lines.py <dir>   (keeps originals as line_<i>_raw.wav, rewrites line_<i>.wav and lines.json durations)"""
import json, re, shutil, subprocess, sys, wave
from pathlib import Path

TARGET = -16.0  # LUFS per line before final mix normalisation
SIL = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03:"
       "stop_periods=-1:stop_duration=0.22:stop_threshold=-45dB:stop_silence=0.14")

def lufs(p):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", out)
    return float(m[-1])

d = Path(sys.argv[1])
lines = json.loads((d / "lines.json").read_text(encoding="utf-8"))
for l in lines:
    p = d / f"line_{l['i']}.wav"; raw = d / f"line_{l['i']}_raw.wav"
    if not raw.exists():
        shutil.copy(p, raw)
    tmp = d / f"_tmp_{l['i']}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", SIL, str(tmp)], check=True)
    gain = TARGET - lufs(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false",
                    "-ar", "24000", "-ac", "1", str(p)], check=True)
    tmp.unlink()
    with wave.open(str(p)) as w:
        new = w.getnframes() / w.getframerate()
    print(f"line {l['i']}: {l['dur']:.2f}s -> {new:.2f}s, gain {gain:+.1f} dB, now {lufs(p):.1f} LUFS")
    l["dur"] = round(new, 3)
(d / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=2), encoding="utf-8")
print("total speech", round(sum(l["dur"] for l in lines), 2), "s")
