"""Stylised toon-shaded 3D world for flat/2.5D characters (reference look: @kaktakdub shorts).
Usage: gen_toon_world.py <out.png> "<scene description>" [ref.png]   (REF image: keep the same room/layout, change only what the description says) """
import io, sys
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types
sys.path.insert(0, str(Path(__file__).parent))
from gen_sprites import MODEL
from gemini_client import make_client
STYLE = ("Stylised toon-shaded 3D game scene like a cosy cartoon mobile game: simple rounded shapes, clean flat colours, "
         "soft cel shading, minimal textures, slightly chunky cartoon proportions, crisp edges, soft ambient occlusion, gentle depth of field. "
         "NOT photorealistic, no realistic fabric or wood grain. Vertical 9:16. Camera at the eye level of a standing adult, straight horizon at ~45% "
         "of the frame height. A wide EMPTY floor area in the lower half where two people could stand; furniture only along the edges. "
         "NO people, NO characters, NO text.")
out, desc = Path(sys.argv[1]), sys.argv[2]
ref = Path(sys.argv[3]) if len(sys.argv) > 3 else None
out.parent.mkdir(parents=True, exist_ok=True)
client = make_client()
parts = ([types.Part.from_bytes(data=ref.read_bytes(), mime_type="image/png"), "Keep exactly the same room, camera, furniture and layout as this image; change only: "] if ref else []) + [desc + " " + STYLE]
r = client.models.generate_content(model=MODEL, contents=parts,
        config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
parts_out = (r.candidates[0].content.parts or []) if r.candidates else []
img = next((Image.open(io.BytesIO(p.inline_data.data)).convert("RGB") for p in parts_out if p.inline_data), None)
if img is None:
    raise SystemExit(f"no image returned (safety filter or empty answer): {r.candidates[0].finish_reason if r.candidates else 'no candidates'}")
w, h = img.size
if w / h > 9 / 16:   # too wide → crop width
    tw = int(h * 9 / 16); img = img.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
else:                # too tall → crop height (never stretch)
    th = int(w * 16 / 9); img = img.crop((0, (h - th) // 2, w, (h - th) // 2 + th))
img.resize((1080, 1920), Image.LANCZOS).save(out); print("saved", out, img.size)
