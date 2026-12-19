"""Generate a standalone, editable Blender shot and render frames on demand.

Run via blender/bin/pool.sh or Blender --background --factory-startup --python direct.py -- ...
"""
import argparse
from math import radians
from pathlib import Path
import sys

import bpy

POOL = Path(__file__).resolve().parent
if str(POOL) not in sys.path:
    sys.path.insert(0, str(POOL))

sys.path.insert(0, str(POOL.parents[2] / 'blender'))
from engine.studio import Studio
from engine.render import camera, configure, devices
from landscape import garden, light_set
from basin import complete_pool
from plumbing import filtration
import valve_shot


CAMERAS = {
    "valve": valve_shot.LENS,
    "floor":[
        (1, (.92,-4.13,.12), (1.88,-.83,-1.39), 26.5),
        (25, (1.31,-3.28,-1.41), (1.883,-1.46,-2.145), 31),
        (40, (1.49,-2.84,-1.91), (1.867,-1.61,-2.27), 35),
        (57, (1.884,-2.258,-2.066), (1.951,-1.638,-2.187), 42)],
    "section": [
        (1, (-1.62,-6.32,1.49), (.32,-.47,-.55),31),
        (150, (1.45,-5.76,.98), (.38,-.48,-.64),32)],
    "float": [
        (1,(-.53,-1.4,.285),(-.025,.15,.016),43),
        (150,(.64,-1.03,.122),(.351,.17,.006),41)],
    "wide":[
        (1,(-1.7,-6.15,.71),(.34,-.79,-.46),32),
        (150,(-2.45,-12.8,3.21),(.88,-.49,-.51),26.1)],
    "machine":[
        (1,(2.76,-2.04,.74),(4.37,1.14,.47),31),
        (150,(5.61,-2.05,1.01),(4.48,1.15,.51),31)],
}


def setup(view,look,time,width,samples,device,blur):
    if not bpy.app.background:
        raise RuntimeError('Use a fresh background Blender process to build a shot.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    st=Studio(look,time)
    if view=="valve":
        valve_shot.sump_light(st)
        configure(st,width,samples,device,blur)
        valve_shot.create(st)
        camera(st,CAMERAS[view],7.1)
        st.scene.name='Concrete Boat | Valve'
        st.scene['shot']=view
        st.scene['lighting']='Inspection lamp'
        return st.scene
    light_set(st)
    configure(st,width,samples,device,blur)
    garden(st)
    if view=='floor':
        from basin import substrate, shell, finish, fittings
        substrate(st)
        shell(st)
        finish(st)
        fittings(st)
        st.scene.frame_end=57
        st.group("01  SKY & LIGHT")
        st.light('Service lamp','AREA','FFEAC6',15.,(1.44,-2.14,-1.82),(1.932,-1.626,-2.19),.53)
        st.light('Wet aggregate','AREA','6CB4FF',6.,(2.4,-1.91,-2.38),(1.932,-1.65,-2.24),.39)
    else:
        complete_pool(st, (.12,.11) if view=="float" else (.12,-.94))
    filtration(st,animate=view=='wide')
    if view=='float':
        st.group('01  SKY & LIGHT')
        fill=st.light('Goggle reflection','AREA','B4ECFF' if st.night else 'FFF3D5', 2.5 if st.night else 7.5,
                      (.72,-.81,.415),(.08,.1,.07),.49)
        fill.data.shape='RECTANGLE'
        fill.data.size_y=.095
    focus = bpy.data.objects.get('Duck') if view=='float' else None
    aperture = {'float':2.2,'wide':5.2,'section':3.8,'machine':4.5,'floor':5.7}[view]
    camera(st,CAMERAS[view],aperture,focus)
    st.scene.name=f'Concrete Boat | {view} | {time}'
    st.scene['material_direction']=look
    st.scene['shot']=view
    st.scene['lighting']=time
    return st.scene


def render(opts):
    sc = setup(opts.shot,opts.look,opts.time,opts.width,opts.samples,opts.device,opts.blur)
    base=Path(opts.out).resolve()
    base.mkdir(exist_ok=True,parents=True)
    label=opts.name or '-'.join((opts.shot,opts.time,opts.look))
    sc.frame_set(opts.frame)
    print('Scene assembled',len(sc.objects),'objects',flush=True)
    if opts.save:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(base / (label+'.blend')),compress=True)
    if opts.build_only:
        return
    if opts.end is None:
        sc.render.filepath=str(base/(label+'.png'))
        bpy.ops.render.render(write_still=True)
    else:
        dst=base/label
        dst.mkdir(exist_ok=True)
        sc.render.filepath=str(dst/'####')
        sc.frame_start=opts.frame
        sc.frame_end=opts.end
        sc.render.use_overwrite=not opts.resume
        bpy.ops.render.render(animation=True)


def arguments(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--shot',choices=CAMERAS.keys(),default='section')
    p.add_argument('--look',choices=['reference','soft','cinema'],default='reference')
    p.add_argument('--time',choices=['day','golden','night','storm'],default='day')
    p.add_argument('--device',default='AUTO')
    p.add_argument('--width',type=int,default=540)
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--frame',type=int,default=57)
    p.add_argument('--end',type=int)
    p.add_argument('--out',default=str(POOL.parent/'work'/'pool-style'))
    p.add_argument('--name')
    p.add_argument('--save',action='store_true')
    p.add_argument('--blur',action='store_true')
    p.add_argument('--resume',action='store_true')
    p.add_argument('--build-only',action='store_true')
    return p.parse_args(argv)


if __name__=='__main__':
    render(arguments(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []))
