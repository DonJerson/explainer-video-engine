"""Boss group kit (E11 buoyancy_boss): the empty shell floats out of its hole.

The yard is the E10 storm yard (shared _storm_kit, imported read-only) with
three changes made in this scene only, never in the shared modules:

* The ground beside each side wall is a separate "collar": the soil wedge under
  the side deck, its paver bed and pavers, cut into one block per paver. The
  soil profile, topsoil and lawn are rebuilt with a matching notch, so at rest
  the section is identical and the collar can tear up when the shell moves.
* The shell rotates about its own centre (CENTER), not the E10 lift pivot.
* The groundwater that floods the space the shell vacates is a real body:
  the rest footprint of the shell, clipped at the water level, minus the
  moving shell.

pose(f) is the single source of truth for the rigid shell. Everything that
rides on it (duck, arrows, debris, splashes) is placed with to_world().
"""
from math import cos, sin, tau, pi, radians, asin, atan2
from random import Random

import bmesh
import bpy
from mathutils import Vector, Matrix

from engine.studio import Batch, blend, link, nm, node, param, place, orient, grow, rgb, tree_of
from landscape import light_set, garden, icosphere
from basin import BED, INNER, floor_z, offset, substrate, shell, finish, fittings
from water import FRONT, SURFACE
from _storm_kit import (smooth, linear_curves, fcurves_of, keyed_value, new_objects,
                        closed_prism_pts, plumbing, DUCK_SPOT, DUCK_FLOOR, PIPE_Y)

WALL = 3.226          # outer face of the shotcrete side walls
HOLE = 3.363          # face of the excavation (outside the gravel backfill)
COLLAR = 4.09         # outer edge of the side deck = where the ground tears
COLLAR_Z = -.39       # base of the topsoil wedge under the deck
PAVER = 3.548/7
CENTER = Vector((0., 0., -1.2))
RIGHT_SEGMENTS = 4    # the equipment pad sits on the right side further back


# ---------------------------------------------------------------- curves

def pchip(keys, f):
    """Monotone cubic through [(frame, value)] (no overshoot, smooth velocity)."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    if f <= xs[0]:
        return ys[0]
    if f >= xs[-1]:
        return ys[-1]
    n = len(xs)
    h = [xs[i+1]-xs[i] for i in range(n-1)]
    d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [0.]*n
    for i in range(1, n-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    i = max(j for j in range(n-1) if xs[j] <= f)
    t = (f-xs[i])/h[i]
    return ((2*t**3-3*t*t+1)*ys[i] + (t**3-2*t*t+t)*h[i]*m[i]
            + (-2*t**3+3*t*t)*ys[i+1] + (t**3-t*t)*h[i]*m[i+1])


def key_every(ob, frames, fn, path='location'):
    for f in frames:
        setattr(ob, path, fn(f))
        ob.keyframe_insert(path, frame=f)


# ---------------------------------------------------------------- rigid shell

def ry(theta):
    return Matrix.Rotation(theta, 3, 'Y')


class Pose:
    """Left/right end lifts (m) -> rigid transform about CENTER.

    The horizontal offset is solved per frame so that wall points still below
    grade stay inside the excavation (the walls never cut into soil)."""

    def __init__(self, left, right, tremble=None):
        self.left, self.right = left, right
        self.tremble = tremble or (lambda f: (0., 0.))
        # Outer outline of the shell, densely sampled, for the clearance solve.
        out = offset(.226)
        pts = []
        for a, b in zip(out, out[1:]):
            a, b = Vector(a), Vector(b)
            k = max(1, int((b-a).length/.05))
            pts += [a.lerp(b, i/k) for i in range(k)]
        pts.append(Vector(out[-1]))
        self.walls = [p for p in pts if abs(abs(p.x)-WALL) < .02]
        self.cache = {}

    def raw(self, f, dx=0.):
        jl, jr = self.tremble(f)
        ll, lr = pchip(self.left, f)+jl, pchip(self.right, f)+jr
        theta = -asin(max(-.5, min(.5, (lr-ll)/(2*WALL))))     # right end up => negative
        return Vector((dx, 0., (ll+lr)/2)), theta

    def __call__(self, f):
        if f in self.cache:
            return self.cache[f]
        d, theta = self.raw(f)
        R = ry(theta)
        lo, hi = -1e9, 1e9       # admissible horizontal shift
        for p in self.walls:
            w = CENTER + d + R @ (Vector((p.x, 0, p.y))-CENTER)
            if w.z > -.03:
                continue
            if p.x < 0:
                lo = max(lo, -WALL-w.x)
            else:
                hi = min(hi, WALL-w.x)
        dx = min(max(0., lo), hi) if lo <= hi else (lo+hi)/2
        res = (Vector((dx, 0, d.z)), theta, max(0., lo-hi))
        self.cache[f] = res
        return res

    def matrix(self, f):
        d, theta, _ = self(f)
        return Matrix.Translation(CENTER+d) @ ry(theta).to_4x4() @ Matrix.Translation(-CENTER)

    def to_world(self, p, f):
        return self.matrix(f) @ Vector(p)

    def key(self, pivot, frames):
        for f in frames:
            d, theta, _ = self(f)
            pivot.location = CENTER+d
            pivot.rotation_euler = (0, theta, 0)
            pivot.keyframe_insert('location', frame=f)
            pivot.keyframe_insert('rotation_euler', frame=f)
        linear_curves(pivot)


def ride(ob, pose, frames, local, rot=(0, 0, 0)):
    """Key an independent object so it stays fixed in the shell's frame."""
    for f in frames:
        M = pose.matrix(f) @ Matrix.Translation(local) @ \
            Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        ob.matrix_world = M
        ob.keyframe_insert('location', frame=f)
        ob.keyframe_insert('rotation_euler', frame=f)


# ---------------------------------------------------------------- ground with a tearable collar

def _remove(ob):
    bpy.data.objects.remove(ob, do_unlink=True)


def _drop_islands(ob, test):
    """Delete loose parts of a batched mesh whose centre passes test(x, z)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    seen = set()
    doomed = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, part = [v], []
        seen.add(v.index)
        while stack:
            q = stack.pop()
            part.append(q)
            for e in q.link_edges:
                o = e.other_vert(q)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        c = sum((q.co for q in part), Vector())/len(part)
        if test(c.x, c.z):
            doomed += part
    bmesh.ops.delete(bm, geom=doomed, context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


def notch_ground(st):
    """Rebuild soil profile, topsoil and side lawn so the collars can lift."""
    objs = bpy.data.objects
    earth = st.materials['Weathered loam']
    top = st.materials['Garden soil']
    grass = st.materials['Cut grass']
    for ob in list(objs):
        if ob.name.startswith(('Soil profile', 'Topsoil', 'Lawn • side')):
            _remove(ob)
    st.group('04  EARTH')
    outer = offset(.363)
    outline = [(-24, -.038), (-COLLAR, -.038), (-COLLAR, COLLAR_Z), (-HOLE, COLLAR_Z), *outer[1:-1],
               (HOLE, COLLAR_Z), (COLLAR, COLLAR_Z), (COLLAR, -.038), (24, -.038), (24, -5.4), (-24, -5.4)]
    st.prism('Soil profile', outline, FRONT+.006, 2.5, earth)
    for s in (-1, 1):
        x0, x1 = COLLAR, 12.99
        st.box('Topsoil', (s*(x0+x1)/2, 0, -.215), (x1-x0, 3.19, .35), top)
    # Right side behind the collar blocks: static ground under the equipment side.
    y0 = -1.6+RIGHT_SEGMENTS*PAVER
    st.box('Topsoil • pad side', ((HOLE+COLLAR)/2, (y0+1.595)/2, -.215), (COLLAR-HOLE, 1.595-y0, .35), top)
    st.group('02  BACKYARD')
    for s in (-1, 1):
        x0, x1 = COLLAR, 45.975
        st.box('Lawn • side', (s*(x0+x1)/2, .19, -.096), (x1-x0, 3.58, .174), grass, .015)
    stones = objs.get('Stones in profile')
    if stones:
        _drop_islands(stones, lambda x, z: HOLE-.06 < abs(x) < COLLAR+.06 and z > COLLAR_Z-.07)


def collars(st, deck):
    """One hinged block per side paver: topsoil wedge, paver bed and paver."""
    st.group('04  EARTH • COLLAR')
    top = st.materials['Garden soil']
    grout = st.materials['Warm joints']
    pavers = [o for o in deck if o.name.startswith('Limestone paver') and abs(o.location.x) > 3]
    for ob in [o for o in deck if o.name.startswith('Paver base') and abs(o.location.x) > 3]:
        deck.remove(ob)
        _remove(ob)
    blocks = []
    for s in (-1, 1):
        count = 7 if s < 0 else RIGHT_SEGMENTS
        for j in range(7):
            ya, yb = -1.6+j*PAVER, -1.6+(j+1)*PAVER
            ym = (ya+yb)/2
            bed = st.box('Paver base', (s*3.725, ym, -.026), (.73, PAVER, .092), grout, .004)
            mine = [p for p in pavers if p.location.x*s > 0 and abs(p.location.y-ym) < .1]
            if j >= count:
                continue
            hinge = st.empty('Collar %s%d' % ('L' if s < 0 else 'R', j), (s*COLLAR, ym, COLLAR_Z))
            sy0, sy1 = max(ya, -1.595), min(yb, 1.595)
            soil = st.box('Collar soil', (s*(HOLE+COLLAR)/2, (sy0+sy1)/2, (COLLAR_Z-.04)/2),
                          (COLLAR-HOLE, sy1-sy0, -.04-COLLAR_Z), top)
            inv = Matrix.Translation(-hinge.location)
            for ob in [soil, bed, *mine]:
                ob.parent = hinge
                ob.matrix_parent_inverse = inv
            hinge['side'] = s
            hinge['row'] = j
            blocks.append(hinge)
    return blocks


def yard(st):
    """The E10 storm yard, rest state identical, built for the pop-out."""
    light_set(st)
    garden(st)
    substrate(st)
    clay = st.materials['Weathered loam']
    st.box('Back soil', (0, 2.16, -1.64), (7.6, .70, 2.9), clay)
    notch_ground(st)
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
    pivot = st.empty('Shell • rigid body', tuple(CENTER))
    pivot.empty_display_size = .5
    inv = Matrix.Translation(-CENTER)
    for o in shell_objs:
        o.parent = pivot
        o.matrix_parent_inverse = inv
    blocks = collars(st, deck)
    return dict(pivot=pivot, shell=shell_objs, deck=deck, pad=pad, routes=routes, collars=blocks)


# ---------------------------------------------------------------- weather continuing from E10

def storm_sky_from(st, frames, start):
    """_storm_kit.storm_sky, continuing the E10 drift from its frame `start`."""
    from _storm_kit import storm_sky
    deck = storm_sky(st, frames)
    for ob, x0, rate in ((bpy.data.objects.get('Sculpted cumulus'), 0., 8.75/174),
                         (deck, -2., 12.25/174)):
        if ob is None:
            continue
        ob.animation_data_clear()
        z = ob.location.z
        for f in (1, frames):
            ob.location = (x0+rate*(start+f-2), 0, z)
            ob.keyframe_insert('location', frame=f)
        linear_curves(ob)
    return deck


def rephase_rain(loops, frames, phase):
    """Continue the 30-frame rain loop of an earlier shot without a jump."""
    from _storm_kit import animate_rain
    animate_rain(loops, frames, phase)


def puddles_from(st, keys_start, offset_frames, seed=12):
    """_storm_kit.puddles with the same spots and sizes, time-shifted."""
    st.group('12  RAIN')
    film = st.mat('Puddle', '3E5A70', .04, coat=.6)
    rng = Random(seed)
    spots = []
    for i in range(16):
        side = rng.choice((-1, 1))
        spots.append((side*rng.uniform(4.3, 7.8), rng.uniform(-1.3, 3.6)))
    for i in range(6):
        spots.append((rng.uniform(-4, 4), rng.uniform(3.1, 4.6)))
    for x, y in spots:
        r = rng.uniform(.16, .42)
        ob = st.oval('Puddle', (x, y, -.006), (r, r*rng.uniform(.5, .8), .004), film, 2)
        ob.rotation_euler.z = rng.uniform(0, tau)
        ob.visible_shadow = False
        a = keys_start + rng.uniform(0, 50) - offset_frames
        keys = [(a, 0.), (a+40, .7), (a+90, 1.)]
        def s(f):
            if f <= keys[0][0]:
                return 0.
            for (fa, va), (fb, vb) in zip(keys, keys[1:]):
                if f <= fb:
                    return va+(vb-va)*smooth((f-fa)/(fb-fa))
            return 1.
        base = ob.scale.copy()
        for f in sorted({1, max(1, int(a+90)+1), 200}):
            ob.scale = base*max(.00001, s(f))
            ob.keyframe_insert('scale', frame=f)


def soaked_yard(st):
    """_storm_kit.wet_lawn at its end state (fully soaked), held."""
    for name, m in list(st.materials.items()):
        if not name.startswith(('Cut grass', 'Blade', 'Flagstone', 'Limestone', 'Cedar')):
            continue
        t, p = tree_of(m)
        bc = p.inputs['Base Color']
        if bc.links:
            src = bc.links[0].from_socket
        else:
            c = node(t, 'ShaderNodeRGB', -700, 200)
            c.outputs[0].default_value = bc.default_value
            src = c.outputs[0]
        amt = .38 if 'grass' in name or 'Blade' in name else .3
        link(t, blend(t, src, '6C7A88', amt, -250, 300, 'MULTIPLY'), p, 'Base Color')
        p.inputs['Roughness'].default_value = min(p.inputs['Roughness'].default_value, .36)


def floor_rings(st, pivot, start, end, count=60, seed=21):
    """Raindrops on the drained floor (as E10), riding with the shell."""
    st.group('12  RAIN')
    m = st.mat('Floor splash', 'E4F8FF', .2, emission='D2F1FF', power=.7)
    rng = Random(seed)
    inv = Matrix.Translation(-CENTER)
    for i in range(count):
        x, y = rng.uniform(-2.85, 2.85), rng.uniform(-1.45, 1.4)
        ring = st.ring('Floor splash', (x, y, floor_z(x)+.006), (0, 0, 1), .045, .003, m, segs=20)
        ring.visible_shadow = False
        ring.parent = pivot
        ring.matrix_parent_inverse = inv
        keys = [(start-1, 0.)]
        t0 = start + rng.uniform(0, 16)
        while t0 < end:
            keys += [(t0-.5, 0.), (t0, .3), (t0+7, 1.2), (t0+8, 0.)]
            t0 += rng.uniform(14, 20)
        for fr, sc in keys:
            ring.scale = (sc, sc, 1)
            ring.keyframe_insert('scale', frame=fr)
        linear_curves(ring)


def outer_bottom(x, depth=.226):
    """Underside of the shell (rest coordinates) at x."""
    chain = offset(depth)[1:-1]
    best = None
    for (xa, za), (xb, zb) in zip(chain, chain[1:]):
        if min(xa, xb)-1e-6 <= x <= max(xa, xb)+1e-6 and abs(xb-xa) > 1e-6:
            z = za+(zb-za)*(x-xa)/(xb-xa)
            best = z if best is None else min(best, z)
    if best is None:
        best = chain[0][1] if x < 0 else chain[-1][1]
    return best


# ---------------------------------------------------------------- groundwater in the void

def void_water(st, pivot, level, frames, name='Groundwater • under the shell'):
    """Water in the space the shell has left: its rest footprint below `level`,
    minus the moving shell. level(f) is the world height of the water."""
    from engine.material_motion import keyed_mesh
    st.group('13  GROUNDWATER')
    xs = [-WALL+2*WALL*i/119 for i in range(120)]
    zb = [outer_bottom(x, .2262)-.004 for x in xs]
    y0, y1 = FRONT, 1.79
    n = len(xs)
    faces = []
    # vertex blocks: 0 bottom-front, 1 top-front, 2 bottom-back, 3 top-back
    B = lambda blk, i: blk*n+i
    for i in range(n-1):
        faces.append((B(0, i), B(0, i+1), B(1, i+1), B(1, i)))      # section face
        faces.append((B(2, i+1), B(2, i), B(3, i), B(3, i+1)))      # back
        faces.append((B(1, i), B(1, i+1), B(3, i+1), B(3, i)))      # surface
        faces.append((B(2, i), B(2, i+1), B(0, i+1), B(0, i)))      # bed
    for i in (0, n-1):
        faces.append((B(0, i), B(1, i), B(3, i), B(2, i)))

    def coords(f):
        L = level(f)
        v = []
        for blk in range(4):
            yy = y0 if blk < 2 else y1
            for x, z in zip(xs, zb):
                v.append((x, yy, z if blk in (0, 2) else max(z+.0005, L)))
        return v
    # Lighter and greener than the saturated soil so the surge reads against it,
    # silt clouds churning through it, a bright band just under the surface.
    mat = st.mat('Groundwater • surge', '58D6EA', .1, coat=.4)
    t, p = tree_of(mat)
    pos = node(t, 'ShaderNodeNewGeometry', -1400, 400).outputs['Position']
    sep = node(t, 'ShaderNodeSeparateXYZ', -1200, 650)
    link(t, pos, sep)
    lvl = node(t, 'ShaderNodeValue', -1200, 800)
    lvl.label = 'Water level'
    for f in frames:
        lvl.outputs[0].default_value = level(f)
        lvl.outputs[0].keyframe_insert('default_value', frame=f)
    depth = nm(t, 'SUBTRACT', lvl.outputs[0], sep.outputs['Z'], -1000, 700)
    band = node(t, 'ShaderNodeMapRange', -800, 700, clamp=True)
    link(t, depth, band, 'Value')
    band.inputs['From Min'].default_value = .0
    band.inputs['From Max'].default_value = .16
    band.inputs['To Min'].default_value = 1.
    band.inputs['To Max'].default_value = 0.
    nz = node(t, 'ShaderNodeTexNoise', -1000, 400, noise_dimensions='4D')
    link(t, pos, nz, 'Vector')
    nz.inputs['Scale'].default_value = 3.4
    nz.inputs['Detail'].default_value = 4.
    param(nz.inputs['W'], [(frames[0], 0.), (frames[-1], 6.)])
    silt = node(t, 'ShaderNodeValue', -1000, 150)
    silt.label = 'Silt'
    param(silt.outputs[0], [(1, .9), (frames[0], .9), (frames[0]+25, .75), (frames[-1], .45)])
    mud = nm(t, 'MULTIPLY', nz.outputs[0], silt.outputs[0], -800, 300)
    col = blend(t, '35B7D8', '8A6A44', mud, -500, 300)
    col = blend(t, col, 'A6EEFA', nm(t, 'MULTIPLY', band.outputs[0], .6, -400, 120), -300, 300)
    link(t, col, p, 'Base Color')
    link(t, col, p, 'Emission Color')
    link(t, nm(t, 'ADD', nm(t, 'MULTIPLY', band.outputs[0], .35, -300, 0), .30, -150, 0), p, 'Emission Strength')
    ob = keyed_mesh(st, name, frames, coords, faces, mat)
    ob.visible_shadow = False
    cutter = st.prism('Shell • footprint cutter', closed_prism_pts(offset(.2255), 3.2),
                      FRONT-.08, 1.95, mat)
    cutter.hide_render = True
    cutter.display_type = 'WIRE'
    cutter.parent = pivot
    cutter.matrix_parent_inverse = Matrix.Translation(-CENTER)
    b = ob.modifiers.new('Minus the moving shell', 'BOOLEAN')
    b.operation = 'DIFFERENCE'
    b.object = cutter
    b.solver = 'EXACT'
    return ob


# ---------------------------------------------------------------- graphics

def arrow_mats(st):
    blue = st.mat('Arrow • groundwater', '39C4FF', .3, emission='159AFF', power=.95)
    red = st.mat('Arrow • weight', 'FF5A2E', .32, emission='FF3A12', power=.85)
    keyline = st.mat('Arrow • keyline', '0A1726', .6)
    return blue, red, keyline


def arrow(st, name, length, width, mat, keyline=None, depth=None, head=.40):
    """Chunky 3D arrow, pointing +Z, TIP at the origin (it grows backwards
    from the surface it pushes on). A dark keyline separates it from blue soil."""
    depth = depth or width*.36
    w = width*.5
    sw = w*.44
    hz = -length*head
    out = [(-sw, -length), (sw, -length), (sw, hz), (w, hz), (0, 0), (-w, hz), (-sw, hz)]
    ob = st.prism(name, out, -depth*.5, depth*.5, mat, min(width, depth)*.12)
    ob.visible_shadow = False
    if keyline is not None:
        k = .035*width/.3
        big = [(-sw-k, -length-k), (sw+k, -length-k), (sw+k, hz-k*.6), (w+k*1.9, hz-k*.9),
               (0, k*1.6), (-w-k*1.9, hz-k*.9), (-sw-k, hz-k*.6)]
        line = st.prism(name+' • keyline', big, depth*.5-.002, depth*.5+.012, keyline)
        line.visible_shadow = False
        line.parent = ob
    return ob


def crack(st, name, pts, radius, mat, grow_keys, parent=None):
    """A dark fissure that runs along pts as grow_keys [(frame, 0..1)] advance."""
    ob = st.tube(name, pts, radius, mat, resolution=1, parent=parent)
    ob.data.bevel_factor_mapping_end = 'SPLINE'
    for f, v in grow_keys:
        ob.data.bevel_factor_end = v
        ob.data.keyframe_insert('bevel_factor_end', frame=f)
    ob.visible_shadow = False
    return ob


def jagged(a, b, steps, amp, rng, axis):
    a, b = Vector(a), Vector(b)
    pts = []
    for i in range(steps+1):
        p = a.lerp(b, i/steps)
        if 0 < i < steps:
            p += Vector(axis)*rng.uniform(-amp, amp)
        pts.append(tuple(p))
    return pts


def dashed(st, name, pts, dash, gap, radius, mat):
    """One curve object of short straight dashes along a polyline."""
    path = [Vector(p) for p in pts]
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.use_fill_caps = True
    data.materials.append(mat)
    pos, on = 0., True
    run = []
    for a, b in zip(path, path[1:]):
        seg = (b-a).length
        t = 0.
        while t < seg-1e-6:
            left = (dash if on else gap)-pos
            step = min(left, seg-t)
            if on:
                run.append(a.lerp(b, t/seg))
            t += step
            pos += step
            if pos >= (dash if on else gap)-1e-6:
                if on and run:
                    run.append(a.lerp(b, t/seg))
                    sp = data.splines.new('POLY')
                    sp.points.add(len(run)-1)
                    for q, c in zip(sp.points, run):
                        q.co = (*c, 1.)
                    run = []
                on, pos = not on, 0.
            elif on:
                run.append(a.lerp(b, t/seg)) if t >= seg-1e-6 else None
    ob = st.add(name, data)
    ob.visible_shadow = False
    return ob
