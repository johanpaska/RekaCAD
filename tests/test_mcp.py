import asyncio
import json
import subprocess
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_stdio(tmp_path):
    exe = str(Path(sys.executable).with_name("rekacad"))

    async def run():
        project = tmp_path / "folder with spaces"
        project.mkdir()
        async with stdio_client(
            StdioServerParameters(command=exe, args=["mcp"], cwd=str(project))
        ) as streams:
            async with ClientSession(*streams) as client:
                await client.initialize()
                assert "check_design" in {
                    t.name for t in (await client.list_tools()).tools
                }

                async def tool(name, **params):
                    reply = await client.call_tool(name, params)
                    assert not reply.isError, reply
                    return reply.structuredContent

                spec = (await tool("describe_part", family="mounting_plate"))["example"]
                result = await tool(
                    "review_spec",
                    family=spec["family"],
                    observations=[],
                    part_id="SKETCH-001",
                )
                assert result["status"] == "INPUT_REQUIRED"
                a = await tool("build_part", spec=spec, request_id="one")
                assert a["status"] == "DRAFT", a
                b = await tool(
                    "revise_part",
                    part_id="PL-001",
                    base_hash=a["hash"],
                    request_id="two",
                    patch=[dict(op="replace", path="/base/thickness", value=15)],
                )
                assert b["revision"] == "B"
                args = dict(part_id="PL-001", hash=b["hash"])
                inspect = await tool("inspect_part", **args)
                cli = subprocess.check_output(
                    [exe, "call", "inspect_part"],
                    cwd=project,
                    input=json.dumps(args),
                    text=True,
                )
                assert json.loads(cli) == inspect
                assert inspect["measured_mm"] == [180, 100, 15]
                assert (
                    len(
                        (await tool("export_package", formats=["step"], **args))[
                            "checksums"
                        ]
                    )
                    == 1
                )

    asyncio.run(run())
