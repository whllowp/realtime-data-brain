"""Round 203 (item 188): a number the summary prints has to be read inline from the counts.

`payload_check_sentence_keys()` finds the numbers by searching for `counts["…"]`. Nothing stopped the sentence from
being rewritten to count into a variable first: the page printed the same digits, the parser still found the line that
filled the variable, and the coverage check went on pairing a number with a count it never printed.
"""

from __future__ import annotations

import re

from pathlib import Path

import pytest

from brian import cli

REAL = cli._read_source("cli.py")
FUNCTION = cli._function_body(REAL, "payload_check_sentence")

TUPLE_ANCHOR = '        % (counts["writers"], counts["file_forms"]'


def _doctored(old: str, new: str) -> str:
    """The real source with one replacement, and an assertion that the replacement happened."""
    assert REAL.count(old) == 1, old
    doctored = REAL.replace(old, new, 1)
    assert doctored != REAL, "a doctoring that changes nothing passes for the wrong reason"
    return doctored


def test_the_real_source_reads_one_count_for_each_number() -> None:
    """The summary prints nine numbers and names nine counts, once each."""
    assert len(re.findall(r"%-?[0-9]*(?:\.[0-9]+)?d", FUNCTION)) == 9
    keys = cli.payload_check_sentence_keys(REAL)
    assert len(keys) == 9
    assert len(set(keys)) == 9
    assert cli.payload_check_sentence_shape_problems(REAL) == []


def test_a_number_formatted_from_a_variable_is_a_finding() -> None:
    """The rewrite this item exists for: count into a variable, then format that."""
    doctored = _doctored(TUPLE_ANCHOR, '        % (writers_count, counts["file_forms"]').replace(
        "    counts = dict(payload_page_counts() if counts is None else counts)",
        "    counts = dict(payload_page_counts() if counts is None else counts)\n"
        '    writers_count = counts["writers"]',
    )
    assert doctored != REAL
    problems = cli.payload_check_sentence_shape_problems(doctored)
    assert any("read inline from the counts" in problem for problem in problems), problems
    assert any("writers_count" in problem for problem in problems), problems
    # The key parser still finds nine keys -- which is why counting reads is not enough.
    assert len(cli.payload_check_sentence_keys(doctored)) == 9


def test_a_conversion_without_an_argument_is_a_finding() -> None:
    """An extra `%d` in the format string has no count behind it."""
    doctored = _doctored(
        '"%d why_empty value(s), %d verified shape(s)',
        '"%d why_empty value(s), %d more agent(s), %d verified shape(s)',
    )
    problems = cli.payload_check_sentence_shape_problems(doctored)
    assert any("argument(s)" in problem for problem in problems), problems


def test_one_count_read_twice_for_two_numbers_is_a_finding() -> None:
    """Two conversions fed by one count print one number twice under two labels."""
    doctored = _doctored(
        '        % (counts["writers"], counts["file_forms"]',
        '        % (counts["writers"], counts["writers"]',
    )
    problems = cli.payload_check_sentence_shape_problems(doctored)
    assert any("more than once" in problem for problem in problems), problems


def test_a_sentence_that_no_longer_formats_from_a_tuple_is_a_finding() -> None:
    """Formatted some other way, no number can be paired with the count that produced it."""
    doctored = _doctored(
        '        % (counts["writers"], counts["file_forms"]',
        '        % tuple(counts["writers"] if index == 0 else 0 for index in range(9)) + (counts["file_forms"]',
    )
    problems = cli.payload_check_sentence_shape_problems(doctored)
    assert problems, "a sentence with no format tuple cannot be paired number by number"


def test_the_function_body_reader_stops_at_the_next_definition() -> None:
    """The reader must not read past the function it was asked about."""
    body = cli._function_body(REAL, "payload_check_sentence")
    assert body.startswith("def payload_check_sentence(")
    assert "def payload_check_sentence_keys(" not in body
    assert cli._function_body(REAL, "no_such_function") == ""


def test_the_body_reader_accepts_a_crlf_source() -> None:
    """A caller may hand over the raw bytes, and this file is CRLF on disk: the reader normalises first."""
    raw = Path(cli.__file__).read_bytes().decode("utf-8")
    assert "\r\n" in raw, "this measurement assumes the module is stored CRLF"
    body = cli._function_body(raw, "payload_check_sentence")
    assert body.startswith("def payload_check_sentence(")
    assert "def payload_check_sentence_keys(" not in body
    assert cli.payload_check_sentence_shape_problems(raw) == []


def test_the_check_runs_inside_payload_writer_problems(monkeypatch: pytest.MonkeyPatch) -> None:
    """A finding from the shape check has to reach the check the pages already run."""
    monkeypatch.setattr(
        cli,
        "payload_check_sentence_shape_problems",
        lambda text=None: ["a number came from somewhere else"],
    )
    assert "a number came from somewhere else" in cli.payload_writer_problems()
