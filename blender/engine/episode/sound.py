"""Episode sound: synth foley voices, a rendered SFX library, narration bus, score ducking, loudnorm.

    m = Mixer(seconds)                       # 48 kHz stereo buses: m.fx, m.music
    m.sfx("squeak", t, gain=1, pan=0)        # library WAV from engine/assets/sfx (swap files to re-voice)
    m.tone(...), m.noise(...), m.impact(...)  # parametric synth for one-off sounds
    m.finish(script, edit, path, music_gain=3.4, lufs=-14)

Library: `python -m engine.episode.sound --build` renders every PRESET to assets/sfx/<name>.wav.
Replace any file with a real recording of the same name; episodes pick it up with no code change.
"""
import math
import subprocess
import zlib
from pathlib import Path

import numpy as np

SR = 48000
TAU = 2 * math.pi
LIBRARY = Path(__file__).resolve().parents[1] / "assets" / "sfx"


class Mixer:
    def __init__(self, seconds, seed=739):
        self.n = round(SR * seconds)
        self.seconds = seconds
        self.rng = np.random.default_rng(seed)
        self.fx = np.zeros((self.n, 2), np.float32)
        self.music = np.zeros((self.n, 2), np.float32)
        self._lib = {}

    # ------------------------------------------------------------ primitives
    def put(self, t, x, pan=0., bus=None):
        bus = self.fx if bus is None else bus
        n = round(t * SR)
        if n >= self.n:
            return
        if n < 0:
            x, n = x[-n:], 0
        x = x[: self.n - n]
        if x.ndim == 2:
            bus[n: n + len(x)] += x
            return
        bus[n: n + len(x), 0] += x * math.sqrt((1 - pan) / 2) * 1.414
        bus[n: n + len(x), 1] += x * math.sqrt((1 + pan) / 2) * 1.414

    @staticmethod
    def clock(d):
        return np.arange(max(2, round(SR * d))) / SR

    @staticmethod
    def envelope(t, attack, release):
        return np.minimum(1, t / attack) * np.minimum(1, (t[-1] - t) / release)

    def tone(self, start, f, d, v, pan=0., ratio=1., decay=3., attack=.009, rich=.12, bus=None):
        t = self.clock(d)
        phase = TAU * f * (t + (ratio - 1) * t * t / (2 * d))
        y = np.sin(phase) + rich * np.sin(phase * 2.004) + rich * .35 * np.sin(phase * 3.002)
        self.put(start, v * y * self.envelope(t, attack, .06) * np.exp(-decay * t / d), pan, bus)

    def noise(self, start, d, v, band=12, decay=2., pan=0., attack=.008):
        """Band-limited noise: small band = hiss/spray, large band = rumble."""
        t = self.clock(d)
        s = np.cumsum(self.rng.normal(size=len(t) + band))
        w = (s[band:] - s[:-band]) / math.sqrt(band)
        self.put(start, v * w * np.exp(-decay * t / d) * self.envelope(t, attack, .07), pan)

    # ------------------------------------------------------------ voices
    def impact(self, start, hz=130, v=.11, pan=0.):
        self.tone(start, hz, .26, v, pan, .55, 6, .002, .38)
        self.noise(start, .135, v * .56, 5, 7, pan, .001)
        self.tone(start + .013, hz * 3.74, .127, v * .41, pan, 1, 4, .001)

    def clank(self, start, v=.08, pan=0.):
        for k, r in enumerate((1, 2.76, 5.4)):
            self.tone(start, 420 * r, .7 / (k + 1), v / (k + 1.5), pan, 1, 5, .001, .05)
        self.noise(start, .05, v * .5, 3, 8, pan, .001)

    def splash(self, start, d, gain=1.):
        self.noise(start, d, .028 * gain, 18, 1.8)
        for _ in range(int(d * 16)):
            u = self.rng.random()
            self.tone(start + d * u, self.rng.uniform(240, 890), self.rng.uniform(.04, .15), gain * .027 * (1 - u * .5),
                      self.rng.uniform(-.55, .55), 1.72, 1.6, .006)

    def squeak(self, start, v=.087):
        for shift in (0, .27):
            self.tone(start + shift, 680, .1, v, .15, 1.77, .24, .015, .57)
            self.tone(start + shift + .087, 1170, .125, v * .82, .15, .63, 1.3, .008, .51)

    def thunder(self, start, v=.06):
        self.noise(start, 3.25, v, 312, 3.25, attack=.055)
        self.noise(start, .4, v * .7, 40, 5, attack=.004)
        self.tone(start, 57, 2.3, v, .1, .46, 3, .05)

    def creak(self, start, d=.9, v=.04, pan=0.):
        t = self.clock(d)
        phase = TAU * np.cumsum(95 + 35 * np.sin(TAU * 1.3 * t)) / SR
        grit = (self.rng.random(len(t)) < .03) * 1.
        self.put(start, v * (np.sign(np.sin(phase)) * .4 + np.sin(phase)) * (.5 + grit) * self.envelope(t, .1, .2), pan)

    def rain_bed(self, a, b, v=1.):
        for chan in (-.68, .68):
            s = a
            while s < b:
                d = min(6.23, b - s + .7)
                self.noise(s, d, .0053 * v, 3, .17, chan, .69)
                self.noise(s, d, .008 * v, 65, .12, chan, .78)
                s += 5.21

    def chime(self, start, v=.04):
        for j in range(3):
            self.tone(start + .12 * j, 622 * 1.26 ** j, .9, v, -.3 + .3 * j, 1, 2.2, .004, .2)

    def uhoh(self, start, v=.045):
        self.tone(start, 311, .32, v, 0, 1, 1.5, .01, .3)
        self.tone(start + .3, 233, .6, v, 0, .9, 2., .01, .3)

    def click(self, start, v=.15):
        self.impact(start, 701, v)
        self.impact(start + .056, 390, v * .63)

    def crickets(self, a, b, v=.006):
        j, s = 0, a
        while s < b:
            for k in range(3):
                self.tone(s + k * .035, 4300, .025, v, .55 if j % 2 else -.55, 1, 2, .003, 0)
            j += 1
            s = a + j * .16 + self.rng.uniform(0, .05)

    # ------------------------------------------------------------ library
    def sfx(self, name, t, gain=1., pan=0.):
        """Place LIBRARY/<name>.wav (mono or stereo, any rate). Missing file -> KeyError listing presets."""
        if name not in self._lib:
            path = LIBRARY / f"{name}.wav"
            if not path.exists():
                raise KeyError(f"no SFX {name!r}; build with `python -m engine.episode.sound --build` "
                               f"(presets: {', '.join(PRESETS)})")
            import soundfile as sf
            a, hz = sf.read(path, dtype="float32")
            if hz != SR:
                idx = np.arange(int(len(a) * SR / hz)) * hz / SR
                a = (np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in range(a.shape[1])], 1)
                     if a.ndim == 2 else np.interp(idx, np.arange(len(a)), a)).astype(np.float32)
            self._lib[name] = a
        a = self._lib[name]
        if a.ndim == 2 and pan:
            a = a * np.array([math.sqrt(1 - pan), math.sqrt(1 + pan)], np.float32)
        self.put(t, a * gain, pan if a.ndim == 1 else 0.)

    # ------------------------------------------------------------ narration and the final mix
    def speech(self, script, edit):
        import soundfile as sf
        out = np.zeros(self.n, np.float32)
        for item in edit:
            for cue in item["cues"]:
                a, hz = sf.read(script.WORK / "voice" / cue["file"], dtype="float32")
                if a.ndim > 1:
                    a = a.mean(1)
                a = np.interp(np.arange(int(len(a) * SR / hz)) * hz / SR, np.arange(len(a)), a).astype(np.float32)
                a *= .128 / max(1e-6, float(np.sqrt(np.mean(a * a))))
                at = round((item["frame"] + cue["start"]) / script.FPS * SR)
                out[at: at + len(a)] += a[: self.n - at]
        return out

    def duck_curve(self, speech, depth=.45):
        """Gain for the music bus: -7 dB under the voice, ~120 ms attack, ~450 ms release."""
        hop = SR // 100
        env = np.sqrt(np.convolve(speech ** 2, np.ones(hop) / hop, "same"))[::hop] > .02
        g, lvl = np.ones(len(env), np.float32), 1.
        for i, on in enumerate(env):
            target = depth if on else 1.
            lvl += (target - lvl) * (.08 if target < lvl else .022)
            g[i] = lvl
        g = np.repeat(g, hop)
        return g[: self.n] if len(g) >= self.n else np.pad(g, (0, self.n - len(g)), "edge")

    def levels(self, speech, window=.5):
        """Median speech / music / fx levels in dB, for a quick balance check without listening."""
        w = round(SR * window)
        def db(x):
            x = x.mean(1) if x.ndim == 2 else x
            x = x[: len(x) // w * w].reshape(-1, w)
            return 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-9)
        s = db(speech)
        return dict(speech=float(np.median(s[s > -40])), music=float(np.median(db(self.music))),
                    fx=float(np.median(db(self.fx))))

    def finish(self, script, edit, path, music_gain=3.4, lufs=-14.):
        speech = self.speech(script, edit)
        mix = self.music * self.duck_curve(speech)[:, None] * music_gain + self.fx + speech[:, None]
        mix[-SR:] *= np.linspace(1, 0, SR)[:, None]
        import soundfile as sf
        raw = Path(path).with_name(Path(path).stem + "-raw.wav")
        sf.write(raw, np.tanh(mix * .99), SR, subtype="PCM_24")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af", f"loudnorm=I={lufs}:LRA=9:TP=-1.5",
                        "-ar", str(SR), "-c:a", "pcm_s16le", str(path)], check=True)
        lv = self.levels(speech)
        lv["music"] += 20 * math.log10(music_gain)
        print("wrote", path, f"{self.seconds:.2f}s;", "levels dB (pre-norm):",
              {k: round(v, 1) for k, v in lv.items()})


# Rendered once into LIBRARY. Each takes a Mixer and draws the sound starting at t=.02 s.
PRESETS = {
    "squeak": (1.0, lambda m: m.squeak(.02)),
    "thunder": (4.0, lambda m: m.thunder(.02, .1)),
    "valve_click": (3.0, lambda m: (m.click(.02), m.splash(.1, 2.58, .8))),
    "splash_small": (1.2, lambda m: m.splash(.02, 1.0, .8)),
    "splash_big": (3.2, lambda m: m.splash(.02, 3.0, 1.)),
    "crack_snap": (1.8, lambda m: (m.impact(.02, 95, .16), m.noise(.02, 1.4, .05, 57, 1.9))),
    "heave_boom": (2.0, lambda m: (m.impact(.02, 64, .235), m.noise(.02, 1.55, .069, 94, 3.7))),
    "steel_clank": (.9, lambda m: m.clank(.02, .08)),
    "wood_creak": (1.1, lambda m: m.creak(.02, .9, .05)),
    "good_chime": (1.4, lambda m: m.chime(.02)),
    "uh_oh": (1.1, lambda m: m.uhoh(.02)),
    "rain_loop": (6.5, lambda m: m.rain_bed(.0, 6.5, 1.6)),
    "crickets": (3.2, lambda m: m.crickets(.02, 3.1, .012)),
    "tape_rewind": (2.8, lambda m: (m.tone(.02, 180, 2.7, .05, 0, 6., .2, .05, .4), m.noise(.02, 2.7, .02, 2, .1, attack=.2))),
    "gravel_pour": (1.6, lambda m: m.noise(.02, 1.4, .06, 4, .6, attack=.1)),
    "spray_hiss": (2.2, lambda m: m.noise(.02, 2.1, .06, 6, .3, attack=.15)),
    "mud_thud": (.7, lambda m: (m.noise(.02, .42, .05, 62, 1.9), m.tone(.02, 74, .48, .06, 0, 1.4, 1))),
}


def build_library(names=None, overwrite=False):
    import soundfile as sf
    LIBRARY.mkdir(parents=True, exist_ok=True)
    for name in names or PRESETS:
        path = LIBRARY / f"{name}.wav"
        if path.exists() and not overwrite:
            continue
        seconds, draw = PRESETS[name]
        m = Mixer(seconds, seed=zlib.crc32(name.encode()) % 1000)
        draw(m)
        # Natural level: sfx(name, t) sounds as loud as the synth call it came from. A replacement
        # recording should peak near the same level (printed here) to keep episode gains valid.
        sf.write(path, np.clip(m.fx, -1, 1), SR, subtype="PCM_16")
        print(f"sfx {path.name:18} peak {float(np.abs(m.fx).max()):.3f}")


if __name__ == "__main__":
    import sys
    if "--build" in sys.argv:
        build_library(overwrite="--overwrite" in sys.argv)
