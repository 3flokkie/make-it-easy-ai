"""Robot agent sprite + control-room background via Gemini image API (style-matched to existing characters)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from gen_sprites import load_key, gen, key_green, MODEL  # reuse helpers
from google import genai
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "video-engine" / "public" / "ai_office"
REF = ROOT / "video-engine" / "public" / "chartest" / "woman.png"
client = genai.Client(api_key=load_key())
ref = REF.read_bytes()
robot_prompt = ("Create a NEW character in the same cartoon 3D chibi style and thin golden outline: "
                "a friendly humanoid AI agent robot, rounded head with a glowing cyan face screen showing two eyes, "
                "chunky body with a small gold badge, full body standing facing the viewer. "
                "Isolated on a flat pure green #00FF00 background, no shadow, no props, no text.")
img = gen(client, ref, robot_prompt)
key_green(img).save(OUT / "robot.png")
print("robot saved", img.size)
bg = gen(client, ref, "Empty portrait 9:16 control room background in the same flat 3D cartoon style: dark navy walls, "
                      "a big wall of glowing blue monitors with charts, a long desk in the foreground left empty. "
                      "No people, no characters, no text overlays.")
bg.convert("RGB").resize((1080, 1920)).save(OUT / "control_bg.png")
print("control bg saved")
