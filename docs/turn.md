# Turn

The film runs for 930 frames at 30 fps. The source includes all procedural geometry, textures, speech, word timings and music needed to render it. The player uses WebGL 2.

## Preview and export

After `npm ci`, run `npm run dev` and open `/turn.html` on the printed server. The player defaults to a 540-pixel canvas width. Use `/turn.html?width=1080` for closer inspection. The **Text on** control hides captions, measurements and arrows. The colored trails on the drafting table are part of the scene.

For automated capture, point `BROWSER` at a Chromium executable if the default browser is unavailable. The MP4 encoder needs FFmpeg with libx264 and ffprobe.

```sh
npm run turn:viewer
npm run turn
```

The self-contained `output/Turn.html` works offline. The video in `output/Turn.mp4` includes narration, subtitles drawn into the picture and stereo sound. The matching [SRT](../output/Turn.srt) contains phrase timings. Render a quick 540 × 960 version with `WIDTH=540 SAMPLES=1 DIR=work/turn-preview npm run turn`. This replaces the MP4. The default render uses 1080 × 1920 and seven time samples per frame.

The [measured capture](turn-benchmark.json) took 118.45 seconds for 930 frames on an Apple M1 with ANGLE Metal. This includes JPEG writes. Browser startup, scene construction and H.264 encoding are separate.

## Edit a sequence

[turn.json](turn.json) defines shot starts and narration. [turn.ts](../src/turn.ts) evaluates the camera and pose at an absolute time. The shutter never samples across a cut. Text and diagrams are applied after integrating motion so they stay sharp.

| Frames | Focus |
| --- | --- |
| 0–119 | Locomotive approach and the rigid axle |
| 120–321 | Rail lengths and a tracked outside wheel |
| 322–500 | Paper cup rolling on a drawing surface |
| 501–652 | Tread, slope and outward shift |
| 653–806 | Outer and inner rolling circles |
| 807–929 | A single revolution from above and the departing train |

For example, after a full render, replace only the two cup shots using the same width and sample count, then encode the sequence again.

```sh
TURN=1 WIDTH=1080 SAMPLES=7 DIR=work/turn FRAMES=322-500 npm run capture
TURN=1 sh tools/encode.sh
```

For a new episode, use a fresh directory. Set `RESUME=1` only for an interrupted render with unchanged inputs.

## Change the voice or the words

Edit the narration in [turn.json](turn.json). Each key begins a spoken line at the named shot. A vertical bar surrounded by spaces sets a caption break within a line. The synthesizer speaks the whole line, then uses phoneme timings to assign the highlighted words. The mix includes an original synthesized score, passing wheels, horn, paper movement and transition sounds.

The optional rebuild uses Python with `numpy`, `scipy` and `kokoro-onnx` with timed synthesis support. Place the duration-enabled `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from model-files-v1.1 in `work/kokoro` or set `KOKORO_DIR`. Model weights are excluded from the repository. Run `python3 tools/turn-sound.py` from the repository root to regenerate `public/turn.wav`, `docs/turn-cues.json` and `output/Turn.srt`. Check timed effects when moving a cut. Run `npm test` to verify the timeline and audio duration.

## What the distances measure

The aerial shot measures the rail crown centers over 16 m of centerline. The illustrated curve has a 26 m radius. Each rail is 0.76 m from the centerline, giving 16.47 m outside and 15.53 m inside. The wheel close-ups measure a different interval. In one revolution, each contact point travels a circumference of 2π times its rolling radius, giving 3.41 m outside and 3.22 m inside.

The wheelset uses the [railway demonstration assumptions](../README.md#railway-modeling-assumptions-and-evidence). The steep 1 in 4 taper and tight curve make the difference visible. The shift is prescribed, and the steady rolling calculation assumes no slip. The two ends of the cup trace arcs around a common virtual cone tip. The freight cars pivot on the curve with simplified running gear.
