"""The cage and its cover. Each spray pass is timed in surface coordinates."""
from math import cos, sin, pi, tau, sqrt, radians
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from basin import offset, floor_z
from engine.construction import make_nozzle
from engine.grains import Flight
from engine.animation import affix, cut, linear, visible
from stage import yard
from engine.studio import bend_path, grow, place, param, tree_of
from _walls_kit import ground, slab, age_material, bed_z, resample_pair
from water import FRONT

OUTER=offset(.226)
CORE=offset(.042)
RH=.014
ROW_Y=1.756
VERT_Y=1.725


def trough(st):
    """A wide, open delivery chute moving along the trench."""
    steel=st.mat('Hopper • galvanized lip','B4BDC5',.33,.77)
    paint=st.mat('Hopper • yellow enamel','F39E19',.4,.28)
    dark=st.mat('Hopper • band','222E37',.38,.52)
    feed=st.empty('Mobile hopper')
    st.box('Sliding bed',(-.68,0,.29),(1.54,2.44,.054),steel,.015,feed).rotation_euler.y=.416
    for side in [-1,1]:
        st.prism('Flared cheek',[(-1.41,.53),(.025,-.006),(.038,.22),(-1.41,.94)],
                 side*1.19-.037,side*1.19+.037,paint,.012,feed)
        for k in range(4):
            x=-.074-.32*k
            st.cyl('Rivet',(x,side*1.225,.062-x*.4),(x,side*1.244,.062-x*.4),.024,dark,8,.002,parent=feed)
    st.box('Reinforced lip',(0,0,-.019),(.075,2.49,.061),paint,.009,feed)
    place(feed,[(-6,(-3.7,.07,-.01)),(28,(3.37,.07,-.01)),(37,(3.97,.07,1.42))])
    linear(feed)
    visible(feed,end=35,children=True)


def gravel(st):
    st.group('04A  STONE DELIVERY')
    trough(st)
    bg=st.mat('Subbase','7E7E79',.92,texture='gravel',size=.69,amount=.87,normal=.52)
    # The bed rises where the first aggregate arrives. The sides are the
    # exposed soil returns. Forms stand behind the wall steel.
    outer,inner=resample_pair(offset(.363)[1:-1],OUTER[1:-1],.047)
    def grid(profile):
        return np.array([[(x,y,z) for x,z in profile] for y in np.linspace(FRONT,1.825,58)])
    B,F=grid(outer),grid(inner)
    F[:,:,2]-=.017
    X,Y=F[:,:,0],F[:,:,1]
    T=2.85+(X+3.26)*4.45+.91*np.sin(Y*3.5+X*2)+.57*np.cos(Y*10.1)
    slab(st,'Graded bed',B,F,T,bg,duration=3.6,lumps=.063,lump_scale=13.)
    st.prism('Earth • left return',[(x,z-.007) for x,z in [offset(.363)[0],offset(.363)[1],OUTER[1],OUTER[0]]],
             FRONT,1.957,st.materials['Fresh cut soil'])
    st.prism('Earth • right return',[(x,z-.007) for x,z in [offset(.363)[-2],offset(.363)[-1],OUTER[-1],OUTER[-2]]],
             FRONT,1.957,st.materials['Fresh cut soil'])
    st.prism('Earth • rear form', OUTER, 1.827,1.969,st.materials['Fresh cut soil'])
    rng=Random(708)
    sets=[Flight() for _ in range(5)]
    for i in range(7620):
        x=rng.uniform(-3.098,3.107)
        y=rng.uniform(-1.579,1.743)
        # A double row at the front shows the actual depth of the crushed stone.
        if i<290:
            x=-3.08+6.155*(i%145)/144
            y=FRONT+.004
        r=rng.uniform(.018,.037)
        z=bed_z(OUTER,x)-rng.uniform(.012,.032)
        if i<290:
            z-=.039*(i//145+1)
        a=-6+(x+3.7)/.208+rng.uniform(-1.21,.62)
        origin=(-3.7+(a+6)*.208+rng.uniform(.05,.19),y*.668+.047,.02+rng.uniform(0,.06))
        dur=rng.uniform(5.8,7.27)
        sets[rng.randrange(5)].add(origin,(x,y,z),a,a+dur,
                                      (r,r*rng.uniform(.71,1.17),r*.92),arch=-z*.209,
                                      spin=(rng.uniform(-6,6),rng.uniform(-6,6),rng.uniform(-6,6)))
    for flight,c in zip(sets,('B5AE9E','827F7B','ABA99F','9CA0A6','D6CFC4')):
        flight.build(st,'Tumbled granite',st.mat('Crushed • '+c,c,.86),stick=True)


def cage(st):
    st.group('05  STEEL / 48 BARS')
    steel=st.mat('Rolled steel','75858E',.30,.76)
    rib=st.mat('Mill scale','98A6AB',.36,.82)
    wire=st.mat('Annealed tie','A35F35',.32,.84)
    bars=[]
    # Outer hoops land first. Longitudinal bars then sit one diameter inside.
    def bar(name,pts,f,delta):
        ob=st.tube(name,pts,RH,steel,resolution=3)
        ob['bar_number']=len(bars)+1
        affix(ob,f,delta,5)
        bars.append(ob)
        return ob
    concrete=st.mat('Spacer concrete','ABA59C',.81,texture='gunite',size=.7,amount=.42,normal=.32)
    for j in range(6):
        for x in (-2.32,-.83,1.06,2.43):
            at=(x,1.463-2*j*.278,floor_z(x)-.203)
            chair=st.box('Bar support',at,(.094,.092,.079),concrete,.009)
            affix(chair,35+j*.51,(0,0,.28),3)
    U=offset(.15)
    for i in range(12):
        y=1.463-i*.278
        bar('Bent hoop',[(x,y,min(z,-.061)) for x,z in U],38+i*1.11,(0,0,1.68))
    for sign in [-1,1]:
        for i in range(3 if sign<0 else 5):
            x,z=sign*3.117,-.251-i*(.30 if sign<0 else .377)
            bar('Side bar',[(x,FRONT-.02,z),(x,1.695,z)],52+i*1.25+(sign+1)*.45,(-sign*.51,0,0))
    for j in range(7):
        z=-.171-.289*j
        x0=-3.082 if z> -1.141 else max(-.12,(-z-1.14)*2-.20)
        h=bar('Rear wale',[(x0,ROW_Y,z),(3.082,ROW_Y,z)],52+(6-j)*1.32,(0,-.55,0))
        for x in [1.758]:
            # Helical deformations, raised slightly from the rolled core.
            pts=[(x+.018*k/24,ROW_Y+.0141*cos(tau*k/24),z+.0141*sin(tau*k/24))
                 for k in range(-24*27,24*27+1)]
            spiral=st.tube('Deformed ribs',pts,.00137,rib,parent=h,resolution=1)
            visible(spiral,h['contact']-5)
    for i in range(21):
        x=(i-10)*.293
        z=floor_z(x)-.118 if abs(x)<2.9 else bed_z(offset(.118),x)
        l=bar('Longitudinal',bend_path([(x,FRONT-.019,z),(x,VERT_Y,z),(x,VERT_Y,-.065)],.132),
              63+i*1.03,(0,0,1.67))
        if 1.1 < x < 2.4:
            pts=[(x+.0141*cos(tau*k/24),VERT_Y+.0141*sin(tau*k/24),-1.038+.018*k/24)
                 for k in range(-24*33,24*34+1)]
            coil=st.tube('Deformed ribs',pts,.00137,rib,parent=l,resolution=1)
            visible(coil,l['contact']-5)
    assert len(bars)==48
    # A diagonal tie wraps around the two crossing rods. The two free ends
    # wind around one another in the jaws of the cutter.
    q=Vector((1.758,(ROW_Y+VERT_Y)*.5,-1.038))
    for i in range(21):
        x=(i-10)*.293
        for j in range(7):
            z=-.171-.289*j
            if z<floor_z(x)+.067:
                continue
            hero=i==16 and j==3
            a=Vector((x,q.y,z))
            loop=[a+Vector((.025*sin(tau*k/40),-.034*cos(tau*k/40),.025*sin(tau*k/40)))
                  for k in range(41)]
            ob=st.tube('Saddle tie',loop,.0023,wire,resolution=2)
            t=85 if hero else (67+i*1.04+(6-j)*.96)
            ob.cycles.use_motion_blur=False
            visible(ob,t)
            for f,v in [(t,.005),(t+(8 if hero else 3),1.)]:
                ob.data.bevel_factor_end=v
                ob.data.keyframe_insert('bevel_factor_end',frame=f)
    for sign in [-1,1]:
        pts=[q+Vector((sign*.0027*cos(tau*k/25),-.033-k*.00046,sign*.0027*sin(tau*k/25))) for k in range(64)]
        end=st.tube('Twisted tail',pts,.0021,wire,resolution=2)
        end.cycles.use_motion_blur=False
        visible(end,91)
        for f,v in [(91,.01),(104,1.)]:
            end.data.bevel_factor_end=v
            end.data.keyframe_insert('bevel_factor_end',frame=f)
    tying_tool(st,q)


def tying_tool(st,q):
    """Compact rotary tie hook, with its axis passing through the wire."""
    hook=st.empty('Twister • axis')
    chromium=st.mat('Twister • nickel','A7BAC5',.25,.87)
    iron=st.mat('Twister • oxide','192F39',.37,.74)
    grip=st.mat('Twister • lacquer','F26419',.39,coat=.25)
    pts=[(-.006,.016,0),(-.010,.009,0),(-.006,.002,0),(.004,.002,0),(.01,-.005,0),(.004,-.014,0),(0,-.024,0),(0,-.062,0)]
    st.tube('Twister • hook',pts,.0034,chromium,parent=hook)
    for r,c,a,b in [(.008,iron,-.051,-.071),(.012,chromium,-.07,-.086),(.018,grip,-.085,-.168),
                     (.020,iron,-.161,-.235),(.021,grip,-.23,-.26)]:
        st.cyl('Twister • shaft',(0,a,0),(0,b,0),r,c,36,.0018,parent=hook)
    for i in range(7):
        st.ring('Grip flutes',(0,-.168-.009*i,0),(0,1,0),.020,.0017,iron,hook,32)
    hook.rotation_mode='XYZ'
    for f,dy,t in [(83,-.28,0),(92,-.047,0),(104,-.064,2.5),(108,-.10,2.5),(114,-.39,2.5)]:
        hook.location=q+Vector((.31*(dy+.048),dy,.41*(dy+.048)))
        hook.rotation_euler=(.37,t*tau,-.31)
        hook.keyframe_insert('location',frame=f)
        hook.keyframe_insert('rotation_euler',frame=f)
    visible(hook,84,113,True)


def build(st,shot):
    st.scene.render.motion_blur_shutter=.095
    yard(st,(1,223,58,13))
    ground(st)
    gravel(st)
    cage(st)
    spray(st)
    st.group('01  SKY & LIGHT')
    st.light('Side light • ribs','AREA','F6F6F6',9.,(2.7,.30,.15),(1.67,1.57,-1.0),1.15)
    st.light('Sky fill • work bay','AREA','D1E9FF',48.,(.08,-.36,.32),(1.59,1.60,-.9),2.65)
    cut(st,'01 • Distribute crushed stone',[
        (1,(-1.70,-3.91,-.15),(-2.56,-.71,-.63),33),
        (17,(-.60,-3.54,.19),(-.12,-.73,-1.02),32),
        (34,(1.65,-4.88,.38),(2.14,-.81,-1.52),29)],5.)
    cut(st,'02 • Seat the hoops',[
        (35,(-2.98,-7.21,5.56),(-.13,.17,-.74),25),
        (57,(-1.92,-6.24,4.31),(.16,.17,-.77),28),
        (83,(2.17,-3.31,2.54),(1.35,.91,-1.2),32)],5.6)
    cut(st,'03 • Tie the cage',[
        (84,(1.934,1.21,-.861),(1.758,1.736,-1.036),42),
        (99,(1.913,1.497,-.949),(1.757,1.711,-1.039),44),
        (113,(1.975,1.268,-.904),(1.749,1.700,-1.05),39)],9.)

# The last working bay is shown continuously from the first blast to cutoff.
# Times between 113 and 114 are a cut past the preceding floor and wall work.
FIRST=118
PASSES=6
SWEEP=13
X0,X1=.998,2.232
CONE=.255
VECTOR=Vector((.179,.617,-.163))


def contact(f):
    u=max(0.,min(PASSES-.00001,(f-FIRST)/SWEEP))
    i=int(u)
    t=u-i
    s=t-(.32/tau)*sin(t*tau)
    x=X0+(X1-X0)*(1-s if i%2 else s)
    floor=bed_z(CORE,x)
    # Ease into the next lift rather than teleporting between passes.
    turn=max(0.,(t-.866)/.134)
    turn=turn*turn*(3-2*turn) if i<PASSES-1 else 0.
    q=(i+.485+turn)/PASSES
    z=floor*(1-q)+.023*sin(1.45*f)+.012*sin(2.13*f)
    return Vector((x,1.742,z))


def spray_timing(X,Z):
    """Arrival of an overlapping fan of concrete, including the soft fringe.

    Evaluate the swept disk on a dense UV grid in eighth-frame increments.
    Curvature of the cove is sampled by contact() at each pass.
    """
    t=np.full_like(X,999.)
    # The surrounding wall was already shot during the construction jump cut.
    beyond=(X<X0-.052+.044*np.sin(12*Z))|(X>X1+.037+.027*np.cos(11*Z))
    t[beyond]=110.60+.35*(Z[beyond]+2.1)/2.1
    rough=.008*np.sin(X*51+Z*21)+.005*np.sin(119*Z-X*87)+.007*np.cos(X*29-Z*33)
    times=np.full((PASSES,*X.shape),999.)
    distances=times.copy()
    for f in np.arange(FIRST,FIRST+PASSES*SWEEP+.01,.125):
        target=contact(f)
        idx=np.where(abs(X[0]-target.x)<CONE+.047)[0]
        w=slice(idx[0],idx[-1]+1)
        r=np.hypot(X[:,w]-target.x,Z[:,w]-target.z)+rough[:,w]
        j=min(PASSES-1,int((f-FIRST)//SWEEP))
        times[j,:,w]=np.minimum(times[j,:,w],np.where(r<CONE,f+.08+.95*(r/CONE)**2,999.))
        distances[j,:,w]=np.minimum(distances[j,:,w],r)
    t=np.minimum(t,np.min(times,axis=0))
    t2=np.partition(times,1,axis=0)[1]
    d=np.take_along_axis(distances,np.argmin(times,axis=0)[None,:,:],axis=0)[0]
    share=np.clip((d-.134)/.121,0.,1.)
    share=np.where(beyond|(t2>250),0.,share*share*(3.-2.*share))
    if np.any(t>250.):
        raise ValueError(f'{np.sum(t>250.)} samples in the working bay outside the spray cone')
    return t,t2,share


def shell_cover(st):
    """Grow the shell in the surface normal from the compacted bed and form."""
    wet=age_material(st,'Shotcrete • wet to cured','A1A19F',.82,'gunite',.76,.49,.55,
                     wet='636973',wet_rough=.46,cure=(8,80),boost=[(196,0.),(218,1.)])
    # Shot along the length of the floor, then bottom-up along the returns.
    # The camera leaves the tie at 113 and cuts back at 114 after these passes.
    a,b=resample_pair(OUTER,CORE,.044)
    def grid(profile):
        return np.array([[(x,y,z) for x,z in profile] for y in np.linspace(FRONT-.007,1.825,65)])
    B,F=grid(a),grid(b)
    X,Y,Z=[F[:,:,i] for i in range(3)]
    dist=np.cumsum(np.r_[0,np.linalg.norm(np.diff(b,axis=0),axis=1)])
    center=dist[np.argmin(abs(X[0]-.35))]
    distance=np.abs(dist-center)
    row=np.floor(distance/.305)
    direction=np.where(row%2,(Y-FRONT)/3.43,(1.824-Y)/3.43)
    T=113.09+.019*(row+direction)
    slab(st,'Cover • floor and returns',B,F,T,wet,duration=.023,lumps=.039,
         shape=[(114,0.),(183,.9),(211,1.)])
    # The back working surface is precisely the nominal wet face after trimming.
    X,Q=np.meshgrid(np.linspace(-3.043,3.043,523), np.linspace(0.,1.,205))
    profile=np.interp(X,[p[0] for p in CORE[1:-1]],[p[1] for p in CORE[1:-1]])
    Z=profile*(1-Q)
    B=np.stack([X,np.full_like(X,1.826),Z],axis=-1)
    F=B.copy()
    F[:,:,1]=1.642
    T,t2,share=spray_timing(X,Z)
    # Previously placed concrete has already set in the neighbouring bays.
    patch=slab(st,'Cover • nozzle passes',B,F,T,wet,duration=2.34,lumps=.044,lump_scale=18.,
               shape=[(195,0.),(201,.825),(217,1.)])
    for name,arr in [('overlap_time',t2),('overlap_share',share)]:
        attr=patch.data.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',np.tile(arr.ravel(),2).astype(np.float32))
    patch['cone_radius_m']=CONE
    patch['pass_count']=PASSES
    patch['contact_frame_range']=[FIRST,FIRST+SWEEP*PASSES-1]
    return patch


def spray(st):
    st.group('06  SPRAY / GUNITE')
    shell_cover(st)
    nozzle=make_nozzle(st.collection)
    hose=st.mat('Nozzle • hose','243441',.54)
    blue=st.mat('Nozzle • braided','1362A7',.34,coat=.24)
    for h,r,m in [(0,.041,hose),(.055,.008,blue)]:
        st.tube('Supply', [(-.483-.104*i,.00074*i*i,h-.001*i*i) for i in range(23)],r,m,parent=nozzle)
    stop=FIRST+PASSES*SWEEP
    nozzle.rotation_euler=VECTOR.to_track_quat('X','Z').to_euler()
    positions=[(113,contact(FIRST)-VECTOR+Vector((-.38,-.4,.15)))]
    positions.extend((k/4,contact(k/4)-VECTOR) for k in range(4*FIRST,4*stop+1))
    positions += [(202,contact(stop)-VECTOR+Vector((-.36,-.38,.32))),
                  (209,contact(stop)-VECTOR+Vector((-1.31,-1.12,.75)))]
    place(nozzle,positions)
    linear(nozzle)
    visible(nozzle,114,208,True)
    nozzle['surface_distance']=VECTOR.length
    # Release points track the moving mouth. Each gravel grain reaches the
    # corresponding wall position on a short arc. Rebound travels back to air.
    rng=Random(518)
    plumes=[Flight(),Flight(),Flight()]
    for j in range(40500):
        f=rng.uniform(FIRST-.93,stop-.81)
        hit=f+rng.uniform(.76,1.03)
        origin=contact(f)-VECTOR
        a=rng.uniform(0,tau)
        r=rng.uniform(.002,.016)
        origin+=Vector((r*cos(a),0,r*sin(a)))
        width=CONE*rng.random()**1.27
        pt=contact(hit)+Vector((width*cos(a),rng.uniform(-.041,.02),width*sin(a)))
        rad=rng.uniform(.0038,.0143)
        if j%3==0:
            rad*=.53
        patch=plumes[0 if j%5<3 else 1]
        patch.add(origin,pt,f,hit,(rad,rad*1.62,rad*.82),arch=.016,rotation=(0,.42,a*.045))
        if j%13==0:
            bounce=pt.copy()
            bounce.y=1.618-rng.uniform(.01,.08)
            dx=rng.uniform(-.27,.27)
            radius=rad*.53
            plumes[2].add(bounce,bounce+Vector((dx,rng.uniform(-.29,-.065),rng.uniform(-.32,-.10))),
                          hit,hit+rng.uniform(3.1,6.4),(radius,radius,radius*1.1),arch=rng.uniform(.012,.127))
    for cloud,c in zip(plumes,('818486','ACACA1','939694')):
        cloud.build(st,'Projected mix',st.mat('Mortar • '+c,c,.62))
    # The cut face carries a brief warm highlight once the cover has cured.
    m=st.mat('Embedded steel • trace','5F6970',.29,.81,emission='FFAA2D',power=.2)
    param(tree_of(m)[1].inputs['Emission Strength'],[(1,0.),(203,0.),(212,2.65),(229,1.08),(240,0.)])
    for i in range(21):
        x=(i-10)*.293
        z=floor_z(x)-.118 if abs(x)<2.9 else bed_z(offset(.118),x)
        cap=st.cyl('Section • steel face',(x,FRONT-.021,z),(x,FRONT-.018,z),.014,m,24,.0006)
        visible(cap,198)
    trace=st.tube('Section • spine',[(x,FRONT-.017,min(z,-.061)) for x,z in offset(.15)],.009,m)
    visible(trace,198)
    # One easy rise keeps the barrel and the impact zone in the same frame.
    # Only a fraction of each lateral pass is tracked to avoid a whip pan.
    def follow(first,last,offset,lens,amount):
        keys=[]
        for f in sorted(set([first,last,*range(first,last,3)])):
            u=min(1.,max(0.,(f-FIRST)/(SWEEP*PASSES)))
            x=1.328+amount*(contact(f).x-1.615)
            z=-1.753+1.679*u+.065
            if f>191:
                z-=.24*(f-191)/10.
            pos=(offset[0]+x*.243,offset[1],z+offset[2])
            keys.append((f,pos,(x,1.43,z),lens))
        return keys
    cut(st,'04 • Spray from the toe',follow(114,143,(2.39,-.225,.53),28,.55),6.5)
    cut(st,'05 • Encase the steel',follow(144,175,(2.37,.28,.23),28,.70),6.)
    cut(st,'05b • Close the last lift',follow(176,200,(1.75,-1.25,.61),32,.21),6.1)
    cut(st,'06 • Reinforced section',[
        (201,(1.606,-3.678,-1.365),(1.83,-1.557,-2.11),41),
        (218,(2.36,-3.397,-1.776),(2.129,-1.585,-2.17),43),
        (239,(3.559,-4.13,-1.47),(2.564,-1.574,-1.907),36),
        (255,(4.24,-5.11,-.41),(2.627,-1.50,-1.41),33)],6.6)
