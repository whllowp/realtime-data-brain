"""Round 187 (item 172): a hand-over counts only where a branch that names that command reaches it.

Before this `payload_enforcement` counted `keys=PAYLOAD_KEYS["X"]` occurrences, so a hand-over left in another
command's write site made X read as "enforced" while X's own site handed nothing (boundary 439). The exception list is
checked in both directions (boundary 440).
"""
import pytest

from brian import cli

GUARD = '    if getattr(args, "%s", False):\n'


def _source(guard: str, command: str) -> str:
    return ("def cmd_evolve(args):\n"
            + guard
            + '        _write_payload(args.json_out, payload, keys=PAYLOAD_KEYS["%s"])\n' % command
            + "\n"
            "def main():\n"
            "    return 0\n")


@pytest.fixture()
def one(monkeypatch):
    """Check one shape at a time: the exception list and the declarations describe the whole source."""
    def _one(command, exception=None):
        monkeypatch.setattr(cli, "PAYLOAD_KEYS", {command: ("value",)})
        monkeypatch.setattr(cli, "PAYLOAD_ENFORCE_ELSEWHERE", {} if exception is None else {command: exception})
    return _one


def test_a_hand_over_inside_its_own_branch_is_attributed(one):
    one("--settle-drop")

    sites = cli.payload_enforcement_sites(_source(GUARD % "settle_drop", "--settle-drop"))

    assert [site["command"] for site in sites] == ["--settle-drop"]
    assert cli.payload_attribution_problems(_source(GUARD % "settle_drop", "--settle-drop")) == []


def test_a_hand_over_under_another_commands_branch_is_a_finding(one):
    one("--settle-drop")

    problems = cli.payload_attribution_problems(_source(GUARD % "audit", "--settle-drop"))

    assert len(problems) == 1
    assert "the declaration of --settle-drop" in problems[0]
    assert "may belong to another command's write site" in problems[0]


def test_a_getattr_guard_counts_as_naming_the_command(one):
    one("--claim-round-file")
    guard = '    if getattr(args, "claim_round_file", None):\n'

    assert cli.payload_attribution_problems(_source(guard, "--claim-round-file")) == []


def test_two_hand_overs_for_one_shape_are_a_finding(one):
    one("--settle-drop")
    body = ("def cmd_evolve(args):\n"
            + GUARD % "settle_drop"
            + '        _write_payload(o, payload, keys=PAYLOAD_KEYS["--settle-drop"])\n'
            + '        _write_payload(o, payload, keys=PAYLOAD_KEYS["--settle-drop"])\n')

    problems = cli.payload_attribution_problems(body)

    assert any("is handed its declaration in 2 place(s)" in problem for problem in problems)


def test_an_exception_that_became_stale_is_a_finding(one):
    one("--backfill-walks", exception="a subcommand writes it")

    problems = cli.payload_attribution_problems(_source(GUARD % "backfill_walks", "--backfill-walks"))

    assert any("the exception recorded for it" in problem and "is stale" in problem for problem in problems)


def test_an_exception_for_a_shape_with_no_write_site_is_a_finding(one):
    one("--backfill-walks", exception="a subcommand writes it")

    problems = cli.payload_attribution_problems("def cmd_evolve(args):\n    return 0\n")

    assert any("no write site hands it a declaration" in problem for problem in problems)


def test_an_exception_for_an_undeclared_shape_is_a_finding(one, monkeypatch):
    one("--settle-drop")
    monkeypatch.setattr(cli, "PAYLOAD_ENFORCE_ELSEWHERE", {"--ghost": "no such shape"})

    problems = cli.payload_attribution_problems(_source(GUARD % "settle_drop", "--settle-drop"))

    assert any("which is not a declared shape" in problem for problem in problems)


def test_every_attributable_shape_names_its_own_branch():
    """The real source: the only shapes outside their own branch are the declared exceptions."""
    problems = cli.payload_attribution_problems(cli._read_source("cli.py"))
    unattributed = [command for command in sorted(cli.PAYLOAD_KEYS)
                    if command not in cli.PAYLOAD_ENFORCE_ELSEWHERE
                    and any("the declaration of %s" % command in problem for problem in problems)]

    assert unattributed == []


def test_the_real_source_has_no_attribution_problem():
    assert cli.payload_attribution_problems(cli._read_source("cli.py")) == []


def test_the_attribute_comes_from_the_command_name():
    assert cli.payload_attribute("--settle-drop-file") == "settle_drop_file"
    assert cli.payload_attribute("--set-domain-limit / --set-domain-drain") == "set_domain_limit"
    assert cli.payload_attribute("--repair-links --apply") == "repair_links"
    assert cli.payload_attribute("--backfill-walks (a dry run)") == "backfill_walks"
    assert cli.payload_attribute("--from-queue (a walk)") == "from_queue"
    assert cli.payload_attribute("evaluate") == "evaluate"


def test_the_page_lists_the_shapes_written_where_no_branch_names_them():
    page = cli.format_payload_writers()

    # Round 190 (item 175): the count became a share -- "6 of the 24 declared shape(s)" says how much room is left,
    # which six alone does not (boundary 446).
    assert ("%d of the %d declared shape(s) are written where no single branch names them"
            % (len(cli.PAYLOAD_ENFORCE_ELSEWHERE), len(cli.PAYLOAD_KEYS))) in page
    for command, reason in cli.PAYLOAD_ENFORCE_ELSEWHERE.items():
        assert command in page
        assert reason in page


def test_the_page_says_what_the_write_word_is_checked_against():
    page = cli.format_payload_writers()

    assert "(write) against the" in page
    assert "branch that reaches the write site" in page
    assert "`--check` reads the branch that reaches that line" in page


def test_the_page_still_fits_the_terminal():
    long_lines = [line for line in cli.format_payload_writers().splitlines() if len(line) > 170]

    assert long_lines == []


WRAPPED = '''def cmd_evolve(args):
    if (
        args.%s
        and args.json_out
    ):
        _write_payload(args.json_out, payload, keys=PAYLOAD_KEYS["%s"])


def main():
    return 0
'''


def test_a_guard_split_across_lines_is_one_statement(one):
    """Round 188 (item 173): before this the chain was empty and a correct site read as unattributable."""
    one("--audit")
    source = WRAPPED % ("audit", "--audit")

    sites = cli.payload_enforcement_sites(source)

    assert sites[0]["chain"] == ["( args.audit and args.json_out )"]
    assert cli.payload_attribution_problems(source) == []


def test_a_wrapped_guard_naming_another_command_is_a_finding(one):
    one("--settle-drop")
    source = WRAPPED % ("audit", "--settle-drop")

    problems = cli.payload_attribution_problems(source)

    assert len(problems) == 1
    assert "may belong to another command's write site" in problems[0]


def test_a_call_continued_onto_another_line_takes_its_branch(one):
    """The hand-over sits deeper than the guard on screen only because the call was wrapped."""
    one("--audit")
    source = ('def cmd_evolve(args):\n'
              '    if args.json_out:\n'
              '        if args.audit:\n'
              '            _write_payload(\n'
              '                args.json_out,\n'
              '                payload,\n'
              '                keys=PAYLOAD_KEYS["--audit"],\n'
              '            )\n')

    problems = cli.payload_attribution_problems(source)

    assert problems == []


def test_the_page_says_the_chain_is_read_from_logical_statements():
    page = cli.format_payload_writers()

    assert "read from logical statements" in page
    assert "wrapped over several lines is still one branch (boundary 441)" in page


def test_a_with_block_between_the_branch_and_the_call_is_on_the_path(one):
    """Round 189 (item 174): the chain used to skip it, so the recorded path was not the path."""
    one("--audit")
    source = ('def cmd_evolve(args):\n'
              '    if args.audit:\n'
              '        with open("f") as handle:\n'
              '            _write_payload(args.json_out, payload, keys=PAYLOAD_KEYS["--audit"])\n')

    sites = cli.payload_enforcement_sites(source)

    assert sites[0]["chain"] == ["with", "args.audit"]
    assert cli.payload_attribution_problems(source) == []


def test_a_call_guarded_only_by_with_says_where_it_is(one):
    one("--audit")
    source = ('def cmd_evolve(args):\n'
              '    with open("f") as handle:\n'
              '        _write_payload(args.json_out, payload, keys=PAYLOAD_KEYS["--audit"])\n')

    sites = cli.payload_enforcement_sites(source)

    assert sites[0]["chain"] == ["with"]
    assert "may belong to another command's write site" in cli.payload_attribution_problems(source)[0]


def test_the_branch_head_reads_the_longest_name_first():
    assert cli.payload_branch_head("async with open(x) as f") == "async with"
    assert cli.payload_branch_head("async for row in rows") == "async for"
    assert cli.payload_branch_head("with open(x) as f") == "with"
    assert cli.payload_branch_head("elif args.audit:") == "elif"
    assert cli.payload_branch_head("else:") == "else"
    assert cli.payload_branch_head("match payload:") == "match"
    assert cli.payload_branch_head("try:") == "try"
    assert cli.payload_branch_head("def cmd_evolve(args):") is None
    assert cli.payload_branch_head("payload = {}") is None


def test_the_header_kinds_come_from_the_source_syntax():
    source = ('def f(x):\n'
              '    try:\n'
              '        for row in x:\n'
              '            pass\n'
              '    except ValueError:\n'
              '        with open("f") as handle:\n'
              '            pass\n')

    assert cli.payload_header_kinds(source) == ["for", "try", "with"]
    assert cli.payload_header_problems(source) == []


def test_a_head_the_reader_does_not_know_is_a_finding(monkeypatch):
    monkeypatch.setattr(cli, "PAYLOAD_BRANCH_HEADS", tuple(
        head for head in cli.PAYLOAD_BRANCH_HEADS if head != "with"))

    problems = cli.payload_header_problems(cli._read_source("cli.py"))

    assert problems
    assert "compound head 'with'" in problems[0]
    assert "loses the branch that holds it" in problems[0]


def test_the_real_source_has_no_header_problem():
    assert cli.payload_header_problems(cli._read_source("cli.py")) == []


def test_the_page_names_the_heads_it_knows_and_the_ones_in_use():
    page = cli.format_payload_writers()

    assert "a branch is any compound head this reader knows" in page
    assert "async with" in page
    # Round 190 (item 175): the page now prints one line per parsed source, because the check reads two of them
    # (boundary 445), so "this source uses" became a table of files.
    for label, used in cli.payload_source_heads():
        assert label in page
        assert "(%d)" % len(used) in page
