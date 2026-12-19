"""Real fix: keep it wet while it cures. A sprinkler runs through a week-long time-lapse."""
import _v3  # noqa: F401
from random import Random

import numpy as np

from duck import make_duck
from engine.animation import cut, visible
from engine.grains import Flight
from engine.studio import orient, place
from _slab import SLAB_Z, concrete, site
from _walls_kit import arrow_mat

WEEK = (18, 170)


def build(st, shot):
    site(st, (WEEK[0], WEEK[1], 44, 10, 1.2, 201))
    slab, cmat = concrete(st, lambda f, X, Y: np.full_like(X, SLAB_Z), [1, 201], wet=(1, .58))
    t, p = cmat.node_tree, cmat.node_tree.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = .22           # wet sheen
    metal = st.mat('Sprinkler', 'B8C2C8', .3, .85)
    head = st.cyl('Sprinkler', (-1.45, -.3, SLAB_Z), (-1.45, -.3, SLAB_Z + .09), .022, metal, 16, .002)
    blue = st.mat('Spray water', 'BFEFFF', .1, emission='7FDDFF', power=.6)
    rng = Random(5)
    drops = Flight()
    for k in range(3400):
        f = rng.uniform(WEEK[0] - 6, 196)
        a = rng.uniform(0, 6.28) + f * .05
        r = rng.uniform(.4, 1.25)
        end = (-1.45 + r * np.cos(a), -.3 + r * np.sin(a) * .9, SLAB_Z + .004)
        s = rng.uniform(.004, .008)
        drops.add((-1.45, -.3, SLAB_Z + .1), end, f, f + rng.uniform(7, 11), (s, s, s * 1.6), arch=.18 + r * .12)
    drops.build(st, 'Sprinkler • spray', blue, 1, True, False)
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (-.62, -1.0, SLAB_Z + .03))])
    orient(duck, [(f, (0, 0, 30 + 25 * np.sin(f * .07))) for f in range(1, 202, 10)])
    cut(st, '01 • Keep it wet', [(1, (-.85, -3.0, -.1), (-1.4, -.2, -1.12), 27),
                                 (201, (-1.0, -3.35, .02), (-1.4, -.2, -1.1), 26)], 5.)
