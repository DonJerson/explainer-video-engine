"""Offline voice, word cues, subtitles and original score for Turn."""
import json
import os
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro
from scipy import signal
from scipy.io import wavfile

score = json.loads(Path("docs/turn.json").read_text())
fps = score["fps"]
start = {name: frame / fps for name, frame in score["shots"].items()}
duration = score["frames"] / fps
sr = 48000
rng = np.random.default_rng(236)
mix = np.zeros((round(duration * sr), 2))


def clock(seconds):
    return np.arange(round(sr * seconds)) / sr


def lay(at, x, gain, pan=0):
    i = round(at * sr)
    if i >= len(mix):
        return
    x = x[:len(mix) - i] * gain
    mix[i:i + len(x)] += x[:, None] * np.sqrt([1 - pan, 1 + pan])


def tc(t):
    ms = round(t * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def narrate():
    folder = Path(os.getenv("KOKORO_DIR", "work/kokoro"))
    voice = Kokoro(str(folder / "kokoro-v1.0.int8.onnx"), str(folder / "voices-v1.0.bin"))
    if not voice.has_timings:
        raise ValueError("Use the duration-enabled model from model-files-v1.1")
    lines = list(score["narration"].items())
    cues, srt = [], []
    for j, (shot, script) in enumerate(lines):
        at = start[shot] + .035
        stop = start[lines[j + 1][0]] if j + 1 < len(lines) else duration
        phrases = script.split(" | ")
        text = " ".join(phrases)
        x, hz, phones = voice.create_timed(text, voice="am_puck", speed=1.05)
        end = at + len(x) / hz
        if end > stop:
            raise ValueError(f"{shot} narration runs {end - stop:.3f}s into the next line")
        # Keep complete sentences for prosody. The spaces in the phoneme stream
        # are the boundaries of the highlighted words, independent of shot cuts.
        times = [at] + [at + p.end for p in phones if p.phoneme == " "]
        if len(times) != len(text.split()):
            raise ValueError(f"Check merged words or expanded abbreviations in {shot}")
        k = 0
        for phrase in phrases:
            n = len(phrase.split())
            until = times[k + n] if k + n < len(times) else end
            cues.append(dict(text=phrase, starts=[round(t, 3) for t in times[k:k+n]], end=round(until, 3)))
            srt.append(f"{len(cues)}\n{tc(times[k])} --> {tc(until)}\n{phrase}\n")
            k += n
        x = signal.resample_poly(x.astype(float), sr, hz)
        x = signal.sosfilt(signal.butter(2, 76, fs=sr, btype="highpass", output="sos"), x)
        x = np.tanh(.195 * x / np.sqrt(np.mean(x*x)))
        lay(at, x, .94)
    Path("docs/turn-cues.json").write_text("[\n  " + ",\n  ".join(map(json.dumps, cues)) + "\n]\n")
    Path("output").mkdir(exist_ok=True)
    Path("output/Turn.srt").write_text("\n".join(srt))


def noise(d, lo, hi):
    x = signal.sosfilt(signal.butter(3, [lo, hi], fs=sr, btype="bandpass", output="sos"),
                       rng.normal(size=round(d * sr)))
    return x / np.std(x)


def tone(t, f):
    return np.sin(2*np.pi*t*f)


def ring(at, hz, volume, pan=0, length=.78):
    t = clock(length)
    body = tone(t, hz) + .29*tone(t, hz*2.01) + .15*tone(t, hz*4.16)
    lay(at, body * np.exp(-6*t/length)*np.minimum(1, t*560), volume, pan)


def railway():
    t = clock(duration)
    level = np.interp(t, [0, 1.4, 1.6, 3.9, 4.1, 6.8, 7, 10.4, 10.75, 16.55, 16.8, 18.5,
                          21.7, 27, 28.6, 28.8, 30.4, duration],
                      [.45, 1.45, .77, .8, .22, .23, .76, .7, 0, 0, .79, .26,
                       .12, .3, .65, 1.1, 1.3, 0])
    for p in [-.68, .68]:
        bed = noise(duration, 41, 148) + .22*noise(duration, 420, 1500) + .11*noise(duration, 2000, 6000)
        lay(0, bed * level, .027, p)
    # Rail joints and a small metallic after-ring on each passing axle.
    for a in np.arange(0, duration, .77):
        for offset in (.024, .208):
            at = a + offset
            if at >= duration:
                continue
            v = level[round(at * sr)]
            t = clock(.17)
            hit = noise(.17, 90, 500) + noise(.17, 820, 5120)*.32
            lay(at, hit * np.exp(-t*39), .056*v, -.25)
            ring(at, 169, .085*v, .21, .18)
            ring(at, 952, .016*v, .47, .3)
    for at, length, gain in [(.03, .58, .022), (29.71, 1.25, .037)]:
        t = clock(length)
        env = np.interp(t, [0, .08, .32*length, length], [0, 1, .85, 0])
        for f in [246.94, 293.66, 369.99, 440]:
            phase = t*f*(1 - .009*t + .002*tone(t, 4.2))
            lay(at, (tone(phase, 1) + .42*tone(phase, 2) + .18*tone(phase, 3)) * env, gain, .28)


def music():
    # Short picked notes against a low, pulsing string bed. Lift in the cup reveal.
    chords = [(47, 54, 62, 69), (43, 50, 59, 66), (38, 45, 54, 64), (45, 52, 61, 69)]
    for n in range(16):
        chord = chords[n % 4] if n < 14 else chords[2]
        t = clock(2.38)
        for j, note in enumerate(chord):
            hz = 440 * 2**((note-69)/12)
            pad = tone(t, hz) + tone(t, hz+.37) + .19*tone(t, hz*2)
            env = np.interp(t, [0, .22, 1.58, 2.38], [0, .96, .58, 0])
            lay(2*n, pad*env, .012/(1+j*.5), (-1)**j*.49)
        for i, j in enumerate([0, 2, 1, 3]):
            ring(2*n + i*.5, 440*2**((chord[j]-57)/12), .023 if i else .036, (-1)**i*.37, 1.15)
    for name in ["locked", "paths", "cup", "profile", "outer", "inner", "depart"]:
        at = start[name]
        t = clock(.42)
        lay(at-.26, noise(.42, 290, 2180)*np.sin(np.pi*t/.42)**3, .019)
        lay(at, tone(t, 52+23*np.exp(-t*14))*np.exp(-t*9), .104)
    for at, f, p in [(5.23, 587, -.4), (5.42, 880, .4), (12.53, 587, -.45),
                     (14.13, 880, .45), (27.03, 440, -.33), (27.68, 587, .33), (28.7, 880, 0)]:
        ring(at, f, .047, p, 1.31)
    # Light paper rolling on wood, fading as the cup leaves the shot.
    t = clock(start["profile"] - start["cup"])
    lay(start["cup"], noise(t.size/sr, 315, 2200) * (.55+.23*tone(t, 1.25)) *
        np.sqrt(np.maximum(0, np.sin(np.pi*t/t[-1]))), .021, -.22)


if __name__ == "__main__":
    narrate()
    railway()
    music()
    mix *= np.minimum(1, (duration-clock(duration)[:, None])*2.6)
    mix = np.tanh(mix) * .94
    wavfile.write("public/turn.wav", sr, (mix*32767).astype("<i2"))
