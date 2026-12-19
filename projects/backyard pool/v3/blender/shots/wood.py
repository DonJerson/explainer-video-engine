"""Wrong fix 2: wooden walls. They go in clean, rot over a time-lapse, bow, and the wet bank takes them down."""
import _v3  # noqa: F401
from math import radians, sin
from random import Random

import bpy

from duck import make_duck
from engine.animation import cut, visible
from engine.studio import blend, grow, link, node, orient, param, place, tree_of
from stage import yard
from water import FRONT
from _earth import spoil, stakes
from _walls_kit import BACK_SOIL, ground, pop, shake, timelapse_sky
import mud_collapse

SLUMP = 65                 # V1 bank collapse keys shifted: wall fails around frame 134-156
ROT = (72, 132)            # time-lapse window: fresh cedar -> grey, mouldy, soft
ROWS = 7


def rot_material(st, name, color):
    m = st.mat(name, color, .7, texture='fence', size=.9, amount=.42, normal=.3)
    t, p = tree_of(m)
    src = p.inputs['Base Color'].links[0].from_socket
    v = node(t, 'ShaderNodeValue', -700, 700)
    v.label = 'Rot'
    param(v.outputs[0], [(ROT[0], 0.), (ROT[1], .78)])
    link(t, blend(t, src, '4A4C3C', v.outputs[0], -250, 600), p, 'Base Color')
    param(p.inputs['Roughness'], [(ROT[0], .7), (ROT[1], .95)])
    return m


def planks(st):
    st.group('05  TIMBER WALL')
    wood = [rot_material(st, 'Cedar plank ' + c, c) for c in ('C8915A', 'BE8550', 'D19B63')]
    mould = st.mat('Mould', '2F3A26', .95)
    rng = Random(12)
    depth = 1.47
    h = depth / ROWS
    ys = (FRONT + .02, BACK_SOIL - .04)
    for r in range(ROWS):
        z = -h * (r + .5)
        t_in = 14 + 3 * (ROWS - 1 - r)
        board = st.box('Plank', (0, 0, 0), (.045, ys[1] - ys[0], h * .94), wood[r % 3], .006)
        x0, y0 = -3.33, (ys[0] + ys[1]) / 2
        # Bow inward during the rot, then fold down the slumping bank (same timing as the soil).
        t = (-z) / depth
        slope = (-3.30 + 1.62 * t + .05, -.21 - 1.26 * t + .04)
        fail = 134 + r * 1.6 + rng.uniform(-2, 2)
        place(board, [(t_in - 6, (x0 - .5, y0, z + .9)), (t_in, (x0, y0, z)), (ROT[0], (x0, y0, z)),
                      (ROT[1], (x0 + .035 * sin(t * 3.1), y0, z)), (fail, (x0 + .05 * sin(t * 3.1), y0, z)),
                      (fail + 22, (slope[0], y0 + rng.uniform(-.05, .05), slope[1]))])
        orient(board, [(fail, (0, 0, 0)), (fail + 22, (0, -52 + rng.uniform(-8, 8), rng.uniform(-4, 4)))])
        visible(board, t_in - 6)
        for k in range(5):
            spot = st.oval('Mould bloom', (.026, rng.uniform(-1.4, 1.4), rng.uniform(-.3, .3) * h),
                           (.0015, rng.uniform(.05, .13), rng.uniform(.02, .05)), mould, 1, parent=board)
            start = rng.uniform(ROT[0] + 8, ROT[1] - 10)
            grow(spot, [(start, .01), (start + 18, 1.)])
    # Back wall boards stay (they are not loaded by the slump).
    for r in range(ROWS):
        z = -h * (r + .5)
        b = st.box('Back plank', (-2.25, BACK_SOIL - .05, z), (2.2, .04, h * .94), wood[(r + 1) % 3], .006)
        visible(b, 20 + 2 * r)
    for y in (-1.0, -.1, .8, 1.6):
        post = st.box('Stake', (-3.29, y, -.72), (.07, .07, 1.5), wood[1], .008)
        place(post, [(12, (-3.29, y, -.72 + 1.6)), (16, (-3.29, y, -.72)), (134, (-3.29, y, -.72)),
                     (158, (-2.7, y, -1.05))])
        orient(post, [(134, (0, 0, 0)), (158, (0, -58, 0))])


def build(st, shot):
    yard(st, (ROT[0], ROT[1], 30, 8, 1.2, 226))
    ground(st)
    spoil(st, False)
    stakes(st)
    mud = st.mat('Heavy mud', '674028', .27, texture='clay', size=.63, amount=.53, normal=.3)
    before, mats = set(bpy.data.objects), set(bpy.data.materials)
    mud_collapse.bank(st, mud)
    mud_collapse.slides(st, mud)
    _v3.shift_keys(SLUMP, [o for o in bpy.data.objects if o not in before],
                   [m for m in bpy.data.materials if m not in mats])
    planks(st)
    st.group('09  DUCK')
    duck = make_duck(collection=st.collection)
    place(duck, [(1, (-3.72, -.55, .03)), (134, (-3.72, -.55, .03)), (146, (-3.35, -.55, -.12)),
                 (160, (-2.85, -.55, -.62)), (172, (-2.62, -.55, -.78)), (226, (-2.6, -.55, -.78))])
    orient(duck, [(1, (0, 0, 15)), (40, (0, 0, 15)), (44, (12, 0, 15)), (50, (0, 0, 15)),
                  (134, (0, 0, 15)), (150, (0, -35, 40)), (165, (0, -60, 60)), (180, (-8, -20, 30)), (226, (0, -14, 25))])
    cut(st, '01 • Boards go in', [(1, (-2.25, -3.55, .15), (-3.05, -.3, -.72), 30),
                                  (66, (-2.1, -3.9, .3), (-3.0, -.3, -.7), 30)], 6.)
    wide = cut(st, '02 • One summer', [(67, (-1.6, -4.6, .5), (-2.75, -.25, -.7), 30),
                                      (226, (-1.45, -4.3, .4), (-2.6, -.25, -.78), 31)], 6.)
    shake(wide, 136, 160, .035, 1.)
