# Concrete Boat V2 production

The final cut uses 25 scripted scenes, 30 fps, 1080 × 1920, and a 48 kHz stereo mix. The 12 fps animatic remains available separately. Keep the original episode and pilot PNG sequences in place. This edit consumes those renders, fresh rain renders, and new Blender studio inserts.

## Build from the project folder

Use Blender 5.3 with Cycles and OptiX, Python with NumPy, Pillow, soundfile, kokoro-onnx, fonttools and opencv-python-headless, plus ffmpeg with libass and ffprobe on PATH. The local voice cache is under the user's .cache/hyperframes/tts directory. The final narration uses Kokoro am_puck. The Windows scratch voice in voice.py is only for the animatic.

All commands below run from projects/backyard pool. The .blend files are the original local episode sources. rain.py applies new animation keys in memory. It leaves the old scenes and masters alone.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
New-Item -ItemType Directory -Force work/v2,output/ConcreteBoat-v2
python v2/read.py
python v2/edit.py
python v2/soundtrack.py
$shots = 'boat layout bend bridge access seep collector lines test hammer chair tie cover days patient basket filter treatment balance comparison'.Split(' ')
& $blender --factory-startup -b --python-exit-code 1 -P v2/studio.py -- --proof @shots
& $blender --factory-startup -b --python-exit-code 1 -P v2/studio.py -- @shots
foreach ($scene in (Get-ChildItem work/episode/E1*.blend)) {
  & $blender --factory-startup -b $scene.FullName --python-exit-code 1 -P v2/rain.py
}
python v2/picture.py (1..25)
python v2/deliver.py --subs-only
python v2/review.py 1 5
python v2/deliver.py
python v2/verify.py
```

## Revise a shot

- edit.py owns the frame counts, cut order and spoken starts. Source ranges are inclusive. The final timeline is zero-based. read.py holds the phrases. The hose cue and the duck arrival are placed in edit order by edit.py.
- kit.py builds the studio geometry. models.py, pipes.py and steel.py define the animated studies. studio.py owns their cameras, light rig, durations and render settings. To inspect one model, pass only its name after --proof.
- Final Blender jobs skip existing files. After a model change, archive its old work/v2/studio subfolder before rendering it again. Never mix frames from two versions of a model. Rebuild affected scenes with e.g. python v2/picture.py 9 10, then rerun delivery and verification.
- picture.py composites the studies and captions identifying engineering concepts. The clean master retains those on-screen labels. deliver.py burns the optional spoken subtitles into the second master. The SRT contains plain phrases and can be used with the clean master.
- soundtrack.py scores the final edit and produces a stereo mix. Rebuild it after timing changes. Scene 23's click coincides with local valve frame 151. The storm shots share a 30-frame rain loop and continuous phase, including the 175-frame boundary.
- rain.py clips each water column to the animated underside of the shell. The Boolean in the saved V1 lift can allow a false patch of water into the empty pool. Use rain/a0001?a0175, rain/b0001?b0147 and rain/lift0148?lift0285. Older b frames above 147 are superseded. The original shell motion still has a small clearance discrepancy relative to the rest wall during the heave. This animation illustrates a failure, not a dimensional simulation.
- review.py samples five positions per scene with subtitle styling. verify.py decodes both masters to EOF, checks frame and cue counts, and reports flat frames and possible holds. Review the exact transitions in motion when animation changes.
- Generated frames, model weights, audio and movies are outside version control. Copy the project work and output folders separately if transferring a production.

## Scope

The pool is a conceptual example. Gravel, collection, structural reinforcement, treatment and pressure relief depend on the site and engineered design. The empty-pool shot is a hypothetical failure. The two stacked tests change the relief path under the same exterior head. The simplified model exaggerates motion for readability. It is not a safe draining procedure.
