"""Filtered water comes back: the return jets fire, the pool swirls and turns crystal blue.

Continues E08's last frame (the elevated wide of the running system). The cyan filtered-water
front reaches the side return exactly on the chime (21); every return fitting fires, curved
blue arrows show the circulation, the last algae and debris go, and the shot settles on the
clean, finished pool in its yard (pool-reference framing) with a happy duck.
"""
from math import sin, radians

import bpy
from mathutils import Vector

from engine.animation import cut, visible
from engine.studio import place, orient
from water import SURFACE, FRONT
from _care_kit import (E09_START, RETURNS, SIDE_RETURN, bob, circulation, clouds, debris, duck,
                       duck_spot, duck_yaw, jet_plume, plumbing_pieces, pool_water, swirl, yard)
import skimmer_filter as e08

LOOK = 'reference'
TIME = 'day'

LAST = 85
G0 = E09_START                        # care time of local frame 0
T0 = 143 + G0                         # E07-frame equivalent (ripple phase, algae drift)
CHIME = 21
MURK = [(1, e08.MURK[-1][1]), (CHIME, .58), (34, .3), (52, .05), (60, 0.), (LAST, 0.)]


def happy_duck(st):
    keys = []
    for f in [*range(1, LAST + 1, 3), LAST]:
        g = G0 + f
        yaw = duck_yaw(g)
        # A joyful pirouette when the clean water hits (chime) and settles facing the viewer.
        spin = 360. * max(0., min(1., (f - (CHIME + 6)) / 26.)) ** 1.4 if f > CHIME + 6 else 0.
        yaw = yaw * (1 - min(1., max(0., (f - CHIME) / 40.))) + spin
        keys.append((f, tuple(duck_spot(g)), yaw))
    root, body = duck(st, keys, wake_on=True)
    # E08's bob is indexed by E07 frames (k = care time + 143); keep the same phase.
    loc, rot = bob(range(T0, T0 + LAST + 8, 5), amp=.004)

    def hop(f):
        return .035 * max(0., sin((f - 33) / 14 * 3.1416)) if 33 <= f <= 47 else 0.
    place(body, [(k - T0, Vector(p) + Vector((0, 0, hop(k - T0)))) for k, p in loc] +
          [(f, Vector((0, 0, hop(f)))) for f in range(33, 48, 2)])
    orient(body, [(k - T0, r) for k, r in rot])
    # Wake rings only once the water is moving again.
    for ob in root.children:
        if ob.name.startswith('Wake'):
            visible(ob, CHIME + 4)
    return root


def boil(st, xy, f0):
    """Surface flow lines where a return jet pushes the water forward (-y)."""
    from _care_kit import glow_mat, set_interp
    mat = glow_mat(st, 'Jet • surface streak', 'E8FDFF', .55)
    x, y = xy
    for k, dx in enumerate((-.12, 0., .12)):
        line = st.tube('Jet streak', [(0, 0, 0), (0, -1, 0)], .006, mat, resolution=1)
        line.location = (x + dx * .7, y - .05, SURFACE + .012)
        line.rotation_euler.z = -dx * 1.6
        line.visible_shadow = False
        for f, s in [(f0 + k - 1, 1e-4), (f0 + k + 8, .7), (f0 + k + 30, .95), (60, .95), (70, 1e-4)]:
            line.scale = (1., s, 1.)
            line.keyframe_insert('scale', frame=f)


def build(st, shot):
    quartz, pad = yard(st, pad=True)
    clouds([(1, 13.12 + .021 * G0), (LAST, 13.12 + .021 * (G0 + LAST))])
    pool_water(st, [(1, SURFACE), (LAST, SURFACE)], MURK, LAST, quartz=quartz, t0=T0)
    e08.throat(st, LAST, G0)
    pieces = plumbing_pieces(st, pad)            # already installed in E08
    circulation(st, pad, G0 + 1, G0 + LAST)
    debris(st, G0 + 1, G0 + LAST)
    e08.algae_retreat(st, MURK, LAST, T0)
    e08.pump_motion(st, pad, LAST, G0, glyph=False)
    happy_duck(st)
    st.group('13  RETURN JETS')
    for i, (x, y, z) in enumerate(RETURNS):
        jet_plume(st, 'Return jet', (x, y - .06, z), (0, -1, .02), 1.3, CHIME - 1 + i * .6, seed=11 + i, rise=.12)
        boil(st, (x, y - .1), CHIME + 3 + i)
    # The side return, drawn on the section plane like the rest of the cutaway plumbing.
    jet_plume(st, 'Side return jet', (-2.985, FRONT - .035, SIDE_RETURN[2]), (1, 0, .06), 1.35,
              CHIME - 2.5, seed=19, count=11, spread=.12, side=(0, 0, 1), rise=.05)
    swirl(st, (-.05, -.02, SURFACE + .03), .78, 2.15, CHIME + 3, 64, turns_per_frame=-.0105, width=.17)
    cut(st, '01 • Clean water back', [
        (1, *e08.WIDE[1]),
        (16, (-.05, -8.3, 4.9), (-.2, .15, -.6), 26),
        (CHIME, (-.1, -7.9, 4.85), (-.22, .15, -.6), 26),
        (52, (-.05, -7.5, 4.6), (-.18, .15, -.65), 26),
        (LAST, *END)], 6.)


# The finished pool in its yard (pool-reference framing). E10 starts from this frame.
END = ((.9, -12.3, 4.4), (.9, -.45, -.35), 24)
