# Make It Easy AI – Werkzeuge für die Videoproduktion

Python-Skripte, mit denen ich Videos für meine YouTube-Kanäle produziere: von der Sprachaufnahme bis zum geprüften, fertigen Video.

## Ablauf

1. **Sprache:** Sprachaufnahme erzeugen oder einlesen, Pausen bereinigen, Wort-Zeitstempel mit Whisper (`voice/`).
2. **Bild:** Szenen rendern mit Remotion und Blender (das Projekt dazu liegt in einem privaten Repository).
3. **Ton und Prüfung:** Lautheit angleichen, Format, Ton und Bildrhythmus automatisch messen (`style/`).
4. **Veröffentlichung und Auswertung:** Upload über die YouTube-API, Statistiken (`uploader.py`, `analytics_optimizer.py`).

## Wichtige Dateien

- `make_reel.py`: baut ein Kurzvideo aus einer Beschreibungsdatei
- `make_long.py`: baut lange Videos
- `scout/`: sucht Themenideen anhand öffentlicher Videodaten
- `_archive/`: alte Skripte, nicht mehr in Benutzung

## Hinweis

Arbeits-Repository für den eigenen Gebrauch, kein fertiges Paket. Zugangsdaten sind nicht enthalten.
Entwickelt mit Unterstützung von KI-Werkzeugen.
