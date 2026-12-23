---
name: graphy-studio
description: Local AI video editing, motion graphics, sound mixing, 3D alpha passes, and delivery QA harness. Use when editing footage, building Remotion/GSAP/Blender motion videos, syncing audio/captions, or running preflight and review checks via ./studio.
---

# Graphy Studio

Use `./studio` as your deterministic editing, motion, audio, and QA backbone. Keep creative judgment and composition in your own code/decisions; rely on `./studio` for frame-accurate rendering, caching, sync/loudness measurements, and delivery gates.

## First-Run Check
Before running commands, check if `.venv` and `node_modules` exist (`./studio doctor`).
- If missing, **ask the user** whether they want Core only (`./setup --core --yes`) or Full Studio with AI models, CC0 sounds & motion libraries (`./setup --all --yes`). Never run `./setup` without flags in a non-interactive shell.

## Specialist Routing (Load Only What Fits)
- **Cutting, pacing, reframing, tracking, story:** `skills/graphy-edit/SKILL.md`
- **Motion graphics (Remotion, HyperFrames/GSAP, Blender 3D):** `skills/graphy-motion/SKILL.md`
- **Dialogue cleanup, beat sync, foley, loudness:** `skills/graphy-sound/SKILL.md`
- **Indexing & researching user-supplied references:** `skills/graphy-references/SKILL.md`
- **Preflight, A/B checks, delivery QA:** `skills/graphy-review/SKILL.md`

## Companion Skills (Use If Installed)
Graphy intentionally stays token-lean. When writing complex motion code, also invoke installed domain skills for **GSAP**, **Remotion**, **HyperFrames**, **Three.js / React Three Fiber**, **Blender**, **Opus Motion** (`library/opus`), or **Video Shotcraft** (`library/shotcraft`).

## Quick Workflow
1. Scaffold workspace: `./studio init projects/<slug>` (or `./studio new projects/<slug> CLIP...`). Keep originals untouched.
2. Route & inspect: `./studio brief "<intent>"`, `./studio decision <topic>`, `./studio prepare CLIP...`
3. Build cut (`edit.json` v2) or motion pass (`Remotion`, `HyperFrames/GSAP`, `./studio stage`).
4. Fast draft: `./studio preflight projects/<slug>/edit.json && ./studio preview projects/<slug>/edit.json`
5. Revise selectively (`./studio scope old.json new.json`), then export & verify:
   `./studio export projects/<slug>/edit.json` -> `./studio delivery projects/<slug>/edit.json MASTER.mp4`
