#!/bin/sh
# Assemble the full Concrete Boat episode (frames + captions + audio).
# See projects/backyard pool/blender/episode_finish.py for the options (--check, --allow-missing, --clean).
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
ROOT=$(CDPATH= cd -- "$DIR/.." && pwd)
PY="$ROOT/work/style-venv/bin/python"
if [ -x "$PY" ]; then
  exec "$PY" "$DIR/../projects/backyard pool/blender/episode_finish.py" "$@"
fi
# Fallback: the script declares its own pinned dependencies (PEP 723).
exec uv run --script "$DIR/../projects/backyard pool/blender/episode_finish.py" "$@"
