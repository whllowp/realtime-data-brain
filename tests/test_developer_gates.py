"""Round 213 (item 197): the loop's verdict learns whether the tree it lives in passes its own gates.

The gate charges two of `scripts/gates.py`'s four gates -- `dates` and `lint`, 3 s together -- and names the two suites
it did not ask. These tests pin the three states a payload can now be in (`developer_gates` absent, green, red), the
charge code (2: a build defect is not a debt), and the rule that a report pays nothing for a check it did not run.
"""
from __future__ import annotations

import json

import pytest

from brian import cli


def _red(**kwargs):
    base = {"ok": False, "failed": ["lint"], "ran": ["dates", "lint"], "why": "", "seconds": 2.4,
            "not_asked": ["tests", "tests shifted"]}
    base.update(kwargs)
    return base


def test_the_gates_are_the_two_whose_cost_fits_a_verdict() -> None:
    assert cli.DEVELOPER_GATES == ("dates", "lint")


def test_a_green_tree_is_named_and_charges_nothing(capsys) -> None:
    into = {}
    green = {"ok": True, "failed": [], "ran": ["dates", "lint"], "why": "", "seconds": 2.9,
             "not_asked": ["tests", "tests shifted"]}
    assert cli._strict_exit(True, 0, 0, 0, developer=green, into=into) == 0
    printed = capsys.readouterr().out
    assert "developer gates   the tree's own gates passed: dates, lint in 2.9 s" in printed
    assert "not asked here (they cost minutes, boundary 456): tests, tests shifted" in printed
    assert into["charges"] == []


def test_a_red_tree_is_a_build_defect_not_a_debt(capsys) -> None:
    into = {}
    assert cli._strict_exit(True, 0, 0, 0, developer=_red(), into=into) == 2
    printed = capsys.readouterr().out
    assert "developer gates   the tree's own gates did not pass: lint" in printed
    assert "this is a build defect, not a debt" in printed
    assert into["charges"] == [{"rule": "developer gates", "count": 1, "code": 2}]


def test_a_report_keeps_the_finding_and_charges_nothing(capsys) -> None:
    into = {}
    assert cli._strict_exit(False, 0, 0, 0, developer=_red(), into=into) == 0
    printed = capsys.readouterr().out
    assert "next check        would charge 1 item(s): developer gates" in printed
    assert into["would_charge"] == [{"rule": "developer gates", "count": 1, "code": 2}]
    assert into["charges"] == []


def test_no_flag_says_nothing_about_the_tree() -> None:
    into = {}
    assert cli._strict_exit(True, 0, 0, 0, developer=None, into=into) == 0
    assert into["charges"] == []
    assert "developer_gates" not in into


def test_the_flag_without_strict_is_refused(capsys, monkeypatch) -> None:
    monkeypatch.setattr(cli, "developer_gates", lambda root: pytest.fail("the gates must not run"))
    assert cli.main(["evolve", "--audit", "--with-developer-gates"]) == 2
    assert "--with-developer-gates charges a --strict verdict" in capsys.readouterr().out


def test_the_payload_carries_the_verdict_when_asked(monkeypatch, tmp_path, capsys) -> None:
    seen = []

    def fake(root):
        seen.append(root)
        return {"ok": True, "failed": [], "ran": ["dates", "lint"], "why": "", "seconds": 3.0,
                "not_asked": ["tests", "tests shifted"]}

    monkeypatch.setattr(cli, "developer_gates", fake)
    target = tmp_path / "gate.json"
    assert cli.main(["evolve", "--audit", "--strict", "--with-developer-gates", "--json-out", str(target)]) in (0, 1)
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert len(seen) == 1
    assert payload["gate"]["developer_gates"]["ok"] is True
    assert payload["gate"]["developer_gates"]["not_asked"] == ["tests", "tests shifted"]


def test_a_report_never_runs_the_gates(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli, "developer_gates", lambda root: pytest.fail("a report must not pay for a verdict"))
    assert cli.main(["evolve", "--audit"]) in (0, 1)
