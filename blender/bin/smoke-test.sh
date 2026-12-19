#!/bin/sh
# End-to-end check: start a headless Blender bridge on a throwaway scene,
# drive it through the MCP server over stdio, then shut everything down.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HERE/env.sh"
exec "$EVE_MCP_VENV/bin/python" -I "$HERE/tools/smoke_test.py" "$HERE"
