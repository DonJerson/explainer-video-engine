"""Concrete Boat. Wet side, soil, shotcrete section and permanent fittings."""
from math import pi, cos, sin, tau, radians
from random import Random

from mathutils import Vector, Euler

from engine.studio import Batch, orient, place
from landscape import icosphere
from water import FRONT, SURFACE, plaster, build_water, wake
from duck import make_duck

BED = [(-3,-.94),(-2.99,-1.),(-2.952,-1.055),(-2.91,-1.084),(-2.84,-1.1),
       (-.27,-1.1),(-.13,-1.135),(1.72,-2.065),(1.86,-2.1),(2.84,-2.1),
       (2.91,-2.084),(2.952,-2.055),(2.99,-2.),(3,-1.94)]
INNER = [(-3,0),*BED,(3,0)]


def floor_z(x):
    return -1.1 - min(1,max(0,(x+.2)/2.))


def offset(depth):
    # Quarter-round concave edges keep the plaster thickness visible at a cut.
    pts = []
    for i,(x,z) in enumerate(INNER):
        if i==0 or i==len(INNER)-1:
            pts.append((x+(-depth if x<0 else depth),z))
        else:
            a,b=Vector(INNER[i-1]),Vector(INNER[i+1])
            v=Vector((x,z))
            direction=((v-a).normalized()+(b-v).normalized()).normalized()
            pts.append((x+depth*direction.y,z-depth*direction.x))
    return pts


def rockbed(st, lo, hi, base, count, name="Washed gravel", y=-1.62, levels=3,
            size=.047, bright=False, parent=None):
    rng=Random(305)
    tones = ['E7DECB','90949C','C4BFB5','AAAEB3','C1C1BF','858FA3'] if bright else [
             'BBB3A2','737579','B1AC9C','90959E','C4C2BC','707985']
    mats = [st.mat('Granite '+x,x,.87) for x in tones]
    a=Batch()
    v,f=icosphere(1)
    for row in range(levels):
        for i in range(count):
            x=lo+(hi-lo)*(i+rng.uniform(-.19,.19)+(.45 if row%2 else 0))/count
            z=base(x)+(row-(levels-1)/2)*size*1.21+rng.uniform(-.25,.25)*size
            yy=y+rng.uniform(-.12,.12)*size
            sc=Vector((rng.uniform(.94,1.36),rng.uniform(.65,1.24),rng.uniform(.74,1.08)))*size
            rot=Euler((rng.random()*pi,rng.random()*pi,rng.random()*pi)).to_matrix()
            center=Vector((x,yy,z))
            a.add([center + rot @ (q*sc*rng.uniform(.93,1.14)) for q in v],f,rng.randrange(len(tones)))
    return a.build(st,name,mats,parent=parent)


def substrate(st):
    st.group('04  EARTH')
    clay=st.mat('Clay','9F663D',.82,texture='clay',size=1.8,amount=.38,normal=.17)
    top=st.mat('Garden soil','5C412C',.85,texture='soil',size=2.2,amount=.45,normal=.23)
    earth=st.mat('Weathered loam','865537',.91,texture='soil',size=2.2,amount=.39,normal=.14)
    rock=st.mat('Deep earth','664533',.91,texture='clay',size=2.9,amount=.23)
    gravel=st.mat('Drainage bed','757471',.9,texture='gravel',size=.85,amount=.58,normal=.38)
    outer=offset(.363)
    outline=[(-24,-.038),(-3.363,-.038),*outer[1:-1],(3.363,-.038),(24,-.038),(24,-5.4),(-24,-5.4)]
    st.prism('Soil profile',outline,FRONT+.006,2.5,earth)
    for sign in (-1,1):
        st.box('Topsoil',(sign*8.18,0,-.215),(9.62,3.19,.35),top)
        side= [(-3.363,-.39),(-12,-.39),(-12,-1.97),(-3.363,-2.27)]
        if sign>0:
            side=[(-x,z) for x,z in side]
        st.prism('Ochre clay',side,FRONT-.0005,FRONT+.035,clay)
    line=[(x*.5, -2.70+.056*cos(x*.48)+.028*sin(x*1.62)) for x in range(-24,25)]
    st.prism('Dark subgrade',line+[(12,-32),(-12,-32)],FRONT-.002,FRONT+.02,rock)
    st.prism('Gravel base',offset(.23)[1:-1]+list(reversed(outer[1:-1])),FRONT,1.72,gravel)
    rockbed(st,-2.97,2.98,lambda x:floor_z(x)-.305,126,levels=3,size=.032)
    st.box('Sump throat',(1.958,-1.617,-2.274),(.220,.034,.086),gravel,.005)
    rockbed(st,1.849,2.066,lambda x:-2.284,12,'Sump stones',y=-1.638,levels=5,size=.0132)
    for sign in (-1,1):
        c=sign*3.285
        st.box('Backfill',(c,0,floor_z(c)*.5),(.145,3.2,-floor_z(c)),gravel)
        rockbed(st,c-.06,c+.07,lambda x:floor_z(c)*.5,2,levels=int(-floor_z(c)*17),size=.047)
    # Sparse aggregate and a subtle sediment line in the section, no visual snow.
    rng=Random(833)
    v,f=icosphere(1)
    chunks=Batch()
    gravel_colors=[st.mat("Flint "+c,c,.91) for c in ('6F4734','906444','BE8C61','80573A','754C33')]
    for _ in range(620):
        x=rng.uniform(-8.,8.)
        z=rng.uniform(-4.6,-.25)
        if abs(x)<3.41 and z>floor_z(x)-.443:
            continue
        r=rng.uniform(.009,.056)
        c=Vector((x,-1.595,z))
        chunks.add([c+Vector((q.x*r*1.25,q.y*r*.44,q.z*r*.7)) for q in v],f,rng.randrange(5))
    chunks.build(st,'Stones in profile',gravel_colors)


def shell(st):
    st.group('05  POOL / STRUCTURE')
    cement=st.mat("Gunite", '949593',.82,texture='gunite',size=1.3,amount=.54,normal=.42)
    skim=st.mat('Plaster section','E4F1EC',.55)
    under=st.mat('Dry quartz','CCD9D9',.52,texture='plaster',size=1.13,amount=.23, normal=.23) if st.storm else plaster(st)
    steel=st.mat('Steel cut ends','434B4C',.29,.8)
    st.prism("Shotcrete shell",offset(.042)+offset(.226)[::-1],FRONT-.001,1.78,cement,.005)
    st.prism("Plaster coat",INNER+offset(.042)[::-1],FRONT-.002,1.62,under,.003)
    st.prism("White plaster edge",INNER+offset(.034)[::-1],FRONT-.012,FRONT-.001,skim,.002)
    st.prism('Back wall', [(-3.019,.001),(-3.019,-.94),*BED[1:-1],(3.019,-1.94),(3.019,.001)],
             1.60,1.795,under)
    for i in range(21):
        x= -.0 + (i-10)*.293
        z=floor_z(x)-.122
        st.cyl("Cut steel",(x,FRONT-.025,z),(x,FRONT+.04,z),.017,steel,16,.002)
    for sign in [-1,1]:
        for j in range(3 if sign<0 else 6):
            x,z=sign*3.126,-.25-.299*j
            st.cyl('Cut steel',(x,FRONT-.023,z),(x,FRONT+.04,z),.017,steel,16,.002)
    st.tube('Lateral steel',[(x,FRONT-.006,z) for x,z in offset(.129)],.009,steel)
    return under


def finish(st):
    st.group("07  STONE & CERAMIC")
    tile=[st.mat('Glazed tile '+c,c,.14,coat=.5) for c in ('1668C4','176CC2','1162B6','1E74C3','156CCA')]
    cope=[st.mat('Limestone '+c,c,.18 if st.storm else .53,texture='coping',size=1.08,amount=.39,normal=.28)
          for c in ('EEDFC8','E4D6BD','D8CAB4','E1D6BD')]
    grout=st.mat('Warm joints','9E947F',.67)
    pavers=[st.mat('Flagstone '+c,c,.18 if st.storm else .73,texture='coping',size=1.44,amount=.34,normal=.19)
            for c in ('CDB99C','C7B293','D1BCA2','CDB99D','C5AE92')]
    line=st.mat('Waterline white','FDFBF3',.2,coat=.16)
    rng=Random(3220)
    for row in range(3):
        z=-.046-.096*row
        for j in range(44):
            l=5.996/44
            st.box('Ceramic',(-2.998+l*(j+.5),1.593,z),(l-.003,.022,.0925),rng.choice(tile),.0028,segments=2)
        for sign in (-1,1):
            for j in range(24):
                l=3.178/24
                st.box('Ceramic',(sign*2.992,-1.599+l*(j+.5),z),(.023,l-.003,.092),rng.choice(tile),.0028,segments=2)
    st.box('Waterline',(0,1.577,SURFACE+.016),(5.997,.006,.022),line,.002)
    for sign in (-1,1):
        st.box("Waterline",(sign*2.976,0,SURFACE+.016),(.006,3.2,.022),line,.002)
    for j in range(12):
        st.box("Bullnose",((j-5.5)*.49,1.743,.048),(.485,.412,.102),rng.choice(cope),.017,segments=5)
    for sign in (-1,1):
        for j in range(8):
            side=3.55/8
            st.box("Bullnose",(sign*3.15,-1.6+side*(j+.5),.048),(.414,side-.005,.102),rng.choice(cope),.016,segments=4)
        st.box('Paver base',(sign*3.725,.17,-.026),(.73,3.548,.092),grout,.004)
        for j in range(7):
            st.box('Limestone paver',(sign*3.725,-1.6+(j+.5)*3.548/7,.022),(.719,3.548/7-.004,.043),rng.choice(pavers),.004)
    st.box('Paver base',(0,2.484,-.043),(8.18,1.072,.123),grout,.005)
    for row in range(2):
        for j in range(13):
            st.box('Limestone paver',((j-6)*.63,2.218+.534*row,.022),(.625,.529,.044),rng.choice(pavers),.004)


def fittings(st):
    st.group("08  WATERLINE HARDWARE")
    chrome = st.mat('Brushed 316','CCD9E1',.206,.92,coat=.12)
    rubber = st.mat('Seals','26323C',.46)
    pvc = st.mat('PVC ivory','E9EBDE',.36,coat=.14)
    lamp = st.mat('LED lens','C3F8FF',.19,emission='2DD7FF',power=(3.1 if st.night else .37))
    # Two stainless handrails, curved returns and non-slip steps.
    mid = -1.02
    for x in (mid-.27,mid+.27):
        pts=[(x,1.837,.073),(x,1.837,.486)]
        pts.extend((x,1.579+.258*cos(pi*j/28),.486+.258*sin(pi*j/28)) for j in range(1,29))
        pts.extend([(x,1.321,-.786)])
        pts.extend([(x,1.436-.115*cos(pi*j/28),-.786-.115*sin(pi*j/28)) for j in range(1,15)])
        pts.append((x,1.592,-.901))
        st.tube('Ladder rail',pts,.027,chrome,resolution=4)
        st.cyl('Anchor foot',(x,1.837,.092),(x,1.837,.132),.077,chrome,40,.009,r2=.045)
        st.cyl('Wall foot',(x,1.54,-.9),(x,1.603,-.9),.053,rubber,20,.005)
    for i in range(3):
        z=-.166-i*.295
        st.box('Step',(mid,1.321,z),(.51,.107,.043),chrome,.012)
        st.box('Grip',(mid,1.306,z+.02),(.456,.085,.016),rubber,.005)
        for j in range(3):
            st.box('Step rib',(mid,1.305+(j-1)*.019,z+.029),(.428,.004,.003),chrome,.001)
    for x in (-2.17,1.66):
        st.cyl('Light niche',(x,1.558,-.678),(x,1.617,-.678),.125,pvc,40,.008)
        st.cyl('Sealed lamp',(x,1.535,-.678),(x,1.559,-.678),.094,lamp,40,.009)
        st.ring('Steel bezel',(x,1.546,-.678),(0,1,0),.103,.008,chrome)
        if st.night:
            light = st.light('Pool LED','POINT','20DAFF',120.,(x,1.295,-.63),width=.27)
            for frame,watts in ((1,2.),(8,2.),(12,117.),(301,117.)):
                light.data.energy=watts
                light.data.keyframe_insert('energy',frame=frame)
    for x in (-2.55,.14,2.47):
        for r,thickness,mat in [(.081,1.562,pvc),(.055,1.552,rubber),(.05,1.546,pvc),(.023,1.543,rubber)]:
            st.cyl('Eyeball return',(x,thickness,-.412),(x,1.597,-.412),r,mat,28,.004)
    st.box('Skimmer frame',(1.11,1.56,-.126),(.464,.042,.224),pvc,.012)
    st.box('Weir shadow',(1.11,1.534,-.126),(.398,.012,.162),rubber,.009)
    st.box('Skimmer flap',(1.11,1.51,-.186),(.381,.027,.052),pvc,.007).rotation_euler.x = -.31
    for x in (1.45,2.3):
        z=floor_z(x)
        r=st.empty('Floor drain',(x,-.33,z))
        if x<1.8:
            r.rotation_euler.y=.466
        st.cyl('Drain rim',(0,0,-.01),(0,0,.028),.154,pvc,40,.008,parent=r)
        st.cyl('Drain',(0,0,.027),(0,0,.031),.128,rubber,36,parent=r)
        for i in range(-6,7):
            y=i*.019
            w=2*(.129**2-y*y)**.5
            st.box('Grate',(0,y,.034),(w,.008,.009),pvc,.002,r)


def duck_rig(st, pos, travel=.36):
    st.group('09  DUCK')
    x,y=pos
    root=st.empty('Duck • drift')
    body = make_duck(collection=st.collection)
    body.parent = root
    wake(st,root)
    frames=range(1,307,5)
    place(root,[(k,(x+travel*((k-1)/150-.37),y+.061*sin(.031*k),SURFACE+.001)) for k in frames])
    place(body,[(k,(0,0,.006*sin(k*.167)+.003*sin(.09*k))) for k in frames])
    orient(body,[(k, (2.9*sin(.187*k),3.8*cos(.121*k),27+11*cos(.038*k))) for k in frames])
    return root


def complete_pool(st, duck_position=(.12,-.94)):
    substrate(st)
    shell(st)
    finish(st)
    fittings(st)
    build_water(st,BED,duckpos=duck_position)
    duck_rig(st,duck_position)
