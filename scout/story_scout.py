#!/usr/bin/env python3
"""Track long-form premise families across RU/EN YouTube channels."""

import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[2]
SCOUT_DIR = Path(__file__).resolve().parent
YTDLP = ROOT / "scripts" / ".venv" / "bin" / "yt-dlp"
HISTORY = SCOUT_DIR / "history.csv"
REPORT_DIR = Path("/Users/sashasyrota/Documents/Obsidian Vault")
DE_KEYWORDS = {
    "body swap": "Körpertausch",
    "money/rich": "plötzlich reich",
    "time travel": "Zeitreise",
    "superpower": "Superkräfte",
    "disaster/weather": "Naturkatastrophe",
    "virus/zombie/fungus": "Virus Zombie",
    "survival N days": "100 Tage überleben",
    "school/mafia/hidden identity": "Mafia geheime Identität",
    "family drama": "Familiengeheimnis",
    "space": "Weltraum",
    "animals": "Tiere",
    "other": "ungewöhnliche Situation",
}
FAMILY_TERMS = {
    "body swap": {
        "ru": ("обмен тел", "поменялся тел", "в чужом теле", "сменил тело", "в теле", "проснулась в", "проснулся в", "стал ребёнком"),
        "en": ("body swap", "switched bodies", "in someone else's body", "in the body of", "woke up as", "became the child", "became the father"),
        "de": ("körpertausch", "körper getauscht", "im körper"),
    },
    "money/rich": {
        "ru": ("миллион", "миллиард", "разбогат", "богат", "деньги"),
        "en": ("millionaire", "billionaire", "rich", "money", "wealth"),
        "de": ("millionär", "reich", "geld", "vermögen"),
    },
    "time travel": {
        "ru": ("путешеств во времени", "машин времени", "вернулся в прошлое", "попал в прошлое", "в 197", "в 198", "в 199", "в ссср", "в 90-е", "в 1985", "в древн"),
        "en": ("time travel", "time machine", "back in time", "travelled to the past", "in 197", "in 198", "in 199", "in the ussr", "in the 90s", "ancient rome"),
        "de": ("zeitreise", "zeitmaschine", "zurück in die zeit"),
    },
    "superpower": {
        "ru": ("суперсил", "сверхспособ", "суперспособ", "невидим", "бесконечн", "бессмерт", "мог бы видеть", "понимал все",
               "слышу мысли", "остановить время", "стал драконом", "дисциплин"),
        "en": ("superpower", "super power", "super ability", "invisibility", "infinite", "immortal", "could see",
               "stop time", "understand every", "became a dragon", "read minds", "discipline"),
        "de": ("superkraft", "superkräfte", "unsichtbar", "unendlich", "unsterblich", "gedanken lesen"),
    },
    "disaster/weather": {
        "ru": ("апокалипсис", "катастроф", "ураган", "цунами", "землетряс", "наводнен", "без солнца", "дожд", "жара", "градус", "снег", "мороз", "без света", "ледник"),
        "en": ("apocalypse", "disaster", "hurricane", "tsunami", "earthquake", "flood", "no sun", "rained", "rain for", "degrees", "snow", "without heat", "ice age", "without electricity"),
        "de": ("apokalypse", "katastrophe", "hurrikan", "tsunami", "erdbeben", "überschwemmung"),
    },
    "virus/zombie/fungus": {
        "ru": ("вирус", "зомби", "гриб", "эпидеми", "инфекц"),
        "en": ("virus", "zombie", "fungus", "epidemic", "infection"),
        "de": ("virus", "zombie", "pilz", "epidemie", "infektion"),
    },
    "survival N days": {
        "ru": ("дней выжив", "дня выжив", "день выжив", "выживал", "выжили", "выжить"),
        "en": ("days survival", "days in", "survived", "survival for", "i survived"),
        "de": ("tage überlebt", "tage überleben", "überlebte"),
    },
    "school/mafia/hidden identity": {
        "ru": ("школ", "мафи", "тайная личность", "скрывал кто", "притворил"),
        "en": ("school", "mafia", "secret identity", "hidden identity", "pretended to be"),
        "de": ("schule", "mafia", "geheime identität", "gab mich aus"),
    },
    "family drama": {
        "ru": ("мать", "отец", "родител", "семь", "брат", "сест", "муж", "жена"),
        "en": ("mother", "father", "parents", "family", "brother", "sister", "wife", "husband"),
        "de": ("mutter", "vater", "eltern", "familie", "bruder", "schwester", "frau", "mann"),
    },
    "space": {
        "ru": ("космос", "марс", "астронавт", "планет", "инопланет"),
        "en": ("space", "mars", "astronaut", "planet", "alien"),
        "de": ("weltraum", "mars", "astronaut", "planet", "außerirdisch"),
    },
    "animals": {
        "ru": ("животн", "собак", "кош", "волк", "медвед", "тигр"),
        "en": ("animal", "dog", "cat", "wolf", "bear", "tiger"),
        "de": ("tier", "hund", "katze", "wolf", "bär", "tiger"),
    },
}
FAMILY_IDEAS = {
    "body swap": "Неожиданный обмен телами меняет повседневные роли",
    "money/rich": "Внезапное богатство проверяет отношения и привычный уклад",
    "time travel": "Один скачок во времени меняет повседневную жизнь",
    "superpower": "Обычный человек получает способность с неожиданными последствиями",
    "disaster/weather": "Сообщество приспосабливается к внезапному климатическому кризису",
    "virus/zombie/fungus": "Сообщество объединяется перед неизвестной заразной угрозой",
    "survival N days": "Человек проходит испытание на выживание с ограниченным сроком",
    "school/mafia/hidden identity": "Скрытая личность сталкивается с давлением группы или институции",
    "family drama": "Семейные отношения меняются после важного открытия",
    "space": "Обычный человек сталкивается с жизнью за пределами Земли",
    "animals": "В центре истории — необычные отношения человека и животного",
    "other": "Знакомый быт меняется из-за одного ясного правила «что если»",
}
GERMAN_ANGLES = {
    "body swap": "Zwei Menschen aus unterschiedlichen DACH-Alltagswelten tauschen die Perspektive.",
    "money/rich": "Plötzlicher Reichtum trifft auf Mietvertrag, Familie und Freundeskreis in einer DACH-Stadt.",
    "time travel": "Eine Zeitreise verändert ein vertrautes DACH-Alltagsleben, nicht die Weltgeschichte.",
    "superpower": "Eine kleine, unpraktische Superkraft sorgt im DACH-Alltag für neue Entscheidungen.",
    "disaster/weather": "Eine regionale Wetterkrise stellt Nachbarschaft und lokale Infrastruktur auf die Probe.",
    "virus/zombie/fungus": "Eine unbekannte Bedrohung verlangt einer kleinen DACH-Gemeinschaft Zusammenarbeit ab.",
    "survival N days": "Eine zeitlich begrenzte Herausforderung an einem glaubwürdigen DACH-Ort.",
    "school/mafia/hidden identity": "Eine verborgene Identität gerät in einer Schule oder einem Verein in einer DACH-Stadt unter Druck.",
    "family drama": "Ein Familiengeheimnis verändert den Alltag zwischen Generationen in einer DACH-Familie.",
    "space": "Eine DACH-Perspektive auf eine unerwartete Begegnung oder Aufgabe im Weltraum.",
    "animals": "Eine ungewöhnliche Mensch-Tier-Beziehung in einer vertrauten DACH-Umgebung.",
    "other": "Ein klarer Was-wäre-wenn-Ausgangspunkt in einer vertrauten DACH-Alltagssituation.",
}
DISCOVER_QUERIES = (
    ("ru", "что если бы ты"),
    ("ru", "что будет если"),
    ("ru", "все серии анимация история"),   # «100 дней» queries return Minecraft gameplay, not stories
    ("en", "what if you"),
    ("en", "what if you animated story"),
    ("de", "was wäre wenn du"),
)
HISTORY_FIELDS = ("date", "channel", "lang", "id", "title", "views", "duration")


def parse_int(value):
    if not value or value in ("NA", "None", "null"):
        return None
    try:
        return int(value)
    except ValueError:
        return None


def parse_float(value):
    if not value or value in ("NA", "None", "null"):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def ytdlp(args):
    if not YTDLP.is_file():
        raise RuntimeError(f"yt-dlp executable not found: {YTDLP}")
    result = subprocess.run(
        [str(YTDLP), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or f"yt-dlp exited with status {result.returncode}"
        raise RuntimeError(detail)
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    return result.stdout.splitlines()


def lang_args(lang):
    # No localisation (A 18.12): with youtube:lang=ru YouTube sends «675 тыс. просмотров» and yt-dlp reads 675 —
    # every count lost its multiplier. Default locale = exact counts; titles may come back in a creator's EN
    # translation, so classify() matches the terms of every language.
    return []


FAMILY_ORDER = ("virus/zombie/fungus", "time travel", "body swap", "superpower", "money/rich",
                "school/mafia/hidden identity", "survival N days", "disaster/weather")   # specific before generic


def classify(title, lang):
    text = title.casefold()
    order = [f for f in FAMILY_ORDER if f in FAMILY_TERMS] + [f for f in FAMILY_TERMS if f not in FAMILY_ORDER]
    for family in order:
        if any(term in text for terms in FAMILY_TERMS[family].values() for term in terms):
            return family
    return "other"


def load_channels():
    with (SCOUT_DIR / "channels.json").open(encoding="utf-8") as file:
        channels = json.load(file)
    for channel in channels:
        if channel.get("lang") not in {"ru", "en", "de"} or not channel.get("url"):
            raise ValueError(f"Invalid channel entry: {channel}")
    return channels


def channel_key(url):
    parsed = urlparse(url.rstrip("/").lower())
    return parsed.netloc.removeprefix("www.") + parsed.path.rstrip("/")


def parse_video(line, lang, channel="", channel_url=""):
    fields = line.split("\t")
    expected = 6 if channel_url else 4
    if len(fields) < expected:
        return None
    item = {
        "id": fields[0],
        "title": fields[1],
        "views": parse_int(fields[2]),
        "duration": parse_float(fields[3]),
        "lang": lang,
        "channel": fields[4] if channel_url else channel,
        "channel_url": fields[5] if channel_url else channel,
    }
    if item["id"] in ("NA", "None", "") or item["duration"] is None:
        return None
    return item


def fetch_channel(channel, limit):
    url = channel["url"].rstrip("/") + "/videos"
    args = [
        "--flat-playlist",
        "--playlist-end",
        str(limit),
        *lang_args(channel["lang"]),
        "--print",
        "%(id)s\t%(title)s\t%(view_count)s\t%(duration)s",
        url,
    ]
    return [
        item
        for line in ytdlp(args)
        if (item := parse_video(line, channel["lang"], channel["url"]))
    ]


def load_history():
    if not HISTORY.exists():
        return {}
    latest = {}
    with HISTORY.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            views = parse_int(row.get("views", ""))
            if row.get("id") and views is not None:
                latest[row["id"]] = views
    return latest


def append_history(rows, run_date):
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not HISTORY.exists() or HISTORY.stat().st_size == 0
    with HISTORY.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=HISTORY_FIELDS)
        if needs_header:
            writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "date": run_date.isoformat(),
                    "channel": row["source_url"],
                    "lang": row["lang"],
                    "id": row["id"],
                    "title": row["title"],
                    "views": "" if row["views"] is None else row["views"],
                    "duration": row["duration"],
                }
            )


def pull_channels(channels, limit, previous_views, run_date):
    videos = []
    successful = 0
    for index, channel in enumerate(channels):
        if index:
            time.sleep(3)
        try:
            pulled = fetch_channel(channel, limit)
        except (OSError, RuntimeError) as error:
            print(f"Warning: {channel['url']}: {error}", file=sys.stderr)
            continue
        successful += 1
        long_videos = [video for video in pulled if video["duration"] >= 480]
        for video in long_videos:
            video["source_url"] = channel["url"]
            video["channel_name"] = channel.get("note") or channel["url"]
            video["outlier_score"] = None
            video["family"] = classify(video["title"], channel["lang"])
            video["delta"] = (
                video["views"] - previous_views[video["id"]]
                if video["views"] is not None and video["id"] in previous_views
                else None
            )
        append_history(pulled_with_source(long_videos, channel), run_date)
        baseline = [video["views"] for video in long_videos if video["views"] is not None]
        baseline = baseline[:30]
        median_views = statistics.median(baseline) if baseline else 0
        if median_views <= 0:
            print(
                f"Warning: no positive median for {channel['url']}; outlier scores omitted",
                file=sys.stderr,
            )
            continue
        denominator = median_views
        for video in long_videos:
            if video["views"] is not None:
                video["outlier_score"] = video["views"] / denominator
                videos.append(video)
    if not successful:
        raise RuntimeError("No channels could be pulled; report was not generated.")
    return videos


def pulled_with_source(pulled, channel):
    for video in pulled:
        video["source_url"] = channel["url"]
        yield video


def search_videos(query, lang, limit):
    args = [
        "--flat-playlist",
        *lang_args(lang),
        "--print",
        "%(id)s\t%(title)s\t%(view_count)s\t%(duration)s\t%(channel)s\t%(channel_url)s",
        f"ytsearch{limit}:{query}",
    ]
    items = []
    for line in ytdlp(args):
        item = parse_video(line, lang, channel_url="search")
        if item:
            items.append(item)
    return items


def discover(channels):
    known = {channel_key(item["url"]) for item in channels}
    found = {}
    for index, (lang, query) in enumerate(DISCOVER_QUERIES):
        if index:
            time.sleep(3)
        try:
            videos = search_videos(query, lang, 40)
        except (OSError, RuntimeError) as error:
            print(f"Warning: discovery search {query!r}: {error}", file=sys.stderr)
            continue
        for item in videos:
            if not item["channel_url"] or item["channel_url"] == "NA":
                continue
            if not item["duration"] or item["duration"] < 480:
                continue
            key = channel_key(item["channel_url"])
            if key in known:
                continue
            previous = found.get(key)
            if previous is None or (item["views"] or 0) > (previous["views"] or 0):
                found[key] = item
    return sorted(found.values(), key=lambda item: item["views"] or 0, reverse=True)


def saturation(families):
    results = []
    for index, family in enumerate(families):
        if index:
            time.sleep(3)
        keyword = DE_KEYWORDS.get(family, DE_KEYWORDS["other"])
        query = f'Was wäre wenn {keyword}'
        try:
            videos = search_videos(query, "de", 15)
        except (OSError, RuntimeError) as error:
            print(f"Warning: DE search for {family!r}: {error}", file=sys.stderr)
            results.append((family, keyword, None, None, None))
            continue
        videos = [item for item in videos if (item["duration"] or 0) >= 480]   # long-form only, like ours
        views = [item["views"] for item in videos if item["views"] is not None and item["views"] > 0]
        results.append(
            (
                family,
                keyword,
                len(videos),
                max(views) if views else None,
                statistics.median(views) if views else None,
            )
        )
    return results


def clean_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def fmt_views(value):
    return f"{value:,}".replace(",", " ") if value is not None else "n/a"


def build_report(videos, de_results, candidates, run_date, channels):
    outliers = sorted(
        (video for video in videos if video["outlier_score"] is not None and video["outlier_score"] >= 3),
        key=lambda video: video["outlier_score"],
        reverse=True,
    )
    family_scores = defaultdict(list)
    for video in outliers:
        family_scores[video["family"]].append(video["outlier_score"])
    top_families = sorted(
        family_scores,
        key=lambda family: (len(family_scores[family]), statistics.median(family_scores[family])),
        reverse=True,
    )
    by_family = defaultdict(list)
    for video in outliers:
        if video["family"] != "other":
            by_family[video["family"]].append(video["outlier_score"])
    ranked = sorted(by_family.items(), key=lambda kv: len(kv[1]) * statistics.median(kv[1]), reverse=True)
    # robust (A 18.12): count × median per family; «other» is the classifier's gap, not a premise
    strongest = [(family, statistics.median(scores)) for family, scores in ranked[:3]]
    lines = [
        f"# Story-premise scout — {run_date.isoformat()}",
        "",
        f"Настроено каналов: {len(channels)}. Длинных видео-выбросов (≥3× медианы): {len(outliers)}.",
        "",
        "## Коротко — семейства предпосылок, не адаптации",
    ]
    if strongest:
        for family, score in strongest:
            lines.append(
                f"- **{FAMILY_IDEAS[family]}** ({score:.1f}×): {GERMAN_ANGLES[family]}"
            )
    else:
        lines.append("- Пока недостаточно данных, чтобы определить три сильнейших семейства предпосылок.")
    lines.extend(
        [
            "",
            "## 15 сильнейших выбросов",
            "",
            "| Канал | Язык | Исходный заголовок | Просмотры | × медианы | Δ просмотров | Минуты | Семейство | Ссылка |",
            "|---|---|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for video in outliers[:15]:
        link = f"https://www.youtube.com/watch?v={video['id']}"
        delta = f"{video['delta']:+,}".replace(",", " ") if video["delta"] is not None else "—"
        lines.append(
            "| "
            + " | ".join(
                clean_cell(value)
                for value in (
                    video["channel_name"],
                    video["lang"],
                    video["title"],
                    fmt_views(video["views"]),
                    f"{video['outlier_score']:.1f}×",
                    delta,
                    f"{video['duration'] / 60:.1f}",
                    video["family"],
                    f"[video]({link})",
                )
            )
            + " |"
        )
    lines.extend(["", "## Семейства предпосылок", "", "| Семейство | Выбросы | Медианный балл |", "|---|---:|---:|"])
    for family in top_families:
        scores = family_scores[family]
        lines.append(f"| {family} | {len(scores)} | {statistics.median(scores):.1f}× |")
    if not top_families:
        lines.append("| — | 0 | — |")
    lines.extend(
        [
            "",
            "## Насыщенность немецкого канала (топ-5 семейств)",
            "",
            "| Семейство | Поисковый запрос (DE) | Видео | Макс. просмотров | Медиана просмотров |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for family, keyword, count, maximum, median in de_results:
        lines.append(
            f"| {family} | {keyword} | {count if count is not None else 'search failed'} | "
            f"{fmt_views(maximum)} | {fmt_views(median)} |"
        )
    lines.extend(
        [
            "",
            "## Новые кандидаты каналов (`--discover`; не добавлены автоматически)",
            "",
            "| Канал | Язык | Лучшее длинное видео | Просмотры | Ссылка | URL канала (для channels.json) |",
            "|---|---|---|---:|---|---|",
        ]
    )
    for item in candidates:
        lines.append(
            f"| {clean_cell(item['channel'])} | {item['lang']} | {clean_cell(item['title'])} | "
            f"{fmt_views(item['views'])} | [video](https://www.youtube.com/watch?v={item['id']}) | {item['channel_url']} |"
        )
    if not candidates:
        lines.append("| Длинных кандидатов не найдено | — | — | — | — | — |")
    lines.append("")
    return "\n".join(lines), outliers, strongest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true", help="include new-channel search candidates")
    parser.add_argument("--out", type=Path, default=REPORT_DIR, help="directory for the Markdown report")
    parser.add_argument("--limit", type=int, default=60, help="maximum recent videos pulled per channel")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    channels = load_channels()
    run_date = date.today()
    previous_views = load_history()
    videos = pull_channels(channels, args.limit, previous_views, run_date)
    top_families = sorted(
        {video["family"] for video in videos if video["outlier_score"] is not None and video["outlier_score"] >= 3},
        key=lambda family: (
            sum(video["family"] == family and video["outlier_score"] >= 3 for video in videos),
            statistics.median(
                [video["outlier_score"] for video in videos if video["family"] == family and video["outlier_score"] >= 3]
            ),
        ),
        reverse=True,
    )[:5]
    de_results = saturation(top_families)
    candidates = discover(channels) if args.discover else []
    report, outliers, strongest = build_report(videos, de_results, candidates, run_date, channels)
    args.out.mkdir(parents=True, exist_ok=True)
    report_path = args.out / f"Story_Scout_{run_date.isoformat()}.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Report: {report_path}")
    print(f"Long-form outliers: {len(outliers)}")
    print("TL;DR:")
    for family, score in strongest:
        print(f"- {FAMILY_IDEAS[family]} ({score:.1f}×): {GERMAN_ANGLES[family]}")
    if not strongest:
        print("- Пока недостаточно данных, чтобы определить три сильнейших семейства предпосылок.")
    if args.discover:
        print(f"New channel candidates: {len(candidates)}")
        for item in candidates:
            print(f"- {item['channel']} [{item['lang']}] — {item['title']} ({fmt_views(item['views'])})")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
