"""Round 204 (item 189): each number stands next to the label whose count produced it.

Round 203 made every number come *inline* from the counts. That is a claim about where a number comes from, not about
which label it sits under: swap two entries of the format tuple and every number is still read inline, nine numbers are
still printed, and the two labels simply carry each other's number. This round declares the order once
(`CHECK_SENTENCE_FIELDS`) and reads three things against it: the labels in the format string, the counts in the format
tuple, and the digits in the rendered sentence.
"""

from __future__ import annotations

import pytest

from brian import cli

REAL = cli._read_source("cli.py")


def _doctored(old: str, new: str) -> str:
    assert REAL.count(old) == 1, old
    doctored = REAL.replace(old, new, 1)
    assert doctored != REAL, "a doctoring that changes nothing passes for the wrong reason"
    return doctored


def test_the_real_source_prints_each_count_under_its_own_label() -> None:
    assert len(cli.CHECK_SENTENCE_FIELDS) == 9
    assert [key for _label, key in cli.CHECK_SENTENCE_FIELDS] == cli._sentence_argument_keys(REAL)
    assert cli.payload_check_sentence_label_problems(REAL) == []


def test_a_swapped_format_tuple_is_named_by_position() -> None:
    doctored = _doctored(
        '        % (counts["writers"], counts["file_forms"]',
        '        % (counts["file_forms"], counts["writers"]',
    )

    problems = cli.payload_check_sentence_label_problems(doctored)

    assert any("position 1" in problem and "file_forms" in problem and "writers" in problem for problem in problems)
    # Round 203's claim still holds on the same doctored source: every number is read inline.
    assert cli.payload_check_sentence_shape_problems(doctored) == []


def test_a_swapped_label_is_named() -> None:
    doctored = _doctored(
        "%d writer(s), %d file-level form(s)",
        "%d file-level form(s), %d writer(s)",
    )

    problems = cli.payload_check_sentence_label_problems(doctored)

    assert any("labels in an order" in problem for problem in problems), problems


def test_a_number_printed_under_the_wrong_label_is_named() -> None:
    counts = dict(cli.payload_page_counts())
    stale = cli.payload_check_sentence(dict(counts, writers=99))

    problems = cli.payload_check_sentence_label_problems(REAL, counts=counts, sentence=stale)

    assert any("prints 99 next to 'writer(s)'" in problem for problem in problems), problems


def test_a_table_entry_the_sentence_never_reads_is_a_finding(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "CHECK_SENTENCE_FIELDS",
                        tuple(cli.CHECK_SENTENCE_FIELDS) + (("thing(s)", "things"),))

    problems = cli.payload_check_sentence_label_problems(REAL)

    assert any("declares 'things'" in problem for problem in problems), problems


def test_a_count_with_no_label_is_a_finding(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "CHECK_SENTENCE_FIELDS", tuple(cli.CHECK_SENTENCE_FIELDS)[:-1])

    problems = cli.payload_check_sentence_label_problems(REAL)

    assert any("reads 'sentences'" in problem and "no label" in problem for problem in problems), problems


def test_a_label_that_stops_printing_is_a_finding() -> None:
    doctored = _doctored("%d claim(s) over %d sentence(s)", "%d over %d sentence(s)")

    problems = cli.payload_check_sentence_label_problems(doctored)

    assert any("no longer prints 'claim(s)'" in problem for problem in problems), problems


def test_the_check_runs_inside_payload_writer_problems(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "payload_check_sentence_label_problems",
                        lambda *args, **kwargs: ["a number stands under the wrong label"])
    assert "a number stands under the wrong label" in cli.payload_writer_problems()
