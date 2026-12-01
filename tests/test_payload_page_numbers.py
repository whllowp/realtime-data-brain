"""Round 196 (item 181): the page's numbers are claims, and `--check` compares them with the counts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brian import cli  # noqa: E402


def test_every_count_sentence_is_built_from_the_counts(monkeypatch):
    # Every row declared, so the page prints the whole closing block: with one undeclared the page omits the
    # paragraphs that count the declared shapes, and "the sentence is missing" would be the correct finding.
    counts = dict(cli.payload_page_counts(), writers=99, declared=99, built=7, read=2, write=90, enforced=98)
    monkeypatch.setattr(cli, "payload_page_counts", lambda: counts)

    sentences = cli.payload_page_sentences(counts)
    page = cli.format_payload_writers()

    assert sentences["header"] == "brian payload writers: 99 command(s), one writer"
    assert sentences["header"] in page
    assert sentences["declared"] in page
    assert sentences["marks"].endswith("the split is 7 built, 2 read,")
    assert "98 of the 99 declared shape(s) hand their declaration" in sentences["hand_overs"]
    assert cli.payload_page_claim_problems(page, counts) == []


def test_a_page_whose_number_disagrees_with_the_count_is_a_finding():
    counts = cli.payload_page_counts()
    page = cli.format_payload_writers().replace(
        "brian payload writers: %d command(s)" % counts["writers"],
        "brian payload writers: %d command(s)" % (counts["writers"] + 1), 1)

    problems = cli.payload_page_claim_problems(page, counts)

    assert problems == ["the page prints the header as %d and the counts say %d"
                        % (counts["writers"] + 1, counts["writers"])]


def test_a_page_that_stops_printing_a_number_is_a_finding():
    counts = cli.payload_page_counts()
    page = cli.format_payload_writers().replace("are parsed from", "are parsed out of", 1)

    problems = cli.payload_page_claim_problems(page, counts)

    assert any("no longer prints the parsed sources" in problem for problem in problems)
    assert all("unchecked (boundary 455)" in problem for problem in problems)


def test_the_split_is_checked_number_by_number():
    counts = cli.payload_page_counts()
    page = cli.format_payload_writers().replace(
        "%d built, %d read," % (counts["built"], counts["read"]),
        "%d built, %d read," % (counts["built"] + 2, counts["read"]), 1)

    problems = cli.payload_page_claim_problems(page, counts)

    assert problems == ["the page prints the split as %d and the counts say %d"
                        % (counts["built"] + 2, counts["built"])]


def test_the_real_page_passes_and_the_check_wires_it_in():
    assert cli.payload_page_claim_problems() == []
    assert cli.payload_writer_problems() == []


def test_every_claim_names_a_count_that_exists():
    counts = cli.payload_page_counts()

    # Round 198 (item 183): a claim row is (label, sentence key, pattern, count keys) -- the sentence key is what
    # makes the two tables each other's inverse.
    for label, _sentence_key, _pattern, keys in cli.PAYLOAD_PAGE_CLAIMS:
        assert keys, label
        for key in keys:
            assert key in counts, (label, key)
