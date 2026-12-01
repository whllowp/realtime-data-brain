"""Round 195 (item 180): `--check` hands CI the verdict, and the sentence can be rebuilt from it."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def test_the_report_carries_the_verdict_and_the_counts():
    report = cli.payload_check_report()

    assert set(report) == set(cli.PAYLOAD_CHECK_KEYS) == set(cli.PAYLOAD_KEYS["--payload-writers --check"])
    assert report["ok"] is True
    assert report["problems"] == []
    assert report["counts"] == cli.payload_page_counts()


def test_a_problem_makes_the_report_say_so(monkeypatch):
    monkeypatch.setattr(cli, "payload_writer_problems", lambda: ["the page lists 1 and the source has 2"])

    report = cli.payload_check_report()

    assert report["ok"] is False
    assert report["problems"] == ["the page lists 1 and the source has 2"]


def test_the_sentence_is_rebuilt_from_the_counts():
    counts = cli.payload_page_counts()
    sentence = cli.payload_check_sentence(counts)

    # Round 199 (item 184): the sentence now also says how many claims read the page's numbers, so a claim table
    # that shrank cannot be read as a page that still passes (boundary 460).
    assert sentence == (
        "the page and the source agree: %d writer(s), %d file-level form(s), %d named gap(s), "
        "%d why_empty value(s), %d verified shape(s), %d source file(s), %d mechanism(s), "
        "%d claim(s) over %d sentence(s)"
        % (counts["writers"], counts["file_forms"], counts["named_gaps"], counts["why_empty_values"],
           counts["verified_shapes"], counts["source_files"], counts["mechanisms"],
           counts["claims"], counts["sentences"]))
    assert counts["claims"] == len(cli.PAYLOAD_PAGE_CLAIMS)
    assert counts["sentences"] == len(cli.PAYLOAD_PAGE_SENTENCE_KEYS)


def test_the_verifier_does_not_run_the_check_it_belongs_to():
    # The builder is a member of the check's own iteration; passing an empty problem list is what keeps it finite.
    assert set(cli._payload_check_keys()) == set(cli.PAYLOAD_CHECK_KEYS)
    assert set(cli.payload_check_report(problems=[])) == set(cli.PAYLOAD_CHECK_KEYS)


def test_the_payload_the_command_writes_rebuilds_its_sentence(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "check.json"

    assert cli.main(["evolve", "--payload-writers", "--check", "--json-out", str(target)]) == 0

    payload = json.loads(target.read_text(encoding="utf-8"))
    printed = " ".join(capsys.readouterr().out.split())
    assert payload["ok"] is True
    assert printed.endswith("checked " + " ".join(cli.payload_check_sentence(payload["counts"]).split()))


def test_a_failing_check_writes_its_problems_and_exits_2(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "payload_writer_problems", lambda: ["one thing is wrong"])
    target = tmp_path / "check.json"

    assert cli.main(["evolve", "--payload-writers", "--check", "--json-out", str(target)]) == 2

    payload = json.loads(target.read_text(encoding="utf-8"))
    out = " ".join(capsys.readouterr().out.split())
    assert payload["ok"] is False
    assert payload["problems"] == ["one thing is wrong"]
    assert "inconsistent one thing is wrong" in out
    assert "checked 1 problem(s): the page does not describe this source (boundary 392)" in out
