# Every step is silent, asks nothing (noninteractive, no stdin) and has a time limit: on 23.12 an apt prompt nobody could see held the VM for 19 min.
import subprocess, time, os
os.environ["DEBIAN_FRONTEND"] = "noninteractive"; T0 = time.time()
def st(n, c, to):
    t = time.time(); r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=to, stdin=subprocess.DEVNULL); print(n, "ok" if r.returncode == 0 else "FAILED " + (r.stdout + r.stderr)[-400:], round(time.time() - t, 1), "s", flush=True); return r
print(st("gpu", "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; nproc", 20).stdout)
if not os.path.exists("/content/blender"): st("blender", "curl -sL https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz | tar xJ -C /content && mv /content/blender-5.3.0-linux-x64 /content/blender", 240)
st("apt", "apt-get -qq update; apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1", 180)
st("chrome", "pip -q install playwright && playwright install --with-deps chromium", 240); print("setup", round(time.time() - T0), "s")
