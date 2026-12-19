"""Miniature cutaway primitives for the pool's studio inserts."""
import bpy
from mathutils import Vector
from functools import lru_cache

@lru_cache(None)
def mat(color, metal=0, rough=.4):
    m=bpy.data.materials.new(color)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    rgb=[(int(color[i:i+2],16)/255)**2.2 for i in (0,2,4)]
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m

steel=mat('8797a7',.77,.27)
dark=mat('172635',.24)
gold=mat('ffa91a',.38,.27)
white=mat('edf3ef',.09,.32)
blue=mat('009fe3',.24,.22)
concrete=mat('aaa69e',.04,.81)
copper=mat('da7331',.66,.29)

def finish(o,name,m,bevel=0):
    o.name=name
    o.data.materials.append(m)
    if bevel:
        b=o.modifiers.new('Round edges','BEVEL')
        b.width=bevel
        b.segments=3
        b.harden_normals=True
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o

def box(name,center,size,mat,bevel=.035):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object
    for v in o.data.vertices:
        for i in range(3): v.co[i]*=size[i]
    return finish(o,name,mat,bevel)

def rod(name,start,end,radius,mat):
    a,b=Vector(start),Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=radius,depth=(b-a).length,location=(a+b)*.5)
    o=bpy.context.object
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    return finish(o,name,mat,min(.016,radius*.13))

def ball(name,center,radius,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=radius,location=center)
    o=bpy.context.object
    for p in o.data.polygons: p.use_smooth=True
    return finish(o,name,mat)

def tube(name,points,radius,mat):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=radius
    curve.bevel_resolution=3
    curve.use_fill_caps=True
    sp=curve.splines.new('POLY')
    sp.points.add(len(points)-1)
    for v,pt in zip(sp.points,points): v.co=(*pt,1)
    o=bpy.data.objects.new(name,curve)
    bpy.context.collection.objects.link(o)
    return finish(o,name,mat)

def key(obj,t,loc=None,scale=None,rot=None):
    for prop,value in [('location',loc),('scale',scale),('rotation_euler',rot)]:
        if value is None: continue
        setattr(obj,prop,value)
        obj.keyframe_insert(data_path=prop,frame=1+(bpy.context.scene.frame_end-1)*t)
    return obj
