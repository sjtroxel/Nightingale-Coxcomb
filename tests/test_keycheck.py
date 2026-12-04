"""The key check's matching rules, as pure functions. No git, no files."""

from __future__ import annotations

import pytest

from nightingale_coxcomb import keycheck
from tests import fakes


@pytest.mark.parametrize("kind", sorted(fakes.ALL))
def test_each_fake_is_found_by_its_rule(kind: str) -> None:
    findings = keycheck.scan_text(f"some text {fakes.ALL[kind]} more text", "f.txt")
    assert [f.rule for f in findings] == [fakes.RULE_FOR[kind]]


@pytest.mark.parametrize("kind", sorted(fakes.ALL))
def test_the_report_never_contains_the_key(kind: str) -> None:
    key = fakes.ALL[kind]
    (finding,) = keycheck.scan_text(key, "f.txt")
    report = finding.report()
    assert "[redacted]" in report
    assert key not in report
    # Not even a long piece of the body.
    assert fakes.BODY_MIXED[:12] not in report
    assert fakes.BODY_HEX[:12] not in report
    assert "QWERTY123456" not in report


@pytest.mark.parametrize(
    "text",
    [
        "sk-" + "ant-...",  # the prefix in prose, with no key after it
        "a key looks like sk-" + "ant-api03-... and is never written down",
        "hf" + "_token",
        "the hf" + "_hub library",
        "ANTHROPIC" + "_API_KEY=",
        "ANTHROPIC" + "_API_KEY=...",
        "export ANTHROPIC" + "_API_KEY=<your key>",
        "ANTHROPIC" + "_API_KEY=" + "your_api_key_here_please",  # a placeholder with no digit
        "ANTHROPIC" + "_API_KEY=" + "abc123",  # too short
        "sk-" + "ant-api03-" + "short",  # body too short
        "gh" + "p_" + "tooShort1",
        "rpa" + "_" + "short1",
        "read from `ANTHROPIC" + "_API_KEY` or a hidden prompt",
        "a git blob id 9864e9af4fd53bccee0e1740274b8eababf71bef and a sha256 " + "0" * 64,
    ],
)
def test_near_misses_pass(text: str) -> None:
    assert keycheck.scan_text(text, "f.txt") == []


def test_a_prefix_glued_to_a_word_is_not_a_prefix() -> None:
    assert keycheck.scan_text("x" + fakes.anthropic(), "f.txt") == []
    assert keycheck.scan_text("9" + fakes.github_classic(), "f.txt") == []


@pytest.mark.parametrize("before", ["=", "_", "-", '"', "'", "(", " ", "\n", ":"])
def test_a_prefix_after_punctuation_is_still_found(before: str) -> None:
    assert len(keycheck.scan_text(before + fakes.anthropic(), "f.txt")) == 1


def test_assignment_matches_any_capitalization_and_quoting() -> None:
    value = "Q1W2E3R4T5Y6U7I8O9P0"
    for text in (
        "anthropic" + "_api_key = " + value,
        "ANTHROPIC" + "_API_KEY: '" + value + "'",
        "hf" + "_token=" + value,
        '{"GH' + '_TOKEN": "' + value + '"}',
    ):
        (finding,) = keycheck.scan_text(text, "f.txt")
        assert finding.rule == "assignment"
        assert value not in finding.report()


def test_line_numbers_and_order() -> None:
    text = "line one\n" + fakes.openrouter() + "\nline three\nx = '" + fakes.anthropic() + "'\n"
    findings = keycheck.scan_text(text, "notes.md")
    assert [(f.rule, f.line) for f in findings] == [("openrouter", 2), ("anthropic", 4)]
    assert findings[0].report().startswith("KEY FOUND [openrouter] notes.md:2: ")


def test_every_match_is_reported_not_only_the_first() -> None:
    text = " ".join([fakes.anthropic(), fakes.huggingface(), fakes.runpod()])
    assert [f.rule for f in keycheck.scan_text(text, "f.txt")] == [
        "anthropic",
        "huggingface",
        "runpod",
    ]


def test_binary_detection() -> None:
    assert keycheck.is_binary(b"PAR1\x00\x01\x02")
    assert not keycheck.is_binary(b"plain text\n")
    # A NUL past the sniffing window does not make a file binary, as with git.
    assert not keycheck.is_binary(b"a" * 9000 + b"\x00")
