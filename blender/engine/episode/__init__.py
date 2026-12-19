"""Plain-Python episode pipeline (no bpy): narration -> timeline -> renders -> sound -> assembly.

A project keeps only its data in a `script` module (ROOT, WORK, OUT, FPS, VOICE, SPEED, LEAD, BEAT,
TAIL, SCENES and optional SYNC) plus thin entry scripts. See blender/engine/README.md, "Episode pipeline".

    voice.synthesize(script)            Kokoro narration per segment, cached by text  -> WORK/voice.json
    timeline.plan(script)               scene lengths and cue frames                  -> list of scene dicts
    timeline.write(script, items, ...)  WORK/edit.json + the Blender episode manifest
    timeline.check_sync(items, sync)    fail when a picture event drifts from its word
    assemble.encode(...)                frames + chips + captions + audio -> mp4
    sound.Mixer                         synth foley, rendered SFX library, score ducking, loudnorm
"""
