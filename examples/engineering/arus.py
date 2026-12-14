"""ARUS 140, a ducted axial fan concept in millimetres."""

from math import cos, radians, sin
from pathlib import Path

import cadquery as cq

from rekacad.assembly import generate_assembly
from rekacad.design import parse
from rekacad.kernel import export_ap242, preview
from rekacad.service import digest, write

OUT = Path("output/ARUS-140")
CENTERS = [(x, y) for x in (-58, 58) for y in (-58, 58)]
Z = (0, 0, 1)
ORIGIN = (0, 0, 0)


def plane(z=0):
    return cq.Workplane("XY", origin=(0, 0, z))


def turn(points):
    return (
        cq.Workplane("XZ").polyline(points).close().revolve(360, (0, 0), (0, 1)).val()
    )


def polar(shape, n):
    return [shape.rotate(ORIGIN, Z, 360 * i / n) for i in range(n)]


def cut(pattern, body):
    return body.cut(*pattern).clean()


def frame(front):
    z = 34 if front else 0
    height = 7 if front else 6
    rim = (
        plane(z)
        .rect(140, 140)
        .extrude(height)
        .edges("|Z")
        .fillet(12)
        .edges("not |Z")
        .chamfer(0.85)
    )
    rim = rim.faces(">Z").workplane().hole(128.4).val()
    if front:
        rim = cut([turn([(64, 38.5), (67, 41.5), (64, 41.5)])], rim)
    for x, y in CENTERS:
        hole = plane(z - 1).center(x, y).circle(3.35).extrude(height + 2).val()
        rim = rim.cut(hole)
        if front:
            rim = rim.cut(plane(38).center(x, y).circle(8).extrude(5).val())
    if front:
        slot = plane(39.5).center(51, 51).slot2D(15, 2.8, -45).extrude(3).val()
        return cut(polar(slot, 4), rim)
    # Five swept ribs support the rear motor seat.
    support = plane().circle(23).extrude(5).val()
    rib = (
        plane(0.65)
        .moveTo(18, 0)
        .threePointArc((39, 1), (63, 17))
        .lineTo(65, 11)
        .threePointArc((40, -5), (18, -6))
        .close()
        .extrude(4)
        .val()
    )
    return rim.fuse(support, *polar(rib, 5)).clean()


def rotor():
    wires = []
    # Radius, azimuth, half chord, half rise and camber for each radial section.
    for r, deg, w, pitch, camber in [
        (20, 0, 5.4, 7.6, 1.2),
        (30, -4, 9.4, 7.3, 1.9),
        (42, -4, 13.4, 6.5, 2.2),
        (53, 3, 16.4, 5.4, 2.1),
        (65, 17, 17.2, 4.1, 1.8),
    ]:
        a = radians(deg)

        def point(u, z):
            return cq.Vector(r * cos(a) - u * sin(a), r * sin(a) + u * cos(a), 22 + z)

        start, end = point(-w, pitch), point(w, -pitch)
        upper = cq.Edge.makeThreePointArc(start, point(0, camber + 1.25), end)
        lower = cq.Edge.makeThreePointArc(end, point(0, camber - 1.25), start)
        wires.append(cq.Wire.assembleEdges([upper, lower]))
    vane = cq.Solid.makeLoft(wires, ruled=False).intersect(
        plane().circle(62).extrude(40).val()
    )
    hub = turn(
        [
            (19.4, 9),
            (22, 9),
            (23, 10),
            (23, 33),
            (21.5, 35),
            (4.4, 35),
            (4.4, 31),
            (19.4, 31),
        ]
    )
    return hub.fuse(*polar(vane, 9)).clean()


def details():
    duct = turn(
        [
            (64.2, 6),
            (68, 6),
            (68, 8),
            (67.3, 8.7),
            (67.3, 31.3),
            (68, 32),
            (68, 34),
            (64.2, 34),
        ]
    )
    motor = turn(
        [
            (0, 5),
            (17.6, 5),
            (18.5, 6),
            (18.5, 28.5),
            (17, 30),
            (4, 30),
            (4, 35),
            (0, 35),
        ]
    )
    motor = cut(
        [
            turn([(17.6, z), (20, z), (20, z + 1.4), (17.6, z + 1.4)])
            for z in (10, 14, 18, 22)
        ],
        motor,
    )
    trim = turn([(16, 35), (20.5, 35), (20.5, 35.7), (20, 36.2), (16, 36.2)])
    cap = turn(
        [
            (0, 35),
            (15.9, 35),
            (15.9, 36.4),
            (14.4, 37.9),
            (9, 37.9),
            (8.4, 38.5),
            (0, 38.5),
        ]
    )
    pocket = plane(36.5).center(12.1, 0).slot2D(7, 2.5, 65).extrude(4).val()
    cap = cut(polar(pocket, 9) + [plane(36.5).polygon(6, 8).extrude(4).val()], cap)
    post = turn(
        [
            (3.4, 6),
            (9, 6),
            (9, 9),
            (7.5, 10.5),
            (7.5, 29.5),
            (9, 31),
            (9, 34),
            (3.4, 34),
        ]
    )
    seat = turn(
        [
            (3.35, 38),
            (7.75, 38),
            (7.75, 40.9),
            (7.2, 41.45),
            (5.9, 41.45),
            (5.9, 39.2),
            (3.35, 39.2),
        ]
    )
    screw = turn(
        [
            (0, 1),
            (2.5, 1),
            (3, 1.5),
            (3, 39.2),
            (5.6, 39.2),
            (5.6, 41.8),
            (5, 42.4),
            (0, 42.4),
        ]
    )
    screw = screw.cut(plane(39.8).polygon(6, 5.8).extrude(4).val())
    return dict(
        DUCT=duct, MOTOR=motor, TRIM=trim, CAP=cap, POST=post, SEAT=seat, SCREW=screw
    )


def finish(s, report):
    write(OUT / "inspection.json", report)
    # Presentation only. The engineering report describes the assembled pose.
    motion = dict(axis="Z", angle_deg=360, pivot=[0, 0, 0], travel=[0, 0, 0])
    entries = [
        dict(c, motion=motion if c["id"] in {"IMPELLER", "CAP", "TRIM"} else None)
        for c in report["components"]
    ]
    preview(
        s,
        OUT,
        report["size_mm"],
        s.title,
        f"{len(entries)} komponen / ilustrasi gerak",
        False,
        entries,
    )
    for key in report["bom"]:
        (OUT / (key["hash"] + ".step")).unlink(missing_ok=True)
    print(report["size_mm"], report["checks"])


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    items = []
    sources = {}

    def add(name, shape, color, lift, repeat=False):
        print("Building", name, flush=True)
        assert shape.isValid() and len(shape.Solids()) == 1, name
        filename = OUT / (name + ".step")
        export_ap242(shape, str(filename))
        key = digest(filename.read_bytes())
        (OUT / (key + ".step")).write_bytes(filename.read_bytes())
        sources[key] = dict(part_id=name, revision="A", step_sha256=key, mass_kg=None)
        for i, (x, y) in enumerate(CENTERS if repeat else [(0, 0)]):
            items.append(
                dict(
                    id=name + (str(i + 1) if repeat else ""),
                    part_id=name,
                    hash=key,
                    origin=[x, y, 0],
                    color=color,
                    explode=[0, 0, lift],
                )
            )

    add("BACK", frame(False), "#374550", -51)
    add("BEZEL", frame(True), "#344657", 35)
    add("IMPELLER", rotor(), "#12a7a1", 9)
    parts = details()
    for name, color, z in [
        ("DUCT", "#293743", -25),
        ("MOTOR", "#acb8bc", -32),
        ("TRIM", "#ff932e", 23),
        ("CAP", "#435465", 35),
        ("POST", "#596675", -23),
        ("SEAT", "#ff9027", 46),
        ("SCREW", "#b6c3cb", 64),
    ]:
        add(name, parts[name], color, z, name in ("POST", "SEAT", "SCREW"))
    s = parse(
        dict(
            family="assembly",
            schema_version="1.0",
            revision="A",
            units="mm",
            part_id="ARUS-140",
            title="ARUS 140 / Axial fan",
            components=items,
        )
    )
    write(OUT / "design.json", s.model_dump())
    write(OUT / "evidence.json", dict(sources=sources))
    print("Checking assembly", flush=True)
    finish(s, generate_assembly(s, OUT))


if __name__ == "__main__":
    main()
