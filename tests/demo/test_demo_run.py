"""The demo's runner against fakes: what it refuses, what it sends once, and what it charges once.

No test sends a request or reads a key. Trials, stories and prompts are invented (``run_fixtures``).
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import cli, requests, roles, run, runfiles
from nightingale_coxcomb.run import backends, spend, store
from nightingale_coxcomb.run import prices as pricing
from tests.demo.builders import ROOT
from tests.demo.run_fixtures import (
    DEV_TRIALS,
    KEY,
    LEDGER_ROWS,
    SHOWN_TRIALS,
    Rig,
    a_rig,
    honest_answers,
    inputs,
    line,
    message,
    trial,
)
from tests.fake_backends import errored, expired, status_error, succeeded

RUN = "dev-1"
FIRST = f"j-{DEV_TRIALS[0]}-inc-1"


def all_files(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


# --- the order of a submit ----------------------------------------------------------------


def test_a_dry_run_asks_no_key_writes_nothing_and_shows_one_body(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN, dry_run=True)
    assert rig.keys == 0 and rig.asked == [] and rig.client.batches.created == []
    assert not rig.folder(RUN).exists()
    said = "\n".join(rig.said)
    assert "4 request(s) of 4" in said and '"output_config"' in said and FIRST in said


def test_a_wrong_yes_sends_nothing_and_writes_nothing(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    for typed in ("Yes", "y", ""):
        rig.answers = [typed]
        with pytest.raises(spend.Declined):
            rig.submit(RUN)
    assert rig.client.batches.created == [] and not rig.folder(RUN).exists()


def test_no_key_typed_sends_nothing(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.runner.getpass = lambda _prompt: "  "
    with pytest.raises(spend.SpendRefused, match="no key"):
        rig.submit(RUN)
    assert not rig.folder(RUN).exists()


def test_a_key_in_the_environment_is_refused_first(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.runner.environ = {"ANTHROPIC_API_KEY": ""}
    with pytest.raises(spend.SpendRefused, match="environment"):
        rig.submit(RUN)
    with pytest.raises(spend.SpendRefused, match="environment"):
        rig.runner.collect(RUN)
    assert rig.keys == 0


def test_the_key_is_in_no_file_output_or_error(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN)
    rig.round(RUN, "explanation")
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert KEY.encode() not in path.read_bytes(), path
    assert not any(KEY in text for text in rig.said + rig.asked)
    rig.client.batches.create = _raiser(status_error(401))  # type: ignore[method-assign]
    with pytest.raises(run.RunError) as caught:
        rig.submit("dev-2")
    assert KEY not in str(caught.value)


def _raiser(error: BaseException) -> Callable[..., Any]:
    def raise_it(**_kwargs: Any) -> Any:
        raise error

    return raise_it


def test_a_submit_writes_the_bodies_before_the_batch_and_sends_them_in_their_own_order(
    tmp_path: Path,
) -> None:
    rig = a_rig(tmp_path)
    create = rig.client.batches.create

    def check(*, requests: list[dict[str, Any]]) -> Any:
        assert (rig.folder(RUN) / "judgment-1.requests.json").is_file()
        assert not (rig.folder(RUN) / "judgment-1.batch.json").exists()
        return create(requests=requests)

    rig.client.batches.create = check  # type: ignore[method-assign]
    rig.submit(RUN)
    [sent] = rig.client.batches.created
    item = sent[0]["params"]["output_config"]["format"]["schema"]["properties"]["lines"]["items"]
    assert list(item["properties"]) == [
        "position",
        "quote",
        "reason",
        "sentences",
        "label",
        "timing",
        "option",
    ]
    assert sorted(sent[0]["params"]) == [
        "max_tokens",
        "messages",
        "model",
        "output_config",
        "system",
    ]
    assert sent[0]["params"]["model"] == "claude-haiku-5-5"
    assert all_files(rig.folder(RUN)) == [
        "judgment-1.batch.json",
        "judgment-1.requests.json",
        "run.json",
    ]


def test_an_open_batch_refuses_a_second_send(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    with pytest.raises(run.RunError, match="not been collected"):
        rig.submit(RUN)
    assert len(rig.client.batches.created) == 1


def test_a_development_run_refuses_a_shown_trial_and_no_flag_names_a_model(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    with pytest.raises(run.RunError, match="development trials only"):
        rig.submit(RUN, trials=[SHOWN_TRIALS[0]])
    with pytest.raises(run.RunError, match="development trials only"):
        rig.submit(RUN, trials=[DEV_TRIALS[0], SHOWN_TRIALS[0]])
    assert not rig.folder(RUN).exists()
    assert "--model" not in cli._parser().format_help()
    with pytest.raises(SystemExit):
        cli._parser().parse_args(
            ["run-submit", "--run", "a", "--stage", "judgment", "--model", "x"]
        )


def test_a_rehearsal_takes_its_two_trials_and_needs_committed_files(tmp_path: Path) -> None:
    rig = a_rig(tmp_path / "a", changed=["demo/prompts/judgment-v1/user.txt"])
    with pytest.raises(run.RunError, match="committed"):
        rig.submit("reh", kind="rehearsal")
    assert rig.keys == 0 and not rig.folder("reh").exists()
    other = a_rig(tmp_path / "b")
    with pytest.raises(run.RunError, match="exactly"):
        other.submit("reh", kind="rehearsal", trials=[DEV_TRIALS[0]])
    other.submit("reh", kind="rehearsal")
    assert other.client.batches.created[0][0]["params"]["model"] == "claude-sonnet-5-5"


def test_a_development_run_does_not_ask_git_about_committed_files(tmp_path: Path) -> None:
    rig = a_rig(tmp_path, changed=["src/x.py"])
    rig.submit(RUN)
    assert len(rig.client.batches.created) == 1


def test_a_build_refuses_with_no_rehearsal_and_no_build_toml(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    with pytest.raises(Exception, match=r"build\.toml"):
        rig.submit("build-1", kind="build")
    _build_toml(rig, "build-1", "reh")
    with pytest.raises(run.RunError, match=r"there is no run\.json"):
        rig.submit("build-1", kind="build")
    assert rig.keys == 0 and rig.client.batches.created == []


def _build_toml(rig: Rig, run_id: str, rehearsal: str, max_tokens: int = 500) -> None:
    prompt = requests.load_prompt(rig.demo_dir, "judgment", "v1")
    explanation = requests.load_prompt(rig.demo_dir, "explanation", "v1")
    found = rig.found
    stories = "".join(f'{n} = "{story.sha256}"\n' for n, story in found.stories.items())
    splits = "".join(
        f'{n} = "{t.split_sha256}"\n' for n, t in found.trials.items() if t.use == roles.SHOWN
    )
    (rig.demo_dir / "build.toml").write_text(
        f"""schema_version = 1
run_id = "{run_id}"
rehearsal_run_id = "{rehearsal}"
effort = "high"
[max_tokens]
judgment = {max_tokens}
explanation = {max_tokens}
[prompts.judgment]
version = "v1"
sha256 = "{prompt.sha256}"
[prompts.explanation]
version = "v1"
sha256 = "{explanation.sha256}"
[hashes]
roles = "{found.roles.sha256}"
[hashes.stories]
{stories}[hashes.splits]
{splits}""",
        encoding="utf-8",
    )


def test_a_whole_build_after_a_rehearsal_runs_on_line_6_with_a_projection(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    rig.said.clear()
    rig.submit("build-1", kind="build")
    said = "\n".join(rig.said)
    assert "Line 6's check is the projection" in said and "Projection" in said
    assert "differs from the rehearsal" not in said
    rig.collect("build-1")
    rig.said.clear()
    rig.submit("build-1", "explanation")
    assert "per request" in "\n".join(rig.said)
    rig.collect("build-1")
    assert [r.split(",")[3] for r in rig.charges()] == ["6", "6", "6", "6"]
    found = runfiles.evaluate(rig.demo_dir, "build-1", rig.found)
    assert found.complete


def test_the_projection_as_computed_by_hand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every rehearsal reply bills 1,000 tokens in at $1 and 500 out at $5 a million: $0.0035 a request.

    Judgments: 4 requests over 10 judged lines is $0.0014 a line; the build has 10 lines: x 1.5 = $0.021.
    Explanations are per request: the build has 12 (6 lines a trial that are judged or coded, 2 trials).
    """
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    seen: list[tuple[int, Decimal | None]] = []
    real = spend.authorize

    def record(**kwargs: Any) -> Any:
        seen.append((len(kwargs["counted"]), kwargs["projected"]))
        return real(**kwargs)

    monkeypatch.setattr(spend, "authorize", record)
    rig.said.clear()
    rig.round("build-1", kind="build")
    # Said before the judgments' yes: $0.021 now, and 12 explanations at $0.0035 x 1.5 = $0.063 after.
    assert "at most 12, project to $0.06 more on the same line: $0.08 for both" in "\n".join(
        rig.said
    )
    rig.round("build-1", "explanation")
    judged_lines = sum(
        len(rig.found.trials[n].judged(s)) for n in SHOWN_TRIALS for s in ("inclusion", "exclusion")
    )
    assert judged_lines == 10
    assert seen[0] == (4, Decimal("0.021"))
    count, projected = seen[1]
    assert count == 12 and projected == Decimal("0.0035") * 12 * Decimal("1.5")


def test_only_a_builds_explanations_ask_for_caching_and_the_text_is_the_same(
    tmp_path: Path,
) -> None:
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    rig.round("build-1", kind="build")
    rig.said.clear()
    rig.submit("build-1", "explanation")
    sent = [[r["params"]["system"] for r in batch] for batch in rig.client.batches.created]
    assert len(sent) == 4 and all(isinstance(system, str) for b in sent[:3] for system in b)
    (text,) = set(sent[1])  # one text for every explanation of the rehearsal
    assert len(sent[3]) == 12
    for system in sent[3]:
        assert system == [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]
    assert "as if nothing were ever read back" in "\n".join(rig.said)


def test_the_worst_case_prices_a_cached_request_as_all_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    seen: list[set[int]] = []
    real = spend.authorize

    def record(**kwargs: Any) -> Any:
        seen.append({c.input_tokens for c in kwargs["counted"]})
        return real(**kwargs)

    monkeypatch.setattr(spend, "authorize", record)
    rig.round("build-1", kind="build")
    rig.submit("build-1", "explanation")
    assert seen == [{1000}, {1250}]


def test_a_build_names_a_changed_prompt_before_the_yes(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    (rig.demo_dir / "prompts" / "judgment-v2").mkdir()
    for path in (rig.demo_dir / "prompts" / "judgment-v1").iterdir():
        (rig.demo_dir / "prompts" / "judgment-v2" / path.name).write_text(path.read_text() + " ")
    _build_toml(rig, "build-1", "reh")
    text = (rig.demo_dir / "build.toml").read_text()
    new = requests.load_prompt(rig.demo_dir, "judgment", "v2").sha256
    old = requests.load_prompt(rig.demo_dir, "judgment", "v1").sha256
    (rig.demo_dir / "build.toml").write_text(
        text.replace(old, new).replace('version = "v1"', 'version = "v2"', 1)
    )
    rig.said.clear()
    rig.submit("build-1", kind="build", dry_run=True)
    assert "judgment prompt differs from the rehearsal's" in "\n".join(rig.said)


def test_line_5_refuses_at_its_cap(tmp_path: Path) -> None:
    rig = a_rig(tmp_path, rows=(*LEDGER_ROWS, "2026-12-20,charge,anthropic,5,0.50,x,y"))
    with pytest.raises(spend.SpendRefused, match="line 5's room"):
        rig.submit(RUN)
    assert rig.client.batches.created == [] and not rig.folder(RUN).exists()


def test_spend_lines_5_and_6_take_the_right_figure(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=rig.runner.today())
    one = [spend.Counted("r", 1000, 8000)]

    def authorize(line: str, projected: Any = None) -> spend.Figures:
        return spend.authorize(
            counted=one,
            model="claude-sonnet-5-5",
            mode="batch",
            prices=prices,
            ledger_path=rig.ledger,
            today=rig.runner.today(),
            ask=lambda _p: "yes",
            say=lambda _s: None,
            label="x",
            line=line,
            projected=projected,
        )

    assert authorize("5").projected is None
    assert authorize("6").projected is None
    assert authorize("6", Decimal("1.00")).projected == Decimal("1.00")
    with pytest.raises(spend.SpendRefused, match="no projection"):
        authorize("5", Decimal("1"))
    with pytest.raises(spend.SpendRefused, match="line 6's room"):
        authorize("6", Decimal("8.51"))
    with pytest.raises(spend.SpendRefused, match="lines 5, 6, 8, 9 for the demo"):
        authorize("7")
    # Line 8, the finder's, takes either check too, and its cap is its own.
    assert authorize("8").projected is None
    cap = ledger.CAPS["8"]
    assert authorize("8", cap).projected == cap
    with pytest.raises(spend.SpendRefused, match="line 8's room"):
        authorize("8", cap + Decimal("0.01"))
    # Line 9, a family's own situation, takes only the worst case.
    assert authorize("9").projected is None
    with pytest.raises(spend.SpendRefused, match="no projection"):
        authorize("9", Decimal("1"))


# --- collect, the charge, and what is sent again -------------------------------------------


def test_a_collect_saves_charges_and_writes_collected_in_that_order(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.collect(RUN)
    files = all_files(rig.folder(RUN))
    assert "judgment-1.replies.jsonl" in files and "judgment-1.collected.json" in files
    [charge] = rig.charges()
    assert ",5," in charge and "msgbatch_1" in charge and "run dev-1" in charge
    collected = json.loads((rig.folder(RUN) / "judgment-1.collected.json").read_bytes())
    assert collected["requests"][FIRST] == {
        "outcome": "succeeded",
        "error_type": None,
        "input_tokens": 1000,
        "output_tokens": 500,
    }


def test_results_in_another_order_are_matched_by_id(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.end(RUN)
    rig.client.batches.result_items.reverse()
    rig.runner.collect(RUN)
    text = (rig.folder(RUN) / "judgment-1.replies.jsonl").read_text()
    ids = [json.loads(r)["custom_id"] for r in text.splitlines()]
    assert ids == sorted(ids)
    found = runfiles.evaluate(rig.demo_dir, RUN, rig.found)
    assert all(r.passed for results in found.results.values() for r in results.values())


@pytest.mark.parametrize("fault", ["unknown", "absent", "twice"])
def test_results_that_are_not_what_was_sent_write_nothing(tmp_path: Path, fault: str) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.end(RUN)
    items = rig.client.batches.result_items
    if fault == "unknown":
        items[0] = succeeded("j-NCT00000000-inc-1", message("{}", "claude-haiku-5-5"))
    elif fault == "absent":
        items.pop()
    else:
        items.append(items[0])
    with pytest.raises(run.RunError, match="Nothing written"):
        rig.runner.collect(RUN)
    assert "judgment-1.replies.jsonl" not in all_files(rig.folder(RUN)) and rig.charges() == []


def test_a_batch_still_running_writes_nothing(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.runner.collect(RUN)
    assert "in_progress" in "\n".join(rig.said)
    assert "judgment-1.replies.jsonl" not in all_files(rig.folder(RUN))


def test_an_expired_request_is_sent_again_four_tries_and_no_more(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    for attempt in range(1, 5):
        rig.submit(RUN)
        rig.collect(RUN, honest_answers(rig.found, {FIRST: expired(FIRST)}))
        sent = [r["custom_id"] for r in rig.client.batches.created[-1]]
        assert (FIRST in sent) and (len(sent) == (4 if attempt == 1 else 1))
    rig.submit(RUN)  # nothing left: the fourth try is its "no reply"
    assert len(rig.client.batches.created) == 4
    assert "nothing to send" in "\n".join(rig.said)
    found = runfiles.evaluate(rig.demo_dir, RUN, rig.found)
    assert found.judgments_final
    first = found.results[DEV_TRIALS[0]]
    assert all(not first[p].passed and "no reply" in str(first[p].failure) for p in (2, 3, 4, 5))


@pytest.mark.parametrize("kind", ["invalid_request_error", "authentication_error"])
def test_our_own_fault_stops_the_run(tmp_path: Path, kind: str) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    with pytest.raises(run.RunError, match="our request"):
        rig.collect(RUN, honest_answers(rig.found, {FIRST: errored(FIRST, kind)}))
    assert len(rig.charges()) == 1  # what was billed is charged before the refusal
    with pytest.raises(run.RunError, match="sends nothing more"):
        rig.submit(RUN)
    assert len(rig.client.batches.created) == 1


def test_a_reply_that_came_back_is_final_whatever_is_wrong_with_it(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    bad = succeeded(FIRST, message("not json", "claude-haiku-5-5", stop="max_tokens"))
    rig.submit(RUN)
    rig.collect(RUN, honest_answers(rig.found, {FIRST: bad}))
    rig.submit(RUN)
    assert len(rig.client.batches.created) == 1
    found = runfiles.evaluate(rig.demo_dir, RUN, rig.found)
    assert not found.results[DEV_TRIALS[0]][3].passed
    assert found.results[DEV_TRIALS[0]][8].passed  # the other call stands


def test_unreadable_usage_charges_the_rest_and_says_so(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    broken = message("{}", "claude-haiku-5-5")
    broken["usage"] = {"input_tokens": -1, "output_tokens": 5}
    answers = honest_answers(rig.found, {FIRST: succeeded(FIRST, broken)})
    with pytest.raises(spend.UnreadableUsage, match=FIRST):
        rig.collect(RUN, answers)
    assert len(rig.charges()) == 1
    assert "judgment-1.collected.json" in all_files(rig.folder(RUN))


def test_a_ledger_that_cannot_be_written_keeps_the_replies_and_retries(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.end(RUN)
    rig.ledger.write_text(rig.ledger.read_text() + "not,a,row\n")
    with pytest.raises(spend.ChargeNotRecorded, match="run-collect --run dev-1"):
        rig.runner.collect(RUN)
    assert "judgment-1.replies.jsonl" in all_files(rig.folder(RUN))
    assert "judgment-1.collected.json" not in all_files(rig.folder(RUN))
    rig.ledger.write_text(rig.ledger.read_text().replace("not,a,row\n", ""))
    keys = rig.keys
    rig.runner.collect(RUN)
    assert rig.keys == keys and len(rig.charges()) == 1  # read from disk, no key


# --- every interruption ------------------------------------------------------------------


class Killed(BaseException):
    """The process died just after a write."""


def _kill_after(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """``write_once`` writes, then dies, for the one file whose name ends ``name``."""
    real = store.write_once

    def write(path: Path, data: bytes) -> None:
        real(path, data)
        if path.name.endswith(name):
            raise Killed(name)

    monkeypatch.setattr(store, "write_once", write)


@pytest.mark.parametrize("name", ["run.json", "judgment-1.requests.json", "judgment-1.batch.json"])
def test_a_kill_during_a_judgment_submit_sends_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    rig = a_rig(tmp_path)
    _kill_after(monkeypatch, name)
    with pytest.raises((Killed, run.RunError)):
        rig.submit(RUN)
    monkeypatch.undo()
    if name == "judgment-1.batch.json":
        with pytest.raises(run.RunError, match="not been collected"):
            rig.submit(RUN)
    else:
        assert rig.client.batches.created == []
        rig.submit(RUN)
    assert len(rig.client.batches.created) == 1
    rig.collect(RUN)
    assert len(rig.charges()) == 1


@pytest.mark.parametrize("name", ["explanations.json", "explanation-1.requests.json"])
def test_a_kill_during_an_explanation_submit_sends_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN)
    _kill_after(monkeypatch, name)
    with pytest.raises(Killed):
        rig.submit(RUN, "explanation")
    monkeypatch.undo()
    rig.submit(RUN, "explanation")
    assert len(rig.client.batches.created) == 2
    rig.collect(RUN)
    assert len(rig.charges()) == 2


def test_a_requests_file_left_by_a_failed_send_must_be_what_is_sent(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    create = rig.client.batches.create
    rig.client.batches.create = _raiser(status_error(529))  # type: ignore[method-assign]
    with pytest.raises(run.RunError, match=r"could not be created.*Console's Batches page"):
        rig.submit(RUN, limit=2)
    assert "did not finish" not in "\n".join(rig.said)
    rig.client.batches.create = create  # type: ignore[method-assign]
    with pytest.raises(run.RunError, match="same --limit"):
        rig.submit(RUN)
    rig.submit(RUN, limit=2)
    # The API may have taken the first one, so the retry says to look before the yes.
    assert "do not type yes, or it is paid for twice" in "\n".join(rig.said)
    assert len(rig.client.batches.created) == 1


@pytest.mark.parametrize("name", ["judgment-1.replies.jsonl", "judgment-1.collected.json"])
def test_a_kill_during_a_collect_charges_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.end(RUN)
    _kill_after(monkeypatch, name)
    with pytest.raises(Killed):
        rig.runner.collect(RUN)
    monkeypatch.undo()
    rig.runner.collect(RUN)
    assert len(rig.charges()) == 1
    assert "judgment-1.collected.json" in all_files(rig.folder(RUN))


def test_a_kill_after_the_ledger_row_does_not_charge_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN)
    rig.end(RUN)
    real = spend.record_amount

    def record(**kwargs: Any) -> Any:
        real(**kwargs)
        raise Killed("after the ledger")

    monkeypatch.setattr(spend, "record_amount", record)
    with pytest.raises(Killed):
        rig.runner.collect(RUN)
    monkeypatch.undo()
    rig.runner.collect(RUN)
    assert len(rig.charges()) == 1


# --- limits, counts and pins -------------------------------------------------------------


def test_limit_sends_the_first_requests_and_the_rest_follow(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit(RUN, limit=2)
    rig.collect(RUN)
    rig.submit(RUN)
    assert [len(b) for b in rig.client.batches.created] == [2, 2]
    with pytest.raises(run.RunError, match="--limit"):
        rig.submit(RUN, limit=0)


def test_a_failed_count_is_tried_again_after_5_10_20_40_60(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    slept: list[float] = []
    rig.runner.sleep = slept.append
    rig.client.count_error = status_error(529)
    with pytest.raises(backends.CountFailed):
        rig.submit(RUN)
    assert slept == [5, 10, 20, 40, 60] and rig.asked == []
    assert not rig.folder(RUN).exists()


def test_progress_is_said_every_fifty_counts(tmp_path: Path) -> None:
    rules = [line(n, "rule", "inclusion", f"Rule {n}", roles.RULE) for n in range(2, 1277)]
    lines = (line(1, "section_heading", "inclusion", "Inclusion Criteria:", None), *rules)
    rig = a_rig(tmp_path, found=inputs(trial(DEV_TRIALS[0], roles.DEVELOPMENT, lines)))
    rig.submit(RUN, trials=[DEV_TRIALS[0]], judgment_max_tokens=10)
    assert "  counted 50 of 51" in rig.said


def test_a_pinned_flag_may_be_left_out_and_not_changed(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN, limit=2)
    rig.runner.submit(RUN, "judgment", dry_run=True)
    for given in ({"effort": "medium"}, {"kind": "rehearsal"}, {"judgment_max_tokens": 99}):
        with pytest.raises(run.RunError, match="pins"):
            rig.runner.submit(RUN, "judgment", dry_run=True, **given)


def test_a_changed_input_or_prompt_is_refused(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN, limit=2)
    (rig.demo_dir / "prompts" / "judgment-v1" / "system-inclusion.txt").write_text("Changed.\n")
    with pytest.raises(run.RunError, match="has changed"):
        rig.submit(RUN)


def test_explanations_wait_for_every_judgment(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    with pytest.raises(run.RunError, match="judgment stage first"):
        rig.submit(RUN, "explanation")
    rig.round(RUN, limit=2)
    with pytest.raises(run.RunError, match="no final outcome"):
        rig.submit(RUN, "explanation")


def test_the_explanation_prompt_is_pinned_at_the_first_send(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN)
    rig.round(RUN, "explanation", limit=2)
    pin = json.loads((rig.folder(RUN) / "explanations.json").read_bytes())
    assert pin["prompt"]["version"] == "v1"
    with pytest.raises(run.RunError, match="pins the explanation prompt"):
        rig.runner.submit(RUN, "explanation", explanation_prompt="v2")
    rig.runner.submit(RUN, "explanation")
    assert len(rig.client.batches.created) == 3


def test_every_file_of_a_run_is_checked(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round(RUN)
    runfiles.check_folder(rig.folder(RUN))
    (rig.folder(RUN) / "stray.txt").write_text("x")
    with pytest.raises(run.RunError, match="not a file of a run"):
        runfiles.check_folder(rig.folder(RUN))
    (rig.folder(RUN) / "stray.txt").unlink()
    path = rig.folder(RUN) / "judgment-1.requests.json"
    path.chmod(0o644)
    path.write_text(path.read_text().replace("Judge the inclusion list.", "Judge."))
    with pytest.raises(run.RunError, match="SHA-256"):
        runfiles.check_folder(rig.folder(RUN))


# --- what the runner may reach -----------------------------------------------------------

NEW_MODULES = (
    "roles",
    "requests",
    "judgments",
    "explanations",
    "reading",
    "records",
    "reads",
    "figures",
    "report",
    "runfiles",
    "run",
    "inputs",
    "build",
)


def test_the_new_modules_import_no_test_set_and_name_no_benchmark_path() -> None:
    folder = ROOT / "src" / "nightingale_coxcomb" / "demo"
    for name in NEW_MODULES:
        tree = ast.parse((folder / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.ImportFrom):
                names = [f"{node.module}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            assert not any("testset" in n or "arm5" in n for n in names), name
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert "benchmark/" not in node.value, name
        if name != "run":
            assert "make_client" not in (folder / f"{name}.py").read_text(encoding="utf-8"), name
    runner = run.Runner()
    assert runner.prices_path == Path("benchmark/prices.toml")
    assert runner.demo_dir == Path("demo")


def test_the_only_test_set_module_the_runner_reaches_is_the_trial_file_reader() -> None:
    """Part A's known answer reads NIH's trial file through ``testset.trial_info``: trials, no patient."""
    code = (
        "import sys; import nightingale_coxcomb.demo.run; "
        "print([m for m in sys.modules if '.testset' in m or '.arm5' in m])"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    reached = set(ast.literal_eval(done.stdout.strip()))
    assert reached <= {"nightingale_coxcomb.testset", "nightingale_coxcomb.testset.trial_info"}
