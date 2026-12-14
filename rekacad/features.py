"""Sequential closed-schema CSG. Axes follow CadQuery's right-handed planes."""

import math

import cadquery as cq

from .design import (
    Circle,
    Drill,
    Finish,
    Grid,
    Issue,
    Loft,
    Rect,
    Shell,
    Slot,
    Sweep,
    Turn,
)


def instances(f):
    if isinstance(f, Loft):
        for i in range(f.copies):
            yield 0, 0, 360 * i / f.copies
        return
    if isinstance(f, (Sweep, Turn)):
        yield 0, 0, 0
        return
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


def sweep_path(f, points):
    if f.bend_radius is None:
        return cq.Wire.makePolygon(points)
    edges = []
    last = points[0]
    for i, (a, b, c) in enumerate(zip(points, points[1:], points[2:]), 1):
        incoming = (b - a).normalized()
        outgoing = (c - b).normalized()
        angle = incoming.getAngle(outgoing)
        trim = f.bend_radius * math.tan(angle / 2)
        if angle < 1e-6 or trim >= min((b - last).Length, (c - b).Length) - 1e-6:
            raise Issue("INVALID_BEND", feature=f.id, corner=i)
        start, end = b - incoming * trim, b + outgoing * trim
        edges.append(cq.Edge.makeLine(last, start))
        edges.append(cq.Edge.makeTangentArc(start, incoming, end))
        last = end
    edges.append(cq.Edge.makeLine(last, points[-1]))
    return cq.Wire.assembleEdges(edges)


def solid(f, dx=0, dy=0, angle=0):
    if isinstance(f, Loft):
        wires = [
            profile_wire(
                cq.Workplane("XY", origin=tuple(st.origin)).transformed(
                    rotate=(0, 0, st.angle)
                ),
                st.profile,
            )
            .wire()
            .val()
            for st in f.stations
        ]
        tool = cq.Solid.makeLoft(wires, ruled=f.ruled)
        return tool.rotate((0, 0, 0), (0, 0, 1), angle) if angle else tool
    if isinstance(f, Sweep):
        points = [cq.Vector(*p) for p in f.path]
        spine = sweep_path(f, points)
        plane = cq.Plane(points[0], normal=points[1] - points[0])
        section = cq.Workplane(plane).circle(f.diameter / 2)
        if f.wall:
            section = section.circle(f.diameter / 2 - f.wall)
        return section.sweep(spine, transition="right").val()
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
    return profile_wire(wp, f.profile).extrude(f.depth, taper=f.draft_deg).val()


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
            if isinstance(f, Shell):
                opening = cq.Workplane(obj=shape).faces(f.opening)
                if opening.size() != 1 or opening.val().geomType() != "PLANE":
                    raise Issue("AMBIGUOUS_OPENING", feature=f.id)
                shape = opening.shell(-f.thickness).val()
                count = 1
                if shape.Volume() >= before:
                    raise Issue("INVALID_SHELL", feature=f.id)
            elif isinstance(f, Finish):
                edges = cq.Workplane(obj=shape).edges(f.edges)
                count = edges.size()
                shape = getattr(edges, f.op)(f.size).val()
            else:
                adding = f.op in ("add", "revolve", "loft", "sweep")
                for offset in instances(f):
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
