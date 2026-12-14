"""Illustrative input in N, mm and MPa. No production assumptions."""

from rekacad import service
from rekacad.study import analyze_part

spec = dict(
    schema_version="1.0",
    family="feature_part",
    part_id="BEAM-401",
    title="Kantilever",
    units="mm",
    revision="A",
    features=[
        dict(
            id="BEAM",
            op="add",
            plane="XY",
            origin=[0, 0, 0],
            profile=dict(kind="rect", width=120, height=20),
            depth=12,
        )
    ],
)
study = dict(
    fixed="-X",
    loaded="+X",
    force_N=[0, 0, -100],
    E_MPa=70000,
    nu=0.33,
    yield_MPa=240,
    mesh_mm=3,
    min_factor=3,
    max_displacement_mm=0.55,
    optimize=dict(feature="BEAM", dimension="depth", values_mm=[8, 10]),
)
if __name__ == "__main__":
    source = service.invoke(service.build_part, spec=spec, request_id="beam")
    if source["status"] != "DRAFT":
        raise RuntimeError(source)
    result = service.invoke(
        analyze_part, part_id=spec["part_id"], hash=source["hash"], study=study
    )
    if result["status"] != "OK":
        raise RuntimeError(result)
    print(result["folder"], result["results"])
    if result["patch"]:
        final = service.invoke(
            service.revise_part,
            part_id=spec["part_id"],
            base_hash=source["hash"],
            patch=result["patch"],
            request_id="lightest",
        )
        if final["status"] != "DRAFT":
            raise RuntimeError(final)
        print(final["revision"], final["size_mm"])
