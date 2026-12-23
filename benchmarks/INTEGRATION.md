# Motion, dialogue and revision checks

## Use the same pass in two engines

The [stage workflow](STAGE.md) provides straight RGBA PNGs and a silent MOV. Use pass.mov in Graphy layer. In Remotion copy only the numbered PNGs to a dedicated local public directory under a folder such as lock. Import StagePass from motion/StagePass.jsx inside a Sequence whose local start matches the pass. Use the actual raster size, integer fps and frame count from the render. Example for the fixture

```jsx
<StagePass folder="lock" width={320} height={180} fps={30} frames={10}/>
```

Keep private media out of shared or published bundles. Frame zero uses frame0001.png. [Bridge test](results/system/bridge.log) compares ten decoded Blender frames against Chromium and the encoded timeline over black and white. Chromium stayed within two 8-bit levels of mathematical alpha blending. Worst per-frame mean absolute RGB channel differences between encoded timeline and Chromium were 3.07 on solid regions and 8.08 at partial alpha. Check edges on the actual delivery background. This test covers one small SDR pass, without HDR, mixed color management or long sequences.

## Attach an overlay behind a moving foreground

Run trace first. Save the track, artwork, configuration and original edit with the project. Use a new timeline beside the old one. Example configuration

```json
{"width":0.12,"offset":[0,-0.08],"hide":[[20,25]],"feather":2,
 "foreground":[[0,[[0.1,0.2],[0.2,0.2],[0.2,0.8],[0.1,0.8]]],
               [45,[[0.5,0.2],[0.6,0.2],[0.6,0.8],[0.5,0.8]]]]}
```

`./studio attach EDIT NEW.json 1 TRACK.json ART.png CONFIG.json`

Use 8-bit RGBA. Width is a fraction of the canvas. Offset is relative to the tracked box center in canvas fractions. A single optional foreground polygon uses normalized screen coordinates, ordered vertices, linear interpolation and held end poses. Feather is Gaussian sigma in output pixels. Hide ranges are local zero-based frames with exclusive end. Missing boxes always hide the layer. Check reacquisition and gaps at speed. Adjust trace fixes or hide intervals if it pops back early. This is manual foreground masking with fixed-scale translation. It does not infer depth or protect identities.

Use a normal-speed, uncropped, unmirrored shot. The new timeline references a sibling .attachment.mov. Keep it with the edit. Revise from the parent. Swap, variant, retiming, tracking and stabilization should precede attachment. Direct hand edits can invalidate alignment. [Field test](results/system/attachment-revisions.log) uses a licensed interview, two revisions of 120 frames each, injected loss and a synthetic foreground. The test verifies decoded alpha, visible replacement, unchanged audio and parent edits.

## Shape sound around a picture event

`./studio soften STEM NEW.wav EVENTS.json` applies selected local treatments on a 48 kHz stereo working copy. Example

```json
[[1.2,1.32,"plosive",100],[3.4,3.76,"breath",4]]
```

Use ordered nonoverlapping seconds, 20 ms to 3 s per event, stems up to ten minutes. Plosive applies a forward and backward high-pass at 50–180 Hz. Breath reduces by up to 12 dB. Edges ramp over at most 15 ms. Mark manually and compare with matchlevel. Preserve deliberate inhales, low vowels and consonants. Revert if the voice thins. Use clean isolated dialogue.

`./studio spot EDIT NEW.json CUES.json` creates independent audio layers. Source paths resolve relative to the edit. Example

```json
[{"src":"metal.wav","frame":45,"contact":0.08,"offset_ms":0,"db":-9,"label":"latch"},
 {"src":"body.wav","frame":45,"contact":0.02,"offset_ms":35,"db":-15,"seconds":0.4,"fade_out":0.12,"label":"body"}]
```

Frame is zero-based across the timeline. Contact is the audible event in the source in seconds. Positive offsets are late. At 30 fps the first file starts at 1.42 seconds and hits at 1.50. Gain is relative to the file. Leave room for tails and pickups. Confirm the result by ear against the action and check delivery peaks. A source change or timing revision needs a new cue pass from the parent. [Audio controls](results/system/integration.log) measured applied gains and early, aligned and late transients. Synthetic accuracy cannot establish perceived timing or natural dialogue quality.

## Review the revision

`./studio comparecut BEFORE.mp4 AFTER.mp4 0 3 9 18 26 35` compares up to eight aligned timestamps. The cached sheet places A above B. Check intervening frames in playback. Decoded audio equality covers the audio sample stream. It cannot establish lip sync. For retimes choose equivalent events manually. The delivery report also supplies viewer_windows for the opening, shortest shot, repeated cadence when present and ending. They prompt review and never count as automatic creative approval.

Check `viewer_windows` in the delivery JSON (`opening`, `shortest`, repeated cadences, `ending`) and review alongside `comparecut BEFORE.mp4 AFTER.mp4 T1 T2 ...` sheets before final sign-off.

Run the Python checks from the root with PYTHONPATH=. and .venv/bin/python. Use benchmarks/bridge.py, attachcheck.py, soundevents.py and deliverycheck.py in that directory. The bridge builds its own small fixture by default. The attachment check requires the licensed source. No private study media is needed.
