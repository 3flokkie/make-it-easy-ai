"""Checked Qwen3-TTS voice (Voicebox app, local, free) for one chapter: whole beats of 1-4 script lines per call (better flow than
single sentences), whisper medium listens to every take, unclean beats are spoken again with a new seed, the best take wins.
The two models never sit in RAM together (8 GB): all speaking first, unload, then all listening in a subprocess.
Usage: qwen_takes.py <script.md> <chapter> <out_dir> [--profile ID] [--rounds 3] [--only 0,1]
Resumable: out_dir/qwen/BB_<hash>_<seed>.wav + takes.json. Writes take.wav → long_voice.py --take take.wav.
say.json {"script spelling": "spelling for the voice"} works as in long_takes.py (captions keep the script text)."""
import argparse, difflib, hashlib, json, re, subprocess, sys, time, urllib.request as u, wave
from pathlib import Path
import numpy as np
API = "http://127.0.0.1:17493"; SR = 24000
ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("chapter", type=int); ap.add_argument("out")
ap.add_argument("--profile", default="f861308f-ec92-4c17-89fc-9d93f0b95a0c")      # «Thorsten CC0 neutral»
ap.add_argument("--rounds", type=int, default=3); ap.add_argument("--max-chars", type=int, default=240)
ap.add_argument("--only"); ap.add_argument("--hear", help="internal: json list of wavs to transcribe")
a = ap.parse_args()

def load(f, sr):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)
if a.hear:                                                  # child process: whisper only
    from faster_whisper import WhisperModel
    M = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
    for f in json.loads(a.hear):
        t = " ".join(s.text.strip() for s in M.transcribe(load(f, 16000), language="de", condition_on_previous_text=False)[0])
        print("HEARD\t" + f + "\t" + t, flush=True)
    sys.exit()

out = Path(a.out); qd = out / "qwen"; qd.mkdir(parents=True, exist_ok=True)
say_f = out / "say.json"; SAY = json.loads(say_f.read_text(encoding="utf-8")) if say_f.exists() else {}
md = Path(a.script).read_text(encoding="utf-8").split("## Text für die Stimme", 1)[1]
chs = re.split(r"\n## Kapitel (\d+)[^\n]*", md)
body = dict((int(chs[i]), chs[i + 1]) for i in range(1, len(chs), 2))[a.chapter]
beats, fresh = [], True                                     # {"t": text, "scene": starts a new scene}
for s in (x.strip() for x in body.splitlines()):
    if not s: continue
    if s.startswith("("): fresh = True; continue
    if fresh or len(beats[-1]["t"]) + len(s) > a.max_chars: beats.append({"t": s, "scene": fresh})
    else: beats[-1]["t"] += " " + s
    fresh = False
only = {int(x) for x in a.only.split(",")} if a.only else set(range(len(beats)))
print(len(beats), "beats,", sum(len(b["t"]) for b in beats), "chars", flush=True)

NUM = {"zweitausendsechs": "2006", "sechsundzwanzig": "26", "hundertneunzehnte": "119", "zwanzig": "20", "vierzig": "40", "neun": "9", "sechs": "6", "vierte": "4", "einundvierzig": "41",
       "neunzehnhundertachtundfünfzig": "1958", "achtundsechzig": "68", "vierundzwanzigste": "24", "neunzehn": "19", "dreißig": "30", "tausend": "1000", "fünften": "5", "fünfter": "5", "fünf": "5", "sechsten": "6", "sieben": "7", "zwei": "2", "drei": "3", "vier": "4"}
def norm(t):
    t = t.lower()
    for k in sorted(NUM, key=len, reverse=True): t = re.sub(rf"\b{k}\b", NUM[k], t)
    return re.sub(r"[^\wäöüß]", "", t).replace("ß", "ss")
def spoken(t):
    for k in sorted(SAY, key=len, reverse=True): t = t.replace(k, SAY[k])
    return t.replace("„", '"').replace("“", '"')
def req(path, obj=None):
    d = json.dumps(obj).encode() if obj is not None else None
    return u.urlopen(u.Request(API + path, d, {"Content-Type": "application/json"}), timeout=60).read()
def status(gid):
    try: return json.loads(subprocess.run(["curl", "-s", "-m", "5", f"{API}/history/{gid}"], capture_output=True, text=True).stdout)
    except ValueError: return {}
def speak(text, seed, f):
    t0 = time.time()
    gid = json.loads(req("/generate", {"profile_id": a.profile, "text": text, "language": "de", "seed": seed, "engine": "qwen", "model_size": "1.7B"}))["id"]
    while True:
        st = status(gid)
        if st.get("status") == "completed": break
        if st.get("status") in ("failed", "error") or time.time() - t0 > 1200: raise SystemExit(f"generation {gid}: {st.get('status')} {st.get('error')}")
        time.sleep(4)
    tmp = f.with_suffix(".tmp"); tmp.write_bytes(req(f"/audio/{gid}")); tmp.rename(f)
    return round(time.time() - t0)

cache_f = out / "qwen_takes.json"; cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
def file(i, r): return qd / f"{i:02d}_{hashlib.md5((a.profile + spoken(beats[i]['t'])).encode()).hexdigest()[:8]}_{7 + r}.wav"
def score(i, f):
    h = cache[f.name]["h"]; return difflib.SequenceMatcher(None, norm(beats[i]["t"]), norm(h), autojunk=False).ratio()
def best(i):
    fs = [f for r in range(20) if (f := file(i, r)).exists() and f.name in cache]
    return max(((score(i, f), f) for f in fs), key=lambda p: p[0], default=(0, None))
for r in range(a.rounds):
    todo = [i for i in sorted(only) if best(i)[0] < .985 and not (file(i, r).exists() and file(i, r).name in cache)]
    if not todo: continue
    print(f"round {r}: {len(todo)} beats", flush=True)
    for i in todo:
        if not file(i, r).exists(): print(f"  {i:2d} {speak(spoken(beats[i]['t']), 7 + r, file(i, r)):4d}s  {beats[i]['t'][:60]}", flush=True)
    try: req("/models/unload", {})
    except Exception as e: print("unload:", e, flush=True)
    p = subprocess.Popen([sys.executable, __file__, a.script, str(a.chapter), a.out, "--hear", json.dumps([str(file(i, r)) for i in todo])], stdout=subprocess.PIPE, text=True)
    for ln in p.stdout:
        if ln.startswith("HEARD\t"):
            _, f, h = ln.rstrip("\n").split("\t", 2); cache[Path(f).name] = {"h": h}
            cache_f.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    if p.wait(): raise SystemExit("whisper failed")

audio, bad = [], []
for i in sorted(only):
    s, f = best(i); x = load(f, SR)
    loud = np.where(np.abs(x) > .01)[0]; x = x[max(0, loud[0] - int(.03 * SR)):loud[-1] + int(.12 * SR)]
    rms = np.sqrt(np.mean(x[np.abs(x) > .01] ** 2)); x = x * (.12 / rms)          # equal loudness from beat to beat
    nxt = beats[i + 1]["scene"] if i + 1 < len(beats) else True
    audio += [x, np.zeros(int((.95 if nxt else .6) * SR), np.float32)]
    print(f"{i:2d} {s:.3f} {len(x) / SR:5.1f}s {len(beats[i]['t']) / (len(x) / SR):4.1f} chars/s  {f.name}", flush=True)
    if s < .985: bad.append((i, s, beats[i]["t"], cache[f.name]["h"]))
x = np.concatenate(audio)
with wave.open(str(out / "take.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -.99, .99) * 32767).astype(np.int16).tobytes())
print(f"\ntake.wav {len(x) / SR:.1f}s; {len(bad)} beats not clean:")
for i, s, t, h in bad: print(f"  {i} {s:.3f}\n     script: {t}\n     heard:  {h}")
