"""Run 30 independent cold builds including exports and STEP/DXF readback."""

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

from rekacad.design import describe_part


def run():
    root = Path("output/corpus")
    root.mkdir(parents=True, exist_ok=True)
    times = []
    for family in ("hub_flange", "mounting_plate"):
        for i in range(15):
            spec = describe_part(family)["example"]
            spec["part_id"] = f"{spec['part_id']}-{i:02d}"
            spec["base"]["thickness"] += i * 0.5
            if family == "hub_flange":
                spec["pattern"]["pcd"] = 108 + i
                spec["base"]["diameter"] = 146 + i
            else:
                spec["base"]["width"] = 96 + i
                spec["pattern"]["offset_x"] = 15 + i
            folder = root / spec["part_id"]
            folder.mkdir(exist_ok=True)
            (folder / "design.json").write_text(json.dumps(spec))
            start = time.monotonic()
            subprocess.run(
                [sys.executable, "-Im", "rekacad.worker"],
                cwd=folder,
                input=json.dumps(dict(spec=spec, stl=False)),
                text=True,
                check=True,
                timeout=60,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"),
            )
            times.append(round(time.monotonic() - start, 3))
            info = json.loads((folder / "inspection.json").read_text())
            assert not info["issues"] and info["mesh_closed"], info
            print(folder, times[-1], flush=True)
    print(
        json.dumps(
            dict(
                n=len(times),
                cold_seconds=times,
                median=statistics.median(times),
                p95=sorted(times)[28],
            )
        )
    )


if __name__ == "__main__":
    run()
