# Archived 17.12.2026 (project revision)
Dead pipelines, not imported by any live script (checked with grep). Kept for reference, never run them:
GTA channel (now the German story channel «Was dann?»): gta6_autopilot, gta6_live_autopilot, stream_clipper.
KEPT in scripts/ on purpose (17.12 re-check): live_chat_clipper.py + *_history.json (analytics_optimizer imports/reads them), gemini_client.py (imported by voice/gemini_tts.py and sprites/*).
Old reel/long-form factories replaced by make_reel.py + toonkit/world_v2: main-pipeline, longform_factory, auto_studio_pipeline, daily_autoposter, claude_director.
Paid / dead APIs: check_quota (ElevenLabs). mie_stats: one-off stats.
The Azure server runs its OWN copies (queue_poster, comment_autoreply, analytics_optimizer, first_comment) — this archive does not touch it.
