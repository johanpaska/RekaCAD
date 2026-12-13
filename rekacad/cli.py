import inspect
import json
import shutil
import sys
from functools import wraps
from pathlib import Path

import typer

from . import service as api
from .design import describe_part
from .sketch import confirm, image_info, review_spec

app = typer.Typer(no_args_is_help=True, add_completion=False)
tools = {
    describe_part: "Get the schema and example for hub_flange, mounting_plate or feature_part (extrusions, cuts, patterns, drill, turn, edge finishes).",
    review_spec: "Check transcribed fields and request clarification or human confirmation. Each observation needs field, value, status, source.",
    api.build_part: "Generate a new draft A. For photo input set source_kind=sketch and supply the local confirmation_ref.",
    api.revise_part: "Apply numeric JSON Patch replace operations to the latest validated hash.",
    api.inspect_part: "Verify file digests and read back measured dimensions and warnings.",
    api.export_package: "Return validated relative paths for requested file extensions in an immutable draft.",
}


def emit(result):
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    if result["status"] not in {"OK", "DRAFT", "AWAITING_CONFIRMATION", "CONFIRMED"}:
        raise typer.Exit(1)


@app.command()
def call(tool: str, request: str = typer.Argument("-")):
    """Call one named tool with a JSON object on stdin or in a project file."""
    fn = next((f for f in tools if f.__name__ == tool), None)
    if fn is None:
        emit(dict(status="UNKNOWN_TOOL", tools=[f.__name__ for f in tools]))
    try:
        if request == "-":
            raw = sys.stdin.buffer.read(65537)
        else:
            path = Path(request)
            if (
                path.is_absolute()
                or ".." in path.parts
                or not path.resolve().is_relative_to(Path.cwd())
                or not path.is_file()
            ):
                emit(dict(status="INVALID_PATH"))
            with path.open("rb") as stream:
                raw = stream.read(65537)
        obj = json.loads(raw)
        if not isinstance(obj, dict) or len(raw) > 65536:
            raise ValueError()
    except (ValueError, RecursionError, OSError):
        emit(dict(status="INPUT_REQUIRED"))
    emit(api.invoke(fn, **obj))


@app.command()
def approve_sketch(part_id: str, review_hash: str):
    """Local human action only. No MCP equivalent."""
    emit(api.invoke(confirm, part_id=part_id, review_hash=review_hash))


@app.command()
def check_images(files: list[str]):
    """Check up to four local JPEG/PNG files without retaining images."""
    emit(api.invoke(image_info, files=files))


@app.command()
def doctor():
    from importlib.metadata import PackageNotFoundError, version

    missing = []
    versions = {}
    for pkg in (
        "cadquery",
        "cadquery-ocp",
        "trimesh",
        "ezdxf",
        "reportlab",
        "pydantic",
        "mcp",
        "typer",
        "filelock",
        "Pillow",
    ):
        try:
            versions[pkg] = version(pkg)
        except PackageNotFoundError:
            missing.append(pkg)
    result = api.invoke(
        lambda: dict(
            status="INPUT_REQUIRED" if missing else "OK",
            missing=missing,
            versions=versions,
            engine=api.ENGINE,
            platform=sys.platform,
            python=sys.version.split()[0],
            free_mb=shutil.disk_usage(api.root()).free // (1024**2),
        )
    )
    emit(result)


def adapter(fn):
    @wraps(fn)
    def wrapped(**params):
        return api.invoke(fn, **params)

    wrapped.__signature__ = inspect.signature(fn).replace(
        return_annotation=dict[str, object]
    )
    return wrapped


@app.command()
def mcp():
    """Start the local MCP server on stdin/stdout."""
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("RekaCAD")
    for fn, desc in tools.items():
        server.add_tool(adapter(fn), description=desc, structured_output=True)
    server.run(transport="stdio")


@app.command()
def import_step(file: str, part_id: str, size: str = "A3", third_angle: bool = False):
    """Read a trusted local single-solid STEP and create draft views."""
    emit(
        api.invoke(
            api.import_step,
            file=file,
            part_id=part_id,
            size=size,
            third_angle=third_angle,
        )
    )
