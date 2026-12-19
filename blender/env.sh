# Shared settings for the Blender + MCP tooling. Source it; do not run it.
# Every value can be overridden from the environment before sourcing.

# Pinned official Blender build (linux-x64 tarball from download.blender.org mirrors).
: "${EVE_BLENDER_VERSION:=5.3.1}"
: "${EVE_BLENDER_SERIES:=5.3}"
: "${EVE_BLENDER_SHA256:=32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe}"
: "${EVE_BLENDER_MIRROR:=https://mirrors.ocf.berkeley.edu/blender/release}"

# Pinned official Blender Lab MCP (add-on + server), tag v1.0.3.
: "${EVE_MCP_REPO:=https://projects.blender.org/lab/blender_mcp.git}"
: "${EVE_MCP_REF:=2cea8d566dde07fbac28a61d698909d69724e853}"

# Everything installed lives outside the repo, in the user cache.
: "${EVE_CACHE:=${XDG_CACHE_HOME:-$HOME/.cache}/explainer-video-engine}"
: "${BLENDER_BIN:=$EVE_CACHE/blender/blender-$EVE_BLENDER_VERSION-linux-x64/blender}"
# Isolated Blender user dir (prefs, extensions). Never touches ~/.config/blender.
: "${EVE_BLENDER_USER:=$EVE_CACHE/blender-user}"
: "${EVE_MCP_SRC:=$EVE_CACHE/blender_mcp-src}"
: "${EVE_MCP_VENV:=$EVE_CACHE/blender-mcp-venv}"

# Bridge socket: loopback only. 9877 avoids the add-on default (9876) that a
# personal Blender session might already use.
: "${BLENDER_MCP_HOST:=127.0.0.1}"
: "${BLENDER_MCP_PORT:=9877}"

# Check the values before the installer, GUI, CLI or stdio server uses them.
case "$BLENDER_MCP_HOST" in
  127.0.0.1|localhost|::1) ;;
  *) echo "Refusing non-loopback BLENDER_MCP_HOST" >&2; exit 2 ;;
esac
case "$BLENDER_MCP_PORT" in
  ''|*[!0-9]*|??????*) echo "Expected a port from 1 through 65535" >&2; exit 2 ;;
esac
if [ "$BLENDER_MCP_PORT" -lt 1 ] || [ "$BLENDER_MCP_PORT" -gt 65535 ]; then
  echo "Expected a port from 1 through 65535" >&2
  exit 2
fi

export BLENDER_BIN BLENDER_MCP_HOST BLENDER_MCP_PORT
export BLENDER_USER_RESOURCES="$EVE_BLENDER_USER"
# The MCP server's *_for_cli tools spawn Blender through this variable.
export BLENDER_PATH="$BLENDER_BIN"
