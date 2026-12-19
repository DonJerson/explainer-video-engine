"""Animation helpers for the vertical edit. Blender frames are one-based."""
from math import sin, cos, radians, tau
from random import Random

import bpy
from mathutils import Vector

from basin import offset, floor_z, substrate
from engine.animation import linear, visible
from landscape import garden, light_set
from engine.studio import grow, place
from water import FRONT
from _walls_kit import timelapse_sky


def yard(st, sweep=None):
    light_set(st)
    garden(st)
    if sweep:
        timelapse_sky(st, *sweep)


def structural(st, steel=True, back=True):
    """The uncoated concrete lining. Its wet face is 42 mm outside the finish."""
    st.group('05  POOL / STRUCTURE')
    cement = st.mat('Gunite', '949593', .82, texture='gunite', size=1.3, amount=.54, normal=.42)
    st.prism('Shotcrete shell', offset(.042)+offset(.226)[::-1], FRONT-.001, 1.828, cement, .005)
    if back:
        st.prism('Concrete back', offset(.042), 1.642, 1.826, cement, .003)
    if steel:
        bars = st.mat('Steel cut ends','434B4C',.29,.8)
        for i in range(21):
            x = (i-10)*.293
            z = floor_z(x)-.122
            st.cyl('Cut steel', (x,FRONT-.023,z), (x,FRONT+.04,z), .017,bars,16,.002)
        for sign in [-1,1]:
            for j in range(3 if sign < 0 else 6):
                x,z = sign*3.126, -.25-.299*j
                st.cyl('Cut steel', (x,FRONT-.023,z),(x,FRONT+.04,z),.017,bars,16,.002)
        st.tube('Lateral steel', [(x,FRONT-.006,z) for x,z in offset(.129)],.009,bars)
    return cement


def drop_arc(ob, a, b, height, t0, t1, steps=5):
    """Parabolic arc between two known points, with an added mid-span height."""
    a,b = Vector(a),Vector(b)
    place(ob,[(t0 + (t1-t0)*q/steps, a.lerp(b,q/steps)+Vector((0,0,4*height*q*(steps-q)/steps**2)))
              for q in range(steps+1)])
    return ob


def splash(st, pt, frame, mat, radius=.22, count=38, seed=39, rings=True):
    """Short radial crown of ballistic drops at a water impact."""
    rng=Random(seed)
    p=Vector(pt)
    for i in range(count):
        a = rng.uniform(0,tau)
        rad = radius*rng.uniform(.63,1.62)
        span = rng.uniform(9,18)*(radius/.22)**.5
        r = rng.uniform(.004,.014)*(radius/.22)**.66
        v = Vector((cos(a),sin(a),0))
        start = frame+rng.uniform(-.7,2.)
        ob = st.oval('Crown • drop',p,(r,r,r*1.4),mat,2)
        drop_arc(ob,p+v*radius*.22,p+v*rad,span**2*.00136,start,start+span)
        ob.rotation_euler = (0, radians(35),a)
        grow(ob,[(start-1,0.),(start+1,1.),(start+span-2,.82),(start+span,0.)])
        ob.visible_shadow=False
    if rings:
        foam=st.mat('Splash • rim','B0EDFF',.25,emission='97E8FF',power=.32)
        for i in range(3):
            fr=frame+i*3
            ring=st.ring('Impact • wave',p+Vector((0,0,.005)),(0,0,1),radius,.0029,foam, segs=88)
            for k,s in [(fr,.32),(fr+10,1.7),(fr+27,3.1)]:
                ring.scale=(s,s,1)
                ring.keyframe_insert('scale',frame=k)
            for k,r in [(fr-1,0.),(fr+2,.005),(fr+22,.0018),(fr+27,0.)]:
                ring.data.bevel_depth=r
                ring.data.keyframe_insert('bevel_depth',frame=k)
            ring.visible_shadow=False
            visible(ring,fr,fr+27)
