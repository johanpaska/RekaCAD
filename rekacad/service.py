"""Local project store. Publish only by renaming a completely checked directory."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

from filelock import FileLock, Timeout
from pydantic import ValidationError

from .design import ID, Assembly, Issue, parse, reference

ENGINE = version("rekacad")


def digest(data):
    if not isinstance(data, bytes):
        data = json.dumps(
            data, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    return hashlib.sha256(data).hexdigest()


def write(file, data):
    file.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def safe(path):
    if path.is_symlink():
        raise Issue("INVALID_PATH")
    return path


def root():
    dest = safe(Path.cwd() / "output")
    dest.mkdir(exist_ok=True)
    return dest


def invoke(fn, **kw):
    try:
        if len(json.dumps(kw, allow_nan=False)) > 65536:
            raise Issue("INPUT_REQUIRED", detail="64 KiB maximum")
        with FileLock(safe(root() / ".lock"), timeout=65):
            return fn(**kw)
    except Issue as exc:
        return exc.result
    except ValidationError as exc:
        return dict(
            status="INPUT_REQUIRED",
            issues=exc.errors(
                include_url=False, include_context=False, include_input=False
            ),
        )
    except Timeout:
        return dict(status="WORKER_TIMEOUT")
    except OSError as exc:
        return dict(status="IO_ERROR", detail=type(exc).__name__)
    except (
        ValueError,
        KeyError,
        IndexError,
        AttributeError,
        TypeError,
        RecursionError,
    ):
        return dict(status="INPUT_REQUIRED", detail="Invalid request")


def directory(part_id):
    if not re.fullmatch(ID, part_id) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", part_id
    ):
        raise Issue("INVALID_PATH")
    return safe(root() / part_id)


def history(part_id):
    parent = directory(part_id)
    if not parent.exists():
        return []
    paths = sorted(
        (p for p in parent.iterdir() if re.fullmatch("Rev-[A-Z]{1,3}", p.name)),
        key=lambda x: (len(x.name), x.name),
    )
    results = []
    for path in paths:
        safe(path)
        manifest = safe(path / "manifest.json")
        if (
            digest(manifest.read_bytes())
            != safe(path / "manifest.sha256").read_text().strip()
        ):
            raise Issue("EXPORT_MISMATCH", file="manifest.json")
        results.append((path, read(manifest)))
    return results


def verify(path, m):
    for name, sha in m["checksums"].items():
        if not re.fullmatch("[a-z]+[.][a-z0-9]+", name):
            raise Issue("INVALID_PATH")
        file = safe(path / name)
        if not file.is_file() or digest(file.read_bytes()) != sha:
            raise Issue("EXPORT_MISMATCH", file=name)


def response(path, m, formats=None):
    verify(path, m)
    files = m["checksums"]
    if formats is not None:
        if not formats or any(
            f not in {"step", "3mf", "stl", "glb", "html", "pdf", "dxf", "json", "csv"}
            for f in formats
        ):
            raise Issue("INPUT_REQUIRED", detail="formats")
        files = {k: v for k, v in files.items() if k.split(".")[-1] in formats}
        missing = set(formats) - {k.split(".")[-1] for k in files}
        if missing:
            raise Issue(
                "EXPORT_INCOMPLETE", missing=sorted(missing), issues=m["issues"]
            )
    return dict(
        **{
            k: m[k]
            for k in [
                "part_id",
                "revision",
                "hash",
                "status",
                "issues",
                "changes",
                "size_mm",
                "mass_kg",
            ]
        },
        paths=[
            str((path / k).relative_to(Path.cwd()))
            for k in [*files, "manifest.json", "manifest.sha256"]
        ],
        checksums=files,
    )


def replay(rows, request_id, key):
    if not re.fullmatch("[A-Za-z0-9_-]{1,80}", request_id):
        raise Issue("INPUT_REQUIRED", detail="request_id")
    for path, m in rows:
        if m["request_id"] == request_id:
            if m["request_hash"] != key:
                raise Issue("REVISION_CONFLICT", detail="request_id reused")
            return response(path, m)


def run_worker(tmp, spec, stl):
    try:
        proc = subprocess.run(
            [sys.executable, "-Im", "rekacad.worker"],
            input=json.dumps(dict(spec=spec, stl=stl)),
            text=True,
            cwd=tmp,
            capture_output=True,
            timeout=60,
            env=dict(
                os.environ,
                OPENBLAS_NUM_THREADS="1",
                OMP_NUM_THREADS="1",
                PYTHONDONTWRITEBYTECODE="1",
            ),
        )
    except subprocess.TimeoutExpired:
        raise Issue("WORKER_TIMEOUT")
    if proc.returncode:
        safe(root() / ".last-error.log").write_text(proc.stderr[-4000:])
        raise Issue("INVALID_SOLID", returncode=proc.returncode)
    report = read(tmp / "inspection.json")
    if "status" in report:
        raise Issue(**dict(code=report.pop("status"), **report))
    return report


def stage_parts(s, tmp):
    sources = {}
    for c in s.components:
        if c.hash in sources:
            if sources[c.hash]["part_id"] != c.part_id:
                raise Issue("REVISION_CONFLICT", component=c.id)
            continue
        folder, m = lookup(c.part_id, c.hash)
        data = (folder / "model.step").read_bytes()
        sha = digest(data)
        if sha != m["checksums"]["model.step"] or m["part_id"] != c.part_id:
            raise Issue("EXPORT_MISMATCH", component=c.id)
        sources[c.hash] = dict(
            part_id=c.part_id,
            revision=m["revision"],
            step_sha256=sha,
            mass_kg=m["mass_kg"],
        )
        (tmp / (c.hash + ".step")).write_bytes(data)
    return sources


def publish(s, request_id, key, evidence, stl, previous=None, source=None):
    spec = s.model_dump()
    reference(s)
    parent = directory(s.part_id)
    parent.mkdir(exist_ok=True)
    dest = safe(parent / ("Rev-" + s.revision))
    if dest.exists():
        raise Issue("REVISION_CONFLICT")
    with tempfile.TemporaryDirectory(dir=parent, prefix=".job-") as folder:
        tmp = Path(folder)
        if source is not None:
            (tmp / "model.step").write_bytes(source)
        if isinstance(s, Assembly):
            evidence["sources"] = stage_parts(s, tmp)
        write(tmp / "design.json", spec)
        write(tmp / "evidence.json", evidence)
        report = run_worker(tmp, spec, stl)
        if isinstance(s, Assembly):
            for sha in evidence["sources"]:
                (tmp / (sha + ".step")).unlink()
        changes = {}
        if previous:
            old = read(previous / "inspection.json")
            if "operations" in report or isinstance(s, Assembly):
                changes["parameters"] = evidence["patch"]
                changes["volume_mm3"] = dict(
                    before=old["volume_mm3"], after=report["volume_mm3"]
                )
            for field in ["clearance_mm", "centers_mm", "size_mm", "mass_kg"]:
                if old[field] != report[field] and not (
                    field == "mass_kg"
                    and old[field] is not None
                    and report[field] is not None
                    and abs(old[field] - report[field]) < 1e-9
                ):
                    changes[field] = dict(before=old[field], after=report[field])
        m = dict(
            part_id=s.part_id,
            revision=s.revision,
            status="DRAFT",
            engine=ENGINE,
            kernel=report["kernel"],
            hash=digest([spec, ENGINE, report["kernel"]]),
            request_id=request_id,
            request_hash=key,
            changes=changes,
            issues=report["issues"],
            size_mm=report["size_mm"],
            mass_kg=report["mass_kg"],
            checksums={p.name: digest(p.read_bytes()) for p in sorted(tmp.iterdir())},
        )
        write(tmp / "manifest.json", m)
        (tmp / "manifest.sha256").write_text(
            digest((tmp / "manifest.json").read_bytes()) + "\n"
        )
        verify(tmp, m)
        tmp.rename(dest)
    return response(dest, m)


def build_part(
    spec: dict,
    request_id: str,
    source_kind: str = "text",
    confirmation_ref: str | None = None,
    stl: bool = True,
):
    s = parse(spec)
    if s.revision != "A" or type(stl) != bool:
        raise Issue("INPUT_REQUIRED", detail="Start at revision A and use boolean stl")
    rows = history(s.part_id)
    key = digest([s.model_dump(), source_kind, stl])
    if cached := replay(rows, request_id, key):
        return cached
    if rows:
        raise Issue("REVISION_CONFLICT", latest=rows[-1][1]["hash"])
    evidence = dict(source_kind=source_kind)
    current = safe(root() / (".review-" + s.part_id + ".json"))
    if current.exists() and source_kind != "sketch":
        raise Issue("CONFIRMATION_REQUIRED")
    if source_kind == "sketch":
        if not confirmation_ref or not re.fullmatch("[a-f0-9]{64}", confirmation_ref):
            raise Issue("CONFIRMATION_REQUIRED")
        token = safe(root() / (".confirmed-" + confirmation_ref))
        if not token.is_file():
            raise Issue("CONFIRMATION_REQUIRED")
        evidence = read(token)
        if (
            not current.is_file()
            or read(current)["review_hash"] != evidence["review_hash"]
        ):
            raise Issue("CONFIRMATION_REQUIRED")
        if evidence["spec"] != s.model_dump() or evidence["review_hash"] != digest(
            [evidence["spec"], evidence["observations"]]
        ):
            raise Issue("CONFIRMATION_REQUIRED")
    elif source_kind != "text" or confirmation_ref:
        raise Issue("INPUT_REQUIRED")
    result = publish(s, request_id, key, evidence, stl)
    if source_kind == "sketch":
        token.unlink()
    return result


def next_rev(value):
    if not value:
        return "A"
    if value[-1] == "Z":
        return next_rev(value[:-1]) + "A"
    return value[:-1] + chr(ord(value[-1]) + 1)


def revise_part(part_id: str, base_hash: str, patch: list[dict], request_id: str):
    rows = history(part_id)
    key = digest([base_hash, patch])
    if cached := replay(rows, request_id, key):
        return cached
    if not rows or rows[-1][1]["hash"] != base_hash:
        raise Issue("REVISION_CONFLICT", latest=rows[-1][1]["hash"] if rows else None)
    path, m = rows[-1]
    verify(path, m)
    spec = read(path / "design.json")
    if spec["family"] == "step_input":
        raise Issue("UNSUPPORTED_FEATURE", detail="Imported STEP is read-only")
    if not 1 <= len(patch) <= 24:
        raise Issue("INPUT_REQUIRED")
    for op in patch:
        if spec["family"] == "assembly":
            match = re.fullmatch(
                r"/components/([A-Z][A-Z0-9_-]*)/(hash|origin|rotation|explode|color)",
                op.get("path", ""),
            )
            if not match or set(op) != {"op", "path", "value"} or op["op"] != "replace":
                raise Issue("INVALID_PATCH")
            target = next((c for c in spec["components"] if c["id"] == match[1]), None)
            if target is None:
                raise Issue("INVALID_PATCH")
            target[match[2]] = op["value"]
            continue
        if (
            spec["family"] == "feature_part"
            and set(op) == {"op", "path", "value"}
            and op["op"] == "replace"
        ):
            # Address the semantic feature ID, never its mutable list index.
            parts = op["path"].split("/")
            if (
                len(parts) < 4
                or parts[:2] != ["", "features"]
                or type(op["value"]) not in (int, float)
            ):
                raise Issue("INVALID_PATCH")
            target = next((f for f in spec["features"] if f["id"] == parts[2]), None)
            for name in parts[3:]:
                if (
                    isinstance(target, list)
                    and re.fullmatch("[0-9]{1,2}", name)
                    and int(name) < len(target)
                ):
                    name = int(name)
                elif not isinstance(target, dict) or name not in target:
                    raise Issue("INVALID_PATCH")
                parent, target = target, target[name]
            if type(target) not in (int, float):
                raise Issue("INVALID_PATCH")
            parent[name] = op["value"]
            continue
        if (
            set(op) != {"op", "path", "value"}
            or op["op"] != "replace"
            or not re.fullmatch(
                r"/(base|hub|bore|pattern)/(length|width|radius|diameter|thickness|height|count|pcd|offset_x|offset_y|start_deg)",
                op["path"],
            )
        ):
            raise Issue("INVALID_PATCH")
        _, group, name = op["path"].split("/")
        if name not in spec.get(group, {}):
            raise Issue("INVALID_PATCH")
        spec[group][name] = op["value"]
    spec["revision"] = next_rev(spec["revision"])
    return publish(
        parse(spec),
        request_id,
        key,
        dict(source_kind="revision", base_hash=base_hash, patch=patch),
        "model.stl" in m["checksums"],
        path,
    )


def lookup(part_id, hash):
    for path, m in history(part_id):
        if m["hash"] == hash:
            verify(path, m)
            return path, m
    raise Issue("REVISION_CONFLICT")


def inspect_part(part_id: str, hash: str, minimum_clearance_mm: float = 0):
    path, m = lookup(part_id, hash)
    report = read(path / "inspection.json")
    if minimum_clearance_mm < 0:
        raise Issue("INPUT_REQUIRED")
    return dict(
        status=m["status"],
        hash=hash,
        **report,
        warnings=[
            dict(feature=k, actual_mm=v, minimum_mm=minimum_clearance_mm)
            for k, v in report["clearance_mm"].items()
            if v < minimum_clearance_mm
        ],
    )


def export_package(part_id: str, hash: str, formats: list[str] | None = None):
    return response(*lookup(part_id, hash), formats)


def import_step(file, part_id, size, third_angle):
    from .design import ImportedPart

    path = Path(file)
    if (
        path.is_absolute()
        or ".." in path.parts
        or not path.resolve().is_relative_to(Path.cwd())
        or not path.is_file()
        or path.suffix.lower() not in (".step", ".stp")
    ):
        raise Issue("INVALID_PATH")
    with path.open("rb") as stream:
        source = stream.read(20_000_001)
    if len(source) > 20_000_000 or not source.lstrip().startswith(b"ISO-10303-21;"):
        raise Issue("INPUT_REQUIRED", detail="Expected STEP Part 21 up to 20 MB")
    s = ImportedPart(
        part_id=part_id,
        family="step_input",
        units="mm",
        schema_version="1.0",
        revision="A",
        source_sha256=digest(source),
        sheet=dict(
            size=size, projection="third_angle" if third_angle else "first_angle"
        ),
    )
    key = digest(s.model_dump())
    rows = history(part_id)
    if cached := replay(rows, "step-import", key):
        return cached
    if rows:
        raise Issue("REVISION_CONFLICT")
    return publish(
        s,
        "step-import",
        key,
        dict(source_kind="step", sha256=s.source_sha256),
        True,
        source=source,
    )
