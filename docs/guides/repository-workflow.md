# Recommended repository workflow

Choose the Zendev commands that match your repository's review process. Message checks work independently of proposal management.

> **The repository owns policy. Zendev validates and automates it.**

This guide is a recommended starting point, not a universal policy. Keep the parts that match the repository and change policy through ordinary review.

## Principles

Keep four responsibilities separate:

| Layer | Responsibility |
| --- | --- |
| Repository files | Own profiles, templates, schemas, terminology, lifecycle rules, and waivers. |
| Documentation | Explain intent and provide examples for people and Agents. |
| Zendev CLI | Execute the validation and deterministic update contract. |
| Agent skill | Route behavior and checks without copying the reference manual. |

Use the same repository-owned contract locally and in CI. A CI workflow should invoke Zendev or its published adapters instead of maintaining a second set of regular expressions and parsing rules.

## Recommended repository shape

Start with the files needed by the workflows the repository actually adopts:

```text
.
├── .github/
│   ├── pull_request_template.md
│   └── workflows/
│       ├── policy-check.yml
│       └── ci-static-checks.yml
├── .agents/
│   └── skills/
│       └── zendev/
│           └── SKILL.md          # optional, and intentionally small
├── prek.toml
├── zendev.toml
└── pyproject.toml
```

Configure Zendev in either `zendev.toml` or `[tool.zendev]` in `pyproject.toml`. Projects that adopt [proposals](proposals.md) also supply a document directory, schemas, templates, and a generated index.

## Minimal setup

Add the complete toolkit to the development environment:

```shell
uv add --dev zendev
```

Select the repository's commit profile in `zendev.toml`:

```toml
version = 1

[message]
profile = "zendev"
```

Install released validation hooks through `prek.toml`:

```toml
default_install_hook_types = ["pre-commit", "commit-msg"]
default_stages = ["pre-commit"]

[[repos]]
repo = "https://github.com/zendev-lab/zendev"
rev = "v0.5.0"
hooks = [
  { id = "zendev-message-check" },
]
```

Install the configured Git hooks and exercise the repository gate:

```shell
uvx prek install --prepare-hooks
uvx prek run --all-files
```

See the [prek integration](../integrations/prek.md) for hook stages and argument forwarding. Add `zendev-proposal-check` only when the repository has a [proposal policy](proposals.md).

## Golden path

Use one path from repository policy to reviewed change:

```text
inspect repository configuration
             ↓
            edit
             ↓
validate deterministic proposal state, when applicable
             ↓
       run the local gate
             ↓
        create a commit
             ↓
       open a pull request
             ↓
     run the same contract in CI
```

### Local development

Before changing policy-driven content, inspect the files that own it:

- `zendev.toml` or `[tool.zendev]` in `pyproject.toml` for the commit profile.
- `.github/pull_request_template.md` for the PR body contract.
- The proposal configuration, schemas, and templates if the project uses them.
- `prek.toml` and repository tasks for the normal local gate.

Run read-only validation before mutation. When proposals are in scope:

```shell
uv run zendev proposal check
```

If valid proposal changes make the committed index drift, let Zendev update only that deterministic state, then review the result:

```shell
uv run zendev proposal check --fix
git diff
uv run zendev proposal check
```

Finish with the repository's complete local gate:

```shell
uvx prek run --all-files
```

### Commits

Stage only the intended files, then use the configured profile:

```shell
uv run zendev commit
```

For a non-interactive check, pass the exact text and scope:

```shell
uv run zendev message check --title --text "✨ feat: add export"
```

The repository selects the profile. An Agent should not infer a different convention from recent commit messages or replace the configured policy.

### Pull requests and CI

A PR body is a repository-owned schema expressed by its template. Validate both inputs explicitly when testing locally or composing a CI adapter:

```shell
uv run zendev message check --title --text "📝 docs: explain repository workflow"
uv run zendev message check --body --text "$PR_BODY" \
  --template .github/pull_request_template.md
```

In GitHub Actions, prefer the published composite Actions (see the [GitHub Actions integration](../integrations/github-actions.md)) and keep CI permissions read-only.

## Decide when a proposal is warranted

For projects that maintain proposals, apply the local policy when choosing where to record a decision.

| Change | Recommended home |
| --- | --- |
| Typo or editorial correction | Direct code or documentation change. |
| Local implementation choice | Pull request or issue. |
| Temporary exploration | Draft document or branch under repository policy. |
| Durable public contract, architecture, or governance decision | Proposal. |
| Semantic change to an accepted decision | New proposal or repository-defined amendment. |

When history validation is part of the repository contract, fetch and name the base explicitly:

```shell
git fetch origin main
uv run zendev proposal check --base-ref origin/main
```

Do not create a proposal merely because a change is large. Use one when future contributors need a durable, reviewable account of a decision and its lifecycle.

## Work safely with Agents

When working in a repository that uses Zendev, follow these steps.

1. Locate repository-owned configuration before editing.
2. Read the selected templates and schemas instead of inventing policy.
3. Run a read-only check to establish the current state.
4. Use Zendev commands instead of reproducing their validation logic.
5. For proposal repositories, review the diff after using `--fix` to repair documents or update the index.
6. Prefer structured diagnostics (`--format json`, exit codes, and diagnostic codes)
   over parsing human-readable prose.
7. Run the repository's normal local gate before reporting completion.

A repository-local `SKILL.md` can preserve the seven behavioral rules above and link to this guide. Keep CLI flags, proposal fields, and parser behavior in the official documentation or `--help`; a skill is a workflow router, not a second manual.

## Common anti-patterns

| Avoid | Prefer |
| --- | --- |
| Reimplementing PR-title rules with a CI regular expression. | Call `zendev message check` or the published Action. |
| Parsing human-readable diagnostics in automation. | Use `--format json`, exit codes, and diagnostic codes. |
| Editing a generated proposal index by hand. | Run the read-only check, use `--fix`, and review the diff. |
| Replacing an existing schema with a presumed Zendev default. | Read `zendev.toml` and preserve repository-owned policy. |
| Running a mutating command before understanding current failures. | Establish state with a read-only check first. |
| Maintaining different local and CI rules. | Run the same repository contract in both places. |

## Examples

[Zendev](https://github.com/zendev-lab/zendev) sets its message profile in [`zendev.toml`](https://github.com/zendev-lab/zendev/blob/main/zendev.toml). Its [local hooks](https://github.com/zendev-lab/zendev/blob/main/prek.toml) check commits, and its [PR workflow](https://github.com/zendev-lab/zendev/blob/main/.github/workflows/policy-check.yml) validates titles and checks bodies against the [PR template](https://github.com/zendev-lab/zendev/blob/main/.github/pull_request_template.md).

For a working proposal example, see the [sample repositories](https://github.com/zendev-lab/zendev/tree/main/tests/fixtures/proposal). From a Zendev checkout with development dependencies installed, check a sample policy and its committed index with `uv run zendev proposal check --config tests/fixtures/proposal/vep/zendev.toml`.
