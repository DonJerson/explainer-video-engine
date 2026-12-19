"""Gravity pour into a shuttered bay, stripping, then brittle tensile failure."""
from math import cos,sin,pi,radians,tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from basin import offset
from engine.grains import Flight
from engine.material_motion import falling_mix, volume
from engine.animation import cut, linear, visible
from stage import yard
from engine.studio import blend, link, nm, node, param, place, tree_of, grow, rgb
from _walls_kit import arrow, arrow_mat, bed_z, duck_on_lawn, ground, point, pop, shake, smooth
from water import FRONT

BAY=(1.013,2.915)
PLANE=1.625
OUT=1.887
CENTER=1.998
FOOT=offset(.041)
FILL=[*range(13,70,2),70,72,76]


def nozzle(x):
    return (CENTER+.39*sin((x-11)*.146)*smooth((x-9)/13.),(PLANE+OUT)/2,.489+.036*cos(x*.12))


def level(f,x,y):
    """Head of concrete, with a small locally peaked, rolling surface."""
    mouth=nozzle(f)
    target=mouth[0]-.043*cos(f*.16)
    t=np.clip((f-15)/52,0.,1.)
    z=-2.164*(1-t)+.004*t
    d=np.hypot(x-target,y-mouth[1])
    scatter=.015*np.sin(x*37+f*.76)*np.cos(y*53+f*.31)+.009*np.cos(x*52-f*1.22)
    spread=np.exp(-d*2.64)*(.275+.042*np.sin(d*34-f*.7))
    return np.minimum(0.,z+(scatter+spread-.038)*smooth((f-14)/8.)*(1.-smooth((f-59)/10.)))


def forms(st):
    wood=st.mat('Shuttering • birch','B77C45',.62,texture='fence',size=.63,amount=.44,normal=.34)
    wale=st.mat('Shuttering • bracing','A16534',.67,texture='fence',size=.4,amount=.26,normal=.19)
    steel=st.mat('Shuttering • tie plates','374855',.32,.78)
    nut=st.mat('Shuttering • nuts','A7B0B7',.26,.88)
    # Leave the central formwork open to the section camera. Side boards
    # release along -Y only after the material has set.
    for i,x in enumerate([.761,.259,-.243,-.745,-1.247,-1.749,-2.251,-2.753,2.976]):
        root=st.empty('Shutter %02d'%i,(x,PLANE-.025,0))
        width=.497 if i!=8 else .117
        base=bed_z(FOOT,x-.253)
        st.box('Plywood',(0,0,base*.5+.02),(width,.046,-base+.04),wood,.004,root)
        for j in range(3):
            z=-.19-.455*j
            if z<base+.04:
                continue
            st.box('Timber rail',(0,-.07,z),(width,.102,.126),wale,.005,root)
            st.box('Tie plate',(0,-.128,z),(.109,.012,.084),steel,.003,root)
            st.cyl('Hex nut',(0,-.135,z),(0,-.162,z),.026,nut,6,.002,parent=root)
        x,y,z=root.location
        drop=75+(i%4)*1.74
        place(root,[(drop,(x,y,0)),(drop+3,(x,y-.31,.005)),(drop+11,(x,y-.49,2.4))])
        visible(root,end=83,children=True)
    st.box('Stop board',(CENTER-.012,OUT+.03,-1.058),(1.934,.048,2.123),wood,.003)
    # Cutaway window in the near shutter. First show the real formwork,
    # then dim its centre so the accumulating concrete is visible behind it.
    facing=st.mat('Window • near shutter','B98B55',.61,texture='fence',size=.91,amount=.47,normal=.29)
    tree,p=tree_of(facing)
    param(p.inputs['Alpha'],[(1,1.),(7,.88),(15,.046),(73,.046),(77,.34)])
    root=st.empty('Strip • front shutter')
    board=[(BAY[0],.028),(BAY[0],bed_z(FOOT,BAY[0])), *[a for a in FOOT[1:-1] if BAY[0]<a[0]<BAY[1]],
           (BAY[1],bed_z(FOOT,BAY[1])),(BAY[1],.028)]
    st.prism('Inspection window',board,PLANE-.05,PLANE-.002,facing,.001,parent=root)
    for x in [BAY[0]+.055,BAY[1]-.055]:
        z=bed_z(FOOT,x-.055)
        st.box('Shutter stile',(x,PLANE-.091,z*.5+.014),(.105,.081,-z+.028),wale,.003,root)
        for h in [-.15,-.66,-1.17,-1.629]:
            st.box('Wedge washer',(x,PLANE-.134,h),(.091,.01,.076),steel,.004,root)
            st.cyl('Wedge nut',(x,PLANE-.163,h),(x,PLANE-.139,h),.027,nut,6,.002,parent=root)
    for z in [-.257,-1.511]:
        st.box('Horizontal stiffener',(1.964,PLANE-.081,z),(1.686,.067,.079),wale,.003,root)
    place(root,[(74,(0,0,0)),(78,(0,-.26,.031)),(84,(0,-.65,3.75))])
    visible(root,end=84,children=True)
    st.box('Back of pour',(CENTER-.012,1.948,-1.101),(1.934,.064,2.14),st.materials['Fresh cut soil'])


def hose(st):
    """A pump delivery hose and reducing ferrule, opening down into the form."""
    mat=st.mat('Pump line','192E3B',.52)
    yellow=st.mat('Delivery • painted ferrule','F59C24',.32,.35,coat=.16)
    steel=st.mat('Delivery • plated band','91A5B4',.22,.87)
    rubber=st.mat('Delivery • liner','10171D',.82)
    root=st.empty('Concrete pump • mouth')
    for a,b,r,c in [(0,.082,.113,rubber),(.031,.067,.124,steel),(.08,.353,.118,yellow),
                    (.297,.344,.124,steel),(.348,.403,.132,yellow),(.401,.452,.128,steel),
                    (.44,2.94,.117,mat)]:
        st.cyl('Hose sleeve',(0,0,a),(0,0,b),r,c,48,.005,parent=root)
    for j in range(12):
        st.ring('Pressure ribs',(0,0,.48+j*.056),(0,0,1),.116,.0065,mat,root)
    for side in [-1,1]:
        st.box('Clamp lock',(side*.137,0,.376),(.051,.077,.060),yellow,.005,root)
        st.cyl('Clamp bolt',(side*.145,-.047,.376),(side*.145,.042,.376),.018,steel,6,.002,parent=root)
    st.cyl('Rubber bore',(0,0,-.001),(0,0,.003),.086,rubber,parent=root)
    place(root,[(1,(CENTER,1.764,1.4)),(8,(CENTER,1.764,.53)),
                *((f,nozzle(f)) for f in range(9,68,2)),(71,(1.89,1.776,1.72))])
    visible(root,end=72,children=True)
    return root


def cast(st):
    st.group('05  PLAIN CONCRETE')
    dry=st.mat('Cured cement','ACAFAF',.76,texture='gunite',size=1.01,amount=.58,normal=.42)
    mix=st.mat('Slurry','ACAFAF',.34,texture='gunite',size=1.01,amount=.58,normal=.42)
    t,p=tree_of(mix)
    src=p.inputs['Base Color'].links[0].from_socket
    v=node(t,'ShaderNodeValue',-520,-510)
    v.label='Hydration • time lapse'
    param(v.outputs[0],[(1,.675),(60,.625),(81,0.)])
    link(t,blend(t,src,'575E63',v.outputs[0],-216,479,'MULTIPLY'),p,'Base Color')
    param(p.inputs['Roughness'],[(55,.31),(81,.76)])
    # Match the final mix to the adjacent hardened panels on stripping.
    st.prism('Floor • plain slab',FOOT[1:-1]+offset(.362)[1:-1][::-1],FRONT,OUT,
             st.materials['Cured cement'],.004)
    for a,b in [(-3.04,BAY[0]),(BAY[1],3.04)]:
        pts=[(a,0),(a,bed_z(FOOT,a)),*[p for p in FOOT[1:-1] if a<p[0]<b],(b,bed_z(FOOT,b)),(b,0)]
        st.prism('Plain concrete • adjacent pour',pts,PLANE,OUT,st.materials['Cured cement'],.001)
    for sign in [-1,1]:
        box=st.box('Plain return',(3.198*sign,0,-(.481 if sign<0 else .998)),
                   (.315,3.25,.962 if sign<0 else 1.996),st.materials['Cured cement'],.003)
    forms(st)
    hose(st)
    X,Y=np.meshgrid(np.linspace(*BAY,143),np.linspace(PLANE,OUT,19))
    B=np.interp(X,[p[0] for p in FOOT[1:-1]],[p[1] for p in FOOT[1:-1]])
    wet=volume(st,'Plain casting • anchored footing',X,Y,B,lambda f:level(f,X,Y),FILL,[mix,mix])
    visible(wet,14,111)
    # Rise from the footing up to the rim. The stream shortens with the free
    # surface and leaves the frame as soon as the pump is shut off.
    def end(f):
        x,y,z=nozzle(f)
        x-=.043*cos(f*.16)
        h=float(level(f,x,y))
        return (x,y,max(-2.143,z+(h-z)*smooth((f-9)/6.)-.036))
    stream=falling_mix(st,'Concrete • gravity feed',nozzle,end,list(range(9,68)),mix,.085,.198)
    visible(stream,9,67)
    rng=Random(7366)
    body,spit=Flight(),Flight()
    for i in range(3600):
        f=rng.uniform(10.,66)
        origin=Vector(nozzle(f))
        a=rng.uniform(0,tau)
        hit=f+rng.uniform(1.,2.74)
        goal=Vector(end(hit))
        if goal.z>origin.z-.07:
            continue
        r=rng.uniform(.005,.016)
        v=Vector((cos(a),sin(a),0))
        body.add(origin+.067*v,goal+v*rng.uniform(.024,.09),f,hit,(r,r,r*1.36),arch=(origin.z-goal.z)*.195)
        if i%4==0 and hit>=17:
            goal.z+=.038
            d=rng.uniform(-.221,.221)
            landing=(goal.x+d,goal.y+rng.uniform(-.085,.085),goal.z+.025)
            spit.add(goal,landing,hit,hit+2.78,(r,r*.92,r*1.21),arch=rng.uniform(.045,.117))
    body.build(st,'Aggregate • pour',mix,2,True)
    spit.build(st,'Aggregate • rebound',mix,2,True)
    return dry


def crack(st,material):
    st.group('07  FRACTURE')
    rng=Random(113)
    dust=st.mat('Inside fracture','484845',.96,texture='gunite',size=.32,amount=.37,normal=.52)
    dark=st.mat('Depth of split','261F1A',.98)
    base=bed_z(FOOT,CENTER)
    path=[]
    for j in range(67):
        u=j/66
        z=base*u
        x=CENTER+.056*sin(u*14+1.147)+.058*sin(u*33)+.012*sin(u*105)+rng.uniform(-.021,.021)
        path.append((x,z))
    shade=st.box('Shade • deep seam',(CENTER,OUT+.003,base/2),(.66,.004,-base),dark)
    visible(shade,112)
    # No rigid plane slides into a neighbouring wall. Only the new fracture
    # edge moves. The outside bearings stay fixed while the crack unzips.
    for sign,end in [(-1,BAY[0]),(1,BAY[1])]:
        section=[(end,0),(end,bed_z(FOOT,end)),*[p for p in FOOT[1:-1]
                    if min(end,path[-1][0])<p[0]<max(end,path[-1][0])][::-sign],*path[::-1]]
        ob=st.prism('Wall • failed bearing',section,PLANE,OUT,material,.0027)
        visible(ob,112)
        ob.data.materials.append(dust)
        for poly in ob.data.polygons:
            if abs(poly.center.x-CENTER)<.22 and abs(poly.normal.y)<.10:
                poly.material_index=1
        ob.shape_key_add(name='Intact')
        steps=[(112,.065,.004),(114,.28,.013),(119,.54,.016),(135,.57,.022),(154,.58,.032),
               (164,.62,.059),(169,.62,.081),(176,.62,.066),(195,.65,.075)]
        for i,(frame,extent,opening) in enumerate(steps):
            key=ob.shape_key_add(name=f'Fail {frame}',from_mix=False)
            for kp in key.data:
                x,y,z=kp.co
                if abs(x-CENTER)<.30:
                    reach=abs(z/base-.43)
                    a=smooth((extent+.056-reach)/.13)
                    kp.co.x+=sign*opening*a*(1.03+.16*cos(z*3.2))
                    kp.co.y-=a*opening*(.24+.13*sign)
            if i:
                key.value=0
                key.keyframe_insert('value',frame=steps[i-1][0])
            key.value=1
            key.keyframe_insert('value',frame=frame)
            if i<len(steps)-1:
                key.value=0
                key.keyframe_insert('value',frame=steps[i+1][0])
        linear(ob.data.shape_keys)
    # Fine branching cracks form on each side and retain a taper.
    for j,sign in [(12,-1),(16,1),(23,-1),(30,1),(38,-1),(51,1)]:
        x,z=path[j]
        pts=[(x,PLANE-.004,z)]
        for i in range(1,17):
            pts.append((x+sign*(i*.025+rng.uniform(-.017,.017)),PLANE-.004,
                        z-i*.012+.029*sin(i*.8)+rng.uniform(-.029,.029)))
        twig=st.tube('Hairline crack',pts,.0065,dark,resolution=2)
        twig.cycles.use_motion_blur=False
        for i,p in enumerate(twig.data.splines[0].points):
            p.radius=1.-.97*i/16
        start=113+abs(j-28)*.51
        for frame,reach in [(start,0.),(start+5,.54),(164,.66),(170,1.)]:
            twig.data.bevel_factor_end=reach
            twig.data.keyframe_insert('bevel_factor_end',frame=frame)
        place(twig,[(f,(sign*space,-space*(.29+.13*sign),0)) for f,_,space in steps])
        visible(twig,start)
    red=arrow_mat(st,'red')
    for sign in [-1,1]:
        ob=point(arrow(st,'Tension',.304,red,.092,.045),(sign,0))
        pop(ob,98,173,out=7)
        place(ob,[(f,(CENTER+sign*reach,1.458,-.931)) for f,reach in
                  [(98,.092),(111,.116),(121,.178),(157,.175),(168,.317),(180,.348)]])
    # Sand and larger spalls detach in two bursts. Endpoints sit on the slab.
    scatter=[Flight(),Flight()]
    for i in range(470):
        j=rng.randint(3,57)
        x,z=path[j]
        t=112.2+abs(j-28)*.27+rng.uniform(0,4) if i<282 else rng.uniform(163,169)
        start=(x,PLANE-.021,z)
        a=rng.uniform(-.49,.49)
        b=rng.uniform(.33,1.54)
        r=rng.uniform(.004,.014) if i%7 else rng.uniform(.019,.042)
        goal=(x+a,b,bed_z(FOOT,x+a)+r*.76)
        dur=max(3.,(abs(z-goal[2])/.0054)**.5)
        scatter[i%2].add(start,goal,t,t+dur,(r,r*.77,r*1.43),arch=(z-goal[2])*.26+.013,
                         spin=(rng.random()*5,rng.random()*5,rng.random()*5))
    for batch,mat in zip(scatter,[dust,material]):
        batch.build(st,'Spalled concrete',mat,stick=True)


def build(st,shot):
    st.scene.render.motion_blur_shutter=.175
    yard(st,(1,81,35,11,2,195))
    ground(st)
    bpy.data.objects['Lawn • back'].location.y+=.069
    m=cast(st)
    crack(st,m)
    st.group('01  SKY & LIGHT')
    st.light('Cement • bounce','AREA','DCEDFF',30.,(.76,-.42,.6),(1.944,1.685,-1.2),2.4)
    d=duck_on_lawn(st,(2.33,2.248,-.006),-18)
    for f,a in [(1,-18),(82,-22),(113,-19),(120,6),(129,-19),(165,-20),(175,-3),(195,-13)]:
        d.rotation_euler.z=radians(a)
        d.keyframe_insert('rotation_euler',frame=f)
    cut(st,'01 • Hose and shutter',[
        (1,(1.47,.14,.864),(1.97,1.725,.081),36),
        (16,(2.003,-.28,.42),(2.11,1.729,-.25),32),
        (36,(2.547,-1.195,.05),(2.015,1.706,-.833),31)],4.7)
    cut(st,'02 • Cast and strip',[
        (37,(.341,-1.423,.77),(1.922,1.72,-.582),30),
        (65,(1.19,-1.756,.678),(1.945,1.692,-.603),32),
        (84,(1.792,-2.546,.602),(1.815,1.565,-.705),29)],5.3)
    cam=cut(st,'03 • Load and split',[
        (85,(1.471,-1.57,.073),(1.965,1.618,-.91),33),
        (110,(1.725,-.632,-.689),(1.974,1.607,-.955),36),
        (130,(2.153,-.54,-.636),(1.976,1.607,-.953),39),
        (157,(2.408,-.773,-.683),(2.011,1.591,-.975),38),
        (170,(2.652,-1.86,-.35),(2.035,1.632,-1.026),37),
        (195,(2.917,-2.66,.416),(2.086,1.62,-1.029),35)],5.2)
    shake(cam,112,124,.031)
    shake(cam,164,183,.051)
