# Backyard pool | Concrete Boat

[All projects](../README.md) · [Shared engine](../../blender/engine/README.md) · [Visual style guide](docs/pool-style/index.html)

## Production status

**Concrete Boat V2** runs 3:50.27 across 25 scenes (6,908 frames at 30 fps, 1080 ? 1920). The final edit combines original yard footage, new Blender close-ups, a rerendered storm and a new narrated soundtrack. Open the local [captioned film](output/ConcreteBoat-v2/Concrete-Boat-V2.mp4), [clean film](output/ConcreteBoat-v2/Concrete-Boat-V2-clean.mp4) or [subtitles](output/ConcreteBoat-v2/Concrete-Boat-V2.srt).

The [V2 production guide](v2/README.md) covers the Blender studies, voice, score and export checks. [edit.py](v2/edit.py) controls final timing. The original [episode manifest](blender/episode.json) still controls V1.

The original cut runs 88.5 seconds at 30 fps (2,655 frames, 1080 × 1920). Local exports are in `output/ConcreteBoat/`. Use `Concrete-Boat-Full.mp4` for captions, `Concrete-Boat-Full-clean.mp4` for clean footage and `Concrete-Boat-Full.srt` for subtitles. The shorter files without `Full` are pilot exports.

### Earlier V2 animatic

The [storyboard](docs/concrete-boat-v2.md) targeted 3:30. The [animatic](output/ConcreteBoat-v2/Concrete-Boat-v2-animatic.mp4) runs 3:45.67 at 12 fps with temporary narration. It has a separate timing file at work/v2/timeline.json.

From this project directory on Windows, install Pillow, numpy and pywin32 and put ffmpeg on PATH. The scratch read uses Microsoft Zira Desktop. Regenerate the voice after changing the script.

```powershell
python v2/voice.py
python v2/animatic.py --sheet
python v2/animatic.py
```

The sheet samples one frame per scene. The full command encodes the continuous review MP4. Both rebuild the local timing sheet and scratch mix. The [first pass review](docs/v2-review.md) records observations about that earlier cut.

## Project files

- blender/episode.json and blender/shots contain the timeline and scripted scenes.
- blender/assets holds narration, cue sheets and the duck asset. The engine supplies shared textures and caption fonts.
- blender/direct.py builds pilot views. blender/library.py packages pool props. blender/guide.py publishes the lookbook.
- work/episode and work/pilot hold local scenes and frames. output/ConcreteBoat holds the deliverables. Both generated directories are ignored by Git. Preserve them separately when copying the project.

## Preview a shot

From the repository root in PowerShell, render three stills of the reinforcement sequence. These go to the project's `work/review/previews/` folder.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$project = 'projects/backyard pool'
& $blender --factory-startup -b --python-exit-code 1 -P blender/render_project.py -- $project E04 --frames 1,40,120 --width 360 --samples 12 --out "$project/work/review"
```

## Check or assemble the existing edit

Run from the repository root with Pillow and imageio-ffmpeg installed. The first command checks for missing files. The second verifies the source images and encodes both versions into a separate review directory.

```powershell
python -X utf8 'projects/backyard pool/blender/episode_finish.py' --check
python -X utf8 'projects/backyard pool/blender/episode_finish.py' --out 'projects/backyard pool/output/review'
```

The full edit uses eleven scripted shots and three timeline entries from pilot footage. The built field selects that pilot mapping. The full and excerpt assemblers keep separate audio and cue sheets. Keep the original valve-click checks with this cut. A new edit needs new timings.

The shell commands under blender/bin at repository root still target this project for compatibility. For new work use the project selector documented in the engine guide. Previously saved Blender files retain their original animation until rebuilt.
