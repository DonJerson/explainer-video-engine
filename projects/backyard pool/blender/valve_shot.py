"""Moving cutaway of the spring-loaded relief valve. A close-up illustration."""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector

from basin import rockbed
from equipment import make_valve
from landscape import icosphere
from engine.studio import Batch, grow, place, rgb, tree_of

# Source frame 2085 is the first frame of this insert. The click is at 2235.
CLICK = 151
FRAMES = 270
LENS = [
    (1,   (-.176,-.712,.178),(-.049,.024,-.025), 44),
    (42,  (-.116,-.554,.018),(-.024,0,-.122), 43),
    (74,  (-.043,-.460,.012),(-.003,0,-.075), 43),
    (122, (-.009,-.408,.015),(0,0,-.066), 44),
    (149, (.009,-.416,.019),(0,0,-.075), 44),
    (161, (.012,-.427,.022),(0,0,-.059), 44),
    (208, (.043,-.455,.034),(0,0,-.044), 42),
    (270, (.118,-.566,.126),(.012,0,.002), 42),
]


def sump_light(st):
    """Side keys give polished turnings a bright edge against a dark sump."""
    st.group('01  INSPECTION LIGHT')
    world = bpy.data.worlds.new('Below grade')
    st.scene.world=world
    world.use_nodes=True
    fill=world.node_tree.nodes['Background']
    fill.inputs[0].default_value=rgb('46637E')
    fill.inputs[1].default_value=.26
    st.light('Warm inspection key','AREA','FFE0AE',2.75,(-.165,-.21,.201),(0,0,-.055),.148)
    rim=st.light('Blue rim','AREA','84C5FB',2.42,(.201,.085,.136),(0,0,-.016),.15)
    rim.data.shape='RECTANGLE'
    rim.data.size_y=.03
    strip=st.light('Left strip','AREA','FFEAD0',1.14,(.105,-.203,-.068),(0,0,-.09),.059)
    strip.data.shape='RECTANGLE'
    strip.data.size_y=.195
    st.light('Motion edge','AREA','FFF7E8',.68,(-.05,.116,.16),(0,0,0),.08)
    led=st.light('Groundwater bounce','AREA','24B8FF',.78,(0,-.09,-.236),(0,0,-.099),.087)
    for f,e in [(1,.07),(82,.11),(133,.74),(157,1.08),(225,.39),(270,.16)]:
        led.data.energy=e
        led.data.keyframe_insert('energy',frame=f)


def cut_slab(st):
    st.group('04  SECTION / CUT AGGREGATE')
    rng = Random(19)
    concrete=st.mat('Shotcrete • section','69797E',.74,texture='gunite',size=.224,amount=.41,normal=.34)
    lining=st.mat('Quartz • section','D1E5EF',.27,texture='plaster',size=.329,amount=.24,normal=.18)
    epdm=st.mat('Rubber seat','122330',.54)
    gunmetal=st.mat('Drain collar','5B6878',.35,.85)
    dark=st.mat('Back of shaft','18364A',.7)
    steel=st.mat('Stainless','A5B3B6',.3,.84)
    for sign in (-1,1):
        # Relief socket follows the stepped profile of the cap, neck and thread.
        section = [(x*sign,z) for x,z in [(.068,-.012),(.49,-.012),(.49,-.141),
                     (.047,-.141),(.047,-.03),(.056,-.02),(.068,-.02)]]
        st.prism('Slab',section,.0,.51,concrete,.0007)
        st.box('Plaster finish',(sign*.279, .255,-.0068),(.421,.51,.0115),lining,.0007)
        st.box('Elastomer joint',(sign*.0605,.006,-.014),(.014,.013,.012),epdm,.0006)
        st.box('Thread seat',(sign*.049,.012,-.082),(.004,.024,.12),gunmetal,.00048)
        st.cyl('Reinforcement',(sign*.157,-.002,-.084),(sign*.157,.25,-.084),.0085,steel,36,.0006)
        st.cyl('Rebar end',(sign*.157,-.0025,-.084),(sign*.157,.0,-.084),.0067,gunmetal,28)
    st.box('Backfill', (0,.238,-.071),(.14,.34,.139),concrete,.001)
    st.box('Plaster rear',(0,.286,-.0068),(.14,.434,.0115),lining,.0007)
    # Fill the two rear corners around the circular seat.
    outline=[(.06855*cos(k*tau/128),.06855*sin(k*tau/128)) for k in range(65)]
    outline.extend([(-.06855,.071),(.06855,.071)])
    n=len(outline)
    v=[(x,y,z) for z in (-.0124,-.00105) for x,y in outline]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    f.extend((k,k+n,(k+1)%n+n,(k+1)%n) for k in range(n))
    st.mesh('Recess',v,f,lining,outward=True,bevel=.00022)
    st.box('Sump interior',(0,.54,.095),(1.36,.03,.72),dark,.025)
    st.box('Ground behind gravel',(0,.065,-.273),(1.48,.09,.254),dark,.002)
    st.box('Floor bed',(0,.042,-.505),(1.48,.11,.292),dark,.002)
    # Small embedded chips break the cut surface between the smooth plaster and stone.
    chips=Batch()
    colors=[st.mat('Aggregate '+c,c,.84) for c in ['56656D','8D9392','9BA2A1','788185','566474']]
    v,faces=icosphere(1)
    for _ in range(900):
        s=rng.uniform(.0005,.0044)
        X=rng.uniform(.053+s,.467)
        if rng.random()<.5:
            X=-X
        z=rng.uniform(-.137,-.028)
        chips.add([(X+p.x*s,-.00017+p.y*s*.23,z+p.z*s*rng.uniform(.46,1.08)) for p in v],
                  faces,rng.randrange(len(colors)))
    chips.build(st,'Aggregate flakes',colors)
    # Tightly interlocked, faceted stone. The collector opens just below the spring.
    for sign in (-1,1):
        x0,x1=(.043,.444) if sign==1 else (-.444,-.043)
        rockbed(st,x0,x1,lambda x:-.228,19,'Drainage aggregate',y=.001,levels=10,size=.0152,bright=True)
    rockbed(st,-.046,.044,lambda x:-.25,5,'Washed stone',y=.012,levels=9,size=.0142,bright=False)
    rockbed(st,-.48,.48,lambda x:-.421,41,'Base gravel',y=-.002,levels=13,size=.019)
    rockbed(st,-.48,.48,lambda x:-.383,42,'Receding gravel',y=.011,levels=12,size=.018)
    grit=st.mat('Grit','625E5A',.91,texture='gravel',size=.108,amount=.55,normal=.29)
    st.box('Ground facing',(0,.017,-.44),(1.28,.013,.331),grit)


def arrow(st, name, size, material, pos):
    w,h=size*.23,size
    xy=[(-.42*w,0),(.42*w,0),(.42*w,.58*h),(w,.58*h),(0,h),(-w,.58*h),(-.42*w,.58*h)]
    ob=st.prism(name,xy,-size*.043,size*.043,material,size*.016)
    ob.location=pos
    ob.visible_shadow=False
    return ob


def pressure(st):
    st.group('06  GROUNDWATER')
    blue=st.mat('Water moving up','39C4FF',.3,emission='159AFF',power=.92)
    bubble=st.mat('Percolation','0D9CDA',.14,emission='00A4FA',power=.54,coat=.52)
    t,p=tree_of(bubble)
    p.inputs['Transmission Weight'].default_value=.19
    rng=Random(404)
    for j in range(50):
        x=rng.uniform(-.133,.133)
        z=rng.uniform(-.26,-.163)
        r=rng.uniform(.00105,.00315)
        ob=st.oval('Water bead',(x,-.017,z),(r,r,r*1.18),bubble,2)
        a=21+(j*29)%110
        b=a+rng.uniform(24,43)
        place(ob,[(a,(x,-.017,z)),((a+b)*.5,(x*.64,-.019,z+.027)),
                  (b,(x*.14,-.022,-.139))])
        grow(ob,[(a-1,0),(a+3,.86),(b-4,1),(b,0)])
    # The water behind the spring stays below the disk until it opens.
    tint=st.mat('Pressure window','0072AA',.26,emission='009FF5',power=.52,coat=.32)
    tree_of(tint)[1].inputs['Alpha'].default_value=.61
    col=st.box('Water behind spring',(0,.016,-.17),(.068,.00054,1),tint)
    col.visible_shadow=False
    for f,z in [(1,-.180),(54,-.165),(84,-.153),(126,-.056),(148,-.011),(155,.011),
                (184,.009),(217,-.003),(250,-.011),(270,-.011)]:
        col.location.z=(z-.18)/2
        col.scale.z=max(.000001,z+.18)
        col.keyframe_insert('location',frame=f)
        col.keyframe_insert('scale',frame=f)
    for i in range(49):
        r=rng.uniform(.00047,.00152)
        x=rng.choice((1,-1))*rng.uniform(.014,.028)
        y=rng.uniform(-.016,-.009)
        b=st.oval('Rising bead',(x,y,-.16),(r,r,r*1.58),blue,2)
        start=99+i*2.06
        end=start+32
        place(b,[(start,(x,y,-.156)),(start+19,(x*.86,y,-.075)),(end,(x,y,-.013))])
        grow(b,[(start-1,0),(start+2,.8),(end-2,1),(end,0)])
    # A single direction is shown throughout the pressure build.
    for k,x in enumerate([-.065,.065]):
        indicator = arrow(st,'Pressure indicator',.045,blue,(x,-.025,-.236))
        a=99+5*k
        place(indicator,[(a,(x,-.024,-.166)),(a+14,(x,-.024,-.131)),(147,(x,-.024,-.104)),(156,(x,-.024,-.075))])
        grow(indicator,[(a-1,0),(a+6,1.10),(a+9,1),(149,1),(156,0)])
    heat=st.mat('Seat highlight','FFB934',.24,emission='FF8113',power=2)
    amber=st.ring('Loaded O-ring',(0,0,.00004),(0,0,1),.0479,.00118,heat)
    for f,val in [(1,True),(121,True),(122,False),(150,False),(151,True)]:
        amber.hide_render=val
        amber.keyframe_insert('hide_render',frame=f)


def outflow(st):
    st.group('07  EQUALIZATION')
    rng=Random(453)
    leading=st.mat('Cool clear flow','43CCFA',.079,emission='0096DD',power=.18,coat=.28)
    p=tree_of(leading)[1]
    p.inputs['Transmission Weight'].default_value=.59
    p.inputs['IOR'].default_value=1.333
    splash=st.mat('Air in water','A6FAFF',.13,emission='59DDFF',power=.43)
    sea=st.mat('Water entering pool','009AD7',.123,emission='0B88D5',power=.19,coat=.43)
    bs=tree_of(sea)[1]
    bs.inputs['Transmission Weight'].default_value=.34
    bs.inputs['IOR'].default_value=1.333
    bs.inputs['Alpha'].default_value=.48

    # The section is cut along Y. Stay on the visible radial arc of the seat,
    # leave the stem silhouette clear and maintain a downward ballistic curve.
    for i in range(36):
        a=(((i%18)/17)-.24)*tau*.17
        if i>=18:
            a=tau*.5-a
        ux,uy=cos(a),sin(a)
        reach=rng.uniform(.043,.085)
        peak=rng.uniform(.006,.021)
        path=[(ux*.026,uy*.026,-.006),(ux*.029,uy*.029,.0025),
              (ux*.037,uy*.037,.0078),(ux*.045,uy*.045,.0097)]
        for k in range(27):
            u=k/26
            radial=.047+u*reach
            path.append((ux*radial,uy*radial,.010+.003*u+4*peak*u*(1-u)-.019*u*u))
        jet=st.tube('Jet',path,rng.uniform(.00067,.00218),leading,resolution=2)
        # The growing curve changes topology. Use transform blur alone on these jets.
        if hasattr(jet.cycles, 'use_deform_motion'):
            jet.cycles.use_deform_motion=False
        jet.data.bevel_factor_mapping_end='SPLINE'
        for k,pnt in enumerate(jet.data.splines[0].points):
            pnt.radius=1.28-.6*(k/30)+rng.uniform(-.12,.12)
        for frame in range(151,201,4):
            jet.scale.z=1+.09*sin(.45*frame+i)
            jet.keyframe_insert('scale',frame=frame)
        fr=153+i%4
        for k,b in [(1,0),(fr,0),(fr+10,1.),(188+i%4,1.),(208+i%4,0.)]:
            jet.data.bevel_factor_end=b
            jet.data.keyframe_insert('bevel_factor_end',frame=k)
        for k in (0,1):
            rr=rng.uniform(.00043,.00151)
            bead=st.oval('Splash bead',(0,0,0),(rr,rr,rr*1.38),splash if (i+k)%4==0 else leading,2)
            a0=fr+4+9*k+rng.uniform(0,4)
            fade=a0+rng.uniform(12,21)
            pts=[]
            for n in range(6):
                u=n/5.
                d=.054+u*reach*1.53
                pts.append((a0+(fade-a0)*u,(d*ux,d*uy,.017+5.7*peak*u*(1-u)-.01*u*u)))
            place(bead,pts)
            grow(bead,[(a0-1,0),(a0+2,1),(fade-2,1),(fade+1,0)])

    filled=st.empty("Equalizing water")
    # A continuous rippled surface and a transparent section that rises behind the stem.
    nx=145
    verts=[(-.6+i*1.2/(nx-1), -.077+.64*j/23, .0014*sin(.84*i+.5*j)*cos(.28*i-.47*j))
           for j in range(24) for i in range(nx)]
    faces=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(23) for i in range(nx-1)]
    top=st.mesh('Water level',verts,faces,sea,smooth=True,parent=filled)
    top.visible_shadow=False
    place(filled,[(1,(0,0,-.4)),(156,(0,0,-.399)),(178,(0,0,-.007)),
                  (198,(0,0,.039)),(237,(0,0,.081)),(270,(0,0,.099))])
    # Hide the plane until it breaks the floor, then let the liquid rise.
    for f,v in [(1,True),(179,True),(180,False)]:
        top.hide_render=v
        top.keyframe_insert('hide_render',frame=f)
    layer = st.mat('Cutaway lens','0278B8',.39, emission='00B6F8',power=.62)
    p=tree_of(layer)[1]
    p.inputs['Alpha'].default_value=.54
    p.inputs['Specular IOR Level'].default_value=.05
    face=st.mesh('Water section',[(-.6,0,-.5),(.6,0,-.5),(.6,0,.5),(-.6,0,.5)],[(0,1,2,3)],layer,position=(0,-.077,0))
    face.visible_shadow=False
    for frame,h in [(1,0),(179,0),(198,.039),(237,.081),(270,.099)]:
        face.scale.z=max(.000001,h)
        face.location.z=h*.5
        face.keyframe_insert('location',frame=frame)
        face.keyframe_insert('scale',frame=frame)


def create(st):
    st.group('05  RELIEF VALVE')
    valve=make_valve(collection=st.collection)
    for f,v in [(1,0.),(CLICK-1,0.),(CLICK,.32),(CLICK+3,1.),(CLICK+6,.918),
                (CLICK+10,1.),(188,.944),(215,.55),(235,.20),(251,0.),(270,0.)]:
        valve['open_fraction']=v
        valve.keyframe_insert(data_path='["open_fraction"]',frame=f)
    for frame, title in [(1,"Under the floor"),(25,"Gravel"),(61,"Relief valve"),(112,"Pressure"),
                         (CLICK,"CLICK"),(174,"Water rises"),(215,"Equal pressure"),(251,"Closed")]:
        st.scene.timeline_markers.new(title, frame=frame)
    cut_slab(st)
    pressure(st)
    outflow(st)
    st.scene.frame_end=FRAMES
    return valve
