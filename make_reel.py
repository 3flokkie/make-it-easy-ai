"""One command from spec to a checked reel.
Usage: make_reel.py <reel> [--lang ru|en|de] [--localsync NN] [--azure-queue]
  <reel> = folder in video-engine/public with spec.json (+ script.md, worlds.json for missing assets).
Steps (each skipped when its output exists): voice → worlds → typecheck → render → master audio → QA → previews.
Publishing is opt-in: --localsync copies the final to WelcomeScreen_LocalSync, --azure-queue uploads it to the
Azure posting queue (only do that with the owner's OK for this video)."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VE, SC = ROOT / "video-engine", ROOT / "scripts"
PY = str(SC / ".venv" / "bin" / "python")
LOCALSYNC = Path.home() / "Library/CloudStorage/GoogleDrive-syrotaoleksandr2@gmail.com/Мой диск/WelcomeScreen_LocalSync"
PREVIEW = Path.home() / "Movies" / "drawn_preview"
AZ = ("azureuser@4.233.101.138", str(Path.home() / ".ssh" / "makeiteasy_key988.pem"))
QUEUE = {"ru": "queue", "en": "queue_en", "de": "queue_de"}

def step(name, cmd, cwd=None):
    print(f"\n▶ {name}: {' '.join(map(str, cmd))[:160]}")
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode:
        sys.exit(f"✖ {name} failed (exit {r.returncode})")

ap = argparse.ArgumentParser()
ap.add_argument("reel"); ap.add_argument("--lang", default="ru")
ap.add_argument("--localsync", metavar="NN", help="number prefix for LocalSync file name, e.g. 24")
ap.add_argument("--azure-queue", action="store_true")
a = ap.parse_args()
pub = VE / "public"; rd = pub / a.reel
spec = json.loads((rd / "spec.json").read_text(encoding="utf-8"))

# 1. voice + words
voice, words = pub / spec["voice"], pub / spec["words"]
if not voice.exists() or not words.exists():
    step("voice (Charon one take)", [PY, str(SC / "voice/one_take.py"), str(rd / "script.md"), str(rd), "Charon", a.lang])
    for src, dst in ((rd / "voice.wav", voice), (rd / "words.json", words)):
        if src != dst and src.exists(): shutil.copy(src, dst)

# 2. worlds
wdir = pub / spec["dir"]; prompts = json.loads((rd / "worlds.json").read_text(encoding="utf-8")) if (rd / "worlds.json").exists() else {}
for w in sorted({s["world"] for s in spec["shots"]}):
    if not (wdir / f"{w}.png").exists():
        if w not in prompts: sys.exit(f"✖ world {w} missing and no prompt in worlds.json")
        args = [PY, str(SC / "sprites/gen_toon_world.py"), str(wdir / f"{w}.png"), prompts[w]["prompt"]]
        if prompts[w].get("ref"): args.append(str(wdir / prompts[w]["ref"]))
        step(f"world {w}", args)

# 3–4. typecheck + render
step("typecheck", ["npm", "run", "-s", "typecheck"], cwd=VE)
raw = VE / "out" / f"{a.reel}_{a.lang}.mp4"
step("render", ["npx", "remotion", "render", "src/entry-flat.ts", "SpecReel", str(raw), "--concurrency=2",
                f"--props={json.dumps({'specPath': f'{a.reel}/spec.json', 'lang': a.lang})}"], cwd=VE)

# 5–6. master + QA
master = VE / "out" / f"{a.reel}_{a.lang}_master.mp4"
sil = [f"{x}-{y}" for x, y in spec.get("silences", [])]
step("master audio", [PY, str(SC / "style/master_audio.py"), str(raw), str(master)] + (["--silence", *sil] if sil else []))
step("QA", [PY, str(SC / "style/qa_reel.py"), str(master)] + (["--silence", *sil] if sil else []))

# 7. previews
PREVIEW.mkdir(parents=True, exist_ok=True)
shutil.copy(master, PREVIEW / master.name)
phone = PREVIEW / master.name.replace("_master.mp4", "_phone.mp4")
step("phone copy", ["ffmpeg", "-v", "error", "-y", "-i", str(master), "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
                    "-preset", "fast", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(phone)])
print(f"\n✅ ready: {master}\n   preview: {phone}")

# 8. opt-in delivery
if a.localsync:
    dst = LOCALSYNC / f"{a.localsync}_{a.reel}_{a.lang}_60fps.mp4"; shutil.copy(master, dst); print(f"📁 LocalSync: {dst}")
if a.azure_queue:
    host, key = AZ
    step("azure queue", ["scp", "-i", key, "-o", "StrictHostKeyChecking=accept-new", str(master), f"{host}:app/{QUEUE[a.lang]}/{a.reel}_{a.lang}.mp4"])
    print(f"📤 queued on Azure: {QUEUE[a.lang]} (posted by cron at 08/14/20 CET)")
