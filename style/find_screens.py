"""Measure screen-like bright rectangles on world backgrounds → anchors.json next to them.
A screen = the largest connected bright, low-saturation-or-blue region inside an optional search box.
Usage: find_screens.py <worlds_dir> name:x0,y0,x1,y1 [...]   (search boxes in 1080x1920 px)"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from collections import deque

def largest_bright(a, box):
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1].astype(int)
    lum = sub.mean(-1)
    m = lum > np.percentile(lum, 92)
    H, W = m.shape; seen = np.zeros_like(m); best = None
    for sy in range(0, H, 3):
        for sx in range(0, W, 3):
            if m[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)]); seen[sy, sx] = True; ys = []; xs = []
                while q:
                    y, x = q.popleft(); ys.append(y); xs.append(x)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
                if best is None or len(ys) > best[0]:
                    best = (len(ys), min(xs), min(ys), max(xs), max(ys))
    n, bx0, by0, bx1, by1 = best
    pad = 0.06
    w, h = bx1 - bx0, by1 - by0
    return {"x": int(x0 + bx0 + w * pad), "y": int(y0 + by0 + h * pad), "w": int(w * (1 - 2 * pad)), "h": int(h * (1 - 2 * pad)), "px": n}

d = Path(sys.argv[1]); anchors = json.loads((d / "anchors.json").read_text()) if (d / "anchors.json").exists() else {}
for spec in sys.argv[2:]:
    name, box = spec.split(":"); world, key = name.split(".")
    a = np.asarray(Image.open(d / f"{world}.png").convert("RGB"))
    r = largest_bright(a, tuple(map(int, box.split(","))))
    anchors.setdefault(world, {})[key] = r
    print(world, key, r)
(d / "anchors.json").write_text(json.dumps(anchors, indent=1))
