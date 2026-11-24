"""Cinematic POV backgrounds (9:16, no text) for the AI-mistakes reel via gemini-3-pro-image."""
import io, sys
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types
sys.path.insert(0, str(Path(__file__).parent))
from gen_sprites import load_key, MODEL
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "video-engine" / "public" / "ai_errors"
OUT.mkdir(parents=True, exist_ok=True)
SCENES = {
    "s1_desk": "Cinematic night POV from a dark wooden desk toward a laptop whose screen glows softly blue, shallow depth of field, warm bokeh city lights through window, premium photographic look, vertical 9:16 composition, no readable text anywhere.",
    "s2_calc": "Macro close-up of a silver calculator and a printed sheet of numbers on a desk, one zero circled in red marker, cinematic moody lamp light, bokeh, vertical 9:16 composition, no readable text.",
    "s3_source": "Macro shot of a laptop browser window with an empty link field, a brass magnifying glass resting on the keyboard, warm desk lamp, cinematic bokeh, vertical 9:16, no readable text.",
    "s4_split": "Two laptop screens side by side on a dark desk at night, both glowing, cinematic reflections, shallow depth of field, vertical 9:16 composition, no readable text.",
    "s5_check": "Tactile paper checklist card on a dark wooden desk with three empty checkboxes, one checkbox marked with a gold pen, cinematic rim light, bokeh, vertical 9:16, no readable text.",
    "s6_end": "Dark premium studio backdrop with soft gold rim light and floating bokeh particles, empty centre for a title, vertical 9:16, no text, no objects.",
}
c = genai.Client(api_key=load_key())
for name, prompt in SCENES.items():
    res = c.models.generate_content(model=MODEL, contents=[prompt],
            config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
    img = None
    for part in res.candidates[0].content.parts:
        if part.inline_data and part.inline_data.data:
            img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB"); break
    if img is None:
        print("NO IMAGE", name); continue
    img.resize((1080, 1920)).save(OUT / f"{name}.png")
    print("saved", name, img.size, flush=True)
