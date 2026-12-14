import base64
import json
import math
import re
from importlib.metadata import version
from pathlib import Path

import cadquery as cq
import trimesh
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_Writer

from .design import FeaturePart, Flange, ImportedPart, Issue, reference


def require(ok, check):
    if not ok:
        raise Issue("EXPORT_MISMATCH", check=check)


def export_ap242(shape, path):
    # Constructing the writer initializes OCCT's process-wide STEP settings.
    STEPControl_Writer()
    key = "write.step.schema"
    previous = Interface_Static.CVal_s(key)
    try:
        require(Interface_Static.SetCVal_s(key, "AP242DIS"), "STEP schema")
        if isinstance(shape, cq.Assembly):
            shape.export(path, unit="MM", outputUnit="MM")
        else:
            shape.exportStep(path, unit="MM", outputUnit="MM")
    finally:
        Interface_Static.SetCVal_s(key, previous)


def generate(s, out, stl=False):
    custom = isinstance(s, (FeaturePart, ImportedPart))
    imported = isinstance(s, ImportedPart)
    if imported:
        try:
            objects = cq.importers.importStep(str(out / "model.step")).vals()
            shape = (
                objects[0] if len(objects) == 1 else cq.Compound.makeCompound(objects)
            )
            solids = shape.Solids()
            if not 1 <= len(solids) <= 100 or not all(
                body.isValid() and body.Volume() > 0 for body in solids
            ):
                raise Issue(
                    "INVALID_SOLID", detail="Expected 1 to 100 closed STEP solids"
                )
            if sum(len(body.Faces()) for body in solids) != len(shape.Faces()):
                raise Issue("INVALID_SOLID", detail="Mixed surfaces and solids")
            if len(shape.Faces()) > 1500:
                raise Issue("UNSUPPORTED_FEATURE", detail="1500 faces maximum")
            bb = shape.BoundingBox()
            ref = dict(
                size_mm=[bb.xlen, bb.ylen, bb.zlen],
                expected_volume_mm3=shape.Volume(),
                reference_method="import only",
                clearance_mm={},
                centers_mm=[],
            )
        except Issue:
            raise
        except Exception as exc:
            raise Issue("INVALID_SOLID", detail="STEP import failed") from exc
    elif custom:
        from .features import build

        shape, ref = build(s)
    else:
        ref = reference(s)
        b, p = s.base, s.pattern
        wp = cq.Workplane("XY")
        if isinstance(s, Flange):
            wp = (
                wp.circle(b.diameter / 2)
                .extrude(b.thickness)
                .faces(">Z")
                .workplane()
                .circle(s.hub.diameter / 2)
                .extrude(s.hub.height)
                .faces(">Z")
                .workplane()
                .hole(s.bore.diameter)
            )
        else:
            wp = (
                wp.rect(b.length, b.width, centered=False)
                .extrude(b.thickness)
                .edges("|Z")
                .fillet(b.radius)
            )
        shape = (
            wp.faces(">Z")
            .workplane()
            .pushPoints(ref["centers_mm"])
            .hole(p.diameter)
            .val()
        )
    count = len(shape.Solids())
    if not shape.isValid() or (not imported and count != 1):
        raise Issue("INVALID_SOLID")
    path = str(out / "model.step")
    if not imported:
        export_ap242(shape, path)
    with open(path, "rb") as stream:
        header = stream.read(65536).split(b"ENDSEC;")[0]
    schema = re.search(rb"FILE_SCHEMA\s*\(\s*\(\s*'([A-Za-z0-9_]+)", header, re.I)
    ref["step_schema"] = schema[1].decode() if schema else "UNKNOWN"
    if not imported:
        require(ref["step_schema"].startswith("AP242_"), "STEP AP242")
    ref["solid_count"] = count
    ref["body_volumes_mm3"] = [body.Volume() for body in shape.Solids()]
    step = shape if imported else cq.importers.importStep(path).val()
    box = step.BoundingBox()
    dims = [box.xlen, box.ylen, box.zlen]
    vol = step.Volume()
    require(step.isValid() and len(step.Solids()) == count and vol > 0, "solid")
    require(abs(vol / ref["expected_volume_mm3"] - 1) <= 0.0001, "volume")
    require(all(abs(a - b) <= 0.01 for a, b in zip(dims, ref["size_mm"])), "bounds")
    cylinders = [f for f in step.Faces() if f.geomType() == "CYLINDER"]
    features = {}

    def match(key, x, y, d, z0, z1):
        hits = []
        for face in cylinders:
            c = face.Center()
            bb = face.BoundingBox()
            if max(
                abs(c.x - x),
                abs(c.y - y),
                abs(bb.zmin - z0),
                abs(bb.zmax - z1),
                abs(bb.xlen - d),
                abs(bb.ylen - d),
            ) < 0.001 and math.isclose(
                face.Area(), math.pi * d * (z1 - z0), rel_tol=1e-6
            ):
                hits.append(dict(center=[c.x, c.y], diameter=bb.xlen, height=bb.zlen))
        require(len(hits) == 1, key)
        features[key] = hits[0]

    if custom:
        require(len(shape.Faces()) == len(step.Faces()), "face count")
        require((shape.Center() - step.Center()).Length < 0.01, "centroid")
        ref["surface_mm2"] = step.Area()
        ref["centroid_mm"] = step.Center().toTuple()
        ref["faces"] = len(step.Faces())
    else:
        for i, (x, y) in enumerate(ref["centers_mm"]):
            match(f"H1.{i + 1}", x, y, p.diameter, 0, b.thickness)
        if isinstance(s, Flange):
            match("BORE", 0, 0, s.bore.diameter, 0, dims[2])
            match("HUB", 0, 0, s.hub.diameter, b.thickness, dims[2])
            match("BASE", 0, 0, b.diameter, 0, b.thickness)
            if p.count % 2 == 0 and p.start_deg == 0:
                section = cq.Workplane("XZ").newObject([step]).section().val()
                expected = (
                    b.diameter - s.bore.diameter - 2 * p.diameter
                ) * b.thickness + (s.hub.diameter - s.bore.diameter) * s.hub.height
                require(
                    len(section.Faces()) == 4
                    and abs(section.Area() - expected) < 0.001,
                    "A-A section",
                )
                ref["section_area_mm2"] = section.Area()
        else:
            corners = [
                f
                for f in cylinders
                if abs(f.BoundingBox().xlen - b.radius) < 0.001
                and math.isclose(
                    f.Area(), math.pi * b.radius * b.thickness / 2, rel_tol=1e-6
                )
            ]
            require(len(corners) == 4, "fillets")
            features["R"] = corners[0].BoundingBox().xlen
    tmp = out / "model.stl"
    step.exportStl(str(tmp), tolerance=0.01, angularTolerance=0.05, parallel=False)
    mesh = trimesh.load_mesh(tmp)
    require(mesh.is_watertight, "STL")
    package = out / "model.3mf"
    mesh.export(package)
    restored = trimesh.load_mesh(package)
    require(restored.is_watertight and restored.is_winding_consistent, "3MF mesh")
    require(max(abs(restored.extents - dims)) < 0.05, "3MF units")
    require(math.isclose(restored.volume, mesh.volume, rel_tol=1e-5), "3MF volume")
    ref["mesh_triangles"] = len(mesh.faces)
    if not stl:
        tmp.unlink()
    mesh.apply_scale(0.001)
    glb = out / "model.glb"
    mesh.export(glb)
    bounds = trimesh.load_mesh(glb).extents * 1000
    require(max(abs(bounds - dims)) < 0.05, "GLB units")
    preview(
        s,
        out,
        dims,
        s.title
        if custom
        else "Flange bertingkat"
        if isinstance(s, Flange)
        else "Pelat pemasangan",
        f"STEP · {count} solid"
        if imported
        else f"{len(s.features)} fitur"
        if custom
        else f"{p.count} × Ø{p.diameter:g}",
        stl,
    )
    return dict(
        **ref,
        features_mm=features,
        measured_mm=dims,
        volume_mm3=vol,
        mass_kg=vol * s.material.density_kg_m3 / 1e9 if s.material else None,
        density_source=s.material.source if s.material else None,
        mesh_closed=True,
        cadquery=cq.__version__,
        kernel=version("cadquery-ocp"),
    )


def preview(s, out, dims, title, details, stl, entries=None):
    glb = out / "model.glb"
    assets = Path(__file__).parent
    html = (
        (assets / "viewer.html")
        .read_text(encoding="utf8")
        .replace("@PART", s.part_id)
        .replace("@REV", s.revision)
        .replace("@SIZE", " × ".join(f"{v:.3f}".rstrip("0").rstrip(".") for v in dims))
        .replace("@TYPE", title)
        .replace("@HOLES", details)
        .replace("@COMPONENTS", json.dumps(entries or []))
        .replace(
            "@FORMAT",
            '<a href="bom.csv" download>BOM</a>'
            if entries
            else '<a href="model.3mf" download>3MF</a>',
        )
        .replace("@DRAWING", "" if entries else "@DRAWING")
        .replace("@STL", '<a href="model.stl" download>STL</a>' if stl else "")
        .replace("@DATA", base64.b64encode(glb.read_bytes()).decode())
        .replace("@SCRIPT", (assets / "viewer.js").read_text(encoding="utf8"))
    )
    (out / "preview.html").write_text(html, encoding="utf8")
