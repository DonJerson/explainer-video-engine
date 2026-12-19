"""Wrong fix: a bucket of chlorine into still green water. It clears, gunk sinks, the still corners go green again."""
import _v3  # noqa: F401
from math import sin
from random import Random

from mathutils import Vector

from basin import floor_z
from engine.animation import cut, visible
from engine.grains import Flight
from engine.studio import grow, orient, place
from water import SURFACE
from _care_kit import algae_flecks, bob, duck, pool_water, sample, yard

DUMP = (16, 40)        # "Dump in chlorine?"
CLEAR = (34, 62)       # "It clears for two days"
REGROW = (96, 170)     # "Then the still corners go green again"
MURK = [(1, 1.), (CLEAR[0], 1.), (CLEAR[1], .06), (REGROW[0], .06), (REGROW[1], .82), (223, .86)]


def build(st, shot):
    quartz, _ = yard(st, pad=False)
    pool_water(st, [(1, SURFACE), (223, SURFACE)], MURK, 223, quartz=quartz)
    rng = Random(77)
    # The giant bucket tips at the rim; a white stream glugs in.
    white = st.mat('Bucket', 'F4F6F7', .4, coat=.2)
    band = st.mat('Bucket label', 'F2B33D', .5)
    pail = st.empty('Bucket pivot')
    st.cyl('Bucket body', (0, 0, -.7), (0, 0, .7), .62, white, 40, .02, parent=pail, r2=.74)
    st.cyl('Bucket label', (0, 0, -.15), (0, 0, .25), .69, band, 40, .006, parent=pail)
    place(pail, [(1, (-1.6, -1.35, 3.2)), (DUMP[0], (-1.6, -1.25, 1.35)), (DUMP[1] + 6, (-1.6, -1.25, 1.35)),
                 (DUMP[1] + 16, (-1.6, -1.45, 3.4))])
    orient(pail, [(1, (0, 0, 0)), (DUMP[0], (0, 0, 0)), (DUMP[0] + 8, (0, 115, 0)), (DUMP[1] + 6, (0, 115, 0)),
                  (DUMP[1] + 16, (0, 30, 0))])
    visible(pail, None, DUMP[1] + 16, children=True)
    powder = Flight()
    for k in range(3200):
        f = rng.uniform(DUMP[0] + 6, DUMP[1])
        a = (-.95 + rng.uniform(-.15, .15), -1.25 + rng.uniform(-.25, .25), 1.0)
        b = (-.45 + rng.uniform(-.35, .35), -1.0 + rng.uniform(-.4, .4), SURFACE)
        r = rng.uniform(.01, .026)
        powder.add(a, b, f, f + rng.uniform(5, 9), (r, r, r), arch=.06)
    powder.build(st, 'Chlorine • stream', st.mat('Chlorine', 'FBFCF6', .5, emission='FFFFFF', power=.25), 1, True)
    # Dead algae settles as grey-green sludge on the floor.
    sludge = st.mat('Dead algae', '5D6146', .9)
    for k in range(70):
        x = rng.uniform(-2.8, 2.8)
        y = rng.uniform(-1.3, 1.4)
        blob = st.oval('Sludge', (x, y, floor_z(x) + .006), (rng.uniform(.06, .16), rng.uniform(.05, .13), .012), sludge, 2)
        t = rng.uniform(CLEAR[0] + 6, CLEAR[1] + 18)
        grow(blob, [(t, .01), (t + 14, 1.)])
        visible(blob, int(t))
    # Green comes back first where water never moves: the corners and under the step.
    for ob, threshold, p, a in algae_flecks(st, lambda f: sample(MURK, f), count=200, seed=12):
        corner = min(abs(p[0] - 3.0), abs(p[0] + 3.0)) < .9 or abs(p[1] - 1.55) < .5
        f = (REGROW[0] + (8 if corner else 50) + rng.uniform(0, 20))
        grow(ob, [(f - 4, 0.), (f + 6, 1.)])
        visible(ob, int(f - 3))
    drift = [(f, (.4 + .5 * sin(f * .02), -.5, SURFACE), -10 + 20 * sin(f * .03)) for f in range(1, 226, 6)]
    root, body = duck(st, drift)
    loc, rot = bob(range(1, 230, 5), amp=.004)
    place(body, loc)
    orient(body, rot)
    cut(st, '01 • Dump', [(1, (-.25, -9.6, 1.6), (-.2, -.4, -.2), 27),
                          (95, (-.1, -9.3, 1.75), (.05, -.4, -.25), 27)], 5.)
    cut(st, '02 • Corners', [(96, (1.4, -6.2, 1.25), (2.2, .4, -.6), 30),
                             (223, (1.9, -4.9, .85), (2.5, .6, -.7), 33)], 4.5)
