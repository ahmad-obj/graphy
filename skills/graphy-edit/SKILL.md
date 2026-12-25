---
name: graphy-edit
description: Edit footage in Graphy from vertical social reels and tutorials to interviews, vlogs, and essays. Covers story structure, scouting, tracking, reframing, captions, and color continuity.
---

# Graphy Edit

## Core Principles
- State the viewer's core question, first legible frame, turning point, and proof before cutting.
- Keep original source footage untouched; work inside `projects/<slug>/` using sibling versions (`edit-v2.json`) and `./studio scope OLD.json NEW.json` for targeted reviews.
- Preserve speaker qualifiers, negations, and chronology. Never imply false causality with an unrelated reaction shot.

Start with `./studio prepare FILE`. For the reversible edit schema and layer, mask, retime and crop arguments, read only the matching section of docs/techniques.md. Use `./studio start cut projects/SLUG` for a working example. For unstructured footage, make a small selects list with timestamp, evidence and preferred handles before changing the timeline.

## Key Commands
- **Direction:** `./studio brief "<genre and intent>"` · `./studio decision <topic>` (see `references/decisions.tsv`, `references/story.md`)
- **Inspect & scout:** `./studio inspect|prepare FILE` · `./studio select "QUERY" FILE` · `./studio scout "A then B" FILE START LEN STEP` · `./studio visual "DETAIL" FILE...` · `./studio mark FILE START END LABEL`
- **Timeline (JSON v2):** `./studio new|init` · `swap` · `insert` · `multicam` · `ripple` · `stabilize` · `variant 9:16|16:9|4:5|1:1`
- **Track & reframe:** `./studio portrait EDIT NEW` · `./studio trace EDIT SHOT X Y W H [FIXES.json]` · `./studio applytrack` · `./studio attach` (polygon foreground holdout)
- **Grade & captions:** `./studio compare REF AT FILE TIME [ROI]` · `./studio grade` · `./studio style EDIT NEW social|interview|top` · `./studio sidecar`
- **Relink:** `./studio manifest EDIT ids.json` · `./studio relink EDIT NEW ids.json DIR`

## Verification Gates
- **Vertical / UI edits:** Test opening frames muted; keep captions and taps outside bottom/side app UI zones.
- **Tracks & covers:** Verify reacquisition frames and occlusions manually; automated boxes never certify privacy anonymization.
- **Revisions:** Run `./studio preview EDIT [first last]` on changed shot ranges plus adjacent neighbors before full export.
