---
name: graphy-motion
description: Create original title sequences, animated explainers, UI mockups, product shots, and 3D alpha passes using Remotion, HyperFrames/GSAP, Three.js, Blender stage, and Graphy motion primitives.
---

# Graphy Motion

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
- Overlay `pass.mov` or rendered motion clips onto footage via `./studio layer` (`composite.py`), or embed PNG frames via `motion/StagePass.jsx` in Remotion.
- Check partial-alpha edges over both dark and light backgrounds before master export.
