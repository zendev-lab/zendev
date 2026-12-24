"""Local wall-time results. Keep measurements in acquisition order."""

from dataclasses import asdict, dataclass
from html import escape
from math import isfinite


@dataclass(frozen=True)
class Measurement:
    workload: str
    unit: str
    warmups: int
    iterations: int
    samples: dict[str, list[float]]
    source: dict[str, str | bool]

    def report(self) -> dict:
        return {**asdict(self), "percentiles": {name: percentiles(values) for name, values in self.samples.items()}}


def percentiles(values: list[float]) -> dict[str, float]:
    # Both workloads collect 100 samples. Match the native panel's nearest ranks.
    if len(values) != 100 or any(type(v) not in (float, int) or not isfinite(v) or v < 0 for v in values):
        raise ValueError("Expected 100 finite, non-negative durations")
    ordered = sorted(values)
    return {f"p{rank}": ordered[rank - 1] for rank in (50, 95, 99)}


def sparkline(values: list[float]) -> str:
    peak = max(values) or 1
    points = " ".join(f"{2 * index},{38 - 36 * value / peak:.2f}" for index, value in enumerate(values))
    return f'<svg width="200" height="40" aria-hidden="true"><polyline points="{points}"/></svg>'


def render_html(report: dict) -> str:
    operations = report["iterations"]
    batch = "1 operation" if operations == 1 else f"{operations} operations"
    rows = []
    for name, values in report["samples"].items():
        stats = report["percentiles"][name]
        cells = "".join(f"<td>{stats[key]:.3f}</td>" for key in ("p50", "p95", "p99"))
        rows.append(f"<tr><th>{escape(name)}</th>{cells}<td>{sparkline(values)}</td></tr>")
    details = []
    labels = {"cpu": "CPU", "nvme_device": "NVMe device", "started_utc": "Started (UTC)"}
    for key, value in {**report["environment"], **report["source"]}.items():
        label = labels.get(key, key.replace("_", " ").capitalize())
        if key == "device_wide_host_write_bytes":
            label = "Host writes (whole device)"
            value = f"{value / 1_000_000:,.2f} MB ({value:,} bytes)"
        details.append(f"<dt>{escape(label)}</dt><dd>{escape(str(value))}</dd>")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(report["workload"])} · Zendev</title>
<style>
body {{font: 1rem/1.5 system-ui; max-width: 50rem; margin: 6vh auto; padding: 1rem; color: #1d3040}}
table {{border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums}}
th, td {{padding: .6rem; border-bottom: 1px solid #cad8df; text-align: right}}
th:first-child {{text-align: left}} div {{overflow: auto}}
polyline {{fill: none; stroke: #087c72; stroke-width: 1.5}}
dl {{display: grid; grid-template-columns: auto 1fr; gap: .6rem 1rem}}
dt {{color: #486175}} dd {{margin: 0; white-space: pre-wrap; overflow-wrap: anywhere}}
a {{color: #087c72}} @media (max-width: 36rem) {{dl {{grid-template-columns: 1fr}}}}
</style>
<main><strong>Zendev / Local wall time</strong><h1>{escape(report["workload"])}</h1>
<p>{report["warmups"]} warmups · 100 samples · {batch} per sample</p>
<div><table><thead><tr><th>Metric ({escape(report["unit"])})</th><th>P50</th><th>P95</th><th>P99</th>
<th>Sample order</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p>Nearest ranks. Each trace spans zero to its own peak.</p>
<dl>{"".join(details)}</dl><a href="report.json">Raw samples and environment</a></main></html>
"""
