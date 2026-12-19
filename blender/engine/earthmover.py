"""Jointed excavator with a grading bucket. Y is the bucket hinge axis."""
from math import atan2, cos, sin, pi, radians, sqrt, tau
from random import Random

from mathutils import Vector

from engine.studio import Studio

BOOM=4.38
STICK=3.76
PIN=Vector((4.681,.104,1.109))


def excavator(st):
    st.group('04B  EXCAVATOR')
    plant=st.empty('Excavator')
    plant['control']='Turntable slews around Z. The two links and bucket articulate about Y.'
    turn=st.empty('Slew ring',PIN,plant)
    bucket=st.empty('Bucket hinge',parent=turn)
    boom=st.empty('Boom bearing',parent=turn)
    stick=st.empty('Stick bearing',parent=turn)
    ochre=st.mat('Industrial yellow','F7AC15',.34,.24,coat=.15)
    enamel=st.mat('Bucket shadow','AE6818',.46,.39)
    iron=st.mat('Manganese steel','45505B',.45,.76)
    edge=st.mat('Hardened teeth','A0ABB2',.31,.81)
    black=st.mat('Cab • trim','1D2930',.49,.18)
    hoses=st.mat('Hydraulics','151E27',.57)
    chrome=st.mat('Cylinder rod','C6D5DD',.18,.86)
    glass=st.mat('Cab • smoked glass','246282',.15,.42,coat=.52)
    light=st.mat('Work lights','FFF0CC',.18,emission='FFEABE',power=2.35)
    def pivot(parent,x,z,r,width):
        for sign in (-1,1):
            for i,(a,b,rad,mat) in enumerate([(-.02,.03,r,iron),(.027,.042,r*.73,edge),(.04,.055,r*.41,black)]):
                st.cyl('Pivot',(x,sign*(width+a),z),(x,sign*(width+b),z),rad,mat,
                       32 if i<2 else 6,.006,parent=parent)

    # Inside, wear liner, thick rolled back, two side cheeks and seven replaceable teeth.
    outer=[(.185,.104),(-.182,.072),(-.376,-.041),(-.513,-.276),(-.502,-.525),
           (-.37,-.723),(-.125,-.832),(.544,-.846)]
    inner=[(.187,.015),(-.143,-.012),(-.314,-.117),(-.422,-.304),(-.423,-.48),
           (-.31,-.646),(-.085,-.747),(.519,-.755)]
    st.prism('Bucket • wear liner',outer+inner[::-1],-1.504,1.504,iron,.013,bucket)
    for sign in [-1,1]:
        st.prism('Bucket • steel cheek',outer+[(.49,-.694),(.303,-.341)],
                 sign*1.47,sign*1.526,ochre,.021,bucket)
        st.prism('Bucket • side reinforcement',[(-.34,-.297),(-.335,-.461),(-.23,-.599),
                 (-.055,-.655),(.321,-.67),(.183,-.292),(.048,-.152),(-.189,-.141)],
                 sign*1.523,sign*1.539,enamel,.01,bucket)
        st.prism('Bucket • cutting edge',[(-.426,-.66),(-.354,-.742),(-.123,-.855),
                 (.554,-.863),(.511,-.752),(-.079,-.745),(-.291,-.655)],sign*1.516,
                 sign*1.557,iron,.009,bucket)
        for x,z in [(-.231,-.299),(.049,-.315),(.177,-.539),(-.194,-.54)]:
            st.cyl('Cheek bolt',(x,sign*1.531,z),(x,sign*1.56,z),.029,edge,6,.004,parent=bucket)
        st.box('Lifting lug',(-.055,.165*sign,.024),(.393,.078,.285),ochre,.038,bucket)
    st.box('Blade bar',(.41,0,-.808),(.271,3.121,.109),edge,.01,bucket)
    for j in range(9):
        y=.351*(j-4)
        st.prism('Bucket • tooth',[(.39,-.773),(.39,-.873),(.733,-.891),(.774,-.868),(.555,-.737)],
                 y-.113,y+.113,iron,.015,bucket)
        st.prism('Bucket • tooth tip',[(.642,-.887),(.831,-.882),(.815,-.852),(.642,-.789)],
                 y-.093,y+.093,edge,.006,bucket)
    pivot(bucket,0,0,.13,.211)
    for j in range(5):
        y=(j-2)*.56
        st.prism('Wear rib',[(-.516,-.314),(-.53,-.389),(-.504,-.58),(-.36,-.764),
                              (-.188,-.849),(.29,-.872),(.33,-.833),(-.209,-.794),(-.438,-.542)],
                 y-.036,y+.036,iron,.01,bucket)
    # Articulated links with inlaid boom line, hydraulic hoses, block joints and rams.
    for arm,L,w,arch in [(boom,BOOM,.178,-.43),(stick,STICK,.123,.035)]:
        outline=[(-.187,0),(-.132,.15),(L*.39,arch+.24),(L-.09,.151),(L+.106,.105),
                 (L+.143,-.045),(L+.037,-.151),(L*.38,arch-.253),(-.063,-.161)]
        st.prism('Box section',outline,-w,w,ochre,.039,arm)
        for sign in [-1,1]:
            st.prism('Flitch plate',[(.256,.016),(.286,-.093),(L*.39,arch-.178),
                     (L-.263,-.08),(L-.384,.024),(L*.392,arch+.105)],sign*w,sign*(w+.016),enamel,.006,arm)
            for i in range(2):
                st.tube('Hydraulic line',[(.043,sign*(w+.041),-.058-i*.043),
                        (L*.38,sign*(w+.041),arch-.133-i*.041),(L-.17,sign*(w+.041),-.047-i*.043)],
                        .013,hoses,parent=arm)
        pivot(arm,.0,.0,.144,w)
        pivot(arm,L,0,.141,w)
        st.cyl('Piston jacket',(.241,0,.21),(L*.633,0,.226),.077,black,32,.01,parent=arm)
        st.cyl('Chrome ram',(L*.619,0,.226),(L-.101,0,.123),.045,chrome,32,.004,parent=arm)
        for a in [.27,L*.60]:
            st.cyl('Ram collar',(a,0,.223),(a+.097,0,.223),.09,ochre,32,.006,parent=arm)
    # Track base and upper cab. The undercarriage stays on the lawn.
    for side in [-1,1]:
        y=PIN.y+side*.84
        for j in range(5):
            x=PIN.x+.33+(j-2)*.57
            st.cyl('Drive sprocket',(x,y-.208,.312),(x,y+.208,.312),.307,black,40,.018,parent=plant)
            for r,depth,mat in [(.246,.22,iron),(.143,.233,enamel),(.068,.251,edge)]:
                st.cyl('Wheel hub',(x,y,.312),(x,y+side*depth,.312),r,mat,32,.008,parent=plant)
        for j in range(16):
            for z in [.029,.603]:
                st.box('Track link',(PIN.x+.33+(j-7.5)*.168,y,z),(.156,.50,.063),black,.012,plant)
    st.box('Counterweight',(.55,0,-.22),(2.36,2.02,.472),ochre,.106,turn)
    st.box('Engine housing',(1.13,.13,.258),(1.17,1.77,.61),ochre,.1,turn)
    for i in range(9):
        st.box('Vent',(.82+.079*i,-.763,.232),(.041,.021,.294),black,.008,turn)
    st.box('Cab frame',(-.18,-.574,.636),(1.14,.895,1.46),black,.06,turn)
    st.box('Glazing',(-.223,-.586,.741),(1.104,.911,1.071),glass,.048,turn)
    st.box('Cab roof',(-.211,-.576,1.367),(1.24,.986,.103),ochre,.042,turn)
    for x in [-.695,-.037,.242]:
        st.box('Cab post',(x,-1.051,.754),(.059,.041,1.121),black,.008,turn)
    for y in [-.267,-.877]:
        st.box('Work lamp',(-.823,y,1.312),(.092,.189,.098),light,.021,turn)
    return plant,turn,boom,stick,bucket


def pose(parts,frame,xyz,bucket_angle):
    """Solve the elbow on the upper branch of a planar two-link mechanism."""
    _,upper,boom,stick,bucket=parts
    target=Vector(xyz)-PIN
    yaw=atan2(-target.y,-target.x)
    x=-sqrt(target.x*target.x+target.y*target.y)
    z=target.z
    d=target.length
    if not abs(BOOM-STICK)<d<BOOM+STICK:
        raise ValueError(f'Bucket outside reach at f{frame}: {d:.3f} m')
    k=(d*d+BOOM**2-STICK**2)/(2*d)
    h=sqrt(max(0,BOOM**2-k*k))
    ex=(x*k+z*h)/d
    ez=(z*k-x*h)/d
    upper.rotation_euler.z=yaw
    boom.rotation_euler.y=-atan2(ez,ex)
    stick.location=(ex,0,ez)
    stick.rotation_euler.y=-atan2(z-ez,x-ex)
    bucket.location=(x,0,z)
    bucket.rotation_euler.y=radians(bucket_angle)
    for ob in [upper,boom,stick,bucket]:
        ob.keyframe_insert('rotation_euler',frame=frame)
        if ob in [stick,bucket]:
            ob.keyframe_insert('location',frame=frame)

