"""Round 183 (item 168): a source handed to the check reaches every reader of that file.

`payload_writer_problems(source=text)` used to scan `text` for the inventory and then let `_campaign_keys()` read
`cli.py` from disk: a caller who passed a source was trusting a check that had only half looked at it, and the half
it skipped was the one that reads branch assignments (boundary 434).
"""
import pytest

from brian import cli

BRANCH_ANCHOR = '        payload["gate"] = gate_report'


def _doctored(text: str) -> str:
    assert text.count(BRANCH_ANCHOR) == 1
    return text.replace(BRANCH_ANCHOR, BRANCH_ANCHOR + '\n        payload["ghost_of_this_proof"] = 1', 1)


def test_the_real_source_passes():
    assert cli.payload_writer_problems(cli._read_source("cli.py")) == []


def test_a_source_handed_to_the_check_reaches_the_campaign_reader():
    problems = cli.payload_writer_problems(_doctored(cli._read_source("cli.py")))

    assert any("--campaign has the key(s) ghost_of_this_proof" in problem for problem in problems)
    assert len(problems) == 1


def test_the_campaign_reader_uses_the_text_it_is_given():
    text = cli._read_source("cli.py")
    doctored = _doctored(text)

    assert "ghost_of_this_proof" not in set(cli._campaign_keys(text))
    assert "ghost_of_this_proof" in set(cli._campaign_keys(doctored))


def test_the_class_source_is_still_read_from_disk():
    # The parameter is the text of *this* file; `campaign.py` is a different file and the reader never claimed it.
    text = cli._read_source("cli.py")
    doctored = _doctored(text)
    from_text = set(cli._campaign_keys(doctored))
    from_disk = set(cli._campaign_keys())

    assert from_text != from_disk
    assert len(from_text - from_disk) == 1
    assert not from_disk - from_text


def test_a_source_read_as_raw_bytes_is_normalised_before_it_is_parsed():
    # This file is CRLF on disk, and a caller that reads bytes hands over the `\r` too (round 179's lesson, now on
    # the caller's side): the reader normalises, so both readers see the same shape either way (boundary 435).
    text = cli._read_source("cli.py")
    assert set(cli._campaign_keys(text.replace("\n", "\r\n"))) == set(cli._campaign_keys())


def test_no_text_means_the_disk_and_the_declaration_agree():
    assert set(cli._campaign_keys()) == set(cli.PAYLOAD_KEYS["--campaign"])


def test_a_one_parameter_builder_receives_the_text_and_the_others_do_not(monkeypatch):
    seen = []

    def builder(*args):
        seen.append(len(args))
        # A verifier marked (read) must actually read something (round 186), so this stub reads and ignores it.
        cli._read_source("cli.py")
        return ("gate",)

    # "gate" also appears in the source, so the inventory scan has nothing to say about this row either.
    monkeypatch.setitem(cli.PAYLOAD_BUILDERS, "evaluate", builder)
    monkeypatch.setitem(cli.PAYLOAD_KEYS, "evaluate", ("gate",))

    # The three real builders take no argument (they build the object), so they still run untouched; the patched
    # one takes one and is a reader of this file, so it gets the text.
    assert cli.payload_writer_problems(cli._read_source("cli.py")) == []
    assert seen == [1]


def test_the_page_states_the_one_text_rule(capsys):
    assert cli.main(["evolve", "--payload-writers"]) == 0

    printed = " ".join(capsys.readouterr().out.split())
    assert "Every reader of src/brian/cli.py is handed one text" in printed
    assert "not half of it (boundary 434)" in printed


@pytest.mark.parametrize("name", ("cli.py", "campaign.py"))
def test_each_source_is_still_readable(name):
    assert cli._read_source(name).strip()
