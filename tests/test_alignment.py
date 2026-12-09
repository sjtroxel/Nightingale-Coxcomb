"""The alignment map's applier, ``instrument/alignment.py`` (Phase 2 step 3c).

Made-up maps, judgments, calls and parsed replies for every case; the real files only in the last test, which
runs in CI (the label file is one of the inputs CI fetches; the map, the exclusion list and the test set are
committed). **No test prints or asserts on a real criterion, note, label or reason**: the made-up labels and
notes below carry a sentinel, and every refusal's message is checked not to hold it. The one real-file test
asserts over counts and annotation IDs only.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument import alignment as ap
from nightingale_coxcomb.instrument.alignment import (
    AlignmentMap,
    CallShape,
    MapError,
    MapLine,
    check_map,
    load_map,
    parse_map,
    predictions,
)
from nightingale_coxcomb.instrument.exclusions import Exclusion, ExclusionList, load_exclusions
from nightingale_coxcomb.instrument.labels import LABELS_ID, Judgment
from nightingale_coxcomb.instrument.parser import CriterionAnswer, ParsedCall
from tests import inputs
from tests.label_fixtures import EXCLUSIONS_V2, real_labels

SECRET = "SECRET-LABEL-OR-NOTE-4471"
RID = "p1__NCT00000001__inc"
RID_EXC = "p1__NCT00000001__exc"


# --- building a map -------------------------------------------------------------------------------


def record(annotation_id: int = 1, **over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "annotation_id": annotation_id,
        "patient_id": "p1",
        "trial_id": "NCT00000001",
        "kind": "inclusion",
        "request_id": RID,
        "criterion_number": annotation_id,
        "rule": "A",
        "note": None,
    }
    base.update(over)
    return base


def body_of(*records: dict[str, Any]) -> bytes:
    return b"".join(json.dumps(r).encode("utf-8") + b"\n" for r in records)


def refusal(body: bytes) -> str:
    with pytest.raises(MapError) as caught:
        parse_map(body)
    return str(caught.value)


# --- parse_map: what it accepts -------------------------------------------------------------------


def test_a_well_formed_map_is_parsed_and_hashed_over_the_bytes() -> None:
    body = body_of(
        record(1),
        record(2, rule="B", note=f"part of criterion 2 {SECRET}"),
        record(5, rule="review", note="his reason", criterion_number=0),
    )
    parsed = parse_map(body)
    assert parsed.sha256 == hashlib.sha256(body).hexdigest()
    assert [(line.annotation_id, line.criterion_number, line.rule) for line in parsed.lines] == [
        (1, 1, "A"),
        (2, 2, "B"),
        (5, 0, "review"),
    ]
    assert parsed.lines[0] == MapLine(1, "p1", "NCT00000001", "inclusion", RID, 1, "A", None)
    assert parsed.lines[1].note == f"part of criterion 2 {SECRET}"


def test_the_key_order_in_a_line_does_not_matter_and_an_a_line_may_carry_a_note() -> None:
    reordered = {key: record(3)[key] for key in reversed(ap.MAP_KEYS)}
    assert parse_map(body_of(reordered)).lines[0].annotation_id == 3
    assert (
        parse_map(body_of(record(3, note="an A with a note"))).lines[0].note == "an A with a note"
    )


def test_load_map_reads_the_file_once_and_names_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "map.jsonl"
    path.write_bytes(body_of(record(1)))
    assert load_map(path).sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(MapError, match="cannot read"):
        load_map(tmp_path / "gone.jsonl")


# --- parse_map: what it refuses, case by case -----------------------------------------------------


def test_an_empty_map_or_one_without_a_final_newline_or_with_a_blank_line_is_refused() -> None:
    assert "no lines" in refusal(b"")
    assert "newline" in refusal(body_of(record(1)).rstrip(b"\n"))
    assert "line 2" in refusal(body_of(record(1)) + b"\n" + body_of(record(2)))


def test_bytes_that_are_not_utf8_or_not_json_or_not_an_object_are_refused() -> None:
    assert "UTF-8" in refusal(b"\xff\xfe\n")
    assert "line 2: not valid JSON" in refusal(body_of(record(1)) + b"{not json\n")
    assert "line 1: not a JSON object" in refusal(b"[1, 2]\n")
    assert "line 1: not a JSON object" in refusal(b'"a string"\n')


def test_the_keys_must_be_exactly_the_eight() -> None:
    missing = record(1)
    del missing["note"]
    assert "line 1" in refusal(body_of(missing)) and "missing ['note']" in refusal(body_of(missing))
    extra = record(1, label="included")
    assert "extra ['label']" in refusal(body_of(extra))


@pytest.mark.parametrize("bad", [True, "1", 1.0, None, [1]])
def test_annotation_id_must_be_an_integer_and_not_a_bool(bad: Any) -> None:
    assert "line 1: `annotation_id` must be an integer" in refusal(
        body_of({**record(1), "annotation_id": bad})
    )


@pytest.mark.parametrize("bad", [True, "1", 1.0, None, -1, [0]])
def test_criterion_number_must_be_a_non_negative_integer_and_not_a_bool(bad: Any) -> None:
    message = refusal(body_of(record(7, criterion_number=bad)))
    assert "line 1, annotation 7: `criterion_number` must be a non-negative integer" in message


def test_zero_is_a_criterion_number() -> None:
    assert parse_map(body_of(record(7, criterion_number=0))).lines[0].criterion_number == 0


@pytest.mark.parametrize("bad", ["", None, 5, f"{SECRET}-kind", "Inclusion"])
def test_kind_must_be_one_of_the_two_and_the_message_does_not_echo_it(bad: Any) -> None:
    message = refusal(body_of(record(1, kind=bad)))
    assert "`kind` must be one of" in message and SECRET not in message


@pytest.mark.parametrize("bad", ["E", "F", "v1", "", None, 1, f"{SECRET}-rule", "a"])
def test_rule_must_be_one_of_the_five_and_the_message_does_not_echo_it(bad: Any) -> None:
    message = refusal(body_of(record(1, rule=bad)))
    assert "`rule` must be one of" in message and SECRET not in message


@pytest.mark.parametrize("rule", ["B", "C", "D", "review"])
def test_a_null_note_is_for_rule_a_only(rule: str) -> None:
    assert "only rule A may have" in refusal(body_of(record(1, rule=rule, note=None)))
    assert parse_map(body_of(record(1, rule=rule, note="a note"))).lines[0].rule == rule


@pytest.mark.parametrize("bad", ["", 5, ["a"], {"a": 1}, True])
def test_a_note_is_a_non_empty_string_or_null(bad: Any) -> None:
    assert "`note` must be a non-empty string or null" in refusal(body_of(record(1, note=bad)))


@pytest.mark.parametrize("key", ["patient_id", "trial_id", "request_id"])
@pytest.mark.parametrize("bad", ["", None, 5])
def test_the_three_id_strings_are_non_empty_strings(key: str, bad: Any) -> None:
    assert f"`{key}` must be a non-empty string" in refusal(body_of(record(1, **{key: bad})))


def test_the_lines_must_be_sorted_by_annotation_id_and_no_id_may_repeat() -> None:
    assert "line 2: annotation 4 is out of order" in refusal(body_of(record(5), record(4)))
    assert "line 2: annotation 5 appears twice" in refusal(
        body_of(record(5), record(5, criterion_number=9))
    )


def test_no_two_lines_may_name_one_request_and_criterion_number() -> None:
    message = refusal(body_of(record(1, criterion_number=3), record(2, criterion_number=3)))
    assert "line 2: annotations 1 and 2 are both on" in message and RID in message
    # The same number on another call is fine.
    other = record(2, criterion_number=3, request_id=RID_EXC, kind="exclusion")
    assert len(parse_map(body_of(record(1, criterion_number=3), other)).lines) == 2


def test_a_message_never_holds_a_note() -> None:
    bad = body_of(record(1, note=f"{SECRET} note"), record(1, note=f"{SECRET} again"))
    assert SECRET not in refusal(bad)


# --- check_map ------------------------------------------------------------------------------------


def judgment(annotation_id: int, kind: Any = "inclusion", patient: str = "p1") -> Judgment:
    return Judgment(annotation_id, patient, "NCT00000001", kind, SECRET, (0,))


def exclusion(annotation_id: int, patient: str = "p1") -> Exclusion:
    return Exclusion(annotation_id, patient, "NCT00000001", f"reason {SECRET}", "source")


def excl(*entries: Exclusion) -> ExclusionList:
    return ExclusionList(2, tuple(entries), "0" * 64)


def call(
    request_id: str = RID,
    kind: Any = "inclusion",
    count: int = 10,
    patient_id: str = "p1",
    trial_id: str = "NCT00000001",
) -> CallShape:
    return CallShape(request_id, patient_id, trial_id, kind, count)


def map_of(*records: dict[str, Any]) -> AlignmentMap:
    return parse_map(body_of(*records))


def accepts() -> tuple[AlignmentMap, list[Judgment], ExclusionList, list[CallShape]]:
    """Three judgments: 1 and 2 in the map, 3 excluded."""
    return (
        map_of(record(1), record(2)),
        [judgment(1), judgment(2), judgment(3)],
        excl(exclusion(3)),
        [call(), call(RID_EXC, "exclusion")],
    )


def message_of(
    alignment_map: AlignmentMap,
    judgments: list[Judgment],
    exclusions: ExclusionList,
    calls: list[CallShape],
) -> str:
    with pytest.raises(MapError) as caught:
        check_map(alignment_map, judgments, exclusions, calls)
    text = str(caught.value)
    assert SECRET not in text  # a judgment carries a label, and no message may format one
    return text


def test_a_map_that_fits_passes() -> None:
    check_map(*accepts())


def test_a_judgment_in_both_the_map_and_the_exclusion_list_is_refused() -> None:
    alignment_map, judgments, _, calls = accepts()
    message = message_of(alignment_map, judgments, excl(exclusion(3), exclusion(2)), calls)
    assert "in both" in message and "2" in message


def test_a_judgment_in_neither_is_refused_naming_it() -> None:
    alignment_map, judgments, _, calls = accepts()
    message = message_of(alignment_map, [*judgments, judgment(4)], excl(exclusion(3)), calls)
    assert "in neither" in message and "4" in message


def test_many_in_neither_name_the_first_five_and_say_how_many_more() -> None:
    alignment_map, judgments, exclusions, calls = accepts()
    more = [judgment(n) for n in range(10, 20)]
    message = message_of(alignment_map, judgments + more, exclusions, calls)
    assert "10 judgments are in neither" in message
    assert "10, 11, 12, 13, 14 and 5 more" in message


def test_a_map_id_that_is_not_a_judgment_is_refused() -> None:
    _, judgments, exclusions, calls = accepts()
    message = message_of(map_of(record(1), record(2), record(9)), judgments, exclusions, calls)
    assert "not judgments" in message and "9" in message


def test_an_exclusion_id_that_is_not_a_judgment_is_refused() -> None:
    alignment_map, judgments, _, calls = accepts()
    message = message_of(alignment_map, judgments, excl(exclusion(3), exclusion(8)), calls)
    assert "not judgments" in message and "8" in message


def test_a_judgment_or_call_or_exclusion_listed_twice_is_refused() -> None:
    alignment_map, judgments, exclusions, calls = accepts()
    assert "annotation 1 appears twice" in message_of(
        alignment_map, [*judgments, judgment(1)], exclusions, calls
    )
    assert f"call {RID} appears twice" in message_of(
        alignment_map, judgments, exclusions, [*calls, call()]
    )
    assert "annotation 3 is listed twice" in message_of(
        alignment_map, judgments, excl(exclusion(3), exclusion(3)), calls
    )


def test_a_line_whose_patient_trial_or_kind_is_not_its_judgments_is_refused() -> None:
    _, judgments, exclusions, calls = accepts()
    wrong_patient = map_of(record(1, patient_id="p2"), record(2))
    assert "annotation 1: the map's patient" in message_of(
        wrong_patient, judgments, exclusions, calls
    )
    wrong_trial = map_of(record(1, trial_id="NCT00000002"), record(2))
    assert "annotation 1: the map's trial" in message_of(wrong_trial, judgments, exclusions, calls)
    wrong_kind = map_of(record(1, kind="exclusion", request_id=RID_EXC), record(2))
    assert "annotation 1: the map's kind" in message_of(wrong_kind, judgments, exclusions, calls)


def test_a_request_id_that_is_not_a_call_is_refused() -> None:
    _, judgments, exclusions, calls = accepts()
    unknown = map_of(record(1, request_id="p1__NCT00000001__zzz"), record(2))
    assert "annotation 1: call p1__NCT00000001__zzz is not in the test set" in message_of(
        unknown, judgments, exclusions, calls
    )


@pytest.mark.parametrize(
    "other",
    [
        {"patient_id": "p9"},
        {"trial_id": "NCT00000009"},
        {"kind": "exclusion"},
    ],
)
def test_a_call_for_another_patient_trial_or_kind_is_refused(other: dict[str, Any]) -> None:
    alignment_map, judgments, exclusions, _ = accepts()
    calls = [call(**other), call(RID_EXC, "exclusion")]
    assert "is for another patient, trial or kind" in message_of(
        alignment_map, judgments, exclusions, calls
    )


def test_a_criterion_number_at_or_past_the_calls_count_is_refused() -> None:
    _, judgments, exclusions, _ = accepts()
    calls = [call(count=2), call(RID_EXC, "exclusion")]
    # Line 1 is on criterion 1 of 2 (fine); line 2 is on criterion 2 of 2: one past the end.
    message = message_of(map_of(record(1), record(2)), judgments, exclusions, calls)
    assert (
        "annotation 2: criterion 2 is outside call" in message and "2 numbered criteria" in message
    )
    # Moved to criterion 0, the same two judgments fit a call of two.
    check_map(map_of(record(1), record(2, criterion_number=0)), judgments, exclusions, calls)


def test_no_message_holds_a_label_even_when_the_labels_are_all_sentinels() -> None:
    """Every refusal above is checked by ``message_of``; this one drives all the branches once more, on
    judgments whose consensus is the sentinel, and checks every message."""
    alignment_map, judgments, exclusions, calls = accepts()
    cases = [
        (map_of(record(1), record(2), record(9)), judgments, exclusions, calls),
        (alignment_map, [*judgments, judgment(4)], exclusions, calls),
        (map_of(record(1, patient_id="p2"), record(2)), judgments, exclusions, calls),
        (alignment_map, judgments, exclusions, [call(count=1), call(RID_EXC, "exclusion")]),
    ]
    for case in cases:
        message_of(*case)


# --- predictions ----------------------------------------------------------------------------------


def ok(number: int, label: str = "included", sentences: Any = (1,)) -> CriterionAnswer:
    return CriterionAnswer(str(number), "ok", label, ["why", list(sentences), label])


def failed(number: int, status: Any) -> CriterionAnswer:
    return CriterionAnswer(str(number), status, None, None)


def parsed_call(answers: tuple[CriterionAnswer, ...], outcome: Any = "ok") -> ParsedCall:
    return ParsedCall(outcome, answers, 1)


def test_an_ok_answer_becomes_a_prediction_with_its_label_and_sentences() -> None:
    alignment_map = map_of(record(7, criterion_number=1), record(9, criterion_number=0))
    parsed = {RID: parsed_call((ok(0, "not included", (2, 3)), ok(1, "included", ())))}
    result = predictions(alignment_map, parsed)
    assert [(p.annotation_id, p.outcome, p.label, p.sentences) for p in result] == [
        (7, "ok", "included", ()),
        (9, "ok", "not included", (2, 3)),
    ]  # in map order, each from its own criterion's answer


@pytest.mark.parametrize(
    "status", ["missing", "invalid label", "unparseable", "cut off", "refused", "no reply"]
)
def test_each_failure_kind_reaches_the_judgment_with_no_label_and_no_sentences(status: str) -> None:
    alignment_map = map_of(record(1, criterion_number=0), record(2, criterion_number=1))
    parsed = {RID: parsed_call((failed(0, status), ok(1)))}
    first, second = predictions(alignment_map, parsed)
    assert (first.annotation_id, first.outcome, first.label, first.sentences) == (
        1,
        status,
        None,
        None,
    )
    assert second.outcome == "ok"


def test_a_call_level_failure_reaches_every_judgment_of_the_call() -> None:
    """The parser gives a cut-off call's failure to every criterion; the applier needs no case of its own."""
    alignment_map = map_of(
        record(1, criterion_number=0), record(2, criterion_number=1), record(3, criterion_number=2)
    )
    for outcome in ("cut off", "refused", "unparseable", "no reply"):
        call_ = parsed_call(tuple(failed(i, outcome) for i in range(3)), outcome)
        result = predictions(alignment_map, {RID: call_})
        assert [(p.annotation_id, p.outcome, p.label) for p in result] == [
            (1, outcome, None),
            (2, outcome, None),
            (3, outcome, None),
        ]


def test_a_call_missing_from_the_parsed_calls_is_refused_naming_the_judgment_and_the_call() -> None:
    alignment_map = map_of(record(1, criterion_number=0))
    with pytest.raises(MapError, match=rf"annotation 1: call {RID} is not in the parsed calls"):
        predictions(alignment_map, {RID_EXC: parsed_call((ok(0),))})


@pytest.mark.parametrize(
    "numbers",
    [["0", "2"], ["1", "0"], ["1"], ["0", "0"], ["a", "b"], ["0", "1", "1"]],
)
def test_answers_that_do_not_number_exactly_zero_to_count_minus_one_are_refused(
    numbers: list[str],
) -> None:
    answers = tuple(CriterionAnswer(n, "ok", "included", ["why", [], "included"]) for n in numbers)
    with pytest.raises(MapError, match="not numbered exactly 0 to"):
        predictions(map_of(record(1, criterion_number=0)), {RID: parsed_call(answers)})


def test_a_criterion_beyond_the_answers_is_refused() -> None:
    with pytest.raises(MapError, match="criterion 3 is outside call"):
        predictions(map_of(record(1, criterion_number=3)), {RID: parsed_call((ok(0), ok(1)))})


def test_only_the_calls_the_map_uses_are_checked_and_each_is_checked_once() -> None:
    """A call the map does not use may be malformed; one it uses is checked even for a later line."""
    alignment_map = map_of(record(1, criterion_number=0), record(2, criterion_number=1))
    broken = (CriterionAnswer("5", "ok", "included", ["why", [], "included"]),)
    unused = {RID_EXC: parsed_call(broken)}
    assert len(predictions(alignment_map, {RID: parsed_call((ok(0), ok(1))), **unused})) == 2


# --- the real files (runs in CI) ------------------------------------------------------------------


def test_the_committed_map_fits_the_real_labels_exclusions_and_test_set() -> None:
    """``check_map`` over the label file's judgments, the committed map, exclusions-v2 and the calls of the
    committed test set (read here: request_id, patient_id, nct_id, kind, criterion_count and nothing else).
    Every one of the label file's judgments is in exactly one of the map and the list. Counts and IDs only."""
    labels = real_labels()
    inputs.require(LABELS_ID)
    root = inputs.ROOT
    alignment_map = load_map(root / ap.ALIGNMENT_V1)
    excluded = load_exclusions(EXCLUSIONS_V2)
    calls: list[CallShape] = []
    for line in (
        (root / "benchmark/testset/testset-v1.jsonl").read_text(encoding="utf-8").splitlines()
    ):
        row = json.loads(line)
        calls.append(
            CallShape(
                row["request_id"],
                row["patient_id"],
                row["nct_id"],
                row["kind"],
                row["criterion_count"],
            )
        )
    check_map(alignment_map, labels.judgments, excluded, calls)

    ids = [j.annotation_id for j in labels.judgments]
    mapped = [line.annotation_id for line in alignment_map.lines]
    listed = [entry.annotation_id for entry in excluded.entries]
    assert len(ids) == 1015 == len(set(ids))
    assert len(mapped) + len(listed) == 1015
    assert not set(mapped) & set(listed)
    assert set(mapped) | set(listed) == set(ids)
    assert len(calls) == 210
