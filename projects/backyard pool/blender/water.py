"""A rippling surface over a separate optical section. No fluid bake required."""
from math import sin, cos, hypot, exp, tau

import bpy

from engine.studio import blend, link, nm, node, param, ramp, rgb, tree_of

SURFACE = -.125
FRONT = -1.6


def turbulence(t, coord, scale, x, y, end=1.65):
    n = node(t, 'ShaderNodeTexNoise', x, y, noise_dimensions='4D')
    link(t, coord, n, 'Vector')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 2.8
    n.inputs['Roughness'].default_value = .51
    param(n.inputs['W'], [(1,.22),(301,end)])
    return n


def sunlight(t, coord, scale=1.85):
    """Warp cellular distances to make narrow, moving refraction highlights."""
    wobble = turbulence(t,coord,2.68,-1840,-880,3.3)
    field = blend(t,coord,wobble.outputs['Color'],.475,-1570,-750,'ADD')
    cells = node(t,'ShaderNodeTexVoronoi',-1360,-795,feature='DISTANCE_TO_EDGE')
    link(t,field,cells,'Vector')
    cells.inputs['Scale'].default_value = scale
    return ramp(t,cells.outputs['Distance'],[(0.,'FCFFFF'),(.022,'A6F6FC'),(.075,'020810')],-1140,-789,'EASE')


def plaster(st):
    m = st.mat('Submerged quartz','60BED4',.39,texture='plaster',size=1.32,amount=.14,normal=.12)
    t,p = tree_of(m)
    gp = node(t, 'ShaderNodeNewGeometry', -2090, -420)
    pos = gp.outputs['Position']
    caustic = sunlight(t,pos,2.91)
    col = p.inputs['Base Color'].links[0].from_socket
    emission = blend(t,'12678A' if st.night else '006497','5CDFFF',caustic,-840,-570)
    link(t, blend(t,col,emission,.53 if not st.night else .88,-255,310),p,'Base Color')
    link(t, emission, p, 'Emission Color')
    if st.night:
        param(p.inputs['Emission Strength'],[(1,.024),(8,.024),(12,.93),(301,.93)])
    else:
        p.inputs['Emission Strength'].default_value = .29
    return m


def water_material(st, sheet=False):
    m = st.mat("Water • section" if sheet else "Water • reflection",
               '028EBD', .084 if not sheet else .37, coat=.11 if not sheet else 0.)
    t,p = tree_of(m)
    position = node(t, 'ShaderNodeNewGeometry', -1710,500).outputs['Position']
    n = turbulence(t,position,2.85,-1460,530,2.75)
    if not sheet:
        bump = node(t,'ShaderNodeBump',-450,-150)
        bump.inputs['Strength'].default_value = .24
        bump.inputs['Distance'].default_value = .049
        link(t,n.outputs[0],bump,'Height')
        link(t,bump.outputs[0],p,'Normal')
        p.inputs['IOR'].default_value = 1.333
        p.inputs['Transmission Weight'].default_value = .29
        p.inputs['Metallic'].default_value = .23
        main = ramp(t,n.outputs[0],[(.18,'00689B'),(.52,'008EC6'),(.87,'29D8E7')],-1150,580)
        link(t,main,p,'Base Color')
        link(t,main,p,'Emission Color')
        if st.night:
            param(p.inputs['Emission Strength'],[(1,.01),(8,.01),(12,.43),(301,.43)])
        else:
            p.inputs['Emission Strength'].default_value = .10
    else:
        split = node(t,'ShaderNodeSeparateXYZ',-1410,40)
        link(t,position,split)
        depth = nm(t,'MULTIPLY',split.outputs['Z'],-.47,-1150,40)
        glints = nm(t,'MULTIPLY',n.outputs[0],.055,-1140,260)
        d = nm(t,'ADD',depth,glints,-920,100)
        main = ramp(t,d,[(.075,'20E3F2'),(.24,'00A9E2'),(.78,'0059A3'),(1.,'042759')],-710,370)
        link(t,main,p,'Base Color')
        link(t,main,p,'Emission Color')
        p.inputs['Emission Strength'].default_value = .31 if not st.night else .15
        p.inputs['Specular IOR Level'].default_value = .09
    # Keep the skin reflective at grazing angles. The camera sees through the
    # cut face, which is an explanatory window, not a vertical mirror.
    out = t.nodes.get('Material Output')
    out.location = (750,240)
    tr = node(t,'ShaderNodeBsdfTransparent',55,595)
    tr.inputs[0].default_value = rgb('70D1F9' if sheet else '8DE1FE')
    shader = node(t,'ShaderNodeMixShader',480,340)
    if sheet:
        shader.inputs[0].default_value = .47 if not st.night else .22
    else:
        fresnel = node(t,'ShaderNodeFresnel',-486,905)
        fresnel.inputs[0].default_value = 1.333
        link(t,bump.outputs[0],fresnel,'Normal')
        frac = nm(t,'MULTIPLY',fresnel.outputs[0],.65,-194,810)
        link(t,nm(t,'ADD',frac,.67,30,850),shader)
    link(t,tr.outputs[0],shader,1)
    link(t,p.outputs[0],shader,2)
    link(t,shader.outputs[0],out,'Surface')
    return m


def build_water(st, bed, z=SURFACE, y0=FRONT, y1=1.59, duckpos=(.16,-.92)):
    st.group("06  WATER")
    water = st.empty("Fill height")
    top_mat = water_material(st)
    front_mat = water_material(st,sheet=True)
    nx,ny = 157,81
    def height(x,y,phase):
        r = hypot(x-duckpos[0],y-duckpos[1])
        wave = .0036*sin(9*x+4*y+phase)*cos(5.5*y+phase)
        wave += .0044*sin(9.6*y+8.3*x+1.1+phase)*sin(7.7*x-3.5*y-phase)
        wave += .0028*cos(21*y+6*x+1.28*phase)*cos(8*y-9*x+phase)
        return z+wave+.012*exp(-2.8*r)*sin(39*r-2*phase)

    xy = [(-2.998+5.996*i/(nx-1), y0+(y1-y0)*j/(ny-1)) for j in range(ny) for i in range(nx)]
    pts = [(x,y,height(x,y,0)) for x,y in xy]
    quads = [(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    top = st.mesh('Ripples',pts,quads,top_mat,smooth=True,parent=water)
    top.visible_shadow=False
    win = [(x,y0,z0-.003) for x,z0 in bed] + list(reversed(pts[:nx]))
    front = st.mesh('Water cross-section',win,[tuple(range(len(win)))],front_mat,parent=water)
    front.visible_shadow=False
    # Link the top edge and the section at every phase. Animate one cycle,
    # then repeat the weights for exact frame access from a saved .blend.
    for obj in (top,front):
        obj.shape_key_add(name='Still')
        for j in range(1,4):
            key=obj.shape_key_add(name='Phase %d'%j,from_mix=False)
            for i, kp in enumerate(key.data):
                if obj==front and i<len(bed):
                    continue
                kp.co.z=height(kp.co.x,kp.co.y,tau*j/4)
            for f in range(1,322,8):
                key.value = float(((f-1)//8)%4==j)
                key.keyframe_insert('value',frame=f)
    return water


def wake(st, duck):
    material = st.mat('Ripples • glint','BAF7FF',.18,emission='BCEBFF',power=.14)
    for j in range(2):
        for side in (-1,1):
            a = .19+j*.069
            pts = [(side*a*cos(.065*i),a*1.22*sin(.065*i)+.064*j,.005) for i in range(-8+j*4,20-j*2)]
            ob = st.tube('Wake',pts,.00125-.00027*j,material,parent=duck,resolution=1)
            ob.visible_shadow = False
            for fr in range(1,320,10):
                u = .95+.05*sin(.145*fr+j)
                ob.scale=(u,u,1.)
                ob.keyframe_insert('scale',frame=fr)
