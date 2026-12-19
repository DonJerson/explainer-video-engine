from kit import *
import bpy
from math import sin, cos, pi, tau


def pivot(name, position):
    p = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(p)
    p.location = position
    return p


def pressure(aqua, ink):
    z = -.72
    rod('PVC', (-1.66,0,z), (1.66,0,z), .263, white)
    for side in [-1,1]:
        def sleeve(a,b,r,m):
            return rod('Socket',(side*a,0,z),(side*b,0,z),r,m)
        sleeve(.01,.42,.32,white)
        sleeve(.37,.43,.335,steel)
        sleeve(1.31,1.62,.32,white)
        sleeve(1.54,1.64,.33,steel)
        cap = pivot('Test plug',(0,0,0))
        for a,b,r,m in [(1.6,1.68,.34,dark),(1.67,1.91,.36,gold),
                         (1.7,1.74,.38,gold),(1.9,1.95,.29,copper),
                         (1.94,2,.16,gold)]:
            sleeve(a,b,r,m).parent = cap
        for i in range(12):
            a = tau*i/12
            rod('Grip',(side*1.76,.35*cos(a),z+.35*sin(a)),
                (side*1.88,.35*cos(a),z+.35*sin(a)),.023,gold).parent = cap
        key(cap,0,loc=(side*.35,0,0))
        key(cap,.2,loc=(0,0,0))
    for lo,hi,r,m in [(-.6,-.21,.2,white),(-.24,-.16,.23,steel),
                      (-.16,.05,.15,gold),(-.12,-.06,.18,copper)]:
        rod('Adapter',(0,0,lo),(0,0,hi),r,m)
    h = .76
    def disc(y1,y2,r,m):
        rod('Manometer',(0,y1,h),(0,y2,h),r,m)
    disc(.19,-.17,.85,dark)
    disc(-.16,-.22,.86,steel)
    disc(-.22,-.25,.79,gold)
    disc(-.25,-.27,.75,white)
    def face(a,r,y):
        return (r*sin(a),y,h+r*cos(a))
    start = -pi*.75
    for i in range(49):
        a = start+i*pi/32
        rod('Graduation',face(a,.52 if i%4==0 else .59,-.28),
            face(a,.65,-.28),.017 if i%4==0 else .009,ink if i<41 else copper)
        if i<32:
            tick = ball('Pressure',face(a,.445,-.29),.026,aqua)
            t = .23+.46*i/32
            key(tick,t,scale=(.001,)*3)
            key(tick,t+.012,scale=(1,)*3)
    hand = pivot('Pointer',(0,-.335,h))
    rod('Needle',(0,0,-.15),(0,0,.57),.027,ink).parent = hand
    for t,a in [(0,start),(.23,start),(.69,pi/4),(1,pi/4)]:
        key(hand,t,rot=(0,a,0))
    disc(-.33,-.39,.094,gold)
    disc(-.39,-.41,.048,dark)


def filtration(aqua,ink):
    x,z = -1.19,-.25
    def rotor_disc(y,b,r,m):
        rod('Volute',(x,y,z),(x,b,z),r,m)
    rotor_disc(.4,.1,.81,steel)
    rotor_disc(.1,.04,.745,dark)
    rotor_disc(.04,.01,.65,blue)
    for r,y,m in [(.79,-.04,steel),(.71,-.035,gold)]:
        tube('Lip',[(x+r*cos(i*tau/80),y,z+r*sin(i*tau/80)) for i in range(81)],.035,m)
    wheel = pivot('Impeller',(x,0,z))
    for i in range(8):
        pts=[]
        for j in range(14):
            a = i*tau/8-j*.054
            r = .14+j*.037
            pts.append((r*cos(a),-.105,r*sin(a)))
        tube('Swept vane',pts,.055,white).parent = wheel
    key(wheel,0,rot=(0,0,0))
    key(wheel,1,rot=(0,4*tau,0))
    rotor_disc(-.02,-.19,.17,gold)
    rotor_disc(-.19,-.22,.11,blue)
    # Open channels expose the fluid path.
    feed=[(x,.06,.42),(.61,.06,.42)]
    outlet=[(1.19,.06,.77),(1.19,.06,1.14),(1.28,.06,1.23),(2.04,.06,1.23)]
    for path in [feed,outlet]:
        tube('Pipe',path,.163,white)
        tube('Channel',[(u,-.052,v) for u,_,v in path],.106,blue)
    c=1.19
    for a,b,r,m in [(-1.24,-1.06,.66,steel),(-1.08,-1,.62,gold),
                    (.72,.83,.67,gold),(.83,.97,.63,steel),(.97,1.04,.27,dark)]:
        rod('Housing',(c,0,a),(c,0,b),r,m)
    for s in [-1,1]:
        rod('Shell edge',(c+s*.61,0,-1),(c+s*.61,0,.72),.044,steel)
    rod('Core',(c,0,-1),(c,0,.72),.164,blue)
    for i in range(36):
        a=i*tau/36
        if sin(a)<-.88:
            continue
        fold=box('Pleat',(c+.31*cos(a),.31*sin(a),-.14),(.25,.046,1.62),white,.012)
        fold.rotation_euler.z=a
    for h in [-.96,.67]:
        rod('Cartridge rim',(c,0,h-.045),(c,0,h+.045),.46,dark)

    def stream(path,count,period,m,r,trap=False,delay=0):
        for j in range(count):
            start=delay+j*period/count
            while start<1:
                bead=ball('Debris' if trap else 'Flow',path[0][1],r,m)
                key(bead,start,scale=(.001,)*3)
                key(bead,start+.012,scale=(1,)*3)
                for f,pos in path:
                    key(bead,start+period*f,loc=pos)
                if not trap:
                    key(bead,start+period-.012,scale=(1,)*3)
                    key(bead,start+period,scale=(.001,)*3)
                start+=period
                if trap:
                    break
    stream([(0,(x,-.29,z)),(.14,(x-.38,-.26,.06)),(.26,(x,-.21,.42)),
            (.64,(.62,-.21,.42)),(.88,(.67,-.24,-.59)),(1,(.94,-.36,-.59))],12,.51,aqua,.057)
    stream([(0,(c,-.22,-.77)),(.67,(c,-.22,1.12)),(.74,(1.29,-.22,1.23)),
            (1,(2.08,-.22,1.23))],10,.45,aqua,.052)
    for i in range(8):
        h=.4-1.17*((i*5)%8)/7
        stream([(0,(-.81,-.28,.42)),(.53,(.61,-.29,.42)),
                (1,(.83+.046*(i%3),-.37,h))],1,.27,ink,.048,True,i*.078)


def build(k):
    aqua=mat('36DFFF',rough=.2)
    ink=mat('111A28')
    {'test':pressure,'filter':filtration}[k](aqua,ink)
