# Construction animation engine

The engine owns reusable behavior. A project owns the particular structure, shot sequence, narration, design choices, and deliveries. The engine never imports a named project. Run a fresh Blender process per shot so project modules with the same name remain isolated.

| Module | Shared responsibility |
| --- | --- |
| studio | Mesh construction, material maps, shaders, transforms |
| construction, earthmover | Tools and excavator rig |
| animation, grains, material_motion | Camera cuts, placement, visibility, particles, changing mesh volumes |
| render, runner | Portrait camera, Cycles configuration, device selection, shot loading, GPU lock |
| editorial | Frame planning, cue timing, caption drawing, PNG staging and FFmpeg encoding |
| episode.voice, episode.timeline | Kokoro narration cache; scene lengths and cue frames; picture/word sync checks (plain Python) |
| episode.assemble, episode.chips | Picture sources (new render > stand-in > slate), counters and tags, captions, mp4 + SRT |
| episode.sound (+ assets/sfx) | Synth foley voices, a rendered SFX library, score ducking, loudness normalisation |

## Start another project

Create `projects/<name>/blender/episode.json` and `projects/<name>/blender/shots/<id>.py`. A minimal manifest for a two-second shot looks like this.

```json
{
  "title": "Foundation",
  "fps": 30,
  "shots": [
    {"id": "excavate", "label": ["E01-excavate"], "frames": 60, "global_frames": [0, 60]}
  ]
}
```

Define `build(st, shot)` in the shot module. Create the camera, lighting, geometry and animation there. Import shared functions from `engine.studio`, `engine.animation` and sibling engine modules. Use local frames starting at 1. The edit counts global frames from 0 and excludes the end. Optional module constants LOOK and TIME select the scene style and lighting.

Run from the repository root with Blender 5.3. The second argument after the separator selects a shot by label, prefix or ID.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --factory-startup -b --python-exit-code 1 -P blender/render_project.py -- 'projects/backyard pool' E01 --frames 35 --width 360 --samples 8
```

Preview stills go to the project's work/episode/previews. Use --out for isolated experiments. Use --anim for frame sequences. Use --resume only with matching scene inputs and validated frames. The current renderer and caption layout target vertical 9:16 edits.

For a new edit call editorial.plan with the manifest and render directory. Supply optional overrides keyed by shot ID for existing footage. Stage a zero-based PNG sequence and matching audio before calling editorial.mux. The project controls audio, cue checks, optional overlays, output names, and delivery locations.

Run `python blender/tools/test_editorial.py` with Pillow, FFmpeg and FFprobe available. Tests use temporary media and do not require Blender.

## Find things fast

Read the index first, not the source. `blender/API.md` lists every engine function with its line range. `projects/<name>/API.md` does the same for project kits and lists what each shot already shows. Regenerate both after code changes with `python blender/tools/api_index.py`. Each project's `SCENE_FACTS.md` holds the coordinates and the traps.

## Episode pipeline (plain Python)

A project episode needs only data plus five thin entry scripts. See `projects/backyard pool/v3`:

| File | Holds |
| --- | --- |
| `script.py` | ROOT, WORK, OUT, FPS, VOICE, SPEED, LEAD, BEAT, TAIL, SCENES (`segs` with " / " caption breaks, `hold`, optional `lead`/`beat`), SYNC |
| `voice.py` | `engine.episode.voice.synthesize(script)` |
| `edit.py` | `timeline.plan` + `timeline.write` + `timeline.check_sync`. It fails when a picture event drifts from its word: the picture may lead by 10 frames but lag by only 6 |
| `cut.py` | STAND_IN footage, KEEP, COUNTERS, TAGS, then `assemble.encode` |
| `soundtrack.py` | foley cues at (scene, local frame) on a `sound.Mixer`, then `Mixer.finish` to WORK/mix.wav at -14 LUFS |

SYNC entries are `(word, frame or "shot.CONST[i]", label[, tolerance])`. Constants are read from shot files without importing them, so the shot stays the single source of truth.

Run `python -m engine.episode.sound --build` from `blender/` to render the SFX presets into `assets/sfx`. Replace any WAV with a real recording of the same name and similar peak to re-voice every episode.

## Tools

| Command | Use |
| --- | --- |
| `python blender/tools/proof.py <project> <shot> 1,40,90` | Render proof stills into one stamped contact sheet and print its path |
| `python blender/tools/render_queue.py <project> <shots...> \| --all [--status]` | Final renders in sequence, resumable, with half-written frames dropped |
| `python blender/tools/api_index.py` | Regenerate the API indexes |

Studio helpers that avoid common traps: `move_by(ob, keys)` makes relative motion keys for centre-origin parts, and `parent_keep(child, parent)` parents without moving the child.
