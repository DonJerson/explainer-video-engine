"""Blender 5.3 --background --factory-startup -P v2/studio.py -- [--proof] shot ..."""
import bpy,sys,math
from mathutils import Vector
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.path[:0]=[str(here.parents[2]/'blender'),str(here.parent/'blender')]
from direct import devices
import kit
args=sys.argv[sys.argv.index('--')+1:]
proof='--proof' in args
counts={'chair':156,'tie':189,'cover':120,'test':210,'filter':255,'bridge':126,
        'seep':180,'collector':147,'lines':144,'days':186,'treatment':114,'balance':156,'comparison':145,'bend':132,'boat':90,'patient':93,'layout':102,'basket':126,'hammer':75,'access':114}
for k in args:
    if k.startswith('-'):continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.mat.cache_clear()
    import importlib
    importlib.reload(kit)
    mod='steel' if k in ('chair','tie','cover') else 'pipes' if k in ('test','filter') else 'models'
    module=importlib.reload(importlib.import_module(mod))
    s=bpy.context.scene
    s.render.engine='CYCLES'
    devices(s,'OPTIX')
    s.frame_start=1
    s.frame_end=counts[k]
    s.render.fps=30
    s.render.resolution_x=s.render.resolution_y=432 if proof else 1080
    s.render.resolution_percentage=100
    s.render.film_transparent=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.compression=10
    s.render.use_persistent_data=True
    s.cycles.samples=5 if proof else 14
    s.cycles.max_bounces=4
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPTIX'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('Softbox')
    w.color=(.47,.57,.7)
    s.world=w
    module.build(k)
    for pos,power,size,color in [((-4,-5,7),820,5,(1,.89,.73)),((4,-3,3),410,4,(.64,.85,1)),((1,4,5),1070,3,(.8,.94,1))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        lamp=bpy.context.object
        lamp.data.energy=power
        lamp.data.size=size
        lamp.data.color=color
        lamp.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam=s.camera=bpy.context.object
    cam.data.type='ORTHO'
    for t in [0,1]:
        pos=(1.7-2.7*t,-13,1.8) if k in ('test','filter','balance','lines','bend') else (3.8-3.6*t,-13,4.9-1.7*t)
        if k=='tie':pos=(3-t*4,-13,7-2*t)
        if k=='layout':pos=(2-t*2,-7,13)
        if k in ('patient','hammer'):pos=(1.3,-14,1.1)
        if k=='comparison':pos=(.1,-15,1.3-.9*t)
        if k=='basket':pos=(1-t,-14,2)
        kit.key(cam,t,loc=pos,rot=(-Vector(pos)).to_track_quat('-Z','Y').to_euler())
        cam.data.ortho_scale=(5.65-.53*t) if k!='tie' else (3.3+2.3*t)
        if k in ('balance','basket','access'):cam.data.ortho_scale=5.93-.28*t
        if k=='comparison':cam.data.ortho_scale=5.77
        if k=='lines':cam.data.ortho_scale=5.5+.28*t
        cam.data.keyframe_insert(data_path='ortho_scale',frame=1+t*(s.frame_end-1))
    folder=here.parent/'work/v2'/('proof' if proof else 'studio')/k
    folder.mkdir(exist_ok=True,parents=True)
    if proof:
        for f in (1,s.frame_end//2,s.frame_end):
            s.frame_set(f)
            s.render.filepath=str(folder/f'{f:04}.png')
            bpy.ops.render.render(write_still=True)
    else:
        s.render.use_overwrite=False
        s.render.filepath=str(folder/'####')
        bpy.ops.render.render(animation=True)
