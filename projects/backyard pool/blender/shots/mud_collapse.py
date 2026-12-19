"""The wet bank deforms under its own weight and breaks around the duck."""
from math import sin,cos,tau,pi
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from duck import make_duck
from engine.grains import Flight
from engine.material_motion import keyed_mesh, volume
from engine.animation import cut, visible
from stage import yard
from engine.studio import blend, grow, link, node, orient, param, place, tree_of
from water import FRONT, wake
from _earth import FLOAT, PIT, fill, hose_rig, spoil, stakes
from _walls_kit import ground, shake, smooth


def bank(st,mud):
    st.group('04  EARTH')
    # Carve a recess under the grass. The moving soil strip closes that opening
    # until water undermines the toe, then folds down into the excavation.
    base=bpy.data.objects['Soil profile']
    for v in base.data.vertices:
        if -3.37<v.co.x<-3.00 and v.co.z> -1.38:
            v.co.x=-4.208+(v.co.z*-.102)
    for n in ['Topsoil','Ochre clay','Lawn • side']:
        ob=bpy.data.objects[n]
        ob.location.x-=.869
    turf=st.materials['Cut grass']
    earth=st.mat('Soaked face','8F5633',.85,texture='soil',size=.82,amount=.48,normal=.43)
    t,p=tree_of(earth)
    wash=node(t,'ShaderNodeValue',-971,-512)
    param(wash.outputs[0],[(1,.12),(34,.28),(63,.96),(85,1.)])
    link(t,blend(t,p.inputs['Base Color'].links[0].from_socket,'8E7864',wash.outputs[0],-271,412,'MULTIPLY'),p,'Base Color')
    param(p.inputs['Roughness'],[(31,.81),(75,.30)])
    # A sampled cross-section, extended across the full width of the bank.
    p0=[(-4.24,-.012),(-4.05,-.009),(-3.74,-.012),(-3.46,-.012),(-3.359,-.019),
        (-3.357,-.071),(-3.353,-.257),(-3.354,-.61),(-3.352,-.92),(-3.294,-1.237),
        (-3.20,-1.301),(-3.03,-1.428),(-2.8,-1.466)]
    p1=[(-4.24,-.012),(-4.059,-.014),(-3.802,-.075),(-3.677,-.149),(-3.502,-.202),
        (-3.294,-.207),(-3.096,-.226),(-2.859,-.35),(-2.68,-.552),(-2.476,-.816),
        (-2.164,-1.18),(-1.948,-1.372),(-1.679,-1.467)]
    n,m=117,93
    U,Y=np.meshgrid(np.linspace(0,12,n),np.linspace(FRONT-.01,1.924,m))
    def interp(pts,j):
        return np.interp(U,np.arange(len(pts)),[p[j] for p in pts])
    X0,Z0,X1,Z1=interp(p0,0),interp(p0,1),interp(p1,0),interp(p1,1)
    noise=np.sin(4.81*U+Y*8.4)*.61+np.sin(9.7*Y)*.52+np.cos(4.28*Y)+np.cos(7*U-Y*11)*.44
    def fshape(f):
        lag=1.93*noise+3.6*np.sin(Y*4.)+np.maximum(0,5-U)*1.56
        phase=np.clip((f-69-lag)/21,0.,1.)
        fall=phase*phase*(3.-2.*phase)
        softness=smooth((f-31)/38)
        water=softness*np.exp(-((U-7)/1.6)**2)*(.178+.027*np.sin(9*Y))
        rough=.016*np.sin(pi*U/12)*noise*(.16+softness*.35+fall*.64)
        x=X0+(X1-X0)*fall+rough+water*(1-fall)
        z=Z0+(Z1-Z0)*fall+rough
        z-=.092*fall*(1.-fall)*np.exp(-((U-4.)/3.)**2)
        z-=.052*softness*(1.-fall)*np.exp(-((U-4.)/1.8)**2)
        top=np.stack([x,Y,z],axis=-1).reshape(-1,3)
        # Close the front without stretching or translating the land behind it.
        anchor=np.array([[-4.276,Y[0,0],-1.483]])
        return np.vstack((top,anchor))
    faces=[]
    slots=[]
    for j in range(m-1):
        for i in range(n-1):
            k=j*n+i
            faces.append((k,k+1,k+n+1,k+n))
            slots.append(0 if i<41 else 1)
    for i in range(n-1):
        faces.append((n*m,i+1,i))
        slots.append(1)
    keyed_mesh(st,'Mud • creeping bank',[1,31,44,52,58,*range(61,107,2)],fshape,faces,[turf,earth],slots,
               [True]*((m-1)*(n-1))+[False]*(n-1))
    # Crack in the sod, then a ragged layer of mud rolls over the turf lip.
    rng=Random(616)
    for x in [-3.792,-3.621]:
        line=st.tube('Fissure in turf',[(x+.048*sin(i*.44)+rng.uniform(-.032,.032),-1.59+i*.087,-.006)
                                         for i in range(40)],.013,st.materials['Garden soil'])
        visible(line,45,85)
        line.cycles.use_motion_blur=False
        for f,v in [(45,0.),(59,.006),(71,.016),(82,.02)]:
            line.data.bevel_depth=v
            line.data.keyframe_insert('bevel_depth',frame=f)


def slides(st,mud):
    st.group('05  SLUMP')
    rng=Random(25)
    earth=st.materials['Soaked face']
    for i in range(58):
        y=rng.uniform(-1.249,1.467)
        z=rng.uniform(-.64,-.099)
        r=rng.uniform(.111,.272)
        start=44+rng.uniform(-3,13)+4.6*sin(y*4)+abs(z)*7.
        xend=-2.32+rng.uniform(-.57,.31)
        clod=st.oval('Mud • fold',(-3.38,y,z),(r*.78,r*1.32,r*1.15),mud if i%3 else earth,3)
        for v in clod.data.vertices:
            x0,y0,z0=v.co
            v.co*=1+.136*sin(x0*6.9+y0*5.1+z0*3.1+i*26)+.097*cos(5*z0-8*y0+3*i)
        place(clod,[(start,(-3.42,y,z)),(71+rng.uniform(-4,3),(-3.21,y,z-.055)),
                    (84+rng.uniform(-3,3),(-2.89,y,z-.211)),
                    (100+rng.uniform(-4,9),(xend,y,-1.42+.52*r))])
        grow(clod,[(start,.001),(start+9,.83),(76,1.),(101,1.13)])
        orient(clod,[(start,(0,0,0)),(110,(rng.uniform(-56,45),rng.uniform(80,140),0))])
    bits=[Flight() for _ in range(3)]
    for j in range(585):
        x0=-3.195+rng.uniform(-.14,.24)
        y=rng.uniform(-1.47,1.515)
        r=rng.uniform(.013,.063)
        t=rng.uniform(69,86)+3*sin(8*y)
        span=rng.uniform(9,18)
        start=(x0,y,-.16+rng.uniform(-.18,.103))
        end=(x0+rng.uniform(.28,1.43),y+rng.uniform(-.28,.27),-.502-rng.random()*.416)
        bits[j%3].add(start,end,t,t+span,(r,r*.72,r*1.21),arch=rng.uniform(.18,.596),spin=(1,j*.61,1.6))
    for group,color in zip(bits,('734225','57321F','895632')):
        group.build(st,'Mud • spray',st.mat('Silt '+color,color,.36),2,True)


def surge(st,mud):
    """The bank sheds a muddy bow wave. Mud advances and then loses height."""
    X,Y=np.meshgrid(np.linspace(-3.45,-.79,129),np.linspace(-1.578,1.65,98))
    R=np.hypot(X+1.883,Y+.198)
    def profile(f):
        beach=FLOAT.z+.04*smooth((f-70)/22)
        noise=np.sin(X*29.+Y*7)*.012+np.sin(X*18.-Y*19)*.013+np.sin(Y*32+X*7)*.007
        edge=-3.23+1.87*smooth((f-68)/31)-.33*(Y+.29)**2+.092*np.sin(Y*6.)+noise
        inside=np.clip((edge-X)/.265,0,1)
        surge=.285*np.exp(-((edge-.21-X)/.28)**2)*np.exp(-((f-85)/10.)**2)
        resting=.061*np.exp(-(R/.32)**2)
        lag=noise*1.2+.023*np.cos(Y*18.-X*9.-.135*min(f,117))
        z=beach-.082+inside*(.086+resting+surge+lag)
        return z
    wave=volume(st,'Slump • bow wave',X,Y,np.full_like(X,-.289),profile,range(66,120,2),[mud,mud])
    visible(wave,66)
    flecks=Flight()
    rng=Random(33)
    for i in range(201):
        f=rng.uniform(83,95)
        y=rng.uniform(-.79,.39)
        x=-2.43+rng.uniform(.02,.51)
        r=rng.uniform(.005,.03)
        flecks.add((x,y,-.131),(x+rng.uniform(.10,.78),y+rng.uniform(-.28,.28),-.28),
            f,f+rng.uniform(6,16),(r,r,r*1.36),arch=rng.uniform(.12,.42),spin=(i,1.5,.07*i))
    flecks.build(st,'Slump • airborne mud',mud,2,True)


def witness(st,mud):
    st.group('09  DUCK')
    duck=make_duck(collection=st.collection)
    pos=[(1,(-2.321,-.196,-.199)),(14,(-2.304,-.196,-.21)),(28,(-2.287,-.196,-.201)),
         (45,(-2.275,-.196,-.193)),(65,(-2.249,-.196,-.207)),(76,(-2.232,-.196,-.181)),
         (83,(-2.12,-.194,-.115)),(88,(-2.018,-.19,-.224)),(93,(-1.961,-.19,-.386)),
         (99,(-1.941,-.191,-.36)),(110,(-1.913,-.195,-.25)),(117,(-1.905,-.192,-.273)),
         (136,(-1.888,-.192,-.246)),(158,(-1.876,-.192,-.251)),(166,(-1.872,-.191,-.248))]
    place(duck,pos)
    orient(duck,[(1,(-2,3,-9)),(16,(-1,-3,-17)),(33,(-6,0,-31)),(69,(-3,-4,-49)),
                 (77,(-15,-11,-44)),(84,(-9,18,-26)),(92,(13,42,19)),(104,(-10,-11,21)),
                 (113,(-6,-7,8)),(127,(-4,-16,10)),(145,(1,-6,5)),(165,(3,-11,1))])
    wake_root=st.empty('Drift')
    place(wake_root,[(f,(v[0],v[1],-.20)) for f,v in pos[:6]])
    wake(st,wake_root)
    visible(wake_root,None,74,True)
    rng=Random(515)
    body=bpy.data.objects['Duck_Body']
    # Attach flecks directly to the original sculpt, leaving the lenses clear.
    vs=[v for v in body.data.vertices if v.co.y<-.026 and (
        (.13<v.co.z<.221 and v.co.x<-.035) or
        (v.co.z>.232 and v.co.x<.023) or (.161<v.co.z<.19 and v.co.x>.031))]
    for v in rng.sample(vs,min(len(vs),18)):
        r=rng.uniform(.0013,.0073)
        drop=st.oval('Slump • fleck',v.co,(r,r*1.32,r*.61),mud,2,parent=duck)
        drop.rotation_euler=v.normal.to_track_quat('Z','Y').to_euler()
        visible(drop,rng.randint(90,97))
    return duck


def build(st,shot):
    yard(st)
    ground(st)
    spoil(st,False)
    stakes(st)
    hose=hose_rig(st,False)
    place(hose,[(1,(-3.246,-.22,.032)),(57,(-3.246,-.22,.032)),(75,(-3.285,-.22,.002)),
                (92,(-3.29,-.225,-.161)),(106,(-3.31,-.232,-.143))])
    # Coil remains on the lawn as the working end follows the slump.
    feed=bpy.data.objects['Hose_Feed']
    start=feed.location.copy()
    place(feed,[(57,start),(75,start+Vector((.039,0,.03))),
            (92,start+Vector((.044,.005,.193))),(106,start+Vector((.064,.012,.175)))])
    knots=bpy.data.objects['Hose_Spline'].data.splines[0].bezier_points
    for k,p in enumerate(knots):
        if k<2:
            continue
        start=p.co.copy()
        factor=.51 if k==2 else 1.
        for f,shift in [(57,(0,0,0)),(75,(.039,0,.03)),(92,(.044,.005,.193)),(106,(.064,.012,.175))]:
            p.co=start+Vector(shift)*factor
            p.keyframe_insert("co",frame=f)
    mud=st.mat('Heavy mud','674028',.27,texture='clay',size=.63,amount=.53,normal=.3)
    bank(st,mud)
    slides(st,mud)
    fill(st,PIT,range(1,168,4),lambda f:FLOAT.z+.04*smooth((f-70)/22),
         turbidity=[(1,0.),(28,.05),(45,.19),(92,.91),(130,.97)])
    surge(st,mud)
    duck=witness(st,mud)
    st.group('01  SKY & LIGHT')
    lamp=st.light('Duck • catchlight','AREA','E4F3FF',7.2,(-1.539,-1.08,.364),(-1.882,-.19,-.082),.521)
    visible(lamp,102)
    cut(st,'01 • Ten seconds',[
        (1,(-2.29,-1.313,.037),(-2.326,-.196,-.081),42),
        (23,(-2.398,-1.177,-.015),(-2.304,-.196,-.077),46),
        (32,(-2.292,-1.408,.076),(-2.437,-.196,-.088),41)],3.1)
    wide=cut(st,'02 • Undercut',[
        (33,(-1.567,-4.447,.629),(-2.998,-.711,-.406),32),
        (57,(-1.831,-4.216,.212),(-3.157,-.781,-.464),32),
        (73,(-1.518,-4.516,.136),(-2.937,-.772,-.443),33),
        (85,(-1.069,-4.213,.376),(-2.654,-.653,-.295),34),
        (101,(-1.521,-3.406,.576),(-2.322,-.342,-.141),35)],5.1)
    shake(wide,80,98,.046,1.)
    cut(st,'03 • Buried to the goggles',[
        (102,(-1.666,-1.382,.083),(-1.935,-.204,-.094),44),
        (117,(-1.735,-1.101,.013),(-1.918,-.198,-.089),46),
        (139,(-1.871,-.996,-.034),(-1.9,-.217,-.076),48),
        (165,(-1.909,-.918,-.058),(-1.899,-.219,-.079),49)],4.1)
