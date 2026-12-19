"""Bare gunite, a magnified pore network and the falling waterline."""
from math import sin,cos,pi
from random import Random

from mathutils import Vector

from basin import offset,substrate
from duck import make_duck
from engine.animation import cut, linear, visible
from stage import structural, yard
from engine.studio import blend,grow,link,nm,node,orient,param,place,tree_of
from water import FRONT, SURFACE,wake
from _earth import fill
from _walls_kit import smooth

# Front plane of the cut face. The paths are deliberately magnified to read
# on a phone. The real continuity cue is the same level on all three cameras.
SKIN=FRONT-.007
BASE=2.205


def level(f):
    return SURFACE-.031*smooth((f-31)/68)-1.89*smooth((f-111)/69)


def damp(st,cement):
    t,p=tree_of(cement)
    coords=node(t,'ShaderNodeNewGeometry',-1820,-813).outputs['Position']
    split=node(t,'ShaderNodeSeparateXYZ',-1521,-814)
    link(t,coords,split)
    noise=node(t,'ShaderNodeTexNoise',-1540,-1125)
    link(t,coords,noise,'Vector')
    noise.inputs['Scale'].default_value=92.
    noise.inputs['Detail'].default_value=3.2
    bumps=nm(t,'MULTIPLY',noise.outputs[0],.021,-1310,-1070)
    rim=nm(t,'ADD',split.outputs['Z'],bumps,-1110,-911)
    low=nm(t,'LESS_THAN',rim,SURFACE+.011,-886,-919)
    time=node(t,'ShaderNodeValue',-1511,-1386)
    time.label='Water absorbed through the section'
    param(time.outputs[0],[(31,3.031),(54,3.084),(82,3.184),(102,3.277)])
    line=nm(t,'ADD',split.outputs['X'],bumps,-1189,-1173)
    diff=nm(t,'SUBTRACT',time.outputs[0],line,-938,-1142)
    sm=nm(t,'MULTIPLY',diff,13.,-752,-1137)
    sm.node.use_clamp=True
    band=nm(t,'MULTIPLY',sm,low,-631,-898)
    mask=nm(t,'MULTIPLY',band,.71,-439,-895)
    src=p.inputs['Base Color'].links[0].from_socket
    link(t,blend(t,src,'768795',mask,-291,431,'MULTIPLY'),p,'Base Color')
    link(t,nm(t,'SUBTRACT',.80,nm(t,'MULTIPLY',band,.48,-417,-526),-204,-421),p,'Roughness')


def bead(st,where,start,r,mat):
    """Neck a hanging drop, detach, accelerate and break on the stones below."""
    center=Vector(where)
    liquid=st.oval('Leak • pendant drop',center,(r*.87,r,r*1.34),mat,3)
    for v in liquid.data.vertices:
        v.co.x*=1.-.44*v.co.z
        v.co.y*=1.-.44*v.co.z
        if v.co.z>.0:
            v.co.z*=1.27
    p=center+Vector((.018,-.008,-r*1.32))
    place(liquid,[(start,center),(start+8,p),(start+9,p+Vector((.001,0,-.005))),
                  *[(start+9+i,p+Vector((.0021*i,-.001*i,-.0054*i*i))) for i in [2,4,6,8,10,12]]])
    grow(liquid,[(start,.01),(start+7,1.),(start+10,.96),(start+18,.73),(start+21,.009)])
    visible(liquid,start,start+21)
    liquid.visible_shadow=False
    neck=st.oval('Leak • neck',center,(r*1.13,r*.62,r*.7),mat,2)
    grow(neck,[(start-1,.01),(start+4,1.),(start+7,.89),(start+11,.001)])
    visible(neck,start,start+11)


def wet_path(st,points,radius,birth,span,ink,water):
    # Adjacent cavities connect in sequence. A narrow meniscus traces the
    # natural path while isolated air pockets in the aggregate stay dark.
    pts=[Vector((x,SKIN,z)) for x,z in points]
    tube=st.tube('Pore • route',pts,radius,ink,resolution=2)
    wet=st.tube('Wick • connected voids',[p+Vector((0,-.004,0)) for p in pts],radius*.875,water)
    wet.cycles.use_motion_blur=False
    # Alternate narrow throats and rounded voids.
    for curve in (tube,wet):
        for j,knot in enumerate(curve.data.splines[0].points):
            knot.radius=1.13 if j%2 else .74
    wet.data.bevel_factor_mapping_end='SPLINE'
    for f,edge in [(birth,0.),(birth+span*.34,.345),(birth+span*.6,.42),(birth+span,1.)]:
        wet.data.bevel_factor_end=edge
        wet.data.keyframe_insert('bevel_factor_end',frame=f)
    visible(wet,birth)
    for i,p in enumerate(pts[1:-1],1):
        if i%2:
            r=radius*(1.57+1.27*abs(cos(p.z*i*144.)))
            st.oval('Pore • cavity',p,(r*1.04,r*.38,r),ink,2)
            bloom=st.oval('Wick • meniscus',p+Vector((0,-.0042,0)),(r*.92,r*.4,r*.91),water,2)
            contact=birth+span*i/(len(pts)-1)
            grow(bloom,[(contact-1.,.02),(contact+3.,1.)])
            visible(bloom,contact-1)


def network(st):
    st.group('08  CAPILLARIES  /  MAGNIFIED')
    ink=st.mat('Open pores','464541',.84)
    fine=[st.mat('Aggregate '+tone,tone,.76) for tone in ['60615E','8A8680','B5B3AC','7D7977']]
    water=st.mat('Pore water','31D8FC',.119,emission='00ADF2',power=.81,coat=.61)
    bead_mat=st.mat('Seepage','10B8EA',.08,emission='10AEED',power=.56,coat=.83)
    t,p=tree_of(bead_mat)
    p.inputs['Transmission Weight'].default_value=.23
    p.inputs['IOR'].default_value=1.333
    rng=Random(9497)
    for i in range(242):
        x,z=rng.uniform(3.05,3.217),rng.uniform(-1.489,-.44)
        if abs(x-3.129)<.013:
            continue
        r=rng.uniform(.0019,.0061)
        stone=st.oval('Aggregate • grain',(x,SKIN+.0049,z),(r,r*.49,r*1.4),rng.choice(fine),2)
        stone.rotation_euler.y=rng.uniform(-pi,pi)
    for j in range(9):
        z=-.50-j*.114
        birth=34.+((j-4)%3)*7.+abs(j-4)*2.3
        span=27.+2.*(j%4)
        route=[(3.037,z)]
        for i in range(1,10):
            x=3.036+i*.0195+rng.uniform(-.004,.004)
            z+=rng.uniform(-.029,.025)
            if i in (4,5):
                for h in range(6):
                    if abs(z+.25+.299*h)<.034:
                        z=-.25-.299*h+(.047 if z>-.25-.299*h else -.047)
            route.append((x,z))
        route.append((3.231,z-.009))
        r=.0049 if j in (2,4,5) else .0036
        wet_path(st,route,r,birth,span,ink,water)
        for idx,sign in [(2,1),(6,-1)]:
            x,z0=route[idx]
            twig=[(x,z0)]
            for k in range(4):
                x+=rng.uniform(-.006,.019)
                z0+=sign*rng.uniform(.003,.021)
                twig.append((x,z0))
            wet_path(st,twig,r*.56,birth+span*(idx/10)+3,12,ink,water)
        out=(3.231,FRONT-.053,z-.009)
        lip=st.tube('Wick • edge',[(3.209,SKIN-.005,z), (3.224,SKIN-.019,z-.003),out],r*.91,water)
        visible(lip,birth+span)
        for i in range(5):
            start=birth+span+i*19.+rng.uniform(-1.,2.)
            if level(start)>z-.2:
                bead(st,out,start,.0137+rng.uniform(0.,.0059),bead_mat)


def build(st,shot):
    yard(st)
    substrate(st)
    cement=structural(st)
    damp(st,cement)
    fill(st,offset(.042),[*range(1,112,5),*range(112,190,2),189],level,y1=1.621)
    network(st)
    st.group('09  WATERLINE')
    # First fill mark on the bare concrete. Its height never follows the duck.
    white=st.mat('Fill mark','F9FDFF',.44)
    st.box('First fill • back',(0,1.638,SURFACE),(6.076,.008,.025),white,.002)
    for s in (-1,1):
        st.box('First fill • side',(s*3.037,.014,SURFACE),(.009,3.225,.025),white,.002)
    duck=make_duck(collection=st.collection)
    ripple=st.empty('Wake • level')
    wake(st,ripple)
    for f in [*range(1,190,3),189]:
        x=BASE+.136*sin(f*.024)+.12*smooth((f-121)/55)
        z=level(f)
        y=-.69-.34*smooth((f-115)/64)
        for root,depth in [(duck,z+.006*sin(f*.16)),(ripple,z)]:
            root.location=(x,y,depth)
            root.keyframe_insert('location',frame=f)
    orient(duck,[(1,(-3.,-4.,12)),(28,(-3,2,28)),(67,(1,1,39)),(114,(-1,3,14)),
                 (132,(4,7,9)),(141,(11,-9,-6)),(146,(-16,12,-14)),(155,(8,-5,-18)),
                 (170,(0,3,-6)),(185,(12,-6,-3))])
    st.group('01  SKY & LIGHT')
    soft=st.light('Leak • section bounce','AREA','D8EDFB',14.,(2.706,-2.584,-.279),(3.101,-1.622,-1.19),.826)
    visible(soft,31,116)
    st.light('Leak • pool bounce','AREA','E0F2FF',38.,(1.767,-2.638,-.296),(2.306,-.888,-1.58),1.86)
    cut(st,'01 • Load test',[
        (1,(-1.849,-10.792,3.643),(.021,-.083,-.508),27),
        (18,(.068,-9.624,2.163),(.687,-.196,-.512),26),
        (30,(1.529,-5.168,.526),(2.417,-.812,-.421),30)],4.9)
    cut(st,'02 • Into the pores',[
        (31,(3.091,-4.013,-.149),(3.067,-1.604,-.658),33),
        (46,(3.11,-2.913,-.759),(3.106,-1.601,-.92),41),
        (74,(3.068,-2.511,-.913),(3.142,-1.613,-.982),44),
        (93,(3.147,-2.427,-1.031),(3.172,-1.615,-1.036),46),
        (116,(3.231,-2.71,-1.384),(3.19,-1.616,-1.207),43)],6.5)
    cut(st,'03 • Follow the waterline',[
        (117,(3.225,-6.036,.611),(2.038,-.287,-.688),34),
        (131,(2.905,-5.94,.409),(2.044,-.594,-.813),34),
        (152,(2.211,-5.324,-.146),(2.046,-.624,-1.121),35),
        (170,(1.574,-3.647,-.86),(2.171,-.961,-1.708),38),
        (189,(1.921,-2.574,-1.521),(2.2,-.981,-1.9),41)],4.1)
