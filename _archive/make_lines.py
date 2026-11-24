"""Voice each script line with Gemini TTS (voice=Zubenelgenubi) and record durations.
Output: video-engine/public/ai_office/line_<i>.wav + lines.json"""
import sys, json, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from gemini_tts import client, synth
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "video-engine" / "public" / "ai_office"
OUT.mkdir(parents=True, exist_ok=True)
VOICE = "Zubenelgenubi"
LINES = [
    "В 2026 году ИИ-агент пришёл на собеседование.",
    "Попросил двадцать долларов в месяц.",
    "Работает двадцать четыре часа без отпуска.",
    "Отвечает сотне клиентов одновременно.",
    "А двое людей за столом сидят в шоке.",
    "Ты бы его взял? Он уже тут.",
    "Ни зарплаты, ни больничных.",
    "Единственный минус: он не пьёт кофе.",
    "Подпишись, пока тебя не заменили.",
]
c = client(); meta = []
for i, text in enumerate(LINES, 1):
    p = OUT / f"line_{i}.wav"
    if not p.exists():
        try:
            synth(c, text, VOICE, p)
        except Exception as e:
            print("retry with quotes", i, str(e)[:80])
            synth(c, f"«{text}»", VOICE, p)
    with wave.open(str(p)) as w:
        dur = w.getnframes() / w.getframerate()
    meta.append({"i": i, "text": text, "dur": round(dur, 3)})
    print(i, round(dur, 2), text)
(OUT / "lines.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
