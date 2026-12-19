"""Five shovel loads, a flexing garden hose and the first duck splash."""
from math import sin,cos,tau,pi,sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from duck import make_duck
from engine.earthmover import excavator,pose
from engine.grains import Flight
from engine.material_motion import volume,keyed_mesh
from engine.animation import cut, linear, visible
from stage import splash, yard
from engine.studio import blend,grow,link,node,orient,place,tree_of
from _walls_kit import ground,bed_z,smooth
from _earth import FLOAT,IMPACTS,PIT,SPOUT,fill,hose_rig,profile,soil_fleck,spoil,stakes
from water import FRONT,wake


def excavation(st):
    st.group('04A  EARTHWORK')
    # Turf stays at grade until the teeth cut it. Exposed soil always uses
    # world-space mapping so the cut doesn't stretch the surface texture.
    turf=st.mat('Sod • peeled','765138',.91,texture='soil',size=1.31,amount=.63,normal=.53)
    t,p=tree_of(turf)
    geo=node(t,'ShaderNodeNewGeometry',-1021,-616)
    z=node(t,'ShaderNodeSeparateXYZ',-815,-616)
    link(t,geo.outputs['Position'],z)
    mask=node(t,'ShaderNodeMapRange',-589,-607,clamp=True)
    link(t,z.outputs['Z'],mask,'Value')
    mask.inputs['From Min'].default_value=-.105
    mask.inputs['From Max'].default_value=-.027
    col=p.inputs['Base Color'].links[0].from_socket
    link(t,blend(t,col,'67AD32',mask.outputs[0],-74,504),p,'Base Color')
    X,Y=np.meshgrid(np.linspace(-3.354,3.354,223),np.linspace(FRONT,1.936,62))
    B=profile(X)-.018
    noise=.034*np.sin(21*X+12*Y)+.052*np.cos(17*Y-6*X)+.076*np.sin(6*X+8*Y)
    def removed(f):
        depth=np.zeros_like(X)
        for k,(a,center) in enumerate(IMPACTS):
            if f<a-.56:
                continue
            limit= .5*(IMPACTS[k+1][1]+center) if k<4 else 3.87
            edge=np.clip(.5+(limit-X+noise)/.308,0.,1.)
            bite=np.clip((f-a+.31+noise*1.4-(X-center)*.52)/2.42,0.,1.)
            depth=np.maximum(depth,edge*bite*bite*(3-2*bite))
        return -.01+depth*(B+.01)
    slots=[1]+[a+k for a,_ in IMPACTS for k in [-1,0,1,2,3,4]]
    plug=volume(st,'Dig • soil remaining',X,Y,B,removed,slots,[turf,turf])
    visible(plug,end=51)
    # Distance from each cut to the downhill edge is evaluated independently,
    # which leaves a graded bed rather than a vertically scaling box.
    plant=excavator(st)
    _,turn,boom,stick,bucket=plant
    earth=st.mat('Load • fresh earth','74442B',.89,texture='soil',size=.92,amount=.62,normal=.48)
    load=st.empty('Bucket load',(0,0,-.718),bucket)
    rng=Random(809)
    st.oval('Packed soil',(.061,0,.267),(.469,1.48,.385),earth,3,load,False)
    for j in range(56):
        r=rng.uniform(.071,.169)
        st.oval('Load • clods',(rng.uniform(.20,.472),rng.uniform(-1.31,1.31),rng.uniform(.07,.35)),
                (r,r*1.136,r*.859),earth,1,load,False)
    path=[(1,(-2.05,.11,2.442),-11),(6,(-2.465,.11,1.766),13)]
    loads=[]
    birds=[Flight() for _ in range(4)]
    for i,(a,x) in enumerate(IMPACTS):
        z=bed_z(PIT,x)
        pile=x*.81
        path += [(a-2,(x-.03,.114,1.611),22),(a,(x,.114,1.187),34),
                 (a+1,(x-.017,.114,.864+z*.37),12),
                 (a+2.35,(x-.025,.114,.938+z),-6),
                 (a+3.22,(x+.061,.114,1.066+z),-33),
                 (a+4.37,(x+.134,.151,1.278),-49),
                 (a+5.41,(pile,2.363,2.492),-27),
                 (a+6.21,(pile,3.02,2.603),56)]
        loads.extend([(a,0.),(a+2.47,.99),(a+5.75,1.),(a+6.48,0.)])
        for j in range(144):
            start=a+rng.uniform(-.24,1.07)
            p=(x+rng.uniform(-.22,.285),rng.uniform(-1.46,1.39),-.021)
            dx=rng.uniform(-.723,.706)
            end=(max(-3.19,min(3.16,p[0]+dx)),p[1]+rng.uniform(-.16,.16),z)
            size=rng.uniform(.012,.071)
            birds[j%4].add(p,end,start,start+rng.uniform(4.85,7.),(size,size*.63,size*.8),
                           arch=rng.uniform(.52,1.28),spin=(i,-2.1,j*.26))
    path += [(55,(2.27,2.67,2.998),11),(61,(3.413,1.4,3.81),-21)]
    # Sample the IK at subframes as well as keys so blur cannot detach a pin.
    samples=[]
    for (a,p,ra),(b,q,rb) in zip(path,path[1:]):
        for f in np.linspace(a,b,max(2,int(5*(b-a))),endpoint=False):
            u=smooth((f-a)/(b-a))
            samples.append((float(f),Vector(p).lerp(Vector(q),u),ra+u*(rb-ra)))
    for args in samples:
        pose(plant,*args)
    for ob in [turn,boom,stick,bucket]:
        linear(ob)
    grow(load,loads)
    visible(plant[0],end=60,children=True)
    for batch,material in zip(birds,soil_fleck(st)):
        batch.build(st,'Dirt thrown by teeth',material)


def height(f):
    return -2.473+(2.473+FLOAT.z)*(1.-(1.-max(0,min(1,(f-84)/53)))**1.43)


def stream(st):
    st.group('07  HOSE')
    mat=st.mat('Hose • cold water','56CCEE',.12,coat=.31,emission='6DDAFF',power=.21)
    p=tree_of(mat)[1]
    p.inputs['IOR'].default_value=1.333
    p.inputs['Transmission Weight'].default_value=.48
    def jet(f):
        # x = v*t, z = z0 - g*t*t/2, evaluated up to the rising water line.
        d=SPOUT.z-max(height(f),-1.44)
        span=2.94*sqrt(2*d/9.81)
        return span,d
    n,m=16,79
    A,U=np.meshgrid(np.arange(n)*tau/n,np.linspace(0,1,m))
    def shape(f):
        span,d=jet(f)
        start=smooth((f-131)/6.)
        end=smooth((f-79)/6.)
        u=start+(end-start)*U
        radius=(.0111+.002*np.sin(35*u+f*1.7)+.0011*np.cos(A*5+11*u-f))*(1.+.25*u)
        r=radius/np.sqrt(1.+(d*2*u/span)**2)
        x=SPOUT.x+span*u+r*np.sin(A)*d*2*u/span
        y=SPOUT.y+radius*np.cos(A)+.004*np.cos(f+u*17)*u
        z=SPOUT.z-d*u*u+r*np.sin(A)
        return np.stack((x,y,z),axis=-1)
    faces=[]
    for j in range(m-1):
        for k in range(n):
            a=j*n+k
            b=j*n+(k+1)%n
            faces.append((a,b,b+n,a+n))
    col=keyed_mesh(st,'Hose • falling jet',range(79,138),shape,faces,mat,smooth=[True]*len(faces))
    visible(col,80,137)
    rng=Random(21)
    drops=Flight()
    for i in range(870):
        f=rng.uniform(85,136)
        span,d=jet(f)
        origin=SPOUT+Vector((span,0,-d+.003))
        rad=rng.uniform(.003,.012)
        dt=rng.uniform(2.,5.)
        goal=origin+Vector((rng.uniform(-.07,.192),rng.uniform(-.084,.084),max(0,height(f+dt)-origin.z)))
        drops.add(origin,goal,f,f+dt,(rad,rad,rad*1.45),arch=rng.uniform(.025,.119))
    drops.build(st,'Hose • splash',mat,2,True)
    return mat


def plop(st,mat):
    st.group('09  FIRST SWIM')
    duck=make_duck(collection=st.collection)
    loc=[]
    for f in range(122,147,2):
        h=.00545*(147-122)**2-.00545*(f-122)**2
        loc.append((f,FLOAT+Vector((.004*(f-147),0,h))))
    loc.extend((f,FLOAT+Vector((dx,0,z))) for f,dx,z in
               [(147,0,0),(149,.012,-.084),(154,.037,.045),(159,.061,-.026),
                (165,.085,.017),(173,.111,-.004),(180,.137,.003)])
    place(duck,loc)
    orient(duck,[(124,(11,-13,27)),(146,(-7,5,25)),(149,(-15,9,21)),(155,(12,-9,12)),
                 (161,(-5,7,3)),(168,(5,-3,-4)),(180,(-2,3,-9))])
    visible(duck,134,None,True)
    beads=st.mat('Water • crown','6AD5F6',.081,coat=.34)
    t,p=tree_of(beads)
    p.inputs['Transmission Weight'].default_value=.72
    p.inputs['IOR'].default_value=1.333
    p.inputs['Alpha'].default_value=.75
    splash(st,FLOAT,147,beads,.188,51)
    n=112
    a,u=np.meshgrid(np.arange(n)*tau/n,np.linspace(0,1,9))
    def crown(f):
        q=(f-147)/13
        height=max(0.,4*q*(1-q))
        h=.081+.03*np.cos(8*a+1.2)+.021*np.sin(13*a)+.008*np.sin(21*a)
        r=.111+.16*q+(.052*np.sin(1.46*pi*u)+.058*u)*height
        z=FLOAT.z-.021+u*height*h
        return np.stack([FLOAT.x+r*np.cos(a),FLOAT.y+r*np.sin(a),z],axis=-1)
    faces=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(8) for i in range(n)]
    cup=keyed_mesh(st,'Impact • lifted crown',range(147,161),crown,faces,beads,smooth=[True]*len(faces))
    visible(cup,147,160)
    ripple=st.empty('Landing ripples',FLOAT)
    wake(st,ripple)
    place(ripple,[(147,FLOAT),(180,FLOAT+Vector((.137,0,0)))])
    grow(ripple,[(150,.002),(159,1.)])
    return duck


def build(st,shot):
    st.scene.render.motion_blur_shutter=.065
    yard(st,(1,58,40,14,1.6,180))
    ground(st)
    excavation(st)
    spoil(st,True)
    stakes(st)
    hose_rig(st,True)
    mat=stream(st)
    water=fill(st,PIT,list(range(84,181,3)),height)
    visible(water,85)
    duck=plop(st,mat)
    st.group('01  SKY & LIGHT')
    lamp=st.light('Hose glint','AREA','FFF1DB',8.,(-2.891,-.945,.498),(-3.29,-.22,.04),.612)
    visible(lamp,54,91)
    cut(st,'01 • Break the turf',[
        (1,(-.189,-5.46,1.362),(-2.32,-.768,1.11),31),
        (11,(-1.07,-6.58,1.124),(-2.456,-.616,.696),31),
        (19,(-1.721,-9.36,2.601),(-1.159,-.357,.328),26),
        (36,(-2.84,-11.79,3.204),(.372,.082,.46),24),
        (53,(-1.462,-10.97,3.48),(.49,.021,.179),25)],4.)
    cut(st,'02 • Over the lip',[
        (54,(-2.925,-1.771,.453),(-3.456,-.123,.371),37),
        (71,(-3.061,-1.174,.186),(-3.404,-.145,.053),42),
        (80,(-3.058,-1.046,.121),(-3.288,-.20,.028),45),
        (91,(-2.813,-1.64,.221),(-3.135,-.208,-.095),41)],3.4)
    cut(st,'03 • Fill from the deep end',[
        (92,(-2.696,-11.97,2.55),(-.043,-.373,-.649),26),
        (113,(-2.05,-10.146,2.08),(-.318,-.454,-.59),25),
        (133,(-1.584,-6.79,1.319),(-1.305,-.367,-.452),27)],4.4)
    cut(st,'04 • The first swim',[
        (134,(-2.182,-2.197,.284),(-2.45,-.117,.283),39),
        (149,(-2.183,-1.709,.184),(-2.433,-.156,-.035),43),
        (180,(-2.29,-1.313,.037),(-2.326,-.196,-.081),42)],2.9)
