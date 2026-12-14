"""Run a repeatable static study on a pinned STEP and compare size variants."""

import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import Field

from . import bridge, service
from .design import Dim, FeaturePart, Issue, Model, parse

Side = Literal["+X", "-X", "+Y", "-Y", "+Z", "-Z"]


class Variants(Model):
    feature: str
    dimension: Literal["depth", "width", "height", "diameter", "length"]
    values_mm: list[Dim] = Field(min_length=1, max_length=8)


class Study(Model):
    fixed: Side
    loaded: Side
    force_N: list[float] = Field(min_length=3, max_length=3)
    E_MPa: float = Field(gt=0)
    nu: float = Field(gt=-1, lt=0.5)
    yield_MPa: float = Field(gt=0)
    mesh_mm: Dim
    min_factor: float = Field(ge=1)
    max_displacement_mm: float = Field(gt=0)
    optimize: Variants | None = None


def run_solver(path, *args):
    try:
        proc = subprocess.run(
            [bridge.executable(), "step", "solve", str(path), "--json", *args],
            capture_output=True,
            encoding="utf8",
            env=bridge.environment(),
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        raise Issue("WORKER_TIMEOUT", stage="fea")
    try:
        result = json.loads(proc.stdout)
    except ValueError:
        raise Issue("NOT_CHECKED", detail=proc.stderr[-750:])
    if proc.returncode not in (0, 1) or not isinstance(result, dict):
        raise Issue("NOT_CHECKED", detail=proc.stderr[-750:])
    return result


def select_face(faces, side):
    i = "XYZ".index(side[1])
    sign = 1 if side[0] == "+" else -1
    matches = [
        f
        for f in faces
        if f["surface"] == "plane" and abs(f["normal"][i] - sign) < 1e-8
    ]
    if len(matches) != 1:
        raise Issue("AMBIGUOUS_FACE", side=side, count=len(matches))
    return matches[0]["ref"]


def solve(folder, case):
    path = folder / "model.step"
    doc = run_solver(path)
    if not doc.get("ok") or len(doc.get("parts", [])) != 1:
        raise Issue(
            "NOT_CHECKED", detail="Expected one part", reason=doc.get("summary")
        )
    fixed = select_face(doc["faces"], case.fixed)
    loaded = select_face(doc["faces"], case.loaded)
    job = dict(
        fixtures=[dict(type="fixed", faces=[fixed])],
        loads=[dict(type="force", faces=[loaded], vector_N=case.force_N)],
        material=dict(
            name="custom", E_MPa=case.E_MPa, nu=case.nu, yield_MPa=case.yield_MPa
        ),
        mesh=dict(size_mm=case.mesh_mm),
        margin=case.min_factor,
        checks=[
            dict(kind="stress"),
            dict(kind="displacement", limit_mm=case.max_displacement_mm),
        ],
    )
    service.write(folder / "load.json", job)
    result = run_solver(
        path, "--study", str(folder / "load.json"), "--out", str(folder / "fea")
    )
    m = result.get("measurements", {})
    fields = ("safety_factor", "max_von_mises_MPa", "max_displacement_mm")
    if not all(
        isinstance(m.get(k), (float, int)) and math.isfinite(m[k]) for k in fields
    ):
        raise Issue("NOT_CHECKED", detail=result.get("summary"))
    for name in (
        "result.json",
        "stress.png",
        "displacement.png",
        "result.glb",
        "result.vtu",
    ):
        if not (folder / "fea" / name).is_file():
            raise Issue("NOT_CHECKED", detail="Missing " + name)
    return dict(
        **{k: m[k] for k in fields},
        volume_mm3=doc["parts"][0]["volume_mm3"],
        step_sha256=service.digest(path.read_bytes()),
        folder=folder.name,
        feasible=result.get("ok") is True
        and m["safety_factor"] >= case.min_factor
        and m["max_displacement_mm"] <= case.max_displacement_mm,
    )


def analyze_part(part_id: str, hash: str, study: dict):
    case = Study.model_validate(study)
    if case.fixed == case.loaded or not any(case.force_N):
        raise Issue(
            "INPUT_REQUIRED", detail="Separate faces and nonzero force required"
        )
    path, m = service.lookup(part_id, hash)
    spec = service.read(path / "design.json")
    if service.read(path / "inspection.json").get("solid_count", 1) != 1:
        raise Issue("UNSUPPORTED_FEATURE", detail="Static study requires one solid")
    options = case.optimize
    parameter = None
    if options:
        if not isinstance(parse(spec), FeaturePart):
            raise Issue(
                "UNSUPPORTED_FEATURE", detail="Optimization requires feature_part"
            )
        target = next((f for f in spec["features"] if f["id"] == options.feature), {})
        dimension = options.dimension
        parent = target if dimension in target else target.get("profile", {})
        if type(parent.get(dimension)) not in (int, float) or parent[dimension] <= 0:
            raise Issue(
                "INPUT_REQUIRED",
                detail="Expected a positive feature or profile dimension",
            )
        parameter = (
            f"/features/{options.feature}/"
            + ("" if parent is target else "profile/")
            + dimension
        )
    key = service.digest(
        [hash, m["checksums"]["model.step"], case.model_dump(), service.ENGINE]
    )
    root = service.safe(service.root() / "studies")
    root.mkdir(exist_ok=True)
    dest = service.safe(root / key)
    if dest.exists():
        summary = service.read(dest / "summary.json")
        if service.digest(summary) != (dest / "summary.sha256").read_text():
            raise Issue("EXPORT_MISMATCH", file="summary.json")
        for file, sha in summary["checksums"].items():
            if (
                not (dest / file).resolve().is_relative_to(dest.resolve())
                or service.digest((dest / file).read_bytes()) != sha
            ):
                raise Issue("EXPORT_MISMATCH", file=file)
        return summary
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        base = Path(tmp)
        service.write(base / "study.json", case.model_dump())
        rows = []
        sizes = [parent[dimension]] if options else [None]
        if options:
            sizes.extend(v for v in sorted(set(options.values_mm)) if v != sizes[0])
        for index, value in enumerate(sizes):
            folder = base / f"case-{index}"
            folder.mkdir()
            if not index:
                data = (path / "model.step").read_bytes()
                if service.digest(data) != m["checksums"]["model.step"]:
                    raise Issue("EXPORT_MISMATCH", file="model.step")
                (folder / "model.step").write_bytes(data)
            else:
                parent[dimension] = value
                trial = parse(spec)
                service.run_worker(folder, trial.model_dump(), False)
            service.write(folder / "design.json", spec)
            rows.append(dict(value_mm=value, **solve(folder, case)))
        best = min(
            (r for r in rows if r["feasible"]),
            key=lambda r: r["volume_mm3"],
            default=None,
        )
        patch = []
        if best and options and best != rows[0]:
            patch = [dict(op="replace", path=parameter, value=best["value_mm"])]
        summary = dict(
            status="OK" if best else "NO_FEASIBLE_DESIGN",
            part_id=part_id,
            hash=hash,
            results=rows,
            selected=best,
            patch=patch,
            folder=str(dest.relative_to(Path.cwd())),
            checksums={
                str(f.relative_to(base)): service.digest(f.read_bytes())
                for f in base.rglob("*")
                if f.is_file()
            },
        )
        service.write(base / "summary.json", summary)
        (base / "summary.sha256").write_text(service.digest(summary))
        base.rename(dest)
    return summary
