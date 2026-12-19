"""Concrete Boat pool film: art-directed rubber duck wearing cobalt swim goggles.

Usage inside Blender (any working directory):

    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("duck", "/path/to/projects/backyard pool/blender/duck.py")
    duck = importlib.util.module_from_spec(spec); spec.loader.exec_module(duck)
    root = duck.make_duck()

``make_duck()`` returns one Empty (the root) with mesh children parented to it:

* origin   = the waterline, on the duck's centre line (the duck floats at z = 0)
* -Y       = the duck faces the camera head-on along local -Y (beak points to -Y)
* +Z       = up; length along Y is about 0.32 m

It only adds objects (and, the first time, their mesh / material / image datablocks).
It never deletes data, never touches lights, cameras, world or render settings, and does
not change the selection or active object. Mesh and material datablocks are cached by name
and reused (linked) on later calls, so building many ducks is cheap.

Source sculpt: "Rubber Duck Toy" by Plat251, Poly Haven, CC0 (see assets/duck/SOURCE.md).
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

REV = "cb-duck-6"  # bump when geometry/material recipes change (invalidates the cache)

TARGET_LENGTH = 0.32  # metres, beak tip to tail
WATERLINE = 0.048     # metres above the duck's flat bottom (after scaling)

# Concrete Boat palette (sRGB hex)
BODY_YELLOW = "#FFD22B"
BEAK_TANGERINE = "#FF8A1C"
EYE_DARK = "#16110E"
COBALT = "#1B4FD8"
COBALT_DEEP = "#143AA6"
LENS_AQUA = "#38E6EE"

# Painted-eye anchor in the source glTF, already converted to Blender axes (metres).
_SRC_EYE = (0.0392, -0.0870, 0.2360)
_SRC_LENGTH = 0.3000


def _default_asset_dir() -> Path:
    try:
        return Path(__file__).resolve().parent / "assets" / "duck"
    except NameError:  # exec()'d from a text block without __file__
        raise RuntimeError("duck.py: pass asset_dir= when __file__ is unavailable") from None


def _lin(hex_color: str, alpha: float = 1.0):
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, alpha)


# ---------------------------------------------------------------------------------------
# glTF loading (tiny reader for this one asset; avoids the importer operator, which would
# change selection/active object and create its own materials)
# ---------------------------------------------------------------------------------------

def _read_gltf(gltf_path: Path):
    doc = json.loads(gltf_path.read_text())
    blobs = [(gltf_path.parent / b["uri"]).read_bytes() for b in doc["buffers"]]
    comp = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4), 5121: ("B", 1)}
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def accessor(i):
        a = doc["accessors"][i]
        bv = doc["bufferViews"][a["bufferView"]]
        fmt, size = comp[a["componentType"]]
        n = width[a["type"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", size * n)
        blob = blobs[bv["buffer"]]
        out = []
        for k in range(a["count"]):
            vals = struct.unpack_from("<" + fmt * n, blob, start + k * stride)
            out.append(vals if n > 1 else vals[0])
        return out

    prim = doc["meshes"][0]["primitives"][0]
    pos = accessor(prim["attributes"]["POSITION"])
    uv = accessor(prim["attributes"]["TEXCOORD_0"])
    idx = accessor(prim["indices"])
    return pos, uv, idx


def _cached(coll, name):
    d = coll.get(name)
    if d is not None and d.get("cb_duck_rev") == REV:
        return d
    return None


def _tag(datablock):
    datablock["cb_duck_rev"] = REV
    return datablock


def _scale():
    return TARGET_LENGTH / _SRC_LENGTH


def _body_mesh(asset_dir: Path):
    import bpy
    import bmesh

    name = "CB_Duck_Body"
    me = _cached(bpy.data.meshes, name)
    if me is not None:
        return me

    pos, uv, idx = _read_gltf(asset_dir / "rubber_duck_toy_1k.gltf")
    s = _scale()
    # glTF is Y-up; Blender is Z-up: (x, y, z) -> (x, -z, y). Then scale, and drop so the
    # waterline sits at z = 0.
    verts = [(x * s, -z * s, y * s - WATERLINE) for (x, y, z) in pos]
    faces = [tuple(idx[i:i + 3]) for i in range(0, len(idx), 3)]

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name="UVMap")
    loop_uv = []
    for lp in me.loops:
        u, v = uv[lp.vertex_index]
        loop_uv.extend((u, 1.0 - v))
    uvl.data.foreach_set("uv", loop_uv)

    # Weld the UV-seam splits so the surface shades (and subdivides) as one smooth skin.
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.update()
    return _tag(me)


# ---------------------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------------------

def _new_material(name):
    import bpy
    m = _cached(bpy.data.materials, name)
    if m is not None:
        return m, False
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    _tag(m)
    return m, True


def _principled(m):
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return nt, bsdf


def _set(bsdf, key, value):
    if key in bsdf.inputs:
        bsdf.inputs[key].default_value = value


def _mask_image(asset_dir: Path):
    """Bake a clean 512px mask (R = beak, G = painted eyes, B = soft AO) from the source maps.

    The source diffuse has a saturated red beak with paler mottled patches and light grime;
    thresholding it in sRGB and closing the holes gives a crisp beak region that is then
    recoloured. Built once, packed into the .blend, and reused.
    """
    import bpy
    import numpy as np

    name = "CB_Duck_Masks"
    im = _cached(bpy.data.images, name)
    if im is not None:
        return im

    def load(fname):
        tmp = bpy.data.images.load(str(asset_dir / "textures" / fname), check_existing=False)
        w, h = tmp.size
        px = np.empty(w * h * 4, dtype=np.float32)
        tmp.pixels.foreach_get(px)          # byte image: sRGB-encoded values in 0..1
        bpy.data.images.remove(tmp)         # our own temporary datablock
        px = px.reshape(h, w, 4)[..., :3]
        return px.reshape(h // 2, 2, w // 2, 2, 3).mean(axis=(1, 3))   # 1k -> 512

    diff = load("rubber_duck_toy_diff_1k.jpg")
    arm = load("rubber_duck_toy_arm_1k.jpg")
    r, g = diff[..., 0], diff[..., 1]

    def morph(a, rad, op):
        out = a.copy()
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy <= rad * rad:
                    sh = np.roll(np.roll(a, dy, axis=0), dx, axis=1)
                    out = op(out, sh)
        return out

    def blur(a, rad, passes=2):
        for _ in range(passes):
            acc = np.zeros_like(a)
            for d in range(-rad, rad + 1):
                acc += np.roll(a, d, axis=1)
            a = acc / (2 * rad + 1)
            acc = np.zeros_like(a)
            for d in range(-rad, rad + 1):
                acc += np.roll(a, d, axis=0)
            a = acc / (2 * rad + 1)
        return a

    beak = ((r - g) > 0.5).astype(np.float32)
    beak = morph(morph(beak, 6, np.maximum), 6, np.minimum)   # close the mottled holes
    # fill any remaining enclosed holes: grow "outside" from the border through non-beak
    outside = np.zeros_like(beak)
    outside[0, :] = outside[-1, :] = outside[:, 0] = outside[:, -1] = 1.0
    free = 1.0 - beak
    outside *= free
    for _ in range(2000):
        grown = outside.copy()
        grown[1:, :] = np.maximum(grown[1:, :], outside[:-1, :])
        grown[:-1, :] = np.maximum(grown[:-1, :], outside[1:, :])
        grown[:, 1:] = np.maximum(grown[:, 1:], outside[:, :-1])
        grown[:, :-1] = np.maximum(grown[:, :-1], outside[:, 1:])
        grown *= free
        if np.array_equal(grown, outside):
            break
        outside = grown
    beak = 1.0 - outside
    beak = blur(beak, 1)
    eye = blur((np.maximum(r, g) < 0.2).astype(np.float32), 1)
    ao = blur(arm[..., 0], 2)

    hh, ww = beak.shape
    rgba = np.stack([beak, eye, ao, np.ones_like(beak)], axis=-1).astype(np.float32)
    im = bpy.data.images.new(name, ww, hh, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return _tag(im)


def _vinyl_material(asset_dir: Path):
    """Matte warm-yellow vinyl with a tangerine beak; regions come from the baked mask."""
    m, new = _new_material("CB_Duck_Vinyl")
    if not new:
        return m
    nt, bsdf = _principled(m)
    N, L = nt.nodes, nt.links
    bsdf.location = (600, 0)

    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; uvn.location = (-1000, 0)
    tex = N.new("ShaderNodeTexImage"); tex.location = (-800, 0)
    tex.image = _mask_image(asset_dir)
    tex.interpolation = "Cubic"
    L.new(uvn.outputs["UV"], tex.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor"); sep.location = (-500, 0)
    L.new(tex.outputs["Color"], sep.inputs["Color"])

    beak = N.new("ShaderNodeMapRange"); beak.location = (-300, 300)
    beak.inputs["From Min"].default_value = 0.35
    beak.inputs["From Max"].default_value = 0.65
    L.new(sep.outputs[0], beak.inputs["Value"])

    c1 = N.new("ShaderNodeMix"); c1.data_type = "RGBA"; c1.location = (-50, 250)
    c1.inputs["A"].default_value = _lin(BODY_YELLOW)
    c1.inputs["B"].default_value = _lin(BEAK_TANGERINE)
    L.new(beak.outputs["Result"], c1.inputs["Factor"])
    c2 = N.new("ShaderNodeMix"); c2.data_type = "RGBA"; c2.location = (150, 250)
    c2.inputs["B"].default_value = _lin(EYE_DARK)
    L.new(c1.outputs["Result"], c2.inputs["A"])
    L.new(sep.outputs[1], c2.inputs["Factor"])

    # a whisper of the baked AO so creases read, without the source's grime
    ao = N.new("ShaderNodeMapRange"); ao.location = (-300, -200)
    ao.inputs["To Min"].default_value = 0.84
    L.new(sep.outputs[2], ao.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.location = (350, 200); mul.inputs["Factor"].default_value = 1.0
    L.new(c2.outputs["Result"], mul.inputs["A"])
    L.new(ao.outputs["Result"], mul.inputs["B"])
    L.new(mul.outputs["Result"], bsdf.inputs["Base Color"])

    # beak a touch smoother than the body
    rough = N.new("ShaderNodeMapRange"); rough.location = (150, -100)
    rough.inputs["To Min"].default_value = 0.52
    rough.inputs["To Max"].default_value = 0.40
    L.new(beak.outputs["Result"], rough.inputs["Value"])
    L.new(rough.outputs["Result"], bsdf.inputs["Roughness"])

    _set(bsdf, "Specular IOR Level", 0.38)
    _set(bsdf, "Subsurface Weight", 0.05)
    _set(bsdf, "Subsurface Radius", (1.0, 0.55, 0.15))
    _set(bsdf, "Subsurface Scale", 0.012)
    m.diffuse_color = _lin(BODY_YELLOW)
    return m


def _flat_material(name, color, rough, spec=0.5, coat=0.0, viewport=None):
    m, new = _new_material(name)
    if not new:
        return m
    _, bsdf = _principled(m)
    _set(bsdf, "Base Color", _lin(color))
    _set(bsdf, "Roughness", rough)
    _set(bsdf, "Specular IOR Level", spec)
    _set(bsdf, "Coat Weight", coat)
    _set(bsdf, "Coat Roughness", 0.08)
    m.diffuse_color = _lin(viewport or color)
    return m


def _lens_material():
    m, new = _new_material("CB_Duck_Lens")
    if not new:
        return m
    _, bsdf = _principled(m)
    _set(bsdf, "Base Color", _lin(LENS_AQUA))
    _set(bsdf, "Roughness", 0.04)
    _set(bsdf, "IOR", 1.49)
    _set(bsdf, "Specular IOR Level", 0.9)
    _set(bsdf, "Transmission Weight", 0.88)
    _set(bsdf, "Alpha", 0.58)
    _set(bsdf, "Emission Color", _lin(LENS_AQUA))
    _set(bsdf, "Emission Strength", 0.04)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"   # EEVEE: proper sorted transparency
    if hasattr(m, "use_backface_culling"):
        m.use_backface_culling = False
    m.diffuse_color = _lin(LENS_AQUA, 0.45)
    return m


# ---------------------------------------------------------------------------------------
# Goggle geometry
# ---------------------------------------------------------------------------------------

class _Builder:
    """Accumulates verts/faces (+ per-face material index) for one mesh."""

    def __init__(self):
        self.v, self.f, self.mat = [], [], []

    def add_grid(self, rings, closed_u=True, mat=0, cap_start=False, cap_end=False):
        """rings: list of equal-length point lists; faces join ring i to ring i+1."""
        base = len(self.v)
        n = len(rings[0])
        for r in rings:
            self.v.extend(tuple(p) for p in r)
        for i in range(len(rings) - 1):
            for j in range(n if closed_u else n - 1):
                a = base + i * n + j
                b = base + i * n + (j + 1) % n
                self.f.append((a, b, b + n, a + n))
                self.mat.append(mat)
        if cap_start:
            self.f.append(tuple(base + j for j in reversed(range(n)))); self.mat.append(mat)
        if cap_end:
            last = base + (len(rings) - 1) * n
            self.f.append(tuple(last + j for j in range(n))); self.mat.append(mat)

    def mesh(self, name, materials, smooth=True):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.polygons.foreach_set("material_index", self.mat)
        for m in materials:
            me.materials.append(m)
        if smooth:
            me.shade_smooth()
        me.validate(clean_customdata=False)
        me.update()
        return me


def _frames_along(path, up_hint):
    """Parallel-transport-ish frames: tangent t, normal n (toward up_hint), binormal b."""
    from mathutils import Vector
    out = []
    for i, p in enumerate(path):
        a = path[max(i - 1, 0)]
        c = path[min(i + 1, len(path) - 1)]
        t = (c - a).normalized()
        up = up_hint(i, p) if callable(up_hint) else Vector(up_hint)
        b = t.cross(up)
        if b.length < 1e-6:
            b = t.orthogonal()
        b.normalize()
        n = b.cross(t).normalized()
        out.append((t, n, b))
    return out


def _sweep(builder, path, profile, up_hint, closed=False, mat=0, caps=True):
    """Sweep a 2D profile [(x_n, y_b), ...] along path; returns nothing."""
    rings = []
    for p, (t, n, b) in zip(path, _frames_along(path, up_hint)):
        rings.append([p + n * px + b * py for (px, py) in profile])
    if closed:
        rings.append(rings[0])
    builder.add_grid(rings, closed_u=True, mat=mat,
                     cap_start=caps and not closed, cap_end=caps and not closed)


def _circle_profile(r, seg=12, squash=1.0):
    return [(r * math.cos(a) * squash, r * math.sin(a))
            for a in (2 * math.pi * k / seg for k in range(seg))]


def _rounded_rect_profile(w, h, seg_per_corner=3):
    """w along binormal (width), h along normal (thickness)."""
    r = min(w, h) * 0.45
    pts = []
    corners = [(h / 2 - r, w / 2 - r, 0), (-(h / 2 - r), w / 2 - r, 90),
               (-(h / 2 - r), -(w / 2 - r), 180), (h / 2 - r, -(w / 2 - r), 270)]
    for cx, cy, a0 in corners:
        for k in range(seg_per_corner + 1):
            a = math.radians(a0 + 90 * k / seg_per_corner)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _goggle_meshes(body_me):
    """Build frame (cups, rims, bridge, clips), strap, lenses and eyes, fitted to the body."""
    import bpy
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree

    names = ("CB_Duck_GoggleFrame", "CB_Duck_GoggleStrap", "CB_Duck_GoggleLenses", "CB_Duck_Eyes")
    cached = [_cached(bpy.data.meshes, n) for n in names]
    if all(cached):
        return cached

    verts = [v.co.copy() for v in body_me.vertices]
    polys = [tuple(p.vertices) for p in body_me.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)

    def surf_normal(p, radius=0.006):
        """Smoothed surface normal near p (average of nearby face normals)."""
        acc = Vector()
        for (co, nrm, idx, d) in bvh.find_nearest_range(p, radius):
            acc += nrm
        if acc.length < 1e-9:
            return bvh.find_nearest(p)[1]
        return acc.normalized()

    def onto_surface(p, direction):
        """Ray from p along direction; fallback to nearest point."""
        hit = bvh.ray_cast(p, direction)
        if hit[0] is not None:
            return hit[0], surf_normal(hit[0])
        co, nrm, _, _ = bvh.find_nearest(p)
        return co, surf_normal(co)

    s = _scale()
    frame_b, strap_b, lens_b, eye_b = _Builder(), _Builder(), _Builder(), _Builder()

    CUP_R = 0.0215          # eyecup radius at the face
    RIM_TUBE = 0.0050       # rim tube radius
    CUP_DEPTH = 0.0095      # front ring stand-off beyond the highest skin point
    DOME = 0.0042           # lens bulge
    EYE_R = 0.0115          # dark eye radius
    SEG = 72

    sides = {}
    for side in (-1, 1):
        anchor = Vector((_SRC_EYE[0] * side * s, _SRC_EYE[1] * s, _SRC_EYE[2] * s - WATERLINE))
        # nudge the goggle centre a little up and out, clear of the beak
        anchor += Vector((0.0045 * side, 0.002, 0.006))
        c, n = bvh.find_nearest(anchor)[0], None
        n = surf_normal(c, 0.012)
        # aim between the skin normal and straight ahead so the lenses read from the front
        axis = (n * 0.55 + Vector((0, -1, 0)) * 0.45).normalized()
        u = Vector((0, 0, 1)).cross(axis).normalized()   # horizontal across the face
        if u.x * side < 0:
            u = -u                                         # u points away from the nose
        v = axis.cross(u).normalized()
        if v.z < 0:
            v = -v

        def ring_dir(th, u=u, v=v):
            # slightly wide oval, flattened at the bottom toward the beak
            rx = CUP_R * 1.12
            ry = CUP_R * (0.92 if math.sin(th) > 0 else 0.82)
            return u * (math.cos(th) * rx) + v * (math.sin(th) * ry)

        base = []
        for k in range(SEG):
            th = 2 * math.pi * k / SEG
            p = c + axis * 0.05 + ring_dir(th)
            h, hn = onto_surface(p, -axis)
            base.append(h + hn * 0.0012)
        depth = max((b - c).dot(axis) for b in base) + CUP_DEPTH
        front_c = c + axis * depth
        front = [front_c + ring_dir(2 * math.pi * k / SEG) * 0.97 for k in range(SEG)]

        # eyecup wall: loft from skin gasket to front ring with a soft outward bulge
        rings = []
        for t in (0.0, 0.2, 0.45, 0.7, 0.9, 1.0):
            bulge = math.sin(t * math.pi) * 0.0016
            ring = []
            for b, f in zip(base, front):
                p = b.lerp(f, t)
                radial = (p - (c + axis * (p - c).dot(axis)))
                ring.append(p + radial.normalized() * bulge)
            rings.append(ring)
        # give the wall thickness by adding an inner skin (offset toward the axis)
        inner = []
        for ring in reversed(rings):
            r2 = []
            for p in ring:
                core = c + axis * (p - c).dot(axis)
                r2.append(p + (core - p).normalized() * 0.0016)
            inner.append(r2)
        frame_b.add_grid(rings + inner, mat=1)   # mat 1: soft silicone cup

        # rim: chunky tube around the front opening
        path = [front_c + ring_dir(2 * math.pi * k / SEG) * 1.0 for k in range(SEG)]
        _sweep(frame_b, path, _circle_profile(RIM_TUBE, 16, squash=1.25),
               up_hint=lambda i, p, _a=axis: _a, closed=True, mat=0)
        # gasket bead where the cup meets the skin
        _sweep(frame_b, base, _circle_profile(0.0014, 8),
               up_hint=lambda i, p, _a=axis: _a, closed=True, mat=1)

        # lens: domed cap sitting just inside the rim
        lens_rings = []
        K = 10
        for k in range(K + 1):
            sfrac = 1.0 - k / K
            ring = []
            for j in range(SEG):
                th = 2 * math.pi * j / SEG
                p = front_c + ring_dir(th) * (0.97 * sfrac) + axis * (DOME * (1 - sfrac ** 2) - 0.0008)
                ring.append(p)
            lens_rings.append(ring)
        lens_b.add_grid(lens_rings, mat=0)
        lens_b.v.append(tuple(front_c + axis * (DOME - 0.0008)))
        centre = len(lens_b.v) - 1
        last = centre - SEG
        for j in range(SEG):
            lens_b.f.append((last + j, last + (j + 1) % SEG, centre)); lens_b.mat.append(0)

        # dark eye: slightly tall glossy ellipsoid half-sunk into the skin, under the lens
        eye_c = c + n * (EYE_R * 0.30)
        ex, ey, ez = u, v, n
        rings = []
        for a in range(1, 12):
            phi = math.pi * a / 12
            ring = []
            for j in range(24):
                th = 2 * math.pi * j / 24
                d = (ex * (math.sin(phi) * math.cos(th) * EYE_R * 0.92)
                     + ey * (math.sin(phi) * math.sin(th) * EYE_R * 1.12)
                     + ez * (math.cos(phi) * EYE_R * 0.8))
                ring.append(eye_c + d)
            rings.append(ring)
        b0 = len(eye_b.v)
        eye_b.add_grid(rings)
        top = len(eye_b.v); eye_b.v.append(tuple(eye_c + ez * EYE_R * 0.8))
        bot = len(eye_b.v); eye_b.v.append(tuple(eye_c - ez * EYE_R * 0.8))
        for j in range(24):
            eye_b.f.append((top, b0 + (j + 1) % 24, b0 + j)); eye_b.mat.append(0)
            l0 = b0 + 10 * 24
            eye_b.f.append((bot, l0 + j, l0 + (j + 1) % 24)); eye_b.mat.append(0)

        sides[side] = dict(c=c, axis=axis, u=u, v=v, front_c=front_c, ring_dir=ring_dir,
                           depth=depth)

    # bridge: a short arched band between the inner (nose-side) rim points, resting over
    # the root of the beak
    L, R = sides[-1], sides[1]
    pl = L["front_c"] + L["ring_dir"](math.pi) * 1.02 - L["axis"] * 0.0015
    pr = R["front_c"] + R["ring_dir"](math.pi) * 1.02 - R["axis"] * 0.0015
    fwd = (L["axis"] + R["axis"]).normalized()
    ctrl = (pl + pr) / 2 + fwd * 0.003 + Vector((0, 0, 0.002))
    pts = [(1 - t) ** 2 * pl + 2 * (1 - t) * t * ctrl + t ** 2 * pr
           for t in (k / 24 for k in range(25))]
    fixed = []
    for p in pts:
        co, nrm, _, _ = bvh.find_nearest(p)
        if (p - co).dot(nrm) < 0.0032:
            p = co + nrm * 0.0032
        fixed.append(p)
    _sweep(frame_b, fixed, _rounded_rect_profile(0.0075, 0.0042),
           up_hint=lambda i, p: surf_normal(bvh.find_nearest(p)[0]), mat=0)

    # strap: from each eyecup's outer side, around the back of the head (through +Y),
    # rising a little toward the back like a real goggle strap
    attach = {}
    for side, S in sides.items():
        p = S["front_c"] + S["ring_dir"](0.0) * 1.0 - S["axis"] * (S["depth"] * 0.5)
        h, hn = onto_surface(p + S["u"] * 0.04, -S["u"])
        attach[side] = h + hn * 0.0018
    head_axis_y = (L["c"].y + R["c"].y) / 2 + 0.05
    phi_r = math.atan2(attach[1].x, attach[1].y - head_axis_y)
    phi_l = math.atan2(attach[-1].x, attach[-1].y - head_axis_y)   # negative
    z0 = (attach[1].z + attach[-1].z) / 2
    RISE = 0.016
    steps = 72
    strap_pts = []
    for k in range(steps + 1):
        t = k / steps
        phi = phi_r + (phi_l - phi_r) * t
        w = 1.0 - abs(phi) / max(abs(phi_r), abs(phi_l))       # 0 at ends, 1 at back
        z = z0 + RISE * (3 * w * w - 2 * w * w * w)
        d = Vector((math.sin(phi), math.cos(phi), 0.0))
        h, hn = onto_surface(Vector((0, head_axis_y, z)) + d * 0.3, -d)
        strap_pts.append(h + hn * 0.0018)
    strap_pts[0], strap_pts[-1] = attach[1], attach[-1]
    for _ in range(4):
        strap_pts = [strap_pts[0]] + [
            (strap_pts[i - 1] + strap_pts[i] * 2 + strap_pts[i + 1]) / 4
            for i in range(1, len(strap_pts) - 1)] + [strap_pts[-1]]
    lifted = []
    for p in strap_pts:
        co, nrm, _, _ = bvh.find_nearest(p)
        gap = (p - co).dot(nrm)
        lifted.append(co + nrm * max(gap, 0.0016))
    _sweep(strap_b, lifted, _rounded_rect_profile(0.0115, 0.0019),
           up_hint=lambda i, p: surf_normal(bvh.find_nearest(p)[0]), mat=0)

    # side clips joining strap to the eyecups
    for side, S in sides.items():
        p0 = S["front_c"] + S["ring_dir"](0.0) * 1.0 - S["axis"] * 0.002
        p1 = attach[side]
        co, nrm, _, _ = bvh.find_nearest(p1)
        path = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            p = p0.lerp(p1, t)
            c2, n2, _, _ = bvh.find_nearest(p)
            if (p - c2).dot(n2) < 0.0024:
                p = c2 + n2 * 0.0024
            path.append(p)
        _sweep(frame_b, path, _rounded_rect_profile(0.0100, 0.0040),
               up_hint=lambda i, p: surf_normal(bvh.find_nearest(p)[0]), mat=0)

    cobalt = _flat_material("CB_Duck_GoggleCobalt", COBALT, 0.32, spec=0.5, coat=0.35)
    cup = _flat_material("CB_Duck_GoggleSilicone", COBALT_DEEP, 0.55, spec=0.4)
    strap = _flat_material("CB_Duck_GoggleStrap", COBALT_DEEP, 0.62, spec=0.35)
    eye = _flat_material("CB_Duck_Eye", EYE_DARK, 0.28, spec=0.45, coat=0.25)
    meshes = [
        frame_b.mesh(names[0], [cobalt, cup]),
        strap_b.mesh(names[1], [strap]),
        lens_b.mesh(names[2], [_lens_material()]),
        eye_b.mesh(names[3], [eye]),
    ]
    return [_tag(m) for m in meshes]


# ---------------------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------------------

def make_duck(collection=None, name: str = "Duck", location=(0.0, 0.0, 0.0),
              goggles: bool = True, asset_dir=None, subdivide: bool = True):
    """Create the art-directed duck and return its root Empty.

    collection: bpy collection to link into (default: the context collection).
    location:   world position of the root (the waterline point).
    goggles:    include the cobalt swim goggles (eyes are always added).
    asset_dir:  folder holding rubber_duck_toy_1k.gltf (default: next to this file).
    subdivide:  add a level-1 render subdivision on the body for a smoother silhouette.
    """
    import bpy

    asset_dir = Path(asset_dir) if asset_dir else _default_asset_dir()
    if not (asset_dir / "rubber_duck_toy_1k.gltf").is_file():
        raise FileNotFoundError(f"duck asset missing in {asset_dir}")
    coll = collection or bpy.context.collection or bpy.context.scene.collection

    body_me = _body_mesh(asset_dir)
    vinyl = _vinyl_material(asset_dir)
    if not body_me.materials:
        body_me.materials.append(vinyl)
    frame_me, strap_me, lens_me, eye_me = _goggle_meshes(body_me)

    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.08
    root.location = location
    root["cb_asset"] = "duck"
    root["cb_duck_rev"] = REV
    coll.objects.link(root)

    def child(suffix, me):
        ob = bpy.data.objects.new(f"{name}_{suffix}", me)
        ob.parent = root
        coll.objects.link(ob)
        return ob

    body = child("Body", body_me)
    if subdivide:
        mod = body.modifiers.new("Smooth", "SUBSURF")
        mod.levels = 0
        mod.render_levels = 1
    child("Eyes", eye_me)
    if goggles:
        child("GoggleFrame", frame_me)
        child("GoggleStrap", strap_me)
        lens = child("GoggleLenses", lens_me)
        if hasattr(lens, "visible_shadow"):
            lens.visible_shadow = False   # clear lenses should not cast dark shadows
    return root
