"""Wrong fix 1: a plastic tarp. It drapes in, rocks tent and pierce it, then the wet bank slumps in anyway."""
import _v3  # noqa: F401  (pool module paths)
from math import exp, radians, sin
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from duck import make_duck
from engine.animation import cut, visible
from engine.studio import grow, orient, place
from landscape import icosphere
from stage import yard
from water import FRONT
from _earth import spoil, stakes
from _walls_kit import BACK_SOIL, HOLE, bed_z, ground, shake, smooth
import mud_collapse

SLUMP = 45            # V1 bank collapse keys shifted by this many frames
TEAR = 80             # rocks pierce the tarp ("Rocks poke through")
ROCKS = [(-1.45, -1.0), (-.98, -.25), (-1.8, -.45), (-2.3, .4), (-.7, -1.2)]


def resampled(n):
    pts = np.array([(-3.363, -.013), *HOLE[1:-1], (3.363, -.013)])
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    s = np.linspace(0, seg[-1], n)
    return np.interp(s, seg, pts[:, 0]), np.interp(s, seg, pts[:, 1]), s / seg[-1]


def tarp(st):
    st.group('05  TARP')
    blue = st.mat('Poly tarp', '2F6FD0', .58, coat=.08, texture='fence', size=.25, amount=.12, normal=.12)
    n, m = 150, 46
    px, pz, u = resampled(n)
    # Inward normals of the excavation profile.
    tx, tz = np.gradient(px), np.gradient(pz)
    ln = np.hypot(tx, tz)
    nx, nz = -tz / ln, tx / ln
    nx, nz = np.where(nz < 0, -nx, nx), np.where(nz < 0, -nz, nz)
    Y = np.linspace(FRONT + .012, BACK_SOIL - .03, m)
    U, YY = np.meshgrid(u, Y)
    PX, PZ = np.meshgrid(px, Y)[0], np.meshgrid(pz, Y)[0]
    NX, NZ = np.meshgrid(nx, Y)[0], np.meshgrid(nz, Y)[0]
    flat_x = -3.9 + 7.8 * U
    tents = [(x, y, bed_z(HOLE, x)) for x, y in ROCKS]

    def shape(f):
        # Drape: centre first, edges last, from a sagging flat sheet above the hole.
        k = np.clip((f - 12 - 14 * np.abs(U - .5)) / 26, 0, 1)
        k = k * k * (3 - 2 * k)
        lift = .012 + .02 * (1 - smooth((f - 40) / 20))
        tent = np.zeros_like(PX)
        for x, y, z in tents:
            g = np.exp(-((PX - x) ** 2 + (YY - y) ** 2) / .022)
            torn = smooth((f - TEAR) / 4)
            tent += g * .085 * smooth((f - 52) / 22) * (1 - torn) + g * .014 * torn
        # Fold creases: a few long diagonal ridges that make it read as a plastic sheet, not water.
        crease = .011 * np.sin(PX * 5.3 + YY * 2.1) ** 8 + .008 * np.sin(PX * 2.2 - YY * 4.7 + 1.3) ** 10
        x1 = PX + NX * (lift + tent + crease)
        z1 = PZ + NZ * (lift + tent + crease)
        # The left bank slumps in under the sheet (same timing as the V1 bank).
        fall = np.clip((f - 69 - SLUMP - 3.6 * np.sin(YY * 4.)) / 21, 0, 1)
        fall = fall * fall * (3 - 2 * fall)
        wall = np.clip((-2.85 - PX) / .5, 0, 1) * (PZ > -1.47)
        t = np.clip(-PZ / 1.47, 0, 1)
        slope_x, slope_z = -3.30 + 1.62 * t, -.21 - 1.26 * t
        x1 = x1 + (slope_x + .03 - x1) * fall * wall
        z1 = z1 + (slope_z + .03 - z1) * fall * wall
        x0 = flat_x
        z0 = .32 - .2 * np.cos((U - .5) * np.pi) ** 2
        return np.stack([x0 + (x1 - x0) * k, YY, z0 + (z1 - z0) * k], axis=-1).reshape(-1, 3)

    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
             for j in range(m - 1) for i in range(n - 1)]
    frames = [1, *range(10, 60, 2), *range(60, 100, 2), *range(100, 160, 3), 175, 212]
    ob = mud_collapse.keyed_mesh(st, 'Tarp • liner', frames, shape, faces, [blue], None, [True] * len(faces))
    sol = ob.modifiers.new('Thickness', 'SOLIDIFY')
    sol.thickness = .006
    return ob


def rocks(st):
    st.group('05B  ROCKS')
    rng = Random(4)
    v, f = icosphere(1)
    grey = st.mat('Sharp rock', '8E8A84', .86)
    hole = st.mat('Torn edge', '0E1A2C', .8)
    for x, y in ROCKS:
        z = bed_z(HOLE, x)
        sc = Vector((rng.uniform(.06, .085), rng.uniform(.05, .075), .05))
        verts = [Vector((q.x * sc.x, q.y * sc.y, max(q.z, -.2) * sc.z * (1.6 if q.z > .6 else 1))) for q in v]
        rock = st.mesh('Rock tip', [tuple(p) for p in verts], f, [grey], position=(x, y, z + .012))
        rock.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        ring = st.ring('Tear', (x, y, z + .03), (0, 0, 1), .07, .012, hole, segs=24)
        grow(ring, [(TEAR - 1, .01), (TEAR + 3, 1.2), (TEAR + 7, 1.)])
        visible(ring, TEAR - 1)


def weights(st):
    """Bricks pin the tarp edge on the lawn once it has settled."""
    brick = st.mat('Brick', 'A4553A', .82, texture='clay', size=.5, amount=.3, normal=.2)
    hem = st.mat('Tarp hem', 'D9DEE3', .4, .6)
    for x, y in [(3.62, -.9), (3.66, .7), (-3.66, -1.05), (-3.6, .6), (-.2, 2.12), (1.6, 2.1)]:
        b = st.box('Brick', (x, y, .045), (.22, .1, .07), brick, .01)
        place(b, [(44, (x, y, .9)), (50, (x, y, .045))])
        visible(b, 44)
    for y in np.linspace(FRONT + .1, BACK_SOIL - .1, 9):
        for x in (-3.52, 3.52):
            g = st.ring('Grommet', (x, y, .02), (0, 0, 1), .018, .005, hem, segs=16)
            visible(g, 40)


def build(st, shot):
    yard(st)
    ground(st)
    spoil(st, False)
    stakes(st)
    mud = st.mat('Heavy mud', '674028', .27, texture='clay', size=.63, amount=.53, normal=.3)
    before = set(bpy.data.objects)
    mats = set(bpy.data.materials)
    mud_collapse.bank(st, mud)
    mud_collapse.slides(st, mud)
    import _v3 as v
    v.shift_keys(SLUMP, [o for o in bpy.data.objects if o not in before],
                 [m for m in bpy.data.materials if m not in mats])
    tarp(st)
    rocks(st)
    weights(st)
    st.group('09  DUCK')
    duck = make_duck(collection=st.collection)
    floor = bed_z(HOLE, -1.2)
    place(duck, [(46, (-1.2, -.72, floor + .7)), (53, (-1.2, -.72, floor + .03)), (TEAR, (-1.2, -.72, floor + .03)),
                 (TEAR + 4, (-1.22, -.72, floor + .16)), (TEAR + 9, (-1.25, -.72, floor + .03)), (212, (-1.25, -.72, floor + .03))])
    visible(duck, 46, children=True)
    orient(duck, [(1, (0, 0, -20)), (TEAR + 2, (0, 0, -20)), (TEAR + 6, (8, -10, 25)), (TEAR + 14, (0, 0, 30)),
                  (118, (0, 0, 30)), (126, (0, 0, 75)), (150, (-6, 4, 80)), (212, (0, 0, 70))])
    cut(st, '01 • Drape', [(1, (-.5, -6.6, 1.35), (-.55, .1, -.75), 25),
                          (62, (-.7, -6.1, 1.0), (-.75, .1, -.85), 26)], 6.)
    cut(st, '02 • Pierced', [(63, (-1.0, -3.15, -.6), (-1.25, -.45, -1.38), 34),
                            (104, (-1.1, -2.9, -.66), (-1.3, -.45, -1.38), 35)], 4.5)
    wide = cut(st, '03 • Slump', [(105, (-1.55, -4.7, .55), (-2.35, -.2, -.75), 30),
                                 (212, (-1.35, -4.4, .45), (-2.1, -.2, -.85), 31)], 5.)
    shake(wide, 118, 140, .035, 1.)
