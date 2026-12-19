"""Deterministic particle trajectories in Geometry Nodes.

Each point has a release frame, flight time and a landing position. All timings
are in Blender frames. There is no simulation cache or dependency on playback
order, so the artist can scrub a saved scene directly to a grain's impact.
"""
import bpy
import numpy as np
from mathutils import Vector


def group(mat, subdivisions, smooth, stick):
    name = f'Flight • {mat.name} • {subdivisions} • {int(smooth)}{int(stick)}'
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    g=bpy.data.node_groups.new(name,'GeometryNodeTree')
    for io in ['INPUT','OUTPUT']:
        g.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def n(kind,x,y,**kwargs):
        ob=g.nodes.new(kind)
        ob.location=(x,y)
        for k,v in kwargs.items():
            setattr(ob,k,v)
        return ob
    ln=g.links.new
    def feed(v,socket):
        if isinstance(v,bpy.types.NodeSocket):
            ln(v,socket)
        else:
            socket.default_value=v
    def val(name,y,vector=False):
        attr=n('GeometryNodeInputNamedAttribute',-1220,y,data_type='FLOAT_VECTOR' if vector else 'FLOAT')
        attr.inputs['Name'].default_value=name
        return attr.outputs['Attribute']
    def op(kind,a,b,x,y,vector=False):
        o=n('ShaderNodeVectorMath' if vector else 'ShaderNodeMath',x,y,operation=kind)
        feed(a,o.inputs[0])
        feed(b,o.inputs['Scale' if kind=='SCALE' else 1])
        return o.outputs[0]
    data=n('NodeGroupInput',-1210,820)
    out=n('NodeGroupOutput',1310,780)
    t=n('GeometryNodeInputSceneTime',-1220,600).outputs['Frame']
    age=op('SUBTRACT',t,val('birth',385),-990,610)
    phase=op('DIVIDE',age,val('duration',137),-777,560)
    missing=op('LESS_THAN',phase,0.,-548,788)
    if not stick:
        dead=op('GREATER_THAN',phase,1.,-548,985)
        missing=op('MAXIMUM',missing,dead,-328,958)
    discard=n('GeometryNodeDeleteGeometry',-93,880,domain='POINT')
    ln(data.outputs[0],discard.inputs['Geometry'])
    ln(missing,discard.inputs['Selection'])
    u=op('MINIMUM',phase,1.,-540,487)
    linear=op('SCALE',val('travel',-124,True),u,-300,332,True)
    curve=op('MULTIPLY',op('SUBTRACT',1.,u,-510,70),u,-300,80)
    curve=op('MULTIPLY',curve,val('arch',-329),-80,58)
    delta=n('ShaderNodeCombineXYZ',132,87)
    ln(curve,delta.inputs['Z'])
    offset=op('ADD',linear,delta.outputs[0],357,394,True)
    move=n('GeometryNodeSetPosition',600,887)
    ln(discard.outputs[0],move.inputs['Geometry'])
    ln(offset,move.inputs['Offset'])
    spin=op('SCALE',val('spin',-545,True),u,-184,-320,True)
    euler=n('FunctionNodeEulerToRotation',450,-285)
    ln(op('ADD',spin,val('orientation',-820,True),170,-320,True),euler.inputs[0])
    ico=n('GeometryNodeMeshIcoSphere',20,656)
    ico.inputs['Subdivisions'].default_value=subdivisions
    geo=ico.outputs[0]
    if smooth:
        shade=n('GeometryNodeSetShadeSmooth',248,661)
        ln(geo,shade.inputs[0])
        geo=shade.outputs[0]
    paint=n('GeometryNodeSetMaterial',432,635)
    ln(geo,paint.inputs['Geometry'])
    paint.inputs['Material'].default_value=mat
    inst=n('GeometryNodeInstanceOnPoints',1022,840)
    ln(move.outputs[0],inst.inputs['Points'])
    ln(paint.outputs[0],inst.inputs['Instance'])
    ln(euler.outputs[0],inst.inputs['Rotation'])
    ln(val('radii',-1050,True),inst.inputs['Scale'])
    ln(inst.outputs[0],out.inputs[0])
    return g


class Flight:
    def __init__(self):
        self.start=[]
        self.data={k:[] for k in ['birth','duration','travel','arch','spin','orientation','radii']}

    def add(self, start, end, first, last, radii, *, arch=0., spin=(0,0,0), rotation=(0,0,0)):
        assert last>first
        self.start.append(tuple(start))
        for name,value in zip(self.data,[first,last-first,tuple(Vector(end)-Vector(start)),
                                         4*arch,tuple(spin),tuple(rotation),tuple(radii)]):
            self.data[name].append(value)

    def build(self,st,name,mat,subdivisions=1,smooth=False,stick=False,parent=None):
        if not self.start:
            return
        ob=st.mesh(name,self.start,[],mat,parent=parent)
        for k,values in self.data.items():
            array=np.asarray(values,dtype=np.float32)
            vector=array.ndim==2
            attr=ob.data.attributes.new(k,'FLOAT_VECTOR' if vector else 'FLOAT','POINT')
            attr.data.foreach_set('vector' if vector else 'value',array.ravel())
        mod=ob.modifiers.new('Ballistic paths','NODES')
        mod.node_group=group(mat,subdivisions,smooth,stick)
        ob['particle_count']=len(self.start)
        ob['freeze_on_impact']=stick
        ob.cycles.use_motion_blur=False
        ob.cycles.use_deform_motion=False
        return ob

