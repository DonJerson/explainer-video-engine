"""V3 sound (engine.episode.sound): score, foley at scene-local frames, narration, ducking.

    python v3/soundtrack.py        -> work/v3/mix.wav (48 kHz stereo, -14 LUFS), muxed by cut.py

Named sounds come from the shared library (blender/engine/assets/sfx); swap a WAV there to re-voice
every episode. One-off textures use the Mixer's synth voices. Cues are (scene, local frame).
"""
import sys

import numpy as np

import script
from script import FPS

sys.path.insert(0, str(script.ROOT.parents[1] / "blender"))
from engine.episode.sound import Mixer  # noqa: E402
from edit import plan  # noqa: E402

EDIT = plan()
AT = {i["id"]: i for i in EDIT}
m = Mixer(sum(i["length"] for i in EDIT) / FPS)
rng = m.rng


def T(scene, f=0):
    return (AT[scene]["frame"] + f) / FPS


def foley():
    s = m.sfx
    # hook / mud (V1 E01-E02 pictures)
    s("splash_small", T("hook", 5), .6)
    m.noise(T("hook", 126), 2.2, .017, 190, 1)
    for j in range(5):
        s("mud_thud", T("mud", 86 + 16 * j), .75)
    # tarp: rustle, rocks punch through, mud slumps
    for j in range(5):
        m.noise(T("tarp", 12 + 7 * j), .5, .02, 2, 2.5, -.4 + .2 * j, .05)
    s("squeak", T("tarp", 46), .57)
    for j, f in enumerate((76, 79, 82, 86, 90)):
        m.noise(T("tarp", f), .12, .05, 2, 6, -.5 + .25 * j, .001)
        m.impact(T("tarp", f), 210 + 30 * j, .04)
    for j in range(5):
        s("mud_thud", T("tarp", 110 + 12 * j), .75)
    # wood: planks knock in, rot creaks, collapse
    for j in range(7):
        m.impact(T("wood", 6 + 7 * j), 240 + 12 * j, .05, -.4 + .13 * j)
    for f in (80, 100, 118, 132):
        s("wood_creak", T("wood", f), .6)
    for j in range(6):
        m.impact(T("wood", 140 + 6 * j), 120 + rng.uniform(0, 60), .07)
    m.splash(T("wood", 160), 1.6, .7)
    # crack (V1 E03 from its frame 15: snap on local 150)
    s("splash_small", T("crack", 59), 1.3)
    s("wood_creak", T("crack", 106), .7)
    s("crack_snap", T("crack", 150))
    # gravel: stone pour, pipes, the gold valve glints
    s("gravel_pour", T("gravel", 16), .75)
    for j in range(14):
        m.impact(T("gravel", rng.uniform(16, 52)), rng.uniform(300, 700), .025, rng.uniform(-.6, .6))
    for j in range(6):
        m.tone(T("gravel", 58 + 8 * j), 520 + 40 * j, .12, .02, -.3 + .1 * j, 1, 4, .003)
    m.impact(T("gravel", 136), 700, .09)
    m.tone(T("gravel", 138), 1568, 1.4, .03, .2, 1, 2.5, .005, .1)
    m.tone(T("gravel", 141), 2093, 1.2, .022, -.2, 1, 2.5, .005, .1)
    # bars: steel drops, the pour, voids under the bars
    for j, f in enumerate((12, 17, 22, 27, 32, 37, 42)):
        s("steel_clank", T("bars", f), .7, -.6 + .2 * j)
    m.noise(T("bars", 62), 1.5, .04, 30, .7, attack=.1)
    s("uh_oh", T("bars", 142))
    # rust: drips, groan, pop on 100
    for f in (10, 21, 30, 41, 50):
        m.tone(T("rust", f), 1400 + rng.uniform(-200, 300), .09, .03, rng.uniform(-.4, .4), 1.6, 3, .002)
    m.tone(T("rust", 46), 62, 2.2, .04, 0, 1.15, .8, .4, .3)
    for f in (100, 101, 103):
        m.impact(T("rust", f), 180 + rng.uniform(0, 300), .1, rng.uniform(-.3, .3))
    for j in range(10):
        m.impact(T("rust", rng.uniform(104, 128)), rng.uniform(400, 900), .025, rng.uniform(-.6, .6))
    # cage: chairs pop, ties twist, shotcrete sprays, good chime
    for j in range(7):
        m.tone(T("cage", 24 + 2.5 * j), 900, .06, .03, -.6 + .2 * j, 1.2, 3, .002)
    for j in range(4):
        s("steel_clank", T("cage", 58 + 3 * j), .5, -.3 + .2 * j)
    for j in range(8):
        m.noise(T("cage", 66 + 2.5 * j), .1, .02, 2, 4, -.5 + .14 * j, .002)
    s("spray_hiss", T("cage", 90), .85)
    s("good_chime", T("cage", 171))
    # bake: heat shimmer, crack ticks, duck wince
    m.noise(T("bake", 14), 1.8, .007, 1, .1, attack=.6)
    for j in range(60):
        m.impact(T("bake", rng.uniform(70, 112)), rng.uniform(900, 1900), .012, rng.uniform(-.7, .7))
    s("squeak", T("bake", 72), .52)
    # cure: sprinkler pulses, good chime
    for j in range(12):
        m.noise(T("cure", 22 + 12 * j), .5, .014, 2, 1.2, -.4 + .07 * j, .02)
    s("good_chime", T("cure", 168), .85)
    # sponge (V1 E05)
    for f in (109, 129):
        m.impact(T("sponge", f), 568, .077)
    for j in range(6):
        m.tone(T("sponge", 60 + 15 * j), 1300 + rng.uniform(-200, 200), .08, .025, rng.uniform(-.4, .4), 1.6, 3, .002)
    # paint: roller, fill, blisters pop
    for j in range(4):
        m.noise(T("paint", 6 + 9 * j), .3, .03, 8, 1.5, -.3 + .2 * j, .03)
    m.splash(T("paint", 44), 1.6, .8)
    for j in range(14):
        m.tone(T("paint", rng.uniform(96, 132)), rng.uniform(500, 900), .07, .028, rng.uniform(-.5, .5), 1.8, 3, .002)
    # plaster (V1 E06), soup (V1 E07)
    m.tone(T("plaster", 124), 380, .24, .092, .12, 2.37, 2.6, .004)
    for j in range(60):
        m.impact(T("soup", rng.uniform(3, 76)), rng.uniform(176, 850), .012, rng.uniform(-.63, .63))
    # chlorine: bucket, powder, glug, creeping green
    m.impact(T("chlorine", 16), 150, .08)
    m.noise(T("chlorine", 22), 1.0, .03, 4, .8, attack=.1)
    m.splash(T("chlorine", 26), 1.2, .6)
    m.tone(T("chlorine", 96), 98, 2.5, .03, 0, .94, .7, .5, .35)
    # circulate (V1 E08 + E09): pump hum, return jets
    m.tone(T("circulate", 60), 60, 4, .012, 0, 1, .2, .6, .5)
    s("splash_big", T("circulate", 206), .5)
    # storm: sunny, then thunder on the cut, rain, the drain
    s("splash_small", T("storm", 2), .4)
    s("thunder", T("storm", 57), .75)
    m.rain_bed(T("storm", 57), T("rewind"))
    m.noise(T("storm", 131), 3.0, .02, 30, .5, attack=.3)
    # boat: groan of a hull
    m.tone(T("boat", 20), 83, 6, .024, 0, 1.05, .34, .31, .21)
    for f in (110, 140, 160):
        s("wood_creak", T("boat", f), .6, rng.uniform(-.3, .3))
    # pop: heave, thunder, launch squeak, landing
    s("heave_boom", T("pop", 1))
    s("thunder", T("pop", 1), .5)
    for j in range(8):
        m.impact(T("pop", rng.uniform(3, 20)), rng.uniform(200, 600), .04, rng.uniform(-.6, .6))
    s("squeak", T("pop", 57))
    m.impact(T("pop", 91), 300, .05)
    # rewind: tape whirr up
    s("tape_rewind", T("rewind", 0), .6)
    # valve: low pressure, the click on "clicks" (local 163), water through
    m.rain_bed(T("valve"), T("night"), .45)
    m.tone(T("valve", 110), 70, 1.8, .03, 0, 1.2, 1, .4, .3)
    s("valve_click", T("valve", 163))
    # save: inflow gush, weight settles
    s("splash_big", T("save", 12), .6)
    m.noise(T("save", 12), 6.0, .015, 25, .4, attack=.5)
    m.tone(T("save", 117), 98, 1.6, .04, 0, 1, 1.2, .01, .3)
    # night: crickets, last squeak
    m.crickets(T("night", 20), T("night", AT["night"]["length"] - 10))
    s("squeak", T("night", 300), .54)


def chord_freq(n):
    return 440 * 2 ** ((n - 69) / 12)


def score():
    """Four soft mallets over a bass pedal; minor in the storm, out from the heave to the valve."""
    chords = [(50, 57, 62, 66, 69), (47, 54, 62, 66, 69), (43, 50, 59, 62, 69), (45, 52, 61, 64, 71)]
    tense = [(45, 52, 57, 60, 64), (46, 53, 58, 62, 65)]
    for bar, start in enumerate(np.arange(.04, m.seconds - 3, 3.)):
        if T("pop") - 1 < start < T("valve", 40):
            continue
        chord = tense[bar % 2] if T("storm", 57) <= start < T("pop") else chords[bar % 4]
        for step, degree in [(0, 0), (.75, 2), (1.125, 4), (1.875, 3), (2.625, 1)]:
            if (bar + degree) % 7 == 2:
                continue
            f = chord_freq(chord[degree])
            m.tone(start + step, f, 1.58, .025 if degree == 0 else .012, (degree - 2) * .23, 1, 3.3, .016, .36, bus=m.music)
            m.tone(start + step, f * 2.01, .38, .004, (2 - degree) * .16, 1, 6, .005, bus=m.music)
        for degree in (1, 2):
            m.tone(start, chord_freq(chord[degree]), 3.5, .005, .52 if degree == 1 else -.52, 1.001, .53, .54, .19, bus=m.music)
    for j, n in enumerate((50, 57, 62, 66, 69, 74)):
        m.tone(m.seconds - 3.2 + .094 * j, chord_freq(n), 2.9 - .09 * j, .021, (j - 3) * .16, 1, 2.7, .012, .18, bus=m.music)


if __name__ == "__main__":
    score()
    foley()
    m.finish(script, EDIT, script.WORK / "mix.wav", music_gain=3.4, lufs=-14)
