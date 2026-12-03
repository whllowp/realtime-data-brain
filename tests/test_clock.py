"""Round 205 (item 190): the suite can be moved to another day, so a test that asks "what day is it" fails here.

A literal date is only data until something asks how old it is. Round 204 found one such test by accident (a refusal
dated 2026-11-18 against a fourteen-day expiry). Guessing which of the remaining age-sensitive literals has an expiry
date of its own is the kind of question that gets answered wrongly; moving the clock answers it in one run:

    BRIAN_TEST_CLOCK=2027-06-01T00:00:00+00:00 python -m pytest tests

names every test whose verdict depends on today. This file pins the seam and the static audit, so the tool cannot rot
quietly the way the tests it finds did.
"""

from __future__ import annotations

import importlib.util
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from brian import evolve

from clock import rebase, FixedDatetime, install, parse, restore, shifted

# The class this module imported *before* any fixture ran: the seam replaces the module attribute, not what is bound
# here, so these assertions can name both sides of the swap (boundary 474).
_REAL = datetime


def test_the_seam_is_off_unless_a_moment_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ordinary run must not be touched: `brian.evolve` reads the real clock.

    This very test is the exception the seam has to survive: it runs *inside* a shifted run when the variable is set,
    so it asks the question only of an unshifted run and says so otherwise.
    """
    if os.environ.get("BRIAN_TEST_CLOCK", "").strip():
        assert evolve.datetime is not _REAL, "a shifted run must have installed the seam"
        pytest.skip("the ambient clock is shifted by BRIAN_TEST_CLOCK: nothing here to test")
    before = _REAL.now(timezone.utc)
    asked = evolve.datetime.now(timezone.utc)
    assert timedelta(0) <= asked - before < timedelta(seconds=30)
    assert evolve.datetime is _REAL


def test_the_seam_moves_every_brian_module_that_reads_the_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    moment = datetime(2027, 6, 1, tzinfo=timezone.utc)
    replaced = install(moment)
    try:
        assert evolve.datetime is FixedDatetime
        assert evolve.datetime.now(timezone.utc) == moment
        assert evolve.datetime.utcnow() == moment.replace(tzinfo=None)
        assert evolve.datetime.today() == moment.replace(tzinfo=None)
        assert isinstance(moment, evolve.datetime), "a moment this seam did not create is still a member"
    finally:
        restore(replaced)
    if not os.environ.get("BRIAN_TEST_CLOCK", "").strip():
        assert evolve.datetime is _REAL


def test_a_moment_from_the_seam_is_still_a_datetime() -> None:
    """Code that does `isinstance(moment, datetime)` keeps working: the seam subclasses rather than replacing."""
    FixedDatetime.set_moment(datetime(2027, 6, 1, tzinfo=timezone.utc))
    assert isinstance(FixedDatetime.now(timezone.utc), datetime)
    assert FixedDatetime.fromisoformat("2026-11-18T01:00:00+00:00").year == 2026


def test_parse_reads_an_iso_moment_and_refuses_a_relative_one(monkeypatch: pytest.MonkeyPatch) -> None:
    assert parse("2027-06-01T00:00:00Z") == datetime(2027, 6, 1, tzinfo=timezone.utc)
    assert parse("2027-06-01T00:00:00+00:00") == datetime(2027, 6, 1, tzinfo=timezone.utc)
    with pytest.raises(ValueError):
        parse("   ")
    with pytest.raises(ValueError):
        parse("+7")


def test_shifted_is_relative_to_the_ambient_clock() -> None:
    """The helper the fixtures use builds a moment N days from today, so a test written with it cannot expire."""
    before = _REAL.now(timezone.utc)
    moment = shifted(-7)
    after = _REAL.now(timezone.utc)
    assert before - timedelta(days=7) - timedelta(seconds=1) <= moment <= after - timedelta(days=7) + timedelta(seconds=1)


def test_the_audit_script_classifies_by_the_field_an_age_is_read_from() -> None:
    """`scripts/audit_dates.py` separates "data" from "a test with an expiry date of its own"."""
    script = Path(__file__).resolve().parent.parent / "scripts" / "audit_dates.py"
    spec = importlib.util.spec_from_file_location("audit_dates_under_test", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.Literal("x.py", 1, "at", "2026-11-18T01:00:00+00:00").age_sensitive is True
    assert module.Literal("x.py", 2, "started_at", "2026-11-18T01:00:00+00:00").age_sensitive is False
    assert module.Literal("x.py", 3, "when", "2026-11-18T01:00:00+00:00").age_sensitive is True


def test_the_audit_reads_a_literal_on_an_age_field_and_ignores_a_positional_one(tmp_path: Path) -> None:
    """The scanner's own classification, on a file written for the purpose."""
    import subprocess
    import sys as _sys

    (tmp_path / "tests").mkdir()
    # Round 209: the sample is written from a rebased moment, so the audit's own sample is as relative as the
    # fixtures it is teaching the audit to count.
    moment = rebase("2026-11-18T01:00:00+00:00")
    (tmp_path / "tests" / "test_sample.py").write_text(
        'ROUND = {"at": %r}\n' % moment
        + 'ROW = {"started_at": %r}\n' % moment
        + 'STAMP = %r\n' % moment,
        encoding="utf-8",
        newline="\n",
    )
    script = Path(__file__).resolve().parent.parent / "scripts" / "audit_dates.py"
    result = subprocess.run(
        [_sys.executable, str(script), "--root", str(tmp_path), "--list", "--strict"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "1 literal(s) can decide an age" in result.stdout
    assert "at" in result.stdout


def test_the_seam_moves_the_fixtures_with_the_code(monkeypatch: pytest.MonkeyPatch) -> None:
    """Round 206: a test file holds its own reference to `datetime`, so a helper such as `_ago(days)` aged its rows
    against the real day while the code read the shifted one — the answer was off by the distance between the clocks.
    Both must move, and the seam's own module must not.
    """
    import sys

    import clock as clock_module

    names = clock_module.moved_names()
    assert "brian.evolve" in names
    assert "conftest" in names
    assert "clock" not in names
    installed = install(datetime(2027, 6, 1, tzinfo=timezone.utc))
    try:
        # Under a shifted run the session fixture has already moved these modules, so `install` has nothing left to
        # replace; what matters is the state, not who did it.
        moved_tests = [name for name, module in sys.modules.items()
                       if name.startswith("test_") and getattr(module, "datetime", None) is FixedDatetime]
        assert moved_tests, "no test module is on the seam clock: a fixture keeps the real one"
        assert sys.modules["test_clock"].datetime is FixedDatetime
        # The seam's own module is never moved: it is the one that reads the real class to compare against.
        assert "clock" not in names
    finally:
        restore(installed)


def test_advance_moves_the_moment(monkeypatch: pytest.MonkeyPatch) -> None:
    from clock import advance

    installed = install(datetime(2027, 6, 1, tzinfo=timezone.utc))
    try:
        before = FixedDatetime.now(timezone.utc)
        advance(3600)
        assert FixedDatetime.now(timezone.utc) - before == timedelta(hours=1)
    finally:
        restore(installed)


def test_the_seam_is_installed_by_the_suite_fixture_when_the_variable_is_set() -> None:
    """The conftest fixture reads the same variable the run uses: when it is set, the seam is in force."""
    value = os.environ.get("BRIAN_TEST_CLOCK", "").strip()
    if value:
        assert evolve.datetime is FixedDatetime
    else:
        assert evolve.datetime is _REAL
