"""Two disposable Blender profiles. Test local Blender Lab over stdio without touching a live session."""
import asyncio
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def ask(home, label, check_empty=False):
    params = StdioServerParameters(command=sys.executable, args=["-IB", str(ROOT / "Bureau/mcp.py")],
                                   env={"HOME": str(home), "PATH": "/usr/bin:/bin:/opt/homebrew/bin"})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name for t in (await session.list_tools()).tools}
            assert {"get_objects_summary", "execute_blender_code"} <= tools
            result = await session.call_tool("get_objects_summary", {})
            if check_empty:
                assert result.isError, "Unexpected connection between test profiles"
                return
            assert not result.isError and "Cube" in str(result.content), str(result.content)[:350]
            code = """
import bpy, ifcopenshell, ifctester, bonsai.tool, os
f = ifcopenshell.file(schema="IFC4")
f.create_entity("IfcProject", GlobalId=ifcopenshell.guid.new(), Name="Bureau QA")
g = ifcopenshell.file.from_string(f.to_string())
result = dict(profile=os.path.basename(os.environ["HOME"]), blender=bpy.app.version_string,
              ifc=ifcopenshell.version, project=g.by_type("IfcProject")[0].Name,
              units=bpy.context.scene.unit_settings.length_unit, device=bpy.context.scene.cycles.device,
              assets=[a.path for a in bpy.context.preferences.filepaths.asset_libraries],
              addons=[a.module for a in bpy.context.preferences.addons if a.module.startswith("bl_ext.user_default")])
"""
            result = await session.call_tool("execute_blender_code", {"code": code})
            assert not result.isError, str(result.content)
            data = result.structuredContent or json.loads(result.content[0].text)
            print("tools", len(tools), json.dumps(data, ensure_ascii=False), flush=True)
            data = data.get("result", data)
            assert data.pop("profile") == label
            assert data["project"] == "Bureau QA" and data["units"] == "MILLIMETERS"
            assert data["assets"] == [str(ROOT / "Assets")]
            assert len(data["addons"]) == 2
            return data


def main():
    with tempfile.TemporaryDirectory(prefix="buro-check-", dir="/private/tmp") as temp:
        states = []
        for label in ("profile-a", "profile-b"):
            home = Path(temp, label)
            home.mkdir(mode=0o700)
            server = subprocess.Popen([str(ROOT / "Bureau/blender"), "--buro-ai", "--background",
                                       "--command", "blender_mcp"], env={**os.environ, "HOME": str(home)})
            try:
                ipc = home / ".design-buro/blender.sock"
                for _ in range(600):
                    if ipc.is_socket() or server.poll() is not None:
                        break
                    time.sleep(0.1)
                assert ipc.is_socket(), f"Blender not ready. Exit {server.poll()}"
                assert ipc.stat().st_mode & 0o077 == 0
                states.append(asyncio.run(asyncio.wait_for(ask(home, label), 40)))
                if label == "profile-a":
                    asyncio.run(asyncio.wait_for(ask(Path(temp, "other"), "other", True), 20))
            finally:
                if server.poll() is None:
                    server.send_signal(signal.SIGINT)
                    try:
                        server.wait(6)
                    except subprocess.TimeoutExpired:
                        server.terminate()
                        server.wait(5)
        assert states[0] == states[1]
        print("PASS: Blender Lab + IFC4, two isolated profiles, no cross-session connection")


if __name__ == "__main__":
    main()
