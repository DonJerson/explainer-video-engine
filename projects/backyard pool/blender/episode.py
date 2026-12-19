"""Build and render one episode shot from projects/backyard pool/blender/shots/<module>.py.

    blender/bin/shot.sh E04-rebar_gunite --frames 1,90,200 --width 360 --samples 12
    blender/bin/shot.sh E04-rebar_gunite --save --build-only
    blender/bin/shot.sh E04-rebar_gunite --width 1080 --samples 26 --anim --save

A shot module (projects/backyard pool/blender/shots/<id>.py, id without the Exx- prefix) defines:

    LOOK = 'reference'            # reference | soft | cinema
    TIME = 'day'                  # day | golden | night | storm
    def build(st, shot):          # shot = this shot's entry from episode.json
        ...                       # world, lights, geometry, animation, camera

The runner owns render settings (engine.render.configure) and sets the frame range to
1..shot['frames'] before build() runs. GPU renders take a lock so parallel
agents queue on the single card instead of running out of VRAM.
"""
from pathlib import Path
import sys

POOL = Path(__file__).resolve().parent
sys.path.insert(0, str(POOL.parents[2] / 'blender'))
from engine.runner import main

if __name__ == '__main__':
    main(POOL, sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
