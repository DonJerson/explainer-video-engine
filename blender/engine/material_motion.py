"""Directly addressable Blender shape keys for material levels and flowing jets."""
from math import tau

import numpy as np
from engine.animation import linear


def keyed_mesh(st, name, frames, coords, faces, materials, slots=None, smooth=None, parent=None):
    """Save absolute vertex samples as adjacent, linearly blended relative keys.

    The basis is the first actual sample. Only two weights can be nonzero at
    once. This prevents overshoot when a cast surface meets its formwork.
    """
    frames=sorted(set(frames))
    def vertices(f):
        return np.ascontiguousarray(coords(f),dtype=np.float32).reshape((-1,3))
    base=vertices(frames[0])
    ob=st.mesh(name, base.tolist(), faces, materials, parent=parent)
    if slots is not None:
        ob.data.polygons.foreach_set('material_index',slots)
    if smooth is not None:
        ob.data.polygons.foreach_set('use_smooth',smooth)
    ob.shape_key_add(name='Initial profile')
    for i,f in enumerate(frames[1:],start=1):
        key=ob.shape_key_add(name=f'{f:05.1f} • surface',from_mix=False)
        key.data.foreach_set('co',vertices(f).ravel())
        for j in range(i-1,min(len(frames),i+2)):
            key.value=float(i==j)
            key.keyframe_insert('value',frame=frames[j])
    linear(ob.data.shape_keys)
    return ob


def volume(st,name,X,Y,base,top,frames,mats,*,parent=None):
    """A changing top and fixed footprint, with flat-shaded cut faces.

    The lower rim vertices are a separate fixed array. A rising liquid cannot
    lift the footing, scale a texture, or descend through a slab.
    """
    m,n=X.shape
    rim=np.r_[np.arange(n),np.arange(2*n-1,n*m,n),np.arange(n*m-2,n*m-n-1,-1),
              np.arange(n*m-2*n,0,-n)]
    assert len(rim)==2*(n+m-2)
    bottom=np.stack((X,Y,base),axis=-1).reshape(-1,3)[rim]
    faces=[(i,i+1,i+1+n,i+n) for i in range((m-1)*n) if (i+1)%n]
    topfaces=len(faces)
    for j,k in enumerate(rim):
        b=(j+1)%len(rim)
        faces.append((n*m+j,n*m+b,int(rim[b]),int(k)))
    def xyz(f):
        Z=np.maximum(base+.00001,top(f))
        return np.vstack((np.stack((X,Y,Z),axis=-1).reshape(-1,3),bottom))
    ob=keyed_mesh(st,name,frames,xyz,faces,mats,
                  [0]*topfaces+[1]*len(rim), [True]*topfaces+[False]*len(rim),parent)
    ob['fixed_vertices_start']=int(n*m)
    ob['fixed_vertices_count']=int(len(rim))
    return ob


def falling_mix(st,name,source,bed,frames,mat,radius=.077,noise=.14):
    """Taper the column with fall velocity. Keep its lower end on the live pour."""
    n,m=28,87
    A,U=np.meshgrid(np.arange(n)*tau/n,np.linspace(0,1,m))
    faces=[]
    for k in range(m-1):
        for i in range(n):
            a=k*n+i
            b=k*n+(i+1)%n
            faces.append((a,a+n,b+n,b))
    faces.extend((tuple(range(n)),tuple(range(m*n-1,(m-1)*n-1,-1))))
    def xyz(f):
        x,y,z=source(f)
        bx,by,bz=bed(f)
        depth=max(.001,z-bz)
        r=radius*(1.+noise*(np.sin(5*A+29*U-2.7*f)*.59+np.cos(7*A-55*U+f)+.42*np.sin(63*U-2.2*f)))
        r*=(1+depth*U*4.2)**(-.236)
        r*=1+.33*U**12
        return np.stack((x+(bx-x)*U+r*np.cos(A),y+(by-y)*U+r*np.sin(A),z-depth*U),axis=-1)
    return keyed_mesh(st,name,frames,xyz,faces,mat,smooth=[True]*(len(faces)-2)+[False,False])

