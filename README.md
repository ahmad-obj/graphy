# Graphy Studio

**Give your coding agent a local motion studio.** Start with a brief, render a frame, then revise the shot without rebuilding the pipeline.

[![Three original Graphy animations showing a mountain poster, a machined watch dial and a rotating particle helix](showcase/editions/reel.webp)](showcase/editions/reel.mp4)

[Watch the reel](showcase/editions/reel.mp4) · [Browse all films](showcase/README.md) · [Copy a prompt](docs/prompts.md) · [Open the agent skill](SKILL.md)

Graphy pairs a small instruction file with a working studio on disk. Your agent can copy a scene, find a shot, edit a JSON timeline and render a draft with the same commands you use. The editable files stay in your project. A revision can be as small as changing one line of copy.

## Make your first piece

Start with Bash, FFmpeg with libx264, ffprobe, DejaVu fonts, and either uv or Python 3.12 with venv and pip. Linux is the tested target. Use WSL for Windows. Other platforms may need different binaries or wheels.

```sh
git clone --depth 1 https://github.com/ahmad-obj/graphy.git
cd graphy
./setup --art
./studio start drift projects/poster
./studio draw projects/poster --still 4
```

Open **projects/poster/art.png**. Change the title and accent in **projects/poster/settings.json**, then run the following to render **art.mp4**.

```sh
./studio draw projects/poster
```

Use `--name v2` for a fresh output. The art install needs just two Python packages. It runs without a browser, Node, a GPU, model weights or an API key. The agent you choose may have its own requirements.

| Start with | Make | Edit |
|---|---|---|
| [Drift](showcase/editions/drift.mp4) | A travel print with layered parallax | [Landscape, typography and color](templates/drift) |
| [Meridian](showcase/editions/meridian.mp4) | A product spot with a macro reveal | [Dial, reflections and hands](templates/meridian) |
| [Helix](showcase/editions/helix.mp4) | A square science ident | [Particle field and camera](templates/helix) |
| [City Pulse before](showcase/pilots/city-pulse-before.mp4) → [after](showcase/pilots/city-pulse-express.mp4) | See a social recut | [Inspect the change](showcase/pilots/city-pulse-review.jpg) |

The three new studies have runnable source. The [production archive](showcase/README.md) also includes a voice-led tutorial and vertical ads.

## Give an agent the controls

Open this checkout in your coding agent. Point it at [SKILL.md](SKILL.md). Graphy includes [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) and project skill links under .agents/skills. Discovery varies by client. Try this after the art install.

> Use Graphy to create a silent six-second launch film for a fictional watch called Aster. Copy meridian into projects/aster, change the copy and accent, and show the watch face before revealing the name. Inspect the first frame, reveal and final hold. Deliver the movie, a poster and the editable files.

<details>
<summary>Use one installation from several workspaces</summary>

Keep this checkout at a stable path. Run **one** command from Graphy to write a small pointer into a skills directory your agent reads.

```sh
python3 engine/connect.py "$HOME/.agents/skills"
# Or for Claude Code
python3 engine/connect.py "$HOME/.claude/skills"
```

This creates only graphy-studio/SKILL.md in the chosen directory. It refuses to replace an existing folder. Reload your agent as needed. The pointer records the absolute checkout path. If you move Graphy, update the pointer. To disconnect, remove just the generated pointer you created. The agent needs permission to read the checkout, write its project and access any footage you specify.

</details>

## Edit footage

Core adds the Python editing and analysis stack plus Node tooling. Install Node 24 and npm first. Allow several GB for dependencies, downloads and render caches. Add Chromium or Chrome for browser renders, Blender for 3D, fontconfig and FFmpeg with subtitles and drawtext for caption work. See [setup details](docs/setup.md).

```sh
./setup --core --yes
./studio start cut projects/first
./studio preflight projects/first/edit.json
./studio preview projects/first/edit.json
./studio export projects/first/edit.json
./studio delivery projects/first/edit.json projects/first/master-1-end.mp4
```

That renders the included **6.5-second, three-shot** example. Later exports get versioned names. Pass the path printed by export to delivery. The report flags technical issues and points to moments worth watching. Review the actual cut before signing off.

For your own footage, run `./studio new projects/story "/absolute/path/to/video.mp4"`. Edit trim points in edit.json. Save changes alongside the original and use `./studio scope OLD.json NEW.json` to find the affected shots. A crop, title or timing change can then be reviewed in context.

## How the studio fits together

| Need | Entry point |
|---|---|
| Choose an approach | `./studio brief "vertical product ad"` · 24 routes |
| Resolve a specific issue | `./studio decision hierarchy` · 20 worked decisions |
| Copy a complete starting point | [Seven starters](STARTER.md) including Remotion, GSAP and Blender |
| Cut, reframe, track, layer, caption or mix | [Command guide](WORKFLOWS.md) · [Detailed examples](docs/techniques.md) |
| Study authorized clips locally | [Reference workflow](skills/graphy-references/SKILL.md) |
| Diagnose or restore a project | [Setup](docs/setup.md) · [Backup and relinking](RECOVERY.md) |
| Inspect the design decisions or contribute | [Release review](docs/review.md) · [Integration checks](benchmarks/INTEGRATION.md) |

**Local by default.** Installs fetch dependencies. Optional packs include model weights, sound libraries and shot references. Normal timeline and art renders run locally. An external agent or third-party tool may have its own network behavior. Keep footage under ignored projects/, and review what you share.

Graphy targets SDR workflows. Automated tracking, speech timing, loudness and visual rankings need human review. OTIO export carries picture cuts only. Graphy does not grant rights to third-party footage, voices, fonts or branding.

[MIT license for Graphy code](LICENSE) · [Dependency and showcase notices](THIRD_PARTY_NOTICES.md)
