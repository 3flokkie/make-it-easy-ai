"""Generate 2.5D sprites + background via Gemini image API, key out green to alpha.
Usage: python gen_sprites.py <reference.png> <out_dir>
"""
import sys, io, os
from pathlib import Path
import numpy as np
from PIL import Image
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gemini_client import make_client, model
MODEL = model("image")

def load_key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GEMINI_API_KEY missing in scripts/.env")

def gen(client, ref_bytes, prompt):
    res = client.models.generate_content(
        model=MODEL,
        contents=[types.Part.from_bytes(data=ref_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
    )
    for part in res.candidates[0].content.parts:
        if part.inline_data and part.inline_data.data:
            return Image.open(io.BytesIO(part.inline_data.data)).convert("RGBA")
    raise RuntimeError("no image returned: " + str(res.candidates[0].finish_reason))

def key_green(img):
    a = np.asarray(img).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    greenness = g - np.maximum(r, b)              # high on pure green screen
    alpha = np.clip(1.0 - (greenness - 30.0) / 70.0, 0.0, 1.0)
    out = a.copy()
    out[..., 1] = np.minimum(g, np.maximum(r, b) + 10)  # despill
    out[..., 3] = alpha * 255
    return Image.fromarray(out.astype(np.uint8), "RGBA")

def main():
    ref_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    ref = ref_path.read_bytes()
    client = make_client()
    green = ("Isolate the character on a perfectly flat pure green #00FF00 background. "
             "Full body, standing, facing the viewer, same cartoon 3D chibi style, same colors, "
             "same thin golden outline. No shadow on the ground, no table, no props, no text.")
    sprites = {
        "woman": "Redraw ONLY the woman with the dark bob haircut and the blue top, legs visible. " + green,
        "blonde": "Redraw ONLY the blonde character in the magenta top, legs visible. " + green,
    }
    for name, prompt in sprites.items():
        img = gen(client, ref, prompt)
        img.save(out_dir / f"{name}_raw.png")
        key_green(img).save(out_dir / f"{name}.png")
        print("saved", name, img.size)
    bg = gen(client, ref,
             "Empty portrait 9:16 office room background matching this reference's style: beige wall, "
             "wooden floor, a ROADMAP board with sticky notes, a table in the foreground-left area left empty. "
             "No people, no characters, no text overlays.")
    bg.convert("RGB").resize((1080, 1920)).save(out_dir / "bg.png")
    print("saved bg")

if __name__ == "__main__":
    main()
