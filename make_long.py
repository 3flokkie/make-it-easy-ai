"""«Was dann?» long-form: one command from script.md to a checked chapter film (16:9, 30 fps).
Usage: make_long.py <story_dir> <chapter> [--take rec.wav] [--revoice] [--stills] [--from-step render] [--frames a-b]
  <story_dir> = folder in video-engine/public (e.g. was_dann/pilot) with script.md and chN/story.src.json.
Steps (each skipped when its output exists, unless forced):
  voice   scripts/voice/long_voice.py → chN/voice.wav, words.json, cues.json   (Piper DE placeholder or --take)
  story   chN/story.src.json → chN/story.json: "@phrase" / "@phrase+0.4" times → "w:N" (searched forward, so a new
          take never needs a hand re-timing)
  stills  one PNG per shot (mid-shot) + contact sheet → chN/stills/  (director's gate before the full render)
  render  npx remotion render LongStory (via ~/tools/heavy.sh B, one heavy job at a time)
  master  scripts/style/master_audio.py (-14 LUFS, TP -1.5) → out/<name>_master.mp4
  qa      scripts/style/qa_reel.py --size 1920x1080
Nothing is published from here: uploads go through the server queue with the producer's OK only."""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VE, SC = ROOT / "video-engine", ROOT / "scripts"
PY = str(SC / ".venv" / "bin" / "python")
HEAVY = str(Path.home() / "tools" / "heavy.sh")
PREVIEW = Path.home() / "Movies" / "drawn_preview"

def step(name, cmd, cwd=None, heavy=False):
    if heavy: cmd = [HEAVY, "B", *map(str, cmd)]
    print(f"\n▶ {name}: {' '.join(map(str, cmd))[:180]}", flush=True)
    r = subprocess.run(list(map(str, cmd)), cwd=cwd)
    if r.returncode: sys.exit(f"✖ {name} failed (exit {r.returncode})")

ap = argparse.ArgumentParser()
ap.add_argument("story"); ap.add_argument("chapter", type=int)
ap.add_argument("--take"); ap.add_argument("--revoice", action="store_true")
ap.add_argument("--stills", action="store_true", help="only render the stills + contact sheet")
ap.add_argument("--from-step", choices=["voice", "story", "render", "master", "qa"], default=None)
ap.add_argument("--frames", help="render only a frame range a-b (test)")
a = ap.parse_args()
pub = VE / "public"; sd = pub / a.story; cd = sd / f"ch{a.chapter}"; cd.mkdir(parents=True, exist_ok=True)
rel = lambda p: str(p.relative_to(pub))
order = ["voice", "story", "render", "master", "qa"]
force = lambda s: a.from_step is not None and order.index(s) >= order.index(a.from_step)

# 1. voice
if a.revoice or force("voice") or not (cd / "words.json").exists():
    cmd = [PY, SC / "voice/long_voice.py", sd / "script.md", a.chapter, cd] + (["--take", a.take] if a.take else [])
    step("voice", cmd, heavy=True)

# 2. story: resolve "@phrase(+o)" against the script words, forward-only
words = json.loads((cd / "words.json").read_text(encoding="utf-8"))
norm = lambda t: re.sub(r"[^\wäöüß]", "", t.lower())
W = [norm(w["word"]) for w in words]
def find(phrase, start):
    toks = [norm(x) for x in phrase.split() if norm(x)]
    for i in range(start, len(W) - len(toks) + 1):
        if W[i:i + len(toks)] == toks: return i
    if start > 0: return find(phrase, 0)            # inner times may point back (e.g. a voice note that started earlier)
    raise SystemExit(f"✖ phrase not found: «{phrase}»")
def resolve(obj, start):
    """walk a shot; '@…' strings become 'w:N(+o)'; returns the shot with times resolved"""
    if isinstance(obj, str) and obj.startswith("@"):
        m = re.match(r"^@(.*?)([+-]\d+(?:\.\d+)?)?$", obj)
        return f"w:{find(m.group(1), start)}{m.group(2) or ''}"
    if isinstance(obj, list): return [resolve(x, start) for x in obj]
    if isinstance(obj, dict): return {k: resolve(v, start) for k, v in obj.items()}
    return obj
src = json.loads((cd / "story.src.json").read_text(encoding="utf-8"))
# 2a. dramatic pauses: "pauses": [{"after": "@phrase", "sec": 1.2}] → silence spliced into the voice after that phrase,
#     words/cues shifted (voice_p.wav, words_p.json, cues_p.json); shots then get real air instead of a 1 s flash
voice_f, words_f, cues_f = cd / "voice.wav", cd / "words.json", cd / "cues.json"
def quietest(lo, hi, win=0.03):
    """the quietest 30 ms point of voice.wav between lo and hi (Piper's sentence gap), so a splice never cuts a word"""
    import wave, numpy as np
    with wave.open(str(cd / "voice.wav")) as wf:
        sr = wf.getframerate(); wf.setpos(int(lo * sr)); n = int((hi - lo) * sr)
        x = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32)
    hop = int(win * sr); rms = [float(np.sqrt(np.mean(x[k:k + hop] ** 2) + 1e-9)) for k in range(0, max(1, len(x) - hop), hop)]
    db = 20 * np.log10(np.array(rms) / 32768 + 1e-9); quiet = db <= db.min() + 6     # centre of the longest quiet run
    best, run, bs = (0, 0), 0, 0
    for k, q in enumerate(quiet):
        if q: run = run + 1 if run else 1; bs = k - run + 1
        else: run = 0
        if run > best[1]: best = (bs, run)
    return round(lo + (best[0] + best[1] / 2) * win, 3)
if src.get("pauses"):
    cues = json.loads(cues_f.read_text(encoding="utf-8")); ins = []
    for pz in src["pauses"]:
        ph = pz["after"].lstrip("@"); i = find(ph, 0) + len([x for x in ph.split() if norm(x)]) - 1
        # splice in the gap just before the NEXT word: whisper's word.end is early and cuts the consonant tail
        nxt = words[i + 1]["start"] if i + 1 < len(words) else words[i]["end"] + 0.4
        lo, hi = (words[i]["start"] + words[i]["end"]) / 2, max(nxt + 0.25, words[i]["end"] + 0.5)   # whisper often stretches word.end over the gap
        ins.append((quietest(lo, hi), float(pz["sec"])))
    ins.sort()
    def sh_t(t): return t + sum(d for (at, d) in ins if at <= t + 1e-6)
    for w in words: w["start"], w["end"] = round(sh_t(w["start"]), 3), round(sh_t(w["end"]), 3)
    for c in cues:
        if "t" in c: c["t"] = round(sh_t(c["t"]), 3)
    words_f, cues_f, voice_f = cd / "words_p.json", cd / "cues_p.json", cd / "voice_p.wav"
    words_f.write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    cues_f.write_text(json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    cuts = [0.0] + [at for at, _ in ins]; parts, fc = [], []
    for k, at in enumerate(cuts):
        end = cuts[k + 1] if k + 1 < len(cuts) else None
        fc.append(f"[0:a]atrim=start={at}" + (f":end={end}" if end else "") + f",asetpts=PTS-STARTPTS[s{k}]"); parts.append(f"[s{k}]")
        if k < len(ins): fc.append(f"anullsrc=r=24000:cl=mono,atrim=duration={ins[k][1]}[z{k}]"); parts.append(f"[z{k}]")
    fc.append("".join(parts) + f"concat=n={len(parts)}:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cd / "voice.wav"), "-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "24000", "-ac", "1", str(voice_f)], check=True)
    print(f"▶ pauses: {len(ins)} spliced (+{sum(d for _, d in ins):.1f} s)")

cursor, shots = 0, []
for sh in src["shots"]:
    f = sh["from"]
    if isinstance(f, str) and f.startswith("@"):
        m = re.match(r"^@(.*?)([+-]\d+(?:\.\d+)?)?$", f); cursor = find(m.group(1), cursor)
    shots.append(resolve(sh, cursor))
# 2b'. pacing (producer 18.12: «a new picture every 3–6 s»): long shots are cut at sentence starts into
#      alternating framings of the same set (punch-in / slide), unless they carry timed inserts or numeric moves
def wt(v):
    if isinstance(v, (int, float)): return None
    m = re.match(r"w:(\d+)([+-][\d.]+)?", v); return words[int(m.group(1))]["start"] + float(m.group(2) or 0)
mx = src.get("max_shot")
if mx:
    out = []
    for i, sh in enumerate(shots):
        t0 = wt(sh["from"]); b = wt(shots[i + 1]["from"]) if i + 1 < len(shots) else words[-1]["end"] + src.get("tail", 2)
        timed = [q for q in sh.get("inserts", []) if q.get("kind") not in ("label", "tracker")]
        moves = any(isinstance(k.get("at"), (int, float)) and k.get("at") for ac in sh.get("actors", []) for k in ac.get("move", []))
        if t0 is None or b is None or b - t0 <= mx * 1.4 or timed or moves or sh.get("nosplit") or "to" in sh:
            out.append(sh); continue
        cuts, last = [], t0
        for k, w in enumerate(words):
            if w["start"] <= last + mx * 0.75 or w["start"] >= b - mx * 0.6: continue
            prev = words[k - 1]["word"] if k else ""
            if re.search(r"[.!?:;,…\"“]$", prev) or w["start"] - last >= mx * 1.3:
                cuts.append(k); last = w["start"]
        base = sh.get("cam", {}); z = base.get("z", [1, 1]); x = base.get("x", [0, 0]); y = base.get("y", [0, 0])
        out.append(sh)
        for n, k in enumerate(cuts):
            v = dict(sh); v["from"] = f"w:{k}"; v["note"] = f"{sh.get('note', '')} /{n + 1}"
            v["inserts"] = [q for q in sh.get("inserts", []) if q.get("kind") == "label" and False]
            f = 1.28 if n % 2 == 0 else 1.1; dx = (70 if n % 3 == 0 else -70)
            v["cam"] = {**base, "z": [z[0] * f, z[-1] * f * 1.02], "x": [x[0] + dx, x[-1] + dx * 1.3], "y": [y[0] - 30, y[-1] - 30]}
            out.append(v)
    print(f"▶ pacing: {len(shots)} → {len(out)} shots (max_shot {mx} s)"); shots = out

story = {**src, "shots": shots, "voice": rel(voice_f), "words": rel(words_f), "cues": rel(cues_f),
         "sfx": resolve(src.get("sfx", []), 0), "music": resolve(src.get("music", []), 0)}
(cd / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"▶ story: {len(shots)} shots → {rel(cd / 'story.json')}")

name = f"{a.story.replace('/', '_')}_ch{a.chapter}"
props = json.dumps({"storyPath": rel(cd / "story.json")})

# 2b. stills: one frame per shot at 55 % of its span
if a.stills:
    meta = json.loads((cd / "meta.json").read_text()); head = src.get("head", 0)
    t = lambda v: (v if isinstance(v, (int, float)) else words[int(re.match(r"w:(\d+)", v).group(1))]["start"] + float((re.search(r"([+-][\d.]+)$", v) or [0, 0])[1])) + head
    sdir = cd / "stills"; sdir.mkdir(exist_ok=True)
    fresh = max(f.stat().st_mtime for f in [cd / "story.src.json", cd / "words.json", *(VE / "src/flat").glob("*.tsx")])   # older stills are stale
    for old in sdir.glob("s??.png"):
        if int(old.stem[1:]) >= len(shots): old.unlink()          # left over from a longer cut
    end = head + max(meta["duration"], words[-1]["end"]) + src.get("tail", 2.0)
    for i, sh in enumerate(shots):
        t0 = t(sh["from"]); t1 = t(sh["to"]) if "to" in sh else (t(shots[i + 1]["from"]) if i + 1 < len(shots) else end)
        fr = int((t0 + 0.55 * (t1 - t0)) * 30)
        out = sdir / f"s{i:02d}.png"
        if not out.exists() or out.stat().st_mtime < fresh:
            step(f"still {i}", ["npx", "remotion", "still", "src/entry-flat.ts", "LongStory", out, f"--frame={fr}", f"--props={props}", "--scale=0.5"], cwd=VE)
    step("contact sheet", ["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", str(sdir / "s??.png"), "-vf", "scale=480:-1,tile=7x10:padding=6", "-frames:v", "1", sdir / "sheet.png"])
    print(f"✅ stills: {sdir}/sheet.png"); sys.exit(0)

# 3. render
raw = VE / "out" / f"{name}.mp4"
if force("render") or a.frames or not raw.exists():
    cmd = ["npx", "remotion", "render", "src/entry-flat.ts", "LongStory", raw, "--concurrency=2", f"--props={props}", "--crf=18"]
    if a.frames: cmd.append(f"--frames={a.frames}")
    step("render", cmd, cwd=VE, heavy=True)
if a.frames: print(f"✅ test range: {raw}"); sys.exit(0)

# 4–5. master + QA
master = VE / "out" / f"{name}_master.mp4"
if force("master") or not master.exists():
    step("master audio", [PY, SC / "style/master_audio.py", raw, master])
step("QA", [PY, SC / "style/qa_reel.py", master, "--size", "1920x1080"])

PREVIEW.mkdir(parents=True, exist_ok=True); shutil.copy(master, PREVIEW / master.name)
print(f"\n✅ ready: {master}\n   preview: {PREVIEW / master.name}")
