"""Size limits and top end-face flatness on simple turned parts."""

import math

from .design import Issue

# ISO 286 size steps through 120 mm. Deviations are in micrometres.
# Inclusive upper size, IT6, IT7, g upper deviation.
STEPS = (
    (3, 6, 10, -2),
    (6, 8, 12, -4),
    (10, 9, 15, -5),
    (18, 11, 18, -6),
    (30, 13, 21, -7),
    (50, 16, 25, -9),
    (80, 19, 30, -10),
    (120, 22, 35, -12),
)


def limits(nominal, zone):
    if not 1 <= nominal <= 120 or zone not in ("H7", "h6", "g6"):
        raise Issue("UNSUPPORTED_FEATURE", detail="ISO 286 subset 1-120 mm, H7 h6 g6")
    _, it6, it7, g = next(row for row in STEPS if nominal <= row[0])
    low, high = {"H7": (0, it7), "h6": (-it6, 0), "g6": (g - it6, g)}[zone]
    return dict(
        zone=zone,
        nominal_mm=nominal,
        lower_um=low,
        upper_um=high,
        min_mm=round(nominal + low / 1000, 3),
        max_mm=round(nominal + high / 1000, 3),
    )


def verify_geometry(obj, spec):
    box = obj.BoundingBox()
    cylinders = []
    planes = []
    for f in obj.Faces():
        if f.geomType() == "PLANE" and abs(f.normalAt().z) > 1 - 1e-9:
            planes.append(f.Center().z)
        elif f.geomType() == "CYLINDER":
            b = f.BoundingBox()
            if max(
                abs(b.center.x - box.center.x),
                abs(b.center.y - box.center.y),
                abs(b.zlen - box.zlen),
                abs(b.xlen - b.ylen),
            ) < 1e-5 and math.isclose(
                f.Area(), math.pi * b.xlen * box.zlen, rel_tol=1e-6
            ):
                cylinders.append(round(b.xlen, 6))
    if (
        len(cylinders) not in (1, 2)
        or len(planes) != 2
        or len(obj.Faces()) != len(cylinders) + 2
        or (spec.bore and len(cylinders) != 2)
    ):
        raise Issue(
            "UNSUPPORTED_FEATURE",
            detail="Precision drawing needs a straight Z cylinder or concentric sleeve",
        )
    result = dict(top_flatness_mm=spec.flatness_mm, top_z_mm=max(planes))
    if spec.bore:
        result["bore"] = limits(min(cylinders), spec.bore)
    if spec.shaft:
        result["shaft"] = limits(max(cylinders), spec.shaft)
    return result


def annotations(g, report, fx, fy, ty, a, c):
    p = report["precision"]
    k = g.k
    if a < 12 or a > 42:
        raise Issue("SHEET_OVERFLOW", detail="Insufficient space for precision symbols")
    # Flatness frame with arrow normal to the top surface.
    x = fx + a - 2
    y = fy + c
    g.poly([(x, y), (x, y + 6), (x + 9, y + 6)], "DIM")
    g.arrow(x, y, 0, 1)
    x += 9
    y += 6
    g.poly(
        [
            (x, y - 3.5),
            (x + 23, y - 3.5),
            (x + 23, y + 3.5),
            (x, y + 3.5),
            (x, y - 3.5),
        ],
        "DIM",
    )
    g.line(x + 8, y - 3.5, x + 8, y + 3.5, "DIM")
    g.poly(
        [
            (x + 1, y - 1.3),
            (x + 5.5, y - 1.3),
            (x + 7, y + 1.3),
            (x + 2.5, y + 1.3),
            (x + 1, y - 1.3),
        ],
        "DIM",
    )
    g.text(x + 15.5, y, f"{p['top_flatness_mm']:.3f}", 2.9)
    if "bore" in p:
        f = p["bore"]
        u = f["nominal_mm"] * k / 2
        g.dim(fx - u, fx + u, ty, ty + a + 7, f"Ø{f['nominal_mm']:g} {f['zone']}")
    for i, field in enumerate(("bore", "shaft")):
        if field in p:
            f = p[field]
            g.text(
                g.w - 53,
                55 + i * 6,
                f"{f['zone']}   {f['min_mm']:.3f} - {f['max_mm']:.3f} mm",
                2.7,
            )
