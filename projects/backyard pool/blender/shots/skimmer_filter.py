"""Plumb the green pool piece by piece, the skimmer gulps leaves, the pump spins up.

Picks up E07's last frame (close duck in pea soup). The cut-plane PVC is installed in a
plausible order (drain stubs -> header -> riser -> skimmer branch -> return run), each spool
coming in through open space in front of the section and seating on its neighbour. When the
last spool closes the loop the flooded suction primes and the skimmer gulps (51); the pump
spins up at 96 and the flow slugs run toward the pad while the water starts to clear.
"""
from math import sin, cos, radians, pi, tau, atan2
from random import Random

import bmesh
import bpy
from mathutils import Vector

from engine.animation import cut, linear, visible
from engine.studio import grow, place, orient, rgb
from water import SURFACE, FRONT
from basin import floor_z
from _walls_kit import arrow, arrow_mat, point
from _care_kit import (E08_FRAMES, MOUTH, PUMP_ON, PIPE_Y, algae_flecks, bob, circulation, clouds,
                       curved_arrow, debris, duck, duck_spot, duck_yaw, flat_arrow, glow_mat,
                       grow_keys, install, plumbing_pieces, pool_water, sample, set_interp, smooth,
                       yard)

LOOK = 'reference'
TIME = 'day'

LAST = E08_FRAMES
T0 = 143                                   # care time of E07's last frame
MURK = [(1, 1.), (100, 1.), (LAST, .62)]
SNAPS = [6, 9, 13, 16, 19, 23, 26, 30, 33, 36, 40, 44]
GULP = 51
# The elevated wide of the finished system (pool-reference framing); E09 starts here.
WIDE = [((.9, -13.4, 4.3), (.9, -.6, -.45), 24), ((.89, -13.55, 4.35), (.89, -.6, -.45), 24)]
WIDE_AT = 44


def e07_sun():
    """E07 ends on its timelapse sun (right, warm); the first cut returns to the day rig."""
    sun = bpy.data.objects['Sun']
    day_rot, day_e, day_c = sun.rotation_euler.copy(), sun.data.energy, tuple(sun.data.color)
    v = Vector((7., 1.1, 5.6))
    late = (-v).to_track_quat('-Z', 'Y').to_euler()
    for f, rot, e, c in [(1, late, 3.5, rgb('FFE0B8')[:3]), (3, late, 3.5, rgb('FFE0B8')[:3]),
                         (4, day_rot, day_e, day_c)]:
        sun.rotation_euler = rot
        sun.keyframe_insert('rotation_euler', frame=f)
        sun.data.energy = e
        sun.data.keyframe_insert('energy', frame=f)
        sun.data.color = c
        sun.data.keyframe_insert('color', frame=f)
    set_interp(sun, 'CONSTANT')
    set_interp(sun.data, 'CONSTANT')


def throat(st, last=LAST, g0=0):
    """g0: care time of local frame 0 (E08 0, E09 205)."""
    """Open the water surface at the weir so it can be drawn down into the skimmer."""
    top = bpy.data.objects['Ripples']
    bm = bmesh.new()
    bm.from_mesh(top.data)
    kill = [f for f in bm.faces if abs(f.calc_center_median().x - MOUTH.x) < .2
            and f.calc_center_median().y > 1.37]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(top.data)
    bm.free()
    # Weir draw-down patch: flat at rest, a smooth trough into the throat at full draw.
    nx, ny = 23, 12
    x0, x1, y0, y1 = MOUTH.x - .2, MOUTH.x + .2, 1.3725 - .009, 1.586
    verts = [(x0 + (x1 - x0) * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1), 0.) for j in range(ny) for i in range(nx)]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    patch = st.mesh('Weir draw-down', verts, faces, top.data.materials[0], smooth=True, parent=top.parent)
    patch.location.z = 0.
    patch.visible_shadow = False
    patch.shape_key_add(name='Rest')
    key = patch.shape_key_add(name='Draw', from_mix=False)
    for kp in key.data:
        x, y = kp.co.x, kp.co.y
        w = max(0., cos(pi / 2 * min(1., abs(x - MOUTH.x) / .2))) ** 2
        # Shallow draw toward the weir, then the spill over the flap into the throat.
        v = .25 * smooth((y - 1.38) / .12) + .75 * smooth((y - 1.50) / .045)
        kp.co.z = -.1 * w * v
    for f, val in [(1, 0.), (45, 0.), (48, .35), (GULP, 1.35), (55, .7), (62, .82), (PUMP_ON, .82),
                   (PUMP_ON + 8, 1.05), (LAST, 1.), (LAST + 400, 1.)]:
        f -= g0
        if f < -10 or f > last + 10:
            continue
        key.value = val
        key.keyframe_insert('value', frame=f)
    key.slider_max = 2.
    flap = bpy.data.objects.get('Skimmer flap')
    if flap:
        flap.location.z = -.205
        for f, a in [(1, -.31), (45, -.31), (48, -.45), (GULP, -.72), (54, -.5), (58, -.56), (PUMP_ON, -.55),
                     (PUMP_ON + 6, -.66)]:
            if g0 < f:
                flap.rotation_euler.x = a
                flap.keyframe_insert('rotation_euler', index=0, frame=f - g0)
        for g in range(PUMP_ON + 8, g0 + last + 8, 4):
            if g - g0 >= -4:
                flap.rotation_euler.x = -.64 + .03 * sin(g * 1.7)
                flap.keyframe_insert('rotation_euler', index=0, frame=g - g0)
    # Converging glints: the surface is drawn toward the weir.
    glint = st.mat('Ripples • glint', 'BAF7FF', .18, emission='BCEBFF', power=.14)
    pull = st.mat('Draw • glint', 'D8FBFF', .2, emission='CFF7FF', power=.35)
    for gs in range(46, g0 + last, 6):
        start = gs - g0
        if start + 20 < 1:
            continue
        pts = [(cos(a), sin(a), 0.) for a in [pi + pi * k / 24 for k in range(25)]]
        arc = st.tube('Draw • ripple', [(x * .55, y * .42, 0.) for x, y, _ in pts], .0026,
                      pull if start + g0 in (GULP - 5, GULP + 1) else glint, resolution=1)
        arc.location = (MOUTH.x, 1.56, SURFACE + .008)
        arc.visible_shadow = False
        life = 20 if start + g0 < PUMP_ON else 15
        for f, s in [(start, 1.), (start + life, .12)]:
            arc.scale = (s, s, 1.)
            arc.keyframe_insert('scale', frame=f)
        set_interp(arc, 'LINEAR')
        visible(arc, start, start + life - 1)


def pump_motion(st, pad, last=LAST, g0=0, glyph=True):
    pump = bpy.data.objects['EQ_Pump']
    base = pump.location.copy()
    on = PUMP_ON - g0
    for f in range(max(1, on - 1), last + 1):
        a = smooth((f - on + 1) / 5) * (1 - .55 * smooth((f - on - 10) / 20))
        pump.location = base + Vector((.0016 * a * sin(f * 2.9), .0011 * a * cos(f * 3.7), .0012 * a * sin(f * 4.3)))
        pump.keyframe_insert('location', frame=f)
    set_interp(pump, 'LINEAR')
    needle = bpy.data.objects.get('EQ_Gauge_Needle')
    if needle:
        for f, a in [(1, 135), (PUMP_ON - 1, 135), (PUMP_ON + 3, 18), (PUMP_ON + 6, 36), (PUMP_ON + 10, 28), (LAST, 30)]:
            if f - g0 >= 1 or (g0 and f == LAST):
                needle.rotation_euler.z = radians(a)
                needle.keyframe_insert('rotation_euler', index=2, frame=max(1, f - g0))
    # Exposed cooling fan on the motor's rear bell (spins with the shaft).
    dark = st.mat('Fan blades', '33363B', .45, coat=.2)
    grille = bpy.data.materials.get('CB_Motor_Charcoal') or st.mat('Fan guard', '2A2C30', .42)
    hub = st.empty('Pump fan', parent=pump)
    hub.location = (-.986, 0, .31)
    for k in range(7):
        a = tau * k / 7
        b = st.box('Fan blade', (0, .052 * cos(a), .052 * sin(a)), (.006, .02, .072), dark, .003, parent=hub)
        b.rotation_euler = (a - pi / 2 + .3, 0, 0)
    st.cyl('Fan hub', (-.005, 0, 0), (.006, 0, 0), .024, dark, 24, .003, parent=hub)
    ring = st.ring('Fan guard', (-.994, 0, .31), (1, 0, 0), .099, .006, grille, parent=pump)
    for k in range(4):
        a = tau * k / 4 + pi / 4
        st.box('Fan guard spoke', (-.994, .05 * cos(a), .31 + .05 * sin(a)), (.006, .006, .1), grille, .002,
               parent=pump).rotation_euler = (a + pi / 2, 0, 0)
    ang = 0.
    for f in range(1, last + 1):
        w = radians(53.) * smooth((f - on + 1) / 12)
        ang += w
        hub.rotation_euler.x = ang
        hub.keyframe_insert('rotation_euler', index=0, frame=f)
    set_interp(hub, 'LINEAR')
    if not glyph:
        return
    # Spin glyph around the volute, in the arrow language of the episode.
    mat = arrow_mat(st, 'blue')
    spin = st.empty('Spin glyph', parent=pad)
    spin.location = (-.585, 0, .31)
    for j in range(2):
        a0 = j * pi + .25
        g = curved_arrow(st, 'Spin arrow', (0, 0, 0), .215, a0, a0 + 2.25, .06, mat, axis='X', thickness=.03)
        g.parent = spin
    for f, s in [(PUMP_ON - 2, 1e-4), (PUMP_ON + 2, 1.1), (PUMP_ON + 5, 1.), (128, 1.), (134, 1e-4)]:
        spin.scale = (s, s, s)
        spin.keyframe_insert('scale', frame=f)
    ang = 0.
    for f in range(PUMP_ON - 1, 136):
        ang -= radians(14.) * smooth((f - PUMP_ON) / 10)
        spin.rotation_euler.x = ang
        spin.keyframe_insert('rotation_euler', index=0, frame=f)
    set_interp(spin, 'LINEAR')


def drain_pull(st):
    """'floor drains pull': chunky blue arrows into each drain, drawn on the section plane."""
    mat = arrow_mat(st, 'blue')
    for i, x in enumerate((1.45, 2.30)):
        z = floor_z(x)
        ob = arrow(st, 'Drain pull', .56, mat, .2, .06)
        point(ob, (0, -1))
        ob.location = (x, FRONT - .07, z + .86)
        grow_keys(ob, 104 + 5 * i, 138 + 3 * i)
        place(ob, [(104 + 5 * i, (x, FRONT - .07, z + .9)), (125, (x, FRONT - .07, z + .8)),
                   (138, (x, FRONT - .07, z + .84))])


def algae_retreat(st, murk=MURK, last=LAST, t0=T0):
    """E07's suspended algae, thinning out behind the cut face as the filter works.

    t0: E07 frame equivalent of local frame 0 (E08 143, E09 348)."""
    st.group('11  BLOOM')
    for ob, threshold, p, a in algae_flecks(st, lambda f: sample(murk, f), count=224):
        if threshold > sample(murk, 1):
            ob.hide_render = ob.hide_viewport = True
            continue
        gone = next((f for f in range(1, last + 1) if sample(murk, f) < threshold), None)
        drift = [(j - t0, Vector(p) + Vector((.066 * sin(a + j * .087), 0, .036 * cos(a + j * .152))))
                 for j in range(t0 - 8, t0 + last + 9, 8)]
        place(ob, drift)
        if gone:
            grow(ob, [(1, 1.), (gone - 6, 1.), (gone + 2, .0001)])
            visible(ob, None, gone + 2)


def bubbles_tail(st):
    """The last E07 gas pops still spreading at the cut."""
    import green_swamp
    rng = Random(132)
    yellow = st.materials['Duckweed']
    for i in range(21):
        a = rng.uniform(0, tau)
        r = rng.uniform(.019, .049)
        fr = 96 + 2 * i + rng.uniform(-3., 3.) - T0
        if fr + 8 < 1:
            continue
        x = green_swamp.END_DUCK.x + (.209 + .15 * cos(a * 2)) * cos(a)
        y = green_swamp.END_DUCK.y + (.271 + .05 * cos(a * 3)) * sin(a) - .013
        ripple = st.ring('Bubble • pop', (x, y, SURFACE + .006), (0, 0, 1), r, .0016, yellow)
        grow(ripple, [(fr, .032), (fr + 2, 1.1), (fr + 9, 2.37)])
        visible(ripple, None, int(fr + 8))


def the_duck(st):
    keys = []
    for f in [*range(1, LAST + 1, 4), LAST]:
        g = f
        keys.append((f, tuple(duck_spot(g)), duck_yaw(g)))
    root, body = duck(st, keys, wake_on=False)
    loc, rot = bob(range(1 + T0, LAST + T0 + 8, 5), amp=.004)
    place(body, [(k - T0, p) for k, p in loc])
    # E07 ends on (4,-3,0); ease into the floating wobble.
    rot = [(k - T0, r) for k, r in rot if k - T0 >= 10]
    orient(body, [(1, (4, -3, 0)), (5, (5, -2, 1))] + rot)
    return root


def build(st, shot):
    quartz, pad = yard(st, pad=True)
    e07_sun()
    clouds([(1, 13.12), (LAST, 13.12 + .021 * LAST)])
    pool_water(st, [(1, SURFACE), (LAST, SURFACE)], MURK, LAST, quartz=quartz, t0=T0)
    throat(st)
    pieces = plumbing_pieces(st, pad)
    install(st, pieces, SNAPS)
    circulation(st, pad, 1, LAST)
    debris(st, 1, LAST)
    bubbles_tail(st)
    algae_retreat(st)
    the_duck(st)
    pump_motion(st, pad)
    drain_pull(st)
    st.group('11  BLOOM')
    # 'Skimmers grab leaves': the pull into the weir, on the water.
    ar = flat_arrow(st, 'Skimmer pull', (MOUTH.x, .62, SURFACE + .03), (0, 1), .34, .15)
    grow_keys(ar, 64, 92)
    place(ar, [(64, (MOUTH.x - .1, .58, SURFACE + .03)), (92, (MOUTH.x - .1, .74, SURFACE + .03))])
    flag = st.light('Water • glint', 'AREA', 'FFF5CA', 4.4, (.121, -.411, .631), (.55, .135, .033), .55)
    visible(flag, None, 3)
    cut(st, '01 • Soup', [
        (1, (.524, -.962, .200), (.566, .109, -.052), 44),
        (3, (.516, -.958, .197), (.566, .109, -.052), 44)], 3.7)
    cut(st, '02 • Plumbing', [
        (4, (3.0, -8.4, 1.1), (3.0, -1.2, -1.35), 31),
        (22, (2.85, -8.9, 1.35), (2.9, -1.2, -1.4), 31),
        (WIDE_AT, *WIDE[0]),
        (47, *WIDE[1])], 6.)
    cut(st, '03 • Skimmer', [
        (48, (1.0, -.32, .34), (1.1, 1.5, -.15), 33),
        (91, (.98, -.12, .3), (1.1, 1.5, -.15), 34)], 4.)
    cut(st, '04 • Pump', [
        (92, (2.55, -.62, 1.12), (4.08, 1.15, .36), 34),
        (102, (2.62, -.52, 1.08), (4.1, 1.15, .36), 35)], 4.5)
    cut(st, '05 • Drains', [
        (103, (2.0, -6.2, -.75), (1.95, -1.6, -2.1), 30),
        (138, (1.9, -6.5, -.7), (1.9, -1.6, -2.05), 30),
        (186, *WIDE[0]),
        (LAST, *WIDE[1])], 6.)
