"""The checks on a judgment reply (Part B doc §6, D2): what a family's page may rest on.

A call fails whole if there is no whole reply to read. Otherwise each line stands alone: the label must be one
of its list's, the quote must be this line's own words, and every cited sentence must exist. The first failure
wins, a failed line gets no label, and it is never asked again (D8).

**The evidence rule:** any label but "not enough information" with no cited sentence becomes "The story
doesn't say. Ask the care team." Lines the roles file codes (``against_list``, ``unclear``) get that label
from code.

Standard library only.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from nightingale_coxcomb.demo import roles
from nightingale_coxcomb.demo.requests import (
    DOES_NOT_APPLY,
    MAY_BE_IN_THE_WAY,
    MODEL_LABELS,
    NOT_APPLICABLE,
    NOT_ENOUGH,
    NOT_IN_THE_WAY,
    NOT_SAID,
    Call,
)

BY_MODEL = "model"
BY_ROLES = "roles"
NO_REPLY = "no reply"

# The list's label to the site's label. Code turns them over, so the model never handles the double negative.
SITE_LABEL: Mapping[tuple[str, str], str] = {
    ("inclusion", "included"): NOT_IN_THE_WAY,
    ("inclusion", "not included"): MAY_BE_IN_THE_WAY,
    ("inclusion", NOT_ENOUGH): NOT_SAID,
    ("inclusion", NOT_APPLICABLE): DOES_NOT_APPLY,
    ("exclusion", "excluded"): MAY_BE_IN_THE_WAY,
    ("exclusion", "not excluded"): NOT_IN_THE_WAY,
    ("exclusion", NOT_ENOUGH): NOT_SAID,
    ("exclusion", NOT_APPLICABLE): DOES_NOT_APPLY,
}
# The trial's own list mark at the front of a line: "4.", "b)", "(iii)". A model often leaves it out of a
# quote, and the words after it still say which line was judged (Part B doc §6 item 3, as changed 12/23).
_OWN_NUMBER = re.compile(r"^\(?(?:[0-9]{1,3}|[A-Za-z]|[ivxIVX]{1,5})[.)]\s+(?=\S)")
_ITEM_KEYS = ("position", "quote", "reason", "sentences", "label", "timing", "option")


@dataclass(frozen=True)
class Judged:
    """One judged or coded line's result. ``failure`` is None when it passed; then ``label`` is the site's."""

    position: int
    decided_by: str
    failure: str | None
    label: str | None = None  # the site's label
    model_label: str | None = None  # NIH's, in its canonical form
    changed: bool = False  # by the evidence rule
    sentences: tuple[int, ...] = ()
    timing: bool = False
    option: bool = False  # as passed on: false when the evidence rule changed the label
    warnings: tuple[str, ...] = ()
    raw: Mapping[str, Any] = field(default_factory=dict)  # the reply's item, as it came

    @property
    def passed(self) -> bool:
        return self.failure is None


@dataclass(frozen=True)
class CallResult:
    failure: str | None  # why the whole call failed
    lines: Mapping[int, Judged]
    ignored: int = 0  # items for positions never asked about


def _refuse_constant(name: str) -> float:
    raise ValueError(f"{name} is not JSON")


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("an object names a key twice")
    return dict(pairs)


def whole_reply(reply: Mapping[str, Any] | None, model: str) -> tuple[Any, str | None]:
    """(the reply's JSON, None) if it is a whole reply from ``model``; (None, why) if not.

    ``reply`` is one line of a ``replies.jsonl``, as the Batch returned it, or None where there is no reply.
    """
    if not isinstance(reply, Mapping):
        return None, NO_REPLY
    result = reply.get("result")
    if not isinstance(result, Mapping) or result.get("type") != "succeeded":
        return None, NO_REPLY
    message = result.get("message")
    if not isinstance(message, Mapping):
        return None, "the reply has no message"
    stop = message.get("stop_reason")
    if stop != "end_turn":
        return None, f"the reply stopped with {stop!r}, not 'end_turn'"
    if message.get("model") != model:
        return None, "another model answered"
    content = message.get("content")
    if not isinstance(content, list) or not all(isinstance(block, Mapping) for block in content):
        return None, "the reply's content is not a list of blocks"
    texts = [block.get("text") for block in content if block.get("type") == "text"]
    if len(texts) != 1 or not isinstance(texts[0], str):
        return None, "the reply does not hold one block of text"
    try:
        return (
            json.loads(texts[0], parse_constant=_refuse_constant, object_pairs_hook=_no_duplicates),
            None,
        )
    except ValueError:
        return None, "the reply's text is not JSON"


def _items(value: Any) -> list[Mapping[str, Any]] | None:
    """``{"lines": [{"position": <whole number>, ...}]}``, or None if it is anything else."""
    if not isinstance(value, Mapping) or set(value) != {"lines"}:
        return None
    lines = value["lines"]
    if not isinstance(lines, list):
        return None
    for item in lines:
        if not isinstance(item, Mapping):
            return None
        position = item.get("position")
        if isinstance(position, bool) or not isinstance(position, int):
            return None
    return lines


def _is_the_line(quote: str, text: str) -> bool:
    """The line's own words, once spaces are evened out, with or without the trial's own "4." in front."""
    given, wanted = roles.evened(quote), roles.evened(text)
    return given == wanted or given == _OWN_NUMBER.sub("", wanted, count=1)


def judge_line(
    item: Mapping[str, Any], line: roles.Line, section: str, story_length: int
) -> Judged:
    """One item against its line: label, then quote, then sentences. The first failure wins."""

    def failed(why: str) -> Judged:
        return Judged(line.position, BY_MODEL, why, raw=item)

    label = item.get("label")
    wanted = {name.casefold(): name for name in MODEL_LABELS[section]}
    canonical = wanted.get(label.casefold()) if isinstance(label, str) else None
    if canonical is None:
        return failed(f"label: not one of the {section} list's labels")
    quote = item.get("quote")
    if not isinstance(quote, str) or not _is_the_line(quote, line.text):
        return failed("quote: not this line's own text")
    sentences = item.get("sentences")
    if not isinstance(sentences, list):
        return failed("sentences: not a list")
    cited: list[int] = []
    for index in sentences:
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < story_length:
            return failed("sentences: cites a sentence the story does not have")
        if index not in cited:
            cited.append(index)
    for key in ("timing", "option"):
        if not isinstance(item.get(key), bool):
            return failed(f"{key}: not true or false")
    if not isinstance(item.get("reason"), str):
        return failed("reason: not text")
    extra = sorted(set(item) - set(_ITEM_KEYS))
    if extra:
        return failed(f"{extra[0]}: not a field that was asked for")
    changed = canonical != NOT_ENOUGH and not cited
    return Judged(
        line.position,
        BY_MODEL,
        None,
        label=NOT_SAID if changed else SITE_LABEL[(section, canonical)],
        model_label=canonical,
        changed=changed,
        sentences=tuple(cited),
        timing=item["timing"],
        option=False if changed else item["option"],
        raw=item,
    )


def check_call(
    call: Call, reply: Mapping[str, Any] | None, trial: roles.Trial, story_length: int
) -> CallResult:
    """Every position the call asked about gets one result."""
    value, why = whole_reply(reply, call.body["model"])
    items = _items(value) if why is None else None
    if why is None and items is None:
        why = "the reply is not the JSON that was asked for"
    if items is None:
        return CallResult(
            why,
            {p: Judged(p, BY_MODEL, f"the whole call failed: {why}") for p in call.positions},
        )
    given: dict[int, list[Mapping[str, Any]]] = {}
    ignored = 0
    for item in items:
        if item["position"] in call.positions:
            given.setdefault(item["position"], []).append(item)
        else:
            ignored += 1
    found = {}
    for position in call.positions:
        answers = given.get(position, [])
        if not answers:
            found[position] = Judged(position, BY_MODEL, "position: missing from the reply")
        elif len(answers) > 1:
            found[position] = Judged(position, BY_MODEL, "position: given twice", raw=answers[0])
        else:
            found[position] = judge_line(
                answers[0], trial.line(position), call.section, story_length
            )
    return CallResult(None, found, ignored)


def coded(line: roles.Line) -> Judged:
    """An ``against_list`` or ``unclear`` line's label, from code: the story doesn't say, no sentences."""
    return Judged(line.position, BY_ROLES, None, label=NOT_SAID)


def mark_groups(trial: roles.Trial, results: Mapping[int, Judged]) -> dict[int, Judged]:
    """A warning on each line of a lead-in whose judged lines, two or more, all came back "not applicable"."""
    marked = dict(results)
    for lead in trial.lines:
        if lead.kind != "lead_in":
            continue
        under: Sequence[int] = [
            line.position
            for line in trial.lines
            if line.judged and lead.position in line.lead_ins and line.position in results
        ]
        whole = [
            line.position for line in trial.lines if line.judged and lead.position in line.lead_ins
        ]
        if len(under) < 2 or len(under) != len(whole):
            continue
        if all(results[p].passed and results[p].model_label == NOT_APPLICABLE for p in under):
            warning = f"every judged line under position {lead.position} is 'not applicable'"
            for position in under:
                marked[position] = replace(
                    marked[position], warnings=(*marked[position].warnings, warning)
                )
    return marked


def trial_results(
    trial: roles.Trial,
    calls: Sequence[Call],
    replies: Mapping[str, Mapping[str, Any] | None],
    story_length: int,
) -> tuple[dict[int, Judged], list[CallResult]]:
    """Every judged and coded line of a trial, with the group warnings, and each call's own result."""
    results: dict[int, Judged] = {}
    whole: list[CallResult] = []
    for call in calls:
        if call.nct_id != trial.nct_id:
            continue
        checked = check_call(call, replies[call.request_id], trial, story_length)
        whole.append(checked)
        results.update(checked.lines)
    for line in trial.lines:
        if line.coded:
            results[line.position] = coded(line)
    return mark_groups(trial, results), whole
