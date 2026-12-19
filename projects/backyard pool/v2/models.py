"""Original study models that connect the yard, steel and storm shots."""
from kit import *
from random import Random
from math import sin,cos,pi,tau
import bpy

def grow(o,a,b):
    scale=tuple(o.scale)
    key(o,a,scale=(.0001,)*3)
    key(o,b,scale=scale)
    return o

def travel(o,knots):
    for t,pt in knots:key(o,t,loc=pt)
    return o

def bead(path,r=.125):
    b=ball('Groundwater tracer',path[0][1],r,mat('12cfff',.19,.14))
    bs=b.data.materials[0].node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(.005,.46,.95,1)
    bs.inputs['Emission Strength'].default_value=.65
    return travel(b,path)

def bed(k):
    rng=Random(51)
    tones=[mat(c,0,.86) for c in ('617080','cdbfa8','a99d91','83888b','d5d4c9')]
    box('Undisturbed soil',(0,0,-1.48),(4.38,2.2,.35),mat('865139'),.08)
    for i in range(26):
        x=(i-12.5)*.16
        for j in range(2):
            z=-1.36+j*.12
            ball('Soil',(x,-1.02,z),.07+rng.random()*.04,mat(rng.choice(['a16b46','78503a','693e2b'])))
    if k=='seep':
        box('Soil bank',(-1.69,0,.04),(.99,2.21,2.69),mat('af7951'),.045)
        for j in range(9):
            x=-1.68+.34*sin(j*5)
            ball('Exposed aggregate',(x,-1.113,1.15-.26*j),rng.uniform(.045,.11),tones[j%4])
        tube('Water seam',[(-2.18,-1.115,.86),(-1.81,-1.115,.76),(-1.55,-1.115,.8),(-1.18,-1.115,.53)],.057,blue)
        bead([(0,(-2.18,-1.21,.86)),(.17,(-1.81,-1.21,.76)),(.25,(-1.55,-1.21,.8)),(.37,(-1.14,-1.21,.53)),(.48,(-.94,-1.15,.44)),(.58,(-.78,-1,-1.12)),(.66,(-.53,-1,-.86)),(.73,(-.25,-1,-1.13)),(.94,(.97,-1,-1.12))])
        water=box('Seepage',(.42,0,-1.22),(3.4,2.15,.17),blue,.06)
        grow(water,.56,.96)
        return
    for j in range(4):
        for i in range(11):
            if i>=8 and j==1:continue
            x=(i-5)*.39+.07*(j%2)
            z=-1.09+j*.38+.05*sin(i*9)
            for y in [-.78,-.28,.22,.72]:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.281,location=(x,y,z))
                rock=bpy.context.object
                rock.data.materials.append(rng.choice(tones))
                rock.rotation_euler=(rng.random(),rng.random(),rng.random()*3)
                rock.scale=(.86,1.21,.76)
    rod('Collection pipe',(1.49,-.91,-.72),(1.49,-.91,.6),.22,dark)
    for j in range(6):
        z=-.79+j*.137
        rod('Slotted screen',(1.49,-.91,z),(1.49,-.91,z+.075),.239,white)
    for z,r,m in [(.03,.27,steel),(.18,.24,gold),(.33,.32,gold),(.47,.185,steel),(.55,.34,gold)]:
        rod('Check fitting',(1.49,-.91,z),(1.49,-.91,z+.147),r,m)
    path=[(0,(-2.18,-1.15,.51)),(.13,(-1.8,-1.13,-.18)),(.26,(-1.48,-1.14,-.47)),(.37,(-1.2,-1.14,-.56)),(.46,(-.96,-1.14,-.8)),(.56,(-.55,-1.14,-.57)),(.69,(.15,-1.14,-.61)),(.81,(.94,-1.14,-.54)),(.94,(1.49,-1.18,-.46))]
    bead(path if k!="lines" else [(0,path[-1][1])])
    for i,((a,p),(b,q)) in enumerate(zip(path,path[1:])):
        for j in range(4):
            pt=tuple(x+(y-x)*j/4 for x,y in zip(p,q))
            f=a+(b-a)*j/4
            if k=='collector':grow(ball('Tracer wake',pt,.028,blue),f,f+.02)
    if k=='lines':
        box('Slab',(-.01,.04,.26),(4.35,1.98,.51),concrete,.04)
        for x in (-1.94,1.94):
            box('Side',(x,.04,1.08),(.45,1.98,1.36),concrete)
        pipe=[(-2.06,-1.22,1.43),(-2.25,-1.22,1.43),(-2.25,-1.22,-1.48),(2.26,-1.22,-1.48),(2.26,-1.22,1.41),(1.88,-1.22,1.41)]
        o=tube('Separate circulation run',pipe,.082,white)
        for t,v in [(.03,.001),(.83,1)]:
            o.data.bevel_factor_end=v
            o.data.keyframe_insert(data_path='bevel_factor_end',frame=1+(bpy.context.scene.frame_end-1)*t)
        for j,pt in enumerate(pipe[1:-1]):
            grow(ball('Coupling',pt,.105,white),[.07,.31,.57,.77][j],[.14,.39,.65,.84][j])

def bridge():
    for side in (-1,1):
        box('Test wall',(side*1.1,0,0),(2.04,.84,2.47),concrete,.042)
        for j in range(5):
            z=-1.2+j*.49
            pts=[(.07*side,-.444,z),(.07*side,-.444,z+.47),(.07*side+.1*sin(j*3.4),-.444,z+.21)]
            tube('Fracture',pts,.034,dark)
        for j in range(2):
            z=-.48+j*.96
            x=side*1.32
            tube('Tension',[(x,-.51,z),(x+side*.45,-.51,z)],.036,gold)
            tube('Arrow',[(x+side*.31,-.51,z+.12),(x+side*.45,-.51,z),(x+side*.31,-.51,z-.12)],.038,gold)
    for j,z in enumerate([-.48,.48]):
        ob=bpy.data.objects.new('Reinforcement',None)
        bpy.context.collection.objects.link(ob)
        rod('Rebar',(-2.12,-.62,z),(2.12,-.62,z),.107,steel).parent=ob
        for i in range(24):
            x=-2.02+i*.175
            rod('Rib',(x,-.62,z),(x+.041,-.62,z),.12,steel).parent=ob
        key(ob,.09+j*.16,scale=(.001,)*3)
        key(ob,.56+j*.16,scale=(1,1,1))

def days():
    box('Concrete',(0,0,-.8),(4.25,2.3,.98),concrete,.064)
    for j in range(5):
        rod('Section bar',(-1.73+.86*j,-1.17,-.84),(-1.73+.86*j,1,-.84),.103,steel)
    rng=Random(47)
    for i in range(47):
        x=rng.uniform(-1.94,1.94)
        y=rng.uniform(-.96,.96)
        t=rng.uniform(.06,.76)
        ob=bead([(t,(x-.16,y,1.03)),(t+.12,(x,y,-.29))],.046)
        grow(ob,t,t+.018)
        key(ob,t+.12,scale=(1,1,1))
        key(ob,t+.13,scale=(.01,)*3)
    grow(box('Wet surface',(0,0,-.296),(4.22,2.24,.036),mat('557d91',.31,.16),.011),.16,.54)
    sun=ball('Sun',(0,0,0),.31,gold)
    for i in range(12):
        a=tau*i/12
        rod('Ray',(.43*cos(a),0,.43*sin(a)),(.56*cos(a),0,.56*sin(a)),.035,gold).parent=sun
    for i in range(25):
        a=i*pi/24
        key(sun,i/24,loc=(-1.89*cos(a),.64,.63+.9*sin(a)),rot=(0,2*a,0))

def basin(k):
    for j in [-1,1]:
        box('Wall',(j*2,0,.28),(.27,1.7,2.44),white)
        box('Coping',(j*2,0,1.51),(.48,1.89,.17),concrete)
        box('Tile',(j*1.85,0,1.18),(.06,1.7,.39),blue)
    box('Base',(0,0,-.88),(4.28,1.7,.31),white)
    water=box('Water',(0,0,.14),(3.74,1.66,1.74),mat('117eba',.13,.19))
    if k=='treatment':
        for i in range(22):
            x=-1.56+i%6*.55
            z=.77-i//6*.405
            a=i*.018
            o=travel(ball('Treatment',(0,0,0),.067,gold),[(a,(-1.66,-.96,1.91)),(a+.23,(-1.31,-.96,.48)),(.86+i*.005,(x,-.96,z))])
            grow(o,a,a+.023)
    else:
        water.location.z=-.71
        for t,h in [(0,.02),(.14,.02),(.82,1.55),(1,1.55)]:
            key(water,t,scale=(1,1,h/1.74),loc=(0,0,-.73+h*.5))
        for x in (-2.38,2.38):
            box('Groundwater',(x,0,-.27),(.48,1.6,2.18),blue)
        box('Groundwater',(0,0,-1.48),(5.2,1.58,.86),blue)
        rod('Relief valve',(0,-.85,-1.32),(0,-.85,-.68),.134,gold)
        cap=rod('Poppet',(0,-.85,-.67),(0,-.85,-.58),.239,gold)
        for t,z in [(0,-.63),(.12,-.47),(.73,-.47),(.89,-.63)]:
            key(cap,t,loc=(0,-.85,z))
        for i in range(22):
            t=.105+i*.026
            x=(-1)**i*(.3+.08*(i%5))
            o=bead([(t,(0,-1,-1.44)),(t+.08,(0,-1,-.58)),(t+.17,(x,-1,-.36+.035*i))],.052)
            grow(o,t,t+.018)
            key(o,t+.13,scale=(1,)*3)
            key(o,t+.18,scale=(.001,)*3)

def build(k):
    if k in ('seep','collector','lines'):bed(k)
    elif k=='bridge':bridge()
    elif k in ('treatment','balance'):basin(k)
    else:globals()[k]()

def group(name):
    g=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(g)
    return g

def witness(name,loc,size):
    from duck import make_duck
    o=make_duck(name=name,location=loc)
    o.scale=(size,)*3
    return o

def patient():
    duck=witness('Patient swimmer',(0,0,-.59),10)
    for t,a in [(0,-.41),(.32,.07),(.71,.03),(.87,.41),(1,.36)]:
        key(duck,t,rot=(0,.08*cos(a*5),a))
    beard=group('A very long wait')
    beard.parent=duck
    beard.location=(0,-.164,.12)
    rng=Random(12)
    for i in range(17):
        x=(i-8)*.0066
        h=.11*(1-abs(i-8)*.055)*rng.uniform(.85,1.1)
        strand=tube('Whiskers',[(x,-.001,.002),(x*1.03,-.014,-h*.38),(x*.81,-.021,-h*.86),(x*.62,-.032,-h)],.0085,white)
        strand.parent=beard
        ball('Curl',(x*.62,-.032,-h),.0085,white).parent=beard
    key(beard,.04,scale=(.001,)*3)
    key(beard,.73,scale=(1,1,1))

def boat():
    hull=group('Concrete Boat')
    for y in [-.63,.63]:
        body=box('Hull',(0,y,.02),(3.6,.13,.66),gold,.053)
        body.parent=hull
        box('Gunwale',(0,y,.39),(3.68,.17,.11),white).parent=hull
        for x in [-1.22,-.77,-.32,.13,.58,1.03]:
            rod('Porthole',(x,y-.087,.095),(x,y+.087,.095),.105,dark).parent=hull
    for x in [-1.74,1.74]:
        box('Transom',(x,0,.02),(.15,1.26,.66),gold).parent=hull
    box('Keel',(0,0,-.28),(3.51,1.26,.15),copper).parent=hull
    duck=witness('Captain',(0,.055,.22),4.1)
    duck.parent=hull
    for i in range(10):
        a=i*pi/4.5
        key(hull,i/9,loc=(0,0,-.36+.08*sin(a)),rot=(.03*cos(a),.065*sin(a+.9),-.17+.37*i/9))
        key(duck,i/9,rot=(0,0,.4*cos(a)))
    for j in range(3):
        for i in range(2):
            x=(-1)**i*(1.75-.42*j)
            pts=[(x+u*.046,-.84-.17*j,-.64-j*.15+.053*sin(u*.54)) for u in range(-11,12)]
            wave=tube('Wake',pts,.034,blue)
            for t in (0,.33,.66,1):key(wave,t,loc=(.16*sin(t*7+j),0,.04*cos(t*7+j)))

def layout():
    box('Plot',(0,0,-.34),(4.57,2.93,.57),mat('8d5239'),.09)
    box('Turf',(0,0,-.03),(4.61,2.97,.19),mat('67a74e'),.07)
    pts=[(-1.89,-.93),(-1.89,.93),(1.89,.93),(1.89,-.93)]
    for i,(x,y) in enumerate(pts):
        end=pts[(i+1)%4]
        stake=box('Stake',(x,y,.23),(.095,.095,.72),gold,.016)
        travel(stake,[(0,(x,y,2.3)),(.08*i+.15,(x,y,.23))])
        cord=tube('Set out',[(x,y,.29),(*end,.29)],.023,white)
        for t,v in [(.12+.11*i,.001),(.23+.11*i,1)]:
            cord.data.bevel_factor_end=v
            cord.data.keyframe_insert(data_path='bevel_factor_end',frame=1+(bpy.context.scene.frame_end-1)*t)
    for j in range(3):
        x=-1.62+j*.29
        grow(box('Steps',(x,0,.09),(.24,1.66,.02),white,.004),.38+.05*j,.51+.05*j)
    for j in range(3):
        x=.63+j*.34
        grow(tube('Deep end',[(x,-.48,.104),(x+.23,0,.104),(x,.48,.104)],.049,blue),.58+.06*j,.68+.06*j)

def access():
    box('Prepared base',(0,0,-.97),(3.46,1.91,.8),mat('98623f'))
    slab=box('Proposed floor',(0,0,-.21),(3.46,1.91,.7),concrete)
    travel(slab,[(0,(0,0,1.12)),(.34,(0,0,-.21)),(.71,(0,0,-.21)),(1,(0,0,1.12))])
    pipe=group('Access test')
    rod('Pipe',(1.74,-.74,-.53),(2.59,-.74,-.53),.19,white).parent=pipe
    rod('Socket',(1.74,-.74,-.53),(1.91,-.74,-.53),.226,gold).parent=pipe
    for t,x in [(0,1.4),(.28,.73),(.45,0),(.52,.28),(.63,0),(.77,.3),(.99,.21)]:
        key(pipe,t,loc=(x,0,0))

def hammer():
    rig=group('Jackhammer')
    rod('Chisel',(0,0,-1.71),(0,0,-.7),.087,steel).parent=rig
    for a,b,r,m in [(-.83,-.44,.21,dark),(-.44,.47,.4,gold),(.47,.69,.43,dark),(.69,.89,.33,gold)]:
        rod('Hammer',(0,0,a),(0,0,b),r,m).parent=rig
    for s in [-1,1]:
        rod('Handle',(0,0,.96),(s*1.15,0,.96),.125,dark).parent=rig
        rod('Grip',(s*.59,0,.96),(s*1.23,0,.96),.185,gold).parent=rig
    for j in range(5):
        box('Vent',(0,-.394,-.19+.11*j),(.46,.05,.046),dark,.014).parent=rig
    for i in range(28):
        t=i/27
        key(rig,t,loc=(.53,0,.24+.058*(-1)**i),rot=(0,.19,0))
    d=witness('Foreman',(-1.34,-.1,-1.12),4.8)
    key(d,.19,rot=(0,0,1.14))
    key(d,.64,rot=(0,.16,.07))

def basket():
    box('Housing',(.78,.32,-.12),(2.68,1.16,2.62),mat('54859e'),.1)
    box('Water',(-1.56,.2,.24),(1.98,1.12,.77),blue)
    for x in [-.54,2.11]:
        box('Skimmer wall',(x,-.46,-.77),(.13,.19,1.44),white)
    box('Lid',(.79,0,1.16),(2.94,1.36,.18),white)
    rod('Pipe',(.73,0,-1.88),(.73,0,-1.36),.29,white)
    for j in range(13):
        x=(j-6)*.165
        tube('Strainer',[(.76+x,-.49,.08),(.76+.78*x,-.49,-.91)],.026,white)
    for j in range(6):
        z=.08-j*.197
        w=1.02-j*.043
        rod('Strainer',(.76-w,-.49,z),(.76+w,-.49,z),.032,white)
    leaf=group('Leaf')
    for a in range(-2,3):
        l=ball('Lobe',(a*.082,0,0),.122,mat('ef8024'))
        l.scale=(.71,.4,1.7-.22*abs(a))
        l.rotation_euler.y=a*.37
        l.parent=leaf
    rod('Stem',(0,-.052,-.32),(0,-.052,.15),.021,copper).parent=leaf
    for t,x,z,a in [(0,-2.11,.73,1.42),(.35,-.98,.7,1.63),(.52,.22,.48,2.39),(.72,.57,-.43,3.48),(.87,.63,-.59,4.07),(1,.64,-.59,4.12)]:
        key(leaf,t,loc=(x,-.415,z),rot=(0,a,.16))
    for j in range(18):
        start=j*.032
        o=travel(ball('Grit',(-2,0,0),.043,dark),[(start,(-2.41,-.64,.39+.1*sin(j))), (start+.19,(.46,-.62,.43)), (start+.3,(.89,-.63,-.41)),(start+.48,(.74,-.64,-1.74))])
        grow(o,start,start+.02)
        key(o,start+.44,scale=(1,)*3)
        key(o,start+.48,scale=(.001,)*3)

def bend():
    # The two halves meet at the top and open on the stretched face.
    for side in (-1,1):
        vertices=[]
        faces=[]
        for i in range(25):
            x=side*i/12
            for y,z in [(-.55,-.51),(.55,-.51),(.55,.51),(-.55,.51)]:
                vertices.append((x,y,z))
            if i:
                for j in range(4):
                    a=i*4+j
                    b=i*4+(j+1)%4
                    face=[a-4,b-4,b,a]
                    faces.append(face if side==1 else face[::-1])
        faces.extend([[3,2,1,0],[96,97,98,99]] if side==1 else [[0,1,2,3],[99,98,97,96]])
        mesh=bpy.data.meshes.new('Beam')
        mesh.from_pydata(vertices,[],faces)
        beam=bpy.data.objects.new('Test piece',mesh)
        bpy.context.collection.objects.link(beam)
        finish(beam,'Test piece',concrete,.012)
        beam.shape_key_add(name='Rest')
        shape=beam.shape_key_add(name='Tension')
        for v,(x,y,z) in zip(shape.data,vertices):
            v.co.z+=.147*x*x-.45
            v.co.x+=side*.084*(.51-z)*(1-abs(x)/2)
        for t,v in [(.41,0),(.83,1)]:
            shape.value=v
            shape.keyframe_insert(data_path='value',frame=1+t*(bpy.context.scene.frame_end-1))
        press=group('Compression')
        rod('Arrow',(side*2.23,0,0),(side*2.57,0,0),.078,gold).parent=press
        tube('Head',[(side*2.36,0,.17),(side*2.14,0,0),(side*2.36,0,-.17)],.071,gold).parent=press
        for t,x,scale in [(0,.06,1),(.17,-.045,1),(.27,.04,1),(.33,0,1),(.37,0,.001)]:
            key(press,t,loc=(side*x,0,0),scale=(scale,)*3)
        rod('Support',(side*1.72,-.64,-.81),(side*1.72,.64,-.81),.298,steel)
        line=tube('Stretched face',[(side*(.09+i/12),-.583,.147*(.09+i/12)**2-.95) for i in range(23)],.039,gold)
        grow(line,.83,.94)
    piston=group('Load')
    rod('Ram',(0,0,.58),(0,0,1.79),.21,steel).parent=piston
    rod('Contact',(0,0,.51),(0,0,.73),.38,gold).parent=piston
    for t,z in [(0,.54),(.26,.54),(.41,0),(.83,-.45),(1,-.45)]:key(piston,t,loc=(0,0,z))

def comparison():
    """Identical exterior head and initial ballast. Change only the relief path."""
    for failed,z in [(True,1.04),(False,-1.64)]:
        rig=group('Blocked' if failed else 'Working')
        shell=white
        for side in (-1,1):
            x=side*1.77
            box('Wall',(x,0,z+.03),(.18,1.16,1.19),shell,.023).parent=rig
            box('Coping',(x,0,z+.661),(.31,1.27,.103),concrete,.021).parent=rig
            box('Tile',(x-side*.104,0,z+.448),(.036,1.16,.2),blue,.008).parent=rig
            box('High groundwater',(side*2.18,0,z-.267),(.608,1.12,1.28),blue,.025)
            box('Soil',(side*2.22,0,z+.48),(.527,1.1,.21),mat('ac6e4b'))
            box('Grade',(side*2.22,0,z+.596),(.53,1.1,.052),mat('76b455'),.012)
        box('Base',(0,0,z-.58),(3.717,1.16,.177),shell,.026).parent=rig
        water=box('Interior',(0,0,z),(3.34,1.15,1),mat('2cadcf',.17,.17),.016)
        water.parent=rig
        for t,h in [(0,.87),(.08,.87),(.44,.001),(.53,.001),(.88,.001 if failed else .86)]:
            key(water,t,loc=(0,0,z-.49+h*.5),scale=(1,1,h))
        box('Water column',(0,0,z-.804),(3.76,1.11,.237),blue,.023)
        stem=rod('Stem',(.65,-.595,z-.685),(.65,-.595,z-.437),.074,gold)
        stem.parent=rig
        poppet=rod('Cap',(.65,-.6,z-.469),(.65,-.6,z-.391),.139,gold)
        poppet.parent=rig
        if failed:
            for sign in [-1,1]:
                rod('Obstruction',(.49,-.79,z-.47+.145*sign),(.81,-.79,z-.47-.145*sign),.035,mat('ed4427')).parent=rig
            for t,h in [(.44,0),(.65,.48),(.73,.41),(.86,.45),(1,.45)]:
                key(rig,t,loc=(0,0,h),rot=(0,-h*.124,0))
            void=box('Uplift',(0,.21,z-.64),(3.73,.6,1),blue)
            for t,h in [(.44,.005),(.65,.55),(.86,.54)]:
                key(void,t,loc=(0,.21,z-.714+h*.5),scale=(1,1,h))
        else:
            for t,h in [(.43,0),(.49,.138),(.81,.138),(.91,0)]:
                key(poppet,t,loc=(.65,-.6,z-.43+h))
            for j in range(17):
                a=.47+.015*j
                o=bead([(a,(.65,-.74,z-.82)),(a+.06,(.65,-.74,z-.37)),(a+.14,(.65+.31*(-1)**j,-.74,z-.17+j*.023))],.038)
                grow(o,a,a+.017)
                key(o,a+.105,scale=(1,)*3)
                key(o,a+.14,scale=(.001,)*3)
