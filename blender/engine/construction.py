"""Hand tools for the first six shots. Z up, dimensions in metres.

The hose and the shotcrete nozzle emit along local +X from the root origin.
The finishing trowel rests on its root's XY plane. All three are usable alone.
"""
from math import cos, pi, sin, tau

import bpy
from mathutils import Vector

from engine.studio import Studio


def _start(collection, name):
    st = Studio(collection=collection or bpy.context.collection)
    root = st.empty(name)
    root.empty_display_size = .046
    return st, root


def _barrel(st, root, name, start, end, radius, mat, bevel=.001, taper=None, sides=64):
    return st.cyl(name, (start,0,0), (end,0,0), radius, mat, sides, bevel,
                  parent=root, r2=taper)


def _flutes(st, parent, start, end, radius, depth, count, material):
    """Machined ribs on an axial grip."""
    for i in range(count):
        a = tau * i / count
        y,z = radius*cos(a), radius*sin(a)
        st.cyl('Grip rib', (start,y,z), (end,y,z), depth, material, 10,
               depth*.5, parent=parent)


def _spline(st, name, pts, radius, material, parent):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.resolution_u = 10
    data.bevel_depth = radius
    data.bevel_resolution = 6
    data.use_fill_caps = True
    spline = data.splines.new('BEZIER')
    spline.bezier_points.add(len(pts)-1)
    for knot,pt in zip(spline.bezier_points,pts):
        knot.co = pt
        knot.handle_left_type = knot.handle_right_type = 'AUTO'
    data.materials.append(material)
    return st.add(name, data, parent=parent)


def make_hose(collection=None):
    st,root = _start(collection, 'Hose')
    green = st.mat('Hose • garden green','2CB65E',.48,coat=.16)
    dark = st.mat('Hose • cuffs','133F34',.59)
    brass = st.mat('Hose • turned brass','D9A74A',.235,.90)
    steel = st.mat('Hose • crimp','A0B4B8',.28,.86)
    inside = st.mat('Hose • bore','10191B',.83)
    # Lay a 3.5 m hose flat in a loose spiral. Leave the first few control
    # points straight so a shot can pose the hose independently of the coil.
    lead = [(-.079,0,0),(-.151,0,-.005),(-.25,0,-.006),(-.36,0,-.006)]
    pts=list(map(Vector,lead))
    left = 3.5 - sum((b-a).length for a,b in zip(pts,pts[1:]))
    for k in range(1,181):
        theta = k*pi/12
        r = .220 - .035*theta/tau
        nxt = Vector((-.36-r*sin(theta),.22-r*cos(theta),-.006))
        v = nxt-pts[-1]
        if v.length >= left:
            pts.append(pts[-1] + v.normalized()*left)
            break
        pts.append(nxt)
        left -= v.length
    tube=_spline(st,'Hose_Spline',pts,.015,green,root)
    root['bore_axis']='+X'
    root['outside_diameter']=.030
    root['hose_length']=round(tube.data.splines[0].calc_length(),3)
    root['control']='Place the Hose origin at the water outlet. Pose Hose_Spline in Edit Mode.'
    # Hose end, compression bands, wrench flats, ridged barrel, recessed mouth.
    def part(label,x0,x1,r,mat,**kw):
        return _barrel(st,root,label,x0,x1,r,mat,**kw)
    part('Rubber stop',-.108,-.077,.0175,dark)
    for a in (-.104,-.096,-.088):
        part('Cuff rib',a,a+.003,.0187,dark)
    part('Hose ferrule',-.081,-.062,.018,steel)
    part('Spanner flats',-.064,-.052,.021,brass,sides=6)
    part('Hose adapter',-.052,-.006,.017,brass)
    part('Hose seal',-.05,-.046,.0174,dark)
    part('Hose grip',-.044,-.016,.019,brass)
    _flutes(st,root,-.043,-.017,.0191,.00087,34,brass)
    part('Hose outlet',-.012,-.001,.016,brass,taper=.0145)
    part('Hose opening',-.002,-.0007,.0106,inside,bevel=.0003)
    st.ring('Hose lip',(-.00072,0,0),(1,0,0),.0124,.0012,brass,root)
    tail=st.empty('Hose_Feed',pts[-1],parent=root)
    tail.empty_display_size=.03
    tail.rotation_euler=(pts[-1]-pts[-2]).to_track_quat('X','Z').to_euler()
    _barrel(st,tail,'Feed clamp',-.017,.002,.0167,steel)
    _barrel(st,tail,'Feed thread',.001,.025,.018,brass)
    _flutes(st,tail,.004,.023,.018,.00091,28,brass)
    _barrel(st,tail,'Feed bore',.024,.0253,.013,inside,.0003)
    return root


def make_nozzle(collection=None):
    """Shotcrete tip with a feed line, water ring and a separate tap handle."""
    st,root = _start(collection,'Nozzle')
    orange = st.mat('Nozzle • enamel','F26419',.34,coat=.23)
    rubber = st.mat('Nozzle • flexible feed','243441',.61)
    seal = st.mat('Nozzle • liner','111E25',.59)
    dark = st.mat('Nozzle • oxide coat','263745',.28,.62)
    chrome = st.mat('Nozzle • steel','C4D3D8',.225,.87)
    brass = st.mat('Nozzle • valve','D9A74A',.25,.90)
    blue = st.mat('Nozzle • water inlet','1262B0',.41,coat=.14)
    root['emission_axis']='+X'
    root['control']='Use Nozzle as the spray origin. Rotate Nozzle_Tap about Z to close the feed.'
    def part(label,x0,x1,r,mat,**kw):
        return _barrel(st,root,label,x0,x1,r,mat,**kw)
    part('Feed hose',-.488,-.346,.041,rubber)
    for i in range(9):
        x=-.479+.013*i
        part('Reinforced hose rib',x,x+.005,.0427,rubber,bevel=.0018)
    part('Feed collar',-.367,-.328,.045,chrome)
    part('Coupling body',-.339,-.263,.042,dark)
    part('Cam lock',-.328,-.282,.052,orange,bevel=.004)
    part('Seal',-.277,-.265,.045,seal)
    for k in (-1,1):
        y=k*.052
        st.box('Quick release',(-.31,y,0),(.079,.014,.025),orange,.005,root)
        st.cyl('Cam pin',(-.301,y,-.016),(-.301,y,.016),.0078,chrome,24,.0008,root)
        st.cyl('Cam bolt',(-.301,y,.016),(-.301,y,.022),.0054,dark,6,.0007,root)
    part('Water jacket',-.267,-.192,.044,orange,bevel=.004)
    part('Water ring',-.245,-.21,.046,chrome)
    part('Orange cone',-.205,-.034,.042,orange,bevel=.003,taper=.026)
    for x,r in ((-.195,.043),(-.178,.0414),(-.162,.040)):
        part('Wear rib',x,x+.005,r,orange,bevel=.0018)
    part('Reducer band',-.064,-.04,.031,chrome,taper=.029)
    part('Rubber tip',-.043,-.003,.0285,seal,bevel=.0018,taper=.0255)
    part('Inner bore',-.004,-.0015,.017,st.mat('Black bore','071117',.84))
    st.ring('Tip lip',(-.0024,0,0),(1,0,0),.0214,.00235,seal,root)
    # The small water line remains separate from the shotcrete feed.
    for z0,z1,r,mat,n in [(.04,.068,.013,brass,6),(.066,.086,.0118,brass,32),
                           (.083,.101,.0068,chrome,28)]:
        st.cyl('Water valve',(-.228,0,z0),(-.228,0,z1),r,mat,n,.0008,root)
    tap=st.empty('Nozzle_Tap',(-.228,0,.101),root)
    tap.empty_display_size=.018
    st.box('Tap lever',(-.021,0,0),(.067,.013,.007),blue,.003,tap)
    st.cyl('Tap screw',(0,0,.002),(0,0,.007),.005,chrome,6,.0004,tap)
    st.cyl('Line adapter',(-.23,0,.075),(-.261,0,.075),.0095,brass,6,.001,root)
    _spline(st,'Nozzle_WaterLine',[(-.26,0,.075),(-.309,.005,.077),(-.374,.006,.062),
                                   (-.435,0,.055),(-.489,0,.055)],.008,blue,root)
    return root


def make_trowel(collection=None):
    """Flat plaster finishing blade. A long rolled grip clears the central spine."""
    st,root = _start(collection,'Trowel')
    blade = st.mat('Trowel • polished stainless','C8D4DC',.264,.87)
    mount = st.mat('Trowel • cast aluminium','929DA5',.375,.74)
    grip = st.mat('Trowel • soft grip','16313E',.51,coat=.08)
    accent = st.mat('Trowel • orange inlay','F26419',.36,coat=.21)
    st.box('Trowel_Blade',(0,0,.00095),(.36,.115,.0019),blade,.00088,root,5)
    st.box('Trowel_Spine',(0,0,.0068),(.253,.020,.0098),mount,.003,root)
    st.box('Blade stiffener',(0,0,.011),(.232,.011,.007),mount,.0023,root)
    for x in (-.113,-.09,-.06,.06,.09,.113):
        st.cyl('Countersunk rivet',(x,0,.014),(x,0,.0162),.0037,blade,24,.00055,root)
    # Cast bracket with a flared base, slanted neck and open finger clearance.
    bracket = [(-.090,.011),(-.038,.011),(-.057,.025),(-.064,.049),
               (-.057,.065),(-.059,.078),(-.083,.078),(-.079,.050)]
    st.prism('Trowel_Bracket',bracket,-.009,.009,mount,.0024,parent=root)
    hub=st.empty('Trowel_Grip',(0,0,.070),root)
    hub.empty_display_size=.018
    hub.rotation_euler.y=-.058
    for x0,x1,r,r2,mat in [(-.083,-.062,.012,.014,blade),(-.066,-.053,.0175,.017,accent),
                            (-.056,-.034,.0165,.014,grip),(-.036,.030,.0143,.0166,grip),
                            (.029,.071,.0166,.0148,grip),(.070,.084,.015,.017,accent),
                            (.081,.09,.016,.012,grip)]:
        _barrel(st,hub,'Handle',x0,x1,r,mat,.0018,taper=r2)
    for k in range(9):
        x=-.035+k*.012
        radius=.0145+.00225*max(0,1-abs(.03-x)/.072)
        st.ring('Grip rib',(x,0,0),(1,0,0),radius,.00085,grip,hub)
    st.cyl('Handle end',(.089,0,0),(.091,0,0),.0065,blade,6,.0007,hub)
    root['control']='Set the origin on the fresh plaster. Roll the root a few degrees for the trailing edge.'
    return root
