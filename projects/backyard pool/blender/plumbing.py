"""Two hydraulic circuits in the cut plane. Links to the actual equipment stubs."""
from mathutils import Vector

from basin import floor_z
from equipment import make_equipment, make_valve
from engine.studio import bend_path, place, grow


def filtration(st, animate=False):
    st.group('10  FILTRATION')
    pad = make_equipment(collection=st.collection)
    pad.location = (4.46,1.20,.01)
    st.group('11  CUTAWAY PLUMBING')
    pvc = st.mat('Rigid PVC','D6D8CB',.36,coat=.15)
    coupling = st.mat('Socket collar','F2F1E9',.35,coat=.17)
    suction = st.mat('Inlet pulse','21BAFE',.27,emission='008BDD',power=1.18)
    cleaned = st.mat('Return pulse','63FFF1',.24,emission='16FDE3',power=1.28)
    sx,sy,sz = pad.location + Vector((*pad["suction_stub"][:2],pad["stub_bottom_z"]))
    rx,ry,rz = pad.location + Vector((*pad["return_stub"][:2],pad["stub_bottom_z"]))
    # Tubes transition from real hardware at the back of the yard into a
    # projected section for clarity, just as a service drawing unfolds a run.
    y = -1.676
    def path(title,coords,flow):
        pts = bend_path(coords,radius=.114)
        pipe = st.tube(title,pts,.042,pvc,resolution=4)
        pipe['schematic_projection'] = True
        lengths = [(b-a).length for a,b in zip(pts,pts[1:])]
        for a,b,dist in zip(pts,pts[1:],lengths):
            if dist<.25:
                continue
            v=(b-a).normalized()
            for origin in [a+v*.054,b-v*.054]:
                st.cyl('Union',origin-v*.026,origin+v*.026,.054,coupling,24,.004)
        if not animate:
            return
        # Bright slugs ride on the viewing side of the opaque pipe. Their
        # travel is keyed in accumulated metres rather than curve fractions.
        for q in range(-5, 16):
            start=1+q*32
            end=start+sum(lengths)*22
            if end<1 or start>151:
                continue
            slug=st.oval(title+' • flow',pts[0],(.046,.031,.046),flow,2)
            route=[]
            f=start
            for i,p in enumerate(pts):
                route.append((f,p+Vector((0,-.043,0))))
                if i<len(lengths):
                    f+=lengths[i]*22
            place(slug,route)
            grow(slug,[(start-1,0.),(start+2,1.),(end-2,1.),(end+1,0.)])
    for i,x in enumerate((1.45,2.30)):
        z=floor_z(x)
        route=[(x,-.33,z-.032),(x,-.33,z-.134),(x,y,z-.134)]
        if i == 0:
            route += [(x,y,-2.75),(sx,y,-2.75),(sx,y,sz-.185),(sx,sy,sz-.185),(sx,sy,sz)]
        else:
            route += [(x,y,-2.75)]
        path('Suction %d'%(i+1),route,suction)
    path('Filtered water',[(rx,ry,rz),(rx,ry,rz-.185),(rx,y,rz-.185),(rx,y,-3.08),
                            (-3.66,y,-3.08),(-3.66,y,-.484),(-3.07,y,-.484),(-3.07,-.95,-.484),(-2.944,-.95,-.484)],cleaned)
    st.cyl('Return seat',(-3.185,y,-.484),(-2.964,y,-.484),.061,coupling,24,.006)
    hrv=make_valve(collection=st.collection)
    hrv.location=(1.958,-1.637,-2.097)
    throat=st.mat('Collector cutaway','213339',.57)
    st.box('Groundwater inlet',(1.958,-1.630,-2.267),(.071,.007,.063),throat,.004)
    # Bring the gravel bed right to the base of the socket.
    for sign in (-1,1):
        st.box('Socket collar',(1.958+sign*.051,-1.624,-2.184),(.009,.023,.142),coupling,.001)
    return pad
