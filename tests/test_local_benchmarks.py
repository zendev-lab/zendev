"""Behavior of the opt-in local benchmark runner, without a real desktop or disk."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from benchmarks import local
from benchmarks.report import percentiles


@pytest.fixture(autouse=True)
def isolate_runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")


def executable(path: Path, body: str) -> None:
    path.write_text("#!/bin/sh\nset -eu\n" + body, encoding="utf-8")
    path.chmod(0o700)


def test_parser_records_batch_means_after_warmup_and_device_delta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # The first ten batches are slow. The remaining means descend from 100 µs to 1 µs.
    ticks = iter(t for i in range(110) for t in (i * 30_000_000, i * 30_000_000 + (110 - i) * 200_000))
    monkeypatch.setattr(local, "perf_counter_ns", lambda: next(ticks))
    executable(
        tmp_path / "smartctl",
        """[ "$1 $2 $3 $4" = "-j -A -- /dev/example" ]
units=21
if [ -e "$TMPDIR/read" ]; then units=24; fi
touch "$TMPDIR/read"
echo '{"nvme_smart_health_information_log":{"data_units_written":'"$units"'}}'
""",
    )
    directory = local.run(None, "/dev/example")
    data = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert data["environment"]["device_wide_host_write_bytes"] == 1_536_000
    assert data["unit"] == "µs"
    assert data["samples"]["Batch mean per parse"] == list(range(100, 0, -1))
    assert data["percentiles"]["Batch mean per parse"] == {"p50": 50, "p95": 95, "p99": 99}


def test_second_process_cannot_run_until_lock_is_released():
    with local.exclusive_run():
        other = subprocess.run(
            [sys.executable, "-m", "benchmarks.local"], cwd=local.ROOT, text=True, capture_output=True, timeout=15
        )
    assert other.returncode == 1
    assert "Another local benchmark is running" in other.stderr
    with local.exclusive_run():
        pass


def test_counter_reset_cannot_publish_a_negative_write_estimate(panel: Path, monkeypatch: pytest.MonkeyPatch):
    readings = iter([1_536_000, 512_000])
    monkeypatch.setattr(local, "read_writes", lambda device: next(readings))
    with pytest.raises(ValueError, match="counter decreased"):
        local.run(panel, "/dev/example")
    assert not local.REPORTS.exists()


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -1, True])
def test_invalid_durations_do_not_become_latency_results(invalid: float):
    with pytest.raises(ValueError):
        percentiles([1.0] * 99 + [invalid])


@pytest.fixture
def panel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    checkout = tmp_path / "Rill checkout"
    inputs = checkout / "inputs"
    inputs.mkdir(parents=True)
    sample = {"showMilliseconds": 1.2, "layoutMilliseconds": 0.3, "readyMilliseconds": 4.2}
    (inputs / "samples.json").write_text(json.dumps({"warmupCount": 10, "samples": [sample] * 100}), encoding="utf-8")
    source = {"revision": "abc", "status": "", "sourceFingerprint": "fingerprint"}
    (inputs / "source.json").write_text(json.dumps(source), encoding="utf-8")
    (inputs / "toolchain.log").write_text("Swift <script>\n", encoding="utf-8")
    monkeypatch.delenv("SDKROOT", raising=False)
    executable(tmp_path / "xcrun", 'echo "/test/sdk"')
    executable(
        tmp_path / "mise",
        """[ "$*" = "exec -- scripts/build_benchmarks.sh panel" ]
[ "$SDKROOT" = /test/sdk ]
report="$PWD/.artifacts/benchmarks/panel/run.new"
mkdir -p "$report"
cp inputs/* "$report/"
echo "Panel benchmark completed: $report"
""",
    )
    return checkout


def test_panel_reports_each_phase_and_rejects_reused_output(panel: Path):
    directory = local.run(panel, None)
    data = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert data["unit"] == "ms"
    assert data["samples"] == {"show": [1.2] * 100, "layout": [0.3] * 100, "ready": [4.2] * 100}
    assert data["source"]["rill_revision"] == "abc"
    assert data["source"]["rill_dirty"] is False
    assert "device_wide_host_write_bytes" not in data["environment"]
    html = (directory / "report.html").read_text(encoding="utf-8")
    assert "Swift &lt;script&gt;" in html
    assert "<script>" not in html
    with pytest.raises(ValueError, match="fresh panel report"):
        local.run(panel, None)
    assert list(local.REPORTS.iterdir()) == [directory]


def test_incomplete_or_failed_panel_run_cannot_publish(panel: Path, tmp_path: Path):
    (panel / "inputs/samples.json").write_text('{"warmupCount":10,"samples":[]}', encoding="utf-8")
    with pytest.raises(ValueError, match="100"):
        local.run(panel, None)
    executable(tmp_path / "mise", "exit 3")
    with pytest.raises(subprocess.CalledProcessError) as error:
        local.run(panel, None)
    assert error.value.returncode == 3
    assert not local.REPORTS.exists()
