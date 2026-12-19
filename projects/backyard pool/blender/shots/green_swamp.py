"""Fast fill, summer sun sweep and a bloom of floating algae."""
from math import sin,cos,radians,pi,tau,sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from engine.construction import make_hose
from engine.grains import Flight
from engine.material_motion import keyed_mesh
from engine.animation import cut, linear, visible
from engine.studio import blend,grow,link,nm,node,orient,param,place,rgb,tree_of
from water import SURFACE
from _care_kit import (algae_flecks,bob,clouds,duck,leaf_mesh,leaf_plan,pool_water,
                       sample,smooth,yard)

LAST=143
MURK=[(1,0.),(43,0.),(60,.054),(73,.232),(95,.84),(109,1.),(LAST,1.)]
POUT=(2.905,.388,.123)
END_DUCK=Vector((.558,.134,SURFACE))


def fill_height(f):
    return -1.947+1.822*smooth((f+3)/31)


def wet_lining(quartz,levels):
    t,p=tree_of(quartz)
    pos=node(t,'ShaderNodeNewGeometry',-1634,1473)
    z=node(t,'ShaderNodeSeparateXYZ',-1393,1491)
    link(t,pos.outputs['Position'],z)
    lev=node(t,'ShaderNodeValue',-1345,1223)
    lev.label='Surface elevation'
    param(lev.outputs[0],levels)
    d=nm(t,'SUBTRACT',lev.outputs[0],z.outputs['Z'],-1211,1422)
    m=nm(t,'MULTIPLY_ADD',d,38.,-922,1462)
    m.node.inputs[2].default_value=.5
    m.node.use_clamp=True
    old=p.inputs['Base Color'].links[0].from_socket
    link(t,blend(t,'E1E8DE',old,m,-213,641),p,'Base Color')
    old=p.inputs['Emission Strength'].links[0].from_socket
    link(t,nm(t,'MULTIPLY',old,m,-206,-428),p,'Emission Strength')


def hose(st):
    st.group('07  FILL')
    h=make_hose(st.collection)
    h.location=POUT
    h.rotation_euler.z=pi
    knots=bpy.data.objects['Hose_Spline'].data.splines[0].bezier_points
    for p in list(knots)[3:]:
        p.co.x-=.332
        p.co.z=-.064
    bpy.data.objects['Hose_Feed'].location=knots[-1].co
    mat=st.mat('Jet • clear water','71DFFE',.092,emission='59BBF6',power=.41,coat=.6)
    n,m=16,94
    theta,u=np.meshgrid(np.arange(n)*tau/n,np.linspace(0,1,m))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(m-1) for i in range(n)]
    def impact(f):
        # Refill from the deep end so the rising surface meets the jet from frame one.
        z=fill_height(f)
        x=POUT[0]-.79*sqrt(POUT[2]-z)
        return Vector((x,POUT[1],z))
    def jet(f):
        end=impact(f)
        r=.022/(1+.53*u)*(1+.1*np.sin(6*theta-u*14.+f))
        x=POUT[0]+(end.x-POUT[0])*u
        z=POUT[2]+(end.z-POUT[2])*(u*u)
        return np.stack([x+u*r*np.cos(theta),POUT[1]+r*np.sin(theta),z+r*np.cos(theta)],axis=-1)
    flow=keyed_mesh(st,'Refill • free jet',range(1,30),jet,faces,mat,smooth=[True]*len(faces))
    visible(flow,None,28)
    drops=Flight()
    rng=Random(450)
    for i in range(750):
        f=rng.uniform(-4.,28.)
        dt=rng.uniform(1.,6.)
        r=rng.uniform(.004,.019)
        drops.add(impact(f),impact(f+dt)+Vector((rng.uniform(-.116,.25),rng.uniform(-.12,.12),-.017)),
                  f,f+dt,(r,r,r*1.21),arch=rng.uniform(.031,.158))
    drops.build(st,'Refill • spatter',mat,2,True)
    visible(h,None,36,True)


def summer(st):
    st.group('01  SKY & LIGHT')
    clouds([(1,-8.),(37,-6.),(91,12.),(LAST,13.1)])
    sun=bpy.data.objects['Sun']
    disc=st.mat('Solar disk','FFCB49',.83,emission='FFE697',power=2.53)
    ball=st.oval('Sun • disk',(0,0,0),(2.975,2.975,2.975),disc,4)
    ball.visible_shadow=ball.visible_diffuse=ball.visible_glossy=False
    disc.cycles.emission_sampling='NONE'
    visible(ball,37,96)
    for f in [1,36,*range(37,97,3),96,106,142]:
        t=smooth((f-37)/59)
        ball.location=(-38.+76.*t,65.,10.05+30.36*sin(pi*t))
        ball.keyframe_insert('location',frame=f)
        q=smooth((f-35)/68)
        v=Vector((-5.+12.*q,-2.+3.1*q,5.6+2.3*sin(q*pi)))
        sun.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        sun.keyframe_insert('rotation_euler',frame=f)
        sun.data.energy=4.26+1.87*sin(pi*q)-.76*q
        sun.data.keyframe_insert('energy',frame=f)
        sun.data.color=rgb('FFF1D1' if q<.61 else 'FFE0B8')[:3]
        sun.data.keyframe_insert('color',frame=f)
    linear(ball)


def autumn_leaf(st,leaf):
    ob=leaf_mesh(st,'Windfall',leaf['color'],leaf['size']*.139)
    x,y=leaf['x'],leaf['y']
    at=leaf['land']
    a=leaf['sway']
    for f in [*range(at-29,at,3),at,at+3,at+7,at+13,LAST]:
        dt=max(0,at-f)
        height=dt*.082 if dt>0 else .006
        u=dt/29
        ob.location=(x+.86*u+.242*sin(dt*.32)*cos(a),y+.235*sin(dt*.49)+.561*u*sin(a),SURFACE+height)
        ob.rotation_euler=(.61*sin(dt*.431),.78*sin(dt*.58)+radians(leaf['tilt']),radians(leaf['rot'])+dt*.17)
        ob.keyframe_insert('location',frame=f)
        ob.keyframe_insert('rotation_euler',frame=f)
    visible(ob,at-29)
    return ob


def bloom(st):
    st.group('11  BLOOM')
    for leaf in leaf_plan():
        autumn_leaf(st,leaf)
    for ob,threshold,p,a in algae_flecks(st,lambda f:sample(MURK,f),count=224):
        f=next((f for f in range(42,111) if sample(MURK,f)>threshold),108)
        grow(ob,[(f-4,0.),(f+5,1.)])
        visible(ob,f-3)
        place(ob,[(j,Vector(p)+Vector((.066*sin(a+j*.087),0,.036*cos(a+j*.152)))) for j in range(42,LAST+8,8)])
    yellow=rosettes(st)
    bubbles(st,yellow)


def rosettes(st,release=None):
    rng=Random(238)
    # Clusters begin the filtration shot exactly where this one leaves them.
    yellow=st.mat('Duckweed','ABCC47',.53,coat=.24)
    dark=st.mat('Duckweed shade','70852C',.54)
    for k in range(23):
        x,y=rng.uniform(-2.64,2.64),rng.uniform(-1.38,1.27)
        if k<4:
            x,y=[(.59,-.158),(.379,.164),(.764,.032),(.348,-.051)][k]
        start=rng.uniform(70,110)
        group=st.empty('Floating rosette',(x,y,SURFACE+.009))
        for i in range(11):
            r=rng.uniform(.007,.022)
            a=i*2.4
            ob=st.oval('Leaflet',(.021*sqrt(i)*cos(a),.022*sqrt(i)*sin(a),rng.uniform(-.001,.002)),
                       (r,r*.68,.0026),yellow if i%3 else dark,2,parent=group)
            ob.rotation_euler.z=a
        if release is None:
            grow(group,[(start,.002),(start+11,1.)])
            place(group,[(start,(x-.066,y+.015,SURFACE+.008)),(LAST,(x,y,SURFACE+.006))])
        else:
            release(group,Vector((x,y,SURFACE+.006)),k)
    return yellow


def bubbles(st,yellow):
    rng=Random(132)
    slime=st.mat('Gas bubble','809B38',.112,coat=.88)
    for i in range(21):
        a=rng.uniform(0,tau)
        r=rng.uniform(.019,.049)
        fr=96+2*i+rng.uniform(-3.,3.)
        x=END_DUCK.x+(.209+.15*cos(a*2))*cos(a)
        y=END_DUCK.y+(.271+.05*cos(a*3))*sin(a)-.013
        dome=st.oval('Bubble',(x,y,SURFACE-.01),(r,r,r*.85),slime,3)
        grow(dome,[(fr-5,.003),(fr,1.),(fr+1,.001)])
        ripple=st.ring('Bubble • pop',(x,y,SURFACE+.006),(0,0,1),r,.0016,yellow)
        grow(ripple,[(fr,.032),(fr+2,1.1),(fr+9,2.37)])
        visible(ripple,fr,fr+8)


def build(st,shot):
    quartz,_=yard(st,pad=False)
    levels=[(f,fill_height(f)) for f in [*range(1,29,2),28,143]]
    pool_water(st,levels,MURK,LAST,quartz=quartz)
    wet_lining(quartz,levels)
    hose(st)
    summer(st)
    drift=[(f,(2.218-1.66*smooth((f-1)/109),-.63+.764*smooth((f-1)/101),fill_height(f)),
            -3-23*sin(f*.052)+12*sin(f*.117)) for f in [*range(1,142,4),143]]
    loc,rot=bob(range(1,151,5),amp=.004)
    root,body=duck(st,drift)
    place(body,loc)
    # Preserve the longer reaction keys after the glug.
    orient(body,rot[:19])
    for ob in root.children:
        if ob.name.startswith('Wake'):
            visible(ob,None,74)
    orient(body,[(99,(4,-3,0)),(102,(-10,-9,4)),(108,(1,8,-7)),
                 (120,(8,3,-2)),(135,(3,-9,0)),(143,(4,-3,0))])
    bloom(st)
    flag=st.light("Water • glint","AREA","FFF5CA",4.4,(.121,-.411,.631),(.55,.135,.033),.55)
    visible(flag,97)
    cut(st,'01 • Holds water',[
        (1,(-1.722,-10.76,2.808),(-.092,-.231,-.833),26),
        (24,(-.886,-10.316,2.19),(.115,-.19,-.48),26),
        (36,(-.471,-9.942,1.48),(.123,-.171,-.29),26)],4.8)
    cut(st,'02 • A hot week',[
        (37,(-.224,-11.166,1.182),(.07,-.386,.697),25),
        (59,(.034,-10.77,1.391),(.13,-.382,.834),25),
        (78,(.237,-10.021,1.98),(.285,-.339,.591),26),
        (96,(.731,-7.841,2.67),(.613,-.22,-.149),29)],5.1)
    cut(st,'03 • Pea soup',[
        (97,(.838,-3.584,1.623),(.594,.133,-.082),39),
        (112,(.782,-1.653,.582),(.575,.115,-.093),41),
        (135,(.582,-.991,.214),(.547,.105,-.062),43),
        (143,(.528,-.964,.201),(.566,.109,-.052),44)],3.7)
