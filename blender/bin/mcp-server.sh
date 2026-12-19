#!/bin/sh
# stdio MCP server (official blender-mcp) for MCP clients. Connects to the
# bridge started by bridge.sh. Referenced by the repo's .mcp.json.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HERE/env.sh"
exec "$EVE_MCP_VENV/bin/blender-mcp" "$@"
