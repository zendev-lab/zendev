# zendev

Zendev is a repository-native development workflow toolkit for commit conventions, pull-request message checks, durable proposal repositories, and project evolution.

Git and committed repository files remain the source of truth. Zendev provides typed Python mechanisms and thin hook or GitHub Action adapters; consuming repositories continue to own their schemas, templates, terminology, lifecycle policy, and governance decisions.

## Install

Install `zendev` for the complete toolkit and unified command:

```shell
uv add --dev zendev
uv run zendev --help
```

Run it without a global installation:

```shell
uvx zendev --help
```

Python 3.12 or newer is required. `python -m zendev` exposes the same command tree as `zendev`.

## Workflows

```shell
zendev commit
zendev message check --title --text "✨ feat: add export"
# In a repository with a proposal policy
zendev proposal check
# For repositories with an EVOLUTION.md:
zendev evolution check
```

Read the [official documentation](https://docs.zendev.zrr.dev/) for concepts, guides, integrations, and the public reference.

## Packages

| Distribution | Purpose |
| --- | --- |
| `zendev` | Complete toolkit and unified CLI |
| `zendev-core` | Configuration, diagnostics, source snapshots, Markdown facts |
| `zendev-message` | Message parsing, validation, rendering, interactive commits |
| `zendev-proposal` | Proposal validation and deterministic indexes |
| `zendev-evolution` | Initial intent and dated evolution records |
| `zendev-log` | Loguru setup helper |

The component distributions remain independently installable for narrower use. See the [package reference](https://docs.zendev.zrr.dev/reference/packages/) for their public boundaries.

## Agent skills

To establish a repository's proposal authoring guidance, start with [proposal writing](./docs/guides/proposal-writing.md) and [repository proposal skills](./docs/guides/proposal-skills.md). The guides explain how to adapt existing planning skills or create a local entry without changing governance. The documentation site also exposes them through its generated `llms.txt` and per-page Markdown.

Choose a skill for the task. Each uses the target project's configuration and contracts.

| Skill | Result |
| --- | --- |
| [zendev-add-proposal](./skills/zendev-add-proposal/SKILL.md) | Prepare and validate proposals in projects that use a proposal process |
| [zendev-code-review](./.agents/skills/zendev-code-review/SKILL.md) | Review changes for evidence-backed correctness, ownership, compatibility, and structural defects |
| [zendev-test-behavior](./.agents/skills/zendev-test-behavior/SKILL.md) | Add meaningful regression, ordering, numerical, and backend-equivalence tests |
| [zendev-measure-performance](./.agents/skills/zendev-measure-performance/SKILL.md) | Produce comparable latency, throughput, memory, or startup measurements |

These skills are repository assets, separate from the Python CLI installation. Load them through the agent host's skill support. Project planning, implementation, and Git delivery retain their own workflows; loading a skill does not authorize installation, publication, or changes outside the requested task.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for repository checks, documentation ownership, and pull requests.
