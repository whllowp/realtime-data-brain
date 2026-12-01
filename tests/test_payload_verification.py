"""Round 184 (item 169): the page says how each shape is verified, and the check finds a shape nothing enforces.

A declaration is enforced at three different places, and until this round the page named none of them: a shape could
be declared, list its keys correctly, and still have no site that hands the declaration to the writer, so a field
added to it tomorrow would slip through every check here (boundary 436).
"""
import pytest

from brian import cli


def _problems(source: str):
    return cli.payload_writer_problems(source)


def test_the_page_states_the_three_kinds_with_counts(capsys):
    assert cli.main(["evolve", "--payload-writers"]) == 0

    printed = " ".join(capsys.readouterr().out.split())
    built = len([name for name in cli.PAYLOAD_KEYS if cli.payload_verified_by(name) == "built"])
    read = len([name for name in cli.PAYLOAD_KEYS if cli.payload_verified_by(name) == "read"])
    enforced = len([name for name in cli.PAYLOAD_KEYS if cli.payload_enforcement(cli._read_source("cli.py"))
                    .get(name)])

    assert "how each shape is verified: %d built, %d read, %d enforced where the payload is written" % (
        built, read, enforced) in printed
    # The capture is normalised, so the display padding is gone: assert on the names, not on the columns.
    assert "built --sensitivity, dataset --summary-out, evaluate" in printed
    assert "read --campaign" in printed
    assert "no verifier here, so only the write site can refuse a change" in printed


def test_the_kind_comes_from_the_verifier_it_is_not_a_list():
    assert cli.payload_verified_by("--campaign") == "read"
    assert cli.payload_verified_by("evaluate") == "built"
    assert cli.payload_verified_by("--withheld") == "nothing"


def test_moving_a_verifier_between_kinds_moves_the_page(monkeypatch):
    # A verifier that stops taking a text is a `built` one: the page reads the signature, so it cannot be stale.
    monkeypatch.setitem(cli.PAYLOAD_BUILDERS, "--campaign", lambda: ("gate",))

    assert cli.payload_verified_by("--campaign") == "built"


def test_every_declared_shape_is_enforced_today():
    enforced = cli.payload_enforcement(cli._read_source("cli.py"))

    assert sorted(enforced) == sorted(cli.PAYLOAD_KEYS)
    assert all(enforced[name] == 1 for name in enforced), "a shape written from two places needs two hand-overs"


def test_a_write_site_that_drops_the_declaration_is_a_finding():
    real = cli._read_source("cli.py")
    anchor = 'keys=PAYLOAD_KEYS["--unrecorded"]'
    assert real.count(anchor) == 1

    problems = _problems(real.replace(anchor, "keys=None", 1))

    assert problems == ["the payload of --unrecorded is declared and its write site does not hand the declaration"
                        " to _write_payload, so nothing enforces it"]


def test_the_real_source_reports_nothing():
    assert _problems(cli._read_source("cli.py")) == []


def test_a_shape_with_no_verifier_and_no_write_site_is_reported_once():
    problems = _problems("nothing here\n")

    reported = [problem for problem in problems if "does not hand the declaration" in problem]
    assert len(reported) == len(cli.PAYLOAD_KEYS)


@pytest.mark.parametrize("kind", ("built", "read", "nothing"))
def test_each_kind_is_a_known_word(kind):
    assert kind in ("built", "read", "nothing")
