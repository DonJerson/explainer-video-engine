#!/bin/sh
# Start Blender with the MCP add-on listening on $BLENDER_MCP_HOST:$BLENDER_MCP_PORT
# (default 127.0.0.1:9877), using the isolated project prefs.
#
#   bridge.sh [file.blend]          headless (--background), blocks until Ctrl+C
#   bridge.sh --gui [file.blend]    Blender window; add-on autostarts the bridge
#
# Without a file, Blender opens its default startup scene; nothing is saved
# unless a tool saves it. Pass a copy, not a file someone has open.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HERE/env.sh"

if [ "${1:-}" = "--gui" ]; then
  shift
  # --online-mode only lifts Blender's gate on the add-on's socket; remote
  # extension repos are disabled in the isolated prefs by setup.sh.
  exec "$BLENDER_BIN" --online-mode "$@"
fi
exec "$BLENDER_BIN" --online-mode --background "$@" \
  --command blender_mcp --host "$BLENDER_MCP_HOST" --port "$BLENDER_MCP_PORT"
