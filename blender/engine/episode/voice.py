"""Kokoro narration, one WAV per spoken segment, cached by voice + speed + text.

Writes WORK/voice/<scene>-<n>-<hash>.wav and WORK/voice.json (durations and estimated word timings,
syllable-weighted with pauses at punctuation) for 2-3 word captions. Only edited lines regenerate.
" / " in a segment marks a caption break and is not spoken.
"""
import hashlib
import json
import re
from pathlib import Path

CACHE = Path.home() / ".cache/hyperframes/tts"


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    n = len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and not w.endswith("le") and len(w) > 3 else 0)
    return max(1, n)


def word_times(text, seconds):
    """Spread the measured duration over words by syllables, with extra weight at punctuation."""
    words = text.split()
    weights = [syllables(w) + (1.6 if w[-1] in ",." else 0) + (2.2 if w[-1] in "?!" else 0) for w in words]
    total = sum(weights)
    t, out = 0.0, []
    for w, k in zip(words, weights):
        speak = syllables(w) / total * seconds
        out.append(dict(word=w, start=round(t, 3), end=round(t + speak, 3)))
        t += k / total * seconds
    return out


def synthesize(script, cache=CACHE):
    import numpy as np
    import soundfile as sf
    engine = None
    folder = script.WORK / "voice"
    folder.mkdir(parents=True, exist_ok=True)
    data = []
    for scene in script.SCENES:
        segs = []
        for n, marked in enumerate(scene["segs"]):
            text = marked.replace(" / ", " ")
            tag = hashlib.sha1(f"{script.VOICE}{script.SPEED}{text}".encode()).hexdigest()[:8]
            path = folder / f"{scene['id']}-{n}-{tag}.wav"
            if not path.exists():
                if engine is None:
                    from kokoro_onnx import Kokoro
                    engine = Kokoro(str(cache / "models/kokoro-v1.0.onnx"), str(cache / "voices/voices-v1.0.bin"))
                audio, hz = engine.create(text, voice=script.VOICE, speed=script.SPEED, lang="en-us")
                edge = np.flatnonzero(np.abs(audio) > 0.006)
                audio = audio[max(0, edge[0] - 240): edge[-1] + 1200]
                sf.write(path, audio, hz)
            seconds = sf.info(path).duration
            segs.append(dict(text=text, marked=marked, file=path.name, seconds=round(seconds, 3),
                             words=word_times(text, seconds - 0.05)))
        data.append(dict(id=scene["id"], segs=segs))
        print(f"{scene['id']:10} {sum(s['seconds'] for s in segs):5.2f}s", flush=True)
    (script.WORK / "voice.json").write_text(json.dumps(data, indent=1))
    print("speech", round(sum(s["seconds"] for d in data for s in d["segs"]), 1), "s")
    return data
