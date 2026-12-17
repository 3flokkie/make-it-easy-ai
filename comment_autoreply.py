#!/usr/bin/env python3
"""
Automated YouTube Comment Responder for Make It Easy AI (RU / EN / DE).
Polls recent videos, detects unanswered top-level comments, and replies
with helpful keyword-matched schemes (or Gemini-generated short replies).
"""

import json
import os
import re
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent
load_dotenv(SCRIPT_DIR / ".env")
sys.path.insert(0, str(SCRIPT_DIR))
from uploader import get_authenticated_service  # noqa: E402

REPLIED_LOG = BASE_DIR / "output" / "replied_comments.json"

KEYWORD_REPLIES = {
    "бот": "Лови схему: 1) pytchat слушает живой чат и ловит 3x спайк сообщений 2) yt-dlp + ffmpeg держат кольцевой буфер и режут последние 40 сек в 9:16 3) faster-whisper накладывает субтитры 4) YouTube API заливает в Shorts. Закинь этот список в Claude Code — соберёт за 10 минут!",
    "голос": "Вот схема за 15 минут: 1) Загружаешь 30–60 сек своего голоса в ElevenLabs (Instant Voice Cloning). 2) Через API (модель eleven_multilingual_v2) озвучиваешь переведённый текст на EN/DE/ES с сохранением тембра. 3) Через faster-whisper делаешь тайминги субтитров и собираешь ролик!",
    "база": "Лови базу в 3 шага: 1) Выбери одну узкую рутину (разбор PDF, лидогенерация или автопостинг) 2) Собери связку на Python + Claude/Gemini API, а не просто переписывайся в чате 3) Сделай бесплатный тест для 1 бизнеса и покажи экономию времени!",
    "система": "Вот связка в 3 шага: 1) Парсер/поиск лидов на Python 2) Claude Code или Gemini собирает готовое решение 3) Авто-отправка и инвойс. Все наши инструменты и кейсы — на aingeneer.com!",
    "армия": "Вот состав цифровой армии из 3 агентов: 1) Радар трендов (парсит YouTube/TikTok) 2) Сборщик решений (Claude Code / Remotion) 3) Автопостер (YouTube API + cron на сервере). Всё крутится 24/7 без зарплат и созвонов!",
    "аудит": "Шаблон ИИ-аудита за 20 минут: 1) Берёшь 3 рутинных процесса компании (счета, заявки, перенос данных в таблицы) 2) Считаешь часы × ставку сотрудника 3) Рисуешь карту автоматизации на агентах и показываешь экономию за 1-й месяц!",
    "связка": "3 рабочие связки 2026: 1) PDF-накладная → Python + Vision → таблица в 1С/DATEV 2) Живой стрим → pytchat спайк → ffmpeg + Whisper → Shorts 3) Текст → ElevenLabs + Remotion → готовый 60fps ролик!",
    "автопилот": "Как собрать автопилот из 3 агентов: 1) Радар (поиск горячих лидов на картах/в соцсетях) 2) Фильтр + генератор персонального демо 3) Авто-дожим и ссылка на оплату. Подробнее и кейсы — на aingeneer.com!",
    "сотрудник": "Как собрать цифрового сотрудника за $20/мес: берёшь Python + API (Gemini/Claude), даёшь ему доступ к одной папке/почте/таблице, прописываешь жёсткие правила проверки и ставишь на cron 24/7!",
    "чертёж": "Архитектура ИИ-охотника: 1) Скрапер карт/сайтов ищет бизнес без автоматизации 2) Агент делает аудит слабых мест и мини-демо 3) Авто-отправка короткого письма владельцу напрямую мимо бирж!",
    "команда": "Схема команды нейросетей, которая собрала этот шортс: 1) Claude Code — режиссёр: пишет сценарий, раскадровку и сам код ролика (Remotion). 2) Голос — локальный бесплатный клон через Voicebox + Qwen3-TTS, фоны рисует Gemini. 3) Контроль — скрипт проверки: громкость −14 LUFS и звук на всём ролике, иначе ролик не публикуется. 4) Все агенты пишут в одну доску задач BOARD.md, а готовый ролик уходит в очередь и публикуется по расписанию через YouTube API. Вопросы — пиши сюда 👇",
    "выписк": "Промпт 👇 Загрузи PDF-выписку в любую нейросеть (номер счёта и имя закрой — они не нужны) и напиши: «Найди в выписке все регулярные списания: подписки, пробные периоды, которые стали платными, и дубли одного сервиса. Сделай таблицу: сервис | в месяц | в год | дата последнего списания. В конце — итог в месяц и в год и что отменить в первую очередь.» Отмена обычно занимает 5 минут 💸",
    "письм": "Шаблон 👇 Дай нейросети свой договор и цену конкурента и напиши: «Составь вежливое, но твёрдое письмо моему провайдеру. Факты: мой договор заканчивается [дата], я плачу [цена], у [конкурент] такой же тариф за [цена]. Попроси снизить цену до уровня конкурента, иначе я перейду к нему после окончания договора. Коротко, 5–6 предложений.» Лучше всего работает за 1–2 месяца до конца договора. То же — для мобильного и страховки 💸",
    "продам": "Промпт 👇 Сфоткай вещь при дневном свете (можно прямо на полу) и отправь фото любой нейросети с текстом: «Напиши объявление для продажи этой вещи: название, состояние, размер или параметры и 2–3 честных предложения описания. Предложи цену: оцени, за сколько такие же вещи б/у уже продавались, и поставь чуть ниже средней, чтобы ушло за пару дней. В конце дай короткий вежливый ответ на вопрос „ещё актуально?“» Цены проданных аналогов проверь сам на площадке (фильтр «продано») 💸",
    "прибавк": "Промпт «Жёсткий начальник» 👇 Скопируй в любую нейросеть: «Ты — мой начальник: вежливый, но жёсткий и экономный. Я прошу прибавку. Мои результаты за год: [3–5 пунктов с цифрами: время, деньги, ошибки, люди]. Зарплаты в вакансиях на мою должность: [5 вакансий с вилками]. Сначала помоги превратить результаты в короткие аргументы с цифрами и посчитай рыночную вилку. Потом задавай по одному самому неудобному вопросу («нет бюджета», «давай через год», «а что изменилось?»). После каждого моего ответа оцени его по 10-балльной шкале и покажи, как сказать короче и сильнее. Закончим, когда я 5 раз подряд отвечу на 8+.» Удачи на встрече 💸",
    "смет": "Промпт «Проверка сметы» 👇 Скопируй в любую нейросеть вместе с фото сметы: «Ты — независимый сметчик. Вот смета на ремонт и размеры помещения: [длина × ширина × высота, двери/окна]. 1) Пересчитай площади (пол, стены за вычетом проёмов) и сравни с объёмами в смете, запас на подрезку — до 10 %. 2) Найди работы, посчитанные дважды или входящие в другие строки. 3) Отметь позиции, где объём больше, чем требуется по смыслу (например, гидроизоляция). 4) Выдай таблицу: строка → что не так → правильный объём → вопрос прорабу.» С этими вопросами иди к прорабу спокойно. Цены в своём городе сверяй отдельно 💸",
    "должник": "Промпт «Должник» 👇 Скопируй в любую нейросеть: «Ты — спокойный переговорщик по возврату личных долгов. Мне должны [сумма], перевод был [дата] на карту, расписки нет. Кто он мне: [друг/коллега/подрядчик]. Его последние ответы: [вставь 2–3 сообщения]. Составь 2 сообщения для мессенджера без угроз и оскорблений: 1) короткое дружелюбное, с одним уточняющим вопросом, чтобы в ответе он сам назвал сумму; 2) после его ответа — спокойное и твёрдое: часть суммы сегодня + график остатка на 2–3 даты, иначе официальная претензия.» Переписку и скрин перевода сохрани. Это не юридическая консультация — про претензию в своей стране уточни у юриста.",
    "мастер": '5 вопросов на приёмке, до того как подписать наряд:\n1) Что из списка — по регламенту на мой пробег? Покажите в книжке.\n2) Что «по состоянию»? Покажите износ: замер, фото или старую деталь.\n3) От каких работ можно отказаться без потери гарантии?\n4) Какое масло и запчасти ставите — допуск, артикул, оригинал или аналог?\n5) Любую доп. работу — только после звонка мне. Старые детали — отдадите?\n\nПромпт для проверки наряда — в описании под видео 👆',
    "халяв": 'Промпт «Проверь раздачу» 👇 Скопируй в любую нейросеть и вставь текст или скрин акции: «Разбери условия этой акции как въедливый юрист и специалист по антифроду. Ответь коротко по 4 пунктам: 1) Кому реально дадут (скрытые фильтры, регион, статус аккаунта, кто пролетает). 2) Что будет после конца бесплатного периода (автосписание, полная цена, как отменить). 3) Красные флаги фишинга (домен, зачем просят карту/CVV/доступ к аккаунту). 4) Вердикт в одну строку: брать / мимо / скам.» Карту и CVV по ссылкам из ленты не вводи 🛡',
    "тест": "Напиши нам через контакты на aingeneer.com (там есть Telegram и почта) — присылай 1 свой документ или задачу, сделаем бесплатный пилот за 48 часов!",
}


KEYWORD_REPLIES_LANG = {
    "en": {
        "blueprint": "The client-hunter setup: 1) a scraper finds local businesses on maps with no website 2) an agent checks each one and writes a personal email (not a template) 3) replies go straight into your calendar. Want the details? Ask here!",
        "vault": "Next true heist: London, 1983. Six robbers broke into the Brink's-Mat warehouse expecting £1M in cash and found 3 tonnes of gold instead. Most of it was never recovered. Full story soon on this channel!",
        "gold": "Next true heist: Brazil, 2005. A fake gardening shop, a tunnel under the street — and the vault of a central bank. Coming soon on The Loose End 🔩",
    },
    "de": {
        "liste": 'Hier ist deine 3-Schritte-Checkliste fürs Schließfach: 1) Inhalt vor dem Einlegen mit Datum + Kaufbelegen fotografieren, 2) Inventarliste zu Hause und digital speichern (niemals nur im Fach selbst!), 3) prüfen, ob Hausrat- oder Zusatzversicherung Werte über 10.300 € abdecken – die Beweislast für Inhalt und Wert liegt in der Regel beim Kunden. Keine Rechtsberatung.',
        "bauplan": "Der Kunden-Agent: 1) ein Scraper findet lokale Betriebe auf Karten ohne Website 2) ein Agent schreibt jedem eine persönliche Mail (keine Vorlage) 3) Antworten landen direkt im Kalender. Fragen? Schreib sie hier!",
    },
}

# «пиши 1 или 2» votes: a bare number can't be a substring keyword, so votes are matched per video (title substring)
VOTE_REPLIES = {
    "залога за царапину": {
        "1": "Засчитано 👍 Но присмотрись к фото 2024: у вентиля на батарее уже нет термоголовки. Выходит, и эти 90 € он удержал зря. Всё ещё 1?",
        "2": "Засчитано 💪 И по делу: на фото 2024 у вентиля уже нет термоголовки — значит, и эти 90 € он удержал зря.",
    },
    "Kaution weg": {
        "1": "Gezählt 👍 Aber schau nochmal aufs Foto von 2024: Am Ventil fehlt da schon der Thermostatkopf. Die 90 € darf er also auch nicht behalten. Immer noch 1?",
        "2": "Gezählt 💪 Und zu Recht: Auf dem Foto von 2024 fehlt am Ventil schon der Thermostatkopf – auch die 90 € gehören dir.",
    },
}
VOTE_RE = re.compile(r"\s*([12])(?!\s*\d)(?![.,]\d)")


def vote_reply(comment_text, video_title):
    m = VOTE_RE.match(comment_text or "")
    if not m or len(comment_text.strip()) > 60:
        return None
    for key, answers in VOTE_REPLIES.items():
        if key in (video_title or ""):
            return answers.get(m.group(1))
    return None


def load_replied() -> set[str]:
    if REPLIED_LOG.exists():
        try:
            return set(json.loads(REPLIED_LOG.read_text(encoding="utf-8")))
        except Exception:
            return set()
    return set()


def save_replied(ids: set[str]) -> None:
    REPLIED_LOG.parent.mkdir(parents=True, exist_ok=True)
    REPLIED_LOG.write_text(json.dumps(sorted(ids), indent=2), encoding="utf-8")


def generate_smart_reply(comment_text: str, video_title: str, lang: str = "ru") -> str:
    vote = vote_reply(comment_text, video_title)
    if vote:
        return vote
    low = comment_text.lower()
    if lang == "ru":
        for kw, ans in KEYWORD_REPLIES.items():
            if re.search(r"(?<!\w)" + re.escape(kw), low):
                return ans
    for kw, ans in KEYWORD_REPLIES_LANG.get(lang, {}).items():
        if re.search(r"(?<!\w)" + re.escape(kw), low):
            return ans

    lang_map = {"ru": "Russian", "en": "English", "de": "German"}
    target_lang = lang_map.get(lang, "English")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are the creator of the Make It Easy AI YouTube channel. A viewer commented on «{video_title}»:\n"
                f"«{comment_text}»\n"
                f"Write a short, friendly, natural reply in {target_lang} (1-2 sentences, conversational, no corporate fluff). "
                "If it's a joke or criticism, reply playfully and thank them for engaging."
            )
            for mdl in ("gemini-3.8-flash", "gemini-3.5-flash"):
                try:
                    res = client.models.generate_content(model=mdl, contents=prompt)
                    if res.text:
                        return res.text.strip()[:450]
                except Exception:
                    continue
        except Exception:
            pass

    defaults = {
        "ru": "Спасибо за коммент! Если интересна конкретная схема — пиши, разберём 🔥",
        "en": "Thanks for the comment! Let me know what AI breakdown you want to see next 🔥",
        "de": "Danke für deinen Kommentar! Schreib gerne, welches KI-Thema wir als Nächstes zerlegen sollen 🔥",
    }
    return defaults.get(lang, defaults["en"])


def process_channel(token_name: str, lang: str) -> int:
    try:
        yt = get_authenticated_service(token_name)
        ch = yt.channels().list(part="snippet,contentDetails", mine=True).execute()
    except Exception as e:
        print(f"⚠️ Skip {token_name}: {e}")
        return 0

    my_channel_id = ch["items"][0]["id"]
    uploads_id = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    vids = yt.playlistItems().list(part="snippet", playlistId=uploads_id, maxResults=15).execute()

    replied = load_replied()
    new_replies = 0

    for v in vids.get("items", []):
        vid = v["snippet"]["resourceId"]["videoId"]
        title = v["snippet"]["title"]
        if vid == "VuQk8XtsODw":
            continue
        try:
            res = yt.commentThreads().list(part="snippet", videoId=vid, maxResults=20, order="time").execute()
        except Exception:
            continue

        for item in res.get("items", []):
            cid = item["id"]
            if cid in replied:
                continue
            top = item["snippet"]["topLevelComment"]["snippet"]
            if item["snippet"].get("totalReplyCount", 0) > 0:
                replied.add(cid)
                continue
            author_cid = (top.get("authorChannelId") or {}).get("value")
            if author_cid == my_channel_id:
                replied.add(cid)
                continue

            text_in = top.get("textDisplay", "")
            reply_text = generate_smart_reply(text_in, title, lang=lang)

            try:
                yt.comments().insert(
                    part="snippet",
                    body={"snippet": {"parentId": cid, "textOriginal": reply_text}},
                ).execute()
            except Exception as err:
                print(f"⚠️ [{token_name}] reply failed for {cid}: {err}")
                continue
            replied.add(cid)
            save_replied(replied)  # persist after every reply so a crash never causes duplicate answers
            new_replies += 1
            print(f"✅ [{token_name}] Replied to {top.get('authorDisplayName')} ({vid}): {reply_text[:60]}...")

    save_replied(replied)
    return new_replies


def main() -> None:
    total = 0
    total += process_channel("token.pickle", lang="ru")
    total += process_channel("token_en.pickle", lang="en")
    total += process_channel("token_de.pickle", lang="de")
    print(f"Done. Total new replies sent: {total}")


if __name__ == "__main__":
    main()
