"""Round 200 (item 185): the page's claims sentence and the check's claims sentence are two readings."""

import brian.cli as cli


def test_the_real_source_reads_the_same_numbers_twice():
    assert cli.payload_page_cross_problems() == []


def test_both_sentences_still_print_both_numbers():
    counts = cli.payload_page_counts()
    page = cli.payload_page_sentences(counts)["claims"]
    check = cli.payload_check_sentence(counts)
    assert "%d claim(s) read them" % counts["claims"] in page
    assert "%d number-bearing sentence(s)" % counts["sentences"] in page
    assert "%d claim(s) over %d sentence(s)" % (counts["claims"], counts["sentences"]) in check


def test_a_page_that_lags_is_named_as_the_lagging_one(monkeypatch):
    real = cli.payload_page_sentences

    def lagged(counts=None):
        counts = cli.payload_page_counts() if counts is None else counts
        return dict(real(counts),
                    claims="the page prints %d number-bearing sentence(s), and 6 claim(s) read them"
                          % counts["sentences"])

    monkeypatch.setattr(cli, "payload_page_sentences", lagged)
    problems = cli.payload_page_cross_problems()
    assert problems == ["the page's claims sentence says 6 claims and the check's claims sentence says 10: "
                        "one of the two sentences lagged behind the counts (boundary 462)"]


def test_a_check_that_lags_is_named_as_the_lagging_one(monkeypatch):
    real = cli.payload_check_sentence

    def lagged(counts=None):
        counts = cli.payload_page_counts() if counts is None else counts
        return real(counts).replace("%d claim(s) over" % counts["claims"], "99 claim(s) over")

    monkeypatch.setattr(cli, "payload_check_sentence", lagged)
    problems = cli.payload_page_cross_problems()
    assert len(problems) == 1
    assert "the check's claims sentence says 99" in problems[0]


def test_a_sentence_that_stops_printing_its_numbers_is_a_finding(monkeypatch):
    real = cli.payload_page_sentences
    monkeypatch.setattr(cli, "payload_page_sentences",
                        lambda counts=None: dict(real(counts), claims="the page has some sentences and claims"))
    problems = cli.payload_page_cross_problems()
    assert any("the page's claims sentence no longer prints both numbers" in item for item in problems)


def test_a_disagreeing_counts_dict_does_not_hide_the_comparison():
    counts = dict(cli.payload_page_counts(), claims=11)
    page = cli.payload_page_sentences(counts)["claims"]
    check = cli.payload_check_sentence(counts)
    # Both sentences are built from this dict, so they agree with each other even though the dict claims 11 rows:
    # the cross check answers "do the two readings agree", not "is the dict right" (that is the table check's job).
    assert "11 claim(s)" in page and "11 claim(s) over" in check
    assert cli.payload_page_cross_problems(counts) == []


def test_the_check_runs_it(monkeypatch):
    seen = []
    real = cli.payload_page_cross_problems

    def spy(counts=None):
        seen.append(1)
        return real(counts)

    monkeypatch.setattr(cli, "payload_page_cross_problems", spy)
    cli.payload_writer_problems()
    assert seen == [1]
