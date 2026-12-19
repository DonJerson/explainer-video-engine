"""Rekey rain on the original 3D sets and render to an isolated directory."""
import bpy, sys
from pathlib import Path
project=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(project.parents[1]/'blender'), str(project/'blender'),str(project/'blender/shots')]
from _storm_kit import animate_rain
from direct import devices
s=bpy.context.scene
devices(s,'OPTIX')
boss='E11-' in bpy.data.filepath
sheets=[o for o in s.objects if o.name.startswith('Rain sheet')]
assert len(sheets)==2
animate_rain(sheets,s.frame_end,25 if boss else 0)
s.render.resolution_x=1080
s.render.resolution_y=1920
s.render.resolution_percentage=100
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.32
s.cycles.samples=22
s.cycles.adaptive_threshold=.04
s.render.use_persistent_data=True
s.render.use_overwrite=False
s.render.use_placeholder=False
def restrict_water():
    """Intersect vertical water columns with the rigid underside at each shape key.

    A Boolean on the animated water mesh can briefly fill the shell. Limiting
    the column heights directly preserves topology and the waterline material.
    """
    from buoyancy_boss import Pose,LEFT,RIGHT,tremble
    from basin import offset
    from mathutils import Vector
    pose=Pose(LEFT,RIGHT,tremble)
    obj=next(o for o in s.objects if o.name.startswith('Groundwater') and 'under the shell' in o.name)
    obj.modifiers.remove(obj.modifiers['Minus the moving shell'])
    keys=obj.data.shape_keys.key_blocks
    n=len(obj.data.vertices)//4
    assert n==120
    for i,block in enumerate(keys):
        f=148 if i==0 else int(float(block.name.split()[0]))
        M=pose.matrix(f)
        underside=[M@Vector((x,0,z)) for x,z in offset(.226)[1:-1]]
        for j in range(n):
            x=block.data[j].co.x
            hits=[a.z+(b.z-a.z)*(x-a.x)/(b.x-a.x) for a,b in zip(underside,underside[1:])
                  if min(a.x,b.x)<=x<=max(a.x,b.x) and abs(b.x-a.x)>1e-6]
            limit=min(hits) if hits else (underside[0 if x<0 else -1].z)
            bottom=block.data[j].co.z
            for q in [n+j,3*n+j]:
                v=block.data[q].co
                v.z=max(bottom+.0004,min(limit+.001,v.z))
                if i==0:obj.data.vertices[q].co.z=v.z
    obj.data.update()
    print('Clipped',len(keys),'water profiles to the shell',flush=True)

if boss:
    restrict_water()
    if '--lift-only' not in sys.argv:
        s.frame_start,s.frame_end=1,147
        s.render.filepath=str(project/'work/v2/rain/b####')
        bpy.ops.render.render(animation=True)
    s.frame_start,s.frame_end=148,285
    s.render.filepath=str(project/'work/v2/rain/lift####')
else:
    s.render.filepath=str(project/'work/v2/rain/a####')
bpy.ops.render.render(animation=True)
