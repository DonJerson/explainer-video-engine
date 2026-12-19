"""Start over properly: the gravel bed goes in, then the pipes, then the gold relief valve is planted."""
import _v3  # noqa: F401
from math import radians

import bpy

from basin import floor_z, substrate
from duck import make_duck
from engine.animation import cut, visible
from engine.studio import grow, orient, place
from plumbing import filtration
from stage import yard
from _earth import spoil, stakes

GRAVEL = (16, 52)      # "Gravel first"
PIPES = (58, 104)      # "then the pipes, before any concrete"
GOLD = 136             # "And that gold thing?"


def build(st, shot):
    yard(st)
    before = set(bpy.data.objects)
    substrate(st)
    gravel = [o for o in bpy.data.objects if o not in before and
              (o.name.startswith(('Washed gravel', 'Gravel base', 'Sump', 'Backfill')))]
    # The bed drops in from above, deep end last.
    for o in gravel:
        x = o.location.x
        t0 = GRAVEL[0] + (o.bound_box[0][0] + 3) * 2.5 if o.name.startswith('Washed') else GRAVEL[0] + 6
        z = o.location.z
        place(o, [(t0, (o.location.x, o.location.y, z + .55)), (t0 + 9, (o.location.x, o.location.y, z))])
        visible(o, int(t0))
    # substrate() has no far wall: close the excavation so the hole doesn't show sky.
    from _walls_kit import BACK_SOIL, HOLE, TOP
    st.prism('Back excavation face', [(-3.37, TOP)] + HOLE[1:-1] + [(3.37, TOP)], BACK_SOIL, 2.5,
             st.mat('Fresh cut soil', '7A4C31', .93, texture='soil', size=1.6, amount=.5, normal=.3))
    spoil(st, False)
    stakes(st)
    before = set(bpy.data.objects)
    filtration(st)
    new = [o for o in bpy.data.objects if o not in before]
    valve = [o for o in new if o.name.startswith('HRV') and o.parent is None]
    pipes = [o for o in new if o.type == 'CURVE']
    for i, p in enumerate(pipes):
        start = PIPES[0] + 9 * i
        p.data.bevel_factor_mapping_end = 'SPLINE'
        for f, v in [(start, 0.), (start + 30, 1.)]:
            p.data.bevel_factor_end = v
            p.data.keyframe_insert('bevel_factor_end', frame=f)
        visible(p, start)
    for o in new:
        if o not in pipes and o.parent is None and o not in valve:
            visible(o, PIPES[0] + 30, children=True)
    for v in valve:
        loc = v.location.copy()
        place(v, [(GOLD - 6, (loc.x, loc.y, loc.z + .4)), (GOLD, tuple(loc))])
        orient(v, [(GOLD - 6, (0, 0, -90)), (GOLD, (0, 0, 0))])
        visible(v, GOLD - 6, children=True)
    glint = st.light('Gold • glint', 'POINT', 'FFD27A', 0., (1.85, -1.95, -1.9), width=.05)
    for f, w in [(GOLD - 1, 0.), (GOLD + 3, 60.), (GOLD + 14, 14.), (246, 14.)]:
        glint.data.energy = w
        glint.data.keyframe_insert('energy', frame=f)
    st.group('09  DUCK')
    duck = make_duck(collection=st.collection)
    bed = lambda x: floor_z(x) - .23 + .03
    place(duck, [(1, (-1.6, -1.25, bed(-1.6))), (100, (-1.6, -1.25, bed(-1.6))), (128, (.9, -1.3, bed(.9))),
                 (150, (1.62, -1.42, bed(1.62))), (166, (1.74, -1.45, bed(1.74))), (172, (1.70, -1.45, bed(1.70))),
                 (178, (1.75, -1.45, bed(1.75))), (246, (1.66, -1.45, bed(1.66)))])
    orient(duck, [(1, (0, 0, 10)), (100, (0, 0, 10)), (106, (0, 0, -60)), (150, (0, 0, -60)),
                  (160, (14, 0, -70)), (172, (0, 0, -70)), (178, (12, 0, -70)), (200, (0, 0, -25)), (246, (0, 0, -20))])
    cut(st, '01 • Raw hole', [(1, (.2, -6.4, .25), (.55, 0, -1.45), 25),
                              (110, (.5, -6.0, .05), (.8, 0, -1.55), 25)], 8.)
    cut(st, '02 • Gold fitting', [(111, (1.35, -3.9, -1.35), (1.8, -1.45, -2.1), 34),
                                  (246, (1.78, -2.75, -1.86), (1.93, -1.6, -2.12), 46)], 4.)
