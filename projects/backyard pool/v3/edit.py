"""V3 timeline from the measured narration (engine.episode.timeline): python v3/edit.py

Writes work/v3/edit.json and v3/blender/episode.json, then checks picture/word sync (script.SYNC).
"""
import sys

import script

sys.path.insert(0, str(script.ROOT.parents[1] / "blender"))
from engine.episode import timeline  # noqa: E402

MIN_FRAMES = {}  # scene id -> frames the animation needs
SHOTS = script.ROOT / "v3/blender/shots"


def plan():
    return timeline.plan(script, MIN_FRAMES)


def sync_report(items):
    return timeline.check_sync(items, timeline.resolve_sync(script.SYNC, SHOTS))


if __name__ == "__main__":
    items = plan()
    timeline.write(script, items, script.ROOT / "v3/blender/episode.json", "Concrete Boat V3")
    problems, lines = sync_report(items)
    print("\n".join(lines))
    if problems:
        raise SystemExit(f"{len(problems)} sync problem(s): fix the shot constant, the stand-in offset or the line")
