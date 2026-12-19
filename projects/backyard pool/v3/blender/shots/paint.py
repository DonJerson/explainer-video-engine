"""Wrong fix: paint the bare shell. Water gets behind the film, it blisters and peels off in sheets."""
import _v3  # noqa: F401
from random import Random

import bpy

from basin import offset, substrate
from duck import make_duck
from engine.animation import cut, visible
from engine.studio import grow, orient, place
from stage import structural, yard
from water import FRONT, SURFACE
from _earth import fill
from _walls_kit import smooth

ROLL = (6, 40)        # "Paint it?"
FILL = 44
CREEP = (56, 84)      # "Water sneaks behind it"
PEEL = (96, 132)      # "and it peels right off"
FACE = 3.042          # inner face of the right wall (structural shell)
SKIN = FRONT - .007


def build(st, shot):
    yard(st)
    substrate(st)
    structural(st)
    paint = st.mat('Pool paint', 'F1F5F7', .3, coat=.4)
    film = st.mat('Water behind film', '7FE3FF', .2, emission='35C8FF', power=.8)
    # Paint over the whole interior (the wide view), rolled on in stripes up the right wall.
    body = st.prism('Paint • interior', offset(.031)[1:-1] + offset(.042)[1:-1][::-1], SKIN, 1.62, paint)
    visible(body, ROLL[1] - 2)
    rng = Random(8)
    for k in range(6):
        y0 = -1.0 + k * .45
        stripe = st.box('Roller stripe', (FACE - .006, y0, -1.0), (.012, .42, 1.9), paint, .002)
        t = ROLL[0] + k * 5
        grow(stripe, [(t, .001), (t + 7, 1.)])
        stripe.scale = (1, 1, .001)
        stripe.keyframe_insert('scale', frame=t)
        stripe.scale = (1, 1, 1)
        stripe.keyframe_insert('scale', frame=t + 7)
        visible(stripe, t, ROLL[1] + 4)
    roller = st.cyl('Paint roller', (2.95, -.4, -1.0), (2.95, .0, -1.0), .045, paint, 18, .004)
    handle = st.cyl('Roller handle', (2.95, -.2, -1.0), (2.4, -.2, -1.5), .012, st.mat('Handle', 'F2B33D', .5), 10)
    for o in (roller, handle):
        base = o.location.copy()
        place(o, [(ROLL[0] + k * 5 + j * 3, (base.x, base.y + (k * .45 - 1.0) + .2, base.z + (.8 if j % 2 else -.7)))
                  for k in range(6) for j in range(2)])
        visible(o, None, ROLL[1] + 2)
    water = fill(st, offset(.031), [1, FILL, 205], lambda f: SURFACE - 2.2 * (1 - smooth((f - FILL + 3) / 3)), y1=1.6)
    visible(water, FILL - 3)
    # At the section: water creeps behind the film, blisters bulge, then sheets peel and float up.
    for i in range(7):
        z = -.35 - i * .24
        t = CREEP[0] + i * 3
        seep = st.box('Seep', (FACE - .002, SKIN - .002, z), (.004, .006, .2), film, .001)
        grow(seep, [(t - 1, .01), (t + 10, 1.)])
        visible(seep, t - 1, PEEL[0] + i * 4)
        blister = st.oval('Blister', (FACE - .012, SKIN - .003, z), (.03, .007, .09), paint, 2)
        grow(blister, [(t + 8, .2), (t + 26, 1.)])
        visible(blister, t + 8, PEEL[0] + i * 4)
        flap = st.box('Peeled sheet', (FACE - .009, SKIN + .15, z), (.007, .32, .22), paint, .002)
        f0 = PEEL[0] + i * 4
        place(flap, [(f0, (FACE - .009, SKIN + .15, z)), (f0 + 12, (FACE - .12, SKIN + .15, z + .05)),
                     (205, (FACE - .55 - rng.uniform(0, .5), SKIN + .3, min(SURFACE - .02, z + 1.6)))])
        orient(flap, [(f0, (0, 0, 0)), (f0 + 12, (0, rng.uniform(25, 45), 10)), (205, (rng.uniform(-30, 30), 80, 40))])
        visible(flap, f0)
    st.light('Paint • section bounce', 'AREA', 'D8EDFB', 14., (2.706, -2.584, -.279), (3.101, -1.622, -1.19), .826)
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (2.2, -.8, -1.95)), (FILL - 2, (2.2, -.8, -1.95)), (FILL + 4, (2.3, -.8, SURFACE))])
    orient(duck, [(1, (0, 0, -50)), (40, (0, 0, -60))])
    cut(st, '01 • Paint it', [(1, (1.45, -1.35, -.6), (3.04, -.25, -1.05), 26),
                              (FILL - 1, (1.55, -1.25, -.62), (3.04, -.2, -1.05), 27)], 5.)
    cut(st, '02 • Behind the film', [(FILL, (2.98, -2.75, -.8), (3.06, -1.61, -.95), 36),
                                     (205, (2.92, -3.0, -.72), (3.0, -1.61, -.85), 33)], 5.)
