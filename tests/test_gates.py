"""Round 212: the four gates in one command, and a verdict a script can read.

Rounds 205-210 built the evidence in pieces a person had to run by hand: the seam, the audit, the 42 literals, the 11
anchors. `scripts/gates.py` runs them together and answers one question with one exit code. These tests pin the parts
that are easy to get wrong: a gate that did not run must be printed as skipped (never left out), the shifted gate must
own its own environment, and the exit code must be 2 (a build defect) rather than 1 (a debt).
"""
from __future__ import annotations

import importlib.util
import json


def _load():
    spec = importlib.util.spec_from_file_location("brian_gates", "scripts/gates.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gates = _load()


def _stub(monkeypatch, verdicts):
    """Replace the runner: `verdicts` maps a gate name to a passed flag."""
    seen = []

    def fake_run(gate, root):
        seen.append(gate.name)
        passed = verdicts.get(gate.name, True)
        return {
            "gate": gate.name,
            "what": gate.what,
            "passed": passed,
            "code": 0 if passed else 1,
            "seconds": 0.1,
            "tail": ["boom"] if not passed else ["ok"],
        }

    monkeypatch.setattr(gates, "run", fake_run)
    return seen


def test_the_four_gates_are_named_and_described() -> None:
    names = [gate.name for gate in gates.GATES]
    assert names == ["tests", "tests shifted", "dates", "lint"]
    assert all(gate.command and gate.what for gate in gates.GATES)


def test_every_gate_passing_exits_zero(monkeypatch, capsys) -> None:
    seen = _stub(monkeypatch, {})
    assert gates.main([]) == 0
    printed = capsys.readouterr().out
    assert seen == ["tests", "tests shifted", "dates", "lint"]
    assert "every gate passed: 4 of them" in printed


def test_a_failing_gate_exits_two_and_names_itself(monkeypatch, capsys) -> None:
    _stub(monkeypatch, {"dates": False})
    assert gates.main([]) == 2
    printed = capsys.readouterr().out
    assert "FAILED (1)" in printed
    assert "boom" in printed
    assert "1 gate(s) failed: dates" in printed
    assert "this is a build defect, not a debt" in printed


def test_only_runs_one_gate_and_prints_the_rest_as_skipped(monkeypatch, capsys) -> None:
    seen = _stub(monkeypatch, {})
    assert gates.main(["--only", "dates"]) == 0
    printed = capsys.readouterr().out
    assert seen == ["dates"]
    assert "tests          " in printed or "tests " in printed
    assert printed.count("not run by --only") == 3
    assert "every gate that ran passed (1), 3 skipped" in printed


def test_an_unknown_gate_is_refused_before_anything_runs(monkeypatch, capsys) -> None:
    seen = _stub(monkeypatch, {})
    assert gates.main(["--only", "nope"]) == 2
    assert seen == []
    assert "unknown gate(s): nope" in capsys.readouterr().out


def test_the_shifted_gate_sets_the_clock_and_the_others_clear_it(monkeypatch) -> None:
    monkeypatch.setenv("BRIAN_TEST_CLOCK", "2026-01-01T00:00:00+00:00")
    shifted = gates.environment("tests shifted")
    ordinary = gates.environment("tests")
    assert shifted["BRIAN_TEST_CLOCK"] == gates.SHIFT
    assert "BRIAN_TEST_CLOCK" not in ordinary
    assert ordinary.get("PYTHONPATH") == "src" or ordinary.get("PYTHONPATH", "").startswith("src")


def test_the_payload_carries_every_verdict(monkeypatch, tmp_path, capsys) -> None:
    _stub(monkeypatch, {"lint": False})
    target = tmp_path / "var" / "gates.json"
    assert gates.main(["--json-out", str(target)]) == 2
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["ok"] is False
    assert [row["gate"] for row in payload["gates"]] == ["tests", "tests shifted", "dates", "lint"]
    assert payload["skipped"] == []
    assert [row["passed"] for row in payload["gates"]] == [True, True, True, False]
    assert "wrote %s" % target in capsys.readouterr().out


def test_the_table_says_what_each_gate_proves() -> None:
    rows = [
        {"gate": "dates", "what": "no literal and no anchor can decide an age", "passed": True,
         "code": 0, "seconds": 0.2, "tail": []},
    ]
    printed = gates.format_gates(rows)
    assert "gate              verdict" in printed
    assert "no literal and no anchor can decide an age" in printed
    assert "every gate passed: 1 of them" in printed
