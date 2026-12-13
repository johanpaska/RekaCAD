"""XZ material cross-section with hatch lines clipped by OCCT."""

import math

import cadquery as cq

from .design import Issue


def cross_section(obj, y):
    bb = obj.BoundingBox()
    if not bb.ymin + 1e-6 < y < bb.ymax - 1e-6:
        raise Issue("INPUT_REQUIRED", detail="section_y must lie inside the part")
    result = cq.Workplane("XZ", origin=(0, y, 0)).newObject([obj]).section().val()
    if not result.Faces() or result.Area() <= 1e-6:
        raise Issue("ANNOTATION_AMBIGUOUS", detail="Empty section")
    return result


def hatch(g, section, x, z):
    bb = section.BoundingBox()
    step = math.sqrt(2) * 2.5 / g.k
    y = bb.center.y

    def xy(p):
        return x + (p.x - bb.center.x) * g.k, z + (p.z - bb.center.z) * g.k

    for i in range(
        math.floor((bb.zmin - bb.xmax) / step), math.ceil((bb.zmax - bb.xmin) / step)
    ):
        a, b = bb.xmin - 1, bb.xmax + 1
        ray = cq.Edge.makeLine((a, y, a + i * step), (b, y, b + i * step))
        for e in section.intersect(ray).Edges():
            g.line(*xy(e.startPoint()), *xy(e.endPoint()), "SECTION")


def cutting_plane(g, top, fx, ty, y):
    level = ty + (y - top.center.y) * g.k
    half = top.xlen * g.k / 2
    g.line(fx - half - 6, level, fx + half + 6, level, "CUT")
    for sign in (-1, 1):
        u = fx + sign * (half + 5)
        g.line(u, level, u, level - 6, "OUTLINE")
        g.arrow(u, level, 0, -1)
        g.text(u + 4 * sign, level - 4, "A", 3.5)
