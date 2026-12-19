"""Wrong fix: let fresh concrete bake in the sun. The surface pales and a web of shrinkage cracks races across."""
import _v3  # noqa: F401
from random import Random

import bpy
import numpy as np

from duck import make_duck
from engine.animation import cut, visible
from engine.studio import orient, param, place
from _slab import GRAVEL_Z, SLAB_Z, concrete, site

HEAT = (14, 64)       # "Let it bake in the sun?"
CRACK = (70, 112)     # "It cracks like a cookie"


def web(st, rng, mat):
    """Branching hairline cracks on the slab top, grown outward from a few starts."""
    tubes = []
    for n in range(26):
        x, y = rng.uniform(-2.6, -.4), rng.uniform(-1.5, 1.1)
        a = rng.uniform(0, 6.28)
        for branch in range(rng.randint(2, 4)):
            pts, px, py, aa = [], x, y, a + branch * 2.1 + rng.uniform(-.4, .4)
            for k in range(rng.randint(8, 16)):
                pts.append((px, py, SLAB_Z + .0025))
                aa += rng.uniform(-.55, .55)
                px, py = px + .055 * np.cos(aa), py + .055 * np.sin(aa)
            t = st.tube('Shrinkage crack', pts, .0032, mat, resolution=1)
            t.cycles.use_motion_blur = False
            start = CRACK[0] + rng.uniform(0, 26)
            for f, v in [(start, 0.), (start + rng.uniform(8, 16), 1.)]:
                t.data.bevel_factor_end = v
                t.data.keyframe_insert('bevel_factor_end', frame=f)
            visible(t, int(start))
            tubes.append(t)
    return tubes


def build(st, shot):
    site(st)
    slab, cmat = concrete(st, lambda f, X, Y: np.full_like(X, SLAB_Z), [1, 215], wet=[(1, .62), (HEAT[1], .0)])
    sun = bpy.data.objects['Sun']
    for f, e in [(HEAT[0], sun.data.energy), (HEAT[1], sun.data.energy * 1.9)]:
        sun.data.energy = e
        sun.data.keyframe_insert('energy', frame=f)
    web(st, Random(21), st.mat('Crack shadow', '2A2622', .9))
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (-1.2, -.95, SLAB_Z + .03))])
    orient(duck, [(1, (0, 0, 30)), (CRACK[0], (0, 0, 30)), (CRACK[0] + 3, (-14, 0, 22)), (CRACK[0] + 8, (6, 0, 38)),
                  (CRACK[0] + 14, (-4, 0, 50)), (215, (0, 0, 55))])
    cut(st, '01 • Bake', [(1, (-1.05, -3.1, -.12), (-1.5, -.2, -1.12), 28),
                          (215, (-1.2, -2.55, -.32), (-1.55, -.2, -1.12), 32)], 5.)
