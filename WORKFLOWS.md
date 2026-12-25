# Graphy Operator Guide

Run commands from Graphy. CLI paths resolve from the checkout even through a symlink. Timeline asset paths resolve beside edit.json. Source files stay untouched; keep timelines, stems, and reports inside `projects/<slug>/`.

See [copyable starters](STARTER.md) and [parameter examples](docs/techniques.md). Preflight exits 1 for reported issues. Delivery exits 1 on technical failure. Manual review remains required.

## 1. Timeline Schema (`edit.json` v2)

```json
{
  "version": 2,
  "size": [1080, 1920],
  "fps": 30,
  "subs": "captions.srt",
  "caption_style": "social",
  "shots": [
    {
      "id": "opening",
      "src": "clip.mp4",
      "in": 1.5,
      "seconds": 4.0,
      "speed": 1.0,
      "focus": 0.5,
      "focus_keys": [[0, 0.4], [2, 0.55]],
      "mirror": false,
      "mute": false,
      "gain": 1.0,
      "fade": 0.25,
      "grade": "warm",
      "title": "Short static label",
      "reveal": 3.0,
      "hold": 1.0,
      "masks": [{"range": [1, 2], "rect": [0.1, 0.1, 0.2, 0.15]}],
      "layers": []
    }
  ],
  "audio": [
    {
      "src": "music.wav",
      "role": "music",
      "at": 0,
      "in": 0,
      "seconds": 5.0,
      "gain": 0.4,
      "fade_in": 0.2,
      "fade_out": 0.5,
      "envelope": [[0, 1], [1, 0.3], [4, 0.3], [4.5, 1]]
    }
  ]
}
```

- **Canvas sizes:** Always use even dimensions (`[1080, 1920]`, `[1080, 1080]`, `[1920, 1080]`).
- **Grades:** Named presets (`warm`, `mono`, `punch`) or dict via `./studio grade`.
- **Caching:** Uncaptioned drafts reuse cached regional previews automatically; bypass with `GRAPHY_NO_REUSE=1`.

## 2. Direction & Footage Discovery

```sh
./studio init projects/my-reel
./studio brief "vertical product demo"
./studio decision mechanism
./studio prepare clip.mp4
./studio scan clip.mp4 2 0 30
./studio select "pricing" clip.mp4 0 30 2
./studio scout "laptop then hands" clip.mp4 0 12 0.4
./studio visual "dark workspace" clip.mp4 other.mp4
./studio mark clip.mp4 12.4 12.6 "hero shot"
```

- `scout` accepts up to 240 samples per window (`0.1–8s` step, up to `180s`). Use `"first then second"` for ordered actions or `"motion=right"` for directional motion.
- `mark` saves human-verified timestamps keyed by file SHA-256 digest under `projects/selects/`.

## 3. Reversible Picture Revisions

```sh
./studio swap EDIT NEW.json 2 CLIP 0.4
./studio insert EDIT NEW.json CLIP 3 1.5
./studio multicam EDIT NEW.json ANGLE 3 1.5
./studio variant EDIT NEW.json 9:16
./studio portrait EDIT NEW.json 0.5
./studio retime EDIT NEW.json 1 CURVE.json
./studio cover EDIT NEW.json 1 BOXES.json
./studio ripple EDIT NEW.json 4.5 5.8
./studio stabilize EDIT NEW.json 2 8
./studio scope OLD.json NEW.json
./studio otio EDIT OUT.otio
```

- All revision commands write sibling timelines without mutating the parent JSON.
- `scope` compares two sibling edits and prints exact one-based shot ranges (`./studio preview EDIT FIRST LAST`) covering changed picture/audio plus adjacent shots.

## 4. Tracking, Foreground Holdouts & Layers

```sh
./studio trace EDIT 1 728 696 248 348 [FIXES.json]
./studio applytrack EDIT NEW.json 1 TRACK.json portrait|cover
./studio attach EDIT NEW.json 1 TRACK.json ART.png CONFIG.json
./studio layer EDIT NEW.json 1 ASSET CONFIG.json
```

See [benchmarks/INTEGRATION.md](benchmarks/INTEGRATION.md) for `attach` polygon foregrounds and `layer` keyframe schemas. Automated boxes/covers must be manually verified frame-by-frame.

## 5. Color & Styled Captions

```sh
./studio compare REF 1.2 CANDIDATE 2.4 0.2,0.2,0.25,0.35
./studio grade EDIT GRADED.json 2 0.03 1.04 0.98 -0.02
./studio style EDIT SUBTITLED.json social|interview|top
./studio sidecar SUBTITLED.json DELIVERY.ass
```

`engine/captions_style.py` measures text against `GRAPHY_FONT` (default `DejaVu Sans`), balances up to 2 lines, rejects overlaps/markup, and cycles speaker colors (`Speaker: text`).

## 6. Motion Engines & Blender Stage

```sh
./studio bake TRACKS.json KEYS.json
./studio film projects/my-reel/study.mp4 --props=projects/my-reel/cards.json
./studio remotion studio motion/index.jsx --no-open
./studio hyperframes lint motion/html
./studio hyperframes render motion/html -o projects/my-reel/press.mp4 -w 1
./studio stage SCENE.json projects/my-reel/pass01 [draft|master]
./studio opus suggest "quiet night title" --limit 3
./studio recipe starfield-night
```

See [benchmarks/STAGE.md](benchmarks/STAGE.md) for the Blender Cycles straight-alpha `stage.json` contract (`pass.mov` + `frame%04d.png` + `StagePass.jsx`).

## 7. Audio, Speech, Sync & Delivery

```sh
./studio voice script.txt narration.wav [af_heart]
./studio words master.mp4 [LOCAL_MODEL_DIR]
./studio captions words.json draft.srt 5
./studio dialogue raw.wav clean.wav light|noise|clicks
./studio cuecheck clean.wav words.json 0 60
./studio align clean.wav words.json 0 15
./studio pauses clean.wav 10-13 14-17
./studio repair dry.wav patched.wav 4.92 5.08 9.5 12
./studio matchlevel dry.wav clean.wav compare_dir
./studio duck EDIT DUCKED.json 1 2 9
./studio soften clean.wav soft.wav EVENTS.json
./studio spot EDIT SPOTTED.json CUES.json
./studio sounds "metal heavy"
./studio audition "room tone"
./studio preflight EDIT
./studio preview EDIT [FIRST LAST]
./studio export EDIT [FIRST LAST]
./studio delivery EDIT MASTER.mp4 [REF_AUDIO EXPECTED_MS]
./studio comparecut BEFORE.mp4 AFTER.mp4 0 3 9 18
```
