import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from pydantic import ValidationError

from rekacad import service as api
from rekacad.design import Issue, describe_part, parse, reference
from rekacad.sketch import confirm, review_spec


@pytest.fixture(autouse=True)
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def sample(plate=False):
    return describe_part("mounting_plate" if plate else "hub_flange")["example"]


@pytest.mark.parametrize(
    "plate,path,value",
    [
        (False, "base.diameter", 0),
        (False, "base.thickness", -1),
        (False, "pattern.count", 65),
        (False, "pattern.diameter", 0),
        (False, "pattern.pcd", 90),
        (False, "pattern.pcd", 138),
        (False, "bore.diameter", 80),
        (False, "bore.through", False),
        (False, "units", ""),
        (False, "base.diameter", float("nan")),
        (False, "pattern.start_deg", 360),
        (False, "pattern.spacing", "unequal"),
        (False, "pattern.count", 60),
        (False, "part_id", "../bad"),
        (False, "material.density_kg_m3", 0),
        (True, "base.radius", 50),
        (True, "pattern.offset_x", 90),
        (True, "pattern.offset_y", 6),
        (True, "pattern.count", 6),
        (True, "pattern.through", 1),
        (True, "base.width", float("inf")),
        (True, "pattern.diameter", 31),
        (True, "base.length", 0),
    ],
)
def test_invalid(plate, path, value):
    spec = sample(plate)
    target = spec
    for key in path.split(".")[:-1]:
        target = target[key]
    target[path.split(".")[-1]] = value
    with pytest.raises((Issue, ValidationError)):
        reference(parse(spec))


def test_corner_and_invariant():
    spec = sample(True)
    spec["base"]["radius"] = 45
    spec["pattern"].update(offset_x=7, offset_y=7)
    with pytest.raises(Issue):
        reference(parse(spec))
    s = parse(sample())
    before = reference(s)
    s.base.thickness += 1
    assert reference(s)["centers_mm"] == before["centers_mm"]


def test_sketch(monkeypatch):
    fixture = Path(__file__).parents[1] / "examples/sketch/readings.json"
    obs = json.loads(fixture.read_text())["observations"]
    args = dict(family="hub_flange", observations=obs, part_id="SK-001")
    result = api.invoke(review_spec, **args)
    assert result["issues"]["pattern.pcd"] == "ambiguous"
    assert result["table"]["hub.height"] == 12
    for name, value in [
        ("units", "mm"),
        ("pattern.pcd", 114),
        ("pattern.through", True),
        ("pattern.start_deg", 0),
        ("pattern.spacing", "equal"),
    ]:
        obs.append(dict(field=name, value=value, status="confirmed", source="test"))
    review = api.invoke(review_spec, **args)
    assert review["status"] == "AWAITING_CONFIRMATION"
    req = dict(spec=review["spec"], request_id="first", source_kind="sketch")
    assert api.invoke(api.build_part, **req)["status"] == "CONFIRMATION_REQUIRED"
    monkeypatch.setattr(sys, "stdin", type("TTY", (), {"isatty": lambda _: True})())
    monkeypatch.setattr("builtins.input", lambda: "SETUJU")
    token = api.invoke(confirm, part_id="SK-001", review_hash=review["review_hash"])[
        "confirmation_ref"
    ]
    req["confirmation_ref"] = token
    req["spec"]["pattern"]["pcd"] = 115
    assert api.invoke(api.build_part, **req)["status"] == "CONFIRMATION_REQUIRED"
    req["spec"]["pattern"]["pcd"] = 114
    a = api.invoke(api.build_part, **req)
    assert a["status"] == "DRAFT"
    assert api.invoke(api.build_part, **req) == a
    assert not list(api.root().glob(".confirmed-*"))


def test_revisions():
    args = dict(spec=sample(), request_id="A")
    a = api.invoke(api.build_part, **args)
    assert a["status"] == "DRAFT"
    rev = dict(
        part_id="RC-001",
        base_hash=a["hash"],
        patch=[dict(op="replace", path="/pattern/pcd", value=120)],
    )
    for bad in ("/revision", "/part_id", "/hash", "/../file", "/sheet/size"):
        failure = api.invoke(
            api.revise_part,
            **dict(rev, patch=[dict(op="replace", path=bad, value=5)]),
            request_id="bad",
        )
        assert failure["status"] == "INVALID_PATCH"
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda i: api.invoke(api.revise_part, **rev, request_id=str(i)), [1, 2]
            )
        )
    b, conflict = sorted(results, key=lambda v: v["status"])
    assert conflict["status"] == "REVISION_CONFLICT"
    assert b["revision"] == "B"
    assert b["changes"]["clearance_mm"]["after"]["outside"] == 9
    assert "mass_kg" not in b["changes"]
    assert api.invoke(api.build_part, **args) == a
    path = api.root() / "RC-001/Rev-B/drawing.pdf"
    path.write_bytes(b"broken")
    assert (
        api.invoke(api.export_package, part_id="RC-001", hash=b["hash"])["status"]
        == "EXPORT_MISMATCH"
    )


def test_timeout_and_paths(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        raise subprocess.TimeoutExpired("test", 60)

    monkeypatch.setattr(subprocess, "run", fail)
    args = dict(spec=sample(), request_id="fail")
    assert api.invoke(api.build_part, **args)["status"] == "WORKER_TIMEOUT"
    assert not list((api.root() / "RC-001").iterdir())
    (api.root() / "RC-001").rmdir()
    (api.root() / "RC-001").symlink_to(tmp_path)
    assert api.invoke(api.build_part, **args)["status"] == "INVALID_PATH"


def test_partial():
    spec = sample()
    spec["pattern"]["count"] = 5
    a = api.invoke(api.build_part, spec=spec, request_id="odd")
    assert a["issues"][0]["status"] == "ANNOTATION_AMBIGUOUS"
    assert (
        api.invoke(
            api.export_package, part_id="RC-001", hash=a["hash"], formats=["pdf"]
        )["status"]
        == "EXPORT_INCOMPLETE"
    )


def test_review_guards():
    spec = sample()
    api.invoke(
        review_spec, family=spec["family"], part_id=spec["part_id"], observations=[]
    )
    assert (
        api.invoke(api.build_part, spec=spec, request_id="skip")["status"]
        == "CONFIRMATION_REQUIRED"
    )


def test_image_inputs():
    from PIL import Image

    from rekacad.sketch import image_info

    Image.new("RGB", (40, 30)).save("test.jpg")
    assert image_info(["test.jpg"])["images"]["A"]["height"] == 30
    Path("test.jpg").write_text("fake")
    assert api.invoke(image_info, files=["test.jpg"])["status"] == "INPUT_REQUIRED"
    assert api.invoke(image_info, files=["../test.jpg"])["status"] == "INVALID_PATH"
