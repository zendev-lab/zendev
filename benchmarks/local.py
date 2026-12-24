"""Run one local benchmark and record its wall-time samples and provenance."""

import argparse
import fcntl
import json
import os
import platform
import subprocess
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

from zendev.message.conventional import parse_conventional_commit

from .long_commit import EXPECTED, MESSAGE
from .report import Measurement, render_html
from .rill import measure_panel

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / ".artifacts/benchmarks"


@contextmanager
def exclusive_run() -> Generator[None, None, None]:
    # Keep the inode in place. Unlinking it would let two processes lock different files.
    path = Path(tempfile.gettempdir()) / f"zendev-bench-{os.getuid()}.lock"
    with open(path, "a", opener=lambda name, flags: os.open(name, flags | os.O_NOFOLLOW, 0o600)) as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another local benchmark is running") from exc
        yield


def measure_parser() -> Measurement:
    if parse_conventional_commit(MESSAGE) != (EXPECTED, None):
        raise ValueError("Unexpected result for the long commit")
    warmups, iterations = 10, 200
    samples = []
    for batch in range(warmups + 100):
        start = perf_counter_ns()
        for _ in range(iterations):
            parse_conventional_commit(MESSAGE)
        elapsed = perf_counter_ns() - start
        if batch >= warmups:
            samples.append(elapsed / iterations / 1000)
    return Measurement(
        workload="Zendev · Parse a 100-paragraph commit",
        unit="µs",
        warmups=warmups,
        iterations=iterations,
        samples={"Batch mean per parse": samples},
        source={},
    )


def read_writes(device: str) -> int:
    raw = subprocess.check_output(["smartctl", "-j", "-A", "--", device])
    units = json.loads(raw)["nvme_smart_health_information_log"]["data_units_written"]
    if type(units) is not int or units <= 0:
        raise ValueError("NVMe host write counter unavailable")
    return units * 512_000


def environment(started: datetime) -> dict[str, str | bool | int]:
    info: dict[str, str | bool | int] = {
        "started_utc": started.isoformat(),
        "system": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "zendev_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "zendev_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
    }
    if platform.system() == "Darwin":
        info["cpu"] = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    return info


def run(rill: Path | None, nvme: str | None) -> Path:
    with exclusive_run():
        started = datetime.now(UTC)
        info = environment(started)
        before = read_writes(nvme) if nvme else 0
        measurement = measure_panel(rill) if rill else measure_parser()
        if nvme:
            delta = read_writes(nvme) - before
            if delta < 0:
                raise ValueError("NVMe host write counter decreased")
            info["nvme_device"] = nvme
            info["device_wide_host_write_bytes"] = delta
        report = {**measurement.report(), "environment": info}
        directory = REPORTS / started.strftime("%Y%m%dT%H%M%S.%fZ")
        directory.mkdir(parents=True)
        (directory / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (directory / "report.html").write_text(render_html(report), encoding="utf-8")
        return directory


def main() -> None:
    parser = argparse.ArgumentParser(prog="just benchmark-local", description=__doc__)
    parser.add_argument("--rill", type=Path, help="Run the Release panel benchmark in this trusted macOS checkout")
    parser.add_argument("--nvme", help="Read device-wide host writes with smartctl, e.g. /dev/disk0")
    args = parser.parse_args()
    if args.rill and platform.system() != "Darwin":
        parser.error("The Rill panel benchmark requires an unlocked macOS desktop")
    try:
        directory = run(args.rill, args.nvme)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Benchmark failed: {error}\n")
    print(directory / "report.html")


if __name__ == "__main__":
    main()
