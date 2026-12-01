"""Round 199 (item 184): the page says how many claims read its numbers, and the check says it too."""

from brian import cli


def test_the_counts_carry_both_table_lengths():
    counts = cli.payload_page_counts()
    assert counts["sentences"] == len(cli.PAYLOAD_PAGE_SENTENCE_KEYS)
    assert counts["claims"] == len(cli.PAYLOAD_PAGE_CLAIMS)


def test_the_check_sentence_says_how_many_claims_it_read():
    counts = cli.payload_page_counts()
    sentence = cli.payload_check_sentence(counts)
    assert "%d claim(s) over %d sentence(s)" % (counts["claims"], counts["sentences"]) in sentence


def test_the_page_prints_the_sentence_from_the_counts():
    counts = cli.payload_page_counts()
    sentence = cli.payload_page_sentences(counts)["claims"]
    assert sentence in cli.format_payload_writers()
    assert "the page prints %d number-bearing sentence(s), and %d claim(s) read them" % (
        counts["sentences"], counts["claims"]) == sentence


def test_a_shrinking_claim_table_shows_on_the_page(monkeypatch):
    saved = cli.PAYLOAD_PAGE_CLAIMS
    # One more claim for a sentence that already has one: the tables stay each other's inverse, but the page now
    # claims more readers than it has rows -- which is exactly the state this round makes readable (boundary 460).
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS", saved + (("the header again", "header", r"brian payload "
                                                             r"writers: (\d+) command\(s\)", ("writers",)),))
    counts = cli.payload_page_counts()
    assert counts["claims"] == len(saved) + 1
    assert counts["sentences"] == len(cli.PAYLOAD_PAGE_SENTENCE_KEYS)
    assert "%d claim(s) read them" % (len(saved) + 1) in cli.format_payload_writers()
    assert cli.payload_page_claim_table_problems() == []


def test_a_claim_table_with_no_reader_for_a_sentence_is_caught(monkeypatch):
    saved = cli.PAYLOAD_PAGE_CLAIMS
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CLAIMS", tuple(row for row in saved if row[1] != "claims"))
    problems = cli.payload_page_claim_table_problems()
    assert any("the sentence 'claims' carries a number and no claim reads it" in item for item in problems)


def test_this_check_does_not_compare_digits():
    # Round 199 (item 184): the sentence is built from the same counts the claim reads, so comparing them could only
    # catch a dict that disagrees with itself -- unreachable from any caller. The rendered page is where the digits
    # are compared (round 197); this check answers what the render cannot (boundary 461).
    counts = dict(cli.payload_page_counts(), claims=cli.payload_page_counts()["claims"] + 3)
    problems = cli.payload_page_claim_table_problems(counts)
    assert not [item for item in problems if "prints the claims as" in item]


def test_a_doctored_claim_count_on_the_page_is_caught():
    counts = cli.payload_page_counts()
    page = cli.format_payload_writers().replace(
        "and %d claim(s) read them" % counts["claims"],
        "and %d claim(s) read them" % (counts["claims"] - 4), 1)
    problems = cli.payload_page_claim_problems(page, counts)
    assert any("the page prints the claims as %d and the counts say %d" % (counts["claims"] - 4, counts["claims"])
               in item for item in problems)


def test_the_real_page_still_passes_its_own_check():
    assert cli.payload_page_claim_problems() == []
    assert cli.payload_page_claim_table_problems() == []
    assert cli.payload_writer_problems() == []
