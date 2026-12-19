"""E10 storm_drain: the storm rolls in, the yard soaks, the water table climbs,
and the pool is pumped out through its main drains for repairs.

Beats (local frames, from episode.json):
    1    thunder_rain_flip  lightning + rain on the clean, full pool (E09's end frame)
    46   "rain"             downpour at full density
    57   "soaks"            lawn darkens, infiltration drops + blue arrows sink into the soil
    70   "yard"             blue water table rises into view and climbs (up arrows on its line)
    93   "drain"            main drain opens: vortex, flow pulses to the pad, level falls
    111  "repairs"          level well down; the shallow floor emerges wet and dries back
    144-157                 the last puddle runs off the deep floor into the grate
    175                     held wide: empty shell inside a high water table (E11 starts here)
"""
from math import sin, cos, radians, pi

import bpy
from mathutils import Vector

from engine.animation import cut, visible
from engine.studio import grow, orient, place, param
from water import SURFACE, FRONT, wake
from basin import floor_z
from _storm_kit import (DUCK_SPOT, DUCK_FLOOR, smooth, ramp_keys, yard, storm_sky,
                        lightning, puddles, wet_lawn, soak, pool_water, vortex_foam, duck,
                        arrow_mesh, arrow_mat, pop_in, fcurves_of)
from _storm_kit import (drain_pulses, set_linear, storm_fill, rain_sheets, floor_splashes,
                        lightning_bolt, infiltration, drain_extent, wet_film, water_rings)

LOOK = 'reference'
TIME = 'storm'

LAST = 175
DRAIN = 93                 # "drain"
GROUND = 144               # water down to a 1.5 cm puddle on the deep floor
GONE = 157                 # the last puddle has run into the grate
DRAIN_AT = (2.30, -.33)    # main drain in the deep end
PUDDLE_Z = -2.1 + .015

# E09 (return_jets) ends on this frame: camera and duck. Read from its module so
# the cut follows any retune there; the constants are its values on 2026-12-18.
try:
    import return_jets as _e09
    from _care_kit import duck_spot as _duck_spot, E09_START as _E09_START
    E09_CAM = _e09.END
    E09_DUCK = tuple(_duck_spot(_E09_START + _e09.LAST))[:2]
except Exception:                                         # E09 missing or broken
    E09_CAM = ((.9, -12.3, 4.4), (.9, -.45, -.35), 24)
    E09_DUCK = (-.051, .075)

# Groundwater table (world z of its top): below frame until the rain has
# fallen, then it climbs into view. Wetting front sinks from the lawn.
TABLE = [(1, -10.5), (46, -10.2), (57, -8.4), (70, -5.4), (85, -3.0), (100, -2.3), (125, -1.4),
         (150, -1.0), (LAST, -.9)]
WET = [(1, .2), (46, .1), (60, -.35), (80, -.95), (110, -1.5), (LAST, -1.75)]
VORTEX = [(1, 0.), (DRAIN-1, 0.), (DRAIN+5, -.07), (DRAIN+16, -.17), (132, -.17), (141, -.04),
          (GROUND+2, -.012), (GONE-2, -.008), (GONE+1, 0.)]
PUDDLE_R = [(1, 6.), (GROUND-4, 6.), (GROUND, 2.15), (149, 1.25), (153, .6), (GONE, .02)]

# Water level: a pump draws at a steady rate; it slows across the big shallow
# floor, runs faster once only the slope and deep end hold water, then leaves
# a thin puddle that runs off to the grate (PUDDLE_R).
LEVEL = [(DRAIN, SURFACE), (DRAIN+4, -.20), (113, -.92), (119, -1.06), (123, -1.11),
         (127, -1.21), (140, -1.97), (GROUND, PUDDLE_Z), (LAST, PUDDLE_Z)]


def pchip(keys, f):
    """Monotone cubic through (frame, value) keys: no overshoot, no hovering."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    if f <= xs[0]:
        return ys[0]
    if f >= xs[-1]:
        return ys[-1]
    n = len(xs)
    h = [xs[i+1]-xs[i] for i in range(n-1)]
    d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [d[0]] + [0.]*(n-2) + [d[-1]]
    for i in range(1, n-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    i = max(j for j in range(n-1) if xs[j] <= f)
    t = (f-xs[i])/h[i]
    h00, h10, h01, h11 = 2*t**3-3*t*t+1, t**3-2*t*t+t, -2*t**3+3*t*t, t**3-t*t
    return h00*ys[i] + h10*h[i]*m[i] + h01*ys[i+1] + h11*h[i]*m[i+1]


def level(f):
    return SURFACE if f <= DRAIN else pchip(LEVEL, f)


def shoreline(f):
    """x of the receding waterline on the shallow floor / slope."""
    z = level(f)
    if z > -1.1:
        return -2.9
    return -.2 + 2*(-1.1-z)


def duck_path(f):
    """E09's last spot, swept toward the drain, grounded beside it."""
    u = smooth((f-DRAIN+4)/44)
    x0, y0 = E09_DUCK
    x = x0 + .05*sin(f*.041)*(1-u) + (DUCK_SPOT[0]-x0)*u
    y = y0 + .04*sin(f*.033)*(1-u) + (DUCK_SPOT[1]-y0)*u
    z = max(level(f), DUCK_FLOOR, floor_z(x)+.048)
    return Vector((x, y, z))


def soak_arrows(st):
    """Rain soaks INTO the ground (down arrows from the lawn), then the table
    rises (up arrows riding its bright top line)."""
    st.group('14  ARROWS')
    blue = arrow_mat(st, 'blue')
    y = FRONT-.16
    for i, (x, f) in enumerate([(-4.15, 57), (4.2, 59), (-5.6, 61), (5.65, 63)]):
        a = arrow_mesh(st, 'Arrow • rain soaks in', .95, .36, .12, blue)
        a.rotation_euler = (0, pi, 0)
        keys = [(f, (x, y, .42)), (f+22, (x, y, -.25))]
        place(a, keys)
        for fc in fcurves_of(a.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
        pop_in(a, f, 1., out=f+19)
    for x, f in [(-1.7, 70), (1.05, 72), (3.85, 74), (-4.6, 76)]:
        a = arrow_mesh(st, 'Arrow • water table rises', .8, .34, .12, blue)
        keys = [(fr, (x, y, ramp_keys(TABLE, fr)-.62)) for fr in range(f-2, 100, 3)]
        place(a, keys)
        pop_in(a, f, 1., out=92)


def build(st, shot):
    set_ = yard(st)
    fill = storm_fill(st, .7)
    storm_sky(st, LAST)
    lightning(st, [(1, 16.), (63, 9.), (118, 6.)])
    lightning_bolt(st, 1, (-1.9, 16.5, 9.2), 1.2, seed=3, width=.13, branches=2, halo=3.4)
    puddles(st, 46)
    wet_lawn(st, 40, 86)
    soak(st, TABLE, WET)
    infiltration(st, 50, 92, TABLE, WET, count=90)
    soak_arrows(st)

    # Cam 2 has no sky: dim the key and sky fill while it frames the yard, back
    # to the E11 storm level as it pulls out to the wide.
    sun = bpy.data.objects.get('Sun')
    for ob, e0 in [(sun, sun.data.energy if sun else 0), (fill, fill.data.energy)]:
        if ob is None:
            continue
        for f, k in [(1, 1.), (85, 1.), (86, .66), (140, .66), (165, 1.)]:
            ob.data.energy = e0*k
            ob.data.keyframe_insert('energy', frame=f)
        for fc in fcurves_of(ob.data.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if kp.co[0] in (85,) else 'BEZIER'

    frames = sorted({1, *range(DRAIN, GROUND+8), LAST})
    levels = [(f, level(f)) for f in frames]
    body, vortex = pool_water(st, levels, LAST, VORTEX, DRAIN_AT)
    set_linear(body)
    extent = drain_extent(st, body, DRAIN_AT, PUDDLE_R)
    floor = [(f, max(z, -2.1)) for f, z in levels]
    rain_sheets(st, LAST, [(1, .7), (30, .8), (46, 1.)], near=-4.6, pool_level_keys=floor)
    chop = body.modifiers['Chop']
    for f, k in [(1, .028), (106, .028), (115, .005), (121, .0025), (126, .004), (138, .004),
                 (GROUND, .0015)]:
        chop.strength = k
        chop.keyframe_insert('strength', frame=f)
    vortex_foam(st, body, VORTEX, DRAIN_AT)
    spin = [o for o in body.children if o.name.startswith('Foam spin')][0]
    for f in range(DRAIN-2, GONE+3, 4):
        spin.rotation_euler.z = -(f-DRAIN)*.21
        spin.keyframe_insert('rotation_euler', index=2, frame=f)
    set_linear(spin)
    # The funnel widens as the drain draws, then shrinks with the last puddle.
    for f, r in [(DRAIN-1, .25), (DRAIN, .3), (DRAIN+7, 1.), (150, 1.), (153, .85), (155, .45), (GONE, .08)]:
        for i in (0, 1):
            spin.scale[i] = r
            spin.keyframe_insert('scale', index=i, frame=f)
    visible(spin, DRAIN, GONE, children=True)
    visible(body, None, GONE+1, children=True)

    # Rain rings only where water still stands.
    def wet_region(f):
        if f < 123:
            return ('box', -2.8, 2.8, -1.45, 1.4)
        if f < GROUND-2:
            return ('box', min(2.7, shoreline(f)+.12), 2.8, -1.45, 1.4)
        r = ramp_keys(PUDDLE_R, f)*.8
        return ('disc', DRAIN_AT[0], DRAIN_AT[1], r) if r > .12 else None
    water_rings(st, body, 1, GONE-2, wet_region, count=80)

    # The floor left behind is wet and glossy and dries back behind the water.
    wet_film(st, [(f, level(f)) for f in range(DRAIN, GROUND+3)] + [(LAST, PUDDLE_Z)],
             dry_keys=[(1, -3.3), (124, -3.3), (134, -1.4), (146, .6), (158, 1.6), (LAST, 1.75)],
             radius_keys=[(1, 3.), (GROUND, 3.), (149, 1.7), (GONE, .55), (168, .32), (LAST, .3)],
             fade_keys=[(1, 1.), (150, 1.), (LAST, .62)], at=DRAIN_AT)
    drain_pulses(st, set_['routes'], DRAIN+1, GONE-5, every=6, speed=7., stop=GONE+3)
    floor_splashes(st, 127, LAST+10, count=26, seed=21, x_range=(-2.85, -.35))
    floor_splashes(st, 143, LAST+10, count=18, seed=22, x_range=(-.15, 1.7))
    floor_splashes(st, GONE-1, LAST+10, count=12, seed=23, x_range=(1.85, 2.85))

    # Duck: E09's happy float, swept to the drain, set down on the deep floor.
    root = st.empty('Duck • drift')
    body_duck = duck(st)
    body_duck.parent = root
    keys = [*range(1, LAST+1, 3), LAST]
    for f in keys:
        root.location = duck_path(f)
        root.keyframe_insert('location', frame=f)
    grounded = next(f for f in range(DRAIN, LAST) if level(f) < duck_path(f).z - .001)
    wake(st, root)
    for ob in root.children:
        if ob.name.startswith('Wake'):
            visible(ob, None, grounded-1)
    orient(root, [(1, (0, 0, 0)), (60, (0, 0, 14)), (DRAIN, (0, 0, 20)), (grounded, (0, 0, -22)), (LAST, (0, 0, -24))])
    rock = []
    for f in keys:
        a = 1. if f < grounded else max(0., 1-(f-grounded)/6)
        rock.append((f, (a*(3.4*sin(.19*f)+2*sin(.07*f)), a*4.2*cos(.13*f), 0)))
    orient(body_duck, rock)

    (e0, t0, lens0) = E09_CAM
    cut(st, '01 • Storm rolls in', [
        (1, e0, t0, lens0),
        (22, e0, t0, lens0),
        (56, (.15, -11.9, 2.75), (.45, -.5, -1.15), 24.6),
        (85, (-.15, -11.7, 2.05), (.4, -.55, -1.55), 25.)], 5.2)
    cut(st, '02 • Drain it', [
        (86, (4.2, -7.1, 3.1), (1.9, -.45, -1.3), 30),
        (112, (3.9, -7.6, 3.0), (1.65, -.45, -1.37), 29.5),
        (158, (1.1, -10.5, 2.3), (.58, -.5, -1.22), 27),
        (LAST, (1.05, -10.7, 2.28), (.55, -.5, -1.24), 27)], 5.0)
