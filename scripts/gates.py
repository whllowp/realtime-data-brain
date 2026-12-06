"""The three gates that prove the suite no longer reads the day it runs on, in one command.

Rounds 205-210 built the evidence one piece at a time: a clock seam (`tests/clock.py`), a static audit of the literal
dates and the anchors (`scripts/audit_dates.py`), and 42 suspects + 11 anchors moved onto `rebase`. Each of those is a
command a person ran by hand, and three of them have to agree before "the dates are fine" is a fact:

  tests            the suite on the ordinary clock
  tests shifted    the same suite with `BRIAN_TEST_CLOCK` set — the only gate that measures rather than suspects
  dates            `scripts/audit_dates.py --strict`: no literal and no anchor can decide an age
  lint             `pyflakes src tests scripts` — cheap, and it is the gate every round already used

The verdict is a table plus a payload, and the exit code is one number: 0 when every gate passed, 2 when one did not
(a build defect, not a debt — there is nothing to pay, only something to fix). A gate that was not run is printed as
`skipped`, never left out: a report that silently drops a family reads as "everything passed".
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

SHIFT = "2027-06-01T00:00:00+00:00"


class Gate(NamedTuple):
    name: str
    command: List[str]
    what: str


GATES: tuple = (
    Gate("tests", [sys.executable, "-m", "pytest", "tests", "-p", "no:cacheprovider", "--tb=no", "-q"],
         "the suite on the ordinary clock"),
    Gate("tests shifted", [sys.executable, "-m", "pytest", "tests", "-p", "no:cacheprovider", "--tb=no", "-q"],
         "the suite with BRIAN_TEST_CLOCK=%s" % SHIFT),
    Gate("dates", [sys.executable, "scripts/audit_dates.py", "--strict"],
         "no literal and no anchor can decide an age"),
    Gate("lint", [sys.executable, "-m", "pyflakes", "src", "tests", "scripts"],
         "no unused name and no undefined one"),
)


def shifted(name: str) -> bool:
    return name == "tests shifted"


def environment(name: str) -> Dict[str, str]:
    """The gate's own environment: the shifted gate sets the clock, every other gate makes sure it is unset."""
    env = dict(os.environ)
    env.pop("BRIAN_TEST_CLOCK", None)
    if shifted(name):
        env["BRIAN_TEST_CLOCK"] = SHIFT
    env.setdefault("PYTHONPATH", "src")
    return env


def run(gate: Gate, root: Path) -> Dict[str, object]:
    """One gate: its verdict, how long it took, and the last lines of its output."""
    started = time.time()
    done = subprocess.run(  # noqa: S603 - the commands are this file's own table
        gate.command,
        cwd=str(root),
        env=environment(gate.name),
        capture_output=True,
        text=True,
    )
    output = (done.stdout or "") + (done.stderr or "")
    lines = [line for line in output.replace("\r\n", "\n").split("\n") if line.strip()]
    return {
        "gate": gate.name,
        "what": gate.what,
        "passed": done.returncode == 0,
        "code": done.returncode,
        "seconds": round(time.time() - started, 1),
        "tail": lines[-3:],
    }


def format_gates(rows: List[Dict[str, object]], skipped: List[str] = ()) -> str:
    lines = ["gate              verdict   seconds  what"]
    for row in rows:
        lines.append(
            "%-17s %-9s %7.1f  %s" % (
                str(row["gate"])[:17],
                "passed" if row["passed"] else "FAILED (%s)" % row["code"],
                float(row["seconds"]),
                row["what"],
            )
        )
        if not row["passed"]:
            for line in row["tail"]:  # type: ignore[union-attr]
                lines.append("    %s" % line)
    for name in skipped:
        lines.append("%-17s %-9s %7s  not run by --only" % (name[:17], "skipped", "-"))
    failed = [str(row["gate"]) for row in rows if not row["passed"]]
    if failed:
        lines.append("")
        lines.append("%d gate(s) failed: %s" % (len(failed), ", ".join(failed)))
        lines.append("this is a build defect, not a debt: something in the tree has to be fixed")
    else:
        lines.append("")
        lines.append("every gate passed: %d of them" % len(rows) if not skipped else
                     "every gate that ran passed (%d), %d skipped" % (len(rows), len(skipped)))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="run the gates that prove the dates no longer bite")
    parser.add_argument("--root", default=".", help="the checkout to run in")
    parser.add_argument("--only", action="append", default=[], metavar="GATE",
                        help="run one gate (repeatable); every other gate is printed as skipped")
    parser.add_argument("--json-out", default=None, help="write the verdicts here")
    args = parser.parse_args(argv)

    root = Path(args.root)
    wanted = list(args.only)
    unknown = [name for name in wanted if name not in {gate.name for gate in GATES}]
    if unknown:
        print("unknown gate(s): %s -- the gates are %s" % (
            ", ".join(unknown), ", ".join(gate.name for gate in GATES)))
        return 2

    rows: List[Dict[str, object]] = []
    skipped: List[str] = []
    for gate in GATES:
        if wanted and gate.name not in wanted:
            skipped.append(gate.name)
            continue
        rows.append(run(gate, root))

    print(format_gates(rows, skipped))
    payload = {"gates": rows, "skipped": skipped, "ok": all(bool(row["passed"]) for row in rows)}
    if args.json_out:
        target = Path(args.json_out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print("wrote %s" % args.json_out)
    return 0 if payload["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
