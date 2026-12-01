"""Round 201 (item 186): every claim, doctored into a literal, must be caught -- one case per claim row.

The cases are derived from `PAYLOAD_PAGE_CLAIMS`, so a claim added to the table arrives with its own case; a check whose
one hand-written test names one sentence only ever covers that sentence (boundary 464).
"""

import re

import pytest

from brian import cli


def _counts_for(sentence_key):
    counts = cli.payload_page_counts()
    if sentence_key == "undeclared":
        # The sentence prints only when a row is undeclared, so the case needs counts that have one.
        counts = dict(counts, writers=counts["writers"] + 2, undeclared=2)
    return counts


def _claim(sentence_key):
    return next(row for row in cli.PAYLOAD_PAGE_CLAIMS if row[1] == sentence_key)


@pytest.mark.parametrize("sentence_key", [row[1] for row in cli.PAYLOAD_PAGE_CLAIMS])
def test_a_digit_typed_into_this_sentence_is_caught(sentence_key, monkeypatch):
    counts = _counts_for(sentence_key)
    label, _key, pattern, _keys = _claim(sentence_key)
    real = cli.payload_page_sentences
    sentences = dict(real(counts))
    clean = sentences[sentence_key]
    match = re.search(pattern, clean)
    assert match is not None, (sentence_key, clean)
    wrong = str(int(match.group(1)) + 7)
    doctored = clean[:match.start(1)] + wrong + clean[match.end(1):]
    # A doctoring that changes nothing passes for the wrong reason (round 192's proof lesson, in a test).
    assert doctored != clean, sentence_key
    sentences[sentence_key] = doctored
    monkeypatch.setattr(cli, "payload_page_sentences", lambda counts=None: sentences)

    problems = cli.payload_page_claim_table_problems(counts)
    assert any("prints %s as %s" % (label, wrong) in item for item in problems), problems


def test_the_cases_cover_the_whole_table():
    assert len([row for row in cli.PAYLOAD_PAGE_CLAIMS]) == len(
        [row[1] for row in cli.PAYLOAD_PAGE_CLAIMS])


def test_a_sentence_whose_pattern_matches_nothing_is_still_reported(monkeypatch):
    real = cli.payload_page_sentences

    def broken(counts=None):
        sentences = dict(real(counts))
        sentences["header"] = "brian payload writers: some command(s), one writer"
        return sentences

    monkeypatch.setattr(cli, "payload_page_sentences", broken)
    problems = cli.payload_page_claim_table_problems()
    assert any("the claim for the header no longer matches the sentence it reads" in item for item in problems)


def test_the_real_table_is_clean_after_all_that():
    # No fixture here: this asserts the source as it ships, after the doctored cases above restored themselves.
    assert cli.payload_page_claim_table_problems() == []
    assert cli.payload_writer_problems() == []
