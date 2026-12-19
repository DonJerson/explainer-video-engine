"""Pack the pool's six prop collections, including their Blender asset previews."""
from math import radians
from pathlib import Path
import sys

import bpy

POOL = Path(__file__).resolve().parent
sys.path.insert(0, str(POOL))
sys.path.insert(0, str(POOL.parents[2] / 'blender'))
from engine.render import configure
from engine.studio import Studio, aim, rgb
from duck import make_duck
from equipment import make_equipment, make_valve
from engine.construction import make_hose, make_nozzle, make_trowel

ROOT = POOL.parent
OUT = ROOT/'output'/'ConcreteBoat'
CATALOG = [
    ('01  Goggled duck',make_duck,'Duck',(.284,-.73,.354),(0,0,.096),.048,
     'Yellow vinyl, a waterline pivot and removable cobalt goggles. Source mesh by Plat251, CC0.'),
    ('02  Pool pump and filter',make_equipment,'Equipment',(1.81,-4.14,1.95),(0,0,.505),0,
     'Connected motor, strainer, union fittings, pressure gauge and cartridge filter. Origin at grade.'),
    ('03  Relief valve',make_valve,'HRV',(.092,-.393,.074),(0,0,-.059),.150,
     'Cutaway with a real compression spring. Adjust HRV open_fraction from 0 to 1 for 28 mm of lift.'),
    ('04  Garden hose',make_hose,'Hose',(.31,-.65,.76),(-.32,.196,.008),.021,
     'Green 30 mm hose. The brass mouth is at the origin. Repose the editable spline for the rim shot.'),
    ('05  Shotcrete nozzle',make_nozzle,'Nozzle',(.292,-.83,.472),(-.249,0,.019),.052,
     'Orange shotcrete tip with a separate blue feed line. Sprays along local +X. Turn Nozzle_Tap about Z.'),
    ('06  Plaster trowel',make_trowel,'Trowel',(.294,-.606,.352),(0,0,.032),0,
     'Stainless finishing trowel, 360 mm long. The origin sits at the underside of the plate.'),
]


def preview(collection,path):
    # Build a custom preview from the collection's own render, without linking
    # a preview image as an external dependency in the .blend.
    im=bpy.data.images.load(str(path),check_existing=False)
    im.scale(256,256)
    p=collection.preview_ensure()
    p.image_size=(256,256)
    p.image_pixels_float[:]=im.pixels[:]
    bpy.data.images.remove(im)


def build(device='AUTO'):
    if not bpy.app.background:
        raise RuntimeError("Use the library script in its own background Blender process.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dst=OUT/'Assets'
    dst.mkdir(parents=True,exist_ok=True)
    st=Studio()
    sc=st.scene
    sc.name="Concrete Boat | Asset library"
    sc.world=bpy.data.worlds.new('Studio')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=rgb('D9E6F1')
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.32
    configure(st,900,32,device)
    sc.render.resolution_y=900
    sc.view_settings.exposure=-.50
    bpy.context.preferences.filepaths.save_version=0
    groups=[]
    for label,build_asset,key,eye,look,floor,description in CATALOG:
        st.group(label)
        c=st.collection
        root=build_asset(collection=c)
        assert root.name==key
        c.asset_mark()
        c.asset_data.description=description
        c.asset_data.author='Concrete Boat' if key!='Duck' else 'Plat251 / Concrete Boat'
        for tag in ['pool','engineering',key.lower(),'metric']:
            c.asset_data.tags.new(tag)
        groups.append((root,c))
        c.hide_render=True

    st.group("00  REVIEW LIGHTS")
    mat=st.mat("Backdrop","8394A1",.81)
    plane=st.box("Studio floor",(0,0,-.015),(210,210,.03),mat)
    data=bpy.data.cameras.new('Review lens')
    data.lens=63
    data.clip_start=.002
    camera=st.add('Review',data)
    sc.camera=camera
    keylight=st.light('Side key','AREA','FFF4DC',12,(-.62,-.62,.9),(0,0,.1),.65)
    rim=st.light('Edge','AREA','D7F6FF',9,(.65,.4,.68),(0,0,.1),.44)
    fill=st.light('Fill','AREA','DFEDFF',4,(.35,-.63,.39),(0,0,.1),.52)
    strip=st.light('Brass highlight','AREA','FFE9BB',0.,(-.108,-.111,.153),(0,0,-.047),.046)
    strip.data.shape='RECTANGLE'
    strip.data.size_y=.188
    def rig(eye,look,floor,k):
        strip.data.energy=.76 if k<.8 else 0.
        camera.location=eye
        aim(camera,look)
        plane.location.z=-.015-floor-.0005
        for ob,pos,power,width in [(keylight,(-.58,-.58,.87),13.,.58),(rim,(.6,.43,.56),10.,.35),
                                   (fill,(.41,-.54,.41),3.9,.47)]:
            ob.location=[v*k for v in pos]
            aim(ob,look)
            ob.data.energy=power*k*k
            ob.data.size=width*k
    for idx,(root,c) in enumerate(groups):
        _,_,slug,eye,look,floor,_=CATALOG[idx]
        c.hide_render=False
        if slug=='HRV':
            root['open_fraction']=1.
            root.update_tag()
        rig(eye,look,floor,[1.,6.2,.54,1.55,1.39,.92][idx])
        target=dst/(slug+'.png')
        sc.render.filepath=str(target)
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        preview(c,target)
        if slug=='HRV':
            root['open_fraction']=0.
            root.update_tag()
        c.hide_render=True
    offsets = [(-1.30,-.23,.048),(0,.24,0),(1.26,-.26,.15),
               (-.55,-1.08,.021),(.32,-.775,.052),(.82,-.775,.0005)]
    for (root,c),pos in zip(groups,offsets,strict=True):
        c.hide_render=False
        root.location=pos
        # Dragging a collection out of the browser drops its authored pivot at
        # the cursor, even though the assets are spaced out for review.
        c.instance_offset=pos
    rig((1.74,-5.55,2.58),(0,-.14,.391),0.,7.)
    plane.location.z=-.0155
    sc.render.resolution_x=1440
    sc.render.resolution_y=900
    data.lens=58
    sc.render.filepath="//Assets/Lineup.png"
    sc['units']='metres / Z up / camera along +Y'
    sc['usage']='Append a collection, or add this directory as an asset library. The valve control is HRV → Custom Properties → open_fraction.'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Concrete-Boat-Assets.blend'),compress=True)
    print('Asset library saved', [c.name for _,c in groups])


if __name__=='__main__':
    build(sys.argv[-1] if '--' in sys.argv and sys.argv[-1]!='--' else 'AUTO')
