"""Blender + MCP smoke test. Run through blender/bin/smoke-test.sh.

Builds a disposable .blend in a temp dir, serves it with a headless Blender
bridge on a free loopback port, and drives it through the official
blender-mcp stdio server. Never connects to an already-running Blender.
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = sys.argv[1]
BLENDER = os.environ["BLENDER_BIN"]
HOST = "127.0.0.1"
EXPECTED_TOOLS = {
    "execute_blender_code", "execute_blender_code_for_cli", "get_objects_summary",
    "get_object_detail_summary", "get_blendfile_summary_datablocks",
    "render_thumbnail_to_path", "render_viewport_to_path", "search_api_docs",
    "search_manual_docs", "get_python_api_docs",
}


def free_port() -> int:
    with socket.socket() as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def listeners(port: int) -> list[str]:
    out = subprocess.run(["ss", "-Hltn", "sport = :{}".format(port)],
                         capture_output=True, text=True).stdout
    return [line.split()[3] for line in out.splitlines() if line.strip()]


def wait_port(port: int, proc: subprocess.Popen, timeout: float = 60) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError("Blender exited early: {}".format(proc.stdout.read()))
        try:
            socket.create_connection((HOST, port), 0.5).close()
            return
        except OSError:
            time.sleep(0.25)
    raise TimeoutError("bridge did not open {}:{}".format(HOST, port))


def payload(res) -> dict:
    if res.isError:
        raise RuntimeError(res.content[0].text if res.content else "tool error")
    if res.structuredContent is not None:
        data = res.structuredContent
        return data.get("result", data) if set(data) == {"result"} else data
    return json.loads(res.content[0].text)


def check(cond: bool, msg: str) -> None:
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        raise SystemExit(1)


async def drive(env: dict, tmp: str, blend: str) -> None:
    params = StdioServerParameters(command=os.path.join(HERE, "bin", "mcp-server.sh"), env=env)
    errlog = open(os.path.join(tmp, "mcp-server.log"), "w")
    async with stdio_client(params, errlog=errlog) as (r, w), ClientSession(r, w) as mcp:
        await mcp.initialize()
        tools = {t.name for t in (await mcp.list_tools()).tools}
        missing = EXPECTED_TOOLS - tools
        check(not missing, "{} MCP tools listed{}".format(len(tools), " (missing {})".format(missing) if missing else ""))

        info = payload(await mcp.call_tool("execute_blender_code", {"code": (
            "import bpy\n"
            "import bmesh\n"
            "me = bpy.data.meshes.new('EVE_SmokeCube')\n"
            "bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()\n"
            "ob = bpy.data.objects.new('EVE_SmokeCube', me); ob.location.z = 2\n"
            "bpy.context.scene.collection.objects.link(ob)\n"
            "bpy.ops.wm.save_mainfile()\n"
            "result = {'version': bpy.app.version_string, 'file': bpy.data.filepath,\n"
            "          'background': bpy.app.background,\n"
            "          'objects': sorted(o.name for o in bpy.context.scene.objects)}\n"
        )}))
        if info.get("status") == "error":
            raise RuntimeError(info.get("message"))
        info = info.get("result", info)
        print("     scene:", json.dumps(info))
        check(info["file"] == blend, "bridge serves the disposable file only")
        check("EVE_SmokeCube" in info["objects"], "execute_blender_code created an object")

        summary = json.dumps(payload(await mcp.call_tool("get_objects_summary", {})))
        check("EVE_SmokeCube" in summary, "get_objects_summary sees the new object")

        cli = json.dumps(payload(await mcp.call_tool("execute_blender_code_for_cli", {
            "blend_file": blend,
            "code": "import bpy\nresult = {'n': len(bpy.data.objects), 'has': 'EVE_SmokeCube' in bpy.data.objects}\n",
        })))
        check('"has": true' in cli, "execute_blender_code_for_cli reads the saved file")

        thumb = os.path.join(tmp, "thumb.png")
        res = await mcp.call_tool("render_thumbnail_to_path", {"output_path": thumb})
        # The add-on renders into Blender's own temp dir and returns that path.
        out = payload(res)
        out = out.get("result", out)
        made = out.get("filepath") or thumb
        ok = os.path.isfile(made) and os.path.getsize(made) > 0
        check(ok, "render_thumbnail_to_path wrote {} ({} bytes)".format(made, os.path.getsize(made) if ok else 0))

        docs = json.dumps(payload(await mcp.call_tool("search_api_docs", {"query": "Object.location"})))
        check("location" in docs, "search_api_docs answers from bundled docs")


def main() -> int:
    port = int(os.environ.get("SMOKE_PORT") or free_port())
    env = {**os.environ, "BLENDER_MCP_HOST": HOST, "BLENDER_MCP_PORT": str(port)}
    with tempfile.TemporaryDirectory(prefix="eve-blender-smoke-") as tmp:
        # Keep Blender's own temp files (renders, autosave) inside the throwaway dir;
        # a terminated Blender does not clean up its temp dir.
        env["TMPDIR"] = tmp
        blend = os.path.join(tmp, "smoke.blend")
        subprocess.run([BLENDER, "--background", "--factory-startup", "--python-expr",
                        "import bpy; bpy.ops.wm.save_as_mainfile(filepath={!r})".format(blend)],
                       check=True, capture_output=True, env=env)
        proc = subprocess.Popen([os.path.join(HERE, "bin", "bridge.sh"), blend],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        try:
            wait_port(port, proc)
            addrs = listeners(port)
            check(bool(addrs) and all(a.startswith(("127.", "[::1]")) for a in addrs),
                  "bridge listens on loopback only: {}".format(addrs))
            asyncio.run(drive(env, tmp, blend))
        finally:
            proc.terminate()
            try:
                proc.wait(15)
            except subprocess.TimeoutExpired:
                proc.kill()
        check(not listeners(port), "bridge stopped, port {} closed".format(port))
    print("SMOKE TEST OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
