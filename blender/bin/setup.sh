#!/bin/sh
# Install (idempotently) the pinned Blender build, the official Blender Lab MCP
# server and its add-on into the user cache. No sudo, no system packages, no
# changes to ~/.config/blender. Requires curl, git, tar, sha256sum and uv.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HERE/env.sh"

mkdir -p "$EVE_CACHE"

# 1. Blender
if [ -x "$BLENDER_BIN" ]; then
  echo "Blender present: $BLENDER_BIN"
else
  tarball="blender-$EVE_BLENDER_VERSION-linux-x64.tar.xz"
  tmp=$(mktemp -d "$EVE_CACHE/dl.XXXXXX")
  trap 'rm -rf "$tmp"' EXIT
  echo "Downloading $tarball"
  curl -fL --retry 3 -o "$tmp/$tarball" "$EVE_BLENDER_MIRROR/Blender$EVE_BLENDER_SERIES/$tarball"
  echo "$EVE_BLENDER_SHA256  $tmp/$tarball" | sha256sum -c -
  mkdir -p "$EVE_CACHE/blender"
  tar -xJf "$tmp/$tarball" -C "$EVE_CACHE/blender"
  rm -rf "$tmp"
  trap - EXIT
fi
"$BLENDER_BIN" --version | head -1

# 2. MCP source at the pinned commit
if [ ! -d "$EVE_MCP_SRC/.git" ]; then
  git clone -q "$EVE_MCP_REPO" "$EVE_MCP_SRC"
fi
if [ "$(git -C "$EVE_MCP_SRC" rev-parse HEAD)" != "$EVE_MCP_REF" ]; then
  git -C "$EVE_MCP_SRC" fetch -q origin
  git -C "$EVE_MCP_SRC" -c advice.detachedHead=false checkout -q "$EVE_MCP_REF"
fi
echo "blender_mcp source: $(git -C "$EVE_MCP_SRC" describe --tags --always)"

# 3. MCP server (stdio) in its own venv
if [ ! -x "$EVE_MCP_VENV/bin/python" ]; then
  uv venv -q "$EVE_MCP_VENV"
fi
uv pip install -q --python "$EVE_MCP_VENV/bin/python" "$EVE_MCP_SRC/mcp"
echo "MCP server: $EVE_MCP_VENV/bin/blender-mcp"

# 4. Add-on, built from the same source, installed into the isolated user dir.
mkdir -p "$EVE_BLENDER_USER"
build=$(mktemp -d "$EVE_CACHE/addon.XXXXXX")
"$BLENDER_BIN" --factory-startup --command extension build \
  --source-dir="$EVE_MCP_SRC/addon/blender_mcp_addon" --output-dir="$build" >/dev/null
zip=$(ls "$build"/mcp-*.zip)
"$BLENDER_BIN" --background --factory-startup --command extension install-file \
  "$zip" --repo user_default --enable >/dev/null
rm -rf "$build"

# 5. Isolated preferences: bridge on loopback, remote extension repos off,
#    autostart on (only matters for the optional GUI launch).
"$BLENDER_BIN" --background --python-expr "
import bpy, os
p = bpy.context.preferences
for r in p.extensions.repos:
    if r.use_remote_url:
        r.enabled = False
a = p.addons['bl_ext.user_default.mcp'].preferences
a.host = os.environ['BLENDER_MCP_HOST']
a.port = int(os.environ['BLENDER_MCP_PORT'])
a.use_autostart = True
bpy.ops.wm.save_userpref()
print('prefs saved: mcp', a.host, a.port)
" 2>&1 | grep 'prefs saved' || { echo "failed to save isolated prefs" >&2; exit 1; }

echo "Setup OK. Isolated Blender user dir: $EVE_BLENDER_USER"
