"""Wrong fix: steel laid straight on the dirt and poured over. Concrete never gets under the bars."""
import _v3  # noqa: F401
import numpy as np

from duck import make_duck
from engine.animation import visible
from engine.studio import grow, orient, place
from _slab import BARS, GRAVEL_Z, R, SLAB_Z, Y0, bar, close, concrete, site, steel, wide
from _walls_kit import arrow_mat, shake, smooth

POUR = (62, 104)
VOID = 142            # "But concrete can't get underneath"


def build(st, shot):
    site(st)
    mat = steel(st)
    for i, x in enumerate(BARS):
        z = GRAVEL_Z + .024 + R          # resting on the stone tops
        b = bar(st, x, z, mat)
        t = 8 + 4 * i
        o = b.location.copy()
        place(b, [(t, (o.x, o.y, o.z + .9)), (t + 7, (o.x, o.y, o.z - .004)), (t + 9, (o.x, o.y, o.z + .012)), (t + 11, tuple(o))])
        visible(b, t, children=True)
    def top(f, X, Y):
        k = np.clip((f - POUR[0] - (X + 2.7) * 6) / 30, 0, 1)
        k = k * k * (3 - 2 * k)
        return GRAVEL_Z + (SLAB_Z - GRAVEL_Z) * k + .01 * np.sin(X * 9 + f * .2) * k * (1 - k)
    slab, _ = concrete(st, top, [1, *range(POUR[0], POUR[1] + 20, 3), 245], wet=[(1, .6), (130, .6), (245, .3)])
    dark = st.mat('Void under bar', '17120E', .9)
    red = arrow_mat(st, 'red')
    for x in BARS:
        v = st.oval('Void', (x, Y0 - .0015, GRAVEL_Z + .022), (R * 1.3, .0012, .011), dark, 2)
        visible(v, POUR[0] + 20)
        ring = st.ring('Bare underside', (x, Y0 - .004, GRAVEL_Z + .024 + R * .4), (0, 1, 0), R * 1.9, .0045, red, segs=40)
        grow(ring, [(VOID - 1, .01), (VOID + 4, 1.25), (VOID + 8, 1.), (VOID + 20, 1.1), (VOID + 32, 1.)])
        visible(ring, VOID - 1)
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (-.45, -.9, GRAVEL_Z + .03)), (60, (-.45, -.9, GRAVEL_Z + .03))])
    orient(duck, [(1, (0, 0, 35)), (30, (0, 0, 55)), (60, (0, 0, 40))])
    visible(duck, None, 60, children=True)
    w = wide(st, '01 • Bars on the dirt', 1, 60)
    shake(w, 8, 40, .01, 2.)
    close(st, '02 • Pour', 61, 130, push=0.)
    close(st, '03 • Nothing underneath', 131, 245, x=-1.65, push=.45)
