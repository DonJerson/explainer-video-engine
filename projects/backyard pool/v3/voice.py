"""Synthesize the V3 narration (engine.episode.voice): python v3/voice.py"""
import sys

import script

sys.path.insert(0, str(script.ROOT.parents[1] / "blender"))
from engine.episode.voice import synthesize  # noqa: E402

if __name__ == "__main__":
    synthesize(script)
