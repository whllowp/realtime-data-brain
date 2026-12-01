"""Round 191 (item 176): the write sites are counted per parsed source, so a second one cannot write silently."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402

LEAK = '''

def leak(args, payload):
    return _write_payload(args.json_out, payload)
'''


def _with_write_site(monkeypatch, name="campaign.py", times=1):
    real = cli._read_source

    def fake(asked):
        text = real(asked)
        if asked == name:
            return text + LEAK * times
        return text

    monkeypatch.setattr(cli, "_read_source", fake)


def test_the_real_sources_split_the_write_sites_the_way_the_table_assumes():
    counts = dict(cli.payload_source_calls())

    assert list(counts) == ["src/brian/%s" % name for name in cli.PAYLOAD_SOURCE_FILES]
    assert counts["src/brian/cli.py"] == len(cli.PAYLOAD_WRITERS)
    assert counts["src/brian/campaign.py"] == 0


def test_the_real_tree_has_no_write_site_outside_the_counted_file():
    assert cli.payload_source_call_problems() == []


def test_a_write_site_in_the_other_file_is_a_finding_naming_it(monkeypatch):
    _with_write_site(monkeypatch)

    problems = cli.payload_source_call_problems()

    assert len(problems) == 1
    assert "src/brian/campaign.py hands a payload to the writer 1 time(s)" in problems[0]
    assert "the table counts one file's write sites" in problems[0]


def test_two_write_sites_are_two(monkeypatch):
    _with_write_site(monkeypatch, times=2)

    problems = cli.payload_source_call_problems()

    assert len(problems) == 1
    assert "2 time(s)" in problems[0]


def test_the_check_carries_it(monkeypatch):
    _with_write_site(monkeypatch)

    assert any("campaign.py hands a payload" in line for line in cli.payload_writer_problems())


def test_the_page_says_where_the_write_sites_are():
    page = cli.format_payload_writers()

    assert ("write sites: %d in src/brian/cli.py, 0 in src/brian/campaign.py"
            % cli.payload_page_counts()["writers"]) in page
    assert "a second file cannot start writing payloads unnoticed (boundary 447)" in page


def test_an_unreadable_source_counts_as_none_instead_of_crashing(monkeypatch):
    real = cli._read_source

    def fake(name):
        if name == "campaign.py":
            raise OSError("gone")
        return real(name)

    monkeypatch.setattr(cli, "_read_source", fake)

    counts = dict(cli.payload_source_calls())

    assert counts["src/brian/campaign.py"] == 0
    assert cli.payload_source_call_problems() == []
