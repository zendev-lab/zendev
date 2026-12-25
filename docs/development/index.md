# Development

Zendev is a uv workspace containing the complete toolkit, five component packages, composite Actions, proposal fixtures, and the documentation site.

Install everything required for local development:

```shell
just install
```

Run the repository gates before updating a pull request:

```shell
just ci
just docs-build
uv pip check
```

Read [Architecture](architecture.md) for ownership boundaries and [Contributing](contributing.md) for documentation-specific work.
See [Benchmark runner](runner.md) to run a trusted GitHub Actions job on a dedicated Mac.
