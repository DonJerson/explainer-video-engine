from kit import *
import bpy
import math as m
import random


def build(k):
    rng = random.Random(712)
    rib = mat("9aa9b6", .7, .31)
    stone = [mat(c, 0, .84) for c in ("627184", "85909b", "485768", "788799")]
    def group(name):
        ob = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(ob)
        return ob

    def drop(ob, a, b):
        key(ob, a, loc=(0, 0, 6.6))
        key(ob, b, loc=(0, 0, 0))

    def bar(points, parent):
        tube("Deformed steel", points, .114, steel).parent = parent
        for p, q in zip(points, points[1:]):
            axis = next((i for i in range(3) if abs(q[i]-p[i]) > .25), None)
            if axis is None:
                continue
            count = int(abs(q[axis]-p[axis])/.16)
            for j in range(count):
                center = [a+(b-a)*(j+.5)/count for a,b in zip(p,q)]
                ring = []
                for i in range(21):
                    theta = i*m.pi/10
                    v = center.copy()
                    v[(axis+1)%3] += .114*m.cos(theta)
                    v[(axis+2)%3] += .114*m.sin(theta)
                    v[axis] += .034*m.cos(theta)
                    ring.append(v)
                tube("Raised rib", ring, .017, rib).parent = parent

    box("Compacted base", (0,0,-1.19), (4.3,2.34,.4), stone[2], .075)
    for i in range(19):
        for j in range(10):
            x,y = (i-9)*.222,(j-4.5)*.226
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.162,
                location=(x,y,rng.uniform(-1.042,-.988)))
            rock = bpy.context.object
            rock.scale = (1.13, .96, rng.uniform(.64,.91))
            rock.rotation_euler = (rng.random()*.5, rng.random()*.4, rng.random()*6)
            rock.data.materials.append(rng.choice(stone))

    for x in (-1.44,1.44):
        support = group("Spacer")
        box("Foot",(x,0,-.873),(.46,.54,.114),gold).parent = support
        for s in (-1,1):
            rod("Strut",(x+s*.16,0,-.84),(x+s*.055,0,-.21),.065,gold).parent = support
        box("Seat",(x,0,-.183),(.32,.44,.106),gold).parent = support
        for s in (-1,1):
            box("Lip",(x,s*.182,-.066),(.32,.08,.19),gold).parent = support
        if k == "chair":
            drop(support,.035,.36)

    main = group("Longitudinal")
    bar([(-2.16,0,0),(2.16,0,0)],main)
    if k == "chair":
        drop(main,.39,.82)
        return

    cross = group("Transverse")
    bar([(0,-1.23,.26),(0,1.23,.26)],cross)
    if k == "cover":
        # The section plane runs through the longitudinal bar.
        pour = group("Rising concrete")
        pour.location.z = -1.04
        box("Slab section",(0,.6,.89),(4.32,1.2,1.78),concrete,.012).parent = pour
        key(pour,.08,scale=(1,1,.001))
        key(pour,.86,scale=(1,1,1))
        return

    wire = mat("ec914b",.63,.27)
    def wind(path, a, b):
        ob = tube("Tie wire",path,.026,wire)
        ob.data.bevel_factor_end = .001
        ob.data.keyframe_insert(data_path="bevel_factor_end", frame=1+(bpy.context.scene.frame_end-1)*a)
        ob.data.bevel_factor_end = 1
        ob.data.keyframe_insert(data_path="bevel_factor_end", frame=1+(bpy.context.scene.frame_end-1)*b)

    path = []
    for i in range(81):
        theta = m.pi*2*i/80
        u = .207*m.cos(theta)
        path.append((u,-u,.13+.324*m.sin(theta)))
    wind(path,.04,.42)
    for sign in (-1,1):
        twist = [path[-1]]
        for i in range(81):
            angle = i*m.pi/10
            twist.append((.207+sign*.031*m.cos(angle),-.207+sign*.031*m.sin(angle),.16+i*.006))
        twist.append((.207+sign*.105,-.207,.735))
        wind(twist,.41,.68)

    grid = group("Adjacent bars")
    for y in (-.87,.87):
        bar([(-2.16,y,0),(2.16,y,0)],grid)
    for x in (-.98,.98,1.94):
        bar([(x,-1.23,.26),(x,1.23,.26)],grid)
    curve = [(-1.94,-1.23,.26)]
    for i in range(15):
        angle = i*m.pi/28
        curve.append((-1.94,.88+.31*m.sin(angle),.57-.31*m.cos(angle)))
    curve.append((-1.94,1.19,1.67))
    bar(curve,grid)
    key(grid,.68,scale=(.001,.001,.001))
    key(grid,.94,scale=(1,1,1))
