---
name: graphy-sound
description: Plan music, dialogue cleanup, ambience, sound cues, loudness, and synchronization in Graphy edits.
---

# Graphy Sound

## Core Workflow
1. **Dialogue first:** Isolate speech cleanly. Use `./studio dialogue IN OUT.wav light|noise|clicks` and compare dry vs. treated at matched loudness via `./studio matchlevel`. Avoid over-gating natural breaths.
2. **Targeted cleanup:** Use `./studio repair` for clean room-tone patches and `./studio soften` for manually verified plosives/breaths (`benchmarks/INTEGRATION.md`).
3. **Word timing & captions:** Run `./studio words FILE`, `./studio cuecheck AUDIO WORDS.json`, or English forced alignment via `./studio align STEM WORDS.json START LEN`. Never auto-snap to raw energy spikes blindly.
4. **Music & beat sync:** Detect beat candidates (`./studio beats MUSIC`), inspect energy accents (`./studio accents`), or preview beat drop/mute points locally in `motion/beat.html` (48 kHz WAV export).
5. **Mix & cues:** Duck music under dialogue with `./studio duck` (editable envelope points), spot impact cues to exact contact frames with `./studio spot`, or audition CC0 packs via `./studio sounds` / `./studio audition`.

## Delivery Checks
- Run `./studio sync` / `./studio drift` on shared stems and verify lip/action sync by ear and frame inspection.
- Target sensible integrated loudness (`~-14 to -17 LUFS` for social/web, true peak `< -1.0 dBTP`); fix clipping sources before relying on the limiter.
- Check playback on small phone speakers and mono compatibility.
