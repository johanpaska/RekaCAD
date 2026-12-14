"""Review a host's transcription. No model can issue a confirmation via MCP."""

import io
import json
import secrets
import sys
from datetime import UTC, datetime
from pathlib import Path

from .design import Issue, describe_part, parse, reference
from .service import digest, read, root, safe, write


def image_info(files):
    from PIL import Image, ImageOps, UnidentifiedImageError

    if not 1 <= len(files) <= 4:
        raise Issue("INPUT_REQUIRED")
    results = {}
    for name, item in zip("ABCD", files):
        path = Path(item)
        if (
            path.is_absolute()
            or ".." in path.parts
            or not path.resolve().is_relative_to(Path.cwd())
            or not path.is_file()
        ):
            raise Issue("INVALID_PATH")
        with path.open("rb") as stream:
            data = stream.read(12_000_001)
        if len(data) > 12_000_000:
            raise Issue("INPUT_REQUIRED", detail="12 MB maximum")
        try:
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as img:
                if (
                    img.width * img.height > 24_000_000
                    or getattr(img, "n_frames", 1) != 1
                ):
                    raise Issue("INPUT_REQUIRED", detail="One frame, 24 MP maximum")
                clean = ImageOps.exif_transpose(img)
                clean.info.clear()
                results[name] = dict(
                    sha256=digest(data), width=clean.width, height=clean.height
                )
        except (Image.DecompressionBombError, UnidentifiedImageError, OSError):
            raise Issue("INPUT_REQUIRED", detail="Invalid JPEG or PNG")
    return dict(status="OK", images=results)


def review_spec(
    family: str, observations: list[dict], part_id: str, source_kind: str = "sketch"
):
    from .service import directory

    directory(part_id)
    if family in ("feature_part","assembly"):
        raise Issue(
            "UNSUPPORTED_FEATURE",
            detail="Feature trees currently require explicit text specifications",
        )
    if source_kind == "sketch":
        write(
            directory_for_review(part_id),
            {"status": "NEEDS_INPUT", "review_hash": None},
        )
    template = describe_part(family)["example"]
    if source_kind not in ("text", "sketch") or len(observations) > 150:
        raise Issue("INPUT_REQUIRED")
    required = {"units"}
    for group in ("base", "hub", "bore", "pattern"):
        required.update(
            group + "." + key for key in template.get(group, {}) if key != "id"
        )
    values = {}
    blockers = {}
    for o in observations:
        key = o["field"]
        if key not in required | {"total_height"}:
            raise Issue("UNSUPPORTED_FEATURE", field=key)
        value = o.get("value")
        if o["status"] == "confirmed" and o.get("source") and value is not None:
            blockers.pop(key, None)
            values[key] = value
        elif (
            o["status"] not in ("read", "derived")
            or value is None
            or (source_kind == "sketch" and not o.get("source"))
        ):
            blockers[key] = o["status"]
        elif key in values and values[key] != value:
            blockers[key] = "conflict"
        else:
            values[key] = value
    if "total_height" in values and "base.thickness" in values:
        h = round(values["total_height"] - values["base.thickness"], 6)
        if family == "mounting_plate":
            if h:
                blockers["total_height"] = "conflict"
        elif values.get("hub.height", h) != h or h <= 0:
            blockers["hub.height"] = "conflict"
        elif "hub.height" not in values:
            values["hub.height"] = h
            observations = [
                *observations,
                dict(
                    field="hub.height",
                    status="derived",
                    source="total_height - base.thickness",
                    value=h,
                ),
            ]
    for key in sorted(required - values.keys()):
        blockers.setdefault(key, "missing")
    if blockers:
        return dict(
            status="INPUT_REQUIRED",
            issues=blockers,
            table={
                k: values.get(k) if k not in blockers else None
                for k in sorted(required)
            },
        )
    spec = dict(
        schema_version="1.0",
        family=family,
        units=values["units"],
        revision="A",
        part_id=part_id,
    )
    for key in sorted(required - {"units"}):
        group, name = key.split(".")
        spec.setdefault(group, {})[name] = values[key]
    s = parse(spec)
    reference(s)
    spec = s.model_dump()
    key = digest([spec, observations])
    result = dict(
        status="AWAITING_CONFIRMATION" if source_kind == "sketch" else "OK",
        source_kind=source_kind,
        spec=spec,
        review_hash=key,
        observations=observations,
    )
    if source_kind == "sketch":
        folder = directory_for_review(s.part_id)
        write(folder, result)
    return result


def directory_for_review(part_id):
    return safe(root() / (".review-" + part_id + ".json"))


def confirm(part_id, review_hash):
    from .service import directory

    directory(part_id)
    review = read(directory_for_review(part_id))
    if review_hash != review["review_hash"] or review_hash != digest(
        [review["spec"], review["observations"]]
    ):
        raise Issue("CONFIRMATION_REQUIRED")
    if not sys.stdin.isatty():
        raise Issue("CONFIRMATION_REQUIRED")
    print(json.dumps(review, indent=2), file=sys.stderr)
    print("Periksa tabel. Ketik SETUJU untuk membuat draf ini.", file=sys.stderr)
    if input().strip() != "SETUJU":
        raise Issue("CONFIRMATION_REQUIRED")
    ref = secrets.token_hex(32)
    review.update(status="CONFIRMED", confirmed_at=datetime.now(UTC).isoformat())
    write(safe(root() / (".confirmed-" + ref)), review)
    return dict(status="CONFIRMED", confirmation_ref=ref)
