# Editing techniques

Use the relevant section for timing, masks, tracking, captions, layers and sound.

## Reversible picture changes

```sh
./studio swap EDIT NEW 2 CLIP 0.4
./studio insert EDIT NEW CLIP 3 1.5
./studio multicam EDIT NEW ANGLE 3 1.5
./studio variant EDIT NEW 4:5
./studio portrait EDIT NEW 0.5
./studio retime EDIT NEW 1 CURVE.json
./studio cover EDIT NEW 1 BOXES.json
./studio preview NEW 1 3
```

Edit paths resolve relative to the timeline. CLI media paths resolve from here. Shot numbers start at one. Use seconds, snap each output duration to round(seconds × fps) frames and sum those frame counts for audio offsets. Check source handles from in through in + seconds × speed. Leave room for a trim before committing a replacement. See [timeline fields](../WORKFLOWS.md) for grades, gain, envelopes, focus, subtitles and masks. Derived edits upgrade unversioned or v1 timelines to v2, filling missing IDs from shot order and path. Unknown versions fail. Reopen the parent to undo. OTIO supports picture cuts only. Retain the JSON, stems and sidecars.

Swap and insert keep original dialogue on an independent lane. Insert overwrites an interval without extending the timeline. Start multicam with a normal-speed master and shared audio. Check drift at both ends. Variant offers 9:16, 16:9, 4:5 and 1:1. Rebuild crop-specific tracks on the new layout. Portrait proposes a horizontal crop for one normal-speed shot up to 180 seconds. Inspect ambiguous samples and cuts manually. It cannot establish identity.

For a two-second shot use [[0,0],[1,0.75],[2,2]] as source/output seconds for retime. Both axes must span the same duration. Use 0.5–2× segments with muted or silent untracked picture. For cover use [[0,0.1,0.2,0.2,0.1],[2,0.3,0.2,0.2,0.1]] as local second and normalized post-crop x,y,width,height. The solid rectangle sweeps between samples. Review every frame for leakage and overcoverage. Use manual rotoscoping when isolation matters.

For original motion, bake reusable numeric tracks with ./studio bake TRACKS.json NEW.json and import the samples in the shot renderer. Example input
```json
{"fps":30,"frames":40,"tracks":{"camera":[[0,0,"smooth"],[30,10]]}}
```
Check the actual reveal frame, reading hold and exit. Compare the finished frame at phone size. Opus can supply a component. Choose the visual idea yourself.

## Track a moving detail

Use a short uncut shot at normal speed. Pick a textured patch with a distinct pattern in the first frame. The first four numbers after the one-based shot number are left, top, width and height in source pixels. Use the returned track path for TRACK. Copy any track worth keeping from the cache into the project.

```sh
./studio trace EDIT 1 728 696 248 348
./studio trace EDIT 1 728 696 248 348 FIXES.json
./studio applytrack EDIT NEW 1 TRACK portrait
./studio applytrack EDIT NEW 1 TRACK cover
```

The example box comes from the interview at 10.2 s. Set your own coordinates. A correction file contains rows such as `[[21,720,688,248,348]]`. Frame numbers start at zero relative to the shot. Each correction replaces the template at that frame. Inspect the gap and the return. If the detail is genuinely hidden, split around the occlusion or use a manually reviewed cover covering the full uncertain region. Never fabricate its position. The automatic commands refuse unresolved frames.

The track records the dominant background shift and residual subject movement in proxy pixels per frame. They can disagree under parallax, zooms, rotation, changing scale, reflections or a foreground filling the scene. Only track one distinctive fixed-scale patch for 2–3600 frames at a time. A matching texture cannot prove identity. Portrait requires a single landscape shot and creates editable horizontal focus keys. Cover produces swept rectangles on footage matching the output aspect. Verify every frame manually before relying on a cover. These commands do not guarantee anonymization.

## Shorten or steady a shot

```sh
./studio ripple EDIT NEW 4.5 5.8
./studio stabilize EDIT NEW 2 8
```

Ripple removes the half-open timeline interval after snapping to frames. It shifts later shots, splits crossing audio, preserves local envelope values and writes a new numbered SRT where needed. Recheck flagged cues against speech. Text inside a shortened cue is unchanged. Play the cut for clicks, room tone and lost qualifications. Cuts inside animated shots or across a fade may require a separate stem or baked picture. Keep parent versions.

Stabilize uses the installed FFmpeg vidstab filters in two passes. It creates an FFV1 intermediate beside the new edit, keeps the original sound on a separate lane and preserves shot timing. Work in SDR 8-bit 4:2:0 only. Budget disk space for the intermediate. Use a normal-speed untracked shot without internal cuts, then track the new picture. The last number sets smoothing in frames either side. Check the edges, crop loss and intended pan. Reopen the parent if movement looks unnatural.

## Caption styling and speakers

```sh
./studio style EDIT SUBTITLED.json social
./studio sidecar SUBTITLED.json DELIVERY.ass
./studio preview SUBTITLED.json
```

Attach numbered plain SRT with a relative subs path. Prefix speaker changes with names such as “Ana” followed by a colon and a space in the text. The label remains visible and the first three distinct names receive different colors. Additional speakers cycle through those colors. Re-export the ASS after changing text or canvas size. Keep the original SRT for players without ASS support.

Choose social for bold text, interview for a quieter weight or top to protect a bottom control. The compiler measures DejaVu Sans, balances up to two lines, and rejects overflowing text, overlaps and markup. Timing rounds to centiseconds. Review high reading speeds and actual destination overlays. The presets do not guarantee every script, font fallback or platform UI. Ensure the intended result at playback size.

## Compare and grade shots

```sh
./studio compare REFERENCE 1.2 CANDIDATE 2.4 0.2,0.2,0.25,0.35
./studio grade EDIT GRADED.json 2 0.03 1.04 0.98 -0.02
```

Compare samples from the same kind of surface. The optional rectangle is normalized left, top, width, height. Add a second rectangle if the object moved. Compare returns tag status, encoded RGB means, luma percentiles and the proportion near limits. The brightness suggestion is approximate and withheld for differing tags and recognized wide-gamut or HDR sources. Missing tags require independent source verification. Log footage can lack useful metadata. Normalize it upstream.

Grade replaces the selected shot's grade in a sibling edit. Parameters are brightness (−0.2 to 0.2), contrast (0.5 to 1.5), saturation (0 to 2) and warmth (−0.2 to 0.2). The neutral values are 0, 1, 1, 0. Inspect adjacent shots, skin, dark detail, highlights and brand colors. These are SDR adjustments. No automatic color-management transform is applied.

## Composite a shot

For geometry, lighting and shader reveals use `./studio stage SCENE.json NEW_DIR [draft|master]`. Follow [the stage guide](../benchmarks/STAGE.md) before layering pass.mov.

```sh
./studio layer EDIT LAYERED.json 1 ASSET CONFIG.json
./studio preview LAYERED.json 1 1
```

Use a transparent PNG or a straight-alpha video that decodes locally. The following configuration works on a shot at least 2.5 seconds long.

```json
{
  "at": 0.5, "seconds": 2, "width": 0.25, "opacity": 0.9,
  "fade_in": 0.25, "fade_out": 0.25,
  "keys": [[0, 0.25, 0.5, 0], [1, 0.5, 0.5, 90], [2, 0.75, 0.5, 180]]
}
```

At is measured from the shot start. Optional in trims the source video. Width is a fixed fraction of output width. Each key gives elapsed layer seconds, horizontal and vertical center fractions, then rotation in degrees. Use one to 32 increasing keys starting at zero. Interpolation is linear. Use key_green set to true for a basic pure-green key. Check edges against light and dark backgrounds. Render more complex spill removal or occlusion in a dedicated compositor.

Layers stack in order over graded picture and static titles. Subtitles render last. The source shot supplies sound. Add layer audio separately if needed. Flatten protective masks first. Check the overlay after replacing a shot, changing aspect or retiming. Keep layers editable in the JSON and include their source assets in the project manifest. OTIO only carries picture cuts.

## Sound and release

```sh
./studio dialogue FILE CLEAN.wav light
./studio cuecheck CLEAN.wav WORDS.json 0 60
./studio align CLEAN.wav WORDS.json 0 15
./studio pauses CLEAN.wav 10-13 14-17
./studio sounds "metal heavy"
./studio audition "glass"
./studio preflight EDIT
./studio preview EDIT
./studio export EDIT
./studio drift REF MASTER 0
./studio delivery EDIT MASTER REF 0
```

Align proposes English starts for 0.2–30 seconds of isolated dialogue. Choose a complete phrase with silent handles. Supply verified local [start,end,word] rows in seconds on the same clock. Spell out numbers before use. The report contains word numbers, proposed seconds, shift in milliseconds and letter support. A flag indicates a shift over 250 ms or support below 75%. High support cannot establish accuracy. Incorrect words still get a forced position. No captions change automatically. For missing weights, overlapping speakers, music or other languages use manual review. See research/SELECTION-20261220.md for provenance.

Cuecheck inspects up to 180 seconds of isolated dialogue. Use the same time origin for the stem and word file. It returns up to twelve suspect word numbers and possible activity times. A quiet start may be deliberate anticipation. Check by ear before moving a caption. No flags cannot prove accuracy.

Compare light, noise or clicks processing with dry dialogue at similar loudness. Protect breaths, hesitation and silent demonstrations. Pause ranges are suggestions. Audition previews up to five extracts. Use the original files and record provenance. Place sound on the perceived action and check the quietest words on a phone. Drift compares shared audio in early, middle and late windows. Supply the expected delay in milliseconds. Omit REF and delay from delivery if no comparable track exists. Correlation cannot prove lip sync. Copy reports out of .cache/media. Watch uninterrupted, listen, check caption edges and verify claims and rights. Record any checks still pending.

### Location sound and music

Try `./studio audition "room tone"`, `./studio audition "forest birds"`, `./studio audition "music bed"` or `./studio audition "electronic texture"`. Inspect the cue sheet for the creator, original page and license. The 13 additional Freesound files are compressed previews. Follow their source links for original-quality audio. Verify the full recording for unwanted voices, background music, noise, clean loop boundaries and rights before delivery. See [source records](../research/field-sounds.json). Restore the pinned previews with .venv/bin/python engine/fetch_field.py.

### Dialogue and music revisions

```sh
./studio repair DRY.wav PATCHED.wav 4.92 5.08 9.5 12
./studio matchlevel DRY.wav CLEAN.wav NEW_DIRECTORY
./studio duck EDIT NEW 1 2 9
./studio accents MUSIC.wav 0 60
```

- Repair replaces the selected seconds using clean room tone starting at the third time. It matches adjacent energy within a factor of two with a 12 ms crossfade in this example. Check the donor and repair for words or breaths first. Use aligned stems up to ten minutes. Output is stereo 48 kHz PCM.
- Matchlevel creates dry.wav, treated.wav and levels.json. Supply equal-length recordings on the same clock. Both listening copies use the same integrated loudness target with true peak headroom. Compare consonants, noise texture and pauses by ear. A close level match gives no quality verdict.
- Duck uses one-based **audio layer** numbers, first isolated dialogue then an unautomated bed. The last argument sets attenuation in dB. Edit the resulting envelope for deliberate music entrances, breaths and loud background sounds. The detector uses energy and can mistake noise for speech. For dense material use shorter chapters up to 18 detected groups. The renderer applies the stored bed gain separately.
- Accents returns an index of possible energy attacks and lulls. Listen before interpreting a lull as a phrase boundary. Select only changes that contribute to the shot. For cues tied to movement, inspect perceived contact against the encoded frame.

