"""Round 194 (item 179): the inventory page hands a script the same numbers it prints."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def test_the_report_is_the_pages_own_payload():
    report = cli.payload_page_report()

    assert set(report) == set(cli.PAYLOAD_PAGE_KEYS)
    assert set(report) == set(cli.PAYLOAD_KEYS["--payload-writers"])
    assert set(cli._payload_writers_keys()) == set(report)


def test_the_counts_are_the_numbers_the_page_prints():
    counts = cli.payload_page_counts()
    page = cli.format_payload_writers()

    assert "brian payload writers: %d command(s), one writer" % counts["writers"] in page
    assert "A payload's keys are declared for %d row(s)" % counts["declared"] in page
    assert ("write sites: %d in src/brian/cli.py, 0 in src/brian/campaign.py"
            % counts["writers"]) in page
    assert "%d of the %d declared shape(s) are written where no single branch names them" % (
        counts["exceptions"], counts["declared"]) in page
    assert ("each row ends with how its payload is verified -- (built), (read), (write) -- and the split is "
            "%d built, %d read," % (counts["built"], counts["read"])) in page


def test_the_counts_are_not_a_second_copy_of_the_tables():
    counts = cli.payload_page_counts()

    assert counts["writers"] == len(cli.PAYLOAD_WRITERS)
    assert counts["declared"] == len(cli.PAYLOAD_KEYS)
    assert counts["verified_shapes"] == len(cli.PAYLOAD_BUILDERS)
    assert counts["mechanisms"] == len(cli.PAYLOAD_MECHANISMS)
    assert counts["exceptions"] == len(cli.PAYLOAD_ENFORCE_ELSEWHERE)
    assert counts["built"] + counts["read"] + counts["write"] == counts["writers"]


def test_every_row_carries_the_word_the_page_prints():
    rows = cli.payload_page_rows()
    marks = cli.payload_marks()

    assert [row["command"] for row in rows] == [command for command, _payload, _kind in cli.PAYLOAD_WRITERS]
    assert all(row["mark"] == marks[row["command"]] for row in rows)
    assert all(row["declared"] == (row["command"] in cli.PAYLOAD_KEYS) for row in rows)


def test_the_vocabulary_and_the_exceptions_travel_with_the_report():
    report = cli.payload_page_report()

    assert [item["value"] for item in report["why_empty"]] == [value for value, _ in cli.WHY_EMPTY_REASONS]
    assert report["mechanisms"] == cli.payload_mechanisms_in_use()
    assert report["exceptions"] == dict(sorted(cli.PAYLOAD_ENFORCE_ELSEWHERE.items()))


def test_the_command_writes_the_payload_it_printed(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "page.json"

    assert cli.main(["evolve", "--payload-writers", "--json-out", str(target)]) == 0

    payload = json.loads(target.read_text(encoding="utf-8"))
    assert set(payload) == set(cli.PAYLOAD_KEYS["--payload-writers"])
    assert payload["counts"]["writers"] == len(cli.PAYLOAD_WRITERS)
    assert ("wrote %s" % target) in " ".join(capsys.readouterr().out.split())


def test_an_unwritable_payload_still_prints_the_page(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    # A parent directory that does not exist is created (round 141), so the unwritable case is a path that is a
    # directory: `_write_payload` renames its temp file onto it and the rename fails.
    (tmp_path / "adir").mkdir()

    assert cli.main(["evolve", "--payload-writers", "--json-out", "adir"]) == 2

    out = " ".join(capsys.readouterr().out.split())
    assert "brian payload writers:" in out
    assert "nothing was recorded: this command only reports, so only its export is missing" in out


def test_the_check_passes_on_the_real_tree(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    assert cli.main(["evolve", "--payload-writers", "--check"]) == 0
