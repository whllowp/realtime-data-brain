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


def report(found: Iterable[Literal]) -> str:
    rows = list(found)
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
        lines.append("each of these tests has an expiry date of its own: build the moment from now (`_ago(days)`)")
        for row in sensitive:
            lines.append("  %s:%d  %-16s %s" % (row.path, row.line, row.field, row.value))
    return "\n".join(lines)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="classify the literal dates in tests/")
    parser.add_argument("--root", default=".", help="the checkout to scan")
    parser.add_argument("--list", action="store_true", help="print every age-sensitive literal, not just counts")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a literal can decide an age")
    args = parser.parse_args(argv)

    root = Path(args.root)
    found = literals(root)
    text = report(found)
    if not args.list:
        text = text.split("\n\n" + "each of these")[0]
    print(text)
    (Path(args.root) / "var").mkdir(exist_ok=True)
    (Path(args.root) / "var" / "date-audit.txt").write_text(report(found) + "\n", encoding="utf-8", newline="\n")
    sensitive = sum(1 for row in found if row.age_sensitive)
    if args.strict and sensitive:
        print("--strict: %d literal(s) can decide an age" % sensitive)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
