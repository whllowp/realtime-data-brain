"""A clock the suite can be moved to, so a test that silently asks "what day is it" fails inside the run.

Round 43 gave a refusal a fourteen-day expiry; round 204 found `tests/test_refusal_scope.py` dated 2026-11-18 and failing
on 2026-12-02 with a message that looked like a regression. The static audit (`scripts/audit_dates.py`) counts the
literals on fields an age is read from, but a count cannot tell which of them a test's verdict depends on. Moving the
clock can: run the suite with `BRIAN_TEST_CLOCK=2027-06-01T00:00:00+00:00` and every test whose answer depends on
"today" fails, naming itself.

The seam is test-only: each `brian` module holds its own reference to the builtin `datetime` class, so replacing that
reference in the module decides what that module believes the date is. Nothing in `src/` knows about this file.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional


class _ClockMeta(type):
    """`isinstance(moment, datetime)` must stay true for moments this seam did not create.

    Replacing a module's `datetime` with a subclass changes what `isinstance(value, datetime)` means inside that
    module: a genuine `datetime` built anywhere else -- a `now=` argument from a test, a `fromisoformat` result, a
    record's own moment -- is an instance of the base class and **not** of the subclass, so the code takes its
    "no clock given" branch and reads the wall clock instead. Round 205 measured that: 119 tests failed on a shifted
    clock, and the ones that pass an explicit moment were failing for this reason rather than for their dates.
    """

    def __instancecheck__(cls, instance: object) -> bool:
        return isinstance(instance, _REAL_DATETIME)

    def __subclasscheck__(cls, subclass: type) -> bool:
        return issubclass(subclass, _REAL_DATETIME)


_REAL_DATETIME = datetime


class FixedDatetime(datetime, metaclass=_ClockMeta):  # type: ignore[misc]
    """`datetime` with `now`/`utcnow`/`today` answered from one fixed moment."""

    _moment: datetime = datetime(2026, 1, 1, tzinfo=timezone.utc)

    @classmethod
    def set_moment(cls, moment: datetime) -> None:
        cls._moment = moment

    @classmethod
    def now(cls, tz: Optional[timezone] = None) -> "FixedDatetime":
        return cls._moment.astimezone(tz) if tz is not None else cls._moment.replace(tzinfo=None)

    @classmethod
    def utcnow(cls) -> "FixedDatetime":
        return cls._moment.astimezone(timezone.utc).replace(tzinfo=None)

    @classmethod
    def today(cls) -> "FixedDatetime":
        return cls.now()


def parse(moment: str) -> datetime:
    text = moment.strip()
    if not text:
        raise ValueError("an empty moment")
    if text.startswith("-") or text[0].isdigit():
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    raise ValueError("expected an ISO moment, got %r" % moment)


# The era the fixtures were written in: a literal such as `2026-11-18T07:00:00+00:00` says "a moment sixteen days
# back, at seven in the morning". `rebase` keeps that meaning on any day the suite runs (round 207).
ERA = datetime(2026, 12, 1, tzinfo=timezone.utc)
_REBASE_OFFSET: Optional[timedelta] = None


def rebase(moment: str) -> str:
    """A fixture's literal moment, moved onto today: same time of day, same distance in the past.

    A test that says `at: "2026-11-18T07:00:00+00:00"` is saying two things — *this far back* and *this hour*. The
    second is what the test reads; the first is an accident of the day it was written, and it becomes an expiry date
    the moment some rule starts asking how old the record is (round 43's 14-day refusals, round 45's overdue debt).
    Rebasing is a pure translation of the era the fixtures assume, so the distances between the literals inside a file
    are preserved and every age the test was written against stays the same age.

    The translation is computed **once per process**: two calls in one test must agree to the microsecond, or a fixture
    and the assertion that reads it back would differ by however long the test took.
    """
    global _REBASE_OFFSET
    if _REBASE_OFFSET is None:
        _REBASE_OFFSET = datetime.now(timezone.utc) - ERA
    graded = datetime.fromisoformat(moment.replace("Z", "+00:00"))
    if graded.tzinfo is None:
        graded = graded.replace(tzinfo=timezone.utc)
    return (graded + _REBASE_OFFSET).isoformat()


def shifted(days: float) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


def advance(seconds: float = 1.0) -> None:
    """Move the seam's moment forward, so a test about two separate moments has two of them.

    With the seam off this changes nothing anyone reads: the real clock moves by itself, which is why such a test
    passes on an ordinary run and fails on a frozen one. A test that needs time to pass must say how much.
    """
    FixedDatetime.set_moment(FixedDatetime._moment + timedelta(seconds=seconds))


def moved_names() -> list:
    """The modules whose `datetime` reference moves: the code under test, and the tests that age its inputs.

    Round 206 measured why the second group matters: a fixture helper such as

        def _ago(days): return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

    means "twenty days before *the* clock" -- but a test file keeps its own reference to the builtin, so under a
    shifted run the fixture ages its rows against the real day while the code reads the shifted one, and the age the
    assertion was written for is off by the distance between the two. Two clocks in one run make a fixture that says
    "twenty days old" into one that says "two hundred and nine". Moving both is what makes the run answer the question
    it is asked.
    """
    names = []
    for name in list(sys.modules):
        if name == "clock":
            continue
        if name.startswith("brian") or name.startswith("test_") or name == "conftest":
            names.append(name)
    return names


def install(moment: datetime) -> Dict[str, object]:
    """Point the code under test and its fixtures at the fixed clock, and return the references to put back."""
    FixedDatetime.set_moment(moment)
    replaced: Dict[str, object] = {}
    for name in moved_names():
        module = sys.modules.get(name)
        if module is None:
            continue
        current = getattr(module, "datetime", None)
        if current is datetime:
            replaced[name] = current
            setattr(module, "datetime", FixedDatetime)
    return replaced


def restore(replaced: Dict[str, object]) -> None:
    for name, original in replaced.items():
        module = sys.modules.get(name)
        if module is not None:
            setattr(module, "datetime", original)
