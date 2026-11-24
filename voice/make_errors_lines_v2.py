"""Voice the 'AI makes mistakes' script with Gemini TTS (Charon) and record durations."""
import sys, json, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from gemini_tts import client, synth
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "video-engine" / "public" / "ai_errors_v2"
OUT.mkdir(parents=True, exist_ok=True)
VOICE = "Fenrir"
LINES = [
    "Нейросеть уверенно врёт. Поймай её за минуту.",
    "Модель не знает, что она не знает. Она продолжает текст, который звучит правдоподобно.",
    "Шаг первый: попроси источник. Нет ссылки — не верь.",
    "Шаг второй: все цифры пересчитай калькулятором. Одна ошибка — и вся таблица мимо.",
    "Шаг третий: задай тот же вопрос второй модели. Ответы расходятся — копай дальше.",
    "Представь: нейросеть посчитала выгоду от автоматизации и приписала лишний ноль.",
    "Заметишь его за двадцать секунд, если сверишь цифры.",
    "Сохрани этот чек-лист. Подпишись, и в следующем ролике разберём, как проверять код.",
]
c = client(); meta = []
for i, text in enumerate(LINES, 1):
    p = OUT / f"line_{i}.wav"
    if not p.exists():
        try:
            synth(c, text, VOICE, p)
        except Exception as e:
            print("retry quotes", i, str(e)[:80])
            synth(c, f"«{text}»", VOICE, p)
    with wave.open(str(p)) as w:
        dur = w.getnframes() / w.getframerate()
    meta.append({"i": i, "text": text, "dur": round(dur, 3)})
    print(i, round(dur, 2), text)
total = sum(m["dur"] for m in meta)
print("speech total", round(total, 1), "s; words", sum(len(m["text"].split()) for m in meta))
(OUT / "lines.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
