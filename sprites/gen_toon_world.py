"""Stylised toon-shaded 3D world for flat/2.5D characters (reference look: @kaktakdub shorts).
Usage: gen_toon_world.py <out.png> "<scene description>" """
import io, sys
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types
sys.path.insert(0, str(Path(__file__).parent))
from gen_sprites import load_key, MODEL
STYLE = ("Stylised toon-shaded 3D game scene like a cosy cartoon mobile game: simple rounded shapes, clean flat colours, "
         "soft cel shading, minimal textures, slightly chunky cartoon proportions, crisp edges, soft ambient occlusion, gentle depth of field. "
         "NOT photorealistic, no realistic fabric or wood grain. Vertical 9:16. Camera at the eye level of a standing adult, straight horizon at ~45% "
         "of the frame height. A wide EMPTY floor area in the lower half where two people could stand; furniture only along the edges. "
         "NO people, NO characters, NO text.")
out, desc = Path(sys.argv[1]), sys.argv[2]
out.parent.mkdir(parents=True, exist_ok=True)
client = genai.Client(api_key=load_key())
r = client.models.generate_content(model=MODEL, contents=[desc + " " + STYLE],
        config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
img = next(Image.open(io.BytesIO(p.inline_data.data)).convert("RGB") for p in r.candidates[0].content.parts if p.inline_data)
w, h = img.size; tw = int(h * 9 / 16)
if w > tw: img = img.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
img.resize((1080, 1920), Image.LANCZOS).save(out); print("saved", out, img.size)
