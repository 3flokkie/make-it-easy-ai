"""Check a generated world against the approved toon reference (worlds3/w1_bedroom_night.png).
Metrics: size, fine detail (Laplacian var), colour richness (unique colours after 5-bit quantisation),
mean saturation, bottom-half 'empty floor' busyness. Verdict OK / DEVIATES with reasons.
Usage: world_check.py <img.png> [...]"""
import sys
import numpy as np
from PIL import Image

REF = "/Users/sashasyrota/PycharmProjects/WelcomeScreen/video-engine/public/ai_scams/worlds3/w1_bedroom_night.png"

def metrics(p):
    im = Image.open(p).convert("RGB")
    a = np.asarray(im.resize((270, 480))).astype(np.float32)
    g = a.mean(-1)
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    q = (a // 8).astype(int); uniq = len(np.unique(q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]))
    mx, mn = a.max(-1), a.min(-1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean()
    bot = lap[240:].var()
    return {"size": im.size, "detail": float(lap.var()), "colours": uniq, "sat": float(sat), "floor_busy": float(bot)}

r = metrics(REF)
print(f"REF   detail {r['detail']:7.1f} colours {r['colours']:5d} sat {r['sat']:.2f} floor {r['floor_busy']:7.1f}")
for p in sys.argv[1:]:
    m = metrics(p); why = []
    if m["size"] != (1080, 1920): why.append(f"size {m['size']}")
    if m["detail"] > r["detail"] * 2.2: why.append(f"too detailed/realistic ({m['detail']:.0f} vs ref {r['detail']:.0f})")
    if m["colours"] > r["colours"] * 1.8: why.append(f"too many colours ({m['colours']} vs {r['colours']}) — realistic textures?")
    if m["floor_busy"] > r["floor_busy"] * 3: why.append("lower half is busy — no empty floor for characters")
    print(f"{'OK      ' if not why else 'DEVIATES'} {p.split('/')[-1]:26s} detail {m['detail']:7.1f} colours {m['colours']:5d} sat {m['sat']:.2f} floor {m['floor_busy']:7.1f}  {'; '.join(why)}")
