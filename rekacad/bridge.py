"""Local text-to-cad integration. Only the interactive CLI accepts arbitrary commands."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Literal

from pydantic import validate_call

from .design import Issue
from .service import digest, lookup


def executable(name="cad"):
    bindir = "Scripts" if os.name == "nt" else "bin"
    path = (
        Path(sys.prefix) / "ttc" / bindir / (name + (".exe" if os.name == "nt" else ""))
    )
    if not path.is_file():
        raise Issue(
            "ENGINE_MISSING",
            detail="Install the text-to-cad environment as in docs/engine.md",
        )
    return str(path)


def environment():
    return dict(os.environ, CAD_TELEMETRY="0", CAD_UPDATE_CHECK="0", PYTHONUTF8="1")


@validate_call(config={"strict": True, "allow_inf_nan": False})
def check_design(
    part_id: str,
    hash: str,
    process: Literal["printing", "cnc", "sheet", "molding", "interference"],
    material: str | None = None,
    thickness: float | None = None,
    technology: Literal["fdm", "sla", "sls", "mjf", "pbf"] | None = None,
    pull: Literal["x", "y", "z"] | None = None,
    tools: list[float] | None = None,
):
    folder, manifest = lookup(part_id, hash)
    path = folder / "model.step"
    allowed = {
        "printing": {"technology", "material"},
        "cnc": {"material", "tools"},
        "sheet": {"material", "thickness"},
        "molding": {"material", "pull"},
        "interference": set(),
    }
    options = {
        key: value
        for key, value in dict(
            material=material,
            technology=technology,
            thickness=thickness,
            pull=pull,
            tools=tools,
        ).items()
        if value is not None
    }
    if process not in allowed or not options.keys() <= allowed[process]:
        raise Issue("INPUT_REQUIRED", detail="Unexpected process or options")
    if tools is not None and (
        not 1 <= len(tools) <= 32 or not all(t > 0 for t in tools)
    ):
        raise Issue("INPUT_REQUIRED", detail="Positive tool diameters in mm")
    if thickness is not None and thickness <= 0:
        raise Issue("INPUT_REQUIRED", detail="Positive thickness in mm")
    args = (
        ["interference", str(path)]
        if process == "interference"
        else ["dfm", str(path), "--process", process]
    )
    for key, value in options.items():
        text = ",".join(map(str, value)) if key == "tools" else str(value)
        args.append(f"--{key}={text}")
    try:
        result = subprocess.run(
            [executable(), "step", *args, "--json"],
            capture_output=True,
            text=True,
            encoding="utf8",
            env=environment(),
            timeout=180,
        )
    except subprocess.TimeoutExpired:
        raise Issue("WORKER_TIMEOUT")
    try:
        report = json.loads(result.stdout)
    except ValueError:
        raise Issue("NOT_CHECKED", detail=result.stderr[-600:])
    if not isinstance(report, dict) or result.returncode not in (0, 1, 3):
        raise Issue("NOT_CHECKED", detail=result.stderr[-600:])
    checksum = manifest["checksums"]["model.step"]
    if digest(path.read_bytes()) != checksum:
        raise Issue("EXPORT_MISMATCH", file="model.step")
    report.pop("path", None)
    status = (
        "OK"
        if result.returncode == 0 and report.get("ok") is True
        else "FAILED"
        if result.returncode == 1
        else "NOT_CHECKED"
    )
    return dict(
        status=status,
        part_id=part_id,
        revision=manifest["revision"],
        hash=hash,
        step_sha256=checksum,
        process=process,
        options=options,
        report=report,
    )
