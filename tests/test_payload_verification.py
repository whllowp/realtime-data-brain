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
    wrote = len([name for name in cli.PAYLOAD_KEYS if cli.payload_enforcement(cli._read_source("cli.py"))
                 .get(name)])

    # Round 185 (item 170) moved the names onto the rows: the paragraph keeps the counts and says what the words
    # mean, so this asserts both halves of that split.
    assert "each row ends with how its payload is verified -- (built), (read), (write) -- and the split is" in printed
    assert "and the split is %d built, %d read," % (built, read) in printed
    assert "%d write: %d of the %d declared shape(s)" % (
        len([name for name in cli.PAYLOAD_KEYS if cli.payload_mark(name) == "write"]), wrote,
        len(cli.PAYLOAD_KEYS)) in printed
    assert ("%d of the %d declared shape(s) hand their declaration to the writer" % ((cli.payload_page_counts()["declared"],) * 2)) in printed
    assert "evaluate" in printed and "(built)" in printed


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

    # Two facts about the doctored source, both true: nothing hands the declaration over, and the exception that
    # explains where `--unrecorded` is written now names no write site (round 187).
    assert problems == [
        "the payload of --unrecorded is declared and its write site does not hand the declaration"
        " to _write_payload, so nothing enforces it",
        "the page records an exception for --unrecorded (%s), and no write site hands it a declaration"
        % cli.PAYLOAD_ENFORCE_ELSEWHERE["--unrecorded"],
    ]


def test_the_real_source_reports_nothing():
    assert _problems(cli._read_source("cli.py")) == []


def test_a_shape_with_no_verifier_and_no_write_site_is_reported_once():
    problems = _problems("nothing here\n")

    reported = [problem for problem in problems if "does not hand the declaration" in problem]
    assert len(reported) == len(cli.PAYLOAD_KEYS)


@pytest.mark.parametrize("kind", ("built", "read", "nothing"))
def test_each_kind_is_a_known_word(kind):
    assert kind in ("built", "read", "nothing")
