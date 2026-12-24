"""Adapter for a trusted local Rill checkout's Release panel benchmark."""

import json
import os
import subprocess
from pathlib import Path

from .report import Measurement


def measure_panel(checkout: Path) -> Measurement:
    checkout = checkout.resolve(strict=True)
    parent = checkout / ".artifacts/benchmarks/panel"
    previous = set(parent.glob("run.*"))
    env = os.environ.copy()
    if not env.get("SDKROOT"):
        env["SDKROOT"] = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
    command = ["mise", "exec", "--", "scripts/build_benchmarks.sh", "panel"]
    line = ""
    with subprocess.Popen(command, cwd=checkout, env=env, stdout=subprocess.PIPE, text=True) as process:
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, command)

    # The script prints the completion line only after verifying the source snapshot.
    marker = "Panel benchmark completed: "
    directory = Path(line.rstrip().removeprefix(marker))
    if not line.startswith(marker) or directory not in set(parent.glob("run.*")) - previous or directory.is_symlink():
        raise ValueError("Rill did not confirm a fresh panel report")

    data = json.loads((directory / "samples.json").read_text(encoding="utf-8"))
    source = json.loads((directory / "source.json").read_text(encoding="utf-8"))
    if data["warmupCount"] != 10:
        raise ValueError("Expected 10 warmup visits")
    return Measurement(
        workload="Rill · Release panel presentation",
        unit="ms",
        warmups=data["warmupCount"],
        iterations=1,
        samples={
            phase: [sample[f"{phase}Milliseconds"] for sample in data["samples"]]
            for phase in ("show", "layout", "ready")
        },
        source={
            "rill_revision": source["revision"],
            "rill_dirty": bool(source["status"]),
            "rill_fingerprint": source["sourceFingerprint"],
            "toolchain": (directory / "toolchain.log").read_text(encoding="utf-8").strip(),
        },
    )
