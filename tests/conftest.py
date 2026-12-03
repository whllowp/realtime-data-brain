"""Shared test fixtures.

`tmp_path` is overridden deliberately. pytest's default temporary root is outside the workspace, and
under a sandboxed run that directory is not writable — the failure surfaces as a `PermissionError`
from inside pytest's own fixture machinery, which looks like a test bug rather than an environment
one. Pointing temporary files at a workspace-local directory keeps the tests runnable in a sandbox and
in CI alike, and they are cleaned up per test as usual.
"""
from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

from clock import install, restore

_TEMP_ROOT = Path(__file__).resolve().parent.parent / "var" / "pytest-tmp"


@pytest.fixture(scope="session", autouse=True)
def fixed_clock():
    """Move every `brian` module to the moment `BRIAN_TEST_CLOCK` names, when it is set.

    Unset (the normal case) nothing is patched: 2595 tests keep running against the real clock. Set, each test that
    decides its answer from "today" fails and names itself — which is how a date-bomb is found in one run instead of on
    the day it explodes (round 205).
    """
    moment = os.environ.get("BRIAN_TEST_CLOCK", "").strip()
    if not moment:
        yield None
        return
    replaced = install(datetime.fromisoformat(moment.replace("Z", "+00:00")))
    try:
        yield datetime.fromisoformat(moment.replace("Z", "+00:00")).astimezone(timezone.utc)
    finally:
        restore(replaced)


@pytest.fixture
def tmp_path() -> Path:
    """A unique, writable directory inside the workspace, removed after the test."""
    _TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    directory = _TEMP_ROOT / ("t-" + uuid.uuid4().hex[:12])
    directory.mkdir(parents=True, exist_ok=True)
    try:
        yield directory
    finally:
        shutil.rmtree(directory, ignore_errors=True)


@pytest.fixture
def tmp_dir(tmp_path: Path) -> str:
    return str(tmp_path)
