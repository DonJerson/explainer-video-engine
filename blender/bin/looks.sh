#!/bin/sh
# Render each look from matching camera keys. The guide also works from the
# checked-in WebP stills for anyone without an installed copy of Blender.
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$DIR/../projects/backyard pool"
for look in reference soft cinema; do
  "$DIR/bin/pool.sh" --shot wide --time day --frame 132 --look "$look" \
    --width 720 --samples 32 --name "pool-$look" --out work/looks
  "$DIR/bin/pool.sh" --shot float --time day --frame 80 --look "$look" \
    --width 720 --samples 32 --name "duck-$look" --out work/looks
done
