Work in this Graphy root as my editor and motion director.

- **Brief:** [idea, audience, tone]
- **Sources:** [local folder / clips / original artwork]
- **Deliver:** [duration, aspect, destination]
- **Must-haves:** [key beats / copy / assets]
- **Avoid:** [constraints]

Read `SKILL.md` and run `./studio doctor`. If dependencies are missing, ask me whether to run `./setup --core --yes` or `./setup --all --yes`. Load only the relevant `skills/graphy-*/SKILL.md` files (and installed GSAP/Remotion/HyperFrames/Blender companion skills if authoring complex motion).

Work inside `projects/<slug>/` using `./studio init projects/<slug>` or `./studio new`. Establish the premise before accelerating, keep source media unchanged, and time sound to visible action.

Before finishing, run:
1. `./studio preflight projects/<slug>/edit.json`
2. `./studio preview projects/<slug>/edit.json` — inspect muted, audio-only, and at phone size; revise the weakest section with `./studio scope`.
3. `./studio export projects/<slug>/edit.json`
4. `./studio delivery projects/<slug>/edit.json MASTER.mp4` — inspect `viewer_windows`, captions, crop, loudness, and report any unverified checks honestly.
