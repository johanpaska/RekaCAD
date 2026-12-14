"""Assemble two demonstration links and sweep the upper link."""

from beam import spec

from rekacad import service


def build(model):
    result = service.invoke(service.build_part, spec=model, request_id="beam")
    if result["status"] != "DRAFT":
        raise RuntimeError(result)
    return result["hash"]


if __name__ == "__main__":
    key = build(spec)
    links = [
        dict(
            id=name,
            part_id=spec["part_id"],
            hash=key,
            origin=[0, 0, 0],
            color=color,
            explode=[0, 0, lift],
        )
        for name, color, lift in [("BASE", "#356786", -15), ("ARM", "#e67834", 25)]
    ]
    assembly = dict(
        schema_version="1.0",
        family="assembly",
        units="mm",
        revision="A",
        title="Lengan putar",
        part_id="SWING-403",
        components=links,
        minimum_gap_mm=0.5,
        mates=[
            dict(
                parent="BASE", child="ARM", parent_face="+Z", child_face="-Z", gap_mm=3
            )
        ],
        motion=dict(
            component="ARM", axis="Z", angle_deg=120, pivot=[0, 0, 0], travel=[10, 0, 3]
        ),
    )
    assembly_hash = build(assembly)
    print(service.inspect_part("SWING-403", assembly_hash)["motion"])
