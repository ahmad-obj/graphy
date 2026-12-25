---
name: graphy-references
description: Study user-supplied authorized video references, inspect shotcraft/opus recipes, and build grounded mood boards in Graphy.
---

# Graphy References

## Direction & Catalogs (No Media Required)
- `./studio brief "<intent>"` — returns route guidance (`library/routes.tsv`) and genre inspection leads (`library/genre-leads.tsv`).
- `./studio decision <topic>` — returns worked editorial/motion rules with traps and verification checks.
- `./studio refs <terms>` / `./studio similar <terms>` / `./studio recipe <id>` — search bundled metadata. Similar requires the AI pack. Shot files and the Opus CLI require --with-libs.

## User-Supplied Reference Media
When studying your own authorized clips:
- Index an authorized folder locally: `./studio study-dir /path/to/clips [S|I|Y|V]` (saves 5 fps frames, overview sheets, and RMS energy under `projects/references/`).
- Review samples with `./studio strip S01 0 2 8`. Then use `./studio note S01 0 2 "tags" "what happened" "what to adapt"` to add a private window. Use the ID actually assigned. Search with `./studio cards "tags"` or `./studio explore "tags"`, open the file printed by `./studio desk`. For a tiny clip shorten the range.
- Register a single cleared clip: `./studio index FILE TITLE TAGS RIGHTS`.
- Search visual frames locally: `./studio visual "query" FILE...` (CLIP embeddings; treat scores as ranking hints and verify by eye).
- Pin reference file hashes before moving clips: `./studio refcheck [FOLDER]`.

## Mood Board (`projects/<slug>/board.md`)
Record source URL/rights, timestamp range, observed visual action, sound lead/lag, and the **one transferable principle** you will adapt originally—never copy source footage or unverified claims.
