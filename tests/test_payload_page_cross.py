"""Round 200 (item 185) opened this file; round 202 (item 187) widened the table to every paired number."""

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
    assert any("the page's claims sentence no longer prints its number" in item for item in problems)


def test_a_disagreeing_counts_dict_does_not_hide_the_comparison():
    counts = dict(cli.payload_page_counts(), claims=11)
    page = cli.payload_page_sentences(counts)["claims"]
    check = cli.payload_check_sentence(counts)
    # Both sentences are built from this dict, so they agree with each other even though the dict claims 11 rows:
    # the cross check answers "do the readings agree", not "is the dict right" (that is the table check's job).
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


# ---- round 202: the four numbers the check prints that the page also prints ----

def test_the_four_new_numbers_are_read_twice():
    paired = {key for _label, source, _pattern, keys in cli.PAYLOAD_PAGE_CROSS if source == "check" for key in keys}
    assert {"writers", "verified_shapes", "source_files", "mechanisms"} <= paired


def test_a_lagging_page_verified_sentence_is_named(monkeypatch):
    real = cli.payload_page_sentences
    counts = cli.payload_page_counts()
    monkeypatch.setattr(cli, "payload_page_sentences",
                        lambda counts=None: dict(real(counts),
                                                 verified="`--check` also verifies 99 of them, each against the thing "
                                                          "that decides its keys:"))
    problems = cli.payload_page_cross_problems()
    assert problems == ["the page's verified sentence says 99 verified_shapes and the check's verified shapes says %d: "
                        "one of the two sentences lagged behind the counts (boundary 462)"
                        % counts["verified_shapes"]]


def test_a_lagging_check_writer_count_is_named(monkeypatch):
    real = cli.payload_check_sentence
    counts = cli.payload_page_counts()

    def lagged(counts=None):
        counts = cli.payload_page_counts() if counts is None else counts
        return real(counts).replace("%d writer(s)" % counts["writers"], "99 writer(s)")

    monkeypatch.setattr(cli, "payload_check_sentence", lagged)
    problems = cli.payload_page_cross_problems()
    # The message names the readings in table order, so the page's header (declared first) leads.
    assert problems == ["the page's header says %d writers and the check's writer count says 99: one of the two "
                        "sentences lagged behind the counts (boundary 462)" % counts["writers"]]


def test_every_number_the_check_prints_is_paired_or_declared_alone():
    printed = cli.payload_check_sentence_keys()
    for key in printed:
        readings = [row for row in cli.PAYLOAD_PAGE_CROSS if key in row[3]]
        assert len(readings) >= 2 or key in cli.PAYLOAD_PAGE_CROSS_ALONE, key


def test_an_unpaired_number_the_page_cannot_show_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CROSS_ALONE", ())
    problems = cli.payload_page_cross_problems()
    for key in ("file_forms", "named_gaps", "why_empty_values"):
        assert any("the check sentence prints %r and no second sentence prints it" % key in item
                   for item in problems), key


def test_a_declared_alone_number_the_check_does_not_print_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_PAGE_CROSS_ALONE", ("file_forms", "ghost_count"))
    problems = cli.payload_page_cross_problems()
    assert any("PAYLOAD_PAGE_CROSS_ALONE names 'ghost_count'" in item for item in problems)


def test_the_numbers_the_check_prints_come_from_its_own_body():
    keys = cli.payload_check_sentence_keys()
    assert keys == sorted({"writers", "file_forms", "named_gaps", "why_empty_values", "verified_shapes",
                           "source_files", "mechanisms", "claims", "sentences"})


def test_a_missing_page_sentence_is_reported_with_its_name(monkeypatch):
    real = cli.payload_page_sentences
    monkeypatch.setattr(cli, "payload_page_sentences",
                        lambda counts=None: {k: v for k, v in real(counts).items() if k != "mechanisms"})
    problems = cli.payload_page_cross_problems()
    assert any("the page's mechanisms sentence reads the mechanisms sentence and the page prints no such sentence"
               in item for item in problems)
