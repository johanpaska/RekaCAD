import json
from subprocess import CompletedProcess

import pytest

from rekacad import bridge, service


@pytest.mark.parametrize("code,status", [(0, "OK"), (1, "FAILED"), (3, "NOT_CHECKED")])
def test_verified_check(tmp_path, monkeypatch, code, status):
    step = tmp_path / "model.step"
    step.write_bytes(b"sample")
    sha = service.digest(step.read_bytes())
    manifest = dict(revision="B", checksums={"model.step": sha})
    monkeypatch.setattr(bridge, "lookup", lambda *_: (tmp_path, manifest))
    monkeypatch.setattr(bridge, "executable", lambda: "cad")

    def run(cmd, **kw):
        assert cmd == [
            "cad",
            "step",
            "dfm",
            str(step),
            "--process",
            "printing",
            "--technology=fdm",
            "--json",
        ]
        assert kw["env"]["CAD_TELEMETRY"] == "0"
        return CompletedProcess(cmd, code, json.dumps({"ok": True}), "")

    monkeypatch.setattr(bridge.subprocess, "run", run)
    args = ("PART", "hash", "printing")
    result = bridge.check_design(*args, technology="fdm")
    assert result["status"] == status and result["step_sha256"] == sha
    with pytest.raises(service.Issue, match="INPUT_REQUIRED"):
        bridge.check_design(*args, tools=[1.0])
    step.write_bytes(b"different")
    with pytest.raises(service.Issue, match="EXPORT_MISMATCH"):
        bridge.check_design(*args, technology="fdm")
