#!/usr/bin/env python3
"""
Auto Studio Pipeline — Make It Easy AI
Оркестратор полного цикла:
1. Забирает свежий optimizer_summary.md с Azure VM (аналитика удержания/CTR).
2. Запускает Claude Code (/opt/homebrew/bin/claude) для генерации уникальной Three.js PBR 3D-сцены.
3. Делает QA-стопкадр (--gl=angle).
4. Рендерит RU/EN/DE (60fps, --crf=14, --concurrency=2 --gl=angle), синхронизирует в LocalSync и заливает в очереди Azure.
"""
import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.request

ROOT = "/Users/sashasyrota/PycharmProjects/WelcomeScreen"
VIDEO_ENGINE = f"{ROOT}/video-engine"
SCRIPTS = f"{ROOT}/scripts"
LOCAL_SYNC = "/Users/sashasyrota/Library/CloudStorage/GoogleDrive-syrotaoleksandr2@gmail.com/Мой диск/WelcomeScreen_LocalSync"
SSH_KEY = os.getenv("AZURE_SSH_KEY") or next((p for p in (os.path.expanduser("~/.ssh/makeiteasy_key988.pem"), "/Users/sashasyrota/Downloads/makeiteasy_key988.pem") if os.path.exists(p)), os.path.expanduser("~/.ssh/makeiteasy_key988.pem"))
AZURE_HOST = "azureuser@4.233.101.138"
CLAUDE_BIN = "/opt/homebrew/bin/claude"


def run(cmd, cwd=None):
    print(f"[RUN] {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    env = os.environ.copy()
    env["PATH"] = f"/opt/homebrew/bin:{env.get('PATH', '')}"
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def load_env():
    env_path = f"{SCRIPTS}/.env"
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def ensure_voice_and_words(topic: str, slug: str):
    load_env()
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    el_key = os.environ.get("ELEVENLABS_API_KEY", "")
    voice_id = "pNInz6obpgDQGcFmaJgB"  # Adam

    for lang in ("ru", "en", "de"):
        out_dir = f"{VIDEO_ENGINE}/public/{slug}_{lang}"
        mp3_path = f"{out_dir}/voice.mp3"
        words_path = f"{out_dir}/words.json"
        if os.path.exists(mp3_path) and os.path.exists(words_path):
            print(f"[VOICE] Already exists: {slug}_{lang}")
            continue
        if not gemini_key or not el_key:
            print(f"[VOICE] Skip {lang}: missing GEMINI_API_KEY or ELEVENLABS_API_KEY")
            continue

        os.makedirs(out_dir, exist_ok=True)
        lang_name = {"ru": "Russian", "en": "English", "de": "German"}[lang]
        g_req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",  # key goes in a header, never in the URL (URLs end up in tracebacks/logs)
            data=json.dumps({
                "contents": [{
                    "parts": [{
                        "text": f"Write a punchy 60-second YouTube Shorts narration script in {lang_name} about: {topic}. Plain spoken text only, no stage directions, no markdown."
                    }]
                }]
            }).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key},
        )
        with urllib.request.urlopen(g_req, timeout=30) as resp:
            g_data = json.loads(resp.read().decode())
        script_text = g_data["candidates"][0]["content"]["parts"][0]["text"].strip()

        el_req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
            data=json.dumps({
                "text": script_text,
                "model_id": "eleven_multilingual_v2",
            }).encode(),
            headers={"Content-Type": "application/json", "xi-api-key": el_key},
        )
        with urllib.request.urlopen(el_req, timeout=60) as resp:
            el_data = json.loads(resp.read().decode())

        with open(mp3_path, "wb") as f:
            f.write(base64.b64decode(el_data["audio_base64"]))

        align = el_data.get("alignment", {})
        chars = align.get("characters", [])
        starts = align.get("character_start_times_seconds", [])
        ends = align.get("character_end_times_seconds", [])
        words = []
        cur_w, w_start, w_end = "", None, 0.0
        for ch, st, en in zip(chars, starts, ends):
            if ch.isspace():
                if cur_w:
                    words.append({"word": cur_w, "start": round(w_start, 3), "end": round(w_end, 3)})
                    cur_w, w_start = "", None
            else:
                if w_start is None:
                    w_start = st
                cur_w += ch
                w_end = en
        if cur_w:
            words.append({"word": cur_w, "start": round(w_start, 3), "end": round(w_end, 3)})

        with open(words_path, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False, indent=2)
        print(f"[VOICE] Generated {slug}_{lang} ({len(words)} words)")


def sync_analytics():
    run([
        "scp", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=accept-new",
        f"{AZURE_HOST}:~/app/scripts/optimizer_summary.md",
        f"{SCRIPTS}/optimizer_summary.md",
    ])


def generate_3d_scene_with_claude(topic: str, comp_name: str, slug: str):
    summary_path = f"{SCRIPTS}/optimizer_summary.md"
    summary = ""
    if os.path.exists(summary_path):
        with open(summary_path, "r", encoding="utf-8") as f:
            summary = f.read()[:2000]

    prompt = (
        f"Ты арт-директор Make It Easy AI. Создай новый уникальный Three.js PBR 3D-компонент "
        f"{VIDEO_ENGINE}/src/{comp_name}.tsx для темы '{topic}' (slug: {slug}). "
        f"Используй @remotion/three ThreeCanvas, useThree, RoomEnvironment, MeshPhysicalMaterial, "
        f"поддержку lang: 'ru' | 'en' | 'de' с >=25% визуальной уникальности (палитры и углы камеры), "
        f"пилюли субтитров bottom: 165px и voice.mp3 из public/{slug}_${{lang}}/voice.mp3. "
        f"Зарегистрируй {comp_name}, {comp_name}En, {comp_name}De в {VIDEO_ENGINE}/src/Root.tsx. "
        f"Учти аналитику канала:\n{summary}"
    )
    run([
        CLAUDE_BIN, "-p", prompt,
        "--allowedTools", "Read,Write,Edit,Bash",
    ], cwd=VIDEO_ENGINE)


def render_qa_and_deploy(comp_name: str, prefix: str, slug: str):
    qa_out = f"/tmp/{slug}_qa.png"
    run([
        "npx", "remotion", "still", "src/index.ts", comp_name, qa_out,
        "--frame=180", "--gl=angle",
    ], cwd=VIDEO_ENGINE)
    print(f"[QA] Saved {qa_out}")

    variants = [
        (comp_name, f"{prefix}_{slug}_ru_60fps.mp4", "queue"),
        (f"{comp_name}En", f"{prefix}_{slug}_en_60fps.mp4", "queue_en"),
        (f"{comp_name}De", f"{prefix}_{slug}_de_60fps.mp4", "queue_de"),
    ]
    for comp, filename, queue_dir in variants:
        out_path = f"{VIDEO_ENGINE}/out/{filename}"
        run([
            "npx", "remotion", "render", "src/index.ts", comp, out_path,
            "--gl=angle", "--concurrency=2", "--crf=14",
        ], cwd=VIDEO_ENGINE)
        shutil.copy2(out_path, f"{LOCAL_SYNC}/{filename}")
        run([
            "scp", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=accept-new",
            out_path, f"{AZURE_HOST}:~/app/{queue_dir}/{filename}",
        ])
        print(f"[DEPLOYED] {filename} -> {queue_dir}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True, help="Тема ролика")
    parser.add_argument("--comp", required=True, help="Имя React-компонента, например BlackHole3dReel")
    parser.add_argument("--slug", required=True, help="Slug папки в public/, например black_hole_3d")
    parser.add_argument("--prefix", required=True, help="Префикс очереди, например 08")
    parser.add_argument("--skip-claude", action="store_true", help="Пропустить генерацию сцены")
    args = parser.parse_args()

    sync_analytics()
    ensure_voice_and_words(args.topic, args.slug)
    if not args.skip_claude:
        generate_3d_scene_with_claude(args.topic, args.comp, args.slug)
    render_qa_and_deploy(args.comp, args.prefix, args.slug)


if __name__ == "__main__":
    main()
