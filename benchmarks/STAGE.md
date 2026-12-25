# Editable geometry passes

Use geometry when a contour, reflection, moving joint or occlusion carries the idea. Start with a sentence describing what the viewer should be able to prove. A sliding lock might need a fixed lens and a hand releasing pressure. A two-sided tool might need a quarter turn and a pause. For typography, screen layouts and simple overlays use the existing film or layer routes.

## Build and revise

Copy motion/stage.json to a private project as a syntax example. Its 10 frames at 320×180 are a regression fixture with no reading hold. Design your own composition and timing. Use new output directories per revision.

```sh
./studio stage projects/SLUG/scene.json projects/SLUG/rough01
./studio stage projects/SLUG/scene.json projects/SLUG/final01 master
./studio layer projects/SLUG/edit.json projects/SLUG/layered.json 1 projects/SLUG/final01/pass.mov projects/SLUG/placement.json
```

For a 60-frame pass at 30 fps on a matching canvas, placement.json can contain `{"at":0,"seconds":2,"width":1,"keys":[[0,0.5,0.5,0]]}`. Fit the actual shot and pass length. Keep sound on the timeline. Monitor the first visible frame, the contact and the hold with sound, then muted. Check edges over both light and dark backgrounds.

- The local executable is Blender 5.2.0 LTS. Background Cycles CPU uses four threads, AgX, transparent film and denoising. Draft caps the long side at 480 pixels with four samples. Master uses the requested size and samples (default 128). Set the final size yourself. Test the hardest frames before committing a long render.
- Set integer fps, frames, size [width,height], tracks, lights and objects. Tracks use the existing bake format [zero-based frame,value,optional outgoing curve]. Use the track name instead of a number on any animatable channel. Sample zero corresponds to Blender frame one. Curves are baked at integer frames. Avoid subframe assumptions.
- Camera orbits around aim [x,y,z]. Animate orbit in degrees from negative Y, radius in scene units, height relative to aim and lens in mm. Z points up. A light needs name, at, size [width,height] and power in watts. Animate at, aim and power. Optional color is linear RGB in 0–1.
- Each object needs a unique name and either shape (box, ball, cylinder, ring, pivot) or obj (local OBJ file relative to the input JSON). Author meshes Z-up in the same units. Geometry import reads vertices and polygon faces only. Supply cleared meshes. UVs, custom normals, materials, rigs and texture files do not transfer. Split moving parts into separate files and define the parent first. Use a pivot to rotate several parts together.
- Animate local at, rotate (XYZ degrees) and scale as triples. Box starts two units across. Bevel is in local coordinates before scaling. Use color (linear RGB), metal and rough in 0–1. Animate reveal from -0.01 to 1.01 along local generated axis X, Y or Z. For a controlled highlight, move a narrow rectangular source while holding the lens still.
- Inspect proof.jpg and the PNGs. pass.mov is silent straight-alpha 8-bit QTRLE for the layer tool. The editable stage.blend uses relative output paths. Save manual changes in a separate directory before rendering. source.json preserves the request. scene.json and mesh copies describe the build. keys.json contains sampled tracks. An identical invocation on the same folder checks hashes before reuse. Changed inputs, modified outputs or a quality switch require a new destination. Failed builds discard temporary frames. No interrupted frame resume.

## Evidence

Run `PYTHONPATH=engine .venv/bin/python benchmarks/stagecheck.py` (requires Blender and Node) to test exact decoded RGBA across ten frames, keyed motion after reopen, overlay compositing, cache reuse, corruption rejection, and OBJ mesh import.
