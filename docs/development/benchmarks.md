# Local benchmarks

Run one workload on an idle macOS or Linux host from the Zendev checkout.
This prototype is a manual development tool. It leaves the existing `just benchmark` suite and CodSpeed CPU simulation unchanged.

## Parse a commit

```shell
just benchmark-local
```

The runner checks the expected result for the same 100-paragraph message used in the parser suite.
After 10 warmup batches it measures 100 batches of 200 parses each.
Each sample is the mean time per parse in one batch, in microseconds.
Input construction and result validation happen outside the timed loop.

## Measure a native panel

On an unlocked Mac, prepare a trusted [Rill checkout](https://github.com/zrr1999/rill) with its development tools and Xcode.
Select the revision there and pass the checkout directory explicitly.
The command executes that checkout's build script with your user permissions.
Keep other UI automation off the desktop during the run.

```shell
just benchmark-local --rill ../rill
```

Rill owns its Release build cache, desktop checks, source verification and fixtures.
The runner reads only the new report confirmed by a successful invocation.
Each of 100 visits after 10 warmups records show, layout and ready time in milliseconds.
Ready time includes waiting for results and layout. It ends before display scanout.
The original logs and source snapshot stay in the Rill checkout.

## Read the results

The command prints the path to a standalone HTML report under `.artifacts/benchmarks/`.
The adjacent `report.json` preserves the raw samples, units, environment, revision and dirty state.
P50, P95 and P99 use the 50th, 95th and 99th sorted samples respectively.
Compare repeated runs of the same workload on the same hardware and toolchain, recording whether the build cache was warm.
The lock excludes simultaneous invocations by the same user sharing a temporary directory. Other workloads can still affect timings.

To observe writes across an entire run, pass a readable NVMe device and install `smartctl` on the host.

```shell
just benchmark-local --rill ../rill --nvme /dev/disk0
```

The report converts the change in the [NVMe host write counter](https://learn.microsoft.com/en-us/windows/win32/api/nvme/ns-nvme-nvme_health_info_log) to bytes in units of 512,000.
This device-wide estimate includes compilation and background activity. It cannot isolate writes from a single process or measure NAND wear.
