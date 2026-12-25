# Release review

## Why one local checkout

Rendering needs binaries, fonts, caches, scripts and assets. A short skill can select the right command and keep the rest off the agent’s context. A copy of the full runtime in every agent directory would duplicate dependencies and make edits drift across hosts. Graphy keeps one checkout and offers an optional pointer for other workspaces. The tradeoff is that moving the checkout also requires updating that pointer.

## Migration audit

| Area | Finding in the original studio and first public conversion | Release decision |
|---|---|---|
| Startup | The original assumed an installed workspace. The public wizard defaulted to every pack. | Default to core, offer a two-package art trial, keep the command-line path explicit. |
| Dependencies | Both OpenCV distributions supplied the same cv2 module. Library installation could discard existing folders and silently use a fallback revision. | Keep the variant required by SceneDetect. Stage pinned Git checkouts before installation and preserve unrecognized folders. |
| Agent context | The public skills were shorter but lost some field examples. Catalog search could suggest unavailable private study IDs. | One entry point, five focused guides, bounded decision cards, local notes and [worked parameter examples](techniques.md). |
| Layout | Dozens of Python modules competed with the entry points. | Keep stable launchers at the root. Group implementation under engine/, editable scenes under templates/ and production results under ignored projects/. |
| Editing | The public engine retained masks, tracking, captions, grading, reversible changes and audio lanes. An empty edit passed preflight and new timelines omitted version metadata. | Check the timeline before encoding, propagate failures to the shell and create explicit v2 edits. Retain the JSON alongside every picture-only OTIO interchange. |
| Motion | The original contained project-specific films. Public previews included links to unavailable cuts and lacked editable sources for the hero pieces. | Keep the available archive separate from three reproducible films. Copy seven starters without rewriting shared files. |
| References | Private indexes were correctly omitted. Sampling alone could not create searchable notes. Default S-prefixed references were missed by relinking. | Require an explicit folder, validate prefixes, connect strip, note, cards, refcheck and desk, and keep the index private. |
| Sound and AI | The original workspace already had weights and packs. The public runtime could fail mid-command without them. | Keep local models optional, add missing-model guidance, check pinned assets and distinguish pack presence from import probes. |
| QA | The original had field tests tied to private media. Some published reports linked to missing logs. | Keep portable checks and add an isolated onboarding test. Retain manual review for rights, language, readability and timing. |
| Attribution | An upstream license was described incorrectly and some notices went missing during cleanup. | Preserve separate [upstream notices](../THIRD_PARTY_NOTICES.md). Verify publication rights separately for archive media. |

## Before release

Run `bash benchmarks/check` after installing core. The suite covers CLI behavior, onboarding, note retrieval, revisions, sync, overlays, controls, file identity and tracking. For the optional browser and Blender bridge, run `PYTHONPATH=engine .venv/bin/python benchmarks/bridge.py`. For the original renders use `bash showcase/build projects/rebuild`.

Check the Git diff, including new files, for local paths, secret material, unapproved footage and example data. Check archive brand, voice, asset and music permissions before publication. Recheck any third-party terms for the intended use. Text scans and checksums cannot establish clearance.

The command tests target Linux. Other operating systems, optional pack availability, long-form performance, HDR conversion, right-to-left text layout and platform-specific crops need separate qualification. There is no measured token-saving percentage.
