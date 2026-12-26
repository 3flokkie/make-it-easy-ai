# Bundles and renders Remotion sources on the Colab VM. job.json: {entry, comp, out, remotion, react, props?, frames?, extra?}; result: /content/out.zip
import json, os, subprocess, time, shutil
J = json.load(open("/content/job.json")); os.makedirs("/content/out", exist_ok=True); n = os.cpu_count(); T = time.time()
json.dump(J.get("props", {}), open("/content/rm/props.json", "w")); fr = f"--frames={J['frames']}" if J.get("frames") else ""
c = f"cd /content/rm && npx remotion render {J['entry']} {J['comp']} /content/out/{J['out']} --props=props.json --codec=h264 --crf=15 --image-format=jpeg --jpeg-quality=96 --concurrency={max(1, n)} --timeout=120000 --public-dir=public --log=warn {fr} {J.get('extra', '')}"
r = subprocess.run(c, shell=True, stdin=subprocess.DEVNULL, capture_output=True, text=True); print((r.stdout + r.stderr)[-1500:]); print("render", r.returncode, round(time.time() - T), "s on", n, "cores", flush=True)
shutil.make_archive("/content/out", "zip", "/content/out"); raise SystemExit(r.returncode)
