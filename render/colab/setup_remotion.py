# Remotion on the Colab VM: node, the CLI in the version of the Mac, headless Chromium. Every step is silent and has a time limit. Use: SETUP=<this file> go.sh <job dir>
import subprocess, time, os, json
os.environ["DEBIAN_FRONTEND"] = "noninteractive"; T0 = time.time(); J = json.load(open("/content/job.json"))
def st(n, c, to):
    t = time.time(); r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=to, stdin=subprocess.DEVNULL); print(n, "ok" if r.returncode == 0 else "FAILED " + (r.stdout + r.stderr)[-600:], round(time.time() - t, 1), "s", flush=True); return r
print(st("machine", "nvidia-smi --query-gpu=name --format=csv,noheader; nproc; free -g | sed -n 2p; node --version", 20).stdout, flush=True)
if subprocess.run("node -e 'process.exit(+process.versions.node.split(\".\")[0] >= 18 ? 0 : 1)'", shell=True).returncode: st("node", "curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get -qq install -y nodejs", 240)
st("apt", "apt-get -qq update; apt-get -qq install -y libnss3 libdbus-1-3 libatk1.0-0 libasound2* libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libgbm1 libatk-bridge2.0-0 libcups2 libpango-1.0-0 libcairo2", 200)
os.makedirs("/content/rm", exist_ok=True); st("sources", "tar xJf /content/src.txz -C /content/rm && ls -R /content/rm | head -40", 60); st("npm", f"cd /content/rm && npm init -y >/dev/null && npm i --no-audit --no-fund --legacy-peer-deps @remotion/cli@{J['remotion']} remotion@{J['remotion']} react@{J['react']} react-dom@{J['react']}", 300)
st("browser", "cd /content/rm && npx remotion browser ensure", 240); print("setup", round(time.time() - T0), "s", flush=True)
