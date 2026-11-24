"""World hue → complementary character colours (STYLE_BIBLE: accent ≈ world hue + 150°).
Usage: palette.py <world.png> [...]   prints world hue and suggested shirt/pants colours as hex."""
import sys, colorsys
import numpy as np
from PIL import Image

def world_hue(path):
    a = np.asarray(Image.open(path).convert("RGB").resize((108, 192))) / 255.0
    H, W, _ = a.shape
    m = np.ones((H, W), bool); m[int(H * .3):int(H * .75), int(W * .3):int(W * .7)] = False  # edges = the world
    xs, ys, ws = [], [], []
    for r, g, b in a[m][::3]:
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if s > 0.2 and 0.12 < l < 0.88:
            xs.append(np.cos(h * 2 * np.pi) * s); ys.append(np.sin(h * 2 * np.pi) * s)
    return (np.degrees(np.arctan2(np.mean(ys), np.mean(xs))) + 360) % 360

def hexc(h, l, s):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

for p in sys.argv[1:]:
    h = world_hue(p)
    print(f"{p.split('/')[-1]:28s} world {h:5.0f}°  shirt {hexc(h + 150, 0.52, 0.72)}  alt {hexc(h + 210, 0.52, 0.72)}  pants {hexc(h + 150, 0.22, 0.25)}")
