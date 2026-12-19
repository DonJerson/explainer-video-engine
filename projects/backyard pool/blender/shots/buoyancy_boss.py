"""E11 buoyancy_boss: an empty shell is a giant boat, and the groundwater wins.

Beats (local frames, episode.json):
    1      E10's last frame: empty shell, water table at -0.9 m, rain, duck on the deep floor
    40-57  "giant boat": the hull outline of the shell section draws itself
    64     the shell's weight: one red arrow presses down on the floor
    80-140 "Rising groundwater": the table climbs; blue uplift arrows grow under the floor,
           longest under the deep end (pressure grows with depth below the table)
    121-147 silence: creaks. The shell shivers, the ground cracks along the side decks,
           the front-left coping cracks
    148    pool_popout_heave: the shell jumps up as one rigid body, the side decks tear up,
           pipes snap, groundwater and silt surge into the space it vacated
    204    ducky_launch_squeak: the deep end bucks and launches the duck
    238    the duck lands on the raised deep-end coping; held reaction wide in storm light
"""
from math import sin, cos, pi, tau, radians, sqrt
from random import Random

import bpy
from mathutils import Vector, Matrix, Euler

from engine.grains import Flight
from engine.animation import cut, visible
from engine.studio import grow, place, orient, param, tree_of
from basin import floor_z, offset
from water import FRONT
from duck import make_duck
from _storm_kit import (DUCK_SPOT, DUCK_FLOOR, smooth, lightning, rain_sheets, soak, seep_drops,
                        storm_fill, fcurves_of, linear_curves, PIPE_Y)
from _boss_kit import (yard, Pose, pchip, ride, storm_sky_from, rephase_rain, puddles_from,
                       soaked_yard, floor_rings, void_water, arrow_mats, arrow, crack, jagged, dashed,
                       outer_bottom, CENTER, WALL, HOLE, COLLAR, COLLAR_Z, PAVER)

LOOK = 'reference'
TIME = 'storm'

LAST = 285
HEAVE = 148
LAUNCH = 204
LAND = 238
CREAKS = [123, 129, 134, 139, 143, 146]

# Groundwater table (world z of its top) and the wetting front, continuing E10 (-0.9 / -1.75).
TABLE = [(1, -.9), (80, -.9), (92, -.84), (118, -.62), (140, -.44), (147, -.41), (LAST, -.33)]
WET = [(1, -1.75), (LAST, -2.2)]

# Rigid shell: lift of the left (shallow) and right (deep) ends, metres.
LEFT = [(1, 0.), (120, 0.), (147, .022), (148, .10), (150, .30), (152, .50), (154, .58), (157, .54),
        (161, .58), (172, .78), (188, .93), (203, .99), (205, 1.06), (208, 1.08), (214, 1.0),
        (222, 1.06), (232, 1.035), (246, 1.05), (LAST, 1.045)]
RIGHT = [(1, 0.), (120, 0.), (147, .03), (148, .11), (150, .31), (152, .52), (154, .61), (157, .57),
         (161, .62), (172, .88), (188, 1.10), (203, 1.17), (205, 1.42), (208, 1.48), (214, 1.32),
         (222, 1.40), (232, 1.36), (246, 1.375), (LAST, 1.37)]


def tremble(f):
    """Creaks during the silence: short shivers that grow toward the heave."""
    if not 120 < f < HEAVE:
        return 0., 0.
    a = 0.
    for c in CREAKS:
        if c <= f < c+5:
            a = max(a, .009*(1+(c-121)/26)*(1-(f-c)/5))
    return a*sin(f*2.9), -a*sin(f*2.9+1.)


def table(f):
    return pchip(TABLE, f)


def water_level(f):
    """Groundwater flooding the void under the lifted shell."""
    return pchip([(147, -2.45), (149, -2.28), (152, -1.85), (157, -1.25), (164, -.78), (172, -.52),
                  (185, -.43), (LAST, table(LAST))], f)


# ---------------------------------------------------------------- the boat idea

def hull_outline(st):
    st.group('14  GRAPHICS')
    m = st.mat('Hull line', 'F2FCFF', .3, emission='CFF3FF', power=2.4)
    y = FRONT-.05
    out = offset(.24)
    pts = [(x, y, z) for x, z in out] + [(out[0][0], y, out[0][1])]
    ob = crack(st, 'Hull outline', pts, .022, m, [(39, 0.), (57, 1.)])
    for f, r in [(1, .022), (70, .022), (77, 0.)]:
        ob.data.bevel_depth = r
        ob.data.keyframe_insert('bevel_depth', frame=f)
    visible(ob, 39, 77)
    # After the heave: where the shell used to sit, as a dashed ghost line.
    ghost = dashed(st, 'Rest position', pts[:-1], .085, .06, .011, st.mat('Rest line', 'F2FCFF', .4, emission='E0F7FF', power=1.1))
    for f, r in [(HEAVE+3, 0.), (HEAVE+7, .011), (196, .011), (202, 0.)]:
        ghost.data.bevel_depth = r
        ghost.data.keyframe_insert('bevel_depth', frame=f)
    visible(ghost, HEAVE+3, 202)
    return ob


# ---------------------------------------------------------------- forces

BLUE_X = [(-1.9, .42), (.75, .48), (2.35, .54)]
K = .85         # arrow length per metre of depth below the table


def forces(st, pose):
    blue, red, keyline = arrow_mats(st)
    st.group('14  GRAPHICS')
    y = FRONT-.13
    frames = list(range(60, 161))
    for i, (x, w) in enumerate(BLUE_X):
        tip = Vector((x, y, outer_bottom(x)-.01))
        ob = arrow(st, 'Uplift %d' % (i+1), 1., w, blue, keyline)
        start = 95+4*(2-i)
        ride(ob, pose, frames, tip)

        def length(f, tip=tip):
            return max(.05, K*(table(min(f, HEAVE)) - tip.z))
        for f in frames:
            pop = pchip([(start-1, 0.), (start+4, 1.12), (start+9, 1.)], f) if f < start+12 else 1.
            beat = 1.
            for b in (116, 126, *CREAKS):
                if b <= f < b+7:
                    beat = max(beat, 1+.10*sin(pi*(f-b)/7))
            out = pchip([(HEAVE+2, 1.), (HEAVE+5, 1.1), (HEAVE+10, 0.)], f) if f > HEAVE+2 else 1.
            s = pop*out
            ob.scale = (s*beat, s, max(1e-4, s*length(f)))
            ob.keyframe_insert('scale', frame=f)
        visible(ob, start-1, HEAVE+10, children=True)
    # The shell's weight: constant, pressing on the floor near mid-pool.
    x = .2
    tip = Vector((x, y, floor_z(x)+.015))
    ob = arrow(st, 'Shell weight', .85, .55, red, keyline)
    ride(ob, pose, frames, tip, rot=(0, pi, 0))
    for f in frames:
        pop = pchip([(63, 0.), (68, 1.12), (73, 1.)], f) if f < 76 else 1.
        out = pchip([(HEAVE+2, 1.), (HEAVE+10, 0.)], f) if f > HEAVE+2 else 1.
        s = pop*out
        ob.scale = (s, s, max(1e-4, s))
        ob.keyframe_insert('scale', frame=f)
    visible(ob, 63, HEAVE+10, children=True)


# ---------------------------------------------------------------- failure around the shell

def creak_keys(start, steps=6):
    keys = [(start-1, 0.)]
    for i, c in enumerate(CREAKS[:steps]):
        u = (i+1)/steps
        keys += [(c+max(0, start-CREAKS[0]), u*.92 if i < steps-1 else 1.)]
    return keys


def ground_cracks(st, pose):
    st.group('15  FAILURE')
    dark = st.mat('Soil crack', '1C120C', .8)
    rng = Random(611)
    y = FRONT-.006
    for s in (-1, 1):
        # On the section: along the collar's base, then up its outer edge to the lawn.
        pts = jagged((s*(HOLE+.01), y, COLLAR_Z), (s*COLLAR, y, COLLAR_Z), 7, .012, rng, (0, 0, 1))
        pts += jagged((s*COLLAR, y, COLLAR_Z), (s*COLLAR, y, -.03), 5, .01, rng, (1, 0, 0))[1:]
        crack(st, 'Section crack', pts, .0075, dark, creak_keys(123 if s < 0 else 126))
        # On the lawn, along the outer edge of the side deck.
        end = 1.95 if s < 0 else -1.6+4*PAVER
        pts = jagged((s*COLLAR, FRONT+.01, .002), (s*COLLAR, end, .002), 14, .014, rng, (1, 0, 0))
        if s > 0:
            pts += [(COLLAR-.2, end+.01, .045), (HOLE+.01, end, .045)]
        crack(st, 'Lawn crack', pts, .0085, dark, creak_keys(125 if s < 0 else 128))
    # Coping: the front-left stone splits during the silence; the front-right rim hairline.
    for x0, x1, yy, start in [(-2.95, -3.35, -1.37, 137), (2.95, 3.35, -1.17, 140)]:
        pts = jagged((x0, yy, .101), (x1, yy, .101), 6, .02, rng, (0, 1, 0))
        ob = crack(st, 'Coping crack', pts, .005, dark, [(start-1, 0.), (start+1, .5), (start+7, 1.)])
        ride(ob, pose, range(120, LAST+1), Vector((0, 0, 0)))


def creak_dust(st):
    """At each creak a little soil trickles off the rim seams into the backfill gaps."""
    rng = Random(31)
    dust = Flight()
    for c in CREAKS:
        for i in range(14):
            s = rng.choice((-1, 1))
            x = s*rng.uniform(WALL+.01, HOLE+.02)
            y = rng.uniform(-1.6, -1.45) if rng.random() < .7 else rng.uniform(-1.45, 1.4)
            t0 = c+rng.uniform(0, 3)
            r = rng.uniform(.006, .016)
            p = Vector((x, y, .01))
            dust.add(p, p+Vector((rng.uniform(-.02, .02), 0, -rng.uniform(.3, .55))), t0, t0+rng.uniform(7, 10),
                     (r, r, r*.8), arch=.015)
    st.group('15  FAILURE')
    dust.build(st, 'Creak • soil trickle', st.materials['Garden soil'], 1, False)


def tear_collars(st, blocks):
    """Ground beside the walls is dragged up by the rising shell, then drops back
    wedged and broken: per-paver blocks with different heave, delay and tilt."""
    rng = Random(908)
    for b in blocks:
        s, j = b['side'], b['row']
        near = 1.25-.12*j
        lag = rng.uniform(0, 1.6)+.35*j
        up = rng.uniform(.10, .16)*near
        tilt = rng.uniform(1.2, 2.4)*rng.choice((-1, 1))
        rest = rng.uniform(.012, .05)
        rest_tilt = rng.uniform(.5, 1.4)*rng.choice((-1, 1))
        z0 = b.location.z
        keys = [(HEAVE-1, 0., 0., 0.), (HEAVE+1+lag, up*.6, tilt*.5, rng.uniform(-.6, .6)),
                (HEAVE+3+lag, up, tilt, rng.uniform(-1., 1.)), (HEAVE+7+lag, up*.75, tilt*.8, 0.),
                (HEAVE+12+lag, rest*.6, rest_tilt*1.2, 0.), (HEAVE+14+lag, rest*1.15, rest_tilt, 0.),
                (HEAVE+17+lag, rest, rest_tilt, 0.)]
        for f, dz, ty, tx in keys:
            b.location.z = z0+dz
            b.rotation_euler = (radians(tx), radians(ty), 0)
            b.keyframe_insert('location', index=2, frame=f)
            b.keyframe_insert('rotation_euler', frame=f)


def collar_matrix(b, f):
    """World matrix of a collar block at frame f (evaluated from its keys)."""
    st = bpy.context.scene
    st.frame_set(int(f))
    return b.matrix_world.copy()


def coping_breaks(st, pose, blocks):
    """The cracked front-left coping stone breaks along its crack: the outer
    half stays, the inner half rides the shell (it is the shell's own stone)."""
    stones = [o for o in bpy.data.objects if o.name.startswith('Bullnose')
              and abs(o.location.x+3.15) < .02 and abs(o.location.y+1.378) < .02]
    if not stones:
        return
    stone = stones[0]
    mat = stone.data.materials[0]
    w, d, h = .414, 3.55/8-.005, .102
    st.group('15  FAILURE')
    # Two halves either side of the crack line (y = -1.37); the original hides at the break.
    halves = []
    for ya, yb in ((-1.6+.0025, -1.37), (-1.37, -1.6+d+.0025)):
        hb = st.box('Coping • broken', (-3.15, (ya+yb)/2, .048), (w, yb-ya-.003, h), mat, .016, segments=4)
        halves.append(hb)
    for hb in halves:
        visible(hb, HEAVE+2)
    visible(stone, None, HEAVE+1)
    # Front half: rides until it snaps off, slides and tips off the outer edge of
    # the wall (clear of the wall face), then drops onto the torn left deck.
    front, back = halves
    ride(back, pose, range(HEAVE, LAST+1), back.location.copy())
    local = front.location.copy()
    tip0, tip1, land = HEAVE+4, HEAVE+10, HEAVE+20
    ride(front, pose, range(HEAVE, tip0+1), local)
    pivot_edge = Vector((-WALL, local.y, -.003))      # outer top edge of the wall
    for f in range(tip0+1, tip1+1):
        slide = .17*smooth((f-tip0)/4)
        ang = radians(-46)*smooth((f-tip0-2)/(tip1-tip0-2))
        rel = Vector((local.x+WALL-slide, 0, h/2))
        ride(front, pose, [f], pivot_edge+(Matrix.Rotation(ang, 3, 'Y') @ rel), (0, ang, 0))
    block = next(b for b in blocks if b['side'] < 0 and b['row'] == 0)
    seat_local = Vector((-3.64, -1.42, .044+h/2+.002))
    def seat(f):
        return collar_matrix(block, f) @ Matrix.Translation(seat_local-Vector((-COLLAR, block.location.y, COLLAR_Z))) \
            @ Matrix.Rotation(radians(23), 4, 'Z') @ Matrix.Rotation(radians(-4), 4, 'Y')
    start_M = front.matrix_world.copy()
    st.scene.frame_set(tip1)
    start_M = front.matrix_world.copy()
    rest_M = seat(land+8)
    p0, p1 = start_M.to_translation(), rest_M.to_translation()
    e0 = start_M.to_euler()
    e1 = rest_M.to_euler('XYZ', e0)
    span = land-tip1
    for i in range(1, span+1):
        u = i/span
        f = tip1+i
        front.location = (p0.x+(p1.x-p0.x)*u, p0.y+(p1.y-p0.y)*u, p0.z+(p1.z-p0.z)*u*u)
        front.rotation_euler = (e0[0]+(e1[0]-e0[0])*u, e0[1]+(e1[1]-e0[1])*u-radians(40)*sin(pi*u),
                                e0[2]+(e1[2]-e0[2])*u)
        front.keyframe_insert('location', frame=f)
        front.keyframe_insert('rotation_euler', frame=f)
    for f in range(land+1, LAST+1, 3):
        front.matrix_world = seat(f)
        front.keyframe_insert('location', frame=f)
        front.keyframe_insert('rotation_euler', frame=f)
    st.scene.frame_set(1)


def snapped_pipes(st, pose):
    """At the heave the cast-in pipe stubs leave with the shell: PVC chips fly
    and the open ends of the fixed runs spit water."""
    pvc = st.mat('PVC chip', 'E9EBDE', .4)
    spray = st.mat('Pipe spray', 'BFF4FF', .2, emission='5FD8FF', power=1.6)
    breaks = [(x, PIPE_Y, floor_z(x)-.262) for x in (1.45, 2.30)] + [(-3.31, PIPE_Y, -.484)]
    chips, drops = Flight(), Flight()
    rng = Random(77)
    for p in breaks:
        p = Vector(p)
        for i in range(9):
            t0 = HEAVE+1+rng.uniform(0, 2)
            d = Vector((rng.uniform(-.35, .35), rng.uniform(-.25, -.05), rng.uniform(-.25, .2)))
            r = rng.uniform(.008, .016)
            chips.add(p, p+d, t0, t0+rng.uniform(9, 15), (r, r*.5, r*1.4), arch=rng.uniform(.06, .18),
                      spin=(rng.uniform(-9, 9), rng.uniform(-9, 9), 0))
        for i in range(26):
            t0 = HEAVE+2+rng.uniform(0, 12)
            d = Vector((rng.uniform(-.12, .12), rng.uniform(-.12, 0), rng.uniform(.05, .3)))
            r = rng.uniform(.006, .013)
            drops.add(p+Vector((0, 0, .03)), p+d, t0, t0+rng.uniform(6, 10), (r, r, r*1.3), arch=rng.uniform(.08, .2))
    st.group('15  FAILURE')
    chips.build(st, 'Pipe • PVC chips', pvc, 1, False)
    drops.build(st, 'Pipe • spurts', spray, 1, True)


def surge(st, pose):
    """Silt-laden groundwater boils up from the gravel bed into the opening void,
    always below the lifted shell (the arc never reaches its underside)."""
    mud = st.mat('Silt water', '5C7F8A', .2, emission='2A8BC8', power=.35)
    grit = st.mat('Silt', '6E5236', .8)
    rng = Random(4)
    water, dirt = Flight(), Flight()
    for i in range(220):
        x = rng.uniform(-3.05, 3.05)
        z0 = outer_bottom(x)-.02
        t0 = HEAVE+1+rng.uniform(0, 18)
        span = rng.uniform(8, 14)
        start = max(z0, water_level(t0)-.03)
        ceiling = min((pose.to_world((x, FRONT, outer_bottom(x)), f)).z for f in (int(t0), int(t0+span)+1))
        gap = ceiling-start-.06
        if gap < .08:
            continue
        p = Vector((x, FRONT-.025, start))
        up = min(rng.uniform(.15, .55), gap*.75)
        r = rng.uniform(.01, .028)
        (water if i % 3 else dirt).add(p, p+Vector((rng.uniform(-.2, .2), 0, rng.uniform(-.05, .02))),
                                       t0, t0+span, (r, r*.6, r), arch=up)
    st.group('13  GROUNDWATER')
    water.build(st, 'Surge • water', mud, 1, True)
    dirt.build(st, 'Surge • silt', grit, 1, False)
    # Soil crumbs falling from the torn deck edges into the gap.
    crumbs = Flight()
    for i in range(80):
        s = rng.choice((-1, 1))
        x = s*rng.uniform(HOLE-.05, HOLE+.18)
        y = rng.uniform(-1.58, 1.4) if rng.random() < .4 else rng.uniform(-1.58, -1.2)
        t0 = rng.uniform(HEAVE+2, HEAVE+24)
        r = rng.uniform(.008, .022)
        p = Vector((x, y, .02))
        crumbs.add(p, p+Vector((-s*rng.uniform(.02, .12), 0, -rng.uniform(.25, .5))), t0, t0+rng.uniform(7, 11),
                   (r, r, r*.8), arch=.04)
    crumbs.build(st, 'Torn edge • crumbs', st.materials['Garden soil'], 1, False)


# ---------------------------------------------------------------- the duck

DUCK_LOCAL = Vector((2.459, -.685, DUCK_FLOOR))
DUCK_YAW = radians(-24)
PERCH = Vector((3.12, -1.355, .099+.048))
G = 9.81/900


def duck(st, pose):
    st.group('09  DUCK')
    root = st.empty('Duck • drift')
    body = make_duck(collection=st.collection, name='Duck')
    body.parent = root

    def yaw(f):
        return radians(pchip([(1, -24), (150, -24), (156, -8), (176, 8), (192, -14), (203, -18)], f))

    def hop(f):
        if 150 <= f <= 161:
            return .16*sin(pi*(f-150)/11)
        return 0.
    for f in range(1, LAUNCH+1):
        if f < 120 and f not in (1, 40, 80, 119):
            continue
        ride(root, pose, [f], DUCK_LOCAL+Vector((0, 0, hop(f))), (0, 0, yaw(f)))
    # Launch: ballistic from the bucking deep floor to the raised deep-end coping.
    M0 = pose.matrix(LAUNCH) @ Matrix.Translation(DUCK_LOCAL)
    M1 = pose.matrix(LAND) @ Matrix.Translation(PERCH) @ Matrix.Rotation(radians(18), 4, 'Z')
    p0, p1 = M0.to_translation(), M1.to_translation()
    T = LAND-LAUNCH
    vz = (p1.z-p0.z+.5*G*T*T)/T
    e0 = Euler((0, M0.to_euler().y, yaw(LAUNCH)))
    e1 = M1.to_euler('XYZ', e0)
    for i in range(1, T+1):
        f = LAUNCH+i
        u = i/T
        root.location = (p0.x+(p1.x-p0.x)*u, p0.y+(p1.y-p0.y)*u, p0.z+vz*i-.5*G*i*i)
        root.rotation_euler = (e0.x+(e1.x-e0.x)*u, e0.y+(e1.y-e0.y)*u, e0.z+(e1.z-e0.z)*smooth(u))
        root.keyframe_insert('location', frame=f)
        root.keyframe_insert('rotation_euler', frame=f)

    def look(f):
        return radians(pchip([(LAND, 18), (254, 18), (262, -4), (LAST, -2)], f))

    def bounce(f):
        if LAND+2 <= f <= LAND+10:
            return .085*sin(pi*(f-LAND-2)/8)
        return 0.
    for f in range(LAND+1, LAST+1):
        ride(root, pose, [f], PERCH+Vector((0, 0, bounce(f))), (0, 0, look(f)))
    linear_curves(root)
    # Body: shiver in the silence, tumble in flight, squash on landing, settle.
    keys = [(1, (0, 0, 0)), (120, (0, 0, 0))]
    for c in CREAKS:
        keys += [(c, (3, -2, 0)), (c+2, (-3, 2, 0)), (c+4, (0, 0, 0))]
    keys += [(HEAVE, (0, 0, 0)), (152, (-14, 6, 0)), (158, (9, -4, 0)), (163, (0, 0, 0)),
             (LAUNCH, (0, 0, 0)), (LAUNCH+10, (-200, 40, 120)), (LAUNCH+22, (-470, -20, 260)),
             (LAND-2, (-720, 0, 360)), (LAND+3, (-728, 6, 360)), (LAND+9, (-714, -5, 360)),
             (LAND+15, (-722, 3, 360)), (LAND+22, (-720, 0, 360)), (LAST, (-720, 0, 360))]
    orient(body, keys)
    for f, s in [(1, (1, 1, 1)), (LAUNCH-2, (1, 1, 1)), (LAUNCH-1, (1.1, 1.1, .86)), (LAUNCH+2, (.9, .9, 1.16)),
                 (LAUNCH+8, (1, 1, 1)), (LAND-1, (.95, .95, 1.06)), (LAND+1, (1.16, 1.16, .8)),
                 (LAND+5, (.96, .96, 1.05)), (LAND+9, (1, 1, 1))]:
        body.scale = s
        body.keyframe_insert('scale', frame=f)
    return root, body


# ---------------------------------------------------------------- cameras

def shake(cam, windows):
    for fc in fcurves_of(cam.animation_data.action):
        if fc.data_path != 'location':
            continue
        for a, b, amp in windows:
            m = fc.modifiers.new('NOISE')
            m.strength = amp
            m.scale = 1.6
            m.phase = 7*fc.array_index+a
            m.use_restricted_range = True
            m.frame_start, m.frame_end = a, b
            m.blend_in, m.blend_out = 0., (b-a)*.7


def cameras(st):
    cut(st, '01 • A giant boat', [
        (1, (1.05, -10.7, 2.28), (.55, -.5, -1.24), 27),
        (14, (1.0, -10.7, 2.25), (.5, -.5, -1.26), 27),
        (40, (.35, -10.4, 1.75), (.12, -.5, -1.4), 27),
        (79, (.25, -10.1, 1.5), (.1, -.5, -1.48), 27.3)], 5.0)
    cut(st, '02 • Rising groundwater', [
        (80, (.3, -10.6, .4), (.3, -.6, -1.95), 25.6),
        (118, (.3, -10.2, .32), (.3, -.6, -1.98), 25.9),
        (147, (.3, -9.85, .25), (.3, -.6, -2.0), 26.3)], 5.0)
    cam = cut(st, '03 • Pops out', [
        (148, (.6, -10.4, .55), (.5, -.5, -.85), 26),
        (172, (.7, -10.3, .6), (.6, -.5, -.8), 26),
        (204, (.9, -10.1, .65), (.85, -.5, -.6), 26.2),
        (222, (1.55, -9.5, .95), (1.85, -.5, -.05), 26.5),
        (244, (1.8, -8.2, .75), (1.9, -.5, -.35), 27),
        (LAST, (2.15, -7.0, .78), (2.25, -.5, -.2), 28)], 5.0)
    shake(cam, [(HEAVE, HEAVE+14, .05), (LAUNCH, LAUNCH+7, .025)])


# ---------------------------------------------------------------- build

def build(st, shot):
    set_ = yard(st)
    pivot = set_['pivot']
    pose = Pose(LEFT, RIGHT, tremble)
    pose.key(pivot, [1, 60, 119, *range(120, LAST+1)])
    worst = max(pose(f)[2] for f in range(1, LAST+1))
    print('Shell clearance: worst wall overlap %.3f m' % worst, flush=True)
    print('Shell clearance by frame:', [(f, round(pose(f)[2], 3)) for f in range(HEAVE, LAST+1) if pose(f)[2] > .015], flush=True)

    storm_fill(st, .7)
    storm_sky_from(st, LAST, 175)
    lightning(st, [(HEAVE, 8.)])
    rephase_rain(rain_sheets(st, LAST, [(1, 1.), (LAST, 1.)], near=-4.6), LAST, 25)
    puddles_from(st, 50, 174)
    soaked_yard(st)
    soak(st, TABLE, WET)
    seep_drops(st, 1, 140, TABLE, count=40, seed=10)
    floor_rings(st, pivot, -14, LAST+10)

    hull_outline(st)
    forces(st, pose)
    ground_cracks(st, pose)
    creak_dust(st)
    tear_collars(st, set_['collars'])
    coping_breaks(st, pose, set_['collars'])
    snapped_pipes(st, pose)
    water = void_water(st, pivot, water_level, [*range(HEAVE, 190), *range(190, LAST+1, 5), LAST])
    visible(water, HEAVE)
    surge(st, pose)
    duck(st, pose)
    cameras(st)
