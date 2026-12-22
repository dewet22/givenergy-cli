# Agent instructions — givenergy-cli

This file provides context and working rules for AI agents operating on this repository.

## What this repo is

A command-line tool (`givenergy-cli`) for monitoring and interacting with GivEnergy inverters over the local network. It is a thin CLI/TUI layer built on top of the [`givenergy-modbus`](https://github.com/dewet22/givenergy-modbus) library. Keep changes scoped to the CLI layer; do not reach into the library to work around CLI-level problems.

## Scope and sister repos

This agent owns `givenergy-cli` only. Two sibling repositories exist, each with their own dedicated agent:

- **`givenergy-modbus`** — the Modbus TCP client and data model
- **`givenergy-hass`** — the Home Assistant integration

When a CLI change requires corresponding work in a sister repo, file a GitHub issue on that repo describing the API-boundary outcome the change depends on (durable contract). Ephemeral in-flight coordination between the maintainer's local agents is handled out-of-band via their agent config, not through this repo.

## Tooling

This project uses `uv` for dependency management.

```bash
uv sync                        # install / sync deps
uv add --dev <tool>            # add a dev dependency
uv run <tool>                  # invoke any tool (ruff, pytest, etc.)
```

Before considering any Python change done:

```bash
uv run ruff check --fix        # lint and auto-fix
uv run ruff format             # format
uv run pytest                  # run the test suite
```

Do not use `uvx`, system-installed binaries, or `pip` for project tooling — everything should be pinned in the lockfile.

## Pre-commit hooks

Hooks run on `git commit` via **`prek`** (a Rust pre-commit framework), configured in `prek.toml` — not `.pre-commit-config.yaml`. They only fire once installed in the clone with `prek install`. Run them manually with `prek run`. The set includes ruff (`--fix`) + ruff-format, mypy, bandit (`--exclude=tests`), codespell, and the pre-commit-hooks/pygrep batteries. Fix failures rather than skipping hooks (`--no-verify`). If a commit fails due to a hook, fix the issue and create a new commit — do not amend the previous one.

Two hooks have bitten us before:
- **`name-tests-test --django`** requires test files to be named `test_*.py` (not `*_test.py`).
- **`codespell`** flags `hass` → `hash`; project-specific terms are allow-listed in `.codespellrc` — add to `ignore-words-list` there rather than rewording legitimate uses.

## Releases

Releases are triggered via GitHub Actions `workflow_dispatch` — not by pushing a tag:

```bash
gh workflow run release.yml --field bump=<major|minor|patch>
```

The workflow handles versioning, CHANGELOG generation, tagging, building, and publishing to PyPI. Preview the generated CHANGELOG section before triggering with:

```bash
uv run python scripts/release.py generate <next-version> --preview
```

## Python version notes

The project targets Python 3.14+. Unparenthesised multi-exception catch is valid syntax at this baseline:

```python
except TypeError, ValueError:   # correct — do not add parens
```

Ruff will enforce this form. Ignore reviewer suggestions to parenthesise it.

## Codebase conventions

- Broad `except Exception` clauses carry `# noqa: BLE001` with a short reason; ruff's `BLE` rules enforce it.
- The `_silence_shutdown_noise()` context manager in `registers.py` must wrap any `asyncio.run()` call that closes a `Client` — the modbus shutdown emits noisy CRITICAL log lines otherwise.
- Client lifecycle: always close in a `try/finally` block.

## Testing

Tests live in `tests/test_*.py` and run with `uv run pytest` (no coverage plugin installed — `--cov` will error). CLI commands are tested with `typer.testing.CliRunner`:

- **Monkeypatch the delegating function** (e.g. `cli.probe_registers`, `cli.serve_mock`) rather than opening real connections — patch the name imported into `__main__`, and assert on the recorded kwargs. Set `env={"GIVENERGY_HOST": "127.0.0.1"}` when the command requires a host.
- **When asserting on rich-rendered error text**, pass `env={"COLUMNS": "200"}` — otherwise rich wraps the message across the error-panel border at 80 cols and substring matches fail.
- `.codacy.yaml` excludes `tests/**` from static analysis (Codacy's bandit flags pytest `assert` as B101); this mirrors prek's `bandit --exclude=tests`. Don't weaken test asserts to appease it.

## Hardware context

The GivEnergy inverter's local Modbus link is hardware-flaky:

- Transient bad register values are normal (e.g. enum fields with out-of-range integers).
- Timeouts occur even with generous `timeout` and `retries` settings.
- A single failed export is not evidence of a bug — partial data with a warning is the correct outcome.

Be defensive when decoding plant data: catch `ValueError` / `Exception` around register decoding, surface what was captured, and continue rather than crashing.
