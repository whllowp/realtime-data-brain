"""Round 190 (item 175): the compound-head vocabulary is checked against every parsed source, named per file."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def _heads(monkeypatch, *dropped):
    full = cli.PAYLOAD_BRANCH_HEADS
    monkeypatch.setattr(cli, "PAYLOAD_BRANCH_HEADS", tuple(head for head in full if head not in dropped))


def test_every_parsed_source_reports_the_heads_it_uses():
    heads = dict(cli.payload_source_heads())

    assert set(heads) == {"src/brian/%s" % name for name in cli.PAYLOAD_SOURCE_FILES}
    for label, used in heads.items():
        assert used, label
        assert "if" in used, label


def test_the_real_sources_have_no_header_problem():
    for name in cli.PAYLOAD_SOURCE_FILES:
        assert cli.payload_header_problems(cli._read_source(name), "src/brian/" + name) == []


def test_a_head_the_reader_lacks_is_reported_in_every_file_that_uses_it(monkeypatch):
    _heads(monkeypatch, "try")

    problems = [line for line in cli.payload_writer_problems() if "compound head" in line]

    assert len(problems) == 2
    assert any("src/brian/cli.py uses the compound head 'try'" in line for line in problems)
    assert any("src/brian/campaign.py uses the compound head 'try'" in line for line in problems)


def test_a_head_only_one_source_uses_names_only_that_file(monkeypatch):
    _heads(monkeypatch, "with")

    problems = [line for line in cli.payload_writer_problems() if "compound head" in line]

    assert len(problems) == 1
    assert "src/brian/cli.py uses the compound head 'with'" in problems[0]
    assert "campaign.py" not in problems[0]


def test_the_page_lists_the_heads_of_each_parsed_source():
    page = cli.format_payload_writers()

    assert "the heads each parsed source uses (2 source file(s))" in page
    for label, used in cli.payload_source_heads():
        assert "%s" % label in page
        assert "(%d)" % len(used) in page


def test_an_unreadable_source_prints_as_unreadable(monkeypatch):
    real = cli._read_source

    def fake(name):
        if name == "campaign.py":
            raise OSError("gone")
        return real(name)

    monkeypatch.setattr(cli, "_read_source", fake)

    heads = dict(cli.payload_source_heads())
    assert heads["src/brian/campaign.py"] == []
    assert "(unreadable)" in cli.format_payload_writers()


def test_the_exception_table_says_what_share_of_the_shapes_it_covers():
    page = cli.format_payload_writers()

    assert ("%d of the %d declared shape(s) are written where no single branch names them"
            % (len(cli.PAYLOAD_ENFORCE_ELSEWHERE), len(cli.PAYLOAD_KEYS))) in page
    assert "so the exception table cannot grow quietly" in page
