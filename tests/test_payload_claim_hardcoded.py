"""Round 200 (item 185, correction): a number typed into a sentence is caught by the claim table."""

import brian.cli as cli


def test_a_number_typed_into_a_sentence_is_caught(monkeypatch):
    """Round 199 deleted this comparison as unreachable; a hardcoded literal reaches it."""
    real = cli.payload_page_sentences

    def hardcoded(counts=None):
        sentences = dict(real(counts))
        sentences["declared"] = "A payload's keys are declared for 99 row(s), and each is checked where it is built:"
        return sentences

    monkeypatch.setattr(cli, "payload_page_sentences", hardcoded)
    problems = cli.payload_page_claim_table_problems()
    assert problems == ["the sentence 'declared' prints the declared rows as 99 and the counts say 26"], problems


def test_a_sentence_derived_from_the_counts_is_not_a_finding(monkeypatch):
    """The same path, on a sentence built from the counts, must stay silent -- the branch is unreachable *there*."""
    counts = dict(cli.payload_page_counts(), declared=24, undeclared=2, writers=26)
    assert cli.payload_page_claim_table_problems(counts) == []


def test_the_real_table_and_sentences_agree():
    assert cli.payload_page_claim_table_problems() == []
    assert cli.payload_writer_problems() == []
