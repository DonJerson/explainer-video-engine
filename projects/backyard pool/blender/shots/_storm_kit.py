"""Storm group kit (E10 storm_drain, E11 buoyancy_boss).

Builds the finished pool in its yard with a liftable shell, a drainable water
body, a groundwater table and wet-soil front painted into the soil section,
rain, lightning, puddles, force arrows and the pop-out debris. Shared modules
are imported, never edited; variants of shared code live here.
"""
from math import cos, sin, tau, pi, radians, exp, atan2, hypot
from random import Random

import bpy
from mathutils import Vector, Matrix, Euler

from engine.studio import (Batch, bend_path, blend, link, nm, node, param, place, orient,
                    grow, rgb, tree_of)
from landscape import light_set, garden, icosphere
from basin import BED, INNER, floor_z, offset, substrate, shell, finish, fittings
from water import FRONT, SURFACE, water_material
from equipment import make_equipment, make_valve
from duck import make_duck

PIPE_Y = -1.676
DUCK_SPOT = (2.42, -.72)           # deep end, beside the main drain
DUCK_FLOOR = -2.1 + .048           # duck origin is its waterline


# ---------------------------------------------------------------- easing / keys

def smooth(u):
    u = min(1., max(0., u))
    return u*u*(3-2*u)


def ease_io(u, p=2.2):
    u = min(1., max(0., u))
    return u**p/(u**p+(1-u)**p) if 0 < u < 1 else u


def ramp_keys(keys, f):
    """Piecewise smoothstep between (frame, value) keys."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= f <= b:
            return va + (vb-va)*smooth((f-a)/(b-a))
    return keys[-1][1]


def linear_curves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return
    for fc in fcurves_of(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'


def fcurves_of(action):
    if hasattr(action, 'fcurves') and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def keyed_value(tree, keys, x=-1500, y=900, label='Level'):
    v = node(tree, 'ShaderNodeValue', x, y)
    v.label = label
    for f, val in keys:
        v.outputs[0].default_value = val
        v.outputs[0].keyframe_insert('default_value', frame=f)
    return v.outputs[0]


def linear_node_keys(tree, value_node):
    """Linear interpolation + extrapolation for one keyed Value node only."""
    ad = tree.animation_data
    if not ad or not ad.action:
        return
    path = 'nodes["%s"]' % value_node.name
    for fc in fcurves_of(ad.action):
        if fc.data_path.startswith(path):
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'


def hide_keys(obj, keys):
    for f, h in keys:
        obj.hide_render = h
        obj.keyframe_insert('hide_render', frame=f)
        obj.hide_viewport = h
        obj.keyframe_insert('hide_viewport', frame=f)


def new_objects(before):
    return [o for o in bpy.data.objects if o.name not in before]


def closed_prism_pts(outline, top):
    """Close an open pool outline (left rim .. right rim) with a lid at z=top."""
    pts = list(outline)
    return pts + [(pts[-1][0], top), (pts[0][0], top)]


# ---------------------------------------------------------------- the set

def plumbing(st, lift_parent=None):
    """direct.filtration() variant: identical pipe runs, split where each run
    leaves the shell so the shell can tear free of the fixed pipework."""
    st.group('10  FILTRATION')
    pad = make_equipment(collection=st.collection)
    pad.location = (4.46, 1.20, .01)
    st.group('11  CUTAWAY PLUMBING')
    pvc = st.mat('Rigid PVC', 'D6D8CB', .36, coat=.15)
    coupling = st.mat('Socket collar', 'F2F1E9', .35, coat=.17)
    sx, sy, sz = pad.location + Vector((*pad["suction_stub"][:2], pad["stub_bottom_z"]))
    rx, ry, rz = pad.location + Vector((*pad["return_stub"][:2], pad["stub_bottom_z"]))
    y = PIPE_Y
    lifted = []

    def path(title, coords, unions=True):
        pts = bend_path(coords, radius=.114)
        pipe = st.tube(title, pts, .042, pvc, resolution=4)
        made = [pipe]
        lengths = [(b-a).length for a, b in zip(pts, pts[1:])]
        if unions:
            for a, b, dist in zip(pts, pts[1:], lengths):
                if dist < .25:
                    continue
                v = (b-a).normalized()
                for origin in [a+v*.054, b-v*.054]:
                    made.append(st.cyl('Union', origin-v*.026, origin+v*.026, .054, coupling, 24, .004))
        return made, pts

    routes = []
    for i, x in enumerate((1.45, 2.30)):
        z = floor_z(x)
        brk = z - .262
        up, _ = path('Suction %d • cast in' % (i+1), [(x, -.33, z-.032), (x, -.33, z-.134), (x, y, z-.134), (x, y, brk)], False)
        lifted += up
        rest = [(x, y, brk), (x, y, -2.75)]
        if i == 0:
            rest += [(sx, y, -2.75), (sx, y, sz-.185), (sx, sy, sz-.185), (sx, sy, sz)]
        path('Suction %d' % (i+1), rest)
        full = [(x, -.33, z-.032), (x, -.33, z-.134), (x, y, z-.134)] + rest[1:]
        if i == 1:
            full += [(sx, y, -2.75), (sx, y, sz-.185), (sx, sy, sz-.185), (sx, sy, sz)]
        routes.append(bend_path(full, radius=.114))
    path('Filtered water', [(rx, ry, rz), (rx, ry, rz-.185), (rx, y, rz-.185), (rx, y, -3.08),
                            (-3.66, y, -3.08), (-3.66, y, -.484), (-3.31, y, -.484)])
    up, _ = path('Filtered water • cast in', [(-3.31, y, -.484), (-3.07, y, -.484), (-3.07, -.95, -.484), (-2.944, -.95, -.484)], False)
    lifted += up
    lifted.append(st.cyl('Return seat', (-3.185, y, -.484), (-2.964, y, -.484), .061, coupling, 24, .006))
    hrv = make_valve(collection=st.collection)
    hrv.location = (1.958, -1.637, -2.097)
    lifted.append(hrv)
    throat = st.mat('Collector cutaway', '213339', .57)
    st.box('Groundwater inlet', (1.958, -1.630, -2.267), (.071, .007, .063), throat, .004)
    for sign in (-1, 1):
        lifted.append(st.box('Socket collar', (1.958+sign*.051, -1.624, -2.184), (.009, .023, .142), coupling, .001))
    return pad, lifted, routes


def yard(st):
    """Daylight-geometry yard + finished pool. Returns the shell's lift pivot and
    the list of top-level objects that belong to the shell."""
    light_set(st)
    garden(st)
    substrate(st)
    # Close the void behind the far wall so a lifted shell never reveals an empty slot.
    clay = st.materials['Weathered loam']
    st.box('Back soil', (0, 2.16, -1.64), (7.6, .70, 2.9), clay)
    before = set(o.name for o in bpy.data.objects)
    shell(st)
    finish(st)
    fittings(st)
    made = new_objects(before)
    deck = [o for o in made if o.name.startswith(('Limestone paver', 'Paver base'))]
    shell_objs = [o for o in made if o.parent is None and o not in deck]
    pad, cast_in, routes = plumbing(st)
    shell_objs += [o for o in cast_in if o.parent is None]
    st.group('05  POOL / STRUCTURE')
    pivot = st.empty('Shell lift', (-3.42, 0, 0))
    pivot.empty_display_size = .5
    # matrix_world is stale until the depsgraph updates; use the basis directly
    # so parenting keeps every shell part exactly where it was built.
    inv = pivot.matrix_basis.inverted()
    for o in shell_objs:
        o.parent = pivot
        o.matrix_parent_inverse = inv
    return dict(pivot=pivot, shell=shell_objs, deck=deck, pad=pad, routes=routes)


# ---------------------------------------------------------------- weather

def lightning(st, flashes):
    """Flashes = [(frame, peak)]. Sky dome and a cold key spike together."""
    world = st.scene.world
    t = world.node_tree
    domes = [n for n in t.nodes if n.type == 'BACKGROUND']
    bolt = st.light('Lightning', 'SUN', 'E4EEFF', 0., (2, -6, 9), (0, 0, 0), width=4)
    keys = [(1, 0.)]
    for f, peak in flashes:
        keys += [(max(1, f-1), 0.), (f, peak), (f+2, peak*.22), (f+3, peak*.8), (f+7, 0.)]
    keys.sort()
    seen = {}
    for f, v in keys:
        seen[f] = v
    for f, v in sorted(seen.items()):
        bolt.data.energy = v
        bolt.data.keyframe_insert('energy', frame=f)
    for d in domes:
        base = d.inputs['Strength'].default_value
        for f, v in sorted(seen.items()):
            d.inputs['Strength'].default_value = base*(1+v*.16)
            d.inputs['Strength'].keyframe_insert('default_value', frame=f)
    return bolt


def storm_sky(st, frames):
    """A low, fast cloud deck and racing cumulus."""
    st.group('01  SKY & LIGHT')
    cum = bpy.data.objects.get('Sculpted cumulus')
    if cum:
        place(cum, [(1, (0, 0, -2.5)), (frames, (frames*.05, 0, -2.5))])
        linear_curves(cum)
    rng = Random(77)
    deck = st.mat('Storm deck', '2B3544', .97, emission='5B6E88', power=.10)
    v, f = icosphere(3)
    b = Batch()
    for i in range(46):
        x = rng.uniform(-30, 30)
        yy = rng.uniform(14, 34)
        z = rng.uniform(5.2, 9.5)
        s = rng.uniform(1.4, 3.3)
        for _ in range(5):
            cx, cz = x+rng.uniform(-2, 2)*s, z+rng.uniform(-.3, .5)*s
            w = s*rng.uniform(.8, 1.4)
            b.add([(cx+p.x*w*1.5, yy+p.y*w, cz+max(-.4, p.z)*w*.55) for p in v], f)
    ob = b.build(st, 'Storm deck', [deck], smooth=True)
    ob.visible_shadow = False
    place(ob, [(1, (-2, 0, 0)), (frames, (-2+frames*.07, 0, 0))])
    linear_curves(ob)
    return ob


def animate_rain(loops, frames, phase=0, span=9.):
    """Keep the reset between exposures. Blender merges keys 0.001 frames apart."""
    period = 30
    for ob in loops:
        ob.animation_data_clear()
        for start in range(1 - phase % period, frames + 1, period):
            # Extend the linear fall past the centered 0.32-frame shutter.
            for offset in (-.25, period - .75):
                ob.location.z = -span * offset / period
                ob.keyframe_insert('location', index=2, frame=start + offset)
        linear_curves(ob)


def rain(st, frames, density_keys, seed=5, box=(-9, 9, FRONT+.02, 16), top=9.):
    """Falling streaks, clipped at grade in the shader, looping every 30 frames."""
    st.group('12  RAIN')
    m = st.mat('Rain streak', 'D9E8F7', .2, emission='C7DBF2', power=.85)
    t, p = tree_of(m)
    out = t.nodes.get('Material Output')
    geo = node(t, 'ShaderNodeNewGeometry', -900, 900)
    sep = node(t, 'ShaderNodeSeparateXYZ', -700, 900)
    link(t, geo.outputs['Position'], sep)
    thr = -.11
    if pool_level_keys:
        lev = keyed_value(t, pool_level_keys, -1100, 1100, 'Pool level')
        ax = nm(t, 'ABSOLUTE', sep.outputs['X'], 0., -900, 1200)
        inside = nm(t, 'LESS_THAN', ax, 2.99, -750, 1200)
        inside = nm(t, 'MULTIPLY', inside, nm(t, 'GREATER_THAN', sep.outputs['Y'], FRONT, -750, 1300), -600, 1200)
        inside = nm(t, 'MULTIPLY', inside, nm(t, 'LESS_THAN', sep.outputs['Y'], 1.59, -750, 1400), -450, 1200)
        thr = nm(t, 'ADD', -.11, nm(t, 'MULTIPLY', inside, nm(t, 'ADD', lev, .11, -900, 1000), -600, 1000), -500, 1000)
    ground = nm(t, 'GREATER_THAN', sep.outputs['Z'], thr, -500, 900)
    dens = keyed_value(t, density_keys, -700, 700, 'Density')
    alpha = nm(t, 'MULTIPLY', ground, dens, -300, 850)
    alpha = nm(t, 'MULTIPLY', alpha, .55, -150, 850)
    tr = node(t, 'ShaderNodeBsdfTransparent', 50, 650)
    mix = node(t, 'ShaderNodeMixShader', 400, 400)
    link(t, alpha, mix, 0)
    link(t, tr.outputs[0], mix, 1)
    link(t, p.outputs[0], mix, 2)
    link(t, mix.outputs[0], out, 'Surface')
    rng = Random(seed)
    span = 9.0
    loops = []
    for layer in range(2):
        b = Batch()
        x0, x1, y0, y1 = box
        for i in range(2600):
            x = rng.uniform(x0, x1)
            y = rng.uniform(y0, y1) if rng.random() < .8 else rng.uniform(-9, y0)
            z = rng.uniform(-.2, span) + layer*span
            L = rng.uniform(.22, .34)
            r = .0042 if y > -3 else .006
            dx = -.05   # wind slant
            # square cross-section streak
            v = [(x+sx*r, y+sy*r, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            v += [(x+dx+sx*r*.4, y+sy*r*.4, z+L) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            b.add(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)])
        ob = b.build(st, 'Rain sheet %d' % layer, [m])
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False
        loops.append(ob)
    # Fall 0.30 m per frame; each sheet wraps after it clears its own height.
    animate_rain(loops, frames, span=span)
    return loops


def puddles(st, keys_start, seed=12):
    """Rainwater collects on the lawn: thin films that spread where they stand."""
    st.group('12  RAIN')
    film = st.mat('Puddle', '3E5A70', .04, coat=.6)
    rng = Random(seed)
    spots = []
    for i in range(16):
        side = rng.choice((-1, 1))
        x = side*rng.uniform(4.3, 7.8)
        y = rng.uniform(-1.3, 3.6)
        spots.append((x, y))
    for i in range(6):
        spots.append((rng.uniform(-4, 4), rng.uniform(3.1, 4.6)))
    obs = []
    for i, (x, y) in enumerate(spots):
        r = rng.uniform(.16, .42)
        ob = st.oval('Puddle', (x, y, -.006), (r, r*rng.uniform(.5, .8), .004), film, 2)
        ob.rotation_euler.z = rng.uniform(0, tau)
        ob.visible_shadow = False
        a = keys_start + rng.uniform(0, 50)
        grow(ob, [(1, 0), (a, 0), (a+40, .7), (a+90, 1.)])
        obs.append(ob)
    return obs


def wet_lawn(st, start, end):
    """Darken and gloss turf and deck as the yard soaks."""
    for name, m in list(st.materials.items()):
        if not (name.startswith(('Cut grass', 'Blade', 'Flagstone', 'Limestone', 'Cedar'))):
            continue
        t, p = tree_of(m)
        bc = p.inputs['Base Color']
        if bc.links:
            src = bc.links[0].from_socket
        else:
            c = node(t, 'ShaderNodeRGB', -700, 200)
            c.outputs[0].default_value = bc.default_value
            src = c.outputs[0]
        f = keyed_value(t, [(1, 0.), (start, 0.), (end, 1.)], -700, 650, 'Soak')
        amt = nm(t, 'MULTIPLY', f, .38 if 'grass' in name or 'Blade' in name else .3, -500, 650)
        dark = blend(t, src, '6C7A88', amt, -250, 300, 'MULTIPLY')
        link(t, dark, p, 'Base Color')
        r0 = p.inputs['Roughness'].default_value
        param(p.inputs['Roughness'], [(1, r0), (start, r0), (end, min(r0, .36))])


# ---------------------------------------------------------------- soil water

SOIL_MATS = ('Clay', 'Garden soil', 'Weathered loam', 'Deep earth', 'Drainage bed',
             'Flint', 'Granite')


def soak(st, table_keys, wet_keys):
    """Paint the water table (saturated, blue, bright top line) and the downward
    wetting front (darker, glossier) into every soil material by world height."""
    for name, m in list(st.materials.items()):
        if not name.startswith(SOIL_MATS):
            continue
        t, p = tree_of(m)
        bc = p.inputs['Base Color']
        if bc.links:
            src = bc.links[0].from_socket
        else:
            c = node(t, 'ShaderNodeRGB', -900, 200)
            c.outputs[0].default_value = bc.default_value
            src = c.outputs[0]
        geo = node(t, 'ShaderNodeNewGeometry', -1900, 1100)
        sep = node(t, 'ShaderNodeSeparateXYZ', -1700, 1100)
        link(t, geo.outputs['Position'], sep)
        z = sep.outputs['Z']
        table = keyed_value(t, table_keys, -1700, 900, 'Water table')
        wetz = keyed_value(t, wet_keys, -1700, 760, 'Wetting front')
        wave = nm(t, 'MULTIPLY', sep.outputs['X'], 2.7, -1500, 1200)
        wave = nm(t, 'SINE', wave, 0., -1350, 1200)
        wave = nm(t, 'MULTIPLY', wave, .022, -1200, 1200)
        zt = nm(t, 'ADD', table, wave, -1050, 1000)
        rel = nm(t, 'SUBTRACT', z, zt, -900, 1000)          # >0 above the table
        sat = node(t, 'ShaderNodeMapRange', -700, 1100, clamp=True, interpolation_type='SMOOTHSTEP')
        link(t, rel, sat, 'Value')
        sat.inputs['From Min'].default_value = -.006
        sat.inputs['From Max'].default_value = .006
        sat.inputs['To Min'].default_value = 1.
        sat.inputs['To Max'].default_value = 0.
        sat = sat.outputs[0]
        absr = nm(t, 'ABSOLUTE', rel, 0., -700, 900)
        line = node(t, 'ShaderNodeMapRange', -500, 900, clamp=True)
        link(t, absr, line, 'Value')
        line.inputs['From Min'].default_value = 0.
        line.inputs['From Max'].default_value = .022
        line.inputs['To Min'].default_value = 1.
        line.inputs['To Max'].default_value = 0.
        line = line.outputs[0]
        wr = nm(t, 'SUBTRACT', z, wetz, -900, 760)
        wet = node(t, 'ShaderNodeMapRange', -700, 760, clamp=True, interpolation_type='SMOOTHSTEP')
        link(t, wr, wet, 'Value')
        wet.inputs['From Min'].default_value = -.16
        wet.inputs['From Max'].default_value = 0.
        wet = wet.outputs[0]
        # Rain-wet soil darkens and turns glossy, with a faint cool line at the
        # wetting front so the infiltration reads (never a black void).
        darker = blend(t, src, '8E837B', wet, -450, 500, 'MULTIPLY')
        darker = blend(t, darker, 'D4D6DA', wet, -300, 500, 'MULTIPLY')
        wline = node(t, 'ShaderNodeMapRange', -500, 820, clamp=True)
        link(t, nm(t, 'ABSOLUTE', nm(t, 'ADD', wr, .03, -650, 820), 0., -580, 820), wline, 'Value')
        wline.inputs['From Min'].default_value = 0.
        wline.inputs['From Max'].default_value = .03
        wline.inputs['To Min'].default_value = 1.
        wline.inputs['To Max'].default_value = 0.
        wline = nm(t, 'MULTIPLY', wline.outputs[0], nm(t, 'SUBTRACT', 1., sat, -650, 860), -420, 840)
        darker = blend(t, darker, 'B9CDDD', nm(t, 'MULTIPLY', wline, .5, -350, 840), -200, 560)
        # Saturated ground: soil value and grain stay, under a blue-grey groundwater
        # hue (no flat navy card), plus slowly drifting pore-water veins.
        tint = nm(t, 'MULTIPLY', sat, .14, -450, 700)
        col = blend(t, darker, '2A84D8', tint, -150, 500)
        hue = nm(t, 'MULTIPLY', sat, .8, -450, 620)
        col = blend(t, col, '3C82BE', hue, -20, 500, 'COLOR')
        col = blend(t, col, '1B3550', nm(t, 'MULTIPLY', sat, .55, -150, 640), 30, 520, 'SCREEN')
        below = nm(t, 'MULTIPLY', nm(t, 'SUBTRACT', zt, z, -300, 1250), .08, -150, 1250)
        t.nodes[-1].use_clamp = True
        col = blend(t, col, '7088A6', nm(t, 'MULTIPLY', below, sat, 0, 1250), 60, 380, 'MULTIPLY')
        noise = node(t, 'ShaderNodeTexNoise', -900, 1500, noise_dimensions='4D')
        link(t, geo.outputs['Position'], noise, 'Vector')
        noise.inputs['Scale'].default_value = 1.6
        noise.inputs['Detail'].default_value = 3.
        drift = keyed_value(t, [(1, 0.), (400, 6.)], -1100, 1500, 'Pore drift')
        linear_node_keys(t, drift.node)
        link(t, drift, noise, 'W')
        vein = node(t, 'ShaderNodeMapRange', -500, 1500, clamp=True, interpolation_type='SMOOTHSTEP')
        link(t, nm(t, 'ABSOLUTE', nm(t, 'SUBTRACT', noise.outputs['Fac'], .5, -700, 1500), 0., -600, 1500), vein, 'Value')
        vein.inputs['From Min'].default_value = 0.
        vein.inputs['From Max'].default_value = .022
        vein.inputs['To Min'].default_value = 1.
        vein.inputs['To Max'].default_value = 0.
        pores = nm(t, 'MULTIPLY', vein.outputs[0], sat, -350, 1500)
        col = blend(t, col, '6CC8F4', nm(t, 'MULTIPLY', pores, .55, -250, 1500), 180, 400)
        link(t, col, p, 'Base Color')
        glow_col = blend(t, '2A8CE0', '7FE6FF', nm(t, 'MAXIMUM', line, pores, -250, 760), -150, 760)
        link(t, glow_col, p, 'Emission Color')
        e = nm(t, 'MULTIPLY', sat, .04, -300, 1000)
        e2 = nm(t, 'MULTIPLY', line, 2.6, -300, 1150)
        e3 = nm(t, 'MULTIPLY', pores, .55, -300, 1400)
        link(t, nm(t, 'ADD', nm(t, 'ADD', e, e2, -150, 1050), e3, -100, 1100), p, 'Emission Strength')
        r0 = p.inputs['Roughness'].default_value
        damp = nm(t, 'MAXIMUM', wet, sat, -450, 300)
        rough = blend(t, (r0, r0, r0, 1), (.32, .32, .32, 1), damp, -150, 250)
        sepr = node(t, 'ShaderNodeSeparateColor', 50, 250)
        link(t, rough, sepr)
        link(t, sepr.outputs[0], p, 'Roughness')


def seep_drops(st, start, end, table_keys, count=40, seed=9):
    """Rainwater percolating down through the section to meet the rising table."""
    st.group('13  GROUNDWATER')
    m = st.mat('Infiltration', '6FD0FF', .25, emission='2FA8FF', power=1.4)
    rng = Random(seed)
    for i in range(count):
        side = rng.choice((-1, 1))
        x = side*rng.uniform(3.7, 7.5) if rng.random() < .8 else rng.uniform(-2.8, 2.8)
        a = rng.uniform(start, end-30)
        b = a + rng.uniform(26, 40)
        z0 = -.25
        z1 = ramp_keys(table_keys, b)+.03
        if x > -3.4 and x < 3.4:
            z0 = floor_z(x)-.40
        if z1 > z0-.15:
            continue
        r = rng.uniform(.012, .02)
        ob = st.oval('Seep drop', (x, FRONT-.03, z0), (r*.8, r*.5, r*1.9), m, 2)
        ob.visible_shadow = False
        place(ob, [(a, (x, FRONT-.03, z0)), (b, (x+rng.uniform(-.05, .05), FRONT-.03, z1))])
        grow(ob, [(1, 0), (a-1, 0), (a+3, 1), (b-3, 1), (b, 0)])


# ---------------------------------------------------------------- pool water

def prism_obj(st, name, outline, y0, y1, mat):
    return st.prism(name, outline, y0, y1, mat)


def closed_box_grid(st, name, x0, x1, y0, y1, z0, z1, nx, ny, mats):
    """A closed box whose top is a fine grid (for ripple and vortex displacement).
    Slot 1 goes on the y0 face (the cut-away section), slot 0 elsewhere."""
    v = []
    top = lambda i, j: j*nx+i
    for j in range(ny):
        for i in range(nx):
            v.append((x0+(x1-x0)*i/(nx-1), y0+(y1-y0)*j/(ny-1), z1))
    off = len(v)
    for j in range(ny):
        for i in range(nx):
            v.append((x0+(x1-x0)*i/(nx-1), y0+(y1-y0)*j/(ny-1), z0))
    bot = lambda i, j: off+j*nx+i
    faces, slots = [], []
    for j in range(ny-1):
        for i in range(nx-1):
            faces.append((top(i, j), top(i+1, j), top(i+1, j+1), top(i, j+1)))
            slots.append(0)
            faces.append((bot(i, j+1), bot(i+1, j+1), bot(i+1, j), bot(i, j)))
            slots.append(0)
    for i in range(nx-1):   # front (y0) and back (y1)
        faces.append((bot(i, 0), bot(i+1, 0), top(i+1, 0), top(i, 0)))
        slots.append(1)
        faces.append((top(i, ny-1), top(i+1, ny-1), bot(i+1, ny-1), bot(i, ny-1)))
        slots.append(0)
    for j in range(ny-1):   # left and right
        faces.append((bot(0, j+1), bot(0, j), top(0, j), top(0, j+1)))
        slots.append(0)
        faces.append((bot(nx-1, j), bot(nx-1, j+1), top(nx-1, j+1), top(nx-1, j)))
        slots.append(0)
    ob = st.mesh(name, v, faces, mats, outward=True, smooth=True)
    ob.data.polygons.foreach_set('material_index', slots)
    vg = ob.vertex_groups.new(name='top')
    vg.add(list(range(off)), 1., 'REPLACE')
    return ob


def pool_water(st, level_keys, frames, vortex_keys=None, vortex_at=(2.30, -.33)):
    """Water held by the INNER profile. The body is a fine-topped box clipped by
    the pool interior, so draining reveals the true floor shape at every level."""
    st.group('06  WATER')
    top_mat = water_material(st)
    sheet = water_material(st, sheet=True)
    inner = offset(-.0035)
    cutter = st.prism('Pool interior • cutter', closed_prism_pts(inner, .6), FRONT-.05, 1.588, top_mat)
    cutter.hide_render = True
    cutter.display_type = 'WIRE'
    body = closed_box_grid(st, 'Pool water', -3.2, 3.2, FRONT, 1.75, -3.2, 0., 150, 70, [top_mat, sheet])
    body.visible_shadow = False
    for f, z in level_keys:
        body.location.z = z
        body.keyframe_insert('location', index=2, frame=f)
    # Moving ripples.
    rip = st.empty('Ripple drift', (0, 0, 0), parent=body)
    tex = bpy.data.textures.new('Storm chop', 'CLOUDS')
    tex.noise_scale = .32
    tex.noise_depth = 2
    d = body.modifiers.new('Chop', 'DISPLACE')
    d.texture = tex
    d.texture_coords = 'OBJECT'
    d.texture_coords_object = rip
    d.direction = 'Z'
    d.vertex_group = 'top'
    d.strength = .028
    d.mid_level = .5
    place(rip, [(1, (0, 0, 0)), (frames, (frames*.012, frames*.006, frames*.02))])
    linear_curves(rip)
    vortex = None
    if vortex_keys:
        vortex = st.empty('Vortex', (vortex_at[0], vortex_at[1], 0), parent=body)
        vortex.scale = (.62, .62, .62)
        vt = bpy.data.textures.new('Drain vortex', 'BLEND')
        vt.progression = 'QUADRATIC_SPHERE'
        vd = body.modifiers.new('Vortex', 'DISPLACE')
        vd.texture = vt
        vd.texture_coords = 'OBJECT'
        vd.texture_coords_object = vortex
        vd.direction = 'Z'
        vd.vertex_group = 'top'
        vd.mid_level = 0.
        for f, s in vortex_keys:
            vd.strength = s
            vd.keyframe_insert('strength', frame=f)
    bo = body.modifiers.new('Held by the shell', 'BOOLEAN')
    bo.operation = 'INTERSECT'
    bo.object = cutter
    bo.solver = 'EXACT'
    bo.material_mode = 'INDEX'
    return body, vortex


def vortex_foam(st, body, vortex_keys, at=(2.30, -.33)):
    """Spiral foam streaks that ride the drain funnel and spin."""
    st.group('06  WATER')
    foam = st.mat('Drain foam', 'E9FBFF', .3, emission='CFF6FF', power=.55)
    spin = st.empty('Foam spin', (at[0], at[1], 0), parent=body)
    arms = []
    for k in range(5):
        pts = []
        for i in range(40):
            u = i/39
            r = .56*(1-u)+.03
            a = k*tau/5 + 5.2*u
            # QUADRATIC_SPHERE profile, depth 1 at the centre
            depth = max(0., 1-r/.62)**2
            pts.append((r*cos(a), r*sin(a), -depth))
        ob = st.tube('Foam arm', pts, .0075, foam, parent=spin, resolution=1)
        ob.visible_shadow = False
        arms.append(ob)
    # Funnel depth scales the arms with the displacement strength.
    for f, s in vortex_keys:
        spin.scale = (1, 1, max(.0001, -s))
        spin.keyframe_insert('scale', frame=f)
    return spin


def rain_rings(st, body, start, end, count=70, seed=4, region=(-2.8, 2.8, -1.45, 1.4), late_region=None, late_from=None):
    """Raindrop rings on the water: each grows and dies in place."""
    st.group('06  WATER')
    m = st.mat('Rain ring', 'E4F8FF', .2, emission='D2F1FF', power=.6)
    rng = Random(seed)
    for i in range(count):
        ring = None
        f = start + (i*7.3) % (end-start)
        reg = late_region if (late_region and late_from and f >= late_from) else region
        x, y = rng.uniform(reg[0], reg[1]), rng.uniform(reg[2], reg[3])
        ring = st.ring('Rain ring', (x, y, .006), (0, 0, 1), .06, .0035, m, parent=body, segs=28)
        ring.visible_shadow = False
        keys = [(1, 0.)]
        # repeat this ring every ~22 frames at a new spot along the same slot
        t0 = f
        while t0 < end:
            keys += [(t0-.5, 0.), (t0, .25), (t0+9, 1.25), (t0+10, 0.)]
            t0 += 22
        for fr, s in keys:
            ring.scale = (s, s, 1)
            ring.keyframe_insert('scale', frame=fr)
        linear_curves(ring)


# ---------------------------------------------------------------- duck

def duck(st, name='Duck'):
    st.group('09  DUCK')
    root = make_duck(collection=st.collection, name=name)
    return root


# ---------------------------------------------------------------- arrows

def arrow_mesh(st, name, length, width, depth, mat, head=.42):
    """A chunky 3D arrow pointing +Z from its tail at the origin."""
    w, h = width*.5, length
    sw = w*.46
    hz = h*(1-head)
    xy = [(-sw, 0), (sw, 0), (sw, hz), (w, hz), (0, h), (-w, hz), (-sw, hz)]
    ob = st.prism(name, xy, -depth*.5, depth*.5, mat, min(width, depth)*.12)
    ob.visible_shadow = False
    return ob


def arrow_mat(st, kind):
    if kind == 'blue':
        return st.mat('Arrow • groundwater', '39C4FF', .3, emission='159AFF', power=.95)
    if kind == 'red':
        return st.mat('Arrow • weight', 'FF5A2E', .32, emission='FF3A12', power=.85)
    return st.mat('Arrow • tension', 'FFD23A', .3, emission='FFB800', power=.9)


def pop_in(obj, f, scale=1., out=None, settle=6):
    """Grow from nothing with a small overshoot; shrink out at `out`."""
    keys = [(1, 0.), (f-1, 0.), (f+4, scale*1.14), (f+4+settle, scale)]
    if out:
        keys += [(out, scale), (out+6, 0.)]
    base = obj.scale.copy()
    for fr, s in keys:
        obj.scale = base*max(.00001, s)
        obj.keyframe_insert('scale', frame=fr)


# ---------------------------------------------------------------- E10 additions
# New helpers only; the functions above keep their signatures for E11.

def set_linear(idblock):
    """Alias of linear_curves() for readability in shot modules."""
    linear_curves(idblock)


def storm_fill(st, power=1.):
    """Low, cool sky bounce so the yard reads under the slate deck."""
    st.group('01  SKY & LIGHT')
    fill = st.light('Storm • sky fill', 'AREA', 'C9DCF2', 260.*power, (-1.5, -6.5, 7.5), (.5, 0, -.6), 9.)
    fill.data.shape = 'DISK'
    return fill


def drain_pulses(st, routes, start, end, every=7, speed=9.5, kind='suction', stop=None):
    """Emissive slugs riding the viewer side of the suction runs, drain -> pad.

    routes: point lists from yard()['routes']; speed in frames per metre.
    stop: frame by which every slug still in a pipe has shrunk away (pump off)."""
    st.group('11  CUTAWAY PLUMBING')
    # Brighter than the pilot's pulses: they ride over blue, saturated soil.
    m = (st.mat('Drain pulse', 'BFF4FF', .24, emission='5FD8FF', power=3.2) if kind == 'suction'
         else st.mat('Return pulse', '63FFF1', .24, emission='16FDE3', power=1.28))
    made = []
    for k, pts in enumerate(routes):
        pts = [Vector(p) for p in pts]
        lengths = [(b-a).length for a, b in zip(pts, pts[1:])]
        f0 = start + k*3
        while f0 < end:
            slug = st.oval('Drain • flow', pts[0], (.058, .034, .052), m, 2)
            slug.visible_shadow = False
            keys, f = [], f0
            for i, p in enumerate(pts):
                keys.append((f, p+Vector((0, -.043, 0))))
                if i < len(lengths):
                    f += lengths[i]*speed
            place(slug, keys)
            linear_curves(slug)
            keys = [(1, 0.), (f0-1, 0.), (f0+2, 1.), (f-2, 1.), (f+1, 0.)]
            if stop is not None and f+1 > stop:
                keys = [k for k in keys if k[0] < stop-4] + [(stop-4, 1.), (stop, 0.)]
            grow(slug, keys)
            made.append(slug)
            f0 += every
    return made


def rain_sheets(st, frames, density_keys, seed=5, box=(-9, 9, FRONT+.02, 16), near=-6.2, top=9.,
                count=2600, pool_level_keys=None):
    """rain() with the near-camera streaks kept beyond y=near (no scratches
    across the lens), same material, wind slant and 30-frame loop."""
    st.group('12  RAIN')
    m = rain_material(st, density_keys, pool_level_keys)
    rng = Random(seed)
    span = 9.0
    loops = []
    for layer in range(2):
        b = Batch()
        x0, x1, y0, y1 = box
        for i in range(count):
            x = rng.uniform(x0, x1)
            y = rng.uniform(y0, y1) if rng.random() < .8 else rng.uniform(near, y0)
            z = rng.uniform(-.2, span) + layer*span
            L = rng.uniform(.22, .34)
            r = .0042 if y > -3 else .0055
            dx = -.05
            v = [(x+sx*r, y+sy*r, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            v += [(x+dx+sx*r*.4, y+sy*r*.4, z+L) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            b.add(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)])
        ob = b.build(st, 'Rain sheet %d' % layer, [m])
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False
        loops.append(ob)
    animate_rain(loops, frames, span=span)
    return loops


def rain_material(st, density_keys, pool_level_keys=None):
    """The 'Rain streak' shader of rain(): emissive, clipped below grade, keyed density.
    With pool_level_keys [(frame, z)] streaks over the pool fall to the water
    surface (or into the drained shell) instead of stopping at grade."""
    if 'Rain streak' in st.materials:
        return st.materials['Rain streak']
    m = st.mat('Rain streak', 'D9E8F7', .2, emission='C7DBF2', power=.85)
    t, p = tree_of(m)
    out = t.nodes.get('Material Output')
    geo = node(t, 'ShaderNodeNewGeometry', -900, 900)
    sep = node(t, 'ShaderNodeSeparateXYZ', -700, 900)
    link(t, geo.outputs['Position'], sep)
    thr = -.11
    if pool_level_keys:
        lev = keyed_value(t, pool_level_keys, -1100, 1100, 'Pool level')
        ax = nm(t, 'ABSOLUTE', sep.outputs['X'], 0., -900, 1200)
        inside = nm(t, 'LESS_THAN', ax, 2.99, -750, 1200)
        inside = nm(t, 'MULTIPLY', inside, nm(t, 'GREATER_THAN', sep.outputs['Y'], FRONT, -750, 1300), -600, 1200)
        inside = nm(t, 'MULTIPLY', inside, nm(t, 'LESS_THAN', sep.outputs['Y'], 1.59, -750, 1400), -450, 1200)
        thr = nm(t, 'ADD', -.11, nm(t, 'MULTIPLY', inside, nm(t, 'ADD', lev, .11, -900, 1000), -600, 1000), -500, 1000)
    ground = nm(t, 'GREATER_THAN', sep.outputs['Z'], thr, -500, 900)
    # Streaks between the lens and the section plane must not fall over the
    # cutaway: follow the view ray to y=FRONT and drop the streak if it lands below grade.
    inc = node(t, 'ShaderNodeSeparateXYZ', -1100, 1500)
    link(t, geo.outputs['Incoming'], inc)
    s = nm(t, 'DIVIDE', nm(t, 'SUBTRACT', FRONT, sep.outputs['Y'], -950, 1550), inc.outputs['Y'], -800, 1550)
    zhit = nm(t, 'ADD', sep.outputs['Z'], nm(t, 'MULTIPLY', s, inc.outputs['Z'], -650, 1550), -500, 1550)
    near = nm(t, 'LESS_THAN', sep.outputs['Y'], FRONT, -650, 1650)
    over_cut = nm(t, 'MULTIPLY', near, nm(t, 'LESS_THAN', zhit, -.02, -400, 1600), -300, 1600)
    ground = nm(t, 'MULTIPLY', ground, nm(t, 'SUBTRACT', 1., over_cut, -200, 1600), -150, 950)
    dens = keyed_value(t, density_keys, -700, 700, 'Density')
    alpha = nm(t, 'MULTIPLY', ground, dens, -300, 850)
    alpha = nm(t, 'MULTIPLY', alpha, .55, -150, 850)
    tr = node(t, 'ShaderNodeBsdfTransparent', 50, 650)
    mix = node(t, 'ShaderNodeMixShader', 400, 400)
    link(t, alpha, mix, 0)
    link(t, tr.outputs[0], mix, 1)
    link(t, p.outputs[0], mix, 2)
    link(t, mix.outputs[0], out, 'Surface')
    return m


def floor_splashes(st, start, end, count=60, seed=21, x_range=(-2.85, 2.85), y_range=(-1.45, 1.4)):
    """Raindrops landing on a drained floor: a bright tick and a ring that
    grows and dies where it hits. Floor height comes from basin.floor_z."""
    st.group('12  RAIN')
    m = st.mat('Floor splash', 'E4F8FF', .2, emission='D2F1FF', power=.7)
    rng = Random(seed)
    for i in range(count):
        x, y = rng.uniform(*x_range), rng.uniform(*y_range)
        z = floor_z(x) + .006
        ring = st.ring('Floor splash', (x, y, z), (0, 0, 1), .045, .003, m, segs=20)
        ring.visible_shadow = False
        keys = [(1, 0.)]
        t0 = start + rng.uniform(0, 16)
        while t0 < end:
            keys += [(t0-.5, 0.), (t0, .3), (t0+7, 1.2), (t0+8, 0.)]
            t0 += rng.uniform(14, 20)
        for fr, sc in keys:
            ring.scale = (sc, sc, 1)
            ring.keyframe_insert('scale', frame=fr)
        linear_curves(ring)


def lightning_bolt(st, frame, top, bottom_z, seed=3, width=.07, branches=3, halo=0.):
    """A jagged, branching bolt that shows on the flash frames of lightning():
    peak at `frame`, off for the dip, back for the restrike, then gone.
    halo > 0 wraps every stroke in a wider, faint glow tube (width*halo)."""
    st.group('01  SKY & LIGHT')
    m = st.mat('Lightning bolt', 'F4F8FF', .3, emission='CFE2FF', power=38.)
    glow = None
    if halo:
        glow = st.mat('Lightning halo', 'BFD6FF', .5, emission='9FC2FF', power=6.)
        gt, gp = tree_of(glow)
        gout = gt.nodes.get('Material Output')
        lw = node(gt, 'ShaderNodeLayerWeight', -500, 600)
        lw.inputs['Blend'].default_value = .5
        a = nm(gt, 'MULTIPLY', nm(gt, 'SUBTRACT', 1., lw.outputs['Facing'], -300, 600), .35, -150, 600)
        gtr = node(gt, 'ShaderNodeBsdfTransparent', 50, 650)
        gmix = node(gt, 'ShaderNodeMixShader', 400, 400)
        link(gt, a, gmix, 0)
        link(gt, gtr.outputs[0], gmix, 1)
        link(gt, gp.outputs[0], gmix, 2)
        link(gt, gmix.outputs[0], gout, 'Surface')
    rng = Random(seed)

    def walk(p, z_end, step, jitter, drift=0.):
        """Zig-zag leader: alternate sides each step, small fore-aft wander."""
        pts = [Vector(p)]
        side = rng.choice((-1, 1))
        while pts[-1].z > z_end:
            side = -side if rng.random() < .8 else side
            q = pts[-1] + Vector((side*rng.uniform(.25, 1.)*jitter + drift, rng.uniform(-.1, .1),
                                  -step*rng.uniform(.7, 1.25)))
            pts.append(q)
        return pts

    main = walk(top, bottom_z, .5, .32, rng.uniform(-.06, .06))
    parts = [st.tube('Bolt', main, width, m, resolution=1)]
    strokes = [(main, width)]
    for b in range(branches):
        i = rng.randrange(2, max(3, len(main)*2//3))
        side = rng.choice((-1, 1))
        pts = walk(main[i], main[i].z - rng.uniform(1., 2.2), .36, .2, side*rng.uniform(.18, .32))
        parts.append(st.tube('Bolt branch', pts, width*.55, m, resolution=1))
        strokes.append((pts, width*.55))
    if glow:
        for pts, w in strokes:
            parts.append(st.tube('Bolt glow', pts, w*halo, glow, resolution=3))
    for ob in parts:
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False
        hide_keys(ob, [(1, True), (frame, False), (frame+2, True), (frame+3, False), (frame+5, True)])
        for fc in fcurves_of(ob.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
    return parts


# ---------------------------------------------------------------- E10 review additions

def infiltration(st, start, end, table_keys, wet_keys, count=90, seed=31,
                 xs=((-7.4, -3.45), (3.45, 7.4)), size=(.038, .05)):
    """Rain soaking INTO the yard: bright drops leave the lawn (z ~0) on the
    section face and sink to the wetting front / water table. Larger and
    brighter than seep_drops() so the infiltration reads in a wide frame."""
    st.group('13  GROUNDWATER')
    m = st.mat('Infiltration • rain', '9BE2FF', .22, emission='3DB8FF', power=2.6)
    rng = Random(seed)
    made = []
    for i in range(count):
        lo, hi = xs[rng.randrange(len(xs))]
        x = rng.uniform(lo, hi)
        a = start + (end-start)*i/count + rng.uniform(-2, 2)
        dur = rng.uniform(20, 30)
        b = a + dur
        z0 = -.06
        # each drop stops where the water already is: the table, or a little past the front
        z1 = max(ramp_keys(table_keys, b)+.04, ramp_keys(wet_keys, b)-rng.uniform(.3, 1.2))
        if z1 > z0-.35:
            z1 = z0-.35
        r = rng.uniform(*size)
        ob = st.oval('Infiltration drop', (x, FRONT-.04, z0), (r*.8, r*.45, r*1.9), m, 2)
        ob.visible_shadow = False
        place(ob, [(a, (x, FRONT-.04, z0)), (b, (x+rng.uniform(-.06, .06), FRONT-.04, z1))])
        for fc in fcurves_of(ob.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
        grow(ob, [(1, 0), (a-1, 0), (a+3, 1), (b-4, 1), (b, 0)])
        made.append(ob)
    return made


def drain_extent(st, body, at, radius_keys, seed=17):
    """Second INTERSECT on the water body: an irregular puddle outline centred
    on the main drain. Shrinking it (radius_keys [(frame, r)]) makes the last
    water run off the floor toward the grate instead of vanishing at once."""
    st.group('06  WATER')
    rng = Random(seed)
    n = 44
    pts = []
    for i in range(n):
        a = tau*i/n
        r = 1 + .09*sin(3*a+.7) + .06*sin(5*a+2.1) + rng.uniform(-.025, .025)
        pts.append((r*cos(a), r*sin(a)))
    v = [(x, y, z) for z in (-4., 1.2) for x, y in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))] + \
            [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    ob = st.mesh('Last puddle • extent', v, faces, outward=True)
    ob.location = (at[0], at[1], 0)
    ob.hide_render = True
    ob.display_type = 'WIRE'
    for f, r in radius_keys:
        ob.scale = (max(.002, r), max(.002, r), 1)
        ob.keyframe_insert('scale', frame=f)
    bo = body.modifiers.new('Last puddle', 'BOOLEAN')
    bo.operation = 'INTERSECT'
    bo.object = ob
    bo.solver = 'EXACT'
    bo.material_mode = 'INDEX'
    return ob


def wet_film(st, level_keys, dry_keys, radius_keys, fade_keys, at=(2.30, -.33), deep_x=1.8):
    """Wet, glossy plaster left behind by the falling water. A thin sheet on the
    floor profile; the shader shows it only where the floor is above the water,
    lets the shallow/slope film dry back as a front (dry_keys: x of the front)
    and the deep floor dry radially around the drain (radius_keys)."""
    st.group('06  WATER')
    m = st.mat('Wet plaster film', '56636D', .07, coat=.4)
    t, p = tree_of(m)
    out = t.nodes.get('Material Output')
    geo = node(t, 'ShaderNodeNewGeometry', -1500, 600)
    sep = node(t, 'ShaderNodeSeparateXYZ', -1300, 600)
    link(t, geo.outputs['Position'], sep)
    lev = keyed_value(t, level_keys, -1300, 900, 'Water level')
    linear_node_keys(t, lev.node)
    exposed = node(t, 'ShaderNodeMapRange', -900, 900, clamp=True)
    link(t, nm(t, 'SUBTRACT', sep.outputs['Z'], lev, -1100, 900), exposed, 'Value')
    exposed.inputs['From Min'].default_value = -.004
    exposed.inputs['From Max'].default_value = .004
    dryx = keyed_value(t, dry_keys, -1300, 400, 'Dry front')
    front = node(t, 'ShaderNodeMapRange', -900, 400, clamp=True, interpolation_type='SMOOTHSTEP')
    link(t, nm(t, 'SUBTRACT', sep.outputs['X'], dryx, -1100, 400), front, 'Value')
    front.inputs['From Min'].default_value = -.05
    front.inputs['From Max'].default_value = .45
    shallow = nm(t, 'LESS_THAN', sep.outputs['X'], deep_x, -1100, 250)
    front = nm(t, 'MULTIPLY', front.outputs[0], shallow, -750, 350)
    dx = nm(t, 'SUBTRACT', sep.outputs['X'], at[0], -1300, 100)
    dy = nm(t, 'SUBTRACT', sep.outputs['Y'], at[1], -1300, 0)
    dist = nm(t, 'SQRT', nm(t, 'ADD', nm(t, 'MULTIPLY', dx, dx, -1150, 100), nm(t, 'MULTIPLY', dy, dy, -1150, 0), -1000, 50), 0., -900, 50)
    rad = keyed_value(t, radius_keys, -1100, -150, 'Wet radius')
    radial = node(t, 'ShaderNodeMapRange', -700, 50, clamp=True, interpolation_type='SMOOTHSTEP')
    link(t, nm(t, 'SUBTRACT', dist, rad, -800, 0), radial, 'Value')
    radial.inputs['From Min'].default_value = 0.
    radial.inputs['From Max'].default_value = .4
    radial.inputs['To Min'].default_value = 1.
    radial.inputs['To Max'].default_value = 0.
    deep = node(t, 'ShaderNodeMapRange', -700, -150, clamp=True)
    link(t, sep.outputs['X'], deep, 'Value')
    deep.inputs['From Min'].default_value = deep_x-.12
    deep.inputs['From Max'].default_value = deep_x+.02
    radial = nm(t, 'MULTIPLY', radial.outputs[0], deep.outputs[0], -550, 0)
    wet = nm(t, 'MAXIMUM', front, radial, -450, 300)
    fade = keyed_value(t, fade_keys, -600, 600, 'Fade')
    wet = nm(t, 'MULTIPLY', nm(t, 'MULTIPLY', wet, exposed.outputs[0], -300, 400), fade, -150, 400)
    tr = node(t, 'ShaderNodeBsdfTransparent', 50, 650)
    mix = node(t, 'ShaderNodeMixShader', 400, 400)
    link(t, nm(t, 'MULTIPLY', wet, .62, 0, 400), mix, 0)
    link(t, tr.outputs[0], mix, 1)
    link(t, p.outputs[0], mix, 2)
    link(t, mix.outputs[0], out, 'Surface')
    floor = [(x, z) for x, z in BED if -2.86 <= x <= 2.86]
    v, faces = [], []
    y0, y1 = FRONT+.003, 1.584
    for x, z in floor:
        v += [(x, y0, z+.0035), (x, y1, z+.0035)]
    for i in range(len(floor)-1):
        a = 2*i
        faces.append((a, a+2, a+3, a+1))
    ob = st.mesh('Wet floor film', v, faces, m)
    ob.visible_shadow = False
    return ob


def water_rings(st, body, start, end, region, count=70, seed=4, every=22):
    """Raindrop rings on the water body that only spawn where water still is.
    region(f) -> ('box', x0, x1, y0, y1) | ('disc', cx, cy, r) | None.
    Each ring object respawns every ~`every` frames at a new spot (constant
    location keys), grows and dies in place."""
    st.group('06  WATER')
    m = st.mat('Rain ring', 'E4F8FF', .2, emission='D2F1FF', power=.6)
    rng = Random(seed)
    for i in range(count):
        ring = st.ring('Rain ring', (0, 0, .006), (0, 0, 1), .06, .0035, m, parent=body, segs=28)
        ring.visible_shadow = False
        skeys, lkeys = [(1, 0.)], []
        t0 = start + (i*7.3) % every + rng.uniform(0, every*.4)
        while t0 < end:
            reg = region(t0)
            if reg:
                if reg[0] == 'box':
                    x, y = rng.uniform(reg[1], reg[2]), rng.uniform(reg[3], reg[4])
                else:
                    a, rr = rng.uniform(0, tau), reg[3]*rng.uniform(0, .85)**.5
                    x, y = reg[1]+rr*cos(a), reg[2]+rr*sin(a)
                lkeys.append((t0-1, (x, y, .006)))
                skeys += [(t0-.5, 0.), (t0, .25), (t0+9, 1.25), (t0+10, 0.)]
            t0 += every + rng.uniform(-3, 3)
        for fr, s in skeys:
            ring.scale = (s, s, 1)
            ring.keyframe_insert('scale', frame=fr)
        linear_curves(ring)
        for fr, loc in lkeys:
            ring.location = loc
            ring.keyframe_insert('location', frame=fr)
        if lkeys:
            for fc in fcurves_of(ring.animation_data.action):
                if fc.data_path == 'location':
                    for k in fc.keyframe_points:
                        k.interpolation = 'CONSTANT'
