"""Shared pytest fixtures for the givenergy-cli test suite."""

import os

import pytest

# Typer forces rich terminal output (ANSI styling) when GITHUB_ACTIONS,
# FORCE_COLOR or PY_COLORS is set, which splits option names like `--capture`
# across escape codes and breaks substring asserts on error output. typer reads
# this at import time, so it has to be set before any test module imports it.
os.environ["_TYPER_FORCE_DISABLE_TERMINAL"] = "1"


@pytest.fixture(autouse=True)
def _isolate_givenergy_env(monkeypatch):
    """Strip GIVENERGY_* env vars for every test.

    The CLI reads --host/--port/etc. from GIVENERGY_* envvars, and a dev's
    .envrc sets them. Click's CliRunner overlays os.environ rather than
    replacing it, so without this those values leak into invocations and make
    env-sensitive assertions (e.g. "host is required") pass or fail by accident.
    """
    for key in [k for k in os.environ if k.startswith("GIVENERGY_")]:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(autouse=True)
def _isolate_capabilities_cache(monkeypatch, tmp_path):
    """Point the TUI's capabilities cache at a per-test directory.

    Without this, app tests read and write the developer's real cache, so
    whether a test takes the warm or cold startup path depends on leftovers.
    """
    from givenergy_cli import capabilities_cache

    monkeypatch.setattr(
        capabilities_cache.platformdirs,
        "user_cache_dir",
        lambda _name: str(tmp_path / "cache"),
    )
