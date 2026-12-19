#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$DIR/env.sh"
exec "$BLENDER_BIN" --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$DIR/../projects/backyard pool/blender/library.py" -- "${1:-AUTO}"

