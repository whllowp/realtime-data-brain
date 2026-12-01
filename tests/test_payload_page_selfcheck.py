"""Round 197 (item 182): the page checks itself while printing, and says so."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def _run(capsys, *argv):
    code = cli.main(["evolve", "--payload-writers", *argv])
    return code, " ".join(capsys.readouterr().out.split())


def test_the_page_says_its_numbers_were_checked(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    code, out = _run(capsys)

    assert code == 0
    assert "numbers every number above is the count it claims" in out
    # Not `"inconsistent" in out`: that word is also a payload key on the page, so the assertion has to name the
    # finding line, not the token (a negative assertion must deny the thing, not its name).
    assert "inconsistent the page prints" not in out


def test_a_doctored_page_is_reported_where_it_is_printed(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    counts = cli.payload_page_counts()
    doctored = cli.format_payload_writers().replace(
        "brian payload writers: %d command(s)" % counts["writers"],
        "brian payload writers: %d command(s)" % (counts["writers"] + 5), 1)
    monkeypatch.setattr(cli, "format_payload_writers", lambda: doctored)

    code, out = _run(capsys)

    assert code == 2
    assert "inconsistent the page prints the header as %d and the counts say %d" % (
        counts["writers"] + 5, counts["writers"]) in out
    assert "checked 1 number(s) above do not match the counts they claim (boundary 455)" in out
    # The page still printed: the reader sees the claim next to the page that makes it, not instead of it.
    assert "numbers every number above is the count it claims" not in out


def test_the_page_and_its_payload_are_written_before_the_numbers_are_judged(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "page.json"

    code, _out = _run(capsys, "--json-out", str(target))

    assert code == 0
    assert target.exists()


def test_an_unwritable_payload_still_stops_before_the_number_check(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    blocker = tmp_path / "blocked"
    blocker.mkdir()

    code, out = _run(capsys, "--json-out", str(blocker))

    assert code == 2
    assert "cannot write the payload" in out
    assert "numbers every number above" not in out
