"""Round 198 (item 183): the claim table and the sentence list are each other's inverse."""

import re

import pytest

from brian import cli


def _claims_by_sentence():
    return {row[1]: row for row in cli.PAYLOAD_PAGE_CLAIMS}


def test_every_sentence_that_prints_a_number_has_a_claim():
    claimed = {row[1] for row in cli.PAYLOAD_PAGE_CLAIMS}
    assert claimed == set(cli.PAYLOAD_PAGE_SENTENCE_KEYS)


def test_every_claim_reads_a_sentence_that_exists():
    problems = cli.payload_page_claim_table_problems()
    assert not [item for item in problems if "has no such sentence" in item]


def test_every_claim_reads_a_count_that_exists():
    problems = cli.payload_page_claim_table_problems()
    assert not [item for item in problems if "no such count" in item]


def test_every_claim_still_matches_the_sentence_it_names():
    counts = cli.payload_page_counts()
    sentences = cli.payload_page_sentences(counts)
    for label, sentence_key, pattern, keys in cli.PAYLOAD_PAGE_CLAIMS:
        sentence = sentences.get(sentence_key)
        if sentence is None:
            continue  # the undeclared rows print nothing while every row is declared
        match = re.search(pattern, sentence)
        assert match is not None, (label, sentence_key, sentence)
        assert len(match.groups()) == len(keys), (label, len(match.groups()), len(keys))


def test_a_sentence_with_no_claim_is_a_finding(monkeypatch):
    saved = cli.PAYLOAD_PAGE_CLAIMS
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS",
                        tuple(row for row in saved if row[1] != "undeclared"))
    problems = cli.payload_page_claim_table_problems()
    assert any("the sentence 'undeclared' carries a number and no claim reads it" in item for item in problems)


def test_a_claim_for_a_sentence_that_does_not_exist_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS",
                        cli.PAYLOAD_PAGE_CLAIMS + (("the ghost", "nowhere", r"ghost (\d+)", ("writers",)),))
    problems = cli.payload_page_claim_table_problems()
    assert any("the claim for the ghost reads the sentence 'nowhere'" in item for item in problems)


def test_a_claim_whose_pattern_stops_matching_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS",
                        tuple((row[0], row[1], r"a pattern that matches nothing (\d+)", row[3])
                              if row[1] == "header" else row
                              for row in cli.PAYLOAD_PAGE_CLAIMS))
    problems = cli.payload_page_claim_table_problems()
    assert any("the claim for the header no longer matches the sentence it reads" in item for item in problems)


def test_a_claim_reading_a_count_that_is_not_there_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS",
                        tuple((row[0], row[1], row[2], ("ghost_count",))
                              if row[1] == "mechanisms" else row
                              for row in cli.PAYLOAD_PAGE_CLAIMS))
    problems = cli.payload_page_claim_table_problems()
    assert any("reads the count 'ghost_count' and payload_page_counts() has no such count" in item
               for item in problems)


def test_the_undeclared_claim_matches_once_a_row_is_undeclared():
    counts = dict(cli.payload_page_counts(), writers=cli.payload_page_counts()["writers"] + 2, undeclared=2)
    sentences = cli.payload_page_sentences(counts)
    assert "2 row(s) not declared here" in sentences["undeclared"]
    assert cli.payload_page_claim_table_problems(counts) == []


def test_the_undeclared_sentence_reads_the_count_not_a_difference():
    counts = dict(cli.payload_page_counts())
    counts["writers"] = counts["writers"] + 3  # the tables moved away from the count
    counts["undeclared"] = 1
    sentences = cli.payload_page_sentences(counts)
    assert "1 row(s) not declared here" in sentences["undeclared"]
    assert "4 row(s) not declared here" not in sentences["undeclared"]
    assert cli.payload_page_claim_table_problems(counts) == []


def test_the_real_table_is_its_own_inverse():
    assert cli.payload_page_claim_table_problems() == []


@pytest.mark.parametrize("key", sorted(cli.PAYLOAD_PAGE_SENTENCE_KEYS))
def test_each_sentence_key_is_claimed_exactly_once(key):
    assert len([row for row in cli.PAYLOAD_PAGE_CLAIMS if row[1] == key]) == 1


def test_the_undeclared_count_is_in_the_counts():
    counts = cli.payload_page_counts()
    assert counts["undeclared"] == counts["writers"] - counts["declared"]


def test_the_check_runs_the_inverse_check(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIM_TABLE_PROBLEMS_SEEN", True, raising=False)
    real = cli.payload_page_claim_table_problems
    seen = []

    def spy(counts=None):
        seen.append(1)
        return real(counts)

    monkeypatch.setattr(cli, "payload_page_claim_table_problems", spy)
    cli.payload_writer_problems()
    assert seen, "the check must read the claim table as well as the sentences"
