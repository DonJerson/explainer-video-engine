"""Consequence of bars on the dirt: water reaches bare steel, it rusts, swells and spalls the cover off."""
import _v3  # noqa: F401
from random import Random

import numpy as np

from engine.animation import visible
from engine.grains import Flight
from engine.studio import grow, place
from _slab import BARS, GRAVEL_Z, R, SLAB_Z, Y0, bar, close, concrete, site, steel
from _walls_kit import arrow_mat, shake, smooth

WATER = (8, 60)       # "Water finds the bare steel"
RUST = (45, 100)      # years pass: steel goes orange and swells
POP = 100             # "and pops the concrete off"


def build(st, shot):
    site(st)
    mat = steel(st, rusty=[(RUST[0], 0.), (RUST[1], 1.)])
    rng = Random(9)
    z = GRAVEL_Z + .024 + R
    bars = [bar(st, x, z, mat) for x in BARS]
    for b in bars:
        b.rotation_mode = 'XYZ'
        s0 = tuple(b.scale)
        for f, k in [(RUST[0], 1.), (RUST[1], 1.42)]:
            b.scale = (s0[0] * k, s0[1] * k, s0[2])
            b.keyframe_insert('scale', frame=f)
    slab, cmat = concrete(st, lambda f, X, Y: np.full_like(X, SLAB_Z), [1, 229], wet=(1, .25))
    stain = st.mat('Rust stain', '8A3A12', .9)
    blue = arrow_mat(st, 'blue')
    dark = st.mat('Spall crack', '1E1A17', .9)
    for x in BARS:
        # Groundwater wicks up through the gravel to the bare underside.
        for k in range(6):
            t = WATER[0] + k * 9 + rng.uniform(0, 6)
            d = st.oval('Water bead', (x, Y0 - .006, GRAVEL_Z - .12), (.016, .004, .021), blue, 2)
            place(d, [(t, (x + rng.uniform(-.06, .06), Y0 - .006, GRAVEL_Z - .12)),
                      (t + 16, (x + rng.uniform(-.012, .012), Y0 - .006, z - R * .8))])
            grow(d, [(t - 1, .01), (t + 2, 1.), (t + 16, 1.), (t + 20, .01)])
        ring = st.oval('Stain', (x, Y0 - .001, z), (R * 1.1, .0008, R * 1.1), stain, 2)
        grow(ring, [(RUST[0], .01), (RUST[0] + 12, 1.), (RUST[1], 2.4)])
        visible(ring, RUST[0])
        # Cracks run from the swelling bar up to the surface, then the cover breaks out.
        for side in (-1, 1):
            pts = [(x + side * (.02 + .03 * u + .012 * np.sin(u * 13)), Y0 - .002, z + R + (SLAB_Z - z - R) * u)
                   for u in np.linspace(0, 1, 12)]
            c = st.tube('Cover crack', pts, .0035, dark)
            for f, v in [(POP - 22, 0.), (POP - 4, 1.)]:
                c.data.bevel_factor_end = v
                c.data.keyframe_insert('bevel_factor_end', frame=f)
            visible(c, POP - 22)
        pit = st.oval('Spall pit', (x, -.3, SLAB_Z + .001), (.075, 1.3, .004), dark, 2)
        visible(pit, POP + 2)
    chunks = Flight()
    for x in BARS:
        for k in range(26):
            t = POP + rng.uniform(-1, 6)
            y = rng.uniform(-1.58, .9)
            r = rng.uniform(.01, .028)
            a = (x + rng.uniform(-.06, .06), y, SLAB_Z - .01)
            b = (x + rng.uniform(-.35, .35), y + rng.uniform(-.2, .2), SLAB_Z + r)
            chunks.add(a, b, t, t + rng.uniform(10, 18), (r * 1.4, r, r * .8), arch=rng.uniform(.12, .3),
                       spin=(rng.random() * 4, rng.random() * 4, rng.random() * 4))
    chunks.build(st, 'Spalled cover', cmat, 2, False, True)
    # Continue from the bars shot's end framing, then ease back and up for the surface breaking.
    cam = close(st, '01 • Years go by', 1, 229, x=-1.65, start=.45, push=-.25, rise=.32)
    shake(cam, POP, POP + 16, .02, 1.2)
