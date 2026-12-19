"""Real fix: chairs lift the bars, cross bars are tied into a cage, shotcrete wraps every bar."""
import _v3  # noqa: F401
from random import Random

import numpy as np

from duck import make_duck
from engine.animation import cut, visible
from engine.grains import Flight
from engine.studio import grow, orient, place
from _slab import BARS, GRAVEL_Z, R, SLAB_Z, Y0, Y1, bar, close, concrete, site, steel, wide
from _walls_kit import pop

LIFT = (24, 42)          # "So you lift the bars on chairs"
TIE = (58, 86)           # "tie a cage"
SPRAY = (90, 150)        # "and blast concrete right through it"
REST = GRAVEL_Z + .024 + R
UP = .062
CROSS_Y = [-1.3, -.55, .2, .95]


def build(st, shot):
    site(st)
    mat = steel(st)
    orange = st.mat('Rebar chair', 'F08A24', .45, coat=.2)
    wire = st.mat('Tie wire', '2A2F33', .4, .8)
    rng = Random(3)
    for i, x in enumerate(BARS):
        b = bar(st, x, REST, mat)
        o = b.location.copy()
        place(b, [(LIFT[0] + 2 * i, tuple(o)), (LIFT[0] + 2 * i + 9, (o.x, o.y, o.z + UP))])
        for y in [Y0 + .09, -.7, .3, 1.2]:
            c = st.cyl('Chair', (x, y, GRAVEL_Z + .02), (x, y, REST - R + UP), .03, orange, 12, .002, r2=.012)
            t = LIFT[0] - 8 + 2 * i
            pop(c, t)
            visible(c, t - 1)
    top_z = REST + UP + R * 2
    for j, y in enumerate(CROSS_Y):
        xb = st.cyl('Cross bar', (-2.62, y, top_z), (-.38, y, top_z), R * .9, mat, 16, .002)
        t = TIE[0] + 4 * j
        o = xb.location.copy()
        place(xb, [(t, (o.x, o.y, o.z + .6)), (t + 7, tuple(o))])
        visible(xb, t)
        for i, x in enumerate(BARS):
            tie = st.ring('Tie', (x, y, top_z - R * .9), (1, 1, 0), R * 1.35, .0028, wire, segs=16)
            tt = t + 9 + i * 1.6
            grow(tie, [(tt - 1, .01), (tt + 3, 1.15), (tt + 5, 1.)])
            visible(tie, int(tt - 1))
    # Shotcrete sweeps left to right and buries the cage, under the bars as well as over them.
    def top(f, X, Y):
        k = np.clip((f - SPRAY[0] - (X + 2.75) * 16) / 18, 0, 1)
        k = k * k * (3 - 2 * k)
        return GRAVEL_Z + (SLAB_Z - GRAVEL_Z) * k + .018 * np.sin(X * 23 + Y * 7) * k * (1 - k)
    slab, cmat = concrete(st, top, [1, *range(SPRAY[0], SPRAY[1] + 12, 2), 239], wet=[(1, .55), (239, .45)])
    nozzle = st.empty('Nozzle path')
    hose = st.cyl('Shotcrete nozzle', (0, 0, 0), (0, -.36, .16), .045, orange, 20, .004, parent=nozzle)
    nx = lambda f: -2.75 + (f - SPRAY[0]) / 16 + .06 * np.sin(f * .9)
    place(nozzle, [(f, (nx(f), -1.05, SLAB_Z + .42)) for f in range(SPRAY[0] - 4, SPRAY[1] + 1, 2)])
    visible(nozzle, SPRAY[0] - 4, SPRAY[1], children=True)
    spray = Flight()
    for k in range(2600):
        f = rng.uniform(SPRAY[0], SPRAY[1] - 4)
        a = np.array([nx(f), -1.05, SLAB_Z + .42])
        end = (a[0] + rng.uniform(-.14, .14), rng.uniform(-1.58, -.5), SLAB_Z - .03)
        r = rng.uniform(.006, .014)
        spray.add(tuple(a), end, f, f + rng.uniform(3, 6), (r, r, r * 1.3), arch=.02)
    spray.build(st, 'Shotcrete • spray', cmat, 1, False, True)
    green = st.mat('Encased', '45E07A', .3, emission='22D35F', power=1.2)
    for x in BARS:
        ring = st.ring('Fully wrapped', (x, Y0 - .004, REST + UP), (0, 1, 0), R * 1.9, .0045, green, segs=40)
        grow(ring, [(171, .01), (176, 1.25), (180, 1.)])
        visible(ring, 171)
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (-.45, -.9, GRAVEL_Z + .03)), (57, (-.45, -.9, GRAVEL_Z + .03))])
    orient(duck, [(1, (0, 0, 40)), (40, (0, 0, 60))])
    visible(duck, None, 57, children=True)
    wide(st, '01 • Chairs', 1, 57)
    cut(st, '02 • Tie the cage', [(58, (-1.25, -2.55, -.62), (-1.5, -.35, -1.25), 27),
                                  (89, (-1.35, -2.45, -.66), (-1.5, -.35, -1.25), 28)], 4.)
    cut(st, '03 • Shotcrete', [(90, (-.95, -3.6, -.3), (-1.55, -.4, -1.2), 26),
                               (150, (-1.15, -3.3, -.4), (-1.55, -.4, -1.2), 27)], 5.)
    close(st, '04 • Wrapped all round', 151, 239, x=-1.65, push=.45)
