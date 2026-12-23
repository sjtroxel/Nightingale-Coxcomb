"""Invented trials, stories, prompts and replies for the demo's judgment, explanation and runner tests.

Every word here is made up. No test copies a real trial's or story's text, sends a request or reads a key.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from anthropic.types.messages import MessageBatchIndividualResponse

from nightingale_coxcomb.demo import roles, run, runfiles
from nightingale_coxcomb.demo.inputs import Info, Inputs, Story
from nightingale_coxcomb.run.records import GitState
from tests.fake_backends import FakeAnthropic, succeeded
from tests.fakes import anthropic

TODAY = date(2026, 12, 23)
KEY = anthropic()
SENTENCES = ("Sam is nine.", "Sam had surgery in the spring.", "Sam takes one medicine.")
HEADER = "date,kind,provider,line,amount_usd,source,note"
LEDGER_ROWS = (
    "2026-12-20,balance,anthropic,,7.00,Console,read",
    "2026-12-20,month_spend,anthropic,,1.00,Console,read",
)
PRICES = """
source_url = "https://platform.claude.com/docs/en/about-claude/pricing"
date_read = "2026-12-23"

[models."claude-haiku-5-5"]
max_prompt_tokens = 100000
[models."claude-haiku-5-5".standard]
input = "0.10"
output = "0.50"
[models."claude-haiku-5-5".batch]
input = "0.05"
output = "0.25"

[models."claude-sonnet-5-5"]
max_prompt_tokens = 1000000
[models."claude-sonnet-5-5".standard]
input = "2"
output = "10"
[models."claude-sonnet-5-5".batch]
input = "1"
output = "5"
"""

DEV_TRIALS = runfiles.REHEARSAL_TRIALS
SHOWN_TRIALS = ("NCT90000001", "NCT90000002")


def line(
    position: int,
    kind: str,
    section: str | None,
    text: str,
    role: str | None,
    *,
    headings: tuple[str, ...] = (),
    heading_positions: tuple[int, ...] = (),
    lead_ins: tuple[int, ...] = (),
) -> roles.Line:
    return roles.Line(position, kind, section, headings, heading_positions, lead_ins, text, role)


def standard_lines() -> tuple[roles.Line, ...]:
    inc, exc = "inclusion", "exclusion"
    return (
        line(1, "section_heading", inc, "Inclusion Criteria:", None),
        line(2, "lead_in", inc, "Patients must have a pretend illness:", roles.REQUIREMENT),
        line(3, "rule", inc, "Pretend type A", roles.RULE, lead_ins=(2,)),
        line(4, "rule", inc, "Pretend type B", roles.RULE, lead_ins=(2,)),
        line(5, "rule", inc, "At least {x} days at 1,000 units {y", roles.RULE),
        line(6, "rule", inc, "Note: nothing is asked here", roles.NOTE),
        line(7, "section_heading", exc, "Exclusion Criteria:", None),
        line(8, "rule", exc, "Has a   made-up\tthing", roles.RULE),
        line(9, "rule", exc, "Must sign the pretend form", roles.AGAINST_LIST),
    )


def trial(
    nct_id: str, use: str, lines: tuple[roles.Line, ...] | None = None, story: str = "medullo"
) -> roles.Trial:
    return roles.Trial(nct_id, story, use, lines or standard_lines(), "b" * 64)


def inputs(*trials: roles.Trial) -> Inputs:
    listed = trials or tuple(
        [trial(n, roles.DEVELOPMENT) for n in DEV_TRIALS]
        + [trial(n, roles.SHOWN) for n in SHOWN_TRIALS]
    )
    return Inputs(
        roles.Roles("2026-12-21", "v3", "a" * 64, {}, {}),
        {t.nct_id: t for t in listed},
        {"medullo": Story("medullo", "v1", SENTENCES, "c" * 64)},
        {t.nct_id: Info("A pretend study", ("Pretend illness",)) for t in listed},
    )


JUDGMENT_USER = "T={title}\nC={conditions}\nS=\n{story}\nO=\n{outline}\nP=[{positions}]\n"
EXPLANATION_USER = (
    "list={list}\nabove={above}\nline={line}\nlabel={label}\nsentences={sentences}\n"
    "timing={timing}\noption={option}\nnote={note}\nfirst={first_sentence}\n"
)


def write_prompts(demo_dir: Path, version: str = "v1") -> None:
    judgment = demo_dir / "prompts" / f"judgment-{version}"
    judgment.mkdir(parents=True, exist_ok=True)
    (judgment / "system-inclusion.txt").write_text("Judge the inclusion list.\n")
    (judgment / "system-exclusion.txt").write_text("Judge the exclusion list.\n")
    (judgment / "user.txt").write_text(JUDGMENT_USER)
    explanation = demo_dir / "prompts" / f"explanation-{version}"
    explanation.mkdir(parents=True, exist_ok=True)
    (explanation / "system.txt").write_text("Explain one line.\n")
    (explanation / "user.txt").write_text(EXPLANATION_USER)


# --- replies ------------------------------------------------------------------------


def message(
    text: str, model: str, *, stop: str = "end_turn", tokens: tuple[int, int] = (1000, 500)
) -> dict[str, Any]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop,
        "stop_sequence": None,
        "stop_details": None,
        "usage": {"input_tokens": tokens[0], "output_tokens": tokens[1]},
    }


def item(
    position: int, quote: str, label: str, sentences: list[int], **changes: Any
) -> dict[str, Any]:
    base: dict[str, Any] = {
        "position": position,
        "quote": quote,
        "reason": "UNCHECKED-REASON the model's own words",
        "sentences": sentences,
        "label": label,
        "timing": False,
        "option": False,
    }
    return {**base, **changes}


def default_label(section: str) -> str:
    return "included" if section == "inclusion" else "not excluded"


def judgment_text(
    found: Inputs,
    body_positions: list[int],
    nct_id: str,
    section: str,
    label: str | None = None,
    sentences: list[int] | None = None,
) -> str:
    trial_ = found.trials[nct_id]
    listed = [
        item(
            p,
            trial_.line(p).text,
            label or default_label(section),
            [1] if sentences is None else sentences,
        )
        for p in body_positions
    ]
    return json.dumps({"lines": listed})


def explanation_text(label: str, **changes: str) -> str:
    parts = {
        "label": label,
        "means": "This rule asks about a made-up thing.",
        "story": "The story says Sam had surgery.",
        "ask": "Could you ask the care team about this?",
    }
    return json.dumps({**parts, **changes})


Answer = Callable[[str, dict[str, Any]], MessageBatchIndividualResponse]


def honest_answers(
    found: Inputs,
    overrides: Mapping[str, MessageBatchIndividualResponse] | None = None,
    tokens: tuple[int, int] = (1000, 500),
) -> Answer:
    """A reply that passes every check, built from the body that was sent. ``overrides`` by custom_id."""
    replaced = dict(overrides or {})

    def answer(custom_id: str, params: dict[str, Any]) -> MessageBatchIndividualResponse:
        if custom_id in replaced:
            return replaced[custom_id]
        model = params["model"]
        if custom_id.startswith("j-"):
            _, nct_id, short, _ = custom_id.split("-")
            section = {"inc": "inclusion", "exc": "exclusion"}[short]
            asked = re.search(r"P=\[([0-9, ]+)\]", params["messages"][0]["content"])
            assert asked is not None
            positions = [int(p) for p in asked[1].split(", ")]
            text = judgment_text(found, positions, nct_id, section)
        else:
            user = params["messages"][0]["content"]
            given = re.search(r"label=(.*)", user)
            assert given is not None
            text = explanation_text(given[1])
        return succeeded(custom_id, message(text, model, tokens=tokens))

    return answer


# --- the runner ----------------------------------------------------------------------


@dataclass
class Rig:
    demo_dir: Path
    ledger: Path
    found: Inputs
    client: FakeAnthropic
    runner: run.Runner
    said: list[str] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    typed: list[str] = field(default_factory=list)
    keys: int = 0
    answers: list[str] = field(default_factory=lambda: ["yes"])
    tokens: tuple[int, int] = (1000, 500)  # what each fake reply says was billed

    def rows(self) -> list[str]:
        return self.ledger.read_text(encoding="utf-8").splitlines()[1:]

    def charges(self) -> list[str]:
        return [r for r in self.rows() if ",charge," in r]

    def folder(self, run_id: str) -> Path:
        return self.demo_dir / "runs" / run_id

    def submit(self, run_id: str, stage: str = "judgment", **given: Any) -> None:
        if not (self.folder(run_id) / "run.json").exists():
            given.setdefault("kind", "development")
            if given["kind"] != "build":  # a build takes its prompt from build.toml
                given.setdefault("judgment_prompt", "v1")
        if stage == "explanation":
            given.setdefault("explanation_prompt", "v1")
        self.runner.submit(run_id, stage, **given)

    def end(self, run_id: str, answer: Answer | None = None) -> None:
        """The open Batch ends: each request gets ``answer`` (the honest one by default)."""
        answer = answer or honest_answers(self.found, tokens=self.tokens)
        created = self.client.batches.created[-1]
        self.client.batches.status = "ended"
        self.client.batches.result_items = [answer(r["custom_id"], r["params"]) for r in created]

    def collect(self, run_id: str, answer: Answer | None = None) -> None:
        self.end(run_id, answer)
        self.runner.collect(run_id)

    def round(self, run_id: str, stage: str = "judgment", **given: Any) -> None:
        self.submit(run_id, stage, **given)
        self.collect(run_id)


def a_rig(
    tmp_path: Path,
    *,
    found: Inputs | None = None,
    rows: tuple[str, ...] = LEDGER_ROWS,
    changed: list[str] | None = None,
) -> Rig:
    found = found or inputs()
    demo_dir = tmp_path / "demo"
    write_prompts(demo_dir)
    ledger = tmp_path / "ledger.csv"
    ledger.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    prices = tmp_path / "prices.toml"
    prices.write_text(PRICES, encoding="utf-8")
    client = FakeAnthropic()
    rig = Rig(demo_dir, ledger, found, client, run.Runner())

    def getpass(prompt: str) -> str:
        rig.keys += 1
        return KEY

    def ask(prompt: str) -> str:
        rig.asked.append(prompt)
        return rig.answers[0] if len(rig.answers) == 1 else rig.answers.pop(0)

    rig.runner = run.Runner(
        environ={},
        getpass=getpass,
        ask=ask,
        say=rig.said.append,
        today=lambda: TODAY,
        utc=lambda: "2026-12-23T10:00:00Z",
        sleep=lambda _seconds: None,
        make_client=lambda _key: client,  # type: ignore[arg-type,return-value]
        demo_dir=demo_dir,
        root=tmp_path,
        ledger_path=ledger,
        prices_path=prices,
        git=lambda: GitState("d" * 40, True),
        changed=lambda _root: list(changed or []),
        inputs=lambda _demo, _splitter: rig.found,
    )
    return rig
