---
name: graphy-motion
description: Create original title sequences, animated explainers, UI mockups, product shots, and 3D alpha passes using Remotion, HyperFrames/GSAP, Three.js, Blender stage, and Graphy motion primitives.
---

# Graphy Motion

## Start from a copy

Run `./studio start NAME projects/SLUG`. See STARTER.md for each render command.
- Print or illustration → drift (900×1350), product → meridian (1600×900), science → helix (1080²). Edit settings.json, then `./studio draw projects/SLUG --still 4`. Change design.py for custom geometry. Omit --still for video. Use --name v2 for revisions.
- Typography → press (HTML) or cards (React). Mechanical pass → stage (JSON).
- For an ad, plan one concrete objection, one action that resolves it and a legible response. Show authorized product states. Avoid fabricated metrics, endorsements and unsupported claims. Check the CTA after the transition finishes.

## Engine Selection
- **Remotion (`motion/index.jsx`, `StagePass.jsx`):** Data-driven sequences, deterministic frame logic, React/Three.js scenes, multi-scene renders.
- **HyperFrames + GSAP (`motion/html/`):** Fast DOM/CSS typography, UI cards, vector layouts (`./studio hyperframes lint|check|render`).
- **Blender Cycles (`./studio stage SCENE.json OUT_DIR [draft|master]`):** Physical lighting, shadows, mechanical joints, shader reveals with straight-alpha `pass.mov` + PNGs (`benchmarks/STAGE.md`).
- **Opus / Shotcraft (`./studio opus suggest`, `./studio recipe ID`, `./studio refs`):** Optional component inspiration and shot recipes (verify licenses and aspect ratios).

Load installed specialist skills (GSAP, Remotion, Three.js, Blender) when authoring complex code.

## Composition & Pacing Rules
- Establish the premise and final readable landing pose **before** animating entrances.
- Animate the physical/logical cause first; strip decorative motion that competes with the subject action.
- Size typography around the **longest actual copy line** at the final delivery aspect (check 9:16 phone legibility early).
- Check frame `0`, first legible frame, action climax, and final hold (verify presets/recipes don't clip endings when shortened).
- For product/material variants, keep key light direction and an unmistakable physical anchor steady across cuts.
- Keep reusable curves/particles/ballistics deterministic (`./studio bake` / `motion/score.mjs`).

## Integration
- Overlay `pass.mov` or rendered motion clips onto footage via `./studio layer` (`engine/composite.py`), or embed PNG frames via `motion/StagePass.jsx` in Remotion.
- Check partial-alpha edges over both dark and light backgrounds before master export.
