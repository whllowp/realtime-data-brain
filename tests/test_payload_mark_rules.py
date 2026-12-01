"""Round 186 (item 171): each word is a claim about the verifier's body, and `--check` tests the two testable ones.

Before this `(built)` meant only "the signature takes no argument": a function returning a constant would have carried
the word and nobody would have noticed (boundary 438).
"""
import importlib.util
import sys
from pathlib import Path

import pytest

from brian import cli

STUB_SOURCE = '''def built_stub():
    return ("gate",)


def read_stub(text):
    return ("gate",)


def silent_reader():
    from brian import cli

    return cli._read_source("cli.py")
'''


def _load(name: str, source: str, tmp_path: Path):
    target = tmp_path / (name + ".py")
    target.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, target)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def stub(tmp_path, monkeypatch):
    """Stubs in a real file: `inspect.getsource` needs one, so they cannot be built with `exec`."""
    module = _load("marks_stub", STUB_SOURCE, tmp_path)
    monkeypatch.setitem(cli.PAYLOAD_BUILDERS, "--sensitivity", module.built_stub)
    monkeypatch.setitem(cli.PAYLOAD_KEYS, "--sensitivity", ("gate",))
    return module


def test_every_word_says_what_it_requires():
    assert set(cli.PAYLOAD_MARK_RULES) == set(cli.PAYLOAD_MARKS)
    assert all(cli.PAYLOAD_MARK_RULES[word].strip() for word in cli.PAYLOAD_MARKS)


def test_the_page_prints_the_rule_under_the_counts(capsys):
    assert cli.main(["evolve", "--payload-writers"]) == 0

    printed = " ".join(capsys.readouterr().out.split())
    for word in cli.PAYLOAD_MARKS:
        assert "(%s) %s" % (word, " ".join(cli.PAYLOAD_MARK_RULES[word].split())) in printed


def test_a_built_verifier_that_calls_nothing_is_a_finding(stub):
    assert cli.payload_mark_problem("--sensitivity") == (
        "--sensitivity is marked (built) and its verifier calls nothing, so it builds no object to take keys from")


def test_a_read_verifier_that_reads_nothing_is_a_finding(stub):
    cli.PAYLOAD_BUILDERS["--sensitivity"] = stub.read_stub

    assert cli.payload_mark_problem("--sensitivity") == (
        "--sensitivity is marked (read) and its verifier never reads a source file")


def test_a_zero_argument_verifier_that_reads_a_source_is_a_read_shape(stub):
    cli.PAYLOAD_BUILDERS["--sensitivity"] = stub.silent_reader

    problem = cli.payload_mark_problem("--sensitivity")

    assert problem is not None and problem.startswith("--sensitivity is marked (built) and its verifier reads a")
    assert "so it is a (read) shape" in problem


def test_the_real_verifiers_pass_their_own_words():
    assert [cli.payload_mark_problem(name) for name in sorted(cli.PAYLOAD_BUILDERS)] == [None] * len(
        cli.PAYLOAD_BUILDERS)


def test_a_shape_with_no_verifier_needs_no_word_test():
    assert cli.payload_mark_problem("--withheld") is None


def test_the_real_source_has_no_mark_problem():
    assert cli.payload_writer_problems(cli._read_source("cli.py")) == []
