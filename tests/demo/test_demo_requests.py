"""Which lines go in which request, and what a request may hold (invented trials and prompts)."""

from __future__ import annotations

from pathlib import Path

import pytest

from nightingale_coxcomb.demo import judgments, requests, roles
from nightingale_coxcomb.run import backends
from tests.demo.run_fixtures import (
    DEV_TRIALS,
    SENTENCES,
    line,
    trial,
    write_prompts,
)
from tests.fake_backends import FakeAnthropic, as_client

NCT = DEV_TRIALS[0]


def prompts(tmp_path: Path) -> tuple[requests.Prompt, requests.Prompt]:
    write_prompts(tmp_path)
    return (
        requests.load_prompt(tmp_path, "judgment", "v1"),
        requests.load_prompt(tmp_path, "explanation", "v1"),
    )


def judgment_calls(tmp_path: Path, a_trial: roles.Trial | None = None) -> list[requests.Call]:
    return requests.judgment_calls(
        trial=a_trial or trial(NCT, roles.DEVELOPMENT),
        title="A {pretend}\n study",
        conditions=("Pretend illness", "Other {story}"),
        sentences=SENTENCES,
        prompt=prompts(tmp_path)[0],
        model="claude-haiku-5-5",
        effort="high",
        max_tokens=100,
    )


def big_trial(sizes: list[int]) -> roles.Trial:
    """Top-level lead-ins, each holding ``size`` rules."""
    lines = [line(1, "section_heading", "inclusion", "Inclusion Criteria:", None)]
    position = 2
    for size in sizes:
        lead = position
        lines.append(line(lead, "lead_in", "inclusion", "Group:", roles.INTRODUCTION))
        for n in range(1, size + 1):
            lines.append(
                line(
                    lead + n, "rule", "inclusion", f"Rule {lead + n}", roles.RULE, lead_ins=(lead,)
                )
            )
        position = lead + size + 1
    return trial(NCT, roles.DEVELOPMENT, tuple(lines))


# --- chunking -----------------------------------------------------------------------------


def test_whole_groups_are_packed_in_order_and_every_line_is_in_one_call() -> None:
    a_trial = big_trial([10, 10, 10, 4])
    chunks = requests.chunks(a_trial, "inclusion")
    assert [len(c) for c in chunks] == [20, 14]
    assert sorted(p for c in chunks for p in c) == [x.position for x in a_trial.judged("inclusion")]


def test_a_30_line_group_is_cut_and_only_it() -> None:
    chunks = requests.chunks(big_trial([3, 30, 3]), "inclusion")
    assert [len(c) for c in chunks] == [3, 25, 8]


def test_a_line_in_no_call_or_in_two_is_refused() -> None:
    with pytest.raises(requests.RequestError, match="in no call"):
        requests.check_partition([1, 2], [(1,)])
    with pytest.raises(requests.RequestError, match="in two calls"):
        requests.check_partition([1, 2], [(1, 2), (2,)])
    with pytest.raises(requests.RequestError, match="not a judged line"):
        requests.check_partition([1], [(1, 2)])


def test_a_list_with_no_judged_line_makes_no_call(tmp_path: Path) -> None:
    only = (
        line(1, "section_heading", "inclusion", "Inclusion Criteria:", None),
        line(2, "rule", "inclusion", "A rule", roles.RULE),
        line(3, "section_heading", "exclusion", "Exclusion Criteria:", None),
        line(4, "rule", "exclusion", "None", roles.NONE),
    )
    calls = judgment_calls(tmp_path, trial(NCT, roles.DEVELOPMENT, only))
    assert [c.request_id for c in calls] == [f"j-{NCT}-inc-1"]


# --- the judgment request ------------------------------------------------------------------


def test_ids_outline_story_and_positions(tmp_path: Path) -> None:
    calls = judgment_calls(tmp_path)
    assert [c.request_id for c in calls] == [f"j-{NCT}-inc-1", f"j-{NCT}-exc-1"]
    assert calls[0].positions == (2, 3, 4, 5) and calls[1].positions == (8,)
    user = calls[0].body["messages"][0]["content"]
    assert "0. Sam is nine.\n1. Sam had surgery" in user
    assert "# Inclusion Criteria:\n[2] Patients" in user
    assert "\n  [3] Pretend type A\n" in user
    assert "[6] Note: nothing is asked here (note)" in user
    assert "Exclusion" not in user
    assert "[9] Must sign the pretend form" in calls[1].body["messages"][0]["content"]
    assert "P=[2, 3, 4, 5]" in user


def test_braces_in_a_rule_or_a_title_are_put_in_as_they_are(tmp_path: Path) -> None:
    user = judgment_calls(tmp_path)[0].body["messages"][0]["content"]
    assert "At least {x} days at 1,000 units {y" in user
    assert "T=A {pretend} study" in user and "Other {story}" in user
    assert "Sam is nine." not in user.split("\nC=")[1].split("\nS=")[0]


@pytest.mark.parametrize(
    ("change", "match"),
    [
        (("user.txt", "T={title}"), "missing the slots"),
        (("user.txt", "{title}{conditions}{story}{outline}{positions}{extra}"), "unknown"),
        (("system-inclusion.txt", "  \n"), "empty"),
    ],
)
def test_a_prompt_folder_is_refused(tmp_path: Path, change: tuple[str, str], match: str) -> None:
    write_prompts(tmp_path)
    (tmp_path / "prompts" / "judgment-v1" / change[0]).write_text(change[1])
    with pytest.raises(requests.RequestError, match=match):
        requests.load_prompt(tmp_path, "judgment", "v1")


def test_a_missing_or_extra_file_and_no_folder_are_refused(tmp_path: Path) -> None:
    write_prompts(tmp_path)
    folder = tmp_path / "prompts" / "judgment-v1"
    (folder / "extra.txt").write_text("x")
    with pytest.raises(requests.RequestError, match="extra"):
        requests.load_prompt(tmp_path, "judgment", "v1")
    (folder / "extra.txt").unlink()
    (folder / "user.txt").unlink()
    with pytest.raises(requests.RequestError, match="missing"):
        requests.load_prompt(tmp_path, "judgment", "v1")
    with pytest.raises(requests.RequestError, match="no folder"):
        requests.load_prompt(tmp_path, "judgment", "v9")


def test_the_prompt_hash_covers_names_and_bytes(tmp_path: Path) -> None:
    write_prompts(tmp_path)
    first = requests.load_prompt(tmp_path, "judgment", "v1").sha256
    (tmp_path / "prompts" / "judgment-v1" / "user.txt").write_text(
        "{title}{conditions}{story}{outline}{positions} "
    )
    assert requests.load_prompt(tmp_path, "judgment", "v1").sha256 != first


def test_the_body_is_five_keys_no_forbidden_one_and_is_countable(tmp_path: Path) -> None:
    body = judgment_calls(tmp_path)[0].body
    assert set(body) == {"model", "max_tokens", "system", "messages", "output_config"}
    from nightingale_coxcomb.instrument.request_body import FORBIDDEN_KEYS

    assert not set(FORBIDDEN_KEYS) & set(body)
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert backends.count_input_tokens(as_client(FakeAnthropic()), body) == 1000


def test_the_three_schemas_require_everything_and_allow_nothing_else() -> None:
    schemas = [
        requests.judgment_schema("inclusion"),
        requests.judgment_schema("exclusion"),
        requests.explanation_schema(),
    ]

    def check(node: object) -> None:
        if isinstance(node, dict):
            assert "anyOf" not in node and "null" not in str(node.get("type"))
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert node["required"] == list(node["properties"])
            for value in node.values():
                check(value)

    for schema in schemas:
        check(schema)
    item = schemas[1]["properties"]["lines"]["items"]["properties"]
    assert item["label"]["enum"] == [
        "excluded",
        "not excluded",
        "not enough information",
        "not applicable",
    ]
    assert list(schemas[2]["properties"]) == ["label", "means", "story", "ask"]


def test_an_effort_or_limit_that_is_not_allowed_is_refused() -> None:
    for effort, limit in (("low", 1), ("high", 0), ("high", True)):
        with pytest.raises(requests.RequestError):
            requests.body(
                model="m", effort=effort, max_tokens=limit, system="s", user="u", schema={}
            )


# --- the explanation request ---------------------------------------------------------------


def test_the_reason_never_reaches_an_explanation_and_the_story_has_its_own_slot(
    tmp_path: Path,
) -> None:
    a_trial = trial(NCT, roles.DEVELOPMENT)
    sentences = ("FIRST-SENTENCE here.", "CITED-ONE here.", "UNCITED-SECRET here.")
    judged = judgments.Judged(
        3,
        "model",
        None,
        label=requests.NOT_IN_THE_WAY,
        sentences=(1,),
        raw={"reason": "UNCHECKED-REASON"},
    )
    call = requests.explanation_call(
        trial=a_trial,
        line=a_trial.line(3),
        label=judged.label or "",
        cited=[sentences[i] for i in judged.sentences],
        timing=True,
        option=False,
        story=sentences,
        prompt=prompts(tmp_path)[1],
        model="claude-haiku-5-5",
        effort="high",
        max_tokens=100,
    )
    text = str(call.body)
    assert "UNCHECKED-REASON" not in text
    # This prompt shows the first sentence only, as explanation-v1 does: the rest is not slipped in.
    assert "UNCITED-SECRET" not in text
    user = call.body["messages"][0]["content"]
    assert "above=Patients must have a pretend illness:" in user
    assert "sentences=CITED-ONE here." in user and "first=FIRST-SENTENCE here." in user
    assert "timing=yes" in user and "option=no" in user and "note=(none)" in user
    assert call.request_id == f"e-{NCT}-3"


def test_an_explanation_prompt_shows_the_first_sentence_or_the_story_and_must_show_one(
    tmp_path: Path,
) -> None:
    prompts(tmp_path)
    user = tmp_path / "prompts" / "explanation-v1" / "user.txt"
    text = user.read_text()
    user.write_text(text.replace("first={first_sentence}", "story={story}"))
    a_trial = trial(NCT, roles.DEVELOPMENT)
    call = requests.explanation_call(
        trial=a_trial,
        line=a_trial.line(3),
        label=requests.NOT_SAID,
        cited=[],
        timing=False,
        option=False,
        story=("One.", "Two {line}."),
        prompt=requests.load_prompt(tmp_path, "explanation", "v1"),
        model="claude-haiku-5-5",
        effort="high",
        max_tokens=100,
    )
    assert "story=One.\nTwo {line}." in call.body["messages"][0]["content"]
    user.write_text(text.replace("first={first_sentence}", ""))
    with pytest.raises(requests.RequestError, match="missing the slots"):
        requests.load_prompt(tmp_path, "explanation", "v1")


def test_coded_lines_carry_their_note_and_no_sentences(tmp_path: Path) -> None:
    a_trial = trial(NCT, roles.DEVELOPMENT)
    call = requests.explanation_call(
        trial=a_trial,
        line=a_trial.line(9),
        label=requests.NOT_SAID,
        cited=[],
        timing=False,
        option=False,
        story=SENTENCES,
        prompt=prompts(tmp_path)[1],
        model="claude-haiku-5-5",
        effort="high",
        max_tokens=100,
    )
    user = call.body["messages"][0]["content"]
    assert "sentences=(none)" in user and "above=(nothing)" in user
    assert "do not seem to agree" in user
