"""Shared helpers for the 'walls' shots (E03 plain_concrete, E04 rebar_gunite).

Construction material never slides into place. Every applied layer is a slab whose
vertices carry a `base` position (on the surface it is applied to) and a `t0` frame.
The 'Walls • Accrete' geometry-nodes group grows each vertex from `base` to its final
position once Scene Time passes `t0`, and deletes what has not been applied yet.
Shading reads the stored `age` (frames since application) for wet -> cured colour.
"""
from math import atan2, cos, pi, radians, sin, tau
from random import Random

import bpy
from engine.animation import _fcurves, fcurves
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

from engine.studio import Batch, blend, link, nm, node, param, ramp, rgb, tree_of
from landscape import icosphere
from basin import INNER, offset, floor_z
from water import FRONT

HOLE = offset(.363)          # raw excavation outline (x,z), top-left -> top-right
TOP = -.038                  # soil top in the section
BACK_SOIL = 1.6 + .363       # y of the excavated back face


def smooth(t):
    t = min(1., max(0., t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- profiles
def bed_z(pts, x):
    """z of the lower boundary of an x-monotonic outline at x (clamped)."""
    bed = pts[1:-1]
    if x <= bed[0][0]:
        return bed[0][1]
    for (x0, z0), (x1, z1) in zip(bed, bed[1:]):
        if x0 <= x <= x1:
            u = 0 if x1 == x0 else (x - x0) / (x1 - x0)
            return z0 + (z1 - z0) * u
    return bed[-1][1]


def region(left, right, pts=HOLE):
    """Polygon (x,z) between two vertical-ish edges and the bed of `pts`.
    left: list top->bottom, right: list bottom->top. Bottom points are snapped to the bed."""
    xl, xr = left[-1][0], right[0][0]
    floor = [p for p in pts[1:-1] if xl + 1e-4 < p[0] < xr - 1e-4]
    return list(left) + floor + list(right)


def edge(x, top, pts=HOLE):
    return [(x, top), (x, bed_z(pts, x))]


def resample_pair(a, b, step):
    """Subdivide two corresponding polylines (same count) into matching samples."""
    A, B = [Vector(a[0])], [Vector(b[0])]
    for i in range(len(a) - 1):
        pa, qa, pb, qb = Vector(a[i]), Vector(a[i + 1]), Vector(b[i]), Vector(b[i + 1])
        n = max(1, round(max((qa - pa).length, (qb - pb).length) / step))
        for k in range(1, n + 1):
            u = k / n
            A.append(pa.lerp(qa, u))
            B.append(pb.lerp(qb, u))
    return [tuple(p) for p in A], [tuple(p) for p in B]


def inward_normal(pts, i):
    """Unit normal (x,z) of a profile polyline pointing into the pool."""
    a = Vector(pts[max(0, i - 1)])
    b = Vector(pts[min(len(pts) - 1, i + 1)])
    t = (b - a).normalized()
    return Vector((-t.y, t.x))


# ---------------------------------------------------------------- ground
def ground(st, back=True):
    """basin.substrate() without any gravel: the raw excavation, cut at the front."""
    from basin import offset as _off
    from engine.studio import Batch as _B
    st.group('04  EARTH')
    clay = st.mat('Clay', '9F663D', .82, texture='clay', size=1.8, amount=.38, normal=.17)
    top = st.mat('Garden soil', '5C412C', .85, texture='soil', size=2.2, amount=.45, normal=.23)
    earth = st.mat('Weathered loam', '865537', .91, texture='soil', size=2.2, amount=.39, normal=.14)
    rock = st.mat('Deep earth', '664533', .91, texture='clay', size=2.9, amount=.23)
    cut = st.mat('Fresh cut soil', '7A4C31', .93, texture='soil', size=1.6, amount=.5, normal=.3)
    outer = HOLE
    outline = [(-24, TOP), (-3.363, TOP), *outer[1:-1], (3.363, TOP), (24, TOP), (24, -55), (-24, -55)]
    soil = st.prism('Soil profile', outline, FRONT + .006, 2.5, earth)
    # The faces inside the excavation read as freshly cut: slightly darker, grainier.
    soil.data.materials.append(cut)
    for poly in soil.data.polygons:
        c = poly.center
        if abs(c.x) < 3.37 and c.z < TOP - .01 and FRONT + .01 < c.y < 2.49:
            poly.material_index = 1
    if back:
        st.prism('Back excavation face', [(-3.37, TOP)] + outer[1:-1] + [(3.37, TOP)],
                 BACK_SOIL, 2.5, cut)
    for sign in (-1, 1):
        st.box('Topsoil', (sign * 8.18, 0, -.215), (9.62, 3.19, .35), top)
        side = [(-3.363, -.39), (-12, -.39), (-12, -1.97), (-3.363, -2.27)]
        if sign > 0:
            side = [(-x, z) for x, z in side]
        st.prism('Ochre clay', side, FRONT - .0005, FRONT + .035, clay)
    line = [(x * .5, -2.70 + .056 * cos(x * .48) + .028 * sin(x * 1.62)) for x in range(-24, 25)]
    st.prism('Dark subgrade', line + [(12, -64), (-12, -64)], FRONT - .002, FRONT + .02, rock)
    rng = Random(833)
    v, f = icosphere(1)
    chunks = _B()
    colors = [st.mat("Flint " + c, c, .91) for c in ('6F4734', '906444', 'BE8C61', '80573A', '754C33')]
    for _ in range(620):
        x = rng.uniform(-8., 8.)
        z = rng.uniform(-4.6, -.25)
        if abs(x) < 3.41 and z > floor_z(x) - .443:
            continue
        r = rng.uniform(.009, .056)
        c = Vector((x, -1.595, z))
        chunks.add([c + Vector((q.x * r * 1.25, q.y * r * .44, q.z * r * .7)) for q in v], f, rng.randrange(5))
    chunks.build(st, 'Stones in profile', colors)
    return soil


# ---------------------------------------------------------------- accretion
def accrete_group():
    name = 'Walls • Accrete'
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    io = ng.interface
    io.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for label, value in (('Duration', 6.), ('Lumps', 0.), ('Shape', 0.), ('Lump scale', 6.5)):
        s = io.new_socket(label, in_out='INPUT', socket_type='NodeSocketFloat')
        s.default_value = value
    io.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes
    L = ng.links.new

    def add(kind, x, y, **kw):
        n = N.new(kind)
        n.location = (x, y)
        for k, v in kw.items():
            setattr(n, k, v)
        return n
    gi = add('NodeGroupInput', -1400, 0)
    go = add('NodeGroupOutput', 900, 0)
    clock = add('GeometryNodeInputSceneTime', -1400, 300)

    def attr(name, kind, y):
        a = add('GeometryNodeInputNamedAttribute', -1200, y, data_type=kind)
        a.inputs['Name'].default_value = name
        return a.outputs['Attribute']
    t0 = attr('t0', 'FLOAT', 260)
    base = attr('base', 'FLOAT_VECTOR', 100)
    lumpy = attr('lumpy', 'FLOAT', -420)
    pos = add('GeometryNodeInputPosition', -1200, -80).outputs[0]
    age = add('ShaderNodeMath', -1000, 300, operation='SUBTRACT')
    L(clock.outputs['Frame'], age.inputs[0])
    L(t0, age.inputs[1])
    w = add('ShaderNodeMapRange', -800, 300, data_type='FLOAT', interpolation_type='SMOOTHSTEP', clamp=True)
    L(age.outputs[0], w.inputs['Value'])
    w.inputs['From Min'].default_value = 0.
    L(gi.outputs['Duration'], w.inputs['From Max'])
    # A fringe of a spray cone may receive only part of the thickness.
    # Blend two monotone passes to soften the boundary while keeping it fixed.
    lag = attr('overlap_time', 'FLOAT', 1100)
    portion = attr('overlap_share', 'FLOAT', 870)
    second = add('ShaderNodeMath', -960, 1020, operation='SUBTRACT')
    L(clock.outputs['Frame'], second.inputs[0])
    L(lag, second.inputs[1])
    tail = add('ShaderNodeMapRange', -690, 995, data_type='FLOAT', interpolation_type='SMOOTHSTEP', clamp=True)
    L(second.outputs[0], tail.inputs['Value'])
    L(gi.outputs['Duration'], tail.inputs['From Max'])
    combined = add('ShaderNodeMix', -342, 777, data_type='FLOAT')
    L(portion, combined.inputs[0])
    L(w.outputs['Result'], combined.inputs[2])
    L(tail.outputs['Result'], combined.inputs[3])
    depth = combined.outputs[0]
    d = add('ShaderNodeVectorMath', -1000, 60, operation='SUBTRACT')
    L(pos, d.inputs[0])
    L(base, d.inputs[1])
    sc = add('ShaderNodeVectorMath', -600, 60, operation='SCALE')
    L(d.outputs[0], sc.inputs[0])
    L(depth, sc.inputs['Scale'])
    grown = add('ShaderNodeVectorMath', -400, 60, operation='ADD')
    L(sc.outputs[0], grown.inputs[0])
    L(base, grown.inputs[1])
    # Fresh lumps along the thickness direction, smoothed out by 'Shape'.
    noise = add('ShaderNodeTexNoise', -1000, -250)
    L(pos, noise.inputs['Vector'])
    L(gi.outputs['Lump scale'], noise.inputs['Scale'])
    noise.inputs['Detail'].default_value = 3.
    noise.inputs['Roughness'].default_value = .55
    centred = add('ShaderNodeMath', -800, -250, operation='SUBTRACT')
    L(noise.outputs[0], centred.inputs[0])
    centred.inputs[1].default_value = .5
    keep = add('ShaderNodeMath', -800, -420, operation='SUBTRACT')
    keep.inputs[0].default_value = 1.
    L(gi.outputs['Shape'], keep.inputs[1])
    amp = add('ShaderNodeMath', -600, -420, operation='MULTIPLY')
    L(gi.outputs['Lumps'], amp.inputs[0])
    L(keep.outputs[0], amp.inputs[1])
    amp2 = add('ShaderNodeMath', -450, -420, operation='MULTIPLY')
    L(amp.outputs[0], amp2.inputs[0])
    L(lumpy, amp2.inputs[1])
    amp3 = add('ShaderNodeMath', -300, -420, operation='MULTIPLY')
    L(amp2.outputs[0], amp3.inputs[0])
    L(depth, amp3.inputs[1])
    amp4 = add('ShaderNodeMath', -150, -300, operation='MULTIPLY')
    L(amp3.outputs[0], amp4.inputs[0])
    L(centred.outputs[0], amp4.inputs[1])
    unit = add('ShaderNodeVectorMath', -600, -150, operation='NORMALIZE')
    L(d.outputs[0], unit.inputs[0])
    bump = add('ShaderNodeVectorMath', 0, -150, operation='SCALE')
    L(unit.outputs[0], bump.inputs[0])
    L(amp4.outputs[0], bump.inputs['Scale'])
    final = add('ShaderNodeVectorMath', 150, 0, operation='ADD')
    L(grown.outputs[0], final.inputs[0])
    L(bump.outputs[0], final.inputs[1])
    setp = add('GeometryNodeSetPosition', 330, 100)
    L(gi.outputs['Geometry'], setp.inputs['Geometry'])
    L(final.outputs[0], setp.inputs['Position'])
    store = add('GeometryNodeStoreNamedAttribute', 520, 100, data_type='FLOAT', domain='POINT')
    store.inputs['Name'].default_value = 'age'
    L(setp.outputs[0], store.inputs['Geometry'])
    L(age.outputs[0], store.inputs['Value'])
    gone = add('FunctionNodeCompare', 520, 350, data_type='FLOAT', operation='LESS_THAN')
    L(age.outputs[0], gone.inputs['A'])
    gone.inputs['B'].default_value = .05
    cut = add('GeometryNodeDeleteGeometry', 720, 100, domain='POINT', mode='ALL')
    L(store.outputs[0], cut.inputs['Geometry'])
    L(gone.outputs['Result'], cut.inputs['Selection'])
    L(cut.outputs[0], go.inputs['Geometry'])
    return ng


def _ident(ng, label):
    for item in ng.interface.items_tree:
        if getattr(item, 'in_out', None) == 'INPUT' and item.name == label:
            return item.identifier
    raise KeyError(label)


def accrete(obj, duration=6., lumps=0., lump_scale=6.5, shape=None):
    """Attach the accretion modifier. shape: [(frame, 0..1)] keys smoothing the lumps."""
    ng = accrete_group()
    # Newly applied faces change topology. Only rigid motion gets a shutter.
    if hasattr(obj.cycles, 'use_deform_motion'):
        obj.cycles.use_deform_motion = False
        obj.cycles.use_motion_blur = False
    mod = obj.modifiers.new('Accrete', 'NODES')
    mod.node_group = ng
    inputs = mod.properties.inputs
    for name, value in [('Duration', duration), ('Lumps', lumps), ('Lump scale', lump_scale)]:
        getattr(inputs, _ident(ng, name)).value = float(value)
    key = _ident(ng, 'Shape')
    for frame, v in shape or []:
        getattr(inputs, key).value = float(v)
        obj.keyframe_insert(f'modifiers["Accrete"].properties.inputs.{key}.value', frame=frame)
    return mod


def _attributes(mesh, base, t0, lumpy):
    a = mesh.attributes.new('base', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.asarray(base, dtype=np.float32).ravel())
    a = mesh.attributes.new('t0', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(t0, dtype=np.float32).ravel())
    a = mesh.attributes.new('lumpy', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(lumpy, dtype=np.float32).ravel())


def slab(st, name, B, F, T, mat, *, duration=6., lumps=0., lump_scale=6.5, shape=None,
         smooth_faces=True, sides=(True, True, True, True)):
    """A thick sheet grown from base grid B to final grid F. B,F: (m,n,3); T: (m,n) frames.
    sides: close the j=0, j=m-1, i=0, i=n-1 borders."""
    B = np.asarray(B, float)
    F = np.asarray(F, float)
    T = np.asarray(T, float)
    m, n = T.shape
    verts = np.concatenate([B.reshape(-1, 3), F.reshape(-1, 3)])

    def vid(layer, j, i):
        return layer * m * n + j * n + i
    faces, flat = [], []
    for j in range(m - 1):
        for i in range(n - 1):
            faces.append((vid(0, j, i), vid(0, j + 1, i), vid(0, j + 1, i + 1), vid(0, j, i + 1)))
            faces.append((vid(1, j, i), vid(1, j, i + 1), vid(1, j + 1, i + 1), vid(1, j + 1, i)))
            flat += [False, False]
    if sides[0] or sides[1]:
        for j in ([0] if sides[0] else []) + ([m - 1] if sides[1] else []):
            for i in range(n - 1):
                faces.append((vid(0, j, i), vid(0, j, i + 1), vid(1, j, i + 1), vid(1, j, i)))
                flat.append(True)
    for i in ([0] if sides[2] else []) + ([n - 1] if sides[3] else []):
        for j in range(m - 1):
            faces.append((vid(0, j, i), vid(1, j, i), vid(1, j + 1, i), vid(0, j + 1, i)))
            flat.append(True)
    obj = st.mesh(name, [tuple(v) for v in verts], faces, mat, outward=True)
    me = obj.data
    me.polygons.foreach_set('use_smooth', [smooth_faces and not f for f in flat])
    _attributes(me, np.concatenate([B.reshape(-1, 3), B.reshape(-1, 3)]),
                np.concatenate([T.ravel(), T.ravel()]),
                np.concatenate([np.zeros(m * n), np.ones(m * n)]))
    accrete(obj, duration, lumps, lump_scale, shape)
    return obj


class Pebbles:
    """Batched solids that each grow from their own centre at their own t0."""
    def __init__(self):
        self.b = Batch()
        self.base = []
        self.t0 = []

    def add(self, verts, faces, center, t0, slot=0):
        self.b.add(verts, faces, slot)
        self.base += [tuple(center)] * len(verts)
        self.t0 += [t0] * len(verts)

    def build(self, st, name, mats, duration=3., smooth=False):
        obj = self.b.build(st, name, mats)
        if smooth:
            obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
        _attributes(obj.data, self.base, self.t0, np.zeros(len(self.t0)))
        accrete(obj, duration)
        return obj


def age_material(st, name, color, rough, texture, size, amount, normal, *, wet='3D3E3F',
                 wet_rough=.3, cure=(6., 46.), boost=None):
    """Fresh -> cured by the per-vertex `age`. boost: [(frame, 0..1)] forces cure globally."""
    m = st.mat(name, color, rough, texture=texture, size=size, amount=amount, normal=normal)
    t, p = tree_of(m)
    col = p.inputs['Base Color'].links[0].from_socket
    a = node(t, 'ShaderNodeAttribute', -1100, -200, attribute_type='GEOMETRY', attribute_name='age')
    k = node(t, 'ShaderNodeMapRange', -900, -200, clamp=True)
    link(t, a.outputs['Fac'], k, 'Value')
    k.inputs['From Min'].default_value = cure[0]
    k.inputs['From Max'].default_value = cure[1]
    cured = k.outputs['Result']
    if boost:
        v = node(t, 'ShaderNodeValue', -1100, -420)
        v.label = 'Cure boost'
        param(v.outputs[0], boost)
        cured = nm(t, 'MAXIMUM', cured, v.outputs[0], -700, -260)
    dark = blend(t, col, wet, .82, -520, 160, 'MULTIPLY')
    link(t, blend(t, dark, col, cured, -320, 300), p, 'Base Color')
    r = node(t, 'ShaderNodeMapRange', -300, -150)
    link(t, cured, r, 'Value')
    r.inputs['To Min'].default_value = wet_rough
    r.inputs['To Max'].default_value = rough
    link(t, r.outputs['Result'], p, 'Roughness')
    return m


# ---------------------------------------------------------------- explainer graphics
def arrow(st, name, length, mat, width=None, depth=None, parent=None):
    """Chunky emissive arrow in the local XZ plane, tail at the origin, pointing +Z."""
    w = width or length * .34
    s = w * .44
    h = min(length * .45, w * 1.25)
    d = depth or w * .42
    xy = [(-s, 0), (s, 0), (s, length - h), (w, length - h), (0, length), (-w, length - h), (-s, length - h)]
    ob = st.prism(name, xy, -d / 2, d / 2, mat, d * .22, parent=parent)
    ob.visible_shadow = False
    return ob


def arrow_mat(st, kind):
    spec = {'red': ('FF5530', 'FF2A0A', 1.25), 'orange': ('FF9A2E', 'FF6A00', 1.15),
            'yellow': ('FFD83A', 'FFB300', 1.2), 'blue': ('39C4FF', '159AFF', .92)}[kind]
    return st.mat('Arrow • ' + kind, spec[0], .3, emission=spec[1], power=spec[2], coat=.3)


def point(obj, direction_xz):
    """Rotate an XZ-plane arrow (tail at origin, +Z) to point along (dx, dz)."""
    dx, dz = direction_xz
    obj.rotation_euler = (0., atan2(dx, dz), 0.)
    return obj


def keys(obj, path, items, interp=None):
    """items: [(frame, value)]; path: 'location' | 'scale' | 'rotation_euler' ..."""
    for frame, value in items:
        setattr(obj, path, value)
        obj.keyframe_insert(path, frame=frame)
    if interp and obj.animation_data and obj.animation_data.action:
        for fc in _fcurves(obj.animation_data.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
    return obj


def pop(obj, frame, hold_until=None, out=6, size=1.):
    """Grow in with a small overshoot, optionally shrink out."""
    s = Vector(obj.scale) * size
    seq = [(frame - 1, .0001), (frame + 4, 1.14), (frame + 7, .96), (frame + 9, 1.)]
    if hold_until:
        seq += [(hold_until, 1.), (hold_until + out, .0001)]
    for f, k in seq:
        obj.scale = s * max(k, .0001)
        obj.keyframe_insert('scale', frame=f)
    return obj


def timelapse_sky(st, f0, f1, swing=38., drift=9., hold_drift=1.2, end=None):
    """Sweep the sun azimuth and race the clouds across a construction window."""
    sun = bpy.data.objects.get('Sun')
    if sun:
        base = sun.rotation_euler.to_quaternion()
        for f, u in [(f0, 0.), (f1, 1.)] + ([(end, 1.)] if end else []):
            q = Quaternion((0, 0, 1), radians(swing * (u - .5))) @ base
            sun.rotation_mode = 'QUATERNION'
            sun.rotation_quaternion = q
            sun.keyframe_insert('rotation_quaternion', frame=f)
    cloud = bpy.data.objects.get('Sculpted cumulus')
    if cloud:
        x0 = cloud.location.x
        pts = [(1, x0 - drift * .5), (f1, x0 + drift * .5)]
        if end:
            pts.append((end, x0 + drift * .5 + hold_drift))
        for f, x in pts:
            cloud.location.x = x
            cloud.keyframe_insert('location', index=0, frame=f)
        for fc in fcurves(cloud):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def shake(cam, f0, f1, strength=.03, scale=1.6):
    """Short noise burst on the camera location (impact)."""
    for fc in fcurves(cam):
        if fc.data_path != 'location':
            continue
        mod = fc.modifiers.new('NOISE')
        mod.scale = scale
        mod.strength = strength
        mod.phase = 3.1 * fc.array_index + 1
        mod.use_restricted_range = True
        mod.frame_start = f0
        mod.frame_end = f1
        mod.blend_in = 0
        mod.blend_out = (f1 - f0) * .7


def duck_on_lawn(st, pos, yaw=0.):
    from duck import make_duck
    st.group('09  DUCK')
    root = make_duck(collection=st.collection, location=(pos[0], pos[1], pos[2] + .048))
    root.rotation_euler.z = radians(yaw)
    return root
