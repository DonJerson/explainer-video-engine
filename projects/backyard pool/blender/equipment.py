"""Reusable pool equipment assets for Concrete Boat.

Pure Blender (bpy / bmesh / mathutils). Z-up metres, viewer looks from -Y, both
assemblies face -Y. Neither function clears or alters existing scene content,
lights, camera or render settings; they only add new objects (linked to
``collection`` or the active collection) and reuse/create ``CB_*`` materials.

make_equipment() -> Empty "Equipment"
    Pad 2.05 x 1.15 x 0.10 m, rooted at grade Z=0, centered on the root.
    Flow loop (all pipe 2in Sch40, OD 60.3 mm, centreline Y=0):
      suction  : ground stub (0.00, 0, -0.45) up -> elbow at Z=0.31 -> union -> strainer pot
      discharge: volute neck -> union -> check valve -> elbow Z=0.86 -> ball valve ->
                 elbow at X=0.16 -> drop -> elbow Z=0.30 -> union -> filter inlet
      return   : filter outlet -> union -> elbow at X=0.97 -> ground stub (0.97, 0, -0.45)
    Moving / highlightable children (predictable names):
      EQ_Pipe_Suction, EQ_Pipe_Discharge, EQ_Pipe_Return  (pipe + elbows, for flow highlights)
      EQ_BallValve_Handle   rotate local Z (0 = open, +/-90deg = closed)
      EQ_Gauge_Needle       rotate local Z (gauge face normal); 0 = needle at 12 o'clock
      EQ_Pump_Lid           clear strainer lid (lift / hide to reveal basket)
    Root custom props: suction_stub, return_stub (x, y, z_grade), stub_bottom_z, pad_top_z.

make_valve(open_fraction=0.0) -> Empty "HRV"
    Cutaway brass hydrostatic relief valve, centered at pool floor Z=0 (disk top flush).
    Lower body is a half shell (only +Y half), so the section reads from -Y.
    Root custom prop "open_fraction" (0..1) drives, via simple-expression drivers:
      HRV_Moving.location.z = 0.028 * f   (disk, O-ring, stem, washer, nut)
      HRV_Spring shape key "Compressed" = f
    Animate root["open_fraction"]; do not keyframe the driven channels directly.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = 2.0 * math.pi
PIPE_R = 0.0302           # 2in Sch40 OD 60.3 mm
HUB_R = 0.0375            # fitting socket outer radius
ELBOW_R = 0.060           # centreline bend radius of a 90 deg socket elbow
HUB_L = 0.045             # socket length beyond the bend
UNION_L = 0.065
VALVE_LIFT = 0.028


# --------------------------------------------------------------------------- materials

def _lin(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def _set(node, names, value):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def _material(name, color, rough=0.5, metal=0.0, coat=0.0, transmission=0.0,
              alpha=1.0, ior=1.45, noise=0.0, bump=0.0):
    """Get-or-create a Principled material. Existing CB_* materials are reused untouched."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base = _lin(color)
    _set(bsdf, "Base Color", base)
    _set(bsdf, "Roughness", rough)
    _set(bsdf, "Metallic", metal)
    _set(bsdf, "IOR", ior)
    _set(bsdf, ["Coat Weight", "Clearcoat"], coat)
    _set(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.15)
    _set(bsdf, ["Transmission Weight", "Transmission"], transmission)
    _set(bsdf, "Alpha", alpha)
    mat.diffuse_color = base
    mat.roughness = rough
    mat.metallic = metal
    if noise > 0.0 or bump > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        _set(nz, "Scale", 9.0)
        _set(nz, "Detail", 6.0)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if noise > 0.0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs["Factor"].default_value = noise
            mix.inputs["A"].default_value = base
            dark = tuple(c * 0.86 for c in base[:3]) + (1.0,)
            mix.inputs["B"].default_value = dark
            nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"])
            # keep the variation subtle: remap through a math node
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.inputs[1].default_value = noise
            nt.links.new(nz.outputs["Fac"], mul.inputs[0])
            nt.links.new(mul.outputs[0], mix.inputs["Factor"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        if bump > 0.0:
            bp = nt.nodes.new("ShaderNodeBump")
            _set(bp, "Strength", bump)
            _set(bp, "Distance", 0.002)
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    if transmission > 0.0 or alpha < 1.0:
        for attr, val in (("surface_render_method", "BLENDED"), ("use_raytrace_refraction", True),
                          ("blend_method", "BLEND"), ("use_backface_culling", False)):
            if hasattr(mat, attr):
                try:
                    setattr(mat, attr, val)
                except (TypeError, ValueError):
                    pass
    return mat


def _palette():
    return {
        "concrete": _material("CB_Concrete_Pad", "#E6E2D8", rough=0.88, noise=0.35, bump=0.08),
        "grout": _material("CB_Concrete_Grout", "#B9B4A9", rough=0.9),
        "pvc": _material("CB_PVC_Ivory", "#EEE7D4", rough=0.34, coat=0.15),
        "fitting": _material("CB_PVC_Fitting", "#F4EFE1", rough=0.30, coat=0.2),
        "charcoal": _material("CB_Motor_Charcoal", "#2A2C30", rough=0.42, metal=0.15, coat=0.25),
        "graphite": _material("CB_Pump_Graphite", "#3A3D42", rough=0.5),
        "base": _material("CB_Base_Plastic", "#4A4D52", rough=0.62),
        "teal": _material("CB_Filter_Teal", "#1C9BA8", rough=0.32, coat=0.3),
        "steel": _material("CB_Steel", "#C9CDD2", rough=0.24, metal=1.0),
        "clear": _material("CB_Clear_Lid", "#E8F3F5", rough=0.04, transmission=1.0, alpha=0.32, ior=1.49),
        "basket": _material("CB_Basket", "#C8CCC6", rough=0.55),
        "face": _material("CB_Gauge_Face", "#F7F7F2", rough=0.4),
        "ink": _material("CB_Gauge_Ink", "#1E1F22", rough=0.5),
        "needle": _material("CB_Gauge_Needle", "#D2402F", rough=0.4),
    }


# --------------------------------------------------------------------------- mesh builder

def _basis(d):
    """Unit vector d -> (n, b) perpendicular frame, stable for axis-aligned directions."""
    d = d.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    n = ref.cross(d).normalized()
    return n, d.cross(n).normalized()


def _align(d, origin=(0, 0, 0)):
    """Matrix mapping local Z to direction d, located at origin."""
    n, b = _basis(d)
    m = Matrix((n, b, d.normalized())).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


class _MB:
    """Accumulates primitives into one bmesh with per-part material, smoothing and bevels."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _finish(self, faces, mat, bevel=0.0, segs=2, smooth=True, normals=True):
        bm = self.bm
        faces = [f for f in faces if f.is_valid]
        mi = self._mi(mat)
        for f in faces:
            f.material_index = mi
            f.smooth = smooth
        if normals and faces:
            bmesh.ops.recalc_face_normals(bm, faces=faces)
        if bevel > 0.0 and faces:
            edges = {e for f in faces for e in f.edges}
            sharp = [e for e in edges if e.is_manifold and e.calc_face_angle(0.0) > math.radians(28)]
            if sharp:
                res = bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=segs, profile=0.5,
                                      affect="EDGES", clamp_overlap=True)
                for f in res["faces"]:
                    f.material_index = mi
                    f.smooth = smooth
        return faces

    @staticmethod
    def _faces_of(verts):
        return list({f for v in verts for f in v.link_faces})

    # ---- primitives
    def cyl(self, p0, p1, r, mat, segs=48, r2=None, bevel=0.0, bsegs=2):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        m = _align(d, (p0 + p1) / 2)
        v = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=segs, radius1=r,
                                  radius2=r if r2 is None else r2, depth=d.length, matrix=m)["verts"]
        return self._finish(self._faces_of(v), mat, bevel, bsegs)

    def box(self, center, size, mat, bevel=0.0, rot=None, bsegs=2):
        m = Matrix.Translation(Vector(center))
        if rot is not None:
            m = m @ rot.to_4x4()
        m = m @ Matrix.Diagonal((*size, 1.0))
        v = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)["verts"]
        return self._finish(self._faces_of(v), mat, bevel, bsegs)

    def ellipsoid(self, center, radii, mat, segs=32, rings=16):
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((*radii, 1.0))
        v = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)["verts"]
        return self._finish(self._faces_of(v), mat)

    def revolve(self, prof, mat, M=None, segs=64, a0=0.0, a1=TAU, bevel=0.0, cap_mat=None, bsegs=2):
        """Revolve a closed (r, z) polygon around local Z. Partial sweeps get section caps."""
        M = M or Matrix()
        bm = self.bm
        full = abs((a1 - a0) - TAU) < 1e-6
        n = segs if full else segs + 1
        pole, rings = {}, []
        for j in range(n):
            a = a0 + (a1 - a0) * j / segs
            ca, sa = math.cos(a), math.sin(a)
            ring = []
            for i, (r, z) in enumerate(prof):
                if r < 1e-7:
                    if i not in pole:
                        pole[i] = bm.verts.new(M @ Vector((0, 0, z)))
                    ring.append(pole[i])
                else:
                    ring.append(bm.verts.new(M @ Vector((r * ca, r * sa, z))))
            rings.append(ring)
        faces, m = [], len(prof)
        for j in range(segs):
            A, B = rings[j], rings[(j + 1) % n]
            for i in range(m):
                i2 = (i + 1) % m
                out = []
                for v in (A[i], A[i2], B[i2], B[i]):
                    if v not in out:
                        out.append(v)
                if len(out) >= 3:
                    faces.append(bm.faces.new(out))
        caps = []
        if not full:
            for ring in (rings[0], rings[-1]):
                out = []
                for v in ring:
                    if v not in out:
                        out.append(v)
                caps.append(bm.faces.new(out))
        allf = faces + caps
        bmesh.ops.recalc_face_normals(bm, faces=allf)
        if caps and cap_mat is not None:
            self._finish(faces, mat, 0.0, normals=False)
            self._finish(caps, cap_mat, 0.0, smooth=False, normals=False)
            return allf
        return self._finish(allf, mat, bevel, bsegs, normals=False)

    def sweep(self, pts, r, mat, segs=40, caps=True):
        pts = [Vector(p) for p in pts]
        clean = [pts[0]]
        for p in pts[1:]:
            if (p - clean[-1]).length > 1e-6:
                clean.append(p)
        pts = clean
        k = len(pts)
        tans = []
        for i in range(k):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == k - 1:
                t = pts[-1] - pts[-2]
            else:
                t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
            tans.append(t.normalized())
        nrm, _ = _basis(tans[0])
        bm = self.bm
        rings = []
        for i in range(k):
            t = tans[i]
            nrm = (nrm - t * nrm.dot(t)).normalized()
            bi = t.cross(nrm)
            rings.append([bm.verts.new(pts[i] + r * (math.cos(a) * nrm + math.sin(a) * bi))
                          for a in (TAU * s / segs for s in range(segs))])
        faces = []
        for i in range(k - 1):
            A, B = rings[i], rings[i + 1]
            for s in range(segs):
                s2 = (s + 1) % segs
                faces.append(bm.faces.new((A[s], A[s2], B[s2], B[s])))
        if caps:
            faces.append(bm.faces.new(rings[0]))
            faces.append(bm.faces.new(list(reversed(rings[-1]))))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return self._finish(faces, mat, 0.0, normals=False)

    def torus(self, center, axis, R, r, mat, segs=64, rsegs=16):
        prof = [(R + r * math.cos(a), r * math.sin(a)) for a in (TAU * s / rsegs for s in range(rsegs))]
        return self.revolve(prof, mat, _align(Vector(axis), center), segs)

    def ribbed_nut(self, p, d, r, length, mat, ribs=12, rib_h=0.0035, rib_w=0.006):
        p, d = Vector(p), Vector(d).normalized()
        self.cyl(p, p + d * length, r, mat, segs=48, bevel=0.0025)
        n, b = _basis(d)
        c = p + d * (length / 2)
        for k in range(ribs):
            a = TAU * k / ribs
            rad = math.cos(a) * n + math.sin(a) * b
            tan = d.cross(rad)
            rot = Matrix((rad, tan, d)).transposed()
            self.box(c + rad * (r + rib_h * 0.3), (rib_h * 2, rib_w, length * 0.8), mat,
                     bevel=0.0014, rot=rot)

    def to_object(self, coll, parent=None, name=None, location=None, matrix=None):
        name = name or self.name
        me = bpy.data.meshes.new(name)
        if location is not None or matrix is not None:
            inv = (matrix if matrix is not None else Matrix.Translation(Vector(location))).inverted()
            bmesh.ops.transform(self.bm, matrix=inv, verts=self.bm.verts)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(38))
        elif hasattr(me, "use_auto_smooth"):
            me.use_auto_smooth = True
            me.auto_smooth_angle = math.radians(38)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        if matrix is not None:
            ob.matrix_world = matrix
        elif location is not None:
            ob.location = Vector(location)
        if parent is not None:
            ob.parent = parent
        return ob


def _empty(name, coll, parent=None, size=0.25):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = size
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def _target_collection(collection):
    if collection is not None:
        return collection
    return bpy.context.collection or bpy.context.scene.collection


# --------------------------------------------------------------------------- pipe helpers

def _fillet(path, R):
    """Polyline -> centreline points with circular bends; also returns corner records."""
    path = [Vector(p) for p in path]
    pts, corners = [path[0]], []
    for i in range(1, len(path) - 1):
        p = path[i]
        din = (p - path[i - 1]).normalized()
        dout = (path[i + 1] - p).normalized()
        th = math.acos(max(-1.0, min(1.0, din.dot(dout))))
        if th < 1e-4:
            pts.append(p)
            continue
        t = R * math.tan(th / 2)
        A = p - din * t
        nvec = (dout - din * din.dot(dout)).normalized()
        C = A + nvec * R
        steps = max(6, int(th / math.radians(7.5)))
        arc = [C - nvec * R * math.cos(th * s / steps) + din * R * math.sin(th * s / steps)
               for s in range(steps + 1)]
        pts.extend(arc)
        corners.append((arc, din, dout))
    pts.append(path[-1])
    return pts, corners


def _pipe_run(mb, path, mats):
    pts, corners = _fillet(path, ELBOW_R)
    mb.sweep(pts, PIPE_R, mats["pvc"], segs=40)
    for arc, din, dout in corners:
        # elbow body (slightly slimmer than hubs) + sockets + mouth beads
        mb.sweep(arc, HUB_R - 0.002, mats["fitting"], segs=40)
        for end, d in ((arc[0], -din), (arc[-1], dout)):
            mb.cyl(end - d * 0.004, end + d * HUB_L, HUB_R, mats["fitting"], segs=40, bevel=0.002)
            mb.cyl(end + d * (HUB_L - 0.005), end + d * HUB_L, HUB_R + 0.0018, mats["fitting"],
                   segs=40, bevel=0.0012)
    return pts


def _union(mb, p, d, mats):
    """Union coupling from a body port at p along d (length UNION_L)."""
    p, d = Vector(p), Vector(d).normalized()
    m = mats["fitting"]
    mb.cyl(p, p + d * 0.016, HUB_R + 0.0045, m, bevel=0.0018)
    mb.ribbed_nut(p + d * 0.014, d, 0.047, 0.030, m, ribs=14)
    mb.cyl(p + d * 0.044, p + d * UNION_L, HUB_R, m, bevel=0.0015)
    mb.cyl(p + d * (UNION_L - 0.005), p + d * UNION_L, HUB_R + 0.0018, m, bevel=0.0012)


# --------------------------------------------------------------------------- equipment

def make_equipment(collection=None, name="Equipment"):
    coll = _target_collection(collection)
    M = _palette()
    root = _empty(name, coll, size=0.4)

    PAD_W, PAD_D, PAD_H = 2.05, 1.15, 0.10
    Z0 = PAD_H
    STUB_BOTTOM = -0.45
    SUCTION_XY = (0.0, 0.0)
    RETURN_XY = (0.97, 0.0)

    # ---- pad
    mb = _MB("EQ_Pad")
    mb.box((0, 0, PAD_H / 2), (PAD_W, PAD_D, PAD_H), M["concrete"], bevel=0.018, bsegs=4)
    for x, y in (SUCTION_XY, RETURN_XY):  # grouted penetrations
        mb.cyl((x, y, Z0 - 0.002), (x, y, Z0 + 0.006), 0.047, M["grout"], bevel=0.003)
    mb.to_object(coll, root)

    # ---- pump (motor axis along X, strainer pot toward +X)
    zc = 0.31
    mb = _MB("EQ_Pump")
    ch, gr, bs, st = M["charcoal"], M["graphite"], M["base"], M["steel"]
    mb.box((-0.585, 0, Z0 + 0.028), (0.75, 0.25, 0.056), bs, bevel=0.016, bsegs=3)       # molded base
    for x in (-0.88, -0.70):                                                              # motor cradle feet
        mb.box((x, 0, Z0 + 0.075), (0.045, 0.19, 0.05), bs, bevel=0.008)
    mb.box((-0.555, 0, Z0 + 0.065), (0.10, 0.12, 0.03), bs, bevel=0.008)                 # volute pedestal
    # motor shell, profile along local Z mapped to -X from the adapter face x=-0.64
    motor = [(0.0, 0.0), (0.118, 0.0), (0.118, 0.012), (0.112, 0.017), (0.112, 0.292), (0.116, 0.295),
             (0.116, 0.302), (0.106, 0.312), (0.090, 0.322), (0.060, 0.329), (0.0, 0.331)]
    Mm = Matrix.Translation((-0.64, 0, zc)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    mb.revolve(motor, ch, Mm, segs=72, bevel=0.002)
    ribs = 22
    for k in range(ribs):                                                                 # cooling ribs
        a = TAU * (k + 0.5) / ribs
        rad = Vector((0, math.cos(a), math.sin(a)))
        if rad.z < -0.55:
            continue  # leave the underside clear above the cradle
        rot = Matrix((rad, Vector((1, 0, 0)).cross(rad), Vector((1, 0, 0)))).transposed()
        mb.box(Vector((-0.795, 0, zc)) + rad * 0.1175, (0.013, 0.006, 0.235), ch, bevel=0.0022, rot=rot)
    for x in (-0.665, -0.925):                                                           # end bands
        mb.cyl((x - 0.007, 0, zc), (x + 0.007, 0, zc), 0.1205, ch, segs=72, bevel=0.002)
    for r in (0.035, 0.06):                                                               # rear bell rings
        mb.torus((-0.968 + (0.06 - r) * 0.05, 0, zc), (1, 0, 0), r, 0.003, ch, segs=48, rsegs=8)
    mb.box((-0.79, 0, zc + 0.13), (0.15, 0.075, 0.05), ch, bevel=0.016, bsegs=3)         # capacitor hump
    mb.box((-0.86, -0.122, zc + 0.01), (0.075, 0.035, 0.075), ch, bevel=0.01, bsegs=3)  # wiring box
    mb.cyl((-0.86, -0.139, zc - 0.012), (-0.86, -0.165, zc - 0.012), 0.012, st, segs=24, bevel=0.002)
    mb.cyl((-0.64, 0, zc), (-0.612, 0, zc), 0.10, gr, segs=64, bevel=0.003)             # seal plate
    # volute: drum + scroll bulge + discharge neck
    vol = [(0.0, 0.0), (0.140, 0.0), (0.150, 0.010), (0.150, 0.108), (0.138, 0.120), (0.0, 0.120)]
    mb.revolve(vol, gr, Matrix.Translation((-0.612, 0, zc)) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
               segs=72, bevel=0.004)
    mb.box((-0.552, 0.02, zc + 0.115), (0.10, 0.12, 0.07), gr, bevel=0.022, bsegs=3)
    mb.cyl((-0.55, 0, zc + 0.10), (-0.55, 0, 0.475), 0.043, gr, segs=48, bevel=0.003)
    mb.cyl((-0.616, 0, zc), (-0.600, 0, zc), 0.162, gr, segs=72, bevel=0.003)          # clamp flange
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        p = Vector((-0.622, 0.152 * math.cos(a), zc + 0.152 * math.sin(a)))
        mb.cyl(p, p + Vector((0.03, 0, 0)), 0.0095, gr, segs=20, bevel=0.002)
        mb.cyl(p - Vector((0.006, 0, 0)), p, 0.0075, st, segs=6, bevel=0.001)
    mb.cyl((-0.49, 0, zc), (-0.42, 0, zc), 0.064, gr, segs=48, bevel=0.003)             # throat
    # strainer pot (hollow) + inlet nozzle + drains
    pot = [(0.0, 0.0), (0.088, 0.0), (0.100, 0.012), (0.100, 0.270), (0.107, 0.274), (0.107, 0.285),
           (0.093, 0.285), (0.093, 0.020), (0.0, 0.020)]
    PX = -0.33
    mb.revolve(pot, gr, Matrix.Translation((PX, 0, Z0 + 0.055)), segs=72, bevel=0.002)
    mb.cyl((PX + 0.09, 0, zc), (-0.205, 0, zc), 0.043, gr, segs=48, bevel=0.003)
    for p, d in (((PX, -0.098, Z0 + 0.09), (0, -1, 0)), ((-0.55, -0.15, zc - 0.10), (0, -1, 0))):
        p, d = Vector(p), Vector(d)
        mb.cyl(p, p + d * 0.018, 0.014, gr, segs=24, bevel=0.002)
        mb.cyl(p + d * 0.018, p + d * 0.026, 0.010, ch, segs=6, bevel=0.0015)
    # lid lock ring with lugs
    ztop = Z0 + 0.055 + 0.285
    ring = [(0.094, ztop - 0.004), (0.117, ztop - 0.004), (0.119, ztop + 0.020), (0.110, ztop + 0.028),
            (0.094, ztop + 0.028)]
    mb.revolve(ring, ch, Matrix.Translation((PX, 0, 0)), segs=72, bevel=0.002)
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4
        rad = Vector((math.cos(a), math.sin(a), 0))
        rot = Matrix((rad, Vector((0, 0, 1)).cross(rad), Vector((0, 0, 1)))).transposed()
        mb.box(Vector((PX, 0, ztop + 0.012)) + rad * 0.122, (0.03, 0.026, 0.024), ch, bevel=0.006, rot=rot)
    pump = mb.to_object(coll, root)

    # basket and clear lid (separate so they can be revealed)
    mb = _MB("EQ_Pump_Basket")
    basket = [(0.0, 0.0), (0.083, 0.0), (0.085, 0.004), (0.085, 0.235), (0.090, 0.238), (0.090, 0.246),
              (0.080, 0.246), (0.080, 0.006), (0.0, 0.006)]
    mb.revolve(basket, M["basket"], Matrix.Translation((PX, 0, Z0 + 0.09)), segs=64, bevel=0.0015)
    for z in (0.06, 0.11, 0.16, 0.20):  # moulded slots read as rings through the lid
        mb.torus((PX, 0, Z0 + 0.09 + z), (0, 0, 1), 0.0855, 0.0022, M["graphite"], segs=48, rsegs=6)
    hz = Z0 + 0.09 + 0.246
    mb.sweep([Vector((PX + 0.062 * math.cos(a), 0, hz - 0.01 + 0.035 * math.sin(a)))
              for a in [math.pi * s / 16 for s in range(17)]], 0.004, M["basket"], segs=12)
    mb.to_object(coll, pump)

    mb = _MB("EQ_Pump_Lid")
    lid = [(0.0, ztop + 0.046), (0.05, ztop + 0.044), (0.085, ztop + 0.036), (0.103, ztop + 0.026),
           (0.106, ztop + 0.010), (0.106, ztop + 0.002), (0.0, ztop + 0.002)]
    mb.revolve(lid, M["clear"], Matrix.Translation((PX, 0, 0)), segs=72)
    mb.to_object(coll, pump, location=(PX, 0, ztop))

    # ---- filter
    FX, FR = 0.57, 0.19
    mb = _MB("EQ_Filter")
    te = M["teal"]
    mb.box((FX, 0, Z0 + 0.025), (0.40, 0.40, 0.05), bs, bevel=0.016, bsegs=3)
    zb = Z0 + 0.05
    lower = [(0.0, zb), (0.12, zb), (0.158, zb + 0.008), (0.180, zb + 0.026), (0.189, zb + 0.048),
             (FR, zb + 0.07), (FR, 0.615), (0.203, 0.620), (0.203, 0.640), (0.0, 0.640)]
    upper = [(0.0, 0.640), (0.203, 0.640), (0.203, 0.660), (FR, 0.665), (FR, 0.925)]
    for s in range(1, 10):
        t = math.radians(75) * s / 9
        upper.append((FR * math.cos(t), 0.925 + 0.10 * math.sin(t)))
    upper += [(0.046, 1.022), (0.046, 1.032), (0.0, 1.032)]
    Tm = Matrix.Translation((FX, 0, 0))
    mb.revolve(lower, te, Tm, segs=96, bevel=0.002)
    mb.revolve(upper, te, Tm, segs=96, bevel=0.002)
    for z in (0.46, 0.53, 0.80):  # moulded hoop ribs
        mb.revolve([(FR - 0.002, z - 0.007), (FR + 0.004, z - 0.005), (FR + 0.004, z + 0.005),
                    (FR - 0.002, z + 0.007)], te, Tm, segs=96)
    band = [(0.197, 0.604), (0.212, 0.609), (0.2155, 0.622), (0.2155, 0.658), (0.212, 0.671), (0.197, 0.676)]
    mb.revolve(band, st, Tm, segs=96, bevel=0.0015)
    # band latch (front)
    lc = Vector((FX, -0.222, 0.640))
    mb.box(lc, (0.07, 0.022, 0.046), st, bevel=0.005)
    mb.cyl(lc + Vector((-0.05, -0.016, 0)), lc + Vector((0.05, -0.016, 0)), 0.0055, st, segs=16, bevel=0.001)
    for sx in (-1, 1):
        mb.cyl(lc + Vector((sx * 0.05, -0.016, 0)), lc + Vector((sx * 0.06, -0.016, 0)), 0.0095, st,
               segs=6, bevel=0.0015)
    # ports (nozzles) at Z=0.30
    for x0, x1 in ((FX - FR + 0.01, FX - FR - 0.025), (FX + FR - 0.01, FX + FR + 0.025)):
        mb.cyl((x0, 0, 0.30), (x1, 0, 0.30), 0.043, te, segs=48, bevel=0.003)
    # drain
    mb.cyl((FX + 0.07, -FR + 0.02, Z0 + 0.10), (FX + 0.07, -FR - 0.016, Z0 + 0.10), 0.014, te, segs=24,
           bevel=0.002)
    mb.ribbed_nut((FX + 0.07, -FR - 0.016, Z0 + 0.10), (0, -1, 0), 0.012, 0.016, M["charcoal"], ribs=8,
                  rib_h=0.0025, rib_w=0.004)
    # air relief knob + gauge boss and stem
    ar = Vector((FX + 0.06, 0.03, 1.018))
    mb.cyl(ar, ar + Vector((0, 0, 0.012)), 0.014, te, segs=24, bevel=0.002)
    mb.ribbed_nut(ar + Vector((0, 0, 0.012)), (0, 0, 1), 0.015, 0.022, M["charcoal"], ribs=10,
                  rib_h=0.0025, rib_w=0.004)
    gb = Vector((FX - 0.035, -0.02, 1.020))
    mb.cyl(gb, gb + Vector((0, 0, 0.016)), 0.016, te, segs=24, bevel=0.002)
    mb.cyl(gb + Vector((0, 0, 0.016)), gb + Vector((0, 0, 0.024)), 0.009, st, segs=6, bevel=0.001)
    stem_top = gb + Vector((0, 0, 0.050))
    mb.cyl(gb + Vector((0, 0, 0.02)), stem_top, 0.0045, st, segs=16)
    filt = mb.to_object(coll, root)

    # gauge: face toward -Y, tilted up 20 deg; stem enters the case rim at the bottom
    tilt = math.radians(20)
    nrm = Vector((0, -math.cos(tilt), math.sin(tilt)))
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    GR = 0.032
    gc = stem_top + up * (GR + 0.002) + nrm * 0.011
    gm = Matrix((Vector((1, 0, 0)), up, nrm)).transposed().to_4x4()
    gm.translation = gc
    mb = _MB("EQ_Gauge")
    mb.revolve([(0.0, -0.022), (GR - 0.004, -0.022), (GR, -0.018), (GR, 0.0), (0.0, 0.0)], st, segs=64,
               bevel=0.002)
    mb.revolve([(GR - 0.004, 0.0), (GR + 0.0015, 0.0), (GR + 0.0015, 0.003), (GR - 0.001, 0.0055),
                (GR - 0.004, 0.0055)], st, segs=64, bevel=0.0008)
    mb.cyl((0, 0, 0.0), (0, 0, 0.0012), GR - 0.0035, M["face"], segs=64)
    for k in range(11):  # 270 deg scale, minor+major ticks, no numerals
        a = math.radians(225 - 27 * k)
        rad = Vector((math.cos(a), math.sin(a), 0))
        major = k % 5 == 0
        L = 0.006 if major else 0.0035
        rot = Matrix((rad, Vector((0, 0, 1)).cross(rad), Vector((0, 0, 1)))).transposed()
        mb.box(rad * (GR - 0.0075 - L / 2), (L, 0.0016 if major else 0.001, 0.0006), M["ink"], rot=rot)
    mb.cyl((0, 0, 0.0045), (0, 0, 0.0052), GR - 0.0035, M["clear"], segs=64)
    gauge = mb.to_object(coll, root)
    gauge.matrix_world = gm
    gauge.matrix_parent_inverse = Matrix()
    mb = _MB("EQ_Gauge_Needle")
    mb.box((0, 0.0085, 0.0021), (0.0016, 0.025, 0.0008), M["needle"], bevel=0.0003)
    mb.cyl((0, 0, 0.0012), (0, 0, 0.0035), 0.0028, M["ink"], segs=24, bevel=0.0006)
    needle = mb.to_object(coll, gauge)
    needle.rotation_euler = (0, 0, math.radians(30))  # ~running pressure

    # ---- pipes
    pv = M
    # suction
    mb = _MB("EQ_Pipe_Suction")
    _pipe_run(mb, [(SUCTION_XY[0], 0, STUB_BOTTOM), (SUCTION_XY[0], 0, zc), (-0.16, 0, zc)], pv)
    _union(mb, (-0.205, 0, zc), (1, 0, 0), pv)
    mb.to_object(coll, root)
    # discharge
    mb = _MB("EQ_Pipe_Discharge")
    HZ, DX = 0.86, 0.16
    _pipe_run(mb, [(-0.55, 0, 0.50), (-0.55, 0, HZ), (DX, 0, HZ), (DX, 0, 0.30), (0.33, 0, 0.30)], pv)
    _union(mb, (-0.55, 0, 0.475), (0, 0, 1), pv)
    _union(mb, (FX - FR - 0.025, 0, 0.30), (-1, 0, 0), pv)
    mb.to_object(coll, root)
    # return
    mb = _MB("EQ_Pipe_Return")
    _pipe_run(mb, [(0.81, 0, 0.30), (RETURN_XY[0], 0, 0.30), (RETURN_XY[0], 0, STUB_BOTTOM)], pv)
    _union(mb, (FX + FR + 0.025, 0, 0.30), (1, 0, 0), pv)
    mb.to_object(coll, root)

    # ---- check valve on the discharge riser (bonnet faces the viewer)
    fz = M["fitting"]
    cv = Vector((-0.55, 0, 0.648))
    mb = _MB("EQ_CheckValve")
    body = [(0.0, -0.075), (HUB_R + 0.0015, -0.075), (HUB_R + 0.0015, -0.069), (HUB_R, -0.068),
            (HUB_R, -0.045), (0.048, -0.030), (0.053, -0.010), (0.053, 0.010), (0.048, 0.030),
            (HUB_R, 0.045), (HUB_R, 0.068), (HUB_R + 0.0015, 0.069), (HUB_R + 0.0015, 0.075), (0.0, 0.075)]
    mb.revolve(body, fz, Matrix.Translation(cv), segs=48, bevel=0.0015)
    mb.cyl(cv, cv + Vector((0, -0.072, 0)), 0.034, fz, segs=48, bevel=0.002)
    mb.ribbed_nut(cv + Vector((0, -0.058, 0)), (0, -1, 0), 0.041, 0.024, fz, ribs=12)
    mb.cyl(cv + Vector((0, -0.082, 0)), cv + Vector((0, -0.086, 0)), 0.030, M["clear"], segs=48,
           bevel=0.0012)
    mb.to_object(coll, root)

    # ---- true-union ball valve on the top run
    bv = Vector((-0.195, 0, HZ))
    mb = _MB("EQ_BallValve")
    ax = Vector((1, 0, 0))
    mb.revolve([(0.0, -0.045), (0.040, -0.045), (0.050, -0.028), (0.053, 0.0), (0.050, 0.028),
                (0.040, 0.045), (0.0, 0.045)], fz, _align(ax, bv), segs=48, bevel=0.002)
    for sgn in (-1, 1):
        d = ax * sgn
        mb.ribbed_nut(bv + d * 0.040, d, 0.047, 0.032, fz, ribs=14)
        mb.cyl(bv + d * 0.070, bv + d * 0.098, HUB_R, fz, segs=40, bevel=0.0015)
        mb.cyl(bv + d * 0.093, bv + d * 0.098, HUB_R + 0.0018, fz, segs=40, bevel=0.001)
    mb.cyl(bv + Vector((0, 0, 0.04)), bv + Vector((0, 0, 0.066)), 0.019, fz, segs=32, bevel=0.002)
    mb.cyl(bv + Vector((0, 0, 0.066)), bv + Vector((0, 0, 0.076)), 0.006, M["steel"], segs=16)
    bvo = mb.to_object(coll, root)
    mb = _MB("EQ_BallValve_Handle")
    hz0 = 0.076
    mb.cyl((0, 0, hz0 - 0.004), (0, 0, hz0 + 0.010), 0.014, M["charcoal"], segs=32, bevel=0.002)
    mb.box((-0.055, 0, hz0 + 0.005), (0.12, 0.024, 0.010), M["charcoal"], bevel=0.0035, bsegs=2)
    mb.box((-0.110, 0, hz0 + 0.002), (0.016, 0.030, 0.016), M["charcoal"], bevel=0.005, bsegs=2)
    handle = mb.to_object(coll, bvo, location=(0, 0, 0))
    handle.location = bv
    handle.matrix_parent_inverse = Matrix()

    root["suction_stub"] = (SUCTION_XY[0], SUCTION_XY[1], 0.0)
    root["return_stub"] = (RETURN_XY[0], RETURN_XY[1], 0.0)
    root["stub_bottom_z"] = STUB_BOTTOM
    root["pad_top_z"] = PAD_H
    root["pipe_od"] = 2 * PIPE_R
    return root


# --------------------------------------------------------------------------- relief valve

def _spring_builder(length, mats, name="HRV_Spring"):
    """Helix (closed & ground ends) hanging down from local z=0 by `length`."""
    mb = _MB(name)
    Rc, rw = 0.0150, 0.0015
    end_turns, active = 0.85, 4.6
    total = 2 * end_turns + active
    solid_pitch = 2 * rw * 1.02
    active_pitch = (length - 2 * rw - 2 * end_turns * solid_pitch) / active
    steps = int(total * 36)
    pts = []
    for s in range(steps + 1):
        turns = total * s / steps
        if turns <= end_turns:
            z = turns * solid_pitch
        elif turns <= end_turns + active:
            z = end_turns * solid_pitch + (turns - end_turns) * active_pitch
        else:
            z = end_turns * solid_pitch + active * active_pitch + (turns - end_turns - active) * solid_pitch
        a = TAU * turns
        pts.append(Vector((Rc * math.cos(a), Rc * math.sin(a), -(rw + z))))
    mb.sweep(pts, rw, mats, segs=12)
    return mb


def make_valve(open_fraction=0.0, collection=None, name="HRV"):
    coll = _target_collection(collection)
    brass = _material("CB_Brass", "#D9A74A", rough=0.28, metal=1.0)
    cut = _material("CB_Brass_Cut", "#E8C277", rough=0.42, metal=0.85)
    bore = _material("CB_Brass_Bore", "#9C7433", rough=0.45, metal=1.0)
    epdm = _material("CB_EPDM", "#1B1B1D", rough=0.75)
    steel = _material("CB_Steel", "#C9CDD2", rough=0.24, metal=1.0)
    f = max(0.0, min(1.0, float(open_fraction)))

    root = _empty(name, coll, size=0.08)
    root["open_fraction"] = f
    try:
        ui = root.id_properties_ui("open_fraction")
        ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description="0 closed .. 1 fully lifted")
    except Exception:
        pass
    root["lift_m"] = VALVE_LIFT

    # ---- static body: full top flange, half-shell lower body (+Y half only -> open toward -Y)
    mb = _MB("HRV_Body")
    flange = [(0.0505, 0.0), (0.0650, 0.0), (0.0680, -0.0028), (0.0680, -0.0080), (0.0545, -0.0080),
              (0.0545, -0.0175), (0.0505, -0.0175), (0.0505, -0.0015)]
    mb.revolve(flange, brass, segs=96, bevel=0.0007)
    shell = [(0.0385, -0.0130), (0.0507, -0.0130), (0.0507, -0.0220), (0.0470, -0.0260)]
    z, pitch = -0.030, 0.006
    while z > -0.128:
        shell += [(0.0470, z), (0.0445, z - pitch / 2)]
        z -= pitch
    shell += [(0.0470, z), (0.0470, -0.1340), (0.0450, -0.1500), (0.0300, -0.1500), (0.0300, -0.1430),
              (0.0360, -0.1400), (0.0360, -0.0160)]
    mb.revolve(shell[::-1], brass, segs=64, a0=0.0, a1=math.pi, cap_mat=cut)
    # spider guide (hub + three back ribs), its section reads through the cut
    mb.revolve([(0.0045, -0.0580), (0.0100, -0.0580), (0.0100, -0.0500), (0.0045, -0.0500)], brass, segs=32)
    for deg in (40, 90, 140):
        a = math.radians(deg)
        rad = Vector((math.cos(a), math.sin(a), 0))
        rot = Matrix((rad, Vector((0, 0, 1)).cross(rad), Vector((0, 0, 1)))).transposed()
        mb.box(rad * 0.0235 + Vector((0, 0, -0.0540)), (0.0270, 0.0040, 0.0070), brass, rot=rot, bevel=0.0006)
    mb.to_object(coll, root)

    # ---- spring (static object, compresses via shape key)
    top = -0.0580
    L0 = 0.0580
    mb = _spring_builder(L0, steel)
    spring = mb.to_object(coll, root)
    spring.location = (0, 0, top)
    co = [v.co.copy() for v in spring.data.vertices]
    spring.shape_key_add(name="Basis", from_mix=False)
    sk = spring.shape_key_add(name="Compressed", from_mix=False)
    tmp = _spring_builder(L0 - VALVE_LIFT, steel, name="_tmp")
    tme = bpy.data.meshes.new("_tmp_spring")
    tmp.bm.to_mesh(tme)
    tmp.bm.free()
    for i, v in enumerate(tme.vertices):
        sk.data[i].co = v.co
    bpy.data.meshes.remove(tme)
    del co

    # ---- moving group
    mov = _empty("HRV_Moving", coll, root, size=0.03)
    mb = _MB("HRV_Disk")
    disk = [(0.0, 0.0008), (0.0120, 0.0008), (0.0140, 0.0), (0.0440, 0.0), (0.0460, -0.0018),
            (0.0460, -0.0080), (0.0440, -0.0090), (0.0, -0.0090)]
    mb.revolve(disk, brass, segs=96, bevel=0.0005)
    mb.revolve([(0.0040, -0.0085), (0.0110, -0.0085), (0.0110, -0.0170), (0.0040, -0.0170)], brass, segs=32)
    for sx in (-1, 1):  # spanner holes
        mb.cyl((sx * 0.026, 0, -0.0035), (sx * 0.026, 0, 0.0002), 0.0042, bore, segs=24)
    mb.to_object(coll, mov)
    mb = _MB("HRV_ORing")
    mb.torus((0, 0, -0.0105), (0, 0, 1), 0.0410, 0.0025, epdm, segs=96, rsegs=20)
    mb.to_object(coll, mov)
    mb = _MB("HRV_Stem")
    zl = top - L0  # washer seat (spring bottom) when closed
    mb.cyl((0, 0, -0.012), (0, 0, zl - 0.012), 0.0035, steel, segs=24)
    mb.cyl((0, 0, zl), (0, 0, zl - 0.003), 0.0195, steel, segs=48, bevel=0.0006)
    mb.cyl((0, 0, zl - 0.003), (0, 0, zl - 0.010), 0.0075, steel, segs=6, bevel=0.0008)
    mb.to_object(coll, mov)

    # ---- drivers: root["open_fraction"] -> lift + spring compression
    def _drive(owner, path, index, expr):
        fc = owner.driver_add(path, index) if index is not None else owner.driver_add(path)
        drv = fc.driver
        drv.type = "SCRIPTED"
        var = drv.variables.new()
        var.name = "f"
        var.type = "SINGLE_PROP"
        var.targets[0].id = root
        var.targets[0].data_path = '["open_fraction"]'
        drv.expression = expr
        for m in list(fc.modifiers):
            fc.modifiers.remove(m)

    _drive(mov, "location", 2, "clamp(f, 0.0, 1.0) * %.4f" % VALVE_LIFT)
    _drive(sk, "value", None, "clamp(f, 0.0, 1.0)")
    mov.location.z = VALVE_LIFT * f
    sk.value = f
    return root
