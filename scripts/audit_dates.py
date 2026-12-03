"""Classify the literal dates in the test suite: which of them can decide an age, and so expire.

Round 204 found one of these by accident: `tests/test_refusal_scope.py` dated a refusal 2026-11-18, and round 43 gave a
refusal a fourteen-day expiry, so the test passed for fourteen days after it was written and failed on the sixteenth.
The failure looked like a regression. A literal date that is only data cannot do that; a literal date that a test asks
"how old is this" about has an expiry date of its own, and nobody wrote it down.

This script groups the literals by the field they are assigned to, so the second kind can be fixed by category instead
of one failing test at a time. It exits 1 when a literal sits on a field the source reads an age from.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable, List, NamedTuple, Tuple

# Fields an age is actually computed from, with the code that reads each one. A literal on one of these is a test with
# an expiry date of its own, and the fix is not "a fresher literal": it is to pass the clock the question is about
# (`now=`, `expiry_days=`), because a test that uses the ambient clock is asking about today.
#
#   record["at"]        -> evolve.withheld_due(records, now, expiry_days)
#   settlement["at"]    -> campaign.unexplained_settlements / unanswered withdrawals (--max-unexplained-days)
#   promotion["verified_at"], promotion["at"]  -> promote.Promotion.due(now, days=CLAIM_EXPIRY_DAYS)
#   in_force["at"]      -> promote.in_force_disputes (IN_FORCE_GRACE_DAYS)
#   record["checked_at"]-> promote claimed-version rechecks aged by --max-moved / due
#   record["reverted_at"]-> promote.withdrawal debt
#   record["when"]      -> settlement notes and their age (--max-unexplained-days)
#   record["since"]     -> retake timelines (retake_timeline / frequent_retakes)
#
# `started_at`, `finished_at`, `created_at`, `updated_at` and `stamp` are ordering and identity fields: the code sorts
# by them but never asks how old they are, so a literal there cannot expire. They stay listed as "no" in the report so
# the classification can be argued with.
AGE_FIELDS: Tuple[str, ...] = (
    "at",
    "verified_at",
    "reverted_at",
    "checked_at",
    "first_seen",
    "when",
    "since",
    "tested_at",
)

# A helper that builds the moment from now is exactly what such a field needs.
HELPER_PATTERN = re.compile(r"\b_ago\(|\b_days_ago\(|\b_moment\(")

LITERAL = re.compile(r"[\"'](20\d\d-\d\d-\d\d[T ][0-9:.+Z-]+)[\"']")
KEY_BEFORE = re.compile(r"[\"']([a-z_]+)[\"']\s*:\s*$")
CALL_BEFORE = re.compile(r"([a-z_]+)\s*=\s*$")


ANCHOR = re.compile(r"^([A-Z][A-Z_0-9]*)\s*=\s*(datetime(?:\.fromisoformat)?\(.*)$")
CLOCK_READ = re.compile(r"\brebase\(|\bnow\(|\butcnow\(|\btoday\(")


class Anchor(NamedTuple):
    """A module-level constant a file measures its moments against."""

    path: str
    line: int
    name: str
    expression: str

    @property
    def relative(self) -> bool:
        """True when the constant is built from the clock, so it moves with the day the suite runs."""
        return bool(CLOCK_READ.search(self.expression))


def anchors(root: Path) -> List[Anchor]:
    """Every `NAME = datetime(...)` in the test suite: the anchors a literal count cannot see."""
    found: List[Anchor] = []
    for path in sorted(root.glob("tests/*.py")):
        body = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        for number, line in enumerate(body.split("\n"), start=1):
            match = ANCHOR.match(line.strip())
            if match is None or match.group(1) == "ERA":
                continue
            found.append(Anchor(path.name, number, match.group(1), match.group(2)))
    return found


class Literal(NamedTuple):
    path: str
    line: int
    field: str
    value: str

    @property
    def age_sensitive(self) -> bool:
        return self.field in AGE_FIELDS


def literals(root: Path) -> List[Literal]:
    """Every quoted ISO timestamp in the test suite, with the field or keyword it is assigned to."""
    found: List[Literal] = []
    for path in sorted(root.glob("tests/*.py")):
        text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        for number, line in enumerate(text.split("\n"), start=1):
            match = LITERAL.search(line)
            if match is None:
                continue
            before = line[:match.start()]
            key = KEY_BEFORE.search(before)
            field = key.group(1) if key else ""
            if not field:
                call = CALL_BEFORE.search(before)
                field = call.group(1) if call else ""
            found.append(Literal(path.name, number, field, match.group(1)))
    return found


def report(found: Iterable[Literal], fixed: Iterable[Anchor] = (), verbose: bool = True) -> str:
    rows = list(found)
    verbose = verbose or bool([row for row in fixed if not row.relative])
    fixed_rows = [row for row in fixed if not row.relative]
    by_field = Counter(row.field for row in rows)
    sensitive = [row for row in rows if row.age_sensitive]
    by_file = Counter(row.path for row in sensitive)

    lines = ["%d literal date(s) in tests/:" % len(rows), ""]
    lines.append("  %-28s %5s  %s" % ("field", "count", "can decide an age"))
    for field, count in sorted(by_field.items(), key=lambda item: (-item[1], item[0])):
        flagged = "yes" if field in AGE_FIELDS else "no"
        lines.append("  %-28s %5d  %s" % (field or "(positional)", count, flagged))
    lines.append("")
    if not sensitive:
        lines.append("no literal sits on a field the source reads an age from")
    else:
        lines.append("%d literal(s) can decide an age, in %d file(s):" % (len(sensitive), len(by_file)))
        for path, count in sorted(by_file.items(), key=lambda item: (-item[1], item[0])):
            lines.append("  %-42s %3d" % (path, count))
        lines.append("")
        if verbose:
            lines.append("each of these tests has an expiry date of its own: build the moment from now (`_ago(days)`)")
            for row in sensitive:
                lines.append("  %s:%d  %-16s %s" % (row.path, row.line, row.field, row.value))
        else:
            lines.append("run with --list to see them one by one")
    lines.append("")
    if not fixed_rows:
        lines.append("every anchor a test measures against is built from the clock")
    else:
        lines.append("%d anchor constant(s) are a fixed date, so every age measured against them expires:" % len(fixed_rows))
        lines.append("")
        for row in fixed_rows:
            lines.append("  %s:%d  %s = %s" % (row.path, row.line, row.name, row.expression))
        lines.append("")
        lines.append("an anchor is not a literal: build it from the clock (`rebase(\"...\")`) and the ages it measures")
        lines.append("stay the ages the assertions name (round 208)")
    return "\n".join(lines)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="classify the literal dates in tests/")
    parser.add_argument("--root", default=".", help="the checkout to scan")
    parser.add_argument("--list", action="store_true", help="print every age-sensitive literal, not just counts")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a literal can decide an age")
    args = parser.parse_args(argv)

    root = Path(args.root)
    found = literals(root)
    fixed = anchors(root)
    print(report(found, fixed, verbose=args.list))
    (Path(args.root) / "var").mkdir(exist_ok=True)
    (Path(args.root) / "var" / "date-audit.txt").write_text(
        report(found, fixed) + "\n", encoding="utf-8", newline="\n"
    )
    sensitive = sum(1 for row in found if row.age_sensitive)
    fixed_count = sum(1 for row in fixed if not row.relative)
    if args.strict and sensitive:
        print("--strict: %d literal(s) can decide an age" % sensitive)
        return 1
    if args.strict and fixed_count:
        print("--strict: %d anchor constant(s) are a fixed date" % fixed_count)
        return 1
    if args.strict:
        print("--strict: no literal and no anchor can decide an age")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
