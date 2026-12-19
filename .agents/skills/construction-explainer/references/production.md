# Production notes from Concrete Boat

All paths below start at the repository root. Recheck current files before assuming the original episode settings still apply.

## A worked example

The original cut introduced steel while gravel was still appearing. The viewer lost the reason for the gravel and the timing of the steel. See `projects/backyard pool/docs/concrete-boat-v2.md` for the proposed second cut. Its 25 scenes and 3:30 target are a draft, not a rendered master or a series-wide runtime.

1. Show water collecting at the bottom of the prepared excavation. Let the viewer wonder where it can go once the slab covers it.
2. Place the collector and washed gravel for this design. Track one blue drop between stones to the collector. Establish the gold relief fitting. Keep the circulation lines visually distinct.
3. Show supports raising the reinforcing bars. Follow concrete into the clearance under a bar. Let the viewer inspect the section before hiding it.
4. During the storm, follow the same blue path. Compare a blocked relief path with a working valve under matching conditions. Show water entering and the pressure difference decreasing. Avoid implying the valve anchors the shell or guarantees safe draining.

For filtration, follow one leaf to the skimmer and a smaller particle to the filter. Show the pump moving water and the filter capturing debris. Keep sanitation a separate concept. Use the same device for other topics, such as following a load from a bridge deck through its supports into the ground.

## Locate the real production inputs

- projects/backyard pool/blender/episode.json defines the timeline. Local Blender frames start at 1. Global frame ranges are zero-based with exclusive ends. Global frame = shot start + local frame - 1.
- projects/backyard pool/blender/episode.py builds shots from projects/backyard pool/blender/shots. Inspect blender/engine/studio.py, blender/engine/render.py and the project shots/stage.py for scene, camera and animation helpers before adding new ones.
- projects/backyard pool/blender/episode_finish.py assembles the full cut. The original built flag selects pilot footage through finish.py. It does not report render completion. Run `python "projects/backyard pool/blender/episode_finish.py" --check` from the root for actual coverage. A missing-frame report returns a nonzero status.
- The original assembler assumes 2,655 frames at 30 fps, a specific audio track, cue index, valve click and pilot ranges. Update these together for a new timeline. Derive duration and event positions from the new edit. Keep event checks meaningful.
- The shared blender/engine/runner.py locks the GPU across projects on Windows and Unix. Keep generated files in the selected project work and output directories. A saved .blend may contain preview settings or stale animation. Rebuild affected shots or explicitly apply the updated animation before rendering. A Python source edit alone cannot update a saved scene.

## Resume and verify

Check active jobs and logs first. Compare dimensions, samples, shutter, color transform and frame range with an approved shot. Some source scenes were 360 pixels wide. The original full render used 1080 x 1920, 38 Cycles samples and motion blur with a 0.32-frame shutter. Preserve these for a matching resume unless the current project specifies otherwise.

Validate image readability and dimensions as well as file counts. Isolate revisions in a separate output directory. Reuse frames only when their inputs still match. A no-overwrite render will silently retain old animation. Exclude missing-frame slates from delivery.

For motion checks, compare evaluated transforms and rendered frames. In shots/_storm_kit.py the original fall and reset keys were 0.001 frames apart. Blender merged them and both rain sheets stayed still. The corrected animate_rain spaces resets outside the exposure. Check frames 29-32 and the storm-to-lift cut. At the original 30-frame period, 175 elapsed frames give a phase of 25. Recompute the phase after retiming. Check splashes against the moving waterline and review topology warnings in motion.

After encoding, use ffprobe to check dimensions, frame rate, duration, frame count and audio streams against the edit. Inspect the captioned and clean exports separately. Listen for clipped words and effects masking narration. Check captions at phone size. A matching stream duration cannot establish synchronization.
