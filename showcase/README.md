# Screening room

[![Drift, Meridian and Helix, playing side by side](editions/reel.webp)](editions/reel.mp4)

## Three editable studies

The same six seconds play at three scales. Each full clip has 180 frames at 30 fps. The combined preview crops the watch to focus on the face. Individual videos keep the full typography and frame. The films are deliberately silent.

| Watch | Look for | Make it yours |
|---|---|---|
| [Drift](editions/drift.mp4) · 900 × 1350 | Foreground pines move faster than distant ridges. Birds cross the rising disc. | [Settings and source](../templates/drift) · change the skyline seed or replace the volume label with an event date. |
| [Meridian](editions/meridian.mp4) · 1600 × 900 | A macro opens out to a dial. The hand settles before the product lockup. | [Settings and source](../templates/meridian) · tune the sweep and case finish. The product is fictional. |
| [Helix](editions/helix.mp4) · 1080 × 1080 | A loose cloud resolves into two rotating strands. Perspective changes the brightness and apparent size of the dots. | [Settings and source](../templates/helix) · change the pitch and number of strands. This is an abstract illustration. |

After `./setup --art`, run `bash showcase/build projects/edition-01` to render the originals, web encodes, [triptych MP4](editions/reel.mp4) and animated WebP. Requires an FFmpeg build with libwebp_anim for the last step. For one piece use the [starter guide](../STARTER.md).

## From the production archive

These are finished examples. The source projects and brand assets are outside the starter kit. Check the [media notes](../THIRD_PARTY_NOTICES.md) before reuse.

| Watch | What to compare |
|---|---|
| [City Pulse before](pilots/city-pulse-before.mp4) → [express cut](pilots/city-pulse-express.mp4) · [frames](pilots/city-pulse-review.jpg) | Count how many frames it takes to understand the choice. Watch how the wipe changes the reading time. |
| [Orbit](pilots/orbit-v2.mp4) · [frames](pilots/orbit-v2-review.jpg) | Track the environmental response to the product between finishes. |
| [One Beat Out](pilots/one-beat-out.mp4) | Compare what the voice describes with what happens in the [browser demo](../motion/beat.html). |
| [Midnight](weberaise/midnight-v2.mp4) · [cover](weberaise/weberaise-cover.png) | Follow a customer request through a vertical ad with Urdu narration, UI motion and captions. |
| [Waqt](weberaise/weberaise-waqt-v2.mp4) · [subtitle file](weberaise/weberaise-waqt-v2.ur.srt) | Check the timing of the store interface, callouts and voice. |

## Try an editorial change

With core installed, copy the [example timeline](../examples/cut/edit.json), mute the final picture shot and compare it to the baseline. The independent audio lanes remain active. For a visible change try a new crop with `variant`. Use `scope` and inspect the join into shot three. Keep each edit in its own JSON.
