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
import os
import shutil
import subprocess
import sys

ROOT = "/Users/sashasyrota/PycharmProjects/WelcomeScreen"
VIDEO_ENGINE = f"{ROOT}/video-engine"
SCRIPTS = f"{ROOT}/scripts"
LOCAL_SYNC = "/Users/sashasyrota/Library/CloudStorage/GoogleDrive-syrotaoleksandr2@gmail.com/Мой диск/WelcomeScreen_LocalSync"
SSH_KEY = "/Users/sashasyrota/Downloads/makeiteasy_key988.pem"
AZURE_HOST = "azureuser@4.233.101.138"
CLAUDE_BIN = "/opt/homebrew/bin/claude"


def run(cmd, cwd=None):
    print(f"[RUN] {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    env = os.environ.copy()
    env["PATH"] = f"/opt/homebrew/bin:{env.get('PATH', '')}"
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def sync_analytics():
    run([
        "scp", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=no",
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
            "scp", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=no",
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
    if not args.skip_claude:
        generate_3d_scene_with_claude(args.topic, args.comp, args.slug)
    render_qa_and_deploy(args.comp, args.prefix, args.slug)


if __name__ == "__main__":
    main()
