---
name: graphy-review
description: Run preflight, delivery audits, A/B cut comparisons, and creative critique on a Graphy draft or master before shipping.
---

# Graphy Review

## Automated Checks
1. **Before rendering:** `./studio preflight EDIT.json` — catches missing media, out-of-range cuts, truncated title/reveal holds, invalid masks, and bad SRT timing.
2. **After rendering:** `./studio delivery EDIT.json MASTER.mp4 [REF_AUDIO EXPECTED_MS]` — decodes streams, measures black/freeze/silence/loudness/true peak/phase cancellation, estimates sync when a suitable reference is supplied, and flags `viewer_windows` (opening, shortest cut, repetition runs, ending).
3. **Compare revisions:** `./studio comparecut BEFORE.mp4 AFTER.mp4 T1 T2 ...` — generates stacked frame sheets and audio stream checks.

## Human / Visual Audit (Cannot Be Automated)
- **Watch muted:** Does the opening frame hook and establish the subject? Are captions legible at phone scale without covering UI controls or faces?
- **Listen blind (audio only):** Check breaths, abrupt room-tone jumps, harsh transients, and music masking dialogue.
- **Inspect edge cases:** Check every flagged freeze/black frame (confirm intended hold vs. defect), color continuity across cuts, alpha edges on dark/light backgrounds, and track reacquisition frames.
- **Log issues cleanly:** Record timestamp, issue, fix, and verification result in `projects/<slug>/review.md`. Stop and re-evaluate architecture after two low-value polish passes.
