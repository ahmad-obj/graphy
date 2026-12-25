# Third-Party Notices & Attributions

Graphy Studio integrates or downloads open-source packages, motion catalogs, CC0 sound packs, and local AI weights. Review individual licenses before commercial redistribution.

## Bundled Catalog Metadata & Optional Motion Libraries

### Opus Motion Library (`library/opus`, `library/catalog.json`, `library/opus.tsv`)
- Upstream: https://github.com/GovinduSasanka/opus-motion-library
- License: MIT (`Copyright (c) 2026 Govindu Sasanka`); documentation/style write-ups CC BY 4.0 where noted upstream.
- Includes simplified Natural Earth land outlines (Public Domain) and adapts MIT-licensed work from `lemo-opuscar`, `mg-styles-15`, `pdoom-video`, `ClaudeAnimationBase`, `awesome-opus5-5-videos`, and `awesome-claude-5-5-videos` (CC BY 4.0 index data). See [license](docs/licenses/LICENSE) and [upstream notices](docs/licenses/THIRD_PARTY_NOTICES.md).

### Video Shotcraft (`library/shotcraft`, `library/shots.tsv`)
- Upstream: https://github.com/Vincentwei1021/video-shotcraft
- The bundled index lists shot titles and paths. See the [upstream Apache 2.0 license](docs/licenses/shotcraft.txt) for the reference library.

## Local Models & Vision Weights (`research/model-files.tsv`, `research/ocr.sha256`)

- **OpenCV YuNet** (`models/face/yunet.onnx`): MIT License, `Copyright (c) 2020 Shiqi Yu <shiqi.yu@gmail.com>` (see [research/YUNET-LICENSE](research/YUNET-LICENSE)).
- **faster-whisper (`tiny.en`)** / CTranslate2: MIT License (Systran / OpenAI Whisper weights).
- **Kokoro ONNX (`kokoro-v1.0.onnx`)**: Apache-2.0 / upstream Kokoro model terms (verify voice licensing for commercial distribution).
- **Xenova `all-MiniLM-L6-v2` & `clip-vit-base-patch32` ONNX**: Apache-2.0 / MIT upstream conversions on Hugging Face.
- **Xenova `wav2vec2-base-960h` ONNX**: Apache-2.0.
- **Tesseract `eng.traineddata` (`tessdata_fast`)**: Apache-2.0.

## CC0 Sound Packs (`research/pack-pages.tsv`, `research/field-sounds.json`)

- **Open Game SFX packs** (`engine/fetch_sfx.py`): 18 CC0-1.0 packs from Kenney (`kenney.nl`) and OpenGameArt (`opengameart.org`).
- **Freesound Field Previews** (`engine/fetch_field.py`): 13 CC0-1.0 ambient/texture previews recorded with full creator links in [research/field-sounds.json](research/field-sounds.json). Follow the linked Freesound URLs if you need uncompressed original masters.

## Core Runtime Dependencies

- **Remotion**, **HyperFrames**, **GSAP** (Standard GreenSock license — verify commercial/SaaS terms at `gsap.com` if applicable), **Three.js / React Three Fiber**, **FFmpeg / ffprobe**, **OpenTimelineIO**, **Blender**.

## Showcase Media Origin Notes

- Videos under `showcase/weberaise/` and `showcase/pilots/` are included as rendered portfolio/proof previews.
- Pilot videos use original procedural visuals/audio (note: `city-pulse-*` MIDI synthesis originally used system `TimGM6mb` SoundFont, GPL-2; `one-beat-out.mp4` uses Kokoro `af_heart`).
- `showcase/weberaise/` previews showcase real vertical ad production edits; check voiceover/brand rights separately before reusing any rendered showcase assets outside reviewing Graphy.

## Original editions

The silent renders under showcase/editions are produced by templates/ and showcase/build. The examples use locally installed DejaVu fonts. No font binaries are bundled. The watch name, labels and product details are fictional. The particle film is a visual study. The original Graphy code license does not change upstream terms or clear portfolio media for redistribution.
