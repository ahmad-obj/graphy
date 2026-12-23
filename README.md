# Graphy Studio

**An AI-native video editing, motion graphics, sound mixing, and delivery QA harness.**

Graphy pairs **five focused agent skills** with a **deterministic `./studio` CLI** uniting FFmpeg, Remotion, HyperFrames + GSAP, Three.js, Blender Cycles, and local ONNX/Whisper/Kokoro models—so modern AI agents (Astra 6.3, Sonnet 5.6, Claude, Codex, Antigravity) spend tokens on story, timing, and visual taste instead of guessing FFmpeg flags or frame math.

---

## Proof & Showcase Works

Real vertical ads, product motion iterations, social recuts, and voice-led tutorials built with Graphy (rendered previews in [`showcase/`](showcase/README.md)):

| Work | Preview | What It Shows |
|---|---|---|
| **Midnight (Urdu E-Commerce Reel)** | [Watch `midnight-v2.mp4`](showcase/weberaise/midnight-v2.mp4) | 55.9s 9:16 narrative with custom UI mockups, comic callouts, sound cues & synced captions |
| **Weberaise • Waqt v2 & Short** | [60s Full](showcase/weberaise/weberaise-waqt-v2.mp4) · [20s Cutdown](showcase/weberaise/weberaise-short.mp4) | Timed chat choreography, Roman Urdu type, and multi-format social cutdowns |
| **Weberaise • Clean vs Review** | [Clean](showcase/weberaise/weberaise-clean.mp4) · [Subtitled](showcase/weberaise/weberaise-review.mp4) | Multi-variant delivery sharing one mastered audio mix |
| **City Pulse • Express Recut** | [Before](showcase/pilots/city-pulse-before.mp4) → [8s After](showcase/pilots/city-pulse-express.mp4) | Hook-first 8s recut with 4-frame wipe & 1-beat music drop ([sheet](showcase/pilots/city-pulse-review.jpg)) |
| **ORBIT • Concept Rebuild** | [v1](showcase/pilots/orbit-v1.mp4) → [v2](showcase/pilots/orbit-v2.mp4) | Iterating from a static dial swap to an 80 BPM gravity-reactive spot ([sheet](showcase/pilots/orbit-v2-review.jpg)) |
| **One Beat Out (Tutorial)** | [Watch `one-beat-out.mp4`](showcase/pilots/one-beat-out.mp4) | Offline Kokoro TTS + captured [`beat.html`](beat.html) controls + A/B beat comparison |

---

## Why Use Graphy

- **Token-lean for modern AI models:** Uses progressive disclosure (`SKILL.md` → 5 specialist skills) and structured JSON reports instead of bloated boilerplate prompts.
- **Deterministic & non-destructive:** Source clips stay untouched; every edit writes sibling timelines (`edit.json` v2), SHA-256 `manifest`/`relink` records, and cached regional draft previews.
- **All-in-one local stack:** Cut, reframe (`9:16`, `16:9`, `4:5`, `1:1`), track patches with polygon foreground holdouts, grade, style ASS captions, render Remotion/GSAP/Blender alpha passes, align speech, duck music, and run automated delivery audits—100% locally.

---

## Prerequisite & Companion Skills

Graphy bundles its own editorial/motion/sound/QA skills (`skills/graphy-*`, linked under `.agents/skills/`) and installs core rendering packages via `./setup`.

### Built-In Capabilities
| Engine / Library | Role in Graphy | Setup Option |
|---|---|---|
| **FFmpeg / ffprobe + OpenTimelineIO** | Timeline assembly, regional cache, color grade, ASS captions, LUFS/peak/black/freeze QA | Core (required) |
| **Remotion 4 + React 19 + Three.js / R3F** | Deterministic frame-based motion graphics & 3D React scenes | Core (`npm`) |
| **HyperFrames + GSAP 3.15** | HTML/CSS/DOM kinetic typography & timeline motion (`motion/html/`) | Core (`npm`) |
| **Blender (`./studio stage`)** | Headless Cycles straight-alpha 3D passes (`pass.mov` + PNG sequence + `StagePass.jsx`) | System Blender 5.2+ |
| **Local AI Stack** | Kokoro TTS, Whisper `tiny.en`, CLIP visual search, wav2vec2 CTC alignment, MiniLM, YuNet, Tesseract OCR | Optional (`--with-ai`, ~678 MB) |
| **CC0 Sound Packs** | 1,450 Kenney/OpenGameArt SFX + 13 Freesound ambient previews | Optional (`--with-sfx`, ~93 MB) |
| **Opus Motion & Video Shotcraft** | 616 parameterized Remotion motions, 33 recipes, and 124 shot cards | Optional (`--with-libs`, ~92 MB) |

### Recommended Companion Skills (Optional)
If your AI agent supports external skill packs, pair Graphy with dedicated syntax skills when writing heavy custom motion code:
- **GSAP skills** (`gsap-core`, `gsap-timeline`, `gsap-plugins`) for DOM/SVG motion
- **Remotion / HyperFrames skills** for React/HTML video compositions
- **Three.js / React Three Fiber skills** and **Blender skills** for custom 3D shaders and geometry
- **Opus Motion** (`library/opus/.claude/skills/opus-motion`) and **Video Shotcraft** (`library/shotcraft/SKILL.md`) installed automatically when you pick `--with-libs`

---

## Installation Guide

### 1. System Prerequisites

**Ubuntu / Debian Linux:**
```sh
sudo apt update && sudo apt install -y ffmpeg nodejs npm python3.12 python3.12-venv curl git fonts-dejavu-core
# Optional: Chromium (for Remotion/HyperFrames/Opus), Tesseract (for OCR), Blender (for 3D stage)
sudo apt install -y chromium tesseract-ocr libtesseract5
```
*(Install [`uv`](https://docs.astral.sh/uv/) if you want ultra-fast Python lock syncing; otherwise `./setup` falls back to standard `pip`.)*

**macOS (Homebrew):**
```sh
brew install ffmpeg node python@3.12 uv font-dejavu
# Optional: Chrome/Chromium, Tesseract, Blender
brew install --cask google-chrome blender
brew install tesseract
```
*(On Linux/macOS, ensure DejaVu Sans or another font is installed—you can override the default caption font anytime via `GRAPHY_FONT="Inter"` and browser path via `GRAPHY_BROWSER=/path/to/chrome`.)*

### 2. Clone & Run the Interactive Setup Wizard

```sh
git clone https://github.com/ahmad-obj/graphy.git
cd graphy
./setup
```

When you run `./setup` in a terminal, a quick wizard asks what you want to install:
1. **Full Studio (Recommended):** Core + AI models (~678 MB) + CC0 sounds (~93 MB) + Opus & Shotcraft (~92 MB)
2. **Core Only (~fast):** FFmpeg timeline, Remotion, HyperFrames/GSAP, and QA checks
3. **Custom:** Pick individual packs (`[Y/n]`) step by step

**For scripts or AI agents (non-interactive flags):**
```sh
./setup --core --yes      # Fast core editing & motion only
./setup --all --yes       # Everything: Core + AI models + CC0 sounds + Opus/Shotcraft
./setup --with-ai --yes   # Core + local AI models
./setup --check           # Inspect what's installed without downloading anything
```

### 3. Verify Installation

```sh
./studio doctor           # Quick check of binaries, packages & optional packs
./studio doctor --deep    # Full check including SHA-256 verification of installed models
```

---

## 5-Minute Quickstart

### Try the Included Example
```sh
./studio preflight examples/cut/edit.json
./studio preview examples/cut/edit.json
```

### Start a New Project
```sh
./studio init projects/my-reel
# Or seed directly from raw clips:
./studio new projects/my-reel /path/to/clip1.mp4 /path/to/clip2.mp4
```

### Use as an AI Agent Skill
1. Install or point your coding agent (Antigravity, Claude Code, Codex, Cursor) to this repository—it auto-discovers [SKILL.md](SKILL.md) and `.agents/skills/graphy-*`.
2. Paste [STARTER.md](STARTER.md) with your brief and media paths.
3. Let the agent edit, generate motion, run `./studio preflight`, inspect `./studio preview`, iterate with `./studio scope`, and finish with `./studio export` + `./studio delivery`.

---

## Key Commands

| Job | Commands |
|---|---|
| **Setup & Health** | `./setup` · `./studio doctor [--deep] [--strict]` |
| **Direction & Init** | `./studio init DIR` · `./studio brief "INTENT"` · `./studio decision TOPIC` |
| **Footage & Search** | `./studio prepare FILE...` · `inspect` · `scenes` · `beats` · `scan` · `select` · `scout` · `visual` · `mark` |
| **Edit & Reframe** | `./studio new` · `preview` · `export` · `swap` · `insert` · `multicam` · `variant` · `portrait` · `ripple` · `stabilize` · `scope` |
| **Track & Composite** | `./studio trace` · `applytrack` · `attach` · `layer` · `grade` · `compare` |
| **Motion & 3D** | `./studio stage` · `film` · `bake` · `remotion` · `hyperframes` · `opus` · `recipe` |
| **Audio & Captions** | `./studio voice` · `words` · `captions` · `style` · `sidecar` · `align` · `cuecheck` · `dialogue` · `duck` · `repair` · `spot` |
| **QA & Relink** | `./studio preflight` · `audit` · `delivery` · `comparecut` · `review` · `manifest` · `relink` |

See [WORKFLOWS.md](WORKFLOWS.md) for JSON schemas (`edit.json` v2) and full parameter examples, [benchmarks/STAGE.md](benchmarks/STAGE.md) for Blender 3D passes, and [RECOVERY.md](RECOVERY.md) for backups and troubleshooting.

---

## Repository Layout

```text
.
├── SKILL.md                  # Root AI skill router (low-token progressive disclosure)
├── STARTER.md                # Copy-paste production brief prompt
├── WORKFLOWS.md              # CLI workflows and edit.json v2 schema
├── RECOVERY.md               # Diagnostics, backups, manifest/relink & recovery
├── setup / bootstrap         # Interactive wizard + SHA-256 verified installer
├── studio                    # Portable CLI dispatcher
├── skills/                   # 5 domain skills (graphy-edit, motion, sound, references, review)
├── .agents/skills/           # Agent auto-discovery symlinks
├── motion/                   # Remotion, HyperFrames/GSAP & Blender stage starter templates
├── library/                  # Genre routes, profiles, catalog indexes & study templates
├── research/                 # Pinned model hashes & CC0 sound manifests
├── showcase/                 # Rendered proof previews (Weberaise + Studio pilots)
├── examples/                 # Minimal runnable smoke project
└── benchmarks/               # Self-contained regression & integration tests
```

---

## License & Attributions

- Graphy Studio is released under the [MIT License](LICENSE) (`Copyright (c) 2026 ahmad-obj`).
- Third-party motion libraries, CC0 sound packs, and local AI model licenses are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
