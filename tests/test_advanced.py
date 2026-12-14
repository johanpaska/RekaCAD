import json
import math
from pathlib import Path

import cadquery as cq
import pytest

from rekacad import service
from rekacad.design import Issue, parse
from rekacad.features import build
from rekacad.kernel import generate


def example(name):
    path = Path(__file__).parents[1] / "examples" / "advanced" / (name + ".json")
    return json.loads(path.read_text(encoding="utf8"))["spec"]


@pytest.mark.parametrize("name", ["IM-201", "TB-202", "HS-203"])
def test_advanced_export(name, tmp_path):
    report = generate(parse(example(name)), tmp_path, stl=True)
    assert report["mesh_closed"]
    assert report["step_schema"].startswith("AP242_")
    assert report["mesh_triangles"] > 0
    assert (tmp_path / "model.3mf").is_file()
    ops = report["operations"]
    if name == "TB-202":
        length = 340 - 6 * 24 + 3 * math.pi * 24 / 2
        area = math.pi * (8**2 - 6**2)
        assert report["volume_mm3"] == pytest.approx(area * length)
    elif name == "IM-201":
        assert ops["VANES"]["count"] == 9
        assert report["centroid_mm"][:2] == pytest.approx([0, 0], abs=0.001)
        assert ops["BORE"]["volume_delta_mm3"] == pytest.approx(-math.pi * 36 * 25)
    else:
        assert ops["CAVITY"]["volume_delta_mm3"] < 0
        assert ops["HOLES"]["count"] == 4
        assert report["measured_mm"] == pytest.approx([100, 68, 36])


@pytest.mark.parametrize("field,value", [("wall", 8), ("bend_radius", 8)])
def test_pipe_dimensions(field, value):
    spec = example("TB-202")
    spec["features"][0][field] = value
    with pytest.raises(Issue, match="INPUT_REQUIRED"):
        parse(spec)


def test_adjacent_bends_need_room():
    spec = example("TB-202")
    spec["features"][0]["bend_radius"] = 56
    with pytest.raises(Issue, match="INVALID_BEND") as error:
        build(parse(spec))
    assert error.value.result["corner"] == 2


def test_legacy_sweep():
    spec = example("TB-202")
    spec["features"] = [
        dict(id="BAR", op="sweep", diameter=4, path=[[0, 0, 0], [0, 0, 10]])
    ]
    shape, _ = build(parse(spec))
    assert shape.Volume() == pytest.approx(40 * math.pi)


def test_multibody_step(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    box = cq.Workplane().box(10, 20, 30).val()
    pair = cq.Compound.makeCompound([box, box.translate((25, 0, 0))])
    pair.exportStep("pair.stp")
    result = service.invoke(
        service.import_step,
        file="pair.stp",
        part_id="PAIR",
        size="A3",
        third_angle=False,
    )
    assert result["status"] == "DRAFT", result
    assert result["issues"] == [{"status": "MULTIBODY_DRAWING_UNSUPPORTED"}]
    args = {"part_id": "PAIR", "hash": result["hash"]}
    report = service.inspect_part(**args)
    assert report["solid_count"] == 2
    assert report["body_volumes_mm3"] == pytest.approx([6000, 6000])
    assert report["measured_mm"] == pytest.approx([35, 20, 30])
    assert (tmp_path / "output/PAIR/Rev-A/model.step").read_bytes() == (
        tmp_path / "pair.stp"
    ).read_bytes()
    assert "model.3mf" in service.export_package(**args, formats=["3mf"])["checksums"]
