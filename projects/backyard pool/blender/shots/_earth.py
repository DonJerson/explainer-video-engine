"""The first two sequences share one hole, spoil bank, water and garden hose."""
from math import cos, sin, tau, radians
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from engine.construction import make_hose
from engine.grains import Flight
from engine.material_motion import volume
from engine.animation import linear, visible
from engine.studio import blend, grow, link, nm, node, param, place, tree_of
from water import FRONT,SURFACE,water_material
from _walls_kit import HOLE,bed_z,smooth

IMPACTS=[(11,-2.593),(20,-1.294),(29,0.),(38,1.326),(47,2.488)]
PIT=[(-3.362,-.013),*HOLE[1:-1],(3.362,-.013)]
SPOUT=Vector((-3.246,-.22,.032))
FLOAT=Vector((-2.458,-.196,-.202))


def profile(x,contour=PIT):
    return np.interp(x,[p[0] for p in contour[1:-1]],[p[1] for p in contour[1:-1]])


def soil_fleck(st):
    return [st.mat('Clod • '+c,c,.86) for c in ['784022','92572F','5F3824','BA7943']]


def spoil(st,animated):
    st.group('04C  SPOIL')
    loam=st.mat('Loose topsoil','71432A',.92,texture='soil',size=1.45,amount=.64,normal=.49)
    X,Y=np.meshgrid(np.linspace(-3.59,3.61,134),np.linspace(1.956,4.42,42))
    B=np.full_like(X,-.018)
    def heap(x,y,f):
        z=0.
        for i,(strike,center) in enumerate(IMPACTS):
            a=smooth((f-strike-6.2)/2.65) if animated else 1.
            r=np.hypot((x-center*.81-.096)*.89,(y-3.123)*1.27)
            z=z+np.maximum(0.,a-r*.71)**1.23*(.82+.115*(i%2))
        noise=.045*np.sin(x*13.2+y*6.8)+.086*np.cos(y*8.7-x*2.3)+.034*np.cos(x*25.81+y*19)
        return z*(1+noise)-.021
    times=[1]+[s+k for s,_ in IMPACTS for k in [6,7,8,9]] if animated else [1]
    volume(st,'Spoil bank',X,Y,B,lambda f:heap(X,Y,f),times,[loam,loam])
    rng=Random(731)
    batches=[Flight() for _ in range(4)]
    for j,(strike,x) in enumerate(IMPACTS):
        for i in range(275):
            xp=x*.81+.096+rng.uniform(-.85,.85)
            yp=3.123+rng.uniform(-.712,.712)
            f=strike+6.+rng.uniform(-.14,.24)
            t=f+rng.uniform(1.29,2.99)
            size=rng.uniform(.013,.069)
            start=(x*.81+rng.uniform(-.16,.16),rng.uniform(2.21,3.545),rng.uniform(1.429,1.64))
            at=(xp,yp,float(heap(xp,yp,100)))
            if not animated:
                f,t=-3,-1
            batches[i%4].add(start,at,f,t,(size,size*.77,size*1.13),arch=.17,
                             spin=(rng.uniform(-4,4),rng.uniform(-4,4),rng.uniform(-4,4)))
    for b,mat in zip(batches,soil_fleck(st)):
        b.build(st,'Spoil • clumps',mat,stick=True)


def stakes(st):
    st.group('04D  LAYOUT')
    cedar=st.mat('Survey pegs','BE895D',.61,texture='fence',size=.4,amount=.34)
    paint=st.mat('Survey orange','FC731C',.51,emission='FF5B22',power=.17)
    for side in [-1,1]:
        for y in [-1.46,1.839]:
            x=side*3.55
            st.box('Peg',(x,y,.127),(.046,.063,.264),cedar,.003)
            st.box('Painted tip',(x,y,.259),(.051,.067,.062),paint,.0016)
            st.tube('Ribbon',[(x,y,.229),(x+.052,y,.221),(x+.176,y+.029,.177)],.009,paint)


def hose_rig(st,drop):
    st.group('07  HOSE')
    hose=make_hose(st.collection)
    hose.location=SPOUT
    # Extend the leader while retaining the coiled end on the grass. Only the
    # free part and the coupling settle as they are dropped over the bank.
    spline=bpy.data.objects['Hose_Spline'].data.splines[0]
    for i,p in enumerate(spline.bezier_points):
        if i>=3:
            p.co.x-=.292
            p.co.z=-.026
        elif i==2:
            p.co.x=-.409
            p.co.z=-.023
    bpy.data.objects['Hose_Feed'].location=spline.bezier_points[-1].co
    if drop:
        # Key only the flexible lead. The spiral, feed and their handles stay
        # in lawn space, independent of the animated brass outlet.
        tube=bpy.data.objects['Hose_Spline']
        tail=bpy.data.objects['Hose_Feed']
        tube.parent=tail.parent=None
        tube.location=SPOUT
        tail.location=SPOUT+Vector(spline.bezier_points[-1].co)
        knots=spline.bezier_points
        for k in list(knots)[:4]:
            k.handle_left_type=k.handle_right_type='FREE'
        for f,p in [(53,(-3.579,-.126,.665)),(59,(-3.405,-.18,.499)),(67,(-3.204,-.228,.163)),
                    (70,(-3.266,-.233,.02)),(73,(-3.234,-.218,.068)),(78,SPOUT)]:
            hose.location=p
            hose.keyframe_insert('location',frame=f)
            pt=Vector(p)-SPOUT
            a=pt+Vector((-.079,0,0))
            b=pt+Vector((-.174,0,-.002))
            d=Vector((-.652,0,-.026))
            c=b.lerp(d,.57)
            c.z=-.026+.29*pt.z
            coords=[a,b,c,d]
            tangents=[Vector((-.035,0,0)),(c-a)*.166,(d-b)*.167,Vector((-.036,0,0))]
            for k,v,slope in zip(knots,coords,tangents):
                k.co=v
                k.handle_right=v+slope
                k.handle_left=v-slope
                for prop in ('co','handle_left','handle_right'):
                    k.keyframe_insert(prop,frame=f)
        for root in [tube,tail,hose]:
            visible(root,53,None,True)
    return hose


def fill(st,profile_points,frames,water_at,y1=1.948,front=FRONT,mu=1.,turbidity=0.):
    """The water surface is bounded by a fixed excavation, even as it drains."""
    st.group('06  WATER')
    top=water_material(st)
    section=water_material(st,True)
    x0,x1=profile_points[0][0],profile_points[-1][0]
    X,Y=np.meshgrid(np.linspace(x0+.002,x1-.002,161),np.linspace(front,y1,61))
    B=profile(X,profile_points)-.022
    r=np.hypot(X-FLOAT.x,Y-FLOAT.y)
    def elev(f):
        z=water_at(f)
        ripples=.0045*np.sin(8.3*X+3.8*Y+f*.239)*np.cos(Y*8-f*.173)+.0055*np.cos(14*Y+6.1*X-f*.273)
        ripples+=.014*np.exp(-r*2.3)*np.sin(r*36.-f*.44)
        return z+mu*ripples
    body=volume(st,'Water • live level',X,Y,B,elev,frames,[top,section])
    body.visible_shadow=False
    if turbidity:
        for m in (top,section):
            t,p=tree_of(m)
            for prop in ['Base Color','Emission Color']:
                src=p.inputs[prop].links[0].from_socket
                v=node(t,'ShaderNodeValue',-727,911)
                v.label='Turbidity'
                param(v.outputs[0],turbidity)
                link(t,blend(t,src,'74502D',v.outputs[0],-364,526),p,prop)
    return body

