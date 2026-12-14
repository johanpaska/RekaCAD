"""Orthographic drafting from reimported STEP using OCCT's exact HLR."""

import math

import cadquery as cq
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

from .design import (
    Circle,
    Drill,
    Finish,
    Grid,
    ImportedPart,
    Issue,
    Loft,
    Rect,
    Shell,
    Slot,
    Sweep,
    Turn,
)
from .drawing import Sheet, frame, num
from .precision import annotations, verify_geometry
from .section import cross_section, cutting_plane, hatch

views = {
    "DEPAN": ((0, -1, 0), (1, 0, 0)),
    "ATAS": ((0, 0, 1), (1, 0, 0)),
    "KANAN": ((1, 0, 0), (0, 1, 0)),
    "ISOMETRI": ((1, -1, 1), (1, 1, 0)),
}


def project(shape, name):
    normal, right = views[name]
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*normal), gp_Dir(*right))))
    algo.Update()
    algo.Hide()
    curves = HLRBRep_HLRToShape(algo)
    result = []
    for layer, groups in [
        ("HIDDEN", [curves.HCompound, curves.OutLineHCompound]),
        (
            "OUTLINE",
            [curves.VCompound, curves.OutLineVCompound, curves.Rg1LineVCompound],
        ),
    ]:
        if layer == "HIDDEN" and name == "ISOMETRI":
            continue
        for get in groups:
            c = get()
            if c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c, 1e-7)
            for e in cq.Shape(c).Edges():
                if e.Length() > 1e-6:
                    result.append((layer, e))
    if not result:
        raise Issue("EXPORT_MISMATCH", check=name)
    return result, cq.Compound.makeCompound([e for _, e in result]).BoundingBox()


def plot(g, data, cx, cy, iso):
    edges, box = data
    k = g.k

    def xy(pt):
        return (cx + (pt.x - box.center.x) * k, cy + (pt.y - box.center.y) * k)

    marks = set()
    for layer, e in edges:
        if e.geomType() == "LINE":
            g.line(*xy(e.startPoint()), *xy(e.endPoint()), layer)
        elif e.geomType() == "CIRCLE":
            center = e.arcCenter()
            x, y = xy(center)
            r = e.radius() * k
            if e.IsClosed() or abs(e.Length() / e.radius() - math.tau) < 1e-6:
                g.circle(x, y, r, layer)
                if layer == "OUTLINE" and not iso:
                    marks.add((round(x, 4), round(y, 4), round(r, 4)))
            else:

                def angle(p):
                    return (
                        math.degrees(math.atan2(p.y - center.y, p.x - center.x)) % 360
                    )

                a, b, m = map(angle, [e.startPoint(), e.endPoint(), e.positionAt(0.5)])
                if (m - a) % 360 > (b - a) % 360:
                    a, b = b, a
                attrs = g.style(layer)
                g.pdf.arc(x - r, y - r, x + r, y + r, a, (b - a) % 360)
                g.ms.add_arc((x / k, y / k), r / k, a, b, dxfattribs=attrs)
        else:
            pts, _ = e.sample(0.015 / k)
            poly = [xy(p) for p in pts]
            if e.IsClosed() and poly:
                poly.append(poly[0])
            g.poly(poly, layer)
    for x, y, r in sorted(marks):
        g.line(x - r - 1, y, x + r + 1, y, "CENTER")
        g.line(x, y - r - 1, x, y + r + 1, "CENTER")


def numbers(values):
    return " / ".join(num(v) for v in values)


def legend(f):
    if isinstance(f, Loft):
        rows = [f.op.upper() + "  /  XY" + (f"  x{f.copies} Z" if f.copies > 1 else "")]
        for st in f.stations:
            p = st.profile
            desc = (
                f"{num(p.width)} × {num(p.height)}"
                if isinstance(p, Rect)
                else "Ø" + num(p.diameter)
                if isinstance(p, Circle)
                else p.kind
            )
            rows.append(
                numbers(st.origin)
                + "   "
                + desc
                + (f"  {num(st.angle)} deg" if st.angle else "")
            )
        return rows
    if isinstance(f, Shell):
        return [f"SHELL {f.opening}  t={num(f.thickness)}"]
    if isinstance(f, Sweep):
        extra = []
        if f.bend_radius:
            extra.append("R " + num(f.bend_radius))
        if f.wall:
            extra.append("t " + num(f.wall))
        return (
            extra
            + [f.op.upper() + "   Ø" + num(f.diameter)]
            + [numbers(pt) for pt in f.path]
        )
    if isinstance(f, Finish):
        return [f"{f.op.upper()}  {num(f.size)}   {f.edges}"]
    if isinstance(f, Turn):
        rows = [
            f"{f.op.upper()}  {f.axis}    XYZ  {numbers(f.origin)}",
            "Stasiun / radius",
        ]
        rows.extend(
            "     ".join(numbers(pt) for pt in f.points[i : i + 3])
            for i in range(0, len(f.points), 3)
        )
        return rows
    if isinstance(f, Drill):
        a = f.pattern
        count = a.nx * a.ny if isinstance(a, Grid) else a.count if a else 1
        desc = f"{count} × Ø{num(f.diameter)}" if count > 1 else "Ø" + num(f.diameter)
    else:
        p = f.profile
        if isinstance(p, Rect):
            desc = f"{num(p.width)} × {num(p.height)}"
        elif isinstance(p, Circle):
            desc = "Ø" + num(p.diameter)
        elif isinstance(p, Slot):
            desc = f"SLOT  {num(p.length)} × {num(p.width)}"
        else:
            desc = "POLIGON"
        desc = ("TAMBAH  " if f.op == "add" else "POTONG  ") + desc
    rows = [
        desc + f"   {f.plane}  {num(f.depth)}",
        f"XYZ  {numbers(f.origin)}" + (f"    {num(f.angle)}°" if f.angle else ""),
    ]
    if isinstance(f, Drill):
        rows[0] = desc + "   Langkah bor " + num(abs(f.depth))
        rows[1] += "   " + ("+" if f.depth > 0 else "-") + f.plane
    if not isinstance(f, Drill) and f.draft_deg:
        rows.append(f"Draft {num(f.draft_deg)} deg")
    if not isinstance(f, Drill) and hasattr(f.profile, "points"):
        pts = f.profile.points
        rows.extend(
            "     ".join(numbers(p) for p in pts[i : i + 3])
            for i in range(0, len(pts), 3)
        )
    if isinstance(f, Drill) and f.recess != "plain":
        if f.recess == "countersink":
            angle = math.degrees(
                2 * math.atan((f.mouth - f.diameter) / (2 * f.recess_depth))
            )
            rows.append(f"CSK   Ø{num(f.mouth)} × {num(angle)}°")
        else:
            rows.append(f"CBORE  Ø{num(f.mouth)}   Kedalaman {num(f.recess_depth)}")
    if isinstance(f.pattern, Grid):
        a = f.pattern
        rows.append(f"Grid {a.nx} × {a.ny}   Langkah {numbers([a.dx, a.dy])}")
    elif f.pattern:
        a = f.pattern
        rows.append(f"{a.count} ×   PCD Ø{num(2 * a.radius)}   {num(a.start_deg)}°")
    return rows


def info(g, s, split, top):
    mid = (g.w - 10 + split) / 2
    g.line(split, 42, split, top, "FRAME")
    if isinstance(s, ImportedPart):
        g.text(mid, top - 7, "SUMBER  /  STEP", 3.2)
        for i, line in enumerate(
            [
                "Satu solid impor",
                "Dimensi keseluruhan saja",
                "Verifikasi fitur secara manual",
                "SHA-256  " + s.source_sha256[:16],
            ]
        ):
            g.text(mid, top - 17 - i * 6, line, 2.7)
        return False
    g.text(mid, top - 6, "FITUR  /  PARAMETER MODEL", 3)
    g.text(mid, top - 12, "XYZ global   ·   mm", 2.5)
    y = top - 17
    for f in s.features:
        lines = legend(f)
        if y - 5 * len(lines) - 4 < 52:
            g.text(mid, 47, "Rincian lengkap di design.json", 2.6)
            return False
        g.line(split, y, g.w - 10, y, "DIM")
        y -= 5
        g.text(mid, y, f.id, 2.8)
        for line in lines:
            y -= 4.6
            g.text(mid, y, line, 3.2)
        y -= 3
    return True


def general(s, out, report):
    obj = cq.importers.importStep(str(out / "model.step")).val()
    if s.sheet.precision:
        report["precision"] = verify_geometry(obj, s.sheet.precision)
        if s.sheet.size != "A3":
            raise Issue("SHEET_OVERFLOW", detail="Precision layout requires A3")
    sy = s.sheet.section_y
    section = cross_section(obj, sy) if sy is not None else None
    data = {
        name: project(obj, name) for name in views if not section or name != "ISOMETRI"
    }
    if section:
        data["A-A"] = project(section, "DEPAN")
        report["section_area_mm2"] = section.Area()
    w, h = (420, 297) if s.sheet.size == "A3" else (297, 210)
    split = w - (96 if w == 420 else 78)
    first = s.sheet.projection == "first_angle"
    width = (split - 20) / 2
    height = (h - 52) / 2
    dx, dy, dz = report["measured_mm"]
    expected = {"DEPAN": (dx, dz), "KANAN": (dy, dz), "ATAS": (dx, dy)}
    report["views"] = {}
    for name, (edges, bb) in data.items():
        if (
            name in expected
            and max(abs(bb.xlen - expected[name][0]), abs(bb.ylen - expected[name][1]))
            > 0.01
        ):
            raise Issue("EXPORT_MISMATCH", check="projection " + name)
        report["views"][name] = dict(
            width=bb.xlen,
            height=bb.ylen,
            hidden=sum(layer == "HIDDEN" for layer, e in edges),
        )
    for factor in [1, 2, 5, 10, 20, 50, 100]:
        if all(
            bb.xlen / factor < width - 32 and bb.ylen / factor < height - 30
            for _, bb in data.values()
        ):
            break
    else:
        raise Issue("SHEET_OVERFLOW")
    g = Sheet(out, 1 / factor, w, h)
    frame(g, s, factor)
    report["feature_table_complete"] = info(g, s, split, h - 10)
    report["dimension_scope"] = (
        "Overall envelope only"
        if isinstance(s, ImportedPart)
        else "Overall envelope and nominal feature schedule. Check feature locations before production."
    )
    left, right = 20 + width / 2, 20 + width * 1.5
    low, high = 42 + height / 2, 42 + height * 1.5
    fx, fy = (right, high) if first else (left, low)
    sx, ty = (left, low) if first else (right, high)
    for name, x, y in [
        ("DEPAN", fx, fy),
        ("ATAS", fx, ty),
        ("KANAN", sx, fy),
        ("A-A" if section else "ISOMETRI", sx, ty),
    ]:
        if name == "A-A":
            hatch(g, section, x, y)
            cutting_plane(g, data["ATAS"][1], fx, ty, sy)
        plot(g, data[name], x, y, name == "ISOMETRI")
        g.text(
            x,
            y - height / 2 + 5,
            "PENAMPANG A-A"
            if name == "A-A"
            else name
            if name != "ISOMETRI"
            else "ISOMETRI   /   ILUSTRASI",
            2.7,
        )
    a, b, c = dx / factor / 2, dy / factor / 2, dz / factor / 2
    if s.sheet.precision:
        annotations(g, report, fx, fy, ty, a, c)
        g.dim(
            fx - a,
            fx + a,
            fy - c,
            fy - c - 8,
            "Ø"
            + num(dx)
            + (" " + s.sheet.precision.shaft if s.sheet.precision.shaft else ""),
        )
    else:
        g.dim(fx - a, fx + a, fy + c, fy + c + 7, num(dx))
    g.dim(fy - c, fy + c, fx - a, fx - a - 8, num(dz), True)
    if not s.sheet.precision:
        g.dim(sx - b, sx + b, fy + c, fy + c + 7, num(dy))
    if not isinstance(s, ImportedPart):
        drill_positions(g, s, data, fx, ty, report)
    g.save(min_dimensions=2 if s.sheet.precision and not s.sheet.precision.bore else 3)
    return factor


def drill_positions(g, s, data, x, y, report):
    """Only dimension a drill group if every visible center and diameter matches."""
    from .features import instances

    edges, bb = data["ATAS"]
    circles = []
    for layer, e in edges:
        if layer == "OUTLINE" and e.geomType() == "CIRCLE" and e.IsClosed():
            c = e.arcCenter()
            circles.append((c.x, c.y, 2 * e.radius()))
    report["drill_groups"] = {}
    leader_used = False
    for f in s.features:
        if not isinstance(f, Drill):
            continue
        group = report["drill_groups"][f.id] = {"verified_top_rims": False}
        if f.plane != "XY" or f.depth >= 0:
            continue
        centers = [(f.origin[0] + a, f.origin[1] + b) for a, b, _ in instances(f)]
        sizes = [f.diameter] + ([f.mouth] if f.mouth else [])
        if not all(
            any(math.dist((u, v, d), c) < 0.005 for c in circles)
            for u, v in centers
            for d in sizes
        ):
            continue
        group.update(verified_top_rims=True, centers_mm=centers)
        if not leader_used and len(centers) > 1:
            u, v = max(centers, key=lambda pt: (pt[0], -pt[1]))
            a, b = x + (u - bb.center.x) * g.k, y + (v - bb.center.y) * g.k
            end = x + 8
            level = y - bb.ylen * g.k / 2 - 10
            radius = max(sizes) * g.k / 2
            length = math.hypot(end - a, level - b)
            if length > radius + 2:
                g.lead(
                    a + (end - a) * radius / length,
                    b + (level - b) * radius / length,
                    end,
                    level,
                    f"{len(centers)} × Ø{num(max(sizes))}   {f.id}",
                )
                leader_used = True
        if len(centers) < 2 or "pitch_dimensions" in report:
            continue
        if isinstance(f.pattern, Grid):
            pitch = []
            for vertical, delta in [(False, f.pattern.dx), (True, f.pattern.dy)]:
                if (f.pattern.ny if vertical else f.pattern.nx) < 2 or abs(
                    delta
                ) * g.k < 16:
                    continue
                start = (y if vertical else x) + (
                    f.origin[int(vertical)] - (bb.center.y if vertical else bb.center.x)
                ) * g.k
                a, b = sorted((start, start + delta * g.k))
                edge = (
                    x + (min(u for u, v in centers) - bb.center.x) * g.k
                    if vertical
                    else y + (max(v for u, v in centers) - bb.center.y) * g.k
                )
                pos = (
                    x - bb.xlen * g.k / 2 - 12
                    if vertical
                    else y + bb.ylen * g.k / 2 + 7
                )
                g.dim(a, b, edge, pos, num(abs(delta)), vertical)
                pitch.append(abs(delta))
            if pitch:
                report["pitch_dimensions"] = pitch
        elif f.pattern:
            radius = f.pattern.radius * g.k
            u = x + (f.origin[0] - bb.center.x) * g.k
            v = y + (f.origin[1] - bb.center.y) * g.k
            g.circle(u, v, radius, "CENTER")
            report["pitch_dimensions"] = [2 * f.pattern.radius]
