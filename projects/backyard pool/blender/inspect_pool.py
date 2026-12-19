"""Use the Blender Lab MCP to validate production files in isolated CLI sessions."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import socket
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]
BLENDER=ROOT.parents[1]/'blender'
OUTPUT=ROOT/'output'/'ConcreteBoat'
SHOTS={'00-Floor':(1,57,25), '01-Valve':(58,270,169), '02-Night':(1,150,70), '03-Reveal':(1,150,147)}

# Kept short for agent use. Only open the known generated files and return
# counts, rig positions and exceptions, not thousands of mesh coordinates.
INSPECT="""
import bpy
sc=bpy.context.scene
images=[i for i in bpy.data.images if i.source=='FILE' and i.filepath and i.packed_file is None]
result={'scene':sc.name,'objects':len(sc.objects),'frame_range':[sc.frame_start,sc.frame_end],
        'render':[sc.render.resolution_x,sc.render.resolution_y,sc.render.fps],
        'packed_images':sum(i.packed_file is not None for i in bpy.data.images),
        'unpacked':[im.name for im in images], 'camera':sc.camera.name if sc.camera else None,
        'assets':{c.name:list(c.preview_ensure().image_size) for c in bpy.data.collections if c.asset_data}}
if result['assets']:
    result['toolkit']={'hose_length':sc.objects['Hose']['hose_length'],
        'hose_curve':sc.objects['Hose_Spline'].data.splines[0].type,
        'outlet':sc.objects['Nozzle']['emission_axis'],
        'blade_mm':[round(v*1000,2) for v in sc.objects['Trowel_Blade'].dimensions]}
if 'Duck' in sc.objects:
    result['duck']=[round(x,3) for x in sc.objects['Duck_Body'].dimensions]
    result['goggles']=all(n in sc.objects for n in ['Duck_GoggleFrame','Duck_GoggleStrap','Duck_GoggleLenses'])
if 'Equipment' in sc.objects:
    root=sc.objects['Equipment']
    result['suction']=list(root['suction_stub'])
    result['return']=list(root['return_stub'])
if sc.get('shot')=='valve' or result['assets']:
    rig=sc.objects['HRV']
    lift=[]
    for f,frac in [(150,0.),(154,1.),(251,0.)]:
        if result['assets']:
            rig['open_fraction']=frac
            rig.update_tag()
            bpy.context.view_layer.update()
        else:
            sc.frame_set(f)
        stem=sc.objects['HRV_Moving']
        spring=sc.objects['HRV_Spring'].data.shape_keys.key_blocks['Compressed']
        lift.append([round(stem.location.z*1000,3),round(spring.value,4)])
    result['lift_mm_and_compression']=lift
"""

PUBLISH="""
import bpy
sc=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
sc.frame_start=start
sc.frame_end=end
sc.frame_set(example)
sc.render.filepath='//renders/'+label+'/####'
sc['editorial_start_zero_based']={'00-Floor':0,'01-Valve':57,'02-Night':270,'03-Reveal':420}[label]
sc['description']='Concrete Boat | Source plate at 30 fps. Captions and sound are added during editing.'
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.overlay.show_overlays=False
            a.spaces.active.shading.color_type='MATERIAL'
            a.spaces.active.clip_start=.005
for ob in sc.objects:
    if ob.name.startswith('Jet') and hasattr(ob.cycles,'use_deform_motion'):
        ob.cycles.use_deform_motion=False
bpy.ops.wm.save_as_mainfile(filepath=target,compress=True,check_existing=False)
result={'saved':bpy.data.filepath}
"""


async def mcp_exec(client,path,code):
    answer=await client.call_tool('execute_blender_code_for_cli',{'blend_file':str(path),'code':code})
    if answer.isError:
        raise RuntimeError(str(answer.content[0].text))
    doc=answer.structuredContent or json.loads(answer.content[0].text)
    if set(doc)=={'result'}:
        doc=doc['result']
    if doc.get('status')=='error':
        raise RuntimeError(doc['message'])
    return doc


def check(data,label):
    if data['unpacked'] or not data['camera']:
        raise ValueError(f'Missing textures or camera in {label}: {data}')
    if label=='library':
        assert len(data['assets'])==6 and all(v==[256,256] for v in data['assets'].values()),data
        kit=data['toolkit']
        assert abs(kit['hose_length']-3.5)<.025 and kit['hose_curve']=='BEZIER',kit
        assert kit['outlet']=='+X' and kit['blade_mm']==[360.,115.,1.9],kit
    else:
        assert data['render']==[1080,1920,30], data
        assert data['frame_range']==list(SHOTS[label][:2]),data
    if label in ('01-Valve','library'):
        assert data['lift_mm_and_compression']==[[0.,0.],[28.,1.],[0.,0.]],data
    if label in ('library','02-Night','03-Reveal'):
        assert data['goggles'] and .31<data['duck'][1]<.33,data
    if label!='01-Valve':
        assert abs(data['return'][0]-data['suction'][0]-.97)<1e-5,data


async def run(publish,labels):
    # A reserved, non-listening socket prevents contacting any open artist's
    # bridge during a background file check.
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1',0))
        env={**os.environ,'BLENDER_MCP_HOST':'127.0.0.1','BLENDER_MCP_PORT':str(reserved.getsockname()[1])}
        params=StdioServerParameters(command=str(BLENDER/'bin'/'mcp-server.sh'),env=env)
        report={}
        async with stdio_client(params) as (r,w), ClientSession(r,w) as client:
            await client.initialize()
            tool_names={t.name for t in (await client.list_tools()).tools}
            assert 'execute_blender_code_for_cli' in tool_names
            for label in labels:
                if label=='library':
                    path=OUTPUT/'Concrete-Boat-Assets.blend'
                else:
                    path=OUTPUT/'Blender'/(label+'.blend')
                    if publish:
                        path.parent.mkdir(parents=True,exist_ok=True)
                        src=ROOT/'work'/'pilot'/(label+'.blend')
                        if not src.is_file():
                            raise FileNotFoundError(src)
                        code=f'start,end,example={SHOTS[label]!r}\ntarget={str(path)!r}\nlabel={label!r}\n'
                        saved=await mcp_exec(client,src,code+PUBLISH)
                        assert saved['saved']==str(path),saved
                if not path.is_file():
                    raise FileNotFoundError(path)
                result=await mcp_exec(client,path,INSPECT)
                check(result,label)
                report[label]=result
                print('PASS',label,json.dumps(result),flush=True)
        if len(report)==5:
            (OUTPUT/'Scene-checks.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--publish',action='store_true',help='Refresh the output copies from work/pilot before inspecting them')
    ap.add_argument('labels',nargs='*',help='One or more shot names, or library. Omit to inspect all.')
    opts=ap.parse_args()
    labels=opts.labels or ['library',*SHOTS]
    for name in labels:
        if name not in ('library',*SHOTS):
            ap.error('Unknown file label '+name)
    asyncio.run(run(opts.publish,labels))
