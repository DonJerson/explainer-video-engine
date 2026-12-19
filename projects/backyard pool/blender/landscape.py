"""Full-frame yard, daylight, storm and evening lighting for Concrete Boat."""
from math import cos, sin, tau, exp
from random import Random

import bmesh
import bpy
from mathutils import Vector

from engine.studio import Batch, MAPS, LIBRARY, blend, node, link, ramp, rgb


def light_set(st):
    sc = st.scene
    st.group('01  SKY & LIGHT')
    world = bpy.data.worlds.new("Pool light")
    sc.world = world
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    out = node(t, 'ShaderNodeOutputWorld', 730, 100)
    bg = node(t, 'ShaderNodeBackground', 50, -100)
    env = node(t, 'ShaderNodeTexEnvironment', -505, -220)
    env.image = bpy.data.images.load(str(MAPS / LIBRARY['sky']['files']['environment']['file']), check_existing=True)
    if st.night:
        sky = ('526494','203F70','0E1B38','091734')
        sun, angle, color, pos = .29, 6., '99BAF9', (3, 2, 6)
        tint, strength = '4565A4', .13
    elif st.gold:
        sky = ('FFE0B6','F7B59C','C186AC','646AA4')
        sun, angle, color, pos = 4., 3., 'FFA35B', (-8, 1, 3.4)
        tint, strength = 'FADAE6', .49
    elif st.storm:
        sky = ('98A9B9','637A95','425368','313F57')
        sun, angle, color, pos = 1.05, 38, 'D8E9FF', (-3, -3, 5)
        tint, strength = 'BDD4F2', .34
    else:
        sky = ('9DC8DE','459CDD','167CC8','1066B4')
        sun, angle, color, pos = 4.2, 2.5, 'FFEACC', (-5, -2, 6)
        tint, strength = 'C7DDFF', .39
        if st.soft:
            sun, angle, strength = 2.8, 19, .81
            sky = ('D5EAEA','89CFEC','469EDD','387FCC')
        if st.film:
            sky = ('FFD4A3','86B2CE','4582A1','215995')
            sun, angle, color, pos = 5.4, 1.4, 'FFCC8D', (-7, 2.5, 4.8)
            tint, strength = 'D8E9FF', .43
    cooler = blend(t, env.outputs[0], tint, 1., -165, -74, 'MULTIPLY')
    link(t, cooler, bg, 'Color')
    bg.inputs['Strength'].default_value = strength
    tex = node(t, 'ShaderNodeTexCoord', -910, 300)
    sep = node(t, 'ShaderNodeSeparateXYZ', -660, 280)
    link(t, tex.outputs['Generated'], sep)
    # Explicit skydome for a stylized silhouette. HDRI lights and reflects the set.
    col = ramp(t, sep.outputs['Z'], list(zip([0.,.137,.49,.94],sky)), -425,300)
    dome = node(t, 'ShaderNodeBackground', 15, 230)
    link(t, col, dome)
    dome.inputs['Strength'].default_value = 1.1 if not st.night else .73
    path = node(t, 'ShaderNodeLightPath', 80, 555)
    mx = node(t, 'ShaderNodeMixShader', 460, 100)
    link(t, path.outputs['Is Camera Ray'], mx)
    link(t, bg.outputs[0], mx, 1)
    link(t, dome.outputs[0], mx, 2)
    link(t, mx.outputs[0], out)
    if st.night:
        st.light('Warm porch spill','AREA','FFD098',22.,(-.58,-.86,1.55),(.15,.14,0),1.15)
        st.light('Pool edge bounce','AREA','81DAFF',11.,(1.32,.35,.54),(.14,.11,-.1),.87)
    st.light('Sun', 'SUN', color, sun, pos, (0,0,0), width=angle)
    st.light('Cut surface • softbox','AREA', 'A9DEFF' if st.night else 'F7F2E9',
             32 if st.night else (110 if st.storm else 93),(.5,-6,1.65),(0,0,-1.6),5.8)


def icosphere(cuts):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=cuts, radius=1.)
    bm.verts.index_update()
    v = [p.co.copy() for p in bm.verts]
    f = [tuple(q.index for q in face.verts) for face in bm.faces]
    bm.free()
    return v,f


def hills(st):
    rng = Random(310)
    for num, (y, h, col) in enumerate([(82,11,'98B1BF'),(51,5,'77AA8C'),(31,2.2,'65994D')]):
        if st.night:
            col = ('243756','21334C','223948')[num]
        elif st.gold:
            col = ('C08071','967777','737458')[num]
        mat = st.mat('Haze %d'%num,col, .91, power=(.13 if st.night else .28))
        verts, faces = [], []
        count = 140
        for s in range(7):
            for i in range(count):
                x = (i-count/2)*1.8
                z = h*(1+.27*sin(.125*x+2*num)+.091*cos(.29*x+.3*s)+.038*cos(.68*x)+rng.uniform(-.017,.018))
                verts.append((x, y+(s-3)*y*.088, z - ((s-3)**2)*h*.204-.75))
                if i and s:
                    n = len(verts)-1
                    faces.append((n-count-1,n-count,n,n-1))
        ob = st.mesh('Ridge %02d'%num, verts, faces, mat, smooth=True)
        ob.visible_shadow = False

    # Small lobes overlap on a flat cloud base, as in a physical sky model.
    cloud = st.mat('Cloud chalk', '374761' if st.storm else ('EECAB9' if st.gold else 'FAFBFF'),
                   .96, emission='BFD8FA' if not st.gold else 'FFB184', power=.46 if not st.storm else .04)
    if st.night:
        return
    v, f = icosphere(3)
    batch = Batch()
    for i in range(25):
        x = rng.uniform(-64,64)
        y = rng.uniform(25,54)
        z = rng.uniform(7.5,23.)
        size = rng.uniform(.55,1.24)
        for dx,dz,w in [(-3,.09,1.09),(-1.45,.5,1.62),(.4,.87,2.2),(2.4,.32,1.5),(3.94,.1,.83),(.55,.2,1.28)]:
            sy = y+rng.uniform(-.7,.7)
            batch.add([(x+size*(dx+p.x*w*1.38),sy+size*p.y*w,z+size*(dz+max(-.74-dz,p.z*w*.86))) for p in v],f)
    ob = batch.build(st,'Sculpted cumulus',[cloud],smooth=True)
    ob.visible_shadow = False


def make_fir(st, rng, variant):
    """An irregular outline from tiered whorls and drooping branch tips."""
    greens = [st.mat('Needles '+t,t,.77) for t in ('184B37','237341','468C45','215E49','589748','183F32')]
    mats = [*greens, st.mat('Spruce bark','684638',.82)]
    a = Batch()
    n=8
    a.add([(.014*cos(tau*i/n)*k,.014*sin(tau*i/n)*k,h) for k,h in [(1.,0.),(.28,.91)] for i in range(n)],
          [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],len(greens))
    tiers = 12 if not st.soft else 7
    spread = rng.uniform(.114,.19)
    for j in range(tiers):
        frac = j/tiers
        z = .155+.8*frac
        reach = spread*(1.-frac)**.67
        sides = 10 if not st.soft else 8
        start = rng.uniform(0, tau)
        for k in range(sides):
            ang = start + tau*k/sides
            r = reach*rng.uniform(.65,1.26)
            v = Vector((cos(ang),sin(ang),0))
            u = Vector((-v.y,v.x,0))
            center = Vector((0,0,z+rng.uniform(-.025,.025)))
            tip = center+v*r-Vector((0,0,rng.uniform(.014,.079)))
            mid = (center+tip)*.5 + Vector((0,0,.009))
            top = center+Vector((0,0,.108-.035*frac))
            span = u*(r*.37+.004)
            verts = [center, mid-span, tip, mid+span, top, mid+Vector((0,0,.031))]
            faces = [(1,2,5),(5,2,3),(1,5,4),(4,5,3),(1,4,0),(0,4,3),(0,2,1),(0,3,2)]
            a.add(verts,faces, (variant + rng.choice((0,0,0,0,1,2)))%len(greens))
    return a.build(st,'Pine %d'%variant,mats)


def garden(st):
    st.group("02  BACKYARD")
    rng = Random(882)
    grass = st.mat('Cut grass','60AD2F', .87, texture='grass', size=1.76, amount=.22, normal=.24)
    # Ground goes all the way to the horizon. The pool cuts right through the front.
    st.box("Lawn • back",(0,21.11,-.096),(92,38.44,.174),grass,.013)
    for sign in (-1,1):
        st.box('Lawn • side',(sign*24.65,.19,-.096),(42.65,3.58,.174),grass,.015)
    wood = [st.mat('Cedar '+c, c, .72,texture='fence', size=2.15, amount=.14) for c in ['A8825C','996E51','9E7451','A87956']]
    for j in range(9):
        x = -8.4 + 2.1*j
        st.box('Post',(x,5.26,.53),(.126,.145,1.06),wood[1],.009)
        st.box('Cap',(x,5.26,1.074),(.157,.166,.04),wood[2],.01)
        if j<8:
            for z in (.37,.835):
                st.box('Rail',(x+1.05,5.305,z),(2.1,.07,.118),wood[2],.007)
            for b in range(11):
                h = rng.uniform(.884,.91)
                st.box('Paling',(x+.153+.179*b,5.249,h/2),(.155,.047,h),rng.choice(wood),.008)
    # Reuse four sculpted trees. Put taller silhouettes to the sides of the action.
    st.group("03  TREELINE")
    refs = [make_fir(st,rng,i) for i in (0,1,3,5)]
    for i in range(182):
        x = rng.uniform(-33.,33.)
        y = rng.uniform(8.,27.)
        if i<9:
            x,y = (-1 if i%2 else 1)*rng.uniform(4.7,10.5),rng.uniform(5.75,10.3)
        n = i if i<4 else rng.randrange(len(refs))
        tree = refs[n] if i<4 else st.add('Spruce',refs[n].data)
        h = (rng.uniform(3.2,6.9) if y<12 else rng.uniform(2.4,6.45))
        h *= 1.-.34*exp(-(x/4.1)**2)
        tree.location=(x,y,-.08)
        tree.scale = (h,h,h)
        tree.rotation_euler.z = rng.uniform(0,tau)
    leafy = [st.mat('Shrub '+t,t,.84) for t in ['4E8E39','73AF40','377342','97B330','629B43']]
    rounded = Batch()
    v, f = icosphere(2)
    for j in range(107):
        x = rng.uniform(-12,12)
        y = rng.uniform(5.75,9.)
        r = rng.uniform(.23,1.02)
        if j<23:
            y = rng.uniform(3.98,5.02)
            r = rng.uniform(.11,.45)
        for _ in range(7):
            px,py,pz=x+r*rng.uniform(-.78,.78), y+r*rng.uniform(-.54,.54), r*rng.uniform(.32,1.28)
            rr = r*rng.uniform(.37,.63)
            rounded.add([(px+p.x*rr,py+p.y*rr,pz+p.z*rr) for p in v], f, rng.randrange(5))
    rounded.build(st,'Woodland edge',leafy,smooth=st.soft)
    blade_mats = [st.mat('Blade '+c,c,.9) for c in ('89BA32','A0C441','50862C','498345','BAAF55')]
    tuft=Batch()
    for i in range(1900):
        x,y = rng.uniform(-11,11),rng.uniform(-1.56,7.9)
        if abs(x)<4.16 and y<3.13 or 3.18<x<5.6 and -.26<y<2.55:
            continue
        h = rng.uniform(.026,.165)
        for k in range(4):
            theta=rng.random()*tau
            w = rng.uniform(.005,.018)
            dx,dy = sin(theta),cos(theta)
            px,py = x+dx*.03,y+dy*.03
            tuft.add([(px+w*dy,py-w*dx,-.014),(px-w*dy,py+w*dx,-.014),
                      (px+h*.42*dx,py+h*.42*dy,h*rng.uniform(.64,1.25))],[(0,1,2)],rng.randrange(5))
    tuft.build(st,'Fine grass',blade_mats)
    hills(st)
    if st.night:
        cable = st.mat('Light cable','162334',.56)
        lamp = st.mat('Bulbs','FFDB93',.26,emission='FFAD4F',power=12.)
        pts=[]
        for i in range(73):
            x = (i-36)*.21
            y,z = 4.95, 1.45+.17*cos(tau*x/4.2)
            pts.append((x,y,z))
            if i%3==0:
                st.oval('Porch lamp',(x,y,z-.068),(.048,.048,.066),lamp,2)
            if i%9==0:
                st.light('Porch light','POINT','FF9049',7.5,(x,y-.2,z-.14),width=.15)
        st.tube('Festoon cable',pts,.006,cable)
        for i in range(-1,2):
            st.cyl('Lamp post',(i*4.2,4.95,0),(i*4.2,4.95,1.68),.036,wood[0],12)
