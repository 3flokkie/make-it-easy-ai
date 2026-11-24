#!/usr/bin/env python3
"""
GTA 6 Live Stream Auto-Finder + Clipper Loop (Twitch 5M+ Top Streamers).
Queries Twitch live directory for Grand Theft Auto VI sorted by viewers,
filters to mega-creators (>= 5M followers), and attaches live_chat_clipper.py
(zero YouTube bot-cookie blocks, native Twitch IRC hype detection, uploads to NightMode).
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
TWITCH_GQL_URL = "https://gql.twitch.tv/gql"
TWITCH_PUBLIC_CLIENT_ID = "kimne78kx3ncx6brgo4mv6wki5h1ko"
HISTORY_FILE = SCRIPTS_DIR / "live_clip_history.json"
MAX_DAILY_CLIPS = 3
MIN_GAP_SECONDS = 3 * 3600  # Minimum 3 hours between clips to avoid Shorts spam-suppression


def get_today_upload_stats() -> tuple[int, float]:
    """Return (uploads_today_count, seconds_since_last_upload)."""
    if not HISTORY_FILE.exists():
        return 0, 999999.0
    try:
        from datetime import datetime
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        today = time.strftime("%Y-%m-%d")
        count = 0
        latest_ts = 0.0
        for item in data:
            if not isinstance(item, dict) or not item.get("uploaded_id"):
                continue
            trig = str(item.get("triggered_at", ""))
            if trig.startswith(today):
                count += 1
            if trig:
                try:
                    dt = datetime.fromisoformat(trig)
                    latest_ts = max(latest_ts, dt.timestamp())
                except Exception:
                    pass
        gap = (time.time() - latest_ts) if latest_ts > 0 else 999999.0
        return count, gap
    except Exception:
        return 0, 999999.0


def count_today_uploads() -> int:
    return get_today_upload_stats()[0]


def find_live_twitch_gta6(min_subs: int) -> list[dict]:
    query = {
        "query": """query {
          game(name: "Grand Theft Auto VI") {
            streams(first: 20, options: {sort: VIEWER_COUNT}) {
              edges {
                node {
                  viewersCount
                  title
                  broadcaster {
                    login
                    displayName
                    followers { totalCount }
                  }
                }
              }
            }
          }
        }"""
    }
    req = urllib.request.Request(
        TWITCH_GQL_URL,
        data=json.dumps(query).encode("utf-8"),
        headers={
            "Client-ID": TWITCH_PUBLIC_CLIENT_ID,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))

    game = data.get("data", {}).get("game")
    if not game:
        return []

    streams: list[dict] = []
    for edge in game.get("streams", {}).get("edges", []):
        node = edge.get("node") or {}
        b = node.get("broadcaster") or {}
        login = b.get("login")
        if not login:
            continue
        subs = int((b.get("followers") or {}).get("totalCount") or 0)
        viewers = int(node.get("viewersCount") or 0)
        streams.append({
            "id": login,
            "channel": b.get("displayName") or login,
            "subs": subs,
            "viewers": viewers,
            "title": node.get("title") or "GTA 6 Live",
            "url": f"https://www.twitch.tv/{login}",
            "eligible": subs >= min_subs,
        })

    return streams


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-find Twitch GTA 6 live streams (5M+) and run live_chat_clipper.py")
    parser.add_argument("--token", default="token_channel2.pickle")
    parser.add_argument("--max-clips", type=int, default=3)
    parser.add_argument("--min-subs", type=int, default=2_000_000, help="Min channel followers (default 2M)")
    parser.add_argument("--spike-mult", type=float, default=3.5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-upload", action="store_true")
    parser.add_argument("--loop", action="store_true", help="Keep polling continuously every --interval seconds")
    parser.add_argument("--interval", type=int, default=600, help="Seconds between polls when --loop is enabled")
    args = parser.parse_args()

    child_env = os.environ.copy()
    child_env["PATH"] = f"{Path(sys.executable).parent}:/opt/homebrew/bin:/usr/local/bin:{child_env.get('PATH', '')}"

    while True:
        try:
            streams = find_live_twitch_gta6(args.min_subs)
        except Exception as e:
            print(f"⚠️ [{time.strftime('%H:%M:%S')}] Twitch scan failed: {e}", flush=True)
            streams = []

        print(
            f"🔴 [{time.strftime('%H:%M:%S')}] Found {len(streams)} live Twitch GTA 6 streams "
            f"(filtering >= {args.min_subs:,} followers)...",
            flush=True,
        )

        eligible = []
        for s in streams:
            if s["eligible"]:
                print(
                    f"  ✅ [{s['id']}] {s['channel']} ({s['viewers']:,} live | {s['subs']:,} followers) — {s['title']}",
                    flush=True,
                )
                eligible.append(s)
            else:
                print(
                    f"  ⏭️  [{s['id']}] {s['channel']} ({s['subs']:,} < {args.min_subs:,}) — skipped",
                    flush=True,
                )

        if args.dry_run:
            return

        for s in eligible:
            uploaded_today, since_last = get_today_upload_stats()
            remaining = MAX_DAILY_CLIPS - uploaded_today
            if remaining <= 0:
                print(f"🛑 Daily cap reached ({uploaded_today}/{MAX_DAILY_CLIPS} clips today) — sleeping until next check.", flush=True)
                break
            if since_last < MIN_GAP_SECONDS:
                wait_min = int((MIN_GAP_SECONDS - since_last) / 60)
                print(f"⏱️ Spacing guard active ({wait_min} min left before next clip) — skipping burst.", flush=True)
                break
            print(f"\n🚀 Attaching live_chat_clipper ({uploaded_today}/{MAX_DAILY_CLIPS} today): {s['channel']} ({s['viewers']:,} live) — {s['url']}", flush=True)
            cmd = [
                sys.executable,
                "-u",
                str(SCRIPTS_DIR / "live_chat_clipper.py"),
                "--url", s["url"],
                "--token", args.token,
                "--spike-mult", str(args.spike_mult),
                "--clip-sec", "40",
                "--cooldown", "180",
                "--max-clips", "1",
                "--title-prefix", f"GTA 6 {s['channel']}",
            ]
            if args.no_upload:
                cmd.append("--no-upload")
            subprocess.run(cmd, env=child_env)
            time.sleep(5)

        if not args.loop:
            return
        print(f"⏳ Sleeping {args.interval}s before next Twitch GTA 6 live scan...", flush=True)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
