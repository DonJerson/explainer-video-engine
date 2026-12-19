# Blender + MCP

For background rendering, see the [engine guide](engine/README.md) and [project index](../projects/README.md). The project launcher runs without the MCP bridge.

Agents drive Blender through the official [Blender Lab MCP server](https://projects.blender.org/lab/blender_mcp) ([documentation](https://www.blender.org/lab/mcp-server/)). The server has two parts:

```
MCP client ⇐ stdio ⇒ blender-mcp (Python) ⇐ TCP 127.0.0.1:9877 ⇒ MCP add-on inside Blender
```

The add-on runs any Python an agent sends, with full `bpy` access and no sandbox. Only point it at scenes you can afford to lose: a copy, or a new file.

## Versions

| Part | Version | Location |
| --- | --- | --- |
| Blender | 5.3.1 official linux-x64 build, SHA-256 checked | `~/.cache/explainer-video-engine/blender/` |
| MCP server and add-on | blender_mcp v1.0.3 (`2cea8d5`) | `~/.cache/explainer-video-engine/blender-mcp-venv`, `blender_mcp-src` |
| Blender preferences | Isolated, with the MCP add-on enabled and remote extension repositories turned off | `~/.cache/explainer-video-engine/blender-user` |

The pins live in [env.sh](env.sh). Nothing touches `~/.config/blender` or any other Blender install. Setup needs no sudo.

## Commands

Run these from the repository root. Without npm, run the matching script directly, for example `sh blender/bin/setup.sh`, `sh blender/bin/smoke-test.sh` or `sh blender/bin/bridge.sh`.

| Command | What it does |
| --- | --- |
| `npm run blender:setup` | Installs or repairs all of the above. Safe to run again. |
| `npm run blender:smoke` | End-to-end test. See below. |
| `npm run blender:bridge -- path/to/copy.blend` | Starts headless Blender serving that file on 127.0.0.1:9877. Stop it with Ctrl+C. |
| `sh blender/bin/bridge.sh --gui path/to/copy.blend` | Opens a Blender window with the isolated preferences. The add-on starts the bridge on its own. |

The smoke test saves a throwaway `.blend` to a temp directory and serves it with headless Blender on a random free loopback port. It checks that the socket is bound to loopback only, lists the 26 MCP tools, creates and reads back an object, runs a command-line tool against the saved file, renders a thumbnail and searches the bundled API docs. Then it stops Blender, confirms the port is closed and deletes the temp directory. It never connects to a Blender session that is already running.

## Using it from an agent

`.mcp.json` at the repository root registers the `blender` server for Claude Code sessions opened in this repository (Claude Code asks you to approve it once). Start a bridge first, then use the tools, for example `execute_blender_code`, `get_objects_summary` or `render_thumbnail_to_path`. To return data from `execute_blender_code`, assign a JSON-serializable dict to `result`.

Background mode has no UI context. Prefer the data API (`bpy.data`, `bmesh`) over `bpy.ops` calls that need an active object. Window screenshots and `jump_to_*` tools only work with `--gui`.

## Settings

Set these in the environment to override the defaults.

- `BLENDER_MCP_PORT` (default 9877). It stays off the add-on default of 9876 so it can't collide with a personal Blender session. If you change it for a GUI session, rerun setup so the saved preference matches.
- `BLENDER_MCP_HOST` (default 127.0.0.1). `bridge.sh` refuses any non-loopback address.
- `BLENDER_BIN`. Points the scripts at another Blender 5.1 or later. Rerun setup afterwards so the add-on is installed for that build.

`--online-mode` only lifts Blender's block on the add-on opening its local socket. Remote extension repositories stay off in the isolated preferences.
