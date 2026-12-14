"""Create a revision-pinned rotor demo in the current RekaCAD workspace."""

import json
from pathlib import Path

from rekacad import service


def build(spec):
    result = service.invoke(service.build_part, spec=spec, request_id="first")
    if result["status"] != "DRAFT":
        raise RuntimeError(result)
    return result["hash"]


def turn(name, title, points):
    return build(
        dict(
            family="feature_part",
            part_id=name,
            title=title,
            schema_version="1.0",
            revision="A",
            units="mm",
            features=[
                dict(id="TURN", op="revolve", axis="Z", origin=[0, 0, 0], points=points)
            ],
        )
    )


if __name__ == "__main__":
    wheel = build(
        json.loads(Path(__file__).with_name("IM-201.json").read_text())["spec"]
    )
    shaft = turn(
        "AX-301", "Poros rotor", [[0, 0], [0, 5], [1, 5.9], [64, 5.9], [65, 5], [65, 0]]
    )
    ring = turn(
        "RG-301", "Cincin penahan", [[0, 6], [0, 9], [1, 10], [5, 10], [6, 9], [6, 6]]
    )

    def item(id, part, key, z, offset, color):
        return dict(
            id=id,
            part_id=part,
            hash=key,
            origin=[0, 0, z],
            explode=[0, 0, offset],
            color=color,
        )

    spec = dict(
        family="assembly",
        schema_version="1.0",
        revision="A",
        units="mm",
        part_id="ROTOR-301",
        title="Rotor sembilan sudu",
        minimum_gap_mm=0.05,
        components=[
            item("ROTOR", "IM-201", wheel, 0, 0, "#187f91"),
            item("AXLE", "AX-301", shaft, -20, -75, "#687f9a"),
            item("UPPER", "RG-301", ring, 25.3, 42, "#ef933e"),
            item("LOWER", "RG-301", ring, -6.3, -30, "#ef933e"),
        ],
    )
    print(build(spec))
