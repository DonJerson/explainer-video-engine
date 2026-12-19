#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$DIR/env.sh"
exec "$EVE_MCP_VENV/bin/python" -I "$DIR/../projects/backyard pool/blender/inspect_pool.py" "$@"
