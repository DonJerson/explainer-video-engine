"""Shared Blender builders. Coordinates in metres, Z up, section seen from -Y."""
from __future__ import annotations

import json
from math import cos, radians, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
MAPS = HERE / "assets" / "materials"
LIBRARY = json.loads((MAPS / "manifest.json").read_text())
ZERO = (0., 0., 0.)
UP = Vector((0, 0, 1))


def rgb(value):
    if not isinstance(value, str):
        return tuple(value)
    value = value.strip('#')
    def linear(n):
        v = int(n, 16) / 255
        return v / 12.92 if v < .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(linear(value[k:k+2]) for k in (0, 2, 4)) + (1.,)


def node(tree, kind, x, y, **fields):
    n = tree.nodes.new(kind)
    n.location = (x, y)
    for key, value in fields.items():
        setattr(n, key, value)
    return n


def link(tree, src, target, key=0):
    tree.links.new(src, target.inputs[key])
    return target


def ramp(tree, source, stops, x, y, mode='LINEAR'):
    out = node(tree, 'ShaderNodeValToRGB', x, y)
    colors = out.color_ramp
    colors.interpolation = mode
    colors.elements.remove(colors.elements[-1])
    for i, (p, col) in enumerate(stops):
        stop = colors.elements.new(p) if i else colors.elements[0]
        stop.position = p
        stop.color = rgb(col)
    link(tree, source, out)
    return out.outputs[0]


def blend(tree, one, two, factor, x, y, how="MIX"):
    m = node(tree, 'ShaderNodeMixRGB', x, y, blend_type=how)
    for i, v in enumerate([factor, one, two]):
        if isinstance(v, bpy.types.NodeSocket):
            link(tree, v, m, i)
        else:
            m.inputs[i].default_value = v if i == 0 else rgb(v)
    return m.outputs[0]


def nm(tree, operation, a, b, x, y):
    n = node(tree, 'ShaderNodeMath', x, y, operation=operation)
    for idx, v in enumerate([a, b]):
        if isinstance(v, bpy.types.NodeSocket):
            link(tree, v, n, idx)
        else:
            n.inputs[idx].default_value = v
    return n.outputs[0]


def param(socket, keys):
    for frame, value in keys:
        socket.default_value = value
        socket.keyframe_insert('default_value', frame=frame)


def place(obj, keys):
    for frame, position in keys:
        obj.location = position
        obj.keyframe_insert("location", frame=frame)
    return obj


def move_by(obj, keys):
    """Like place(), but offsets from where the object was built (st.cyl/st.box put the origin
    at the part's centre, so absolute place() keys teleport it). keys: [(frame, (dx, dy, dz))]."""
    base = obj.location.copy()
    for frame, offset in keys:
        obj.location = base + Vector(offset)
        obj.keyframe_insert("location", frame=frame)
    obj.location = base
    return obj


def parent_keep(child, parent):
    """Parent without the jump: the child keeps its current world placement. Uses the parent's
    basis, which is valid before the depsgraph has evaluated parent.matrix_world. (attach() below
    parents without an inverse, so the child's location becomes parent-relative.)"""
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_basis.inverted()
    return child


def orient(obj, keys):
    for frame, angles in keys:
        obj.rotation_euler = tuple(map(radians, angles))
        obj.keyframe_insert("rotation_euler", frame=frame)
    return obj


def grow(obj, keys):
    base = obj.scale.copy()
    for frame, amount in keys:
        obj.scale = base * max(.00001, amount)
        obj.keyframe_insert("scale", frame=frame)
    return obj


def aim(obj, point, axis='-Z', up='Y'):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat(axis, up).to_euler()
    return obj


def attach(obj, parent):
    obj.parent = parent
    return obj


def tree_of(material):
    tree = material.node_tree
    return tree, tree.nodes.get("Principled BSDF")


class Batch:
    """Join small repeating surfaces once. Keeps the .blend outliner readable."""
    def __init__(self):
        self.v = []
        self.f = []
        self.indices = []

    def add(self, verts, faces, slot=0):
        o = len(self.v)
        self.v.extend(verts)
        for face in faces:
            self.f.append(tuple(o + i for i in face))
            self.indices.append(slot)

    def build(self, st, name, mats, **kw):
        obj = st.mesh(name, self.v, self.f, mats, **kw)
        obj.data.polygons.foreach_set('material_index', self.indices)
        return obj


class Studio:
    def __init__(self, look="reference", time="day", collection=None):
        self.look = look
        self.time = time
        self.night = time == 'night'
        self.gold = time == 'golden'
        self.storm = time == 'storm'
        self.soft = look == 'soft'
        self.film = look == 'cinema'
        self.tex_strength = {'reference': 1, 'soft': .16, 'cinema': 1.8}[look]
        self.scene = bpy.context.scene
        self.materials = {}
        self.groups = {}
        if collection is None:
            self.group("00  CAMERA")
        else:
            self.collection = collection

    def group(self, label):
        if label not in self.groups:
            self.groups[label] = bpy.data.collections.new(label)
            self.scene.collection.children.link(self.groups[label])
        self.collection = self.groups[label]

    def add(self, name, data, position=ZERO, parent=None):
        obj = bpy.data.objects.new(name, data)
        self.collection.objects.link(obj)
        obj.location = position
        if parent is not None:
            obj.parent = parent
        return obj

    def transfer(self, root):
        for obj in [root, *root.children_recursive]:
            for group in list(obj.users_collection):
                group.objects.unlink(obj)
            self.collection.objects.link(obj)
        return root

    def empty(self, name, pos=ZERO, parent=None):
        e = self.add(name, None, pos, parent)
        e.empty_display_type = 'PLAIN_AXES'
        e.empty_display_size = .11
        return e

    def mat(self, name, color, rough=.54, metal=0., *, emission=None, power=0., coat=0.,
            texture=None, size=1., amount=.36, normal=0.):
        if name in self.materials:
            return self.materials[name]
        m = self.materials[name] = bpy.data.materials.new(name)
        m.diffuse_color = rgb(color)
        m.use_nodes = True
        t, p = tree_of(m)
        p.inputs['Base Color'].default_value = rgb(color)
        p.inputs['Roughness'].default_value = rough
        p.inputs['Metallic'].default_value = metal
        p.inputs['Coat Weight'].default_value = coat
        if power:
            p.inputs['Emission Color'].default_value = rgb(emission or color)
            p.inputs['Emission Strength'].default_value = power
        if texture:
            # A fixed world scale keeps tile and soil grain the same across objects.
            geom = node(t, 'ShaderNodeNewGeometry', -1280, 370)
            scale = node(t, 'ShaderNodeVectorMath', -1080, 370, operation='SCALE')
            scale.inputs['Scale'].default_value = 1 / size
            link(t, geom.outputs['Position'], scale)
            meta = LIBRARY[texture]['files']
            def sample(key, y):
                tex = node(t, 'ShaderNodeTexImage', -870, y, projection='BOX', projection_blend=.18)
                tex.image = bpy.data.images.load(str(MAPS / meta[key]['file']), check_existing=True)
                link(t, scale.outputs[0], tex)
                return tex
            sampled = sample('albedo', 390)
            mix = blend(t, color, sampled.outputs[0], min(.94, amount * self.tex_strength), -470, 390)
            link(t, mix, p, 'Base Color')
            if normal:
                # Derive small-scale relief from luminance. Box mapping has no tangent UVs.
                bump = node(t, 'ShaderNodeBump', -350, -100)
                bump.inputs['Strength'].default_value = min(.8, normal * self.tex_strength)
                bump.inputs['Distance'].default_value = size * .003
                link(t, sampled.outputs[0], bump, 'Height')
                link(t, bump.outputs[0], p, 'Normal')
        return m

    def mesh(self, name, verts, faces, mat=None, *, position=ZERO, parent=None,
             bevel=0., segments=3, smooth=False, outward=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        if outward:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(mesh)
            bm.free()
        mesh.update()
        if mat:
            for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
                mesh.materials.append(m)
        obj = self.add(name, mesh, position, parent)
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if bevel:
            b = obj.modifiers.new("Edge radius", "BEVEL")
            b.width = bevel * (1.53 if self.soft else 1.)
            b.segments = segments
            b.harden_normals = True
            b.limit_method = 'ANGLE'
            b.angle_limit = radians(24)
            obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
        return obj

    def box(self, name, center, dims, mat, bevel=0., parent=None, segments=3):
        x, y, z = [d / 2 for d in dims]
        v = [(i*x,j*y,k*z) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        f = [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
        return self.mesh(name, v, f, mat, position=center, bevel=bevel, parent=parent, segments=segments)

    def oval(self, name, center, radii, mat, cuts=2, parent=None, smooth=True):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=cuts, radius=1.)
        data = bpy.data.meshes.new(name)
        bm.to_mesh(data)
        bm.free()
        data.materials.append(mat)
        data.polygons.foreach_set('use_smooth', [smooth] * len(data.polygons))
        obj = self.add(name, data, center, parent)
        obj.scale = radii
        return obj

    def cyl(self, name, start, end, r, mat, sides=28, bevel=0., parent=None, r2=None):
        a, b = Vector(start), Vector(end)
        axis = b - a
        h = axis.length / 2
        v = [(rad*cos(tau*i/sides), rad*sin(tau*i/sides), z)
             for z,rad in ((-h,r),(h,r if r2 is None else r2)) for i in range(sides)]
        f = [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        f.extend([tuple(reversed(range(sides))),tuple(range(sides,2*sides))])
        ob = self.mesh(name, v, f, mat, position=(a+b)*.5, parent=parent, bevel=bevel)
        ob.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
        if sides >= 12:
            for face in ob.data.polygons[:sides]:
                face.use_smooth = True
        return ob

    def tube(self, name, points, radius, mat, *, parent=None, cyclic=False, resolution=3):
        data = bpy.data.curves.new(name, 'CURVE')
        data.dimensions = '3D'
        data.bevel_depth = radius
        data.bevel_resolution = resolution
        data.use_fill_caps = True
        s = data.splines.new("POLY")
        s.points.add(len(points)-1)
        for point, coord in zip(s.points, points):
            point.co = (*coord, 1.)
        s.use_cyclic_u = cyclic
        data.materials.append(mat)
        return self.add(name, data, parent=parent)

    def ring(self, name, center, axis, radius, tube, mat, parent=None, segs=56):
        q = UP.rotation_difference(Vector(axis).normalized())
        pts = [q @ Vector((radius*cos(tau*i/segs), radius*sin(tau*i/segs),0)) for i in range(segs)]
        obj = self.tube(name, pts, tube, mat, parent=parent, cyclic=True)
        obj.location = center
        return obj

    def prism(self, name, outline, y0, y1, mat, bevel=0., parent=None):
        """Extrude an ordered XZ polygon to two Y coordinates."""
        v = [(x,y,z) for y in (y0,y1) for x,z in outline]
        k = len(outline)
        faces = [tuple(range(k)), tuple(reversed(range(k,2*k)))]
        faces.extend([(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)])
        return self.mesh(name, v, faces, mat, bevel=bevel, outward=True, parent=parent)

    def light(self, name, kind, color, energy, pos, target=None, width=1.):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = rgb(color)[:3]
        if kind == 'AREA':
            data.shape = 'DISK'
            data.size = width
        if kind == 'POINT':
            data.shadow_soft_size = width
        if kind == 'SUN':
            data.angle = radians(width)
        obj = self.add(name, data, pos)
        if target is not None:
            aim(obj, target)
        return obj


def bend_path(points, radius=.09, steps=8):
    """Round orthogonal PVC joints with tangent, constant-radius arcs."""
    p = list(map(Vector, points))
    result = [p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        u, v = (a-b).normalized(), (c-b).normalized()
        rr = min(radius, .49*(a-b).length, .49*(c-b).length)
        center = b + rr*(u+v)
        for k in range(steps + 1):
            theta = tau*k/(4*steps)
            result.append(center - rr*(v*cos(theta)+u*sin(theta)))
    result.append(p[-1])
    return result
