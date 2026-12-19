# Explainer Video Engine

For Blender construction videos, start with the [project index](projects/README.md), [Backyard Pool production guide](projects/backyard%20pool/README.md) or [shared engine](blender/engine/README.md).

## Three.js explainers

Span is a Three.js and TypeScript toolkit for making vertical engineering explainers. Each shot runs on a fixed timeline, so you can scrub through a mechanism, attach labels to moving parts and render individual frames again after an edit.

## Turn · How a train takes a curve

![Four frames from Turn showing the locomotive, the curved track, a rolling cup and the wheel contact circle](docs/turn.jpg)

**Turn** follows an Alpine freight train from the mountains down to the steel touching the rails. Roll a paper cup across a drafting table to see why the two ends travel different distances. Then watch a wheelset make one revolution. Orange marks the longer path and cyan marks the shorter one.

This 31-second episode combines 13 camera shots, a narrated stereo score, word highlighting and measurements projected onto the moving parts. The rolling radii and the colored paths come from the same geometry. The [episode guide](docs/turn.md) covers editing and rendering.

## Earlier examples

| [Concrete beam](docs/assets.md) | [Railway geometry](docs/script.md) |
| --- | --- |
| ![A press bends and fractures a plain concrete beam](docs/beam.jpg) | ![Tapered wheels follow a curve across a stone viaduct](docs/rail.jpg) |
| Follow a crack from the underside of a beam to separation and impact. | See how two wheels on one axle cover different distances. |

Both examples are 10-second educational animations. The beam uses an authored failure sequence with enlarged deflection. The railway uses an exaggerated taper and a fictional viaduct. Neither example predicts structural performance.

## Quick start

Use Node.js 22.18+ or 24+, npm and a WebGL 2 browser. The project includes the scene assets and synthesized audio.

```sh
npm ci
npm test
npm run dev
```

Append `/turn.html` to the Vite server address for Turn. The root page plays the original viaduct film and `/bend.html` plays the beam test. Press **Play**, drag the timeline or use the arrow keys on the focused slider. Toggle the text to review the animation on its own.

## Build and render

Run the scripts in a POSIX shell. For automated browser capture, set `BROWSER` to the path of a Chromium-based browser. The scripts also detect Brave in the default macOS installation directory. Video encoding requires FFmpeg with libx264 and ffprobe.

| Command | Result |
| --- | --- |
| `npm run turn:viewer` | Build and test the self-contained viewer in `output/Turn.html` |
| `npm run turn` | Render the narrated film to `output/Turn.mp4` |
| `npm run bend:viewer` | Build and test the offline beam viewer in `output/Bend.html` |
| `npm run bend` | Verify the asset bundle and render `output/Bend.mp4` |
| `npm run standalone` | Build the offline railway viewer in `output/Span.html` |
| `npm run render` | Render `output/curve.mp4` |
| `npm run clean` | Render the silent railway video without labels in `output/clean.mp4` |
| `npm run catalog` | Generate `output/Library.html` from online asset catalogs |

The videos render at 1080 × 1920 and 30 fps. Subtitle files are included in `output/`. Build the HTML viewers locally to play them offline.

## Assets and effects

The [asset guide](docs/assets.md) covers search, live previews, importing a recipe and adding effects to a scene. The beam uses CC0 assets from [Poly Haven](https://polyhaven.com/our-api) and [Kenney](https://opengameart.org/content/particle-pack-80-sprites). The [asset manifest](assets/bend/manifest.json) records authors, source links and checksums. The railway uses procedural geometry and textures.

## Original viaduct narration

The supplied WAV files include synthetic narration with Kokoro am_puck, original synthesized train foley and a tonal score. Rebuilding the film uses those files directly. To change the script, edit docs/master.json. Run tools/speech.py using Python with kokoro-onnx and NumPy, then tools/sound.py with NumPy and SciPy. Set `KOKORO_DIR` to a directory (default `work/kokoro`) containing kokoro-v1.0.int8.onnx and voices-v1.0.bin. Those external model weights are excluded. The sound mix, captions and camera cuts are timed to this 10-second episode. Adjust them together when changing the duration.

## Edit a viaduct shot

The four narration blocks occupy frames 0–65, 66–143, 144–209 and 210–299. At frame 255 the radius close-up cuts to the full train. The same rig is evaluated from absolute time for every requested frame. This example revises just the overhead camera after a full render.

```sh
WIDTH=1080 SAMPLES=5 DIR=work/final FRAMES=66-143 npm run capture
sh tools/encode.sh
```

Set RESUME=1 only to continue an interrupted capture with unchanged inputs. Set CLEAN=1 and a separate DIR for unlabelled frames. The final encoder uses 30 fps. A new episode needs its own frame directory so obsolete frames cannot extend the film.

## Extend the toolkit

| Module | Responsibility |
| --- | --- |
| src/kit.ts | Perspective camera, lighting, shadows, procedural materials and batched repeated parts |
| src/player.ts | Frame clock, scrubber, motion blur, camera cut boundaries, audio and numbered frame capture |
| src/overlay.ts | Project a 3D landmark into screen space and attach markers, labels and lines |
| src/director.ts and src/captions.ts | Resolve cuts and words from the edit timeline, then draw captions after motion blur |
| src/lens.ts and src/traces.ts | Depth-based focus, contact shading and projected path animation |
| src/turn.ts and src/turn-marks.ts | Turn camera moves and diagrams |
| src/alpine.ts, src/track.ts and src/express.ts | Procedural terrain, rail construction and freight train |
| src/cup.ts, src/rolling.ts and src/travel.ts | Paper cup, rolling motion and measured travel |
| src/main.ts | Railway rig, cameras, cut times and graphic direction |
| src/bend.ts and src/bending.ts | Beam test rig, contact and fracture sequence |
| src/effects.ts | Timed dust and debris emitters |
| src/library.ts and src/preview.ts | Pinned asset loading and temporary replacements |
| src/geometry.ts | Curved path, wheel and rail geometry, contact solution and rigid rotation |
| src/rail.ts and src/viaduct.ts | Rail components, rolling stock, repeated stone arches and landscape |
| tools | Headless capture, packaging, tests, sound mix and H.264 encoding |

For another film, keep the stage, overlay and player modules. Supply a new function that sets every pose and camera at a given time, renders one view and returns its landmarks. Pass that function and a label-drawing function to mountPlayer. The scene code is specific to each mechanism. The toolkit has no structural solver or general-purpose destruction system.

## Railway modeling assumptions and evidence

The explanatory principle follows the [University of Illinois RailTEC wheel and rail teaching guide](https://railtec.illinois.edu/wp/wp-content/uploads/NURail-Guidebook-Rail-K-12-STEM-Outreach-3-Wheel-Rail-2020-12-23.pdf) and [the coned wheelset diagram in UNLV’s rail friction report](https://www.unlv.edu/sites/default/files/media/document/2024-10/Report-6-Qualitative-Quantitative-Measurement.pdf#page=22). When the wheelset shifts outward on a curve, the outer wheel can run on a larger radius and the inside wheel on a smaller one. Both turn together. Actual trains can also experience creep, flange contact and suspension effects.

The demonstration uses an exaggerated 1 in 4 taper, a 26 m centerline radius and 1.52 m between rail crown centers. Over a 6 m centerline arc, the rail lengths equal 6 × (26 ± 0.76) / 26. Rounded to centimetres the outer rail is 6.18 m and the inner rail is 5.82 m. These values describe the illustrated track. Wheel contact is offset slightly from each rail center and solved separately. The close-up replays a prescribed outward shift in slow motion. It omits the near guardrail in the radius view for visibility. The wide shot uses simplified undercarriages.

The tests check tangent contact across 101 positions, equal angular travel for the steady curve and the displayed arc lengths. The [measured capture run](docs/benchmark.json) used an Apple M1 with ANGLE Metal and five time samples per frame. The 24.16 seconds include capture and JPEG writes, excluding browser startup, scene initialization and H.264 encoding.

## Historical episodes

Begin with a dated inspection, drawing or inquiry report and identify the part the viewer should follow. Record page references, known dimensions, uncertain details and a confidence note per shot. Keep observed events separate from interpretations. Show the intact structure, trace its load path, then isolate the connection or support where the path changes. Revisit the wide shot once the mechanism is clear. Label diagrams, exaggerated displacements and hypothetical alternatives on screen. Use verified analysis or documented observations for failure timing.
