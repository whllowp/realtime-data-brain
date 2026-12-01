"""Round 185 (item 170): the word lives on the row, so a reader does not match two halves of the page."""

import pytest

from brian import cli


def _row_lines(command: str):
    """The lines of one table row: the line that names it plus its wrapped continuation."""
    page = cli.format_payload_writers().splitlines()
    start = next(index for index, line in enumerate(page) if line.startswith("  " + command.ljust(42)))
    lines = [page[start]]
    for line in page[start + 1:]:
        if not line.startswith(" " * 67):
            break
        lines.append(line)
    return lines


def test_every_row_ends_with_one_of_the_three_words():
    for command, _payload, _kind in cli.PAYLOAD_WRITERS:
        last = _row_lines(command)[-1]

        assert last.rstrip().endswith("(%s)" % cli.payload_mark(command)), command


def test_a_wrapped_row_puts_its_word_on_the_last_line_not_the_first():
    lines = _row_lines("--campaign")

    assert len(lines) > 1, "the campaign row is long enough to wrap, or this test proves nothing"
    assert not lines[0].rstrip().endswith(")")


def test_the_word_is_taken_from_the_verifier(monkeypatch):
    assert cli.payload_mark("--campaign") == "read"
    monkeypatch.setitem(cli.PAYLOAD_BUILDERS, "--campaign", lambda: ("gate",))

    assert cli.payload_mark("--campaign") == "built"


def test_the_three_words_are_the_partition_of_the_table():
    marks = cli.payload_marks()

    assert sorted(marks) == sorted(command for command, _payload, _kind in cli.PAYLOAD_WRITERS)
    assert set(marks.values()) <= set(cli.PAYLOAD_MARKS)


def test_each_word_is_counted_once_in_the_paragraph():
    page = cli.format_payload_writers()
    marks = cli.payload_marks()

    assert "each row ends with how its payload is verified" in page
    assert "%d built, %d read," % (list(marks.values()).count("built"),
                                   list(marks.values()).count("read")) in page


def test_a_declared_shape_with_no_row_is_a_finding(monkeypatch):
    monkeypatch.setitem(cli.PAYLOAD_KEYS, "--ghost", ("gate",))

    problems = cli.payload_writer_problems(cli._read_source("cli.py"))

    assert any("--ghost is declared and no row of the table writes it" in problem for problem in problems)


def test_the_real_page_and_source_agree():
    assert cli.payload_writer_problems(cli._read_source("cli.py")) == []


@pytest.mark.parametrize("word", ("built", "read", "write"))
def test_the_words_are_stable(word):
    assert word in cli.PAYLOAD_MARKS
