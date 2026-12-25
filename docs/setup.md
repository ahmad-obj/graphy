# Install only the tools you need

From the checkout run `./setup --help`. Without flags the interactive wizard defaults to core. A scripted shell should choose a profile explicitly. Downloads stay in the checkout where possible. uv may also manage an interpreter in its own user directory.

| Goal | Install | Verify |
|---|---|---|
| Read a brief, decision or catalog entry | Python 3.12, no package install | `./studio decision hierarchy` |
| Posters and procedural videos | `./setup --art` | `./studio artcheck` |
| Edit, review and render | `./setup --core --yes` | `./studio doctor --deep` |
| English transcription, alignment, OCR, CLIP, semantic search, local speech | `./setup --with-ai --yes` | Check ai_models and optional_missing in doctor |
| Effects and field recordings | `./setup --with-sfx --yes` | `./studio sounds "glass"` |
| Opus components and Shotcraft files | `./setup --with-libs --yes` | `./studio opus --help` |

Pack switches include core and can be combined. `./setup --all --yes` requests everything. Model and sound downloads alone add hundreds of MB. The art profile skips npm. Upgrading from art to core uses the same .venv. Keep it dedicated to Graphy because core synchronizes packages and npm ci replaces node_modules. Before upgrading an old installation containing both OpenCV variants, move the old .venv aside to avoid overlapping cv2 files.

## System tools

On Ubuntu 24.04, the following installs the Python fallback and drawing dependencies.

```sh
sudo apt-get update
sudo apt-get install git python3.12 python3.12-venv ffmpeg fonts-dejavu-core fontconfig
```

- For core also provide Node 24 with npm. For OpenCV on minimal Linux images install libgl1 and libglib2.0-0t64 if shared libraries are missing.
- For browser rendering install Chromium or Chrome. Set `GRAPHY_BROWSER` to the absolute executable if detection fails. Use `./studio film` to pass it automatically to the bundled scene. For direct Remotion commands pass `--browser-executable` to avoid an unexpected browser download.
- Blender is an independent install. Test a tiny [stage](../benchmarks/STAGE.md) before a long render.
- Optional packs need Git for libraries, curl for assets and sha256sum or shasum for model verification. OCR needs a system Tesseract shared library. Transcription uses the pinned English model by default. Choose local model directories explicitly. Verify output against the recording.
- DejaVuSans, DejaVuSerif, DejaVuSansMono and DejaVuSans-Bold TTF files must be discoverable by Pillow. Set GRAPHY_FONTS to the directory containing them for art. GRAPHY_FONT is a separate fontconfig family for core.

## Reading diagnostics

The art profile is ready when artcheck passes. Doctor evaluates the larger core. Its exit codes are 0 for a usable core, 2 for a blocked core and 1 for gaps under --strict. A limited result is typical without optional packs. Deep mode probes imports and hashes pinned models. Pack presence checks do not certify that every downloaded tool runs.

If an install fails, correct the first error and rerun that profile. Incomplete library clones stay under .cache. A library without the expected revision marker is preserved. Inspect it and move it aside before retrying. Do not remove projects/ or library/studies.tsv during recovery.

Run `bash benchmarks/check` on a Git checkout after core setup. Use [recovery](../RECOVERY.md) to move media safely.
