# Benchmark runner

`zendev-runner` serves one GitHub Actions benchmark at a time on an Apple Silicon Mac.
The Rust agent holds a host lock, checks the organization policy and requests a
[one-job registration](https://docs.github.com/en/rest/actions/self-hosted-runners#create-configuration-for-a-just-in-time-runner-for-an-organization).
The official Actions listener picks up the queued job and streams logs and status to GitHub.
After the listener exits successfully, the agent checks access again before registering its replacement.

The first job measures Rill's Release panel presentation. Rill owns the benchmark and its sample format.
The [workflow](https://github.com/zendev-lab/zendev/blob/main/.github/workflows/ce-benchmark.yml)
pins the source revision. Change it through review. Ordinary CI and CodSpeed stay on GitHub-hosted runners.

## Restrict access before registration

A bare-metal job runs as the local account. A disposable registration leaves the host and its files intact.
Use a dedicated account without personal credentials. Review GitHub's
[self-hosted runner guidance](https://docs.github.com/en/actions/reference/security/secure-use#hardening-for-self-hosted-runners)
before granting access to a public repository.

An organization administrator must configure a dedicated
[runner group](https://docs.github.com/en/rest/actions/self-hosted-runner-groups)
with all of the following settings.

| Setting | Required value |
| --- | --- |
| Group name | `zendev-benchmark` |
| Repository access | Selected repositories, only `zendev-lab/zendev`. Allow this public repository. |
| Workflow access | Selected workflows, only `zendev-lab/zendev/.github/workflows/ce-benchmark.yml@refs/heads/main` |

Keep `main` protected. If workflow restrictions are unavailable, leave the agent offline.
The label `zendev-benchmark-macos-arm64` routes jobs. The group enforces access, and a
[pre-job hook](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/run-scripts)
checks the workflow, manual event, branch and job before the first step.

## Start the agent

1. Use a dedicated, unlocked macOS desktop with Xcode, mise, uv, Rust and the GitHub CLI on the path.
   Keep other builds and UI automation off this machine. The lock excludes other Zendev agents only.
2. Verify and extract the current [official macOS ARM64 runner archive](https://github.com/actions/runner/releases)
   into an empty directory outside the checkout. Leave it unconfigured. Set `RUNNER_DIR` to that directory.
3. Supply the agent's GitHub CLI with a short-lived token that has organization self-hosted runners write access.
   Keep it out of the checkout, the listener directory and shell history. The agent starts the listener with a
   restricted environment and passes it only the one-job configuration for authentication.
4. Set `GROUP_ID` to the numeric group ID. From the Zendev checkout, build and check the policy before starting.

```shell
cargo build --release --locked --manifest-path runner/Cargo.toml
runner/target/release/zendev-runner check "$GROUP_ID"
runner/target/release/zendev-runner agent "$GROUP_ID" "$RUNNER_DIR" --once
```

`check` is read-only. Remove `--once` to keep serving jobs in the foreground.
Stop with Ctrl-C. If the listener fails or leaves registration files behind after interruption,
check its diagnostics and the group's runner list before restarting with a clean extraction.
The agent refuses to overwrite an existing registration.

## Dispatch and inspect a run

After the workflow is on `main`, use **Actions → CE - Benchmark → Run workflow** on `main` or run the following command.

```shell
gh workflow run ce-benchmark.yml --repo zendev-lab/zendev --ref main
```

The run page shows the queue, logs and job result. A successful run publishes
`rill-panel-<run-id>-<attempt>` with `samples.json`, `source.json` and `toolchain.log`.
Use the recorded revision and hardware details when comparing runs.
