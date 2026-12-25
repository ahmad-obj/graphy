# Pick a starting file

Run from Graphy. Each command expects a **fresh destination**. Choose one row. Substitute the project path in both columns. Use only projects whose code you trust.

| Copy | Change | Run |
|---|---|---|
| `./studio start drift projects/print` | settings.json for travel print, design.py for landscape | `./studio draw projects/print --still 4` |
| `./studio start meridian projects/dial` | watch name, accent, dial geometry | `./studio draw projects/dial` |
| `./studio start helix projects/lab` | strand density, spin, labels | `./studio draw projects/lab` |
| `./studio start cut projects/cut` | edit.json with three shots and five audio lanes | `./studio preview projects/cut/edit.json` |
| `./studio start cards projects/type` | cards.json and index.jsx | `./studio remotion render projects/type/index.jsx Graphy projects/type/film.mp4 --props=projects/type/cards.json --browser-executable=/path/to/chrome` |
| `./studio start press projects/press` | index.html and GSAP timeline | `./studio hyperframes render projects/press -o projects/press/film.mp4 -w 1` |
| `./studio start stage projects/lock` | stage.json geometry, materials and tracks | `./studio stage projects/lock/stage.json projects/lock/pass draft` |

## Art setup

The first three designs use only NumPy, Pillow, DejaVu fonts and FFmpeg. Edit title, subtitle, accent (hex), seconds and fps in settings.json. Motion uses normalized time from 0 to 1. A six-second scene at 30 fps has 180 frames. Time 6 in still mode gives the last pose. Try a test PNG before rendering. Inspect long titles at phone size even when they fit. Use fonts covering the actual language and adjust the typography in the project copy.

```sh
./studio draw projects/print --still 1 --name opening
./studio draw projects/print --name film
```

Outputs land beside the code. Existing files are protected. The renderer executes design.py and imports render_design.py from that project. Keep all three files together. These animations are silent so editors can build their own mix. To add a timeline with core, use `./studio new projects/assembly projects/print/film.mp4` and change size to [900,1350] to retain the poster crop.

## Core setup

For your own clips, `./studio new projects/interview /absolute/path/to/clip.mp4` creates a 1920×1080 assembly at 30 fps. Set the desired size and trims before reviewing. `./studio init projects/manual` creates a blank 1080×1920 edit, brief and review log. It needs at least one shot. Run new **or** init on a project, never both in sequence.

For a changed cut save another JSON beside the first. Preview a changed shot with its neighbors. Example using the copied cut above:

```sh
./studio variant projects/cut/edit.json projects/cut/square.json 1:1
./studio scope projects/cut/edit.json projects/cut/square.json
./studio preflight projects/cut/square.json
./studio preview projects/cut/square.json
```

For browser compositions keep copies under projects/ so Node can resolve packages. Use the local browser path reported by doctor. The shortcut `./studio film OUT.mp4 --props=FILE.json` always uses the shared motion/index.jsx. For custom JSX use the explicit Remotion command in the table.

## Animation tracks

Save this as tracks.json and run `./studio bake tracks.json keys.json` to get sampled values. See [score.mjs](motion/score.mjs) for easing, lettering, anchoring, particles and projectiles.

```json
{"fps":30,"frames":48,"tracks":{"opacity":[[0,0,"arrive"],[12,1],[47,1]]}}
```

See [editing techniques](docs/techniques.md), [alpha and cue controls](benchmarks/INTEGRATION.md), [Blender schema](benchmarks/STAGE.md) and [recovery](RECOVERY.md).
