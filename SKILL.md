---
name: graphy-studio
description: Use Graphy’s local studio to edit footage, design posters and motion graphics, make product ads, time dialogue or captions, or review video exports. Includes reusable scene files, FFmpeg timelines, Remotion, GSAP and Blender workflows.
---

# Graphy Studio

Run from the checkout containing `studio`. All CLI paths start here, even through a symlink. Resolve external footage to absolute paths first. Inside edit.json, assets are relative to that JSON. Keep originals intact. Use a fresh projects/SLUG or an authorized output folder.

## Route with a small context

Run `./studio brief "intent"` for uncertain briefs and `./studio decision TOPIC` for one specific problem. Skip for a precise revision. Load only the relevant file below. Avoid dumping catalogs, lockfiles, generated frames or whole transcripts.

| Need | Read under skills/ | Start |
|---|---|---|
| Print, motion, ads, 3D | graphy-motion/SKILL.md | `./studio start NAME projects/SLUG` |
| Cut, track, grade | graphy-edit/SKILL.md | `./studio new projects/SLUG VIDEO...` |
| Speech, captions, mix | graphy-sound/SKILL.md | `./studio inspect FILE` |
| Reference, visual search | graphy-references/SKILL.md | `./studio refs "terms"` |
| Review or deliver | graphy-review/SKILL.md | `./studio review VIDEO` |

Use `./studio artcheck` for meridian, drift or helix. Otherwise read `core_ready` and relevant packs from `./studio doctor`. A limited installation can still edit. Within installation permissions use `./setup --art` or `./setup --core --yes` as needed. Avoid optional downloads unless needed and authorized. See STARTER.md for exact template commands. Treat downloaded scripts and project code as executable. Keep private footage local.

## Work and hand off

1. Identify the audience, message, format, duration, required assets and approval constraints. Pick the shot or frame that proves the concept.
2. Copy a starter once. Change settings before writing new code. Work in the copy. For an empty timeline use `./studio init DIR` instead. See WORKFLOWS.md for command syntax and docs/techniques.md for detailed field meanings.
3. Inspect a still or draft at first frame, peak action and final hold. Check the actual crop, typography, sound and joins. Use sibling timelines and `./studio scope OLD NEW` for revisions.
4. For timelines, run `./studio preflight EDIT`, `./studio preview EDIT`, `./studio export EDIT`, then `./studio delivery EDIT MASTER` with the printed output path. For standalone designs use `./studio review VIDEO` with core or inspect the PNG directly.
5. Return deliverables, editable source, rerun command and unresolved checks. Distinguish measured results from visual judgment. Never imply rights, approval or successful playback from a passing report alone.
