"""The parser reads a saved reply by ``planning/07`` §6.1's rules and nothing else, and repairs nothing.

Every case is built by hand, offline: no model, no network. The only files read are the two system prompts, to
prove the label sets were copied from NIH's prompt and not remembered. ``planning/07`` §6.4 item 4 (an example
object before the real one, a reply cut off mid-object, a label from the other type's set) is covered by name.
Each case has teeth: the two mutation checks recorded in the Phase 1 IMPLEMENTATION doc §11a (taking the first
object instead of the last; deleting the cut-off rule) each make one of these fail.
"""

from __future__ import annotations

import copy
import json
import re
from typing import Any

import pytest

from nightingale_coxcomb.instrument.parser import (
    LABELS,
    NO_REPLY,
    ParsedCall,
    ReplyView,
    UnknownStop,
    anthropic_view,
    normalize_label,
    ollama_view,
    parse,
)
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind
from tests import inputs

# --- helpers -----------------------------------------------------------------


def anthropic_message(
    text: str, stop_reason: str = "end_turn", thinking: str | None = None
) -> dict[str, Any]:
    """A saved Messages API message, as the SDK's ``model_dump`` writes it (the parts the parser reads)."""
    content: list[dict[str, Any]] = []
    if thinking is not None:
        content.append({"type": "thinking", "thinking": thinking, "signature": "sig"})
    content.append({"type": "text", "text": text})
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-test",
        "content": content,
        "stop_reason": stop_reason,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def ollama_response(text: str, done_reason: str = "stop") -> dict[str, Any]:
    return {
        "model": "test",
        "message": {"role": "assistant", "content": text},
        "done": True,
        "done_reason": done_reason,
    }


def entries(labels: list[str]) -> dict[str, Any]:
    return {str(i): [f"because {i}", [i], label] for i, label in enumerate(labels)}


def reply(labels: list[str]) -> str:
    return json.dumps(entries(labels))


def read(
    text: str,
    labels_kind: Kind = "inclusion",
    count: int = 2,
    stop: str = "end",
) -> ParsedCall:
    return parse(ReplyView(text, stop), kind=labels_kind, criterion_count=count)  # type: ignore[arg-type]


def statuses(call: ParsedCall) -> list[str]:
    return [a.status for a in call.answers]


def labels_of(call: ParsedCall) -> list[str | None]:
    return [a.label for a in call.answers]


INC = ["included", "not included", "not applicable", "not enough information"]
EXC = ["excluded", "not excluded", "not applicable", "not enough information"]


# --- clean replies -----------------------------------------------------------


def test_a_clean_inclusion_reply_is_ok_on_every_criterion() -> None:
    call = read(reply(INC), "inclusion", 4)
    assert call.outcome == "ok"
    assert statuses(call) == ["ok"] * 4
    assert labels_of(call) == INC
    assert [a.number for a in call.answers] == ["0", "1", "2", "3"]


def test_a_clean_exclusion_reply_is_ok_on_every_criterion() -> None:
    call = read(reply(EXC), "exclusion", 4)
    assert call.outcome == "ok"
    assert statuses(call) == ["ok"] * 4
    assert labels_of(call) == EXC


def test_raw_is_the_value_as_found() -> None:
    call = read(reply(["included", "not included"]))
    assert call.answers[0].raw == ["because 0", [0], "included"]
    assert call.answers[1].raw == ["because 1", [1], "not included"]


def test_text_around_the_object_is_ignored() -> None:
    text = f"Here is my answer.\n{reply(['included', 'not included'])}\nI hope that helps."
    call = read(text)
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]


def test_nihs_fenced_habit_is_parsed_with_no_stripping() -> None:
    text = f"```json\n{reply(['included', 'not included'])}\n```"
    call = read(text)
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]


# --- planning/07 §6.4 item 4 -------------------------------------------------


def test_an_example_object_before_the_real_one_loses() -> None:
    example = reply(["not applicable", "not applicable"])
    real = reply(["included", "not included"])
    text = f"The format looks like this:\n{example}\nMy answer:\n{real}"
    call = read(text)
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]


def test_a_reply_cut_off_mid_object_is_cut_off_everywhere() -> None:
    truncated = reply(["included", "not included"])[:-12]
    call = read(truncated, stop="cut off")
    assert call.outcome == "cut off"
    assert statuses(call) == ["cut off", "cut off"]


def test_the_same_truncated_text_that_ended_normally_is_unparseable() -> None:
    """Nothing is repaired: the stop reason alone says a reply was cut off."""
    truncated = reply(["included", "not included"])[:-12]
    call = read(truncated, stop="end")
    assert call.outcome == "unparseable"
    assert statuses(call) == ["unparseable", "unparseable"]


def test_a_label_from_the_other_types_set_is_invalid_on_that_criterion_only() -> None:
    call = read(reply(["included", "excluded"]), "inclusion")
    assert call.outcome == "ok"
    assert statuses(call) == ["ok", "invalid label"]
    assert labels_of(call) == ["included", None]
    call = read(reply(["included", "excluded"]), "exclusion")
    assert statuses(call) == ["invalid label", "ok"]


# --- the stop decides first --------------------------------------------------


def test_a_refusal_is_refused_everywhere_even_with_a_valid_object_in_the_text() -> None:
    call = read(reply(["included", "not included"]), stop="refused")
    assert call.outcome == "refused"
    assert statuses(call) == ["refused", "refused"]
    assert labels_of(call) == [None, None]


def test_a_max_tokens_stop_with_a_complete_object_is_still_cut_off() -> None:
    call = read(reply(["included", "not included"]), stop="cut off")
    assert call.outcome == "cut off"
    assert statuses(call) == ["cut off", "cut off"]
    assert [a.raw for a in call.answers] == [None, None]


def test_no_reply_is_no_reply_everywhere() -> None:
    call = parse(NO_REPLY, kind="inclusion", criterion_count=3)
    assert call.outcome == "no reply"
    assert statuses(call) == ["no reply"] * 3
    assert ReplyView("", "no reply") == NO_REPLY


# --- missing, and which objects count ----------------------------------------


def test_a_skipped_criterion_is_missing_and_the_rest_are_ok() -> None:
    body = entries(["included", "not included", "not applicable"])
    del body["1"]
    call = read(json.dumps(body), count=3)
    assert call.outcome == "ok"
    assert statuses(call) == ["ok", "missing", "ok"]
    assert call.answers[1].raw is None


def test_a_one_indexed_reply_is_unparseable() -> None:
    body = {str(i + 1): ["r", [i], "included"] for i in range(2)}
    call = read(json.dumps(body), count=2)
    assert call.outcome == "unparseable"
    assert statuses(call) == ["unparseable", "unparseable"]


def test_an_empty_object_alone_is_unparseable_when_the_call_has_criteria() -> None:
    call = read("{}", count=2)
    assert call.outcome == "unparseable"
    assert statuses(call) == ["unparseable", "unparseable"]


def test_an_empty_object_before_the_real_one_is_ignored() -> None:
    call = read(f"Start: {{}}\n{reply(['included', 'not included'])}")
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]


def test_a_call_with_no_criteria_and_an_empty_object_is_ok_with_no_answers() -> None:
    call = read("{}", count=0)
    assert call == ParsedCall("ok", (), 1)


def test_a_call_with_no_criteria_and_any_other_object_is_unparseable() -> None:
    call = read(reply(["included"]), count=0)
    assert call == ParsedCall("unparseable", (), 0)


def test_a_call_with_no_criteria_and_no_object_is_unparseable() -> None:
    assert read("There are none.", count=0) == ParsedCall("unparseable", (), 0)


def test_an_object_with_a_key_outside_the_numbers_is_not_a_candidate() -> None:
    body = entries(["included", "not included"])
    body["extra"] = ["r", [], "included"]
    assert read(json.dumps(body)).outcome == "unparseable"


def test_a_wrapper_is_not_a_candidate_but_the_inner_object_is_taken() -> None:
    text = json.dumps({"result": entries(["included", "not included"])})
    call = read(text)
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]


def test_an_object_inside_a_reasoning_string_loses_to_the_object_that_holds_it() -> None:
    """The reasoning quotes an object as an escaped string: not decodable, so the outer is taken."""
    quoted = json.dumps({"0": ["x", [], "not applicable"]})
    reasoning = f"I would write {quoted} here"
    body = {"0": [reasoning, [0], "included"], "1": ["r", [1], "not included"]}
    call = read(json.dumps(body))
    assert labels_of(call) == ["included", "not included"]


def test_a_candidate_nested_inside_another_is_dropped_though_it_starts_later() -> None:
    """A decodable object inside the taken object's span must not win by starting last."""
    inner = {"1": ["inner", [], "not applicable"]}
    body = {"0": [inner, [0], "included"], "1": ["r", [1], "not included"]}
    call = read(json.dumps(body))
    assert call.outcome == "ok"
    assert statuses(call) == ["ok", "ok"]
    assert labels_of(call) == ["included", "not included"]


def test_the_last_of_several_top_level_objects_is_taken() -> None:
    first = reply(["included", "included"])
    last = reply(["not included", "not included"])
    assert labels_of(read(f"{first}\n\n{last}")) == ["not included", "not included"]


def test_braces_in_prose_do_not_break_the_scan() -> None:
    text = f"Note {{this}} and {{ that: 1 }}.\n{reply(['included', 'not included'])}\nDone {{."
    assert read(text).outcome == "ok"


# --- input the decoder itself cannot take (the 2026-12-07 review, A1) ------


def too_deep() -> str:
    """An unterminated object holding a run of ``[`` deep enough to raise ``RecursionError`` here.

    Found by running ``raw_decode`` on this Python (3.13.14): nesting of 5,000 is a ``JSONDecodeError``
    (unterminated), 10,000 is a ``RecursionError``. 100,000 is far past the line, and
    ``test_the_hostile_inputs_really_do_crash_the_decoder`` fails if a future Python changes that.
    """
    return '{"0": ' + "[" * 100_000


def too_many_digits() -> str:
    """An integer literal over Python's 4,300-digit limit, which raises a plain ``ValueError``."""
    return '{"0": ' + "9" * 5_000 + "}"


HOSTILE = pytest.mark.parametrize(
    "hostile", [too_deep, too_many_digits], ids=["recursion", "int digit limit"]
)


def test_the_hostile_inputs_really_do_crash_the_decoder() -> None:
    """Without this the next tests could pass on input the decoder handles after all."""
    with pytest.raises(RecursionError):
        json.JSONDecoder().raw_decode(too_deep(), 0)
    with pytest.raises(ValueError) as caught:
        json.JSONDecoder().raw_decode(too_many_digits(), 0)
    assert not isinstance(caught.value, json.JSONDecodeError)


@HOSTILE
def test_a_position_the_decoder_cannot_take_is_skipped_and_the_real_object_before_it_wins(
    hostile: Any,
) -> None:
    """The real object comes first; the hostile one after it starts later but yields no candidate."""
    real = reply(["included", "not included"])
    call = read(f"{real}\n{hostile()}")
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]
    assert call.candidates == 1


@HOSTILE
def test_a_position_the_decoder_cannot_take_is_skipped_and_the_real_object_after_it_is_taken(
    hostile: Any,
) -> None:
    real = reply(["included", "not included"])
    call = read(f"{hostile()}\n{real}")
    assert call.outcome == "ok"
    assert labels_of(call) == ["included", "not included"]
    assert call.candidates == 1


@HOSTILE
def test_a_position_the_decoder_cannot_take_alone_is_unparseable(hostile: Any) -> None:
    call = read(hostile())
    assert call == ParsedCall("unparseable", (call.answers[0], call.answers[1]), 0)
    assert statuses(call) == ["unparseable", "unparseable"]


# --- the diagnostic count (A2) -----------------------------------------------


def test_a_clean_reply_has_one_candidate() -> None:
    assert read(reply(["included", "not included"])).candidates == 1


def test_an_example_object_followed_by_the_real_one_has_two_candidates() -> None:
    example = reply(["not applicable", "not applicable"])
    real = reply(["included", "not included"])
    call = read(f"Format:\n{example}\nMine:\n{real}")
    assert call.candidates == 2
    assert labels_of(call) == ["included", "not included"]


def test_a_wrapper_holding_the_real_object_has_one_candidate() -> None:
    text = json.dumps({"result": entries(["included", "not included"])})
    assert read(text).candidates == 1


def test_an_unparseable_reply_has_zero_candidates() -> None:
    assert read("no json at all").candidates == 0
    assert read("{}", count=2).candidates == 0


def test_a_nested_candidate_is_not_counted() -> None:
    inner = {"1": ["inner", [], "not applicable"]}
    body = {"0": [inner, [0], "included"], "1": ["r", [1], "not included"]}
    assert read(json.dumps(body)).candidates == 1


@pytest.mark.parametrize("stop", ["cut off", "refused", "no reply"])
def test_a_call_level_stop_has_no_candidate_count(stop: str) -> None:
    """The stop decided before any scan, so there is nothing to count, even with an object in the text."""
    assert read(reply(["included", "not included"]), stop=stop).candidates is None
    assert parse(NO_REPLY, kind="inclusion", criterion_count=2).candidates is None


def test_the_decided_consequence_of_the_subset_rule_a_trailing_fragment_is_taken() -> None:
    """PINS A DECIDED CONSEQUENCE (planning/07 §6.1, 2026-12-07; not a bug to be fixed here).

    A full object followed by a one-criterion fragment: the fragment is a candidate (a non-empty subset of
    the call's numbers) and starts last, so it is taken, and criterion 0 is ``missing``. The count is what
    lets Phase 1.5 and the pilot show how often this happens, before Phase 2.5's lock freezes the rule.
    """
    full = reply(["included", "not included"])
    fragment = json.dumps({"1": ["r", [1], "included"]})
    call = read(f"{full}\nCorrection:\n{fragment}")
    assert call.outcome == "ok"
    assert statuses(call) == ["missing", "ok"]
    assert labels_of(call) == [None, "included"]
    assert call.candidates == 2


# --- labels ------------------------------------------------------------------


def test_normalization_lowers_trims_and_collapses() -> None:
    assert normalize_label("  Not   Included ") == "not included"
    assert normalize_label("NOT\tENOUGH\n information") == "not enough information"
    call = read(reply(["  Not   Included ", "INCLUDED"]))
    assert labels_of(call) == ["not included", "included"]
    assert call.answers[0].raw[2] == "  Not   Included "


def test_synonyms_are_not_accepted() -> None:
    call = read(reply(["Eligible", "not eligible"]))
    assert statuses(call) == ["invalid label", "invalid label"]


def test_the_wrong_types_label_is_invalid_both_ways() -> None:
    assert statuses(read(reply(["included", "included"]), "exclusion")) == ["invalid label"] * 2
    assert statuses(read(reply(["excluded", "excluded"]), "inclusion")) == ["invalid label"] * 2
    assert statuses(read(reply(["not excluded", "x"]), "inclusion")) == ["invalid label"] * 2


@pytest.mark.parametrize(
    "value",
    [
        "included",
        ["reason", [1]],
        ["reason", [1], "included", "extra"],
        ["reason", [1], None],
        ["reason", [1], 3],
        ["reason", [1], ["included"]],
        {"reason": "included"},
        None,
        [],
    ],
    ids=[
        "bare string",
        "list of 2",
        "list of 4",
        "None",
        "number",
        "list label",
        "dict",
        "null",
        "empty",
    ],
)
def test_a_value_that_is_not_nihs_shape_is_an_invalid_label(value: Any) -> None:
    text = json.dumps({"0": value, "1": ["r", [1], "included"]})
    call = read(text)
    assert call.outcome == "ok"
    assert statuses(call) == ["invalid label", "ok"]
    assert call.answers[0].label is None
    assert call.answers[0].raw == value


def test_labels_equal_the_sets_in_nihs_system_prompts() -> None:
    """The sets were copied from the prompt files; this reads the files and compares."""
    assert set(LABELS) == set(KINDS)
    for kind in KINDS:
        text = (inputs.ROOT / f"benchmark/prompts/matching-v1/system-{kind}.txt").read_text()
        sets = re.findall(r"chosen from (\{[^}]*\})", text)
        assert len(sets) == 1, f"system-{kind}.txt: expected one label set, found {len(sets)}"
        assert frozenset(re.findall(r'"([^"]+)"', sets[0])) == LABELS[kind]
    assert LABELS["inclusion"] & LABELS["exclusion"] == {"not applicable", "not enough information"}


# --- the views ---------------------------------------------------------------


def test_anthropic_view_ignores_thinking_blocks() -> None:
    view = anthropic_view(anthropic_message("the answer", thinking="hmm, let me think"))
    assert view == ReplyView("the answer", "end")


def test_anthropic_view_joins_text_blocks_with_nothing_between() -> None:
    message = anthropic_message("unused")
    message["content"] = [
        {"type": "text", "text": '{"0": '},
        {"type": "thinking", "thinking": "ignored", "signature": "s"},
        {"type": "text", "text": '["r", [1], "included"]}'},
    ]
    assert anthropic_view(message).text == '{"0": ["r", [1], "included"]}'


@pytest.mark.parametrize(
    ("reason", "stop"),
    [("end_turn", "end"), ("max_tokens", "cut off"), ("refusal", "refused")],
)
def test_anthropic_view_maps_the_three_known_stop_reasons(reason: str, stop: str) -> None:
    assert anthropic_view(anthropic_message("t", reason)).stop == stop


@pytest.mark.parametrize(
    "reason",
    ["stop_sequence", "pause_turn", "tool_use", "model_context_window_exceeded", ""],
)
def test_anthropic_view_refuses_to_guess_an_unknown_stop_reason(reason: str) -> None:
    with pytest.raises(UnknownStop, match=re.escape(repr(reason))):
        anthropic_view(anthropic_message("t", reason))


def test_anthropic_view_refuses_a_missing_stop_reason() -> None:
    message = anthropic_message("t")
    message["stop_reason"] = None
    with pytest.raises(UnknownStop, match="None"):
        anthropic_view(message)
    del message["stop_reason"]
    with pytest.raises(UnknownStop, match="None"):
        anthropic_view(message)


@pytest.mark.parametrize(("reason", "stop"), [("stop", "end"), ("length", "cut off")])
def test_ollama_view_maps_the_known_done_reasons(reason: str, stop: str) -> None:
    assert ollama_view(ollama_response("text", reason)) == ReplyView("text", stop)  # type: ignore[arg-type]


def test_ollama_view_refuses_to_guess_an_unknown_done_reason() -> None:
    with pytest.raises(UnknownStop, match="load"):
        ollama_view(ollama_response("t", "load"))


def test_the_views_feed_the_parser() -> None:
    text = reply(["included", "not included"])
    for view in (
        anthropic_view(anthropic_message(text)),
        ollama_view(ollama_response(text)),
    ):
        assert parse(view, kind="inclusion", criterion_count=2).outcome == "ok"
    assert (
        parse(
            anthropic_view(anthropic_message(text, "max_tokens")),
            kind="inclusion",
            criterion_count=2,
        ).outcome
        == "cut off"
    )
    assert (
        parse(
            ollama_view(ollama_response(text, "length")), kind="inclusion", criterion_count=2
        ).outcome
        == "cut off"
    )


# --- the shape of the result, and purity -------------------------------------


def a_reply_of(outcome: str, count: int) -> ReplyView:
    """A saved reply that parses to ``outcome`` for a call of ``count`` criteria."""
    text = json.dumps(entries(["included"] * count)) if count else "{}"
    return {
        "ok": ReplyView(text, "end"),
        "unparseable": ReplyView("no json here", "end"),
        "cut off": ReplyView(text, "cut off"),
        "refused": ReplyView("I cannot help with that.", "refused"),
        "no reply": NO_REPLY,
    }[outcome]


@pytest.mark.parametrize("outcome", ["ok", "unparseable", "cut off", "refused", "no reply"])
@pytest.mark.parametrize("count", [0, 1, 3])
def test_answers_are_exactly_one_per_criterion_in_order(outcome: str, count: int) -> None:
    call = parse(a_reply_of(outcome, count), kind="inclusion", criterion_count=count)
    assert call.outcome == outcome
    assert [a.number for a in call.answers] == [str(i) for i in range(count)]
    if outcome == "ok":
        assert all(a.status == "ok" for a in call.answers)
    else:
        assert all(a.status == outcome for a in call.answers)
        assert all(a.label is None and a.raw is None for a in call.answers)


def test_a_negative_criterion_count_is_an_error() -> None:
    with pytest.raises(ValueError, match="-1"):
        parse(NO_REPLY, kind="inclusion", criterion_count=-1)


def test_an_unknown_kind_is_an_error_whatever_the_stop() -> None:
    with pytest.raises(ValueError, match="unknown kind"):
        parse(NO_REPLY, kind="inclusive", criterion_count=1)  # type: ignore[arg-type]


def test_parse_does_not_mutate_its_inputs() -> None:
    message = anthropic_message(reply(["included", "not included"]), thinking="t")
    before = copy.deepcopy(message)
    view = anthropic_view(message)
    parse(view, kind="inclusion", criterion_count=2)
    assert message == before
    assert view == ReplyView(reply(["included", "not included"]), "end")


def test_the_results_are_frozen() -> None:
    call = read(reply(["included", "not included"]))
    with pytest.raises(AttributeError):
        call.outcome = "refused"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        call.answers[0].label = "x"  # type: ignore[misc]


def test_the_module_imports_nothing_outside_the_standard_library_and_the_builder() -> None:
    """The architecture test enforces the layering; this names the parser's own promise."""
    from tests.test_architecture import PACKAGE, imports

    source = (PACKAGE / "instrument" / "parser.py").read_text()
    outside = {
        name
        for _, name in imports(source)
        if name.split(".")[0]
        not in {"__future__", "json", "collections", "dataclasses", "types", "typing"}
    }
    assert outside == {"nightingale_coxcomb.instrument.request_builder"}
