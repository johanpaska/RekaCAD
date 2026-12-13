"""Sequential closed-schema CSG. Axes follow CadQuery's right-handed planes."""

import math

import cadquery as cq

from .design import Circle, Drill, Finish, Grid, Issue, Loft, Rect, Slot, Sweep, Turn


def instances(f):
    a = f.pattern
    if not a:
        yield 0, 0, 0
    elif isinstance(a, Grid):
        for i in range(a.nx):
            for j in range(a.ny):
                yield i * a.dx, j * a.dy, 0
    else:
        for i in range(a.count):
            deg = a.start_deg + 360 * i / a.count
            rad = math.radians(deg)
            yield a.radius * math.cos(rad), a.radius * math.sin(rad), deg


def solid(f, dx=0, dy=0, angle=0):
    if isinstance(f, Loft):
        wires = [
            profile_wire(cq.Workplane("XY", origin=tuple(st.origin)), st.profile)
            .wire()
            .val()
            for st in f.stations
        ]
        return cq.Solid.makeLoft(wires, ruled=f.ruled)
    if isinstance(f, Sweep):
        points = [cq.Vector(*p) for p in f.path]
        spine = cq.Wire.makePolygon(points)
        plane = cq.Plane(points[0], normal=points[1] - points[0])
        return (
            cq.Workplane(plane)
            .circle(f.diameter / 2)
            .sweep(spine, transition="right")
            .val()
        )
    if isinstance(f, Turn):
        plane = {"X": "XY", "Y": "YZ", "Z": "ZX"}[f.axis]
        return (
            cq.Workplane(plane, origin=tuple(f.origin))
            .polyline([tuple(p) for p in f.points])
            .close()
            .revolve(360, (0, 0), (1, 0))
            .val()
        )
    wp = (
        cq.Workplane(f.plane, origin=tuple(f.origin))
        .center(dx, dy)
        .transformed(rotate=(0, 0, f.angle + angle))
    )
    if isinstance(f, Drill):
        tool = wp.circle(f.diameter / 2).extrude(f.depth).val()
        if f.recess != "plain":
            direction = wp.plane.zDir * (1 if f.depth > 0 else -1)
            args = (f.recess_depth, wp.plane.origin, direction)
            recess = (
                cq.Solid.makeCylinder(f.mouth / 2, *args)
                if f.recess == "counterbore"
                else cq.Solid.makeCone(f.mouth / 2, f.diameter / 2, *args)
            )
            tool = tool.fuse(recess).clean()
        return tool
    return profile_wire(wp, f.profile).extrude(f.depth).val()


def profile_wire(wp, p):
    if isinstance(p, Rect):
        wp = wp.rect(p.width, p.height)
    elif isinstance(p, Circle):
        wp = wp.circle(p.diameter / 2)
    elif isinstance(p, Slot):
        wp = wp.slot2D(p.length, p.width)
    else:
        wp = wp.polyline([tuple(point) for point in p.points]).close()
    return wp


def build(s):
    shape = None
    log = {}
    for f in s.features:
        before = shape.Volume() if shape else 0
        try:
            count = 0
            if isinstance(f, Finish):
                edges = cq.Workplane(obj=shape).edges(f.edges)
                count = edges.size()
                shape = getattr(edges, f.op)(f.size).val()
            else:
                adding = f.op in ("add", "revolve", "loft", "sweep")
                for offset in (
                    [(0, 0, 0)] if isinstance(f, (Turn, Sweep, Loft)) else instances(f)
                ):
                    count += 1
                    tool = solid(f, *offset)
                    if (
                        not tool.isValid()
                        or len(tool.Solids()) != 1
                        or tool.Volume() <= 0
                    ):
                        raise Issue("INVALID_PROFILE", feature=f.id)
                    old = shape.Volume() if shape else 0
                    if shape is None:
                        shape = tool
                    else:
                        shape = (
                            shape.fuse(tool) if adding else shape.cut(tool)
                        ).clean()
                    if (shape.Volume() - old) * (1 if adding else -1) <= 1e-7:
                        raise Issue("NO_EFFECT", feature=f.id, instance=count)
                    if len(shape.Solids()) != 1:
                        raise Issue("DISCONNECTED_SOLID", feature=f.id, instance=count)
            if not shape.isValid() or len(shape.Solids()) != 1 or shape.Volume() <= 0:
                raise Issue("INVALID_SOLID", feature=f.id)
            shape = shape.Solids()[0]
            log[f.id] = dict(
                operation=f.op, count=count, volume_delta_mm3=shape.Volume() - before
            )
        except Issue:
            raise
        except Exception as exc:
            raise Issue(
                "FEATURE_FAILED", feature=f.id, reason=type(exc).__name__
            ) from exc
    box = shape.BoundingBox()
    return shape, dict(
        size_mm=[box.xlen, box.ylen, box.zlen],
        expected_volume_mm3=shape.Volume(),
        reference_method="pre-export B-Rep",
        operations=log,
        clearance_mm={},
        centers_mm=[],
    )
