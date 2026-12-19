"""Reusable camera cuts, visibility, contact motion and curve access."""
from mathutils import Vector
from .render import camera
from .studio import place


def _fcurves(action):
    """F-curves of an action in both the legacy and the layered (4.4+) API."""
    if hasattr(action, 'fcurves') and len(getattr(action, 'fcurves', [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def fcurves(idblock):
    ad = idblock.animation_data
    return _fcurves(ad.action) if ad and ad.action else []


def cut(st, title, keys, fstop=4.5, focus=None):
    """Bind separate cameras at hard cuts, preserving blur within each shot."""
    first = not any(m.camera for m in st.scene.timeline_markers)
    prev = st.scene.camera
    cam = camera(st, keys, fstop, focus)
    cam.name = title
    cam.data.name = title
    cam.constraints[0].target.name = 'Aim • ' + title
    marker = st.scene.timeline_markers.new(title, frame=keys[0][0])
    marker.camera = cam
    if not first:
        st.scene.camera = prev
    return cam


def linear(ob, paths=None):
    for fc in fcurves(ob):
        if paths is None or fc.data_path in paths:
            for pt in fc.keyframe_points:
                pt.interpolation = 'LINEAR'


def visible(ob, start=None, end=None, children=False):
    """Show an object from start up to and including end."""
    keyed = []
    if start is not None:
        keyed.extend([(start-1, True), (start, False)])
    if end is not None:
        keyed.extend([(end, False), (end+1, True)])
    for item in [ob, *ob.children_recursive] if children else [ob]:
        for k, hidden in keyed:
            item.hide_render = hidden
            item.hide_viewport = hidden
            item.keyframe_insert('hide_render', frame=k)
            item.keyframe_insert('hide_viewport', frame=k)
    return ob


def affix(ob, frame, delta, travel=5):
    """Set an individual manufactured piece against its bed along the normal.

    Approach from free space. On contact it stops with zero overshoot.
    """
    pos = ob.location.copy()
    delta = Vector(delta)
    ob['seat'] = list(pos)
    ob['contact'] = float(frame)
    ob['approach'] = list(delta)
    visible(ob, frame-travel)
    place(ob, [(frame-travel, pos+delta), (frame-.95, pos+delta*.095), (frame, pos)])
    return ob


