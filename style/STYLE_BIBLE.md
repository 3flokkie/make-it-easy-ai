# STYLE BIBLE — Make It Easy AI shorts (v0, 2026-11-24)

Target: flat drawn characters inside a detailed, lit 3D world (reference: `~/Downloads/v26044gc0000dc1kg1vog65hhnrgjtog.MP4`, the style dissected by «Золотые Чеки», YouTube duRR5a7QI18).
Measured with `scripts/style/measure_reel.py` (picture area above captions, 10 fps sampling). Every new render is measured against this table before it is shown.

## Camera & editing (measured on 5 references, medians; range in brackets)

| metric | references (n=5) | our v4 (rejected) | rule |
|---|---|---|---|
| length | 59–65 s | 40 s | 55–62 s |
| avg shot length | 3.6 s [1.8–6.6] | 5.1 s | a cut every 2.5–4.5 s |
| static frames | 41 % [32–61] | 86 % | 35–50 % |
| push-in frames | 27 % [19–30] | 5 % | 20–30 % |
| pull-out frames | 21 % [7–30] | 5 % | 15–30 % |
| pan frames | 11 % [9–15] | 4 % | 8–15 % |
| zoom speed when moving | 0.41 %/frame [0.39–0.45] | 0.13 %/frame | 0.35–0.50 %/frame |
| detail (Laplacian var.) | 1159 [935–1935] | 1455 | ≥ 1000 (not our problem) |

References: `~/Downloads/v26044gc0000dc1kg1vog65hhnrgjtog.MP4` (space station), `…dbs7pbnog65rkvdm0as0` (canyon railway), `…dbsanrvog65k540epmfg` (chemist lab), `…dbubdd7og65g1pu6psfg` (sheriff & tree), `…dbullmnog65khe536u3g` (samurai camp).

## Picture (from the 5 references + «Золотые Чеки» frames)
- Worlds look like a game-engine 3D render: real light (sun, lamps, moon, fire), shadows, fog/depth of field, detailed materials. Locations change every scene (canyon, lab, highway, camp).
- Shots: wide establishing, low angle, face close-ups, top-down; characters small in wide shots, big in close-ups.
- Captions: ONE word at a time, big, white with a dark stroke, centred around 60–65 % of the frame height.
- Outline 2–6 px, black, on characters and world objects. Never ~11 px.
- Characters flat 2D: simple round white face, small features, thin limbs; the world around them is volumetric with real light (lamps, moon, windows), depth and texture.
- No fades to black between scenes.

## Colour harmony (measured on 6 references)
- Character accent (clothes) vs world hue: 113–153° apart in 4 of 6 references (near-complementary), ~40° in 2 (warm lab, green field).
- Rule: clothes ≈ world hue + 150° (or +210°), saturated (S≈0.7, L≈0.5); pants dark and desaturated. Tool: `scripts/style/palette.py <world.png>`.
- The character is lit by the scene: tint by the world light, rim on the side of the key light, cast shadow on the floor (FlatGuy `light`).
- Worlds are generated FOR the characters: eye-level camera, straight horizon ~45 %, empty floor in the lower half.

## Voice
- Gemini TTS **Charon**, whole script in ONE call (per-line synthesis sounds robotic). Word timings via faster-whisper. Say «нейросеть» instead of «ИИ» in voiced text. Master −14 LUFS.

## Audience
- 25–34, AI × money × business. Adult, slightly ironic tone — not a kids' cartoon.

## Rejected (do not repeat)
- photoreal / "real" generated images, Open Peeps, round kids' mascots, thick-outline code doodles, flat UI cards on dark grids, mostly static camera.
