"""Validated nominal dimensions and independent analytic reference."""

import json
import math
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool


class Issue(Exception):
    def __init__(self, code, **info):
        self.result = dict(status=code, **info)
        super().__init__(str(self.result))


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


Dim = Annotated[float, Field(ge=0.1, le=2000, multiple_of=0.001)]
ID = r"^[A-Z][A-Z0-9_-]{0,39}$"


class Base(Model):
    diameter: Dim
    thickness: Dim


class Hub(Model):
    diameter: Dim
    height: Dim


class Hole(Model):
    diameter: Dim
    through: StrictBool = Field(json_schema_extra={"const": True})


class Pattern(Hole):
    id: Literal["H1"] = "H1"
    count: int = Field(ge=2, le=64)
    pcd: Dim
    start_deg: float = Field(ge=0, lt=360, multiple_of=0.001)
    spacing: Literal["equal"]


class Rectangle(Model):
    length: Dim
    width: Dim
    radius: Dim
    thickness: Dim


class Corners(Hole):
    count: Literal[4]
    offset_x: Dim
    offset_y: Dim


class DrawingIdentity(Model):
    owner: str = Field(default="-", pattern=r"^[A-Za-z0-9 +./_-]{1,24}$")
    author: str = Field(default="-", pattern=r"^[A-Za-z0-9 +./_-]{1,20}$")
    checker: str = Field(default="-", pattern=r"^[A-Za-z0-9 +./_-]{1,20}$")
    date: str = Field(default="-", pattern=r"^(-|[0-9]{4}-[0-9]{2}-[0-9]{2})$")
    material_name: str = Field(default="-", pattern=r"^[A-Za-z0-9 +./_-]{1,22}$")
    tolerance: str = Field(default="-", pattern=r"^[A-Za-z0-9 +./_-]{1,22}$")


class Sheet(DrawingIdentity):
    size: Literal["A4"] = "A4"
    projection: Literal["first_angle"] = "first_angle"
    scale: Literal["auto"] = "auto"


class Material(Model):
    density_kg_m3: float = Field(gt=0, le=50000)
    source: Literal["assumption", "confirmed"]


class Design(Model):
    schema_version: Literal["1.0"]
    part_id: str = Field(pattern=ID)
    revision: str = Field(pattern="^[A-Z]{1,3}$")
    units: Literal["mm"]
    sheet: Sheet = Sheet()
    material: Material | None = None


class Flange(Design):
    family: Literal["hub_flange"]
    base: Base
    hub: Hub
    bore: Hole
    pattern: Pattern


class Plate(Design):
    family: Literal["mounting_plate"]
    base: Rectangle
    pattern: Corners


Coord = Annotated[float, Field(ge=-5000, le=5000, multiple_of=0.001)]
Point = Annotated[list[Coord], Field(min_length=2, max_length=2)]
Position = Annotated[list[Coord], Field(min_length=3, max_length=3)]
Angle = Annotated[float, Field(ge=-360, le=360)]


class Rect(Model):
    kind: Literal["rect"]
    width: Dim
    height: Dim


class Circle(Model):
    kind: Literal["circle"]
    diameter: Dim


class Slot(Model):
    kind: Literal["slot"]
    length: Dim
    width: Dim


class Polygon(Model):
    kind: Literal["polygon"]
    points: list[Point] = Field(min_length=3, max_length=96)


class Grid(Model):
    kind: Literal["grid"]
    nx: int = Field(ge=1, le=32)
    ny: int = Field(ge=1, le=32)
    dx: Coord
    dy: Coord


class Polar(Model):
    kind: Literal["polar"]
    radius: Dim
    count: int = Field(ge=2, le=48)
    start_deg: Angle = 0


class Feature(Model):
    id: str = Field(pattern=r"^[A-Z][A-Z0-9_-]{0,11}$")


class Placed(Feature):
    plane: Literal["XY", "XZ", "YZ"]
    origin: Position
    angle: Angle = 0
    pattern: Grid | Polar | None = None


class Shell(Feature):
    op: Literal["shell"]
    opening: Literal[">Z", "<Z", ">X", "<X", ">Y", "<Y"]
    thickness: Dim = Field(description="Inward wall thickness in mm")


class Extrude(Placed):
    draft_deg: float = Field(default=0, ge=-45, le=45)
    op: Literal["add", "cut"]
    profile: Annotated[Rect | Circle | Slot | Polygon, Field(discriminator="kind")]
    depth: Coord


class Drill(Placed):
    op: Literal["drill"]
    diameter: Dim
    depth: Coord
    recess: Literal["plain", "counterbore", "countersink"] = "plain"
    mouth: Dim | None = None
    recess_depth: Dim | None = None


class Turn(Feature):
    op: Literal["revolve", "groove"]
    axis: Literal["X", "Y", "Z"]
    origin: Position
    points: list[Point] = Field(
        min_length=3,
        max_length=96,
        description="Closed profile of axial station and nonnegative radius",
    )


class Finish(Feature):
    op: Literal["fillet", "chamfer"]
    edges: Literal["|X", "|Y", "|Z", ">Z", "<Z", ">X", "<X", ">Y", "<Y"]
    size: Dim


class Precision(Model):
    bore: Literal["H7"] | None = None
    shaft: Literal["h6", "g6"] | None = None
    flatness_mm: float = Field(ge=0.001, le=1, multiple_of=0.001)


class DrawingProfile(DrawingIdentity):
    size: Literal["A3", "A4"] = "A3"
    projection: Literal["first_angle", "third_angle"] = "first_angle"
    scale: Literal["auto"] = "auto"
    section_y: Coord | None = None
    precision: Precision | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
        description="Z-aligned straight cylinder or sleeve, flatness on top end face",
    )


class Station(Model):
    angle: Angle = 0
    origin: Position
    profile: Annotated[Rect | Circle | Slot | Polygon, Field(discriminator="kind")]


class Loft(Feature):
    copies: int = Field(
        default=1, ge=1, le=24, description="Equal rotations around global Z"
    )
    op: Literal["loft", "loft_cut"]
    stations: list[Station] = Field(min_length=2, max_length=10)
    ruled: StrictBool = True


class Sweep(Feature):
    op: Literal["sweep", "sweep_cut"]
    path: list[Position] = Field(min_length=2, max_length=20)
    diameter: Dim
    bend_radius: Dim | None = Field(
        default=None, description="Tangent arc radius at every interior XYZ corner"
    )
    wall: Dim | None = Field(default=None, description="Tube wall, omit for solid")


class FeaturePart(Design):
    family: Literal["feature_part"]
    title: str = Field(pattern=r"^[A-Za-z0-9 ()+./_-]{1,32}$")
    sheet: DrawingProfile = DrawingProfile()
    features: list[
        Annotated[
            Extrude | Drill | Turn | Finish | Loft | Sweep | Shell,
            Field(discriminator="op"),
        ]
    ] = Field(min_length=1, max_length=40)


def validate_features(s):
    ids = set()
    if s.features[0].op not in ("add", "revolve", "loft", "sweep"):
        raise Issue("INPUT_REQUIRED", detail="Start with an additive operation")
    total = 0
    for f in s.features:

        def check(ok, detail):
            if not ok:
                raise Issue("INPUT_REQUIRED", feature=f.id, detail=detail)

        check(f.id not in ids, "Duplicate ID")
        ids.add(f.id)
        if isinstance(f, Loft):
            z = [st.origin[2] for st in f.stations]
            check(
                all(b > a for a, b in zip(z, z[1:])),
                "Loft stations require increasing Z",
            )
            check(
                all(
                    not isinstance(st.profile, Slot)
                    or st.profile.length > st.profile.width
                    for st in f.stations
                ),
                "Invalid slot",
            )
        if isinstance(f, Sweep):
            check(
                f.wall is None or 2 * f.wall < f.diameter,
                "Tube wall must be smaller than radius",
            )
            if f.bend_radius is not None:
                check(
                    len(f.path) > 2 and 2 * f.bend_radius > f.diameter,
                    "Bend needs a corner and radius larger than profile radius",
                )
            check(
                all(math.dist(a, b) > 0.01 for a, b in zip(f.path, f.path[1:])),
                "Repeated sweep point",
            )
        if isinstance(f, Placed):
            check(
                abs(f.depth) >= 0.1,
                "Depth must have a direction and magnitude >= 0.1 mm",
            )
            a = f.pattern
            if isinstance(a, Grid):
                check(
                    (a.nx == 1 or a.dx != 0) and (a.ny == 1 or a.dy != 0),
                    "Repeated grid center",
                )
                total += a.nx * a.ny
            else:
                total += a.count if a else 1
        else:
            total += f.copies if isinstance(f, Loft) else 1
        check(total <= 128, "Too many instances")
        if isinstance(f, Turn):
            check(all(r >= 0 for x, r in f.points), "Negative radius")
        if isinstance(f, Extrude) and isinstance(f.profile, Slot):
            check(f.profile.length > f.profile.width, "Slot length must exceed width")
        if isinstance(f, Drill):
            if f.recess == "plain":
                check(
                    f.mouth is None and f.recess_depth is None,
                    "Unexpected recess dimensions",
                )
            else:
                check(
                    f.mouth
                    and f.mouth > f.diameter
                    and f.recess_depth
                    and f.recess_depth < abs(f.depth),
                    "Invalid recess",
                )


class Component(Model):
    id: str = Field(pattern=ID)
    part_id: str = Field(pattern=ID)
    hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    origin: Position
    rotation: list[Angle] = Field(
        default=[0, 0, 0],
        min_length=3,
        max_length=3,
        description="Extrinsic X, Y, Z angles in degrees, applied before translation",
    )
    color: str = Field(default="#6395b8", pattern=r"^#[0-9A-Fa-f]{6}$")
    explode: Position = Field(
        default=[0, 0, 0], description="Preview displacement in global mm"
    )


Side = Literal["+X", "-X", "+Y", "-Y", "+Z", "-Z"]


class Mate(Model):
    parent: str = Field(pattern=ID)
    child: str = Field(pattern=ID)
    parent_face: Side
    child_face: Side
    gap_mm: float = Field(default=0, ge=0, le=2000)
    twist_deg: Angle = 0


class Motion(Model):
    component: str = Field(pattern=ID)
    travel: Position
    axis: Literal["X", "Y", "Z"] = "Z"
    pivot: Position = Field(default=[0, 0, 0])
    angle_deg: Angle = 0


class Assembly(Model):
    schema_version: Literal["1.0"]
    family: Literal["assembly"]
    units: Literal["mm"]
    part_id: str = Field(pattern=ID)
    revision: str = Field(pattern="^[A-Z]{1,3}$")
    title: str = Field(pattern=r"^[A-Za-z0-9 ()+./_-]{1,32}$")
    components: list[Component] = Field(min_length=2, max_length=24)
    minimum_gap_mm: float = Field(default=0, ge=0, le=2000)
    mates: list[Mate] = Field(
        default_factory=list, max_length=23, exclude_if=lambda v: not v
    )
    motion: Motion | None = Field(default=None, exclude_if=lambda v: v is None)


families = {
    "feature_part": FeaturePart,
    "hub_flange": Flange,
    "mounting_plate": Plate,
    "assembly": Assembly,
}


def describe_part(family: str):
    if family not in families:
        raise Issue("UNSUPPORTED_FEATURE", supported=list(families))
    return dict(
        status="OK",
        schema=families[family].model_json_schema(),
        example=json.loads(Path(__file__).with_name(family + ".json").read_text()),
    )


def parse(spec):
    cls = families.get(spec.get("family"))
    if not cls:
        raise Issue("UNSUPPORTED_FEATURE", supported=list(families))
    s = cls.model_validate(spec)
    if isinstance(s, Assembly):
        ids = {part.id for part in s.components}
        if len(ids) != len(s.components) or s.part_id in ids:
            raise Issue(
                "INPUT_REQUIRED", detail="Unique component and assembly IDs required"
            )
        children = set()
        for m in s.mates:
            if m.child in children or m.parent not in ids or m.child not in ids:
                raise Issue("INVALID_MATE", child=m.child)
            children.add(m.child)
        if s.motion and (
            s.motion.component not in ids
            or not (any(s.motion.travel) or s.motion.angle_deg)
        ):
            raise Issue("INVALID_MOTION")
        return s
    if isinstance(s, FeaturePart):
        validate_features(s)
        return s
    if not s.pattern.through or isinstance(s, Flange) and not s.bore.through:
        raise Issue("UNSUPPORTED_FEATURE", detail="Only through holes")
    return s


def reference(s):
    if isinstance(s, (FeaturePart, ImportedPart, Assembly)):
        return {}
    b, p = s.base, s.pattern
    d, n, t = p.diameter, p.count, b.thickness
    if isinstance(s, Flange):
        r = p.pcd / 2
        a = s.bore.diameter
        h = s.hub
        gaps = dict(
            outside=(b.diameter - p.pcd - d) / 2,
            hub=(p.pcd - d - h.diameter) / 2,
            bore=(h.diameter - a) / 2,
            between=p.pcd * math.sin(math.pi / n) - d,
        )
        angles = [math.radians(p.start_deg + i * 360 / n) for i in range(n)]
        centers = [(r * math.cos(v), r * math.sin(v)) for v in angles]
        size = [b.diameter, b.diameter, t + h.height]
        vol = (
            math.pi
            / 4
            * (
                (b.diameter**2 - a**2 - n * d * d) * t
                + (h.diameter**2 - a**2) * h.height
            )
        )
    else:
        x, y, w, l, r = p.offset_x, p.offset_y, b.width, b.length, b.radius
        # Signed distance to the actual rounded rectangle.
        edge = r - math.hypot(max(0, r - x), max(0, r - y)) - min(0, max(r - x, r - y))
        gaps = dict(
            corner=min(w, l) / 2 - r,
            edge=edge - d / 2,
            horizontal=l - 2 * x - d,
            vertical=w - 2 * y - d,
        )
        centers = [(u, v) for u in (x, l - x) for v in (y, w - y)]
        size = [l, w, t]
        vol = (l * w - (4 - math.pi) * r * r - math.pi * d * d) * t
    if min(gaps.values()) <= 1e-9:
        raise Issue("FEATURE_COLLISION", clearance_mm=gaps, required="> 0")
    return dict(
        size_mm=size, centers_mm=centers, clearance_mm=gaps, expected_volume_mm3=vol
    )


class ImportedPart(Design):
    family: Literal["step_input"]
    title: Literal["Impor STEP"] = "Impor STEP"
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    sheet: DrawingProfile = DrawingProfile()
