"""The trial file's reader, on made-up files in the shape NIH's has (Phase 2 IMPLEMENTATION doc §5.2).

NIH's ``trial_info.json`` is 1.17 GB; **no test here reads it** (it would add seconds to every ``make check``,
and CI does not have it). Each case builds a small file with ``json.dumps(obj, indent=4)``, which is how NIH's
file was written, and checks the reader against ``json.loads`` of the whole small file. The real file was
indexed once, by hand and then by ``python -m nightingale_coxcomb.testset check-trials``.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pytest

from nightingale_coxcomb.testset.trial_info import TrialInfoError, index, read_trial

# A string value holding what looks like a top-level key, and an escaped newline then four spaces then one.
TRAP = 'text with "NCT01234567": { inside, and\n    "NCT76543210": { after an escaped newline,\n'


def made_up() -> dict[str, Any]:
    return {
        "NCT00000001": {"brief_title": "first", "n": 1},
        "NCT00000002": {
            "brief_title": TRAP,
            "nested": {"NCT11111111": {"deeper": {"NCT22222222": {"x": [1, 2, {"y": "z"}]}}}},
            "list": [{"NCT33333333": {"a": 1}}],
            "accents": "café — µg/mL",
        },
        "NCT00000003": {},
        "NCT00000004": {"inclusion_criteria": "a\n\nb", "empty": "", "none": None, "flag": True},
        "NCT00000005": {"last": "the last one", "nested": {"k": "v"}},
    }


def dump(obj: dict[str, Any], **options: Any) -> bytes:
    return json.dumps(obj, indent=4, **options).encode("utf-8")


@pytest.mark.parametrize("ensure_ascii", [True, False], ids=["ascii", "utf-8"])
def test_every_trial_equals_what_a_whole_parse_gives(ensure_ascii: bool) -> None:
    obj = made_up()
    body = dump(obj, ensure_ascii=ensure_ascii)
    whole = json.loads(body)
    found = index(body)
    assert list(found.ids) == list(obj)
    for nct_id in obj:
        assert read_trial(body, found, nct_id).record == whole[nct_id] == obj[nct_id]


def test_the_slice_is_exactly_the_values_bytes_without_its_comma() -> None:
    body = dump(made_up())
    found = index(body)
    for nct_id in found.ids:
        trial = read_trial(body, found, nct_id)
        chunk = body[trial.offset : trial.offset + trial.length]
        assert chunk.startswith(b"{")
        assert chunk.endswith(b"}")  # no trailing comma, and not the closing brace of the file
        assert hashlib.sha256(chunk).hexdigest() == trial.sha256
        assert json.loads(chunk) == trial.record


def test_the_last_trial_is_read_without_the_files_closing_brace() -> None:
    body = dump(made_up())
    found = index(body)
    last = read_trial(body, found, "NCT00000005")
    assert last.record == {"last": "the last one", "nested": {"k": "v"}}
    assert last.offset + last.length == found.end
    assert body[found.end :] == b"\n}"


def test_the_trap_is_not_mistaken_for_keys() -> None:
    body = dump(made_up())
    # The raw bytes do hold the trap's text, so the test is not passing on a trap that was never there ...
    assert b'\\"NCT01234567\\": {' in body
    assert b'\\n    \\"NCT76543210\\": {' in body
    found = index(body)
    # ... and neither it, nor the nested keys at 8 spaces or more, are top-level keys.
    assert set(found.ids) == set(made_up())
    assert read_trial(body, found, "NCT00000002").record["brief_title"] == TRAP


def test_a_nested_key_at_four_spaces_is_not_possible_in_indented_json() -> None:
    """The premise of the cut: ``indent=4`` puts every nested key at 8 spaces or more."""
    body = dump(made_up())
    four = [
        line
        for line in body.split(b"\n")
        if line.startswith(b'    "') and not line.startswith(b"     ")
    ]
    assert [line.split(b'"')[1].decode() for line in four] == list(made_up())


def test_one_closing_newline_is_allowed() -> None:
    body = dump(made_up()) + b"\n"
    found = index(body)
    obj = made_up()
    assert all(read_trial(body, found, nct_id).record == obj[nct_id] for nct_id in obj)


def test_many_trials_index_in_file_order() -> None:
    obj = {f"NCT{n:08d}": {"n": n, "s": "x" * (n % 7)} for n in range(1, 600)}
    body = dump(obj)
    found = index(body)
    assert list(found.ids) == list(obj)
    assert read_trial(body, found, "NCT00000599").record == obj["NCT00000599"]
    assert read_trial(body, found, "NCT00000001").record == obj["NCT00000001"]


def test_a_duplicate_key_is_refused() -> None:
    body = dump(made_up()).replace(b'"NCT00000004"', b'"NCT00000001"')
    with pytest.raises(
        TrialInfoError, match="NCT00000001 appears as a top-level key more than once"
    ):
        index(body)


@pytest.mark.parametrize(
    "mangle",
    [
        lambda body: b" " + body,
        lambda body: b"\n" + body,
        lambda body: b"[" + body[1:],
        lambda body: body[1:],
        lambda body: b"",
    ],
    ids=["space", "newline", "bracket", "no-brace", "empty"],
)
def test_a_body_that_does_not_start_with_a_brace_is_refused(mangle: Any) -> None:
    with pytest.raises(TrialInfoError, match="does not start with"):
        index(mangle(dump(made_up())))


@pytest.mark.parametrize(
    "mangle",
    [
        lambda body: b"{",
        lambda body: body + b"x",
        lambda body: body + b"\n\n",
        lambda body: body + b" ",
        lambda body: body[:-2] + b"]",
    ],
    ids=["lone-brace", "trailing-x", "two-newlines", "trailing-space", "wrong-closer"],
)
def test_a_body_that_does_not_end_with_a_brace_is_refused(mangle: Any) -> None:
    with pytest.raises(TrialInfoError, match="does not end with"):
        index(mangle(dump(made_up())))


@pytest.mark.parametrize(
    "body",
    [
        b'{\n    "NCT00000001": {"a": 1}}',
        dump({}),
        dump(made_up())[:-1],  # cut after the last trial's brace: a newline now closes the file
        dump(made_up())[:-2],
    ],
    ids=["same-line", "compact-empty", "cut-one", "cut-two"],
)
def test_a_closing_brace_that_is_not_on_its_own_line_is_refused(body: bytes) -> None:
    with pytest.raises(TrialInfoError, match=r"own line|does not end with"):
        index(body)


@pytest.mark.parametrize(
    "body",
    [
        b"{\n}",
        dump({"other": {"a": 1}}),
        dump({"NCT123": {"a": 1}}),
        dump({"nct00000001": {"a": 1}}),
        dump({"NCT000000012": {"a": 1}}),
        dump({"NCT00000001": [1, 2]}),
    ],
    ids=[
        "empty-object",
        "other-key",
        "seven-digits",
        "lowercase",
        "nine-digits",
        "list-value",
    ],
)
def test_a_body_with_no_top_level_key_is_refused(body: bytes) -> None:
    with pytest.raises(TrialInfoError, match="no top-level key"):
        index(body)


def test_an_unknown_id_is_a_named_error() -> None:
    body = dump(made_up())
    with pytest.raises(TrialInfoError, match="NCT09999999 is not a top-level key"):
        read_trial(body, index(body), "NCT09999999")


def test_an_index_made_from_another_body_is_refused() -> None:
    body = dump(made_up())
    other = dump({**made_up(), "NCT00000006": {"more": True}})
    with pytest.raises(TrialInfoError, match="not the one the index was made from"):
        read_trial(other, index(body), "NCT00000001")


@pytest.mark.parametrize(
    "body",
    [
        # A list value: no `{` after the colon.
        b'{\n    "NCT00000001": {\n        "a": 1\n    },\n    "NCT00000002": [\n        1\n    ],\n    "NCT00000003": {\n        "b": 2\n    }\n}',
        # A key that is not NCT and 8 digits.
        b'{\n    "NCT00000001": {\n        "a": 1\n    },\n    "meta": {\n        "v": 1\n    },\n    "NCT00000003": {\n        "b": 2\n    }\n}',
        # Seven digits.
        b'{\n    "NCT00000001": {\n        "a": 1\n    },\n    "NCT0000002": {\n        "v": 1\n    }\n}',
    ],
    ids=["list-value", "other-key", "short-id"],
)
def test_a_top_level_key_the_pattern_misses_is_refused_not_skipped(body: bytes) -> None:
    """Changed 2026-12-09 (Opus's review of step 1): such a key used to be skipped, its bytes folded into
    the trial before it, and the index's count came back short without a word. Now the index refuses."""
    json.loads(body)  # each is valid JSON: the refusal is the reader's rule, not a parse error
    with pytest.raises(TrialInfoError, match="not NCT and 8 digits with an object value"):
        index(body)


def test_bytes_before_the_first_key_are_refused() -> None:
    body = b'{ \n    "NCT00000001": {\n        "a": 1\n    }\n}'
    with pytest.raises(TrialInfoError, match="between its opening"):
        index(body)


def test_a_slice_that_is_not_utf_8_is_a_named_error() -> None:
    body = b'{\n    "NCT00000001": {\n        "a": "\xff\xfe"\n    }\n}'
    with pytest.raises(TrialInfoError, match="NCT00000001: its slice is not valid UTF-8 JSON"):
        read_trial(body, index(body), "NCT00000001")


def test_a_slice_that_is_not_json_is_a_named_error_and_never_quotes_the_text() -> None:
    body = b'{\n    "NCT00000001": {\n        "secret-text": nope\n    }\n}'
    with pytest.raises(TrialInfoError) as caught:
        read_trial(body, index(body), "NCT00000001")
    assert "secret-text" not in str(caught.value)
    assert "NCT00000001" in str(caught.value)
