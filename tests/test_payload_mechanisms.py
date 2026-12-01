"""Round 192 (item 177): the six exceptions name a mechanism, and `--check` confirms the write site is where it says."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def _sites(monkeypatch, **overrides):
    """The real sites, with one shape's recorded position replaced -- the check reads the position, not the prose."""
    real = cli.payload_enforcement_sites
    monkeypatch.setattr(cli, "payload_enforcement_sites",
                        lambda text: [dict(site, **overrides.get(site["command"], {})) for site in real(text)])


def test_every_exception_names_a_mechanism():
    for command in cli.PAYLOAD_ENFORCE_ELSEWHERE:
        assert command in cli.PAYLOAD_EXCEPTION_KINDS, command
        assert cli.PAYLOAD_EXCEPTION_KINDS[command] in cli.PAYLOAD_MECHANISMS


def test_the_real_exceptions_are_where_their_mechanism_says():
    assert cli.payload_exception_problems() == []


def test_a_subcommand_claim_is_checked_against_the_dispatch_table(monkeypatch):
    # `cmd_evolve` is dispatched, but not for evaluate: the claim is "the parser hands this subcommand here", and
    # only the recorded function can answer it (round 192).
    _sites(monkeypatch, evaluate={"function": "progress"})

    problems = cli.payload_exception_problems()

    assert len(problems) == 1
    assert "the exception for evaluate says a subcommand writes it" in problems[0]
    assert "'progress' is not an entry point the parser dispatches" in problems[0]


def test_a_dispatched_subcommand_function_satisfies_the_claim(monkeypatch):
    _sites(monkeypatch, **{"dataset --summary-out": {"function": "cmd_export"}})

    assert cli.payload_exception_problems() == []


def test_a_helper_claim_is_checked_against_the_recorded_function(monkeypatch):
    _sites(monkeypatch, **{"--unrecorded": {"function": "cmd_evolve"}})

    problems = cli.payload_exception_problems()

    assert "the exception for --unrecorded says a helper writes it" in problems[0]
    assert "'cmd_evolve'" in problems[0]


def test_a_walk_claim_is_checked_against_the_recorded_chain(monkeypatch):
    _sites(monkeypatch, **{"--from-queue (a walk)": {"chain": []}})

    problems = cli.payload_exception_problems()

    assert "the exception for --from-queue (a walk) says the queue walk writes it" in problems[0]


def test_an_exception_without_a_kind_is_a_finding(monkeypatch):
    kinds = dict(cli.PAYLOAD_EXCEPTION_KINDS)
    del kinds["run"]
    monkeypatch.setattr(cli, "PAYLOAD_EXCEPTION_KINDS", kinds)

    problems = cli.payload_exception_problems()

    assert any("run is excepted from the branch check" in line for line in problems)
    assert any("PAYLOAD_EXCEPTION_KINDS names the mechanism" in line for line in problems)


def test_an_unknown_mechanism_is_a_finding(monkeypatch):
    kinds = dict(cli.PAYLOAD_EXCEPTION_KINDS)
    kinds["run"] = "vibes"
    monkeypatch.setattr(cli, "PAYLOAD_EXCEPTION_KINDS", kinds)

    problems = cli.payload_exception_problems()

    assert "the exception for run names the mechanism 'vibes' and no mechanism here explains it" in problems


def test_a_mechanism_that_explains_nothing_is_a_finding(monkeypatch):
    kinds = dict(cli.PAYLOAD_EXCEPTION_KINDS)
    kinds["--repair-links --apply"] = "helper"
    monkeypatch.setattr(cli, "PAYLOAD_EXCEPTION_KINDS", kinds)

    problems = cli.payload_exception_problems()

    assert any("names a mechanism and is not excepted from the branch check" in line for line in problems)


def test_a_comment_line_does_not_become_part_of_the_statement_below_it():
    source = ("# ---- eval ----\n"
              "def cmd_eval(args):\n"
              "    if args.json_out:\n"
              '        _write_payload(args.json_out, payload, keys=PAYLOAD_KEYS["evaluate"])\n')

    statements = cli.payload_logical_statements(source)
    sites = cli.payload_enforcement_sites(source)

    assert statements[0]["text"].startswith("def cmd_eval(")
    assert statements[0]["indent"] == 0
    assert sites[0]["function"] == "cmd_eval"


def test_the_page_groups_the_exceptions_by_mechanism():
    page = cli.format_payload_writers()

    for kind, sentence in cli.PAYLOAD_MECHANISMS.items():
        assert sentence in page, kind
    assert "by the mechanism that keeps it out of the chain" in page
    assert "the mechanism says it is (boundary 450)" in page
    for command, reason in cli.PAYLOAD_ENFORCE_ELSEWHERE.items():
        assert command in page
        assert reason in page
