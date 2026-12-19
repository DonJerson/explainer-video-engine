"""Shared setup for V3 shots: import the V1 pool modules and small animation helpers."""
from pathlib import Path
import sys

POOL = Path(__file__).resolve().parents[3] / "blender"
for p in (POOL / "shots", POOL):
    if str(p) not in sys.path:
        sys.path.insert(1, str(p))

import bpy  # noqa: E402


def shift_keys(df, objects=(), materials=(), extra=()):
    """Move every keyframe of these datablocks by df frames (reuse V1 actions at a new time)."""
    blocks = []
    for ob in objects:
        blocks.append(ob)
        if ob.data is not None:
            blocks.append(ob.data)
            if getattr(ob.data, "shape_keys", None):
                blocks.append(ob.data.shape_keys)
    for m in materials:
        blocks.append(m.node_tree)
    blocks += list(extra)
    seen = set()
    for b in blocks:
        ad = getattr(b, "animation_data", None)
        if not ad or not ad.action or ad.action.name in seen:
            continue
        seen.add(ad.action.name)
        from engine.animation import _fcurves
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.co.x += df
                kp.handle_left.x += df
                kp.handle_right.x += df
