"""Round 193 (item 178): tests for the mechanism counts and the reverse direction."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def test_the_mechanisms_are_counted_by_their_members():
    grouped = cli.payload_mechanisms_in_use()

    assert sorted(grouped) == sorted(cli.PAYLOAD_MECHANISMS)
    assert grouped["helper"] == ["--unrecorded"]
    assert grouped["subcommand"] == ["dataset --summary-out", "evaluate", "run"]
    assert grouped["walk"] == ["--from-queue (a walk that measured nothing)", "--from-queue (a walk)"]


def test_a_mechanism_no_exception_claims_is_a_finding(monkeypatch):
    mechanisms = dict(cli.PAYLOAD_MECHANISMS)
    mechanisms["decorator"] = "the write site sits inside a decorator that swallows the flag"
    monkeypatch.setattr(cli, "PAYLOAD_MECHANISMS", mechanisms)

    problems = cli.payload_exception_problems()

    assert services(problems) == [
        "the mechanism 'decorator' is named in PAYLOAD_MECHANISMS and no exception claims it, "
        "so it explains nothing (boundary 451)"
    ]


def services(problems):
    return [line for line in problems if "explains nothing (boundary 451)" in line]


def test_every_mechanism_here_is_claimed_by_an_exception():
    assert services(cli.payload_exception_problems()) == []
    assert all(cli.payload_mechanisms_in_use().values())


def test_the_page_counts_the_mechanisms_in_use():
    page = cli.format_payload_writers()

    assert "3 of the 3 mechanism(s) here are claimed by at least one exception" in page
    assert "with no object, so `--check` reports it (boundary 451)." in page
    assert "  helper      (1) " in page
    assert "  subcommand  (3) " in page
    assert "  walk        (2) " in page


def test_the_page_counts_an_unused_mechanism_as_unused(monkeypatch):
    mechanisms = dict(cli.PAYLOAD_MECHANISMS)
    mechanisms["decorator"] = "the write site sits inside a decorator that swallows the flag"
    monkeypatch.setattr(cli, "PAYLOAD_MECHANISMS", mechanisms)

    page = cli.format_payload_writers()

    assert "3 of the 4 mechanism(s) here are claimed by at least one exception" in page
    assert "decorator" not in page  # an unused mechanism has no group to print
    assert all(len(line) <= 170 for line in page.splitlines())


def test_the_check_counts_the_mechanisms_it_checked(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    assert cli.main(["evolve", "--payload-writers", "--check"]) == 0

    printed = " ".join(capsys.readouterr().out.split())
    assert "3 mechanism(s)" in printed
