"""Helpers for the 'care' shots: E07 green_swamp, E08 skimmer_filter, E09 return_jets.

All three shots share one finished pool, one water body whose clarity ('murk',
0 = clean blue, 1 = green soup) and level are keyed, a deterministic set of
floating leaves, the goggled duck and the filtration hardware. Shared modules are
only imported, never modified; variants live here.
"""
from math import cos, sin, pi, tau, exp, radians, atan2
from random import Random

import bpy
from mathutils import Vector, Euler

from engine.studio import (Batch, blend, link, nm, node, param, place, orient, grow, ramp, rgb,
                    tree_of, bend_path, aim)
from landscape import light_set, garden, icosphere
from basin import substrate, shell, finish, fittings, floor_z, BED, INNER
from water import SURFACE, FRONT, turbulence, wake
from duck import make_duck
from equipment import make_equipment

PAD = Vector((4.46, 1.20, .01))
SKIMMER = Vector((1.11, 1.53, SURFACE))
DRAINS = [(1.45, -.33), (2.30, -.33)]
RETURNS = [(-2.55, 1.545, -.412), (.14, 1.545, -.412), (2.47, 1.545, -.412)]
SIDE_RETURN = Vector((-2.944, -.95, -.484))
CUT_Y = -1.676           # plane of the projected (schematic) cutaway plumbing


# ----------------------------------------------------------------------------- easing

def smooth(u):
    u = max(0., min(1., u))
    return u * u * (3 - 2 * u)


def ease_out(u, p=3):
    u = max(0., min(1., u))
    return 1 - (1 - u) ** p


def ease_in(u, p=2):
    u = max(0., min(1., u))
    return u ** p


def lerp(a, b, u):
    return a + (b - a) * u


def lerpv(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def sample(keys, f):
    """Piecewise smoothstep through [(frame, value)]."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            return lerp(v0, v1, smooth((f - f0) / max(1e-6, f1 - f0)))
    return keys[-1][1]


def linear_keys(obj_or_fcurves):
    """Switch the keys of an animated ID (or its action) to linear interpolation."""
    ad = getattr(obj_or_fcurves, 'animation_data', None)
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'


def _fcurves(action):
    if hasattr(action, 'fcurves') and len(getattr(action, 'fcurves', [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_interp(idblock, mode='LINEAR'):
    ad = getattr(idblock, 'animation_data', None)
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points:
                k.interpolation = mode


def key_hidden(obj, keys):
    """keys: [(frame, hidden)] with constant interpolation."""
    for f, h in keys:
        obj.hide_render = h
        obj.hide_viewport = h
        obj.keyframe_insert('hide_render', frame=f)
        obj.keyframe_insert('hide_viewport', frame=f)
    set_interp(obj, 'CONSTANT')


# ----------------------------------------------------------------------------- yard

def yard(st, pad=True):
    """Daylight yard, soil cutaway, finished shell, tile, coping and fittings."""
    light_set(st)
    garden(st)
    substrate(st)
    quartz = shell(st)
    finish(st)
    fittings(st)
    eq = None
    if pad:
        st.group('10  FILTRATION')
        eq = make_equipment(collection=st.collection)
        eq.location = PAD
    return quartz, eq


def clouds(keys):
    ob = bpy.data.objects.get('Sculpted cumulus')
    if ob:
        for f, dx in keys:
            ob.location.x = dx
            ob.keyframe_insert('location', index=0, frame=f)
        set_interp(ob, 'LINEAR')
    return ob


def world_nodes():
    t = bpy.context.scene.world.node_tree
    bgs = [n for n in t.nodes if n.type == 'BACKGROUND']
    return bgs


# ----------------------------------------------------------------------------- water

def _value(t, name, x, y, keys):
    v = node(t, 'ShaderNodeValue', x, y)
    v.label = name
    v.name = name
    if keys:
        param(v.outputs[0], keys)
    else:
        v.outputs[0].default_value = 0.
    return v.outputs[0]


def _mask_mix(t, shader, mask, x, y):
    """Mix a shader with a perfectly clear transparent BSDF by a 0/1 mask."""
    clear = node(t, 'ShaderNodeBsdfTransparent', x - 220, y + 160)
    clear.inputs[0].default_value = (1, 1, 1, 1)
    mx = node(t, 'ShaderNodeMixShader', x, y)
    link(t, mask, mx, 0)
    link(t, clear.outputs[0], mx, 1)
    link(t, shader, mx, 2)
    return mx.outputs[0]


def _floor_mask(t, pos, x, y):
    """1 where world z is above the pool floor (x-dependent), else 0."""
    sep = node(t, 'ShaderNodeSeparateXYZ', x - 800, y)
    link(t, pos, sep)
    u = nm(t, 'MULTIPLY_ADD', sep.outputs['X'], .5, x - 600, y)
    # MULTIPLY_ADD has three inputs: X*.5 + .1
    nd = t.nodes[-1]
    nd.inputs[2].default_value = .1
    nd.use_clamp = True
    fz = nm(t, 'SUBTRACT', -1.1, u, x - 400, y)
    d = nm(t, 'SUBTRACT', sep.outputs['Z'], fz, x - 250, y)
    return nm(t, 'GREATER_THAN', d, .004, x - 100, y)


def top_material(st, murk_keys, scum=True):
    m = st.mat('Water • care surface', '028EBD', .084, coat=.11)
    t, p = tree_of(m)
    pos = node(t, 'ShaderNodeNewGeometry', -1900, 500).outputs['Position']
    murk = _value(t, 'Murk', -1500, 900, murk_keys)
    n = turbulence(t, pos, 2.85, -1460, 530, 2.75)
    bump = node(t, 'ShaderNodeBump', -450, -150)
    bump.inputs['Strength'].default_value = .24
    bump.inputs['Distance'].default_value = .049
    link(t, n.outputs[0], bump, 'Height')
    link(t, bump.outputs[0], p, 'Normal')
    p.inputs['IOR'].default_value = 1.333
    p.inputs['Metallic'].default_value = .23
    clean = ramp(t, n.outputs[0], [(.18, '00689B'), (.52, '008EC6'), (.87, '29D8E7')], -1150, 580)
    soup = ramp(t, n.outputs[0], [(.18, '2F4A12'), (.52, '4D6E1B'), (.87, '86A034')], -1150, 330)
    col = blend(t, clean, soup, murk, -850, 450)
    rough = nm(t, 'MULTIPLY', murk, .25, -850, 120)
    if scum:
        # Floating algae mats: a noise field whose coverage widens with murk.
        sn = node(t, 'ShaderNodeTexNoise', -1460, 120)
        link(t, pos, sn, 'Vector')
        sn.inputs['Scale'].default_value = 1.35
        sn.inputs['Detail'].default_value = 6.
        sn.inputs['Roughness'].default_value = .62
        sn.inputs['Distortion'].default_value = .35
        thr = nm(t, 'MULTIPLY_ADD', murk, -.24, -1200, 40)
        t.nodes[-1].inputs[2].default_value = .80
        d = nm(t, 'SUBTRACT', sn.outputs[0], thr, -1050, 80)
        mask = nm(t, 'MULTIPLY', d, 14., -900, 80)
        t.nodes[-1].use_clamp = True
        spots = node(t, 'ShaderNodeTexNoise', -1460, -120)
        link(t, pos, spots, 'Vector')
        spots.inputs['Scale'].default_value = 9.
        scum_col = ramp(t, spots.outputs[0], [(.3, '6E8A26'), (.55, '9DB03E'), (.75, 'C2C46A')], -1150, -60)
        col = blend(t, col, scum_col, mask, -650, 380)
        rough = nm(t, 'ADD', rough, nm(t, 'MULTIPLY', mask, .55, -700, 20), -560, 60)
    link(t, nm(t, 'ADD', rough, .084, -420, 100), p, 'Roughness')
    link(t, col, p, 'Base Color')
    link(t, col, p, 'Emission Color')
    p.inputs['Emission Strength'].default_value = .10
    link(t, nm(t, 'MULTIPLY', nm(t, 'SUBTRACT', 1., murk, -700, -260), .29, -560, -260), p, 'Transmission Weight')
    out = t.nodes.get('Material Output')
    out.location = (1100, 240)
    tr = node(t, 'ShaderNodeBsdfTransparent', 55, 595)
    tr.inputs[0].default_value = rgb('8DE1FE')
    shader = node(t, 'ShaderNodeMixShader', 480, 340)
    fresnel = node(t, 'ShaderNodeFresnel', -486, 905)
    fresnel.inputs[0].default_value = 1.333
    link(t, bump.outputs[0], fresnel, 'Normal')
    frac = nm(t, 'MULTIPLY_ADD', fresnel.outputs[0], .65, -194, 810)
    t.nodes[-1].inputs[2].default_value = .67
    fac = nm(t, 'ADD', frac, nm(t, 'MULTIPLY', murk, .6, -60, 900), 30, 850)
    link(t, fac, shader)
    link(t, tr.outputs[0], shader, 1)
    link(t, p.outputs[0], shader, 2)
    final = _mask_mix(t, shader.outputs[0], _floor_mask(t, pos, 700, 700), 900, 340)
    link(t, final, out, 'Surface')
    return m


def section_material(st, murk_keys, level_keys):
    m = st.mat('Water • care section', '028EBD', .37)
    t, p = tree_of(m)
    pos = node(t, 'ShaderNodeNewGeometry', -1710, 500).outputs['Position']
    murk = _value(t, 'Murk', -1500, 900, murk_keys)
    level = _value(t, 'Level', -1500, 1000, level_keys)
    n = turbulence(t, pos, 2.85, -1460, 530, 2.75)
    split = node(t, 'ShaderNodeSeparateXYZ', -1410, 40)
    link(t, pos, split)
    depth = nm(t, 'MULTIPLY', nm(t, 'SUBTRACT', level, split.outputs['Z'], -1250, 40), .47, -1150, 40)
    glints = nm(t, 'MULTIPLY', n.outputs[0], .055, -1140, 260)
    d = nm(t, 'ADD', depth, glints, -920, 100)
    d = nm(t, 'ADD', d, .02, -880, 100)
    clean = ramp(t, d, [(.075, '20E3F2'), (.24, '00A9E2'), (.78, '0059A3'), (1., '042759')], -710, 370)
    soup = ramp(t, d, [(.03, 'A3BC52'), (.2, '6F9433'), (.7, '355E22'), (1., '1A3417')], -710, 120)
    col = blend(t, clean, soup, murk, -420, 300)
    link(t, col, p, 'Base Color')
    link(t, col, p, 'Emission Color')
    link(t, nm(t, 'MULTIPLY_ADD', murk, -.12, -420, 0), p, 'Emission Strength')
    t.nodes[-1].inputs[2].default_value = .31
    p.inputs['Specular IOR Level'].default_value = .09
    out = t.nodes.get('Material Output')
    out.location = (1100, 240)
    tr = node(t, 'ShaderNodeBsdfTransparent', 55, 595)
    tr.inputs[0].default_value = rgb('70D1F9')
    shader = node(t, 'ShaderNodeMixShader', 480, 340)
    link(t, nm(t, 'MULTIPLY_ADD', murk, .43, 200, 500), shader)
    t.nodes[-1].inputs[2].default_value = .47
    link(t, tr.outputs[0], shader, 1)
    link(t, p.outputs[0], shader, 2)
    below = nm(t, 'LESS_THAN', split.outputs['Z'], level, 600, 700)
    link(t, _mask_mix(t, shader.outputs[0], below, 900, 340), out, 'Surface')
    return m


def algae_on_plaster(st, quartz, murk_keys):
    """Green film over the submerged plaster, and caustics fade as water clouds."""
    t, p = tree_of(quartz)
    murk = _value(t, 'Murk', -900, 900, murk_keys)
    src = p.inputs['Base Color'].links[0].from_socket
    pos = node(t, 'ShaderNodeNewGeometry', -1300, 1100).outputs['Position']
    blot = node(t, 'ShaderNodeTexNoise', -1100, 1100)
    link(t, pos, blot, 'Vector')
    blot.inputs['Scale'].default_value = 3.2
    blot.inputs['Detail'].default_value = 5.
    film = ramp(t, blot.outputs[0], [(.35, '5E7F2C'), (.6, '7F9A3A'), (.8, '4C6B25')], -800, 1100)
    amt = nm(t, 'MULTIPLY', murk, .78, -600, 900)
    link(t, blend(t, src, film, amt, -100, 700), p, 'Base Color')
    em = nm(t, 'MULTIPLY_ADD', murk, -.25, -100, 500)
    t.nodes[-1].inputs[2].default_value = .29
    link(t, em, p, 'Emission Strength')


def ripple_height(x, y, phase):
    wave = .0036 * sin(9 * x + 4 * y + phase) * cos(5.5 * y + phase)
    wave += .0044 * sin(9.6 * y + 8.3 * x + 1.1 + phase) * sin(7.7 * x - 3.5 * y - phase)
    wave += .0028 * cos(21 * y + 6 * x + 1.28 * phase) * cos(8 * y - 9 * x + phase)
    return wave


def pool_water(st, level_keys, murk_keys, frames, quartz=None, t0=None):
    """Rippling surface that rides on 'Fill height', plus a cut face masked below the level.

    level_keys: [(frame, z)] absolute water surface height; murk_keys: [(frame, 0..1)].
    t0: care-sequence time of local frame 0 (E07 = None/0, E08 = 143, E09 = 348). The ripple
    phase cycle and the noise drift continue across the cuts instead of restarting.
    """
    st.group('06  WATER')
    root = st.empty('Fill height')
    for f, z in level_keys:
        root.location = (0, 0, z)
        root.keyframe_insert('location', index=2, frame=f)
    top_mat = top_material(st, murk_keys)
    sec_keys = [(f, z + (.03 if z >= SURFACE - 1e-4 else .002)) for f, z in level_keys]
    front_mat = section_material(st, murk_keys, sec_keys)
    nx, ny = 157, 81
    y0, y1 = FRONT, 1.59
    xy = [(-2.998 + 5.996 * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1)) for j in range(ny) for i in range(nx)]
    pts = [(x, y, ripple_height(x, y, 0)) for x, y in xy]
    quads = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(ny - 1) for i in range(nx - 1)]
    top = st.mesh('Ripples', pts, quads, top_mat, smooth=True, parent=root)
    top.visible_shadow = False
    win = [(x, y0, z0 - .003) for x, z0 in BED] + [(x, y, SURFACE + z) for x, y, z in reversed(pts[:nx])]
    front = st.mesh('Water cross-section', win, [tuple(range(len(win)))], front_mat)
    front.visible_shadow = False
    for obj, base in ((top, 0.), (front, SURFACE)):
        obj.shape_key_add(name='Still')
        for j in range(1, 4):
            key = obj.shape_key_add(name='Phase %d' % j, from_mix=False)
            for i, kp in enumerate(key.data):
                if obj == front and i < len(BED):
                    continue
                kp.co.z = base + ripple_height(kp.co.x, kp.co.y, tau * j / 4)
            if t0 is None:
                for f in range(1, frames + 10, 8):
                    key.value = float(((f - 1) // 8) % 4 == j)
                    key.keyframe_insert('value', frame=f)
            else:
                for k in range((t0 - 8) // 8, (t0 + frames + 18) // 8 + 1):
                    f = 1 + 8 * k - t0
                    if -8 <= f <= frames + 10:
                        key.value = float(k % 4 == j)
                        key.keyframe_insert('value', frame=f)
    if t0 is not None:
        # Continue the 4D noise drift of water.turbulence (.22 -> 2.75 over 300 frames).
        for m in (top_mat, front_mat):
            ad = m.node_tree.animation_data
            for fc in (_fcurves(ad.action) if ad and ad.action else []):
                if not fc.data_path.endswith('default_value') or 'Noise' not in fc.data_path:
                    continue
                pts = fc.keyframe_points
                if len(pts) != 2:
                    continue
                for kp, f in zip(pts, (1, frames + 10)):
                    kp.co = (f, .22 + 2.53 * (f - 1 + t0) / 300.)
                    kp.interpolation = 'LINEAR'
                fc.update()
    if quartz is not None:
        algae_on_plaster(st, quartz, murk_keys)
    return root, top, front


# ----------------------------------------------------------------------------- particles in the cut

def algae_flecks(st, murk_at, count=150, seed=71, lifetime=None):
    """Suspended algae just behind the water cut face. murk_at(frame)->0..1 sets how many show.

    Each fleck has a threshold; it grows in when murk passes it and shrinks out when murk drops
    below it. lifetime(frame) can override with explicit keys.
    """
    rng = Random(seed)
    mats = [st.mat('Algae ' + c, c, .8, emission=c, power=.06) for c in ('5F8A27', '87A63A', '3F6A20', 'A5B54C')]
    v, f = icosphere(1)
    obs = []
    for i in range(count):
        x = rng.uniform(-2.9, 2.9)
        z = rng.uniform(floor_z(x) + .06, SURFACE - .05)
        y = FRONT + rng.uniform(.03, .2)
        r = rng.uniform(.006, .02)
        ob = st.oval('Algae fleck', (x, y, z), (r, r * .7, r * .8), mats[i % 4], 1)
        ob.visible_shadow = False
        obs.append((ob, rng.random(), (x, y, z), rng.uniform(0, tau)))
    return obs


# ----------------------------------------------------------------------------- leaves

def leaf_mesh(st, name, color, length=.11):
    """A pointed, slightly cupped leaf with a stem, lying in XY along +X (origin at centre)."""
    mat = st.mat('Leaf ' + color, color, .62)
    n = 10
    verts, faces = [], []
    for i in range(n + 1):
        u = i / n
        x = (u - .5) * length
        w = .3 * length * sin(pi * u) ** .75 * (1 - .2 * u) + 1e-4
        arch = .05 * length * sin(pi * u)
        for s in (-1, 0, 1):
            verts.append((x, s * w, arch + .06 * length * abs(s) - (.012 * length if s == 0 else 0)))
    for i in range(n):
        a = i * 3
        faces.append((a, a + 3, a + 4, a + 1))
        faces.append((a + 1, a + 4, a + 5, a + 2))
    # stem
    k = len(verts)
    sx = -length * .5
    verts += [(sx, -.0025, 0), (sx - .3 * length, -.0015, .02 * length), (sx - .3 * length, .0015, .02 * length), (sx, .0025, 0)]
    faces.append((k, k + 1, k + 2, k + 3))
    ob = st.mesh(name, verts, faces, [mat], smooth=True)
    sol = ob.modifiers.new('Thickness', 'SOLIDIFY')
    sol.thickness = .0025
    return ob


LEAF_COLORS = ['7B8D2C', 'A8862E', '8E5B2A', '5F7D2B', 'BE9A3A', '9C6E2C']


def leaf_plan(count=26, seed=4040):
    """Deterministic resting places of leaves on the green pool (shared by E07/E08)."""
    rng = Random(seed)
    out = []
    for i in range(count):
        # Leaves favour the back half and the right, where the skimmer pulls.
        x = rng.uniform(-2.6, 2.7)
        y = rng.uniform(-1.25, 1.35)
        out.append(dict(x=x, y=y, rot=rng.uniform(0, 360), size=rng.uniform(.8, 1.35),
                        color=LEAF_COLORS[i % len(LEAF_COLORS)], land=60 + int(i * 2.4) + rng.randint(-3, 3),
                        sway=rng.uniform(0, tau), tilt=rng.uniform(-8, 8)))
    return out


# ----------------------------------------------------------------------------- duck

def duck(st, root_keys, body_keys=None, name='Duck', wake_on=True):
    """root_keys: [(frame, (x,y,z), yaw_deg)] ; body_keys [(frame,(rx,ry,rz))] local wobble."""
    st.group('09  DUCK')
    root = st.empty(name + ' • drift')
    body = make_duck(collection=st.collection, name=name)
    body.parent = root
    if wake_on:
        wake(st, root)
    for f, p, yaw in root_keys:
        root.location = p
        root.rotation_euler = (0, 0, radians(yaw))
        root.keyframe_insert('location', frame=f)
        root.keyframe_insert('rotation_euler', frame=f)
    if body_keys:
        for f, r in body_keys:
            body.rotation_euler = tuple(map(radians, r))
            body.keyframe_insert('rotation_euler', frame=f)
    return root, body


def bob(frames, amp=.006, rate=.167, rock=(2.9, 3.8)):
    """Floating wobble for the duck body (local)."""
    loc = [(k, (0, 0, amp * sin(k * rate) + .5 * amp * sin(.09 * k))) for k in frames]
    rot = [(k, (rock[0] * sin(.187 * k), rock[1] * cos(.121 * k), 0)) for k in frames]
    return loc, rot


# ----------------------------------------------------------------------------- arrows / flow marks

def arrow_mesh(st, name, length, width, mat, depth=.035, head=.42):
    """A chunky flat arrow pointing along +X, lying in the XZ plane, extruded along Y."""
    w = width / 2
    h = length * head
    body = length - h
    xy = [(0, -w * .5), (body, -w * .5), (body, -w), (length, 0), (body, w), (body, w * .5), (0, w * .5)]
    ob = st.prism(name, xy, -depth / 2, depth / 2, mat, min(.012, width * .08))
    ob.visible_shadow = False
    return ob


def curved_arrow(st, name, center, radius, a0, a1, width, mat, axis='Z', thickness=.03, segs=40):
    """A bent arrow along a circular arc in the plane normal to `axis` (local), head at a1."""
    head_len = min(abs(a1 - a0) * .3, 1.6 * width / max(radius, 1e-3))
    sgn = 1 if a1 > a0 else -1
    body_end = a1 - sgn * head_len
    verts, faces = [], []
    def P(a, r, z):
        if axis == 'Z':
            return (r * cos(a), r * sin(a), z)
        if axis == 'Y':
            return (r * cos(a), z, r * sin(a))
        return (z, r * cos(a), r * sin(a))
    hw = width * .25
    rows = []
    for i in range(segs + 1):
        a = a0 + (body_end - a0) * i / segs
        rows.append([P(a, radius - hw, -thickness / 2), P(a, radius + hw, -thickness / 2),
                     P(a, radius + hw, thickness / 2), P(a, radius - hw, thickness / 2)])
    hs = 10
    for i in range(hs + 1):
        a = body_end + (a1 - body_end) * i / hs
        ww = width * .5 * (1 - i / hs) + 1e-4
        rows.append([P(a, radius - ww, -thickness / 2), P(a, radius + ww, -thickness / 2),
                     P(a, radius + ww, thickness / 2), P(a, radius - ww, thickness / 2)])
    for r in rows:
        verts.extend(r)
    n = len(rows)
    for i in range(n - 1):
        a, b = i * 4, (i + 1) * 4
        for k in range(4):
            faces.append((a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4))
    faces.append((3, 2, 1, 0))
    faces.append(tuple(4 * (n - 1) + k for k in range(4)))
    ob = st.mesh(name, verts, faces, mat, outward=True)
    ob.location = center
    ob.visible_shadow = False
    return ob


def glow_mat(st, name, color, power=1.1, emission=None):
    return st.mat(name, color, .3, emission=emission or color, power=power)


# ============================================================================= E08 / E09
# Care-sequence time. E07 ends at its frame 143; E08 local f is care time g = f, E09 local f is
# g = 205 + f. Everything that must continue across the E08 -> E09 cut (flow dashes, floating
# debris, the duck) is written as a function of g so both shots evaluate the same motion.
E08_FRAMES = 205
E09_START = E08_FRAMES

PIPE_Y = CUT_Y
PIPE_R = .042
PAD_PIPE_Y = -.036            # viewing side of the 2in pad pipes, relative to the pad root
MOUTH = Vector((1.11, 1.525, SURFACE))     # skimmer weir opening on the back wall
PUMP_ON = 96                               # E08 pump_spinup (care time)
RETURN_FRONT = (138., E09_START + 21.)     # filtered water leaves the filter / reaches the jets


def stub_points(pad):
    base = pad.location
    s = base + Vector((*pad["suction_stub"][:2], pad["stub_bottom_z"]))
    r = base + Vector((*pad["return_stub"][:2], pad["stub_bottom_z"]))
    return s, r


def suction_coords(pad):
    """The plumbing.filtration() runs, plus a skimmer branch teed into the riser."""
    (sx, sy, sz), (rx, ry, rz) = stub_points(pad)
    y = PIPE_Y
    z1, z2 = floor_z(1.45), floor_z(2.30)
    pad_leg = [(sx, y, -2.75), (sx, y, sz - .185), (sx, sy, sz - .185), (sx, sy, sz)]
    d1 = [(1.45, -.33, z1 - .032), (1.45, -.33, z1 - .134), (1.45, y, z1 - .134), (1.45, y, -2.75)] + pad_leg
    d2 = [(2.30, -.33, z2 - .032), (2.30, -.33, z2 - .134), (2.30, y, z2 - .134), (2.30, y, -2.75)] + pad_leg
    sk = [(3.62, -.95, -.40), (3.62, y, -.40), (3.62, y, -1.05), (sx, y, -1.05)] + pad_leg[1:]
    ret = [(rx, ry, rz), (rx, ry, rz - .185), (rx, y, rz - .185), (rx, y, -3.08), (-3.66, y, -3.08),
           (-3.66, y, -.484), (-3.07, y, -.484), (-3.07, -.95, -.484), (-2.944, -.95, -.484)]
    return dict(d1=d1, d2=d2, sk=sk, ret=ret)


def route_parts(coords, radius=.114, steps=8):
    """studio.bend_path split into its straight runs and its bends.

    Returns (straights, arcs): straights[i] = (a, b) and arcs[i] = points of the bend at
    coords[i+1]; the order along the run is S0, A0, S1, A1, ... S(n-2).
    """
    p = [Vector(c) for c in coords]
    arcs = []
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = (a - b).normalized(), (c - b).normalized()
        rr = min(radius, .49 * (a - b).length, .49 * (c - b).length)
        center = b + rr * (u + v)
        arcs.append([center - rr * (v * cos(tau * k / (4 * steps)) + u * sin(tau * k / (4 * steps)))
                     for k in range(steps + 1)])
    starts = [p[0]] + [arc[-1] for arc in arcs]
    ends = [arc[0] for arc in arcs] + [p[-1]]
    return list(zip(starts, ends)), arcs


def pvc_mats(st):
    return (st.mat('Rigid PVC', 'D6D8CB', .36, coat=.15), st.mat('Socket collar', 'F2F1E9', .35, coat=.17))


def collars_for(a, b):
    a, b = Vector(a), Vector(b)
    if (b - a).length < .25:
        return []
    v = (b - a).normalized()
    return [(o - v * .026, o + v * .026) for o in (a + v * .054, b - v * .054)]


def spool(st, name, runs, collars=(), tees=()):
    """One installable piece: pipe runs (point lists), socket collars and tee bodies.

    Built in world coordinates under an empty at the origin, so animating the empty moves
    the whole piece rigidly. tees: [(center, axis_vector, branch_vector)].
    """
    pvc, coupling = pvc_mats(st)
    root = st.empty(name)
    for pts in runs:
        st.tube(name + ' • pipe', [tuple(p) for p in pts], PIPE_R, pvc, parent=root, resolution=4)
    for a, b in collars:
        st.cyl(name + ' • collar', a, b, .054, coupling, 24, .004, parent=root)
    for c, ax, br in tees:
        c, ax, br = Vector(c), Vector(ax).normalized(), Vector(br).normalized()
        st.cyl(name + ' • tee', c - ax * .085, c + ax * .085, .055, coupling, 24, .005, parent=root)
        st.cyl(name + ' • tee socket', c, c + br * .095, .055, coupling, 24, .005, parent=root)
    return root


def snap(st, root, frame, delta, travel=5, joint=None, glint=True):
    """Bring a piece in through open space and seat it on `frame` with zero overshoot."""
    from engine.animation import visible
    d = Vector(delta)
    visible(root, frame - travel, children=True)
    for f, p in [(frame - travel, d), (frame - 2.5, d * .34), (frame - .95, d * .07), (frame, Vector())]:
        root.location = p
        root.keyframe_insert('location', frame=f)
    root['contact'] = float(frame)
    root['approach'] = list(d)
    if glint and joint is not None:
        mat = st.mat('Snap • glint', 'FFFFFF', .3, emission='E9FBFF', power=2.2)
        ring = st.ring('Snap • ring', tuple(joint), (0, 1, 0), .062, .0045, mat, segs=40)
        ring.location.y = PIPE_Y - .05
        ring.visible_shadow = False
        for f, s in [(frame, .7), (frame + 3, 1.25), (frame + 6, 1.6)]:
            ring.scale = (s, s, s)
            ring.keyframe_insert('scale', frame=f)
        visible(ring, frame, frame + 5)
    return root


# ----------------------------------------------------------------------------- the assembled runs

def plumbing_pieces(st, pad):
    """Return [(name, root, seat_point, approach)] in installation order (static geometry
    that is cast into the shell or buried behind the cut is built directly)."""
    st.group('11  CUTAWAY PLUMBING')
    R = suction_coords(pad)
    y = PIPE_Y
    front = Vector((0, -.6, .16))          # out of the cut face, settling down onto its stub
    above = Vector((0, -.40, .30))         # lowered into the trench from the open front
    out = []

    def hidden(name, runs, collars=()):
        return spool(st, name, runs, collars)

    S, A = route_parts(R['d1'])
    # Cast-in stub under drain 1 and the buried leg back to the pad stub.
    hidden('Drain 1 • cast in', [[S[0][0], S[0][1]], A[0], [S[1][0], S[1][1]]])
    hidden('Suction • buried leg', [[S[5][0], S[5][1]], A[5], [S[6][0], S[6][1]]], collars_for(*S[6]))
    out.append(('Drain 1 • elbow and drop', spool(st, 'Drain 1 • elbow and drop', [A[1], [S[2][0], S[2][1]]],
                collars_for(*S[2])[:1]), S[2][0], front))
    header_tee = ((2.30, y, -2.75), (1, 0, 0), (0, 0, 1))
    out.append(('Suction header', spool(st, 'Suction header', [A[2], [S[3][0], S[3][1]]],
                collars_for(*S[2])[1:] + collars_for(*S[3])[:1], [header_tee]), S[3][0], above))
    S2, A2 = route_parts(R['d2'])
    hidden('Drain 2 • cast in', [[S2[0][0], S2[0][1]], A2[0], [S2[1][0], S2[1][1]]])
    tee_top = Vector(R['d2'][3])
    out.append(('Drain 2 • elbow and drop', spool(st, 'Drain 2 • elbow and drop', [A2[1], [S2[2][0], tee_top]],
                collars_for(S2[2][0], tee_top)[:1]), tee_top, front))
    riser_tee = ((stub_points(pad)[0].x, y, -1.05), (0, 0, 1), (-1, 0, 0))
    out.append(('Suction riser', spool(st, 'Suction riser', [A[3], [S[4][0], S[4][1]]],
                collars_for(*S[3])[1:] + collars_for(*S[4]), [riser_tee]), S[4][0], above))
    out.append(('Riser • elbow into the soil', spool(st, 'Riser • elbow into the soil', [A[4]]),
                A[4][0], front))
    Sk, Ak = route_parts(R['sk'])
    hidden('Skimmer line • buried leg', [[Sk[0][0], Sk[0][1]]])
    out.append(('Skimmer line • elbow and drop', spool(st, 'Skimmer line • elbow and drop',
                [Ak[0], [Sk[1][0], Sk[1][1]]], collars_for(*Sk[1])[:1]), Sk[1][0], front))
    tee_side = Vector(R['sk'][3])
    out.append(('Skimmer line • branch', spool(st, 'Skimmer line • branch', [Ak[1], [Sk[2][0], tee_side]],
                collars_for(*Sk[1])[1:] + collars_for(Sk[2][0], tee_side)[:1]), tee_side, above))
    Sr, Ar = route_parts(R['ret'])
    hidden('Return • buried leg', [[Sr[0][0], Sr[0][1]], Ar[0], [Sr[1][0], Sr[1][1]]])
    hidden('Return • cast in', [[Sr[6][0], Sr[6][1]], Ar[6], [Sr[7][0], Sr[7][1]]])
    out.append(('Return • elbow and drop', spool(st, 'Return • elbow and drop', [Ar[1], [Sr[2][0], Sr[2][1]]],
                collars_for(*Sr[2])[:1]), Sr[2][0], front))
    a, b = Sr[3]
    mid = Vector((.9, y, -3.08))
    c3 = collars_for(a, b)
    coupling = [(mid - Vector((.05, 0, 0)), mid + Vector((.05, 0, 0)))]
    out.append(('Return • bottom run east', spool(st, 'Return • bottom run east', [Ar[2], [a, mid]],
                collars_for(*Sr[2])[1:] + c3[:1] + coupling), a, above))
    out.append(('Return • bottom run west', spool(st, 'Return • bottom run west', [[mid, b], Ar[3]],
                c3[1:]), mid, above))
    out.append(('Return • west riser', spool(st, 'Return • west riser', [[Sr[4][0], Sr[4][1]], Ar[4]],
                collars_for(*Sr[4])), Sr[4][0], above))
    root = spool(st, 'Return • into the wall', [[Sr[5][0], Sr[5][1]], Ar[5]], collars_for(*Sr[5]))
    _, coupling_mat = pvc_mats(st)
    st.cyl('Return seat', (-3.185, y, -.484), (-2.964, y, -.484), .061, coupling_mat, 24, .006, parent=root)
    out.append(('Return • into the wall', root, Sr[5][0], front))
    # Installation order and approach. Each spool comes in from the open front of the section,
    # finishing along the axis of the socket it seats into (fittings slide onto pipe ends).
    plan = [('Suction header', (0, -.25, .45)),
            ('Drain 1 • elbow and drop', (0, -.25, .42)),
            ('Drain 2 • elbow and drop', (0, -.25, .42)),
            ('Suction riser', (.45, -.25, 0)),
            ('Riser • elbow into the soil', (0, -.25, .38)),
            ('Skimmer line • elbow and drop', (0, -.25, .42)),
            ('Skimmer line • branch', (-.42, -.25, 0)),
            ('Return • elbow and drop', (0, -.25, .45)),
            ('Return • bottom run east', (0, -.25, -.4)),
            ('Return • bottom run west', (-.5, -.25, 0)),
            ('Return • west riser', (0, -.25, .45)),
            ('Return • into the wall', (.4, -.25, .12))]
    byname = {n: (n, r, seat, a) for n, r, seat, a in out}
    return [(n, byname[n][1], byname[n][2], Vector(d)) for n, d in plan]


def install(st, pieces, frames):
    for (name, root, seat, approach), f in zip(pieces, frames):
        snap(st, root, f, approach, travel=5, joint=seat)


def installed(st, pieces):
    """E09: the same pieces, already in place."""
    return pieces


# ----------------------------------------------------------------------------- flow

def flow_speed(g, vmax=.072, on=PUMP_ON, ramp=16.):
    return vmax * smooth((g - on) / ramp)


def travelled(g0, g1, step=.25):
    """Distance a slug moves between care times g0 and g1 (metres)."""
    if g1 <= g0:
        return 0.
    n = max(1, int((g1 - g0) / step))
    h = (g1 - g0) / n
    return sum(flow_speed(g0 + (i + .5) * h) * h for i in range(n))


class Polyline:
    def __init__(self, pts):
        self.p = [Vector(q) for q in pts]
        self.c = [0.]
        for a, b in zip(self.p, self.p[1:]):
            self.c.append(self.c[-1] + (b - a).length)
        self.length = self.c[-1]

    def at(self, s):
        s = max(0., min(self.length, s))
        for i in range(len(self.p) - 1):
            if s <= self.c[i + 1] or i == len(self.p) - 2:
                seg = self.c[i + 1] - self.c[i]
                u = 0. if seg < 1e-9 else (s - self.c[i]) / seg
                return self.p[i].lerp(self.p[i + 1], u)


def route_line(coords, offset=(0, -.043, 0), tail=()):
    pts = [Vector(p) + Vector(offset) for p in bend_path(coords, radius=.114)]
    return pts + [Vector(p) for p in tail]


def pad_suction_tail(pad):
    b = pad.location
    o = Vector((0, PAD_PIPE_Y, 0))
    pts = [(0, 0, -.45), (0, 0, .31), (-.16, 0, .31), (-.25, 0, .31)]
    return [b + Vector(p) + o for p in pts]


def pad_discharge(pad):
    b = pad.location
    o = Vector((0, PAD_PIPE_Y, 0))
    pts = bend_path([(-.55, 0, .45), (-.55, 0, .86), (.16, 0, .86), (.16, 0, .30), (.36, 0, .30)], .06, 6)
    return [b + Vector(p) + o for p in pts]


def pad_return_head(pad):
    b = pad.location
    o = Vector((0, PAD_PIPE_Y, 0))
    pts = bend_path([(.78, 0, .30), (.97, 0, .30), (.97, 0, -.45)], .06, 6)
    return [b + Vector(p) + o for p in pts]


def dashes(st, name, pts, mat, g0, g1, gap=.3, phase=0., front=None, size=(.044, .03, .044),
           start=PUMP_ON, fade_in=4, step=2):
    """Bright slugs riding the viewing side of a run, keyed for care times g0..g1.

    Slug k sits at s = travelled(start, g) + phase - k * gap. It is shown while 0 <= s <= L and,
    with front=(g_a, g_b), only behind a fill front that sweeps the run between those times.
    Local frame = g - g0 + 1.
    """
    line = Polyline(pts)
    dmax = travelled(start, g1)
    obs = []
    kmin = int(-(line.length + phase) / gap) - 1
    kmax = int((dmax + phase) / gap) + 1
    for k in range(kmin, kmax + 1):
        s0 = phase - k * gap
        keys = []
        shown_any = False
        for g in list(range(int(g0), int(g1) + 1, step)) + [g1]:
            s = s0 + travelled(start, g)
            vis = 0. <= s <= line.length
            on = smooth((g - start + 2) / fade_in) if g >= start - 2 else 0.
            if front is not None:
                fa, fb = front
                reach = line.length * smooth((g - fa) / (fb - fa)) if g >= fa else -1.
                vis = vis and s <= reach
            amt = on if vis else 0.
            shown_any = shown_any or amt > 0
            keys.append((g - g0 + 1, line.at(s), amt))
        if not shown_any:
            continue
        ob = st.oval(name, tuple(keys[0][1]), size, mat, 2)
        ob.visible_shadow = False
        base = Vector(size)
        for f, p, a in keys:
            ob.location = p
            ob.scale = base * max(a, 1e-4)
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('scale', frame=f)
        set_interp(ob, 'LINEAR')
        obs.append(ob)
    return obs


def flow_mats(st):
    inlet = st.mat('Inlet pulse', '21BAFE', .27, emission='008BDD', power=1.18)
    clean = st.mat('Return pulse', '63FFF1', .24, emission='16FDE3', power=1.28)
    return inlet, clean


def circulation(st, pad, g0, g1):
    """All the flow slugs of the running system for care times g0..g1."""
    st.group('12  FLOW')
    inlet, clean = flow_mats(st)
    R = suction_coords(pad)
    tail = pad_suction_tail(pad)
    runs = [('d1', 0.), ('d2', .1), ('sk', .2)]
    for key, ph in runs:
        dashes(st, 'Suction flow • ' + key, route_line(R[key], tail=tail), inlet, g0, g1, gap=.33, phase=ph)
    dashes(st, 'Pump discharge flow', pad_discharge(pad), inlet, g0, g1, gap=.15, phase=.05,
           size=(.03, .022, .03))
    ret = pad_return_head(pad) + route_line(R['ret'])[3:]
    dashes(st, 'Filtered flow', ret, clean, g0, g1, gap=.3, phase=0., front=RETURN_FRONT)


# ----------------------------------------------------------------------------- floating debris

def debris_plan(leaves, rosette_spots):
    """Gulp order for every floating leaf and duckweed rosette, nearest the weir first.

    Returns {('leaf', i) | ('rosette', k): dict(p0, start, gulp)} in care time.
    """
    items = [(('leaf', i), Vector((l['x'], l['y'], SURFACE + .006))) for i, l in enumerate(leaves)]
    items += [(('rosette', k), Vector(p)) for k, p in enumerate(rosette_spots)]
    items.sort(key=lambda it: (it[1].xy - MOUTH.xy).length)
    plan = {}
    for n, (key, p) in enumerate(items):
        d = (p.xy - MOUTH.xy).length
        gulp = 51. + (0 if n < 3 else 3.6 + (n - 3) * 4.25)
        start = max(44., gulp - 10. - 34. * d)
        plan[key] = dict(p0=p, start=start, gulp=gulp, n=n, side=1 if (n % 2) else -1)
    return plan


def debris_pose(item, g):
    """Position, scale and swirl angle of a floating item at care time g."""
    p0, a, b = item['p0'], item['start'], item['gulp']
    if g <= a:
        return p0.copy(), 1., 0.
    if g >= b + 1:
        return MOUTH + Vector((0, .06, -.05)), 0., 0.
    u = min(1., (g - a) / (b - a))
    s = u ** 2.1
    ctrl = Vector((MOUTH.x + .35 * item['side'] * min(1., abs(p0.x - MOUTH.x)), MOUTH.y - .55, SURFACE))
    end = Vector((MOUTH.x + .03 * item['side'], MOUTH.y + .035, SURFACE - .035))
    p = (1 - s) ** 2 * p0 + 2 * (1 - s) * s * ctrl + s * s * end
    lip = smooth((s - .86) / .14)
    p.z = SURFACE + .006 * (1 - lip) - .04 * lip
    scale = 1. if g < b else max(0., 1 - (g - b))
    return p, scale, 1.9 * s * item['side']


def key_debris(ob, item, g0, g1, base_rot=(0, 0, 0), step=2):
    from engine.animation import visible
    base_rot = Vector(base_rot)
    base_scale = ob.scale.copy()
    frames = sorted(set(list(range(int(g0), int(g1) + 1, step)) +
                        [g for g in (item['gulp'] - 1, item['gulp'], item['gulp'] + 1,
                                     item['start']) if g0 <= g <= g1] + [g1]))
    for g in frames:
        p, sc, spin = debris_pose(item, g)
        f = g - g0 + 1
        ob.location = p
        ob.rotation_euler = (base_rot.x + .05 * sin(.21 * g), base_rot.y, base_rot.z + spin)
        ob.scale = base_scale * max(sc, 1e-4)
        ob.keyframe_insert('location', frame=f)
        ob.keyframe_insert('rotation_euler', frame=f)
        ob.keyframe_insert('scale', frame=f)
    set_interp(ob, 'LINEAR')
    if item['gulp'] + 1 < g1:
        visible(ob, None, int(item['gulp'] - g0 + 2))


def debris(st, g0, g1):
    """E07's leaves and duckweed rosettes, picked up where E07 left them and skimmed."""
    import green_swamp
    st.group('11  BLOOM')
    leaves = leaf_plan()
    spots = []

    def keep(group, pos, k):
        spots.append((group, pos))
    yellow = green_swamp.rosettes(st, release=keep)
    plan = debris_plan(leaves, [p for _, p in spots])
    for i, leaf in enumerate(leaves):
        ob = leaf_mesh(st, 'Windfall', leaf['color'], leaf['size'] * .139)
        item = plan[('leaf', i)]
        if item['gulp'] + 1 < g0:
            ob.hide_render = ob.hide_viewport = True
            continue
        key_debris(ob, item, g0, g1, (0, radians(leaf['tilt']), radians(leaf['rot'])))
    for k, (group, pos) in enumerate(spots):
        item = plan[('rosette', k)]
        if item['gulp'] + 1 < g0:
            for o in [group, *group.children_recursive]:
                o.hide_render = o.hide_viewport = True
            continue
        key_debris(group, item, g0, g1)
        from engine.animation import visible
        if item['gulp'] + 1 < g1:
            for c in group.children_recursive:
                visible(c, None, int(item['gulp'] - g0 + 2))
    return plan, yellow


# ----------------------------------------------------------------------------- duck

def duck_spot(g):
    """Where the duck floats (care time). E07 leaves it at (.558, .134)."""
    drift = smooth((g - 110) / 160)
    return Vector((.558 - .62 * drift + .03 * sin(.023 * g), .134 - .05 * drift + .025 * sin(.017 * g + 1), SURFACE))


def duck_yaw(g):
    """E07's yaw wander continued from its frame 143."""
    e = g + 142
    return -3 - 23 * sin(e * .052) + 12 * sin(e * .117)


# ----------------------------------------------------------------------------- arrows

def water_arrow(st, name, length, width=None, depth=None):
    from _walls_kit import arrow, arrow_mat
    return arrow(st, name, length, arrow_mat(st, 'blue'), width, depth)


def flat_arrow(st, name, tail, heading, length, width=None):
    """Blue arrow lying on the water surface, tail at `tail`, pointing along `heading` (xy)."""
    ob = water_arrow(st, name, length, width, (width or length * .34) * .3)
    ob.location = tail
    ob.rotation_euler = (-pi / 2, 0, atan2(-heading[0], heading[1]))
    return ob


def grow_keys(ob, f_in, f_out=None, size=1., settle=7, out=6):
    base = ob.scale.copy() * size
    seq = [(f_in - 1, 1e-4), (f_in + settle * .6, 1.08), (f_in + settle, 1.)]
    if f_out:
        seq += [(f_out, 1.), (f_out + out, 1e-4)]
    for f, k in seq:
        ob.scale = base * k
        ob.keyframe_insert('scale', frame=f)
    return ob


# ----------------------------------------------------------------------------- return jets

def jet_plume(st, name, origin, direction, length, f_on, count=9, seed=0, spread=.16, rise=.16,
              f_end=None, side=None):
    """A return-fitting jet: a fan of clean-water threads shooting out of the eyeball.

    Threads grow out along their length from f_on (bevel_factor_end), then shimmer."""
    rng = Random(seed)
    mat = st.mat('Jet plume', '8FF3FF', .12, emission='35D9FF', power=2.6, coat=.4)
    tree_of(mat)[1].inputs['Transmission Weight'].default_value = .35
    o = Vector(origin)
    d = Vector(direction).normalized()
    side = Vector(side) if side else d.cross(Vector((0, 0, 1))).normalized()
    obs = []
    for i in range(count):
        a = (i / max(1, count - 1) - .5) * 2 * spread + rng.uniform(-.03, .03)
        b = rng.uniform(-.04, .04)
        reach = length * rng.uniform(.72, 1.05)
        pts = []
        for k in range(15):
            u = k / 14
            p = o + d * (reach * u) + side * (a * reach * u) + Vector((0, 0, (b + rise * u) * reach * u))
            pts.append(tuple(p))
        jet = st.tube(name, pts, rng.uniform(.006, .014), mat, resolution=2)
        jet.visible_shadow = False
        jet.data.bevel_factor_mapping_end = 'SPLINE'
        for k, pnt in enumerate(jet.data.splines[0].points):
            pnt.radius = 1.5 - 1.1 * (k / 14) + rng.uniform(-.15, .15)
        fr = f_on + rng.uniform(0, 1.5)
        keys = [(min(fr - 1, 0), 0.), (fr - .01, 0.), (fr + 5 + 2 * rng.random(), 1.)]
        if f_end:
            keys += [(f_end, 1.), (f_end + 8, 0.)]
        for f, v in keys:
            jet.data.bevel_factor_end = v
            jet.data.keyframe_insert('bevel_factor_end', frame=f)
        for f in range(int(f_on), int(f_on) + 160, 5):
            s = 1 + .07 * sin(.9 * f + i)
            jet.scale = (s, s, s)
            jet.keyframe_insert('scale', frame=f)
        if hasattr(jet.cycles, 'use_deform_motion'):
            jet.cycles.use_deform_motion = False
        obs.append(jet)
    return obs


def swirl(st, center, radius, stretch, f_in, f_out, turns_per_frame=.011, count=3, width=.2):
    """Curved blue arrows circulating on the water surface (top view ellipse)."""
    from _walls_kit import arrow_mat
    mat = arrow_mat(st, 'blue')
    frame = st.empty('Swirl', center)
    frame.scale = (stretch, 1., 1.)
    spin = st.empty('Swirl • turn', parent=frame)
    for j in range(count):
        a0 = j * tau / count
        ob = curved_arrow(st, 'Swirl arrow', (0, 0, 0), radius, a0, a0 + tau / count * .62, width, mat,
                          axis='Z', thickness=.045)
        ob.parent = spin
    for f, s in [(f_in - 1, 1e-4), (f_in + 5, 1.06), (f_in + 8, 1.), (f_out, 1.), (f_out + 7, 1e-4)]:
        spin.scale = (s, s, s)
        spin.keyframe_insert('scale', frame=f)
    ang = 0.
    for f in range(f_in - 1, f_out + 9):
        spin.rotation_euler.z = ang
        spin.keyframe_insert('rotation_euler', index=2, frame=f)
        ang += tau * turns_per_frame * smooth((f - f_in) / 8)
    set_interp(spin, 'LINEAR')
    return frame
