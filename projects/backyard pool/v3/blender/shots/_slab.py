"""Shared set for the steel scenes: the shallow-end floor on its gravel bed, cut at the front plane."""
import _v3  # noqa: F401
from random import Random

import bpy
import numpy as np

from basin import substrate
from engine.animation import cut, visible
from engine.material_motion import volume
from engine.studio import blend, link, node, param, place, tree_of
from stage import yard
from water import FRONT
from _earth import spoil, stakes
from _walls_kit import BACK_SOIL, HOLE, TOP

GRAVEL_Z = -1.33           # top of the gravel bed under the shallow floor
SLAB_Z = -1.10             # finished structural floor
BARS = [-2.4 + .3 * i for i in range(7)]
R = .02                    # bar radius (exaggerated slightly for a phone screen)
Y0, Y1 = FRONT - .003, 1.55


def site(st, sweep=None):
    yard(st, sweep)
    substrate(st)
    st.prism('Back excavation face', [(-3.37, TOP)] + HOLE[1:-1] + [(3.37, TOP)], BACK_SOIL, 2.5,
             st.mat('Fresh cut soil', '7A4C31', .93, texture='soil', size=1.6, amount=.5, normal=.3))
    spoil(st, False)
    stakes(st)


def steel(st, rusty=None):
    m = st.mat('Rebar', '4A4F52', .42, .78, texture='gunite', size=.2, amount=.2, normal=.5)
    if rusty:
        t, p = tree_of(m)
        src = p.inputs['Base Color'].links[0].from_socket
        v = node(t, 'ShaderNodeValue', -700, 700)
        param(v.outputs[0], rusty)
        link(t, blend(t, src, 'B4521C', v.outputs[0], -250, 600), p, 'Base Color')
        param(p.inputs['Metallic'], [(f, .78 * (1 - k)) for f, k in rusty])
        param(p.inputs['Roughness'], [(f, .42 + .5 * k) for f, k in rusty])
    return m


def bar(st, x, z, mat, name='Rebar'):
    ob = st.cyl(name, (x, Y0, z), (x, Y1, z), R, mat, 18, .002)
    # A dark cut end so the bar reads as a dot in the section, against light concrete.
    ob.data.materials.append(st.mat('Steel cut end', '1F2326', .35, .7))
    ob.data.polygons[18].material_index = 1
    inv = ob.matrix_basis.inverted()
    for k in range(22):          # deformations (ribs) so it reads as rebar, not pipe
        y = Y0 + .03 + k * .07
        rib = st.ring('Rib', (x, y, z), (0, 1, 0), R, .0035, mat, segs=14)
        rib.parent = ob
        rib.matrix_parent_inverse = inv
    return ob


def concrete(st, top, frames, x0=-2.72, x1=-.32, wet=(1, 0.)):
    """Rising slab with a flat cut face at the front plane. top(f) -> z array over the X grid."""
    mat = st.mat('Fresh slab', 'A6A8A6', .8, texture='gunite', size=1.0, amount=.55, normal=.4)
    t, p = tree_of(mat)
    src = p.inputs['Base Color'].links[0].from_socket
    v = node(t, 'ShaderNodeValue', -700, 700)
    param(v.outputs[0], wet if isinstance(wet, list) else [wet])
    link(t, blend(t, src, '5E6466', v.outputs[0], -250, 600, 'MULTIPLY'), p, 'Base Color')
    X, Y = np.meshgrid(np.linspace(x0, x1, 97), np.linspace(FRONT, Y1, 24))
    ob = volume(st, 'Slab • cast', X, Y, np.full_like(X, GRAVEL_Z - .004), lambda f: top(f, X, Y), frames, [mat, mat])
    return ob, mat


def close(st, title, f0, f1, x=-1.5, push=0., start=0., rise=0.):
    """Section close-up. push/start move the camera toward the face; rise lifts the end view."""
    return cut(st, title, [(f0, (x + .05, -2.95 + start, -1.02), (x, -1.6, -1.24), 30 + start * 8),
                           (f1, (x + .02, -2.95 + push, -1.05 + rise), (x, -1.6, -1.25 + rise * .3), 30 + push * 8)], 3.5)


def wide(st, title, f0, f1):
    return cut(st, title, [(f0, (-1.0, -4.5, -.25), (-1.55, 0, -1.2), 27),
                           (f1, (-1.2, -4.2, -.35), (-1.55, 0, -1.22), 28)], 5.)
