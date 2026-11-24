"""Generate world backgrounds in a stylised 3D game-render look (no people, no text), 1080x1920.
Usage: gen_worlds.py <out_dir>  (scene list below; skips files that already exist)"""
import io, sys
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types
sys.path.insert(0, str(Path(__file__).parent))
from gen_sprites import load_key, MODEL

STYLE = ("Stylised 3D game render, Unreal Engine look, soft global illumination, warm cinematic lighting, "
         "gentle depth of field, rich detailed props and materials, slightly cartoony proportions, "
         "vertical 9:16 composition, empty scene with NO people and NO characters, NO text, NO letters, NO logos.")
SCENES = {
    "w1_bedroom_night": "A cosy bedroom at night, dark blue moonlight through the window, a smartphone glowing on the bedside table next to a bed, the phone screen lights the room.",
    "w2_scam_room": "A dark cramped hacker room at night, several glowing monitors with sound waveforms, cables, energy drink cans, cold blue and purple light, slightly sinister mood.",
    "w3_kitchen_day": "Eye-level view from a standing person, straight horizon: a warm family kitchen in daylight, a wooden table in the middle ground with tea cups and cookies, a window with plants behind it, sunny and safe atmosphere.",
    "w4_office": "A modern open-space office in the morning, desks with laptops, glass meeting room, large windows with city view, one laptop in the foreground showing an empty video call window.",
    "w5_bank_street": "A city street in front of a bank branch at dusk, the bank facade with columns, street lamps turning on, wet pavement reflections.",
    "w6_city_billboard": "A night city square with a huge glowing digital billboard screen (blank, no text), neon reflections on wet asphalt, light rain.",
    "w7_time_pressure": "A surreal scene: a giant golden hourglass and huge clock gears in a dark space, sand pouring dramatically, dynamic dramatic lighting.",
    "w8_bedroom_morning": "The same cosy bedroom in the morning, warm sunrise light through the window, smartphone lying calmly on the bedside table, peaceful mood.",
}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
c = genai.Client(api_key=load_key())
for name, desc in SCENES.items():
    p = out / f"{name}.png"
    if p.exists(): print("skip", name); continue
    try:
        r = c.models.generate_content(model=MODEL, contents=[desc + " " + STYLE],
                                      config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
        img = next(Image.open(io.BytesIO(pt.inline_data.data)).convert("RGB") for pt in r.candidates[0].content.parts if pt.inline_data)
        w, h = img.size; tw = int(h * 9 / 16)
        if w > tw: img = img.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
        img.resize((1080, 1920), Image.LANCZOS).save(p); print("saved", name, img.size, flush=True)
    except Exception as e:
        print("FAIL", name, str(e)[:120], flush=True)
