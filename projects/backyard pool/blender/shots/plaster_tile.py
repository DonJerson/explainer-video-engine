"""Finish the dry shell by hand, then set the ceramic and limestone courses."""
from math import pi, sin
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from basin import INNER, finish, offset, substrate
from engine.construction import make_trowel
from engine.studio import blend, grow, link, node, place, tree_of
from _walls_kit import age_material, bed_z, slab
from engine.animation import affix, cut, linear, visible
from stage import structural, yard
from water import FRONT

LEFT, STEP, PASSES = .674, .337, 5
LOW, HIGH = 1.642, 1.600
LIP = -.289


def stroke(i):
    """The same frame, height and width data drive the blade and the deposited coat."""
    center = LEFT + STEP*(i+.5)
    start = i*17+1
    # Keep the blade above the cove at the shallower end of its reach.
    foot = bed_z(INNER, center-.18)
    return center, start, foot


def coat(st):
    st.group('06  FINISH / TROWEL')
    dry = st.mat('Dry quartz','E1E8DE',.58,texture='plaster',size=.82,amount=.28,normal=.19)
    wet = age_material(st,'Trowelled quartz','E1E8DE',.58,'plaster',.82,.28,.17,
                       wet='B8CFC9',wet_rough=.3,cure=(2,38))
    # Stretch a fine grain along the direction of the finishing strokes.
    t,p=tree_of(wet)
    pos=node(t,'ShaderNodeNewGeometry',-1760,-830)
    scale=node(t,'ShaderNodeVectorMath',-1540,-830,operation='MULTIPLY')
    link(t,pos.outputs['Position'],scale)
    scale.inputs[1].default_value=(135.,12.,2.8)
    striae=node(t,'ShaderNodeTexNoise',-1330,-830)
    link(t,scale.outputs[0],striae,'Vector')
    striae.inputs['Scale'].default_value=1.
    striae.inputs['Detail'].default_value=3.6
    grain=node(t,'ShaderNodeBump',-410,-720)
    link(t,striae.outputs[0],grain,'Height')
    grain.inputs['Strength'].default_value=.18
    grain.inputs['Distance'].default_value=.0014
    link(t,p.inputs['Normal'].links[0].from_socket,grain,'Normal')
    link(t,grain.outputs['Normal'],p,'Normal')
    link(t,blend(t,p.inputs['Base Color'].links[0].from_socket,
                 striae.outputs[0],.075,-95,480,'MULTIPLY'),p,'Base Color')
    # The floor and returns are finished on an earlier pass. A broad section of
    # raw gunite remains on the back wall, bounded by the floor and tile band.
    st.prism('Skim • floor & returns', INNER+offset(.042)[::-1], FRONT-.006, 1.641, dry, .003)
    strip = LEFT+PASSES*STEP
    for a,b in [(-3.004,LEFT),(strip,3.004)]:
        outline=[(a,LIP),(a,bed_z(INNER,a)),*[p for p in INNER[1:-1] if a<p[0]<b],(b,bed_z(INNER,b)),(b,LIP)]
        st.prism('Previous passes',outline, HIGH,LOW,dry)
    tool = make_trowel(st.collection)
    tool.rotation_euler.x = pi/2+.023
    # Paste gathers in front of the blade. The row of small lobes shares the
    # blade's rigid frame and recedes as the trowel lifts away from the wall.
    bead = st.empty('Roll of plaster', (0,.058,-.022), tool)
    build_up = st.mat('Paste','D7E8E0',.29,texture='plaster',size=.41,amount=.33,normal=.38)
    rng=Random(819)
    for i in range(23):
        st.oval('Quartz paste',((i-11)*.0143,rng.uniform(-.007,.006),rng.uniform(-.003,.001)),
                (rng.uniform(.022,.044),rng.uniform(.017,.029),rng.uniform(.011,.018)),build_up,3,parent=bead)
    bead_keys=[]
    moves=[]
    for i in range(PASSES):
        x,f,z0=stroke(i)
        # Do not slide the next pass sideways. Retract, reposition, then press
        # the blade flat. The stock meshes never change their object transforms.
        start=z0+.058
        end=LIP-.047
        moves += [(f-.65,(x,1.569,start)),(f,(x,1.597,start)),
                  (f+13,(x,1.597,end)),(f+14,(x,1.49,end+.038))]
        if i+1<PASSES:
            xx,_,zz=stroke(i+1)
            moves += [(f+15,(xx,1.433,zz+.172))]
        bead_keys += [(f-.9,0.),(f+.12,1.),(f+11.8,1.),(f+13.1,0.)]
        u=np.linspace(x-STEP/2,x+STEP/2,57)
        X,Q=np.meshgrid(u,np.linspace(0.,1.,221))
        Z=z0+(LIP-z0)*Q
        # Shared boundaries let adjacent strokes knit together without a gap.
        # Match the zero displacement at the top joint and cove.
        def wobble(j):
            if j in [0,PASSES]:
                return 0.
            bottom=max(stroke(j-1)[2],stroke(j)[2])
            return (.004*sin(j)+.005*np.sin(Z*13+j)+.002*np.sin(Z*55+j)
                    +.0011*np.sin(119*Z+j)) * np.clip((Z-bottom)*20,0,1) * np.clip((LIP-Z)*30,0,1)
        a=(X-x)/STEP+.5
        X=X+wobble(i)*(1-a)+wobble(i+1)*a
        B=np.stack((X,np.full_like(X,LOW-.0005),Z),axis=-1)
        F=B.copy()
        F[:,:,1]=HIGH
        # Departure time of the blade's upper edge. Grain breaks up the wet edge
        # by a few millimetres. Full depth is reached before the trailing edge.
        nose=start+.041
        T=f+(Z-nose)*13/(end-start)+.074*np.sin(91*X+Z*4)+.044*np.cos(152*X)
        T=np.maximum(T, f-.20)
        ob=slab(st, 'Plaster • pass %02d'%(i+1), B, F, T, wet, duration=.63, lumps=.004,
                lump_scale=27,shape=[(f,0.),(f+22,1.)])
        ob['blade_center']=x
        ob['stroke']=[f,f+13]
        # An already floated fillet closes the strip below the blade.
        l,r=x-STEP*.5,x+STEP*.5
        bottom=[(l,bed_z(INNER,l)),*[p for p in INNER[1:-1] if l<p[0]<r],(r,bed_z(INNER,r))]
        if bottom[-1][1] < z0-.001:
            st.prism('Cove fillet', [(l,z0), *bottom, (r,z0)],HIGH,LOW,dry)
    place(tool,moves+[(85,(moves[-1][1][0]+.23,1.05,-.53))])
    linear(tool)
    grow(bead,bead_keys)
    visible(tool,end=85,children=True)
    glue=st.mat('Setting bed','C8BFAA',.84,texture='plaster',size=.45,amount=.35,normal=.34)
    st.box('Tile bed',(0,1.624,-.1439),(6.0,.04,.2878),glue)
    for j in range(32):
        st.box('Thinset ridges',(0,1.603,-.0045-.009*j),(6.,.002,.0034),glue,.0009)
    return tool


def masonry(st):
    finish(st)
    band=st.materials['Waterline white']
    rng=Random(215)
    for ob in list(st.collection.objects):
        x,y,z=ob.location
        if ob.name.startswith('Waterline'):
            bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.name.startswith('Ceramic'):
            # Use the local extents. The depsgraph may not have calculated
            # dimensions yet when constructing from a background session.
            back=abs(ob.data.vertices[0].co.x)>.05
            sign=1 if x>0 else -1
            row=round((z+.046)/-.096)
            if back:
                dest=87+((x+3)/6)*43+(2-row)*4
                delta=(0,-.146,0)
            else:
                dest=80+((y+1.6)/3.2)*60+(2-row)*2
                if y>1.38:
                    dest=143+(2-row)*1.6
                delta=(-sign*.137,0,0)
            landed=round(dest+rng.uniform(-.55,.55),2)
            affix(ob,landed,delta,4)
            if row==1:
                line=st.box('Ceramic • glaze stripe',
                            (0,-.0121,.033) if back else (-sign*.0126,0,.033),
                            (.133,.0028,.021) if back else (.0028,.13,.021),band,.0007,parent=ob)
                visible(line,landed-4)
        elif ob.name.startswith('Bullnose'):
            if abs(x)<3:
                dest=148+((x+2.695)/.49)*3.4
            else:
                j=(y+1.6)/(3.55/8)-.5
                dest=144+2.8*j if x<0 else 187+(7-j)*1.45
            affix(ob,round(dest,2),(0,0,.425),8)
        elif ob.name.startswith('Limestone paver'):
            dest=151+((x+4)/8)*36+(3-y)*3+rng.uniform(-1.,1.)
            affix(ob,round(dest,2),(0,0,.24),6)


def build(st,shot):
    st.scene.render.motion_blur_shutter=.053
    yard(st, (1,202,48,13))
    st.light('Steel • flag','AREA','FFF5DF',12.,(1.65,.45,-.14),(1.42,1.56,-.9),.83)
    substrate(st)
    structural(st)
    coat(st)
    masonry(st)
    cut(st,'01 • Skim coat',[
        (1,(.08,.62,-1.),(.85,1.61,-1.35),39),
        (14,(.34,.25,-.69),(1.013,1.61,-.731),36),
        (28,(.62,.15,-.68),(1.208,1.61,-.908),35),
        (48,(1.00,-.099,-.62),(1.535,1.61,-.99),35),
        (72,(1.53,-.69,-.58),(2.06,1.61,-1.12),35),
        (83,(1.70,.04,-.20),(2.16,1.61,-.445),37)],5.6)
    cut(st,'02 • Set glazed tiles',[
        (84,(-2.881,.59,.026),(-2.28,1.59,-.16),34),
        (96,(-2.57,.68,.095),(-1.859,1.59,-.137),36),
        (113,(-1.63,.27,.22),(-.92,1.59,-.15),35)],3.8)
    cut(st,'02b • Around the return',[
        (114,(2.85,.29,.25),(1.342,1.59,-.12),33),
        (130,(2.79,.26,.28),(2.095,1.59,-.15),34),
        (145,(2.93,-.09,.46),(2.56,1.59,-.15),34)],4.3)
    cut(st,'03 • Dress the edge',[
        (146,(-1.65,-.49,.86),(-2.35,1.55,-.095),36),
        (169,(.31,-.77,1.16),(.26,1.63,-.073),33),
        (190,(1.67,-1.65,1.56),(2.11,1.42,-.23),31),
        (210,(1.77,-3.88,1.31),(1.58,.86,-.52),29)],5.6)
