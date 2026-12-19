"""The save: the open relief valve lets groundwater in, the empty shell fills to the
water table, and that weight holds the shell down while the storm keeps going.

Beats (local frames, work/v3/edit.json):
    10   "Groundwater flows in"   the valve gushes up through the deep floor
    42   "instead of lifting it"  blue uplift arrows push on the shell's underside
    91   "That weight"            red water-weight arrows press down, growing with the level
    117  "holds the shell"        balanced: the shell never moves; the duck floats up
"""
import _v3  # noqa: F401
from math import sin, cos, pi, radians
from random import Random

import bpy
from mathutils import Vector

from basin import floor_z
from engine.animation import cut, visible
from engine.grains import Flight
from engine.studio import orient
from water import FRONT
from _storm_kit import (DUCK_FLOOR, yard, storm_sky, lightning, rain_sheets, soak, pool_water,
                        storm_fill, duck, set_linear, water_rings, fcurves_of)
from _boss_kit import (pchip, puddles_from, soaked_yard, arrow_mats, arrow, outer_bottom)

LOOK = 'reference'
TIME = 'storm'

LAST = 232
FLOW = 12              # "Groundwater flows in"
UPLIFT = 44            # "instead of lifting it"
WEIGHT = 93            # "That weight"
TABLE_Z = -.5
TABLE = [(1, TABLE_Z), (LAST, TABLE_Z)]
WET = [(1, -2.2), (LAST, -2.2)]
VALVE = Vector((1.958, -1.637, -2.097))
MOUTH = Vector((1.958, FRONT + .06, floor_z(1.958) + .01))
LEVEL = [(1, -2.32), (FLOW, -2.32), (FLOW + 10, -2.1), (40, -1.92), (70, -1.55), (100, -1.16),
         (130, -.86), (160, -.68), (190, -.585), (LAST, -.55)]


def level(f):
    return pchip(LEVEL, f)


def shoreline(f):
    """Left edge of the water: floor_z(x) = level."""
    z = level(f)
    if z >= -1.1:
        return -3.
    return 2*(-1.1-z)-.2


# ---------------------------------------------------------------- inflow

def inflow(st):
    """Groundwater boiling up through the open valve: a fountain while the deep end
    is dry, then a rising plume of bright streaks to the surface."""
    st.group('13  GROUNDWATER')
    jet = st.mat('Valve inflow', 'C4F3FF', .15, emission='4FCBFF', power=2.2)
    rng = Random(42)
    drops = Flight()
    for i in range(900):
        t0 = rng.uniform(FLOW, LAST-6)
        z = level(t0)
        r = rng.uniform(.007, .016)
        p = MOUTH + Vector((rng.uniform(-.03, .03), rng.uniform(0, .05), 0))
        if z < MOUTH.z + .08:
            # Dry floor: spurt up and splash down around the valve.
            d = Vector((rng.uniform(-.35, .35), rng.uniform(0, .3), 0))
            drops.add(p, p+d, t0, t0+rng.uniform(9, 14), (r, r, r*1.5), arch=rng.uniform(.25, .5))
        else:
            # Submerged: streaks rise and fan out toward the surface.
            top = z - .03
            fan = min(.9, .25+(top-MOUTH.z)*.45)
            q = Vector((MOUTH.x+rng.uniform(-fan, fan), MOUTH.y+rng.uniform(0, .35), top))
            drops.add(p, q, t0, t0+rng.uniform(12, 20), (r*.8, r*.8, r*2.2), arch=0.)
    drops.build(st, 'Valve • inflow', jet, 1, True)
    # Gravel water drawn into the inlet below the valve: a pulsing blue arrow.
    blue, red, keyline = arrow_mats(st)
    st.group('14  GRAPHICS')
    a = arrow(st, 'Inflow arrow', .42, .26, blue, keyline)
    a.location = (VALVE.x, FRONT-.13, VALVE.z-.2)
    for f in range(FLOW-2, LAST+1, 2):
        s = 0. if f < FLOW-1 else min(1., (f-FLOW+1)/5)*(1+.12*sin(f*.55))
        a.scale = (s, s, max(1e-4, s))
        a.keyframe_insert('scale', frame=f)
    visible(a, FLOW-1, 66, children=True)


# ---------------------------------------------------------------- forces

ARROWS = [(-1.9, .42), (.75, .48), (2.35, .54)]
K = .85


def forces(st):
    blue, red, keyline = arrow_mats(st)
    st.group('14  GRAPHICS')
    y = FRONT-.13
    for i, (x, w) in enumerate(ARROWS):
        # Uplift from the groundwater table: constant (the table holds at -0.5 m).
        tip = Vector((x, y, outer_bottom(x)-.01))
        up = arrow(st, 'Uplift %d' % (i+1), 1., w, blue, keyline)
        up.location = tip
        L = K*(TABLE_Z-tip.z)
        start = UPLIFT+4*i
        for f, s in [(start-1, 0.), (start+4, 1.12), (start+9, 1.)]:
            up.scale = (s, s, max(1e-4, s*L))
            up.keyframe_insert('scale', frame=f)
        visible(up, start-1, None, children=True)
        # Weight of the water inside, pressing down on the floor: grows with depth.
        fz = floor_z(x)
        down = arrow(st, 'Water weight %d' % (i+1), 1., w, red, keyline)
        down.location = (x, y, fz+.015)
        down.rotation_euler = (0, pi, 0)
        start = WEIGHT+4*i
        for f in range(start-1, LAST+1, 2):
            pop = pchip([(start-1, 0.), (start+4, 1.12), (start+9, 1.)], f) if f < start+10 else 1.
            beat = 1+.08*sin(pi*(f-117)/8) if 117 <= f < 125 else 1.
            length = max(.06, K*(level(f)-fz))
            down.scale = (pop*beat, pop, max(1e-4, pop*length))
            down.keyframe_insert('scale', frame=f)
        visible(down, start-1, None, children=True)


# ---------------------------------------------------------------- duck

def float_duck(st):
    st.group('09  DUCK')
    root = st.empty('Duck • drift')
    body = duck(st)
    body.parent = root
    x0, y0 = 2.46, -.69
    for f in [*range(1, LAST+1, 2), LAST]:
        z = level(f)
        afloat = z > DUCK_FLOOR
        drift = max(0., (f-70)/(LAST-70)) if afloat else 0.
        root.location = (x0-.9*drift, y0+.35*sin(drift*2.2), max(DUCK_FLOOR, z))
        root.keyframe_insert('location', frame=f)
    orient(root, [(1, (0, 0, -24)), (60, (0, 0, -24)), (120, (0, 0, 10)), (LAST, (0, 0, 32))])
    rock = [(f, (2.6*sin(.21*f), 3.4*cos(.15*f), 0)) for f in range(40, LAST+1, 4)]
    orient(body, [(1, (0, 0, 0)), (36, (0, 0, 0))] + rock)


# ---------------------------------------------------------------- cameras

def cameras(st):
    cut(st, '01 • Flows in', [
        (1, (2.62, -4.65, -1.38), (1.92, -1.3, -2.02), 30),
        (40, (2.55, -4.9, -1.25), (1.85, -1.3, -1.95), 29.5),
        (66, (2.45, -5.25, -1.1), (1.7, -1.2, -1.85), 29)], 4.4)
    cut(st, '02 • Held down', [
        (67, (.4, -10.6, 1.6), (.12, -.5, -1.42), 27),
        (150, (.32, -10.25, 1.5), (.1, -.5, -1.38), 27.2),
        (LAST, (.28, -10.0, 1.45), (.1, -.5, -1.35), 27.4)], 5.0)


# ---------------------------------------------------------------- build

def build(st, shot):
    set_ = yard(st)
    hrv = bpy.data.objects.get('HRV')
    if hrv is not None:
        hrv['open_fraction'] = 1.0
        hrv.update_tag()
    storm_fill(st, .7)
    storm_sky(st, LAST)
    lightning(st, [(150, 5.)])
    frames = sorted({1, *range(FLOW, LAST+1, 2), LAST})
    levels = [(f, level(f)) for f in frames]
    body, _ = pool_water(st, levels, LAST)
    set_linear(body)
    floor = [(f, max(z, -2.1)) for f, z in levels]
    rain_sheets(st, LAST, [(1, 1.), (LAST, 1.)], near=-4.6, pool_level_keys=floor)
    puddles_from(st, 50, 174)
    soaked_yard(st)
    soak(st, TABLE, WET)

    def region(f):
        x = shoreline(f)
        return ('box', max(-2.8, x+.1), 2.8, -1.45, 1.4) if x < 2.6 else None
    water_rings(st, body, FLOW+20, LAST, region, count=60)
    inflow(st)
    forces(st)
    float_duck(st)
    cameras(st)
