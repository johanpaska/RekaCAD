"""Revision-pinned assemblies. All engineering checks use reloaded STEP solids."""

import csv
import json
import math
from collections import Counter
from importlib.metadata import version
from itertools import combinations

import cadquery as cq
import trimesh

from .design import Issue
from .kernel import export_ap242, preview, require
from .kinematics import placements, sweep_check


def bounds(body):
    b = body.BoundingBox()
    return [b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax]


def check_mesh_bounds(body, extents, measured):
    # A trimmed spline's OCCT box can enclose unused surface. Resolve disputed
    # extrema by measuring the solid to an external plane, still within 0.05 mm.
    for i, (expected, actual) in enumerate(zip(extents, measured, strict=True)):
        if abs(actual - expected) < 0.05:
            continue
        axis = i % 3
        sign = -1 if i < 3 else 1
        span = max(extents[j + 3] - extents[j] for j in range(3))
        center = [(extents[j] + extents[j + 3]) / 2 for j in range(3)]
        center[axis] = expected + sign * span
        normal = tuple(int(j == axis) for j in range(3))
        plane = cq.Face.makePlane(4 * span, 4 * span, tuple(center), normal)
        exact = center[axis] - sign * body.distance(plane)
        if not abs(actual - exact) < 0.05:
            return False
    return True


def pair_checks(bodies, minimum):
    gaps = {}
    problems = []
    for (a, left), (b, right) in combinations(bodies.items(), 2):
        d = left.distance(right)
        require(math.isfinite(d) and d >= 0, "minimum distance")
        volume = 0.0
        if d < 1e-6:
            common = left.intersect(right)
            require(common.isValid(), "intersection")
            volume = sum(abs(s.Volume()) for s in common.Solids())
        gaps[a + "/" + b] = d
        if volume > 1e-6 or d + 1e-6 < minimum:
            problems.append(dict(pair=[a, b], overlap_mm3=volume, gap_mm=d))
    if problems:
        raise Issue("ASSEMBLY_CONFLICT", required_mm=minimum, problems=problems)
    return gaps


def write_bom(s, sources, out):
    counts = Counter(c.hash for c in s.components)
    rows = []
    for pos, (key, qty) in enumerate(counts.items(), 1):
        names = [c.id for c in s.components if c.hash == key]
        rows.append(
            dict(item=pos, **sources[key], qty=qty, instances=" ".join(names), hash=key)
        )
    with (out / "bom.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def generate_assembly(s, out):
    sources = json.loads((out / "evidence.json").read_text(encoding="utf8"))["sources"]
    assy = cq.Assembly(name=s.part_id)
    originals = {}
    parts = {}
    for c in s.components:
        objects = cq.importers.importStep(str(out / (c.hash + ".step"))).vals()
        if len(objects) != 1 or len(objects[0].Solids()) != 1:
            raise Issue(
                "UNSUPPORTED_FEATURE", component=c.id, detail="One solid per source"
            )
        parts[c.id] = objects[0].Solids()[0]
    locations = placements(s, parts)
    for c in s.components:
        part = parts[c.id]
        loc = locations[c.id]
        originals[c.id] = part.moved(loc)
        assy.add(part, name=c.id, loc=loc, color=cq.Color(c.color))
    path = out / "model.step"
    export_ap242(assy, str(path))
    with path.open("rb") as f:
        require(
            b"AP242_MANAGED_MODEL_BASED_3D_ENGINEERING_MIM_LF" in f.read(4096), "AP242"
        )
    loaded = cq.Assembly.importStep(str(path))
    bodies = {node.name: node.toCompound() for node in loaded.children}
    require(
        loaded.name == s.part_id
        and len(loaded.children) == len(originals)
        and bodies.keys() == originals.keys(),
        "component IDs",
    )
    # Cache exact B-Rep bounds before OCCT attaches triangulation to faces.
    extents = {name: bounds(body) for name, body in bodies.items()}
    box = loaded.toCompound().BoundingBox()
    dims = [box.xlen, box.ylen, box.zlen]
    gaps = pair_checks(bodies, s.minimum_gap_mm)
    motion = sweep_check(s, bodies)
    scene = trimesh.Scene()
    entries = []
    for c in s.components:
        ref = originals[c.id]
        body = bodies[c.id]
        require(
            body.isValid()
            and len(body.Solids()) == 1
            and len(body.Faces()) == len(ref.Faces()),
            c.id + " topology",
        )
        require(
            math.isclose(ref.Volume(), body.Volume(), rel_tol=1e-5), c.id + " volume"
        )
        require(
            (ref.Center() - body.Center()).Length < 0.01
            and max(abs(a - b) for a, b in zip(bounds(body), bounds(ref))) < 0.01,
            c.id + " placement",
        )
        vertices, faces = body.tessellate(0.01, 0.06)
        mesh = trimesh.Trimesh(vertices=[v.toTuple() for v in vertices], faces=faces)
        require(mesh.is_volume, c.id + " mesh")
        mesh.apply_scale(0.001)
        mesh.visual.face_colors = list(bytes.fromhex(c.color[1:])) + [255]
        scene.add_geometry(mesh, node_name=c.id, geom_name=c.id)
        entries.append(
            dict(
                id=c.id,
                part_id=c.part_id,
                revision=sources[c.hash]["revision"],
                color=c.color,
                explode=c.explode,
                volume_mm3=body.Volume(),
                center_mm=body.Center().toTuple(),
                placement=locations[c.id].toTuple(),
                motion=motion if motion and c.id in motion["moving"] else None,
            )
        )
    scene.export(out / "model.glb")
    glb = trimesh.load_scene(out / "model.glb")
    require(set(glb.graph.nodes_geometry) == set(bodies), "GLB component IDs")
    for name, body in bodies.items():
        mesh = glb.geometry[name]
        require(
            mesh.is_volume
            and check_mesh_bounds(body, extents[name], mesh.bounds.flatten() * 1000),
            name + " GLB bounds",
        )
    bom = write_bom(s, sources, out)
    masses = [sources[c.hash]["mass_kg"] for c in s.components]
    preview(s, out, dims, s.title, f"{len(entries)} komponen", False, entries)
    return dict(
        kernel=version("cadquery-ocp"),
        cadquery=cq.__version__,
        solid_count=len(entries),
        step_schema="AP242_MANAGED_MODEL_BASED_3D_ENGINEERING_MIM_LF",
        mesh_closed=True,
        checks=dict(
            step_round_trip=True,
            component_ids=True,
            pairs_checked=len(gaps),
            minimum_gap_mm=s.minimum_gap_mm,
            placement_tolerance_mm=0.01,
            volume_relative_tolerance=1e-5,
            glb_bounds_tolerance_mm=0.05,
        ),
        size_mm=dims,
        measured_mm=dims,
        volume_mm3=sum(v.Volume() for v in bodies.values()),
        clearance_mm=gaps,
        centers_mm=[e["center_mm"] for e in entries],
        components=entries,
        motion=motion,
        mates=[m.model_dump() for m in s.mates],
        bom=bom,
        mass_kg=sum(masses) if None not in masses else None,
        issues=[],
    )
