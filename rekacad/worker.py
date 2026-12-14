"""Isolate native kernel failures from the MCP transport."""

import json
import sys
from pathlib import Path

from .design import Assembly, FeaturePart, ImportedPart, Issue, parse


def run():
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (2**31, 2**31))
    from .drawing import draw
    from .kernel import generate

    job = json.load(sys.stdin)
    s = (
        ImportedPart.model_validate(job["spec"])
        if job["spec"]["family"] == "step_input"
        else parse(job["spec"])
    )
    out = Path.cwd()
    if isinstance(s, Assembly):
        from .assembly import generate_assembly

        return generate_assembly(s, out)
    report = generate(s, out, job["stl"])
    try:
        if report["solid_count"] > 1:
            raise Issue("MULTIBODY_DRAWING_UNSUPPORTED")
        if isinstance(s, (FeaturePart, ImportedPart)):
            from .projection import general

            factor = general(s, out, report)
        else:
            factor = draw(s, out)
        report["scale"] = f"1:{factor}"
        report["issues"] = []
        report["drawing_review"] = dict(
            status="DRAFT",
            standard_conformity="NOT_VERIFIED",
            missing_fields=[
                field
                for field in (
                    "owner",
                    "author",
                    "checker",
                    "date",
                    "material_name",
                    "tolerance",
                )
                if getattr(s.sheet, field) == "-"
            ],
            requires_manual_review=[
                "dimension completeness",
                "fit and tolerances",
                "line and text interference",
                "printed scale",
            ],
        )
    except Issue as exc:
        if exc.result["status"] not in (
            "SHEET_OVERFLOW",
            "ANNOTATION_AMBIGUOUS",
            "MULTIBODY_DRAWING_UNSUPPORTED",
        ):
            raise
        for ext in ["pdf", "dxf"]:
            (out / f"drawing.{ext}").unlink(missing_ok=True)
        report["issues"] = [exc.result]
    preview = out / "preview.html"
    links = (
        '<a href="drawing.pdf">PDF</a><a href="drawing.dxf" download>DXF</a>'
        if not report["issues"]
        else ""
    )
    preview.write_text(
        preview.read_text(encoding="utf8").replace("@DRAWING", links), encoding="utf8"
    )
    return report


if __name__ == "__main__":
    try:
        result = run()
    except Issue as exc:
        result = exc.result
    Path("inspection.json").write_text(json.dumps(result, indent=2))
