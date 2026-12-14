"""Rigid centered face mates and conservative clearance bounds in world mm."""

import math

import cadquery as cq

from .design import Issue


def direction(side):
    return cq.Vector(*[int(c == side[-1]) for c in "XYZ"]) * (
        -1 if side.startswith("-") else 1
    )


def frame(body, side, reverse=False):
    n = direction(side)
    matches = [
        f
        for f in body.Faces()
        if f.geomType() == "PLANE" and f.normalAt().dot(n) > 1 - 1e-9
    ]
    if len(matches) != 1:
        raise Issue("AMBIGUOUS_MATE", face=side, count=len(matches))
    x = cq.Vector(0, 1, 0) if side.endswith("X") else cq.Vector(1, 0, 0)
    return cq.Plane(matches[0].Center(), x, n * (-1 if reverse else 1)).location


def placements(s, parts):
    pending = {m.child: m for m in s.mates}
    locations = {
        c.id: cq.Location(tuple(c.origin), tuple(c.rotation))
        for c in s.components
        if c.id not in pending
    }
    while pending:
        child = next((key for key, m in pending.items() if m.parent in locations), None)
        if child is None:
            raise Issue("MATE_CYCLE", components=list(pending))
        m = pending.pop(child)
        parent = locations[m.parent] * frame(parts[m.parent], m.parent_face)
        local = frame(parts[child], m.child_face, True)
        offset = cq.Location(0, 0, m.gap_mm, 0, 0, m.twist_deg)
        locations[child] = parent * offset * local.inverse
    return locations


def sweep_check(s, bodies):
    motion = s.motion
    if not motion:
        return None
    moving = {motion.component}
    for _ in s.mates:
        moving.update(m.child for m in s.mates if m.parent in moving)
    fixed = [b for name, b in bodies.items() if name not in moving]
    if not fixed:
        raise Issue("INVALID_MOTION", detail="Need a stationary component")
    obstacle = cq.Compound.makeCompound(fixed)
    mobile = cq.Compound.makeCompound([bodies[k] for k in sorted(moving)])
    pivot = cq.Vector(*motion.pivot)
    travel = cq.Vector(*motion.travel)
    end = pivot + direction(motion.axis)
    box = mobile.BoundingBox()
    radius = (box.center - pivot).Length + box.DiagonalLength / 2
    speed = travel.Length + radius * abs(math.radians(motion.angle_deg))
    stack = [(0.0, 1.0)]
    samples = 0
    lower = math.inf
    while stack:
        lo, hi = stack.pop()
        t = (lo + hi) / 2
        sample = (
            mobile.rotate(pivot, end, t * motion.angle_deg)
            if motion.angle_deg
            else mobile
        )
        gap = sample.translate(travel * t).distance(obstacle)
        samples += 1
        if not math.isfinite(gap):
            raise Issue("MOTION_UNRESOLVED", interval=[lo, hi])
        if gap <= s.minimum_gap_mm + 1e-7:
            raise Issue(
                "MOTION_CONFLICT", component=motion.component, fraction=t, gap_mm=gap
            )
        # Every point moves by at most speed * half interval from this pose.
        bound = gap - speed * (hi - lo) / 2
        if bound > s.minimum_gap_mm + 1e-7:
            lower = min(lower, bound)
        elif samples >= 1024 or hi - lo < 1e-7:
            raise Issue("MOTION_UNRESOLVED", interval=[lo, hi], samples=samples)
        else:
            stack.extend([(t, hi), (lo, t)])
    return dict(
        **motion.model_dump(),
        moving=sorted(moving),
        samples=samples,
        certified_lower_bound_mm=lower,
    )
