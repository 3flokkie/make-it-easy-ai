"""Measure a reel's 'style numbers' on the picture area above captions (top 70%).
Cuts: colour-histogram jumps. Camera: per-frame translation (phase correlation) and zoom (centre-crop scale search).
Usage: measure_reel.py <video> [label]"""
import sys, subprocess, json
import numpy as np

FPS, W = 10, 216
H = int(W * 16 / 9)
TOP = int(H * 0.70)  # ignore the caption band at the bottom

def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)[:, :TOP]
    return a.astype(np.float32)

def hist(f):
    q = (f // 32).astype(int)
    idx = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
    h = np.bincount(idx.ravel(), minlength=512).astype(np.float32)
    return h / h.sum()

def lap_var(g):
    l = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(l.var())

def shift(a, b):
    A, B = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    R = A * np.conj(B); R /= np.abs(R) + 1e-6
    r = np.abs(np.fft.ifft2(R)); y, x = np.unravel_index(r.argmax(), r.shape)
    h, w = a.shape
    y = y - h if y > h // 2 else y; x = x - w if x > w // 2 else x
    return float(np.hypot(x, y))

def zoom(a, b):
    h, w = a.shape; ch, cw = int(h * 0.6), int(w * 0.6); y0, x0 = (h - ch) // 2, (w - cw) // 2
    tgt = b[y0:y0 + ch, x0:x0 + cw]; best, be = 1.0, 1e18
    for s in np.linspace(0.97, 1.03, 31):
        ys = np.clip(((np.arange(ch) - ch / 2) * s + h / 2).astype(int), 0, h - 1)
        xs = np.clip(((np.arange(cw) - cw / 2) * s + w / 2).astype(int), 0, w - 1)
        e = np.abs(a[np.ix_(ys, xs)] - tgt).mean()
        if e < be: be, best = e, s
    return best

path = sys.argv[1]; label = sys.argv[2] if len(sys.argv) > 2 else path
F = read(path); G = F.mean(-1); n = len(F); dur = n / FPS
hd = np.array([0.5 * np.abs(hist(F[i]) - hist(F[i - 1])).sum() for i in range(1, n)])
cut_idx = [i for i, d in enumerate(hd, 1) if d > 0.35]
cuts = []
for i in cut_idx:                       # merge consecutive hits (dissolves / flashes) into one cut
    if not cuts or i - cuts[-1] > 3: cuts.append(i)
cutset = set(cut_idx)
sh, zp = [], []
for i in range(1, n):
    if i in cutset: continue
    sh.append(shift(G[i - 1], G[i]) * (1080 / W) / (60 / FPS))
    zp.append((1 / zoom(G[i - 1], G[i]) - 1) * 100 / (60 / FPS))
sh, zp = np.array(sh), np.array(zp)
static = (np.abs(zp) < 0.04) & (sh < 0.8)
rep = {
    "label": label, "duration_s": round(dur, 1), "cuts": len(cuts), "avg_shot_s": round(dur / (len(cuts) + 1), 2),
    "sharpness_lapvar_median": round(float(np.median([lap_var(g) for g in G[::3]])), 1),
    "frames_static_pct": round(float(static.mean() * 100), 1),
    "frames_push_in_pct": round(float((zp >= 0.04).mean() * 100), 1),
    "frames_pull_out_pct": round(float((zp <= -0.04).mean() * 100), 1),
    "frames_pan_pct": round(float(((sh >= 0.8) & (np.abs(zp) < 0.04)).mean() * 100), 1),
    "zoom_speed_pct_per_frame_median_when_moving": round(float(np.median(np.abs(zp[np.abs(zp) >= 0.04]))) if (np.abs(zp) >= 0.04).any() else 0.0, 3),
    "cut_times_s": [round(c / FPS, 1) for c in cuts],
}
print(json.dumps(rep, ensure_ascii=False))
