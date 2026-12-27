"""The outside review (Phase 2.5 IMPLEMENTATION doc §8), against a fake transport. **No test opens a socket**:
``urllib.request.urlopen`` is replaced for the whole module with one that fails the test.

The fake key below is obviously not one, and a test checks it never reaches a file or the screen.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger, review

KEY = "not-a-real-key-review-tests-only"
MODEL = "vendor/reviewer"
TODAY = date(2026, 12, 14)
HEADER = "date,kind,provider,line,amount_usd,source,note"
# $4 and $20 a million, as the reviewer is priced in §8.1.
PRICING = {"prompt": "0.000004", "completion": "0.00002"}


@pytest.fixture(autouse=True)
def no_socket(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    reached: list[object] = []

    def urlopen(*args: object, **_kwargs: object) -> object:
        reached.append(args)
        raise AssertionError("a review test reached urllib.request.urlopen")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    yield
    assert reached == []


def reply(
    content: str | None = "An answer.",
    *,
    finish: str = "stop",
    reasoning: Any = 100,
    cost: Any = 0.0812,
    status: int = 200,
    usage: bool = True,
    completion: int = 500,
    continuation: str | None = None,
) -> review.Response:
    message: dict[str, Any] = {"content": content}
    if continuation is not None:
        message["reasoning_details"] = [
            {"type": "reasoning.encrypted", "id": review.CONTINUATION_ID, "data": continuation}
        ]
    document: dict[str, Any] = {"choices": [{"message": message, "finish_reason": finish}]}
    if usage:
        details = {} if reasoning is None else {"reasoning_tokens": reasoning}
        document["usage"] = {
            "prompt_tokens": 1000,
            "completion_tokens": completion,
            "completion_tokens_details": details,
        }
        if cost is not None:
            document["usage"]["cost"] = cost
    return review.Response(status, json.dumps(document).encode())


@dataclass
class Fake:
    """The model list on GET; the scripted replies on POST."""

    replies: list[Any] = field(default_factory=lambda: [reply(cost=0.0012), reply()])
    pricing: dict[str, Any] = field(default_factory=lambda: dict(PRICING))
    listed: str = MODEL
    # What the live list says the model's reasoning takes (added 2026-12-13): a budget, by default.
    reasoning: dict[str, Any] | None = field(
        default_factory=lambda: {"supports_max_tokens": True, "supported_efforts": ["high", "low"]}
    )
    posts: list[tuple[str, dict[str, str], dict[str, Any]]] = field(default_factory=list)
    gets: list[str] = field(default_factory=list)

    def __call__(
        self, method: str, url: str, headers: Mapping[str, str], body: bytes | None, timeout: float
    ) -> review.Response:
        if method == "GET":
            self.gets.append(url)
            assert not headers and body is None  # the public list: no key
            entry: dict[str, Any] = {"id": self.listed, "pricing": self.pricing}
            if self.reasoning is not None:
                entry["reasoning"] = self.reasoning
            return review.Response(200, json.dumps({"data": [entry]}).encode())
        assert body is not None
        self.posts.append((url, dict(headers), json.loads(body)))
        step = self.replies.pop(0)
        if isinstance(step, BaseException):
            raise step
        assert isinstance(step, review.Response)
        return step


@dataclass
class Rig:
    tools: review.Tools
    fake: Fake
    request: review.Request
    events: list[str]
    said: list[str]

    def run(self) -> int:
        return review.review(self.tools, self.request)

    def charges(self) -> list[ledger.Row]:
        return [r for r in ledger.read_rows(self.tools.ledger_path) if r.kind == "charge"]

    @property
    def out(self) -> Path:
        return self.request.out_dir


def make_rig(
    tmp_path: Path,
    fake: Fake | None = None,
    *,
    typed: str = "yes",
    environ: dict[str, str] | None = None,
    rows: tuple[str, ...] = (),
    key: str = KEY,
    **changes: Any,
) -> Rig:
    fake = fake or Fake()
    events: list[str] = []
    said: list[str] = []
    ledger_path = tmp_path / "ledger.csv"
    ledger_path.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    brief = tmp_path / "brief.md"
    brief.write_text("Review this.\n", encoding="utf-8")
    first = tmp_path / "spec.md"
    first.write_text("the spec text\n", encoding="utf-8")
    second = tmp_path / "settings.toml"
    second.write_text("effort = 'high'\n", encoding="utf-8")

    def ask(prompt: str) -> str:
        events.append("ask")
        return typed

    def getpass(prompt: str) -> str:
        events.append("getpass")
        return key

    tools = review.Tools(
        transport=fake,
        getpass=getpass,
        ask=ask,
        say=said.append,
        environ=environ or {},
        today=lambda: TODAY,
        utc=lambda: "2026-12-14T15:00:00Z",
        ledger_path=ledger_path,
    )
    request = review.Request(
        brief=brief,
        inputs=(first, second),
        model=MODEL,
        reasoning_tokens=3000,
        answer_tokens=3500,
        cap=Decimal("0.25"),
        line="7",
        out_dir=tmp_path / "out",
    )
    return Rig(tools, fake, replace(request, **changes), events, said)


def nothing_sent(rig: Rig) -> None:
    assert rig.fake.posts == [] and "getpass" not in rig.events
    assert not rig.out.exists() and rig.charges() == []


# --- the run that works ----------------------------------------------------------------------------


def test_the_test_call_then_the_review_with_both_charged_and_the_answer_written(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    assert rig.run() == review.EXIT_OK
    assert rig.events == ["ask", "getpass"]
    (_, headers, test), (url, _, main_call) = rig.fake.posts
    assert url == review.CHAT_URL and headers["Authorization"] == f"Bearer {KEY}"
    assert test["max_tokens"] == 1280
    assert test["reasoning"] == {"max_tokens": 1024, "exclude": True}
    assert main_call["max_tokens"] == 6500
    assert main_call["reasoning"] == {"max_tokens": 3000, "exclude": True}
    assert "usage" not in main_call
    system, user = main_call["messages"]
    assert system == {"role": "system", "content": "Review this.\n"}
    for path in rig.request.inputs:
        assert f"===== FILE: {path.as_posix()} =====\n{path.read_text()}" in user["content"]
    assert (rig.out / "review.md").read_text(encoding="utf-8") == "An answer.\n"
    assert [(str(r.amount), r.line, r.provider) for r in rig.charges()] == [
        ("0.01", "7", "openrouter"),
        ("0.09", "7", "openrouter"),  # 0.0812 rounded up
    ]
    for brief_or_input in (rig.request.brief, *rig.request.inputs):
        sha = hashlib.sha256(brief_or_input.read_bytes()).hexdigest()
        assert any(sha in line for line in rig.said)
    assert any("worst case" in line for line in rig.said)


def test_the_raw_replies_are_the_bytes_received_and_the_key_is_in_no_file(tmp_path: Path) -> None:
    fake = Fake()
    bodies = [step.body for step in fake.replies]
    rig = make_rig(tmp_path, fake)
    rig.run()
    assert (rig.out / "test-call.raw.json").read_bytes() == bodies[0]
    assert (rig.out / "review.raw.json").read_bytes() == bodies[1]
    meta = json.loads((rig.out / "review.meta.json").read_text(encoding="utf-8"))
    assert (meta["utc"], meta["model"], meta["status"]) == ("2026-12-14T15:00:00Z", MODEL, 200)
    assert meta["request"] == rig.fake.posts[1][2]
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert KEY not in path.read_text(encoding="utf-8"), path
    assert all(KEY not in line for line in rig.said)


def test_the_charge_falls_back_to_tokens_when_no_cost_is_reported(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake([reply(cost=None), reply(cost=None)]))
    rig.run()
    # 1,000 in at $4/M and 500 out at $20/M = $0.014, rounded up to the cent.
    assert [str(r.amount) for r in rig.charges()] == ["0.02", "0.02"]
    assert all("no cost reported" in r.note for r in rig.charges())


# --- refusals before anything is sent ----------------------------------------------------------------


def test_the_key_in_the_environment_is_refused_before_anything_is_read(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, environ={"OPENROUTER_API_KEY": ""})
    with pytest.raises(review.ReviewRefused, match="set in the environment"):
        rig.run()
    assert rig.fake.gets == []
    nothing_sent(rig)


@pytest.mark.parametrize("name", ["test-call.raw.json", "review.raw.json", "review.md"])
def test_a_folder_that_already_holds_a_reply_is_refused_and_left_alone(
    tmp_path: Path, name: str
) -> None:
    rig = make_rig(tmp_path)
    rig.out.mkdir()
    (rig.out / name).write_text("earlier", encoding="utf-8")
    with pytest.raises(review.ReviewRefused, match="already exists"):
        rig.run()
    assert (rig.out / name).read_text(encoding="utf-8") == "earlier" and rig.fake.posts == []


@pytest.mark.parametrize(
    "pricing",
    [
        {},
        {"prompt": "0.000004"},
        {"prompt": "free", "completion": "0.00002"},
        {"prompt": "0.000004", "completion": "-1"},
        {"prompt": "NaN", "completion": "0.00002"},
        {**PRICING, "internal_reasoning": "?"},
    ],
    ids=["none", "no-completion", "words", "negative", "nan", "bad-reasoning"],
)
def test_a_price_that_is_missing_or_not_a_number_is_refused(
    tmp_path: Path, pricing: dict[str, str]
) -> None:
    rig = make_rig(tmp_path, Fake(pricing=pricing))
    with pytest.raises(review.ReviewRefused, match="price"):
        rig.run()
    nothing_sent(rig)


def test_a_model_that_is_not_listed_is_refused(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake(listed="other/model"))
    with pytest.raises(review.ReviewRefused, match="has no model"):
        rig.run()
    nothing_sent(rig)


def test_the_worst_case_over_the_cap_is_refused_and_says_to_trim_the_inputs(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, cap=Decimal("0.15"))  # output alone is $0.1556
    with pytest.raises(review.ReviewRefused, match=r"over --cap \$0.15. Trim the inputs"):
        rig.run()
    nothing_sent(rig)


def test_the_estimate_is_two_and_a_half_characters_a_token_rounded_up() -> None:
    assert [review.estimate_tokens("x" * n) for n in (0, 1, 2, 3, 5, 6)] == [0, 1, 1, 2, 2, 3]
    price = review.Price(Decimal("0.000004"), Decimal("0.00002"), Decimal(0))
    worst = review.worst_case(price, [{"role": "user", "content": "x" * 2500}], 1000)
    assert worst == Decimal("0.024")


def test_the_worst_case_over_the_lines_room_is_refused(tmp_path: Path) -> None:
    rows = ("2026-12-13,charge,openrouter,7,1.10,earlier,x",)
    rig = make_rig(tmp_path, rows=rows)
    with pytest.raises(review.ReviewRefused, match=r"line 7's room \$0.15"):
        rig.run()
    assert rig.fake.posts == [] and not rig.out.exists()


def test_the_worst_case_over_the_thirty_dollar_limit_is_refused(tmp_path: Path) -> None:
    rows = ("2026-12-13,charge,anthropic,2,29.90,earlier,x",)
    rig = make_rig(tmp_path, rows=rows)
    with pytest.raises(review.ReviewRefused, match=r"\$30 limit"):
        rig.run()
    assert rig.fake.posts == []


def test_a_ledger_dated_after_today_is_refused_before_the_spend(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, rows=("2026-12-31,charge,openrouter,7,0.01,x,y",))
    with pytest.raises(review.ReviewRefused, match="after today"):
        rig.run()
    assert rig.fake.posts == []


@pytest.mark.parametrize("typed", ["", "y", "YES", "yes ", "no"])
def test_anything_but_yes_declines_and_nothing_is_sent(tmp_path: Path, typed: str) -> None:
    rig = make_rig(tmp_path, typed=typed)
    with pytest.raises(review.ReviewRefused, match="not exactly 'yes'"):
        rig.run()
    nothing_sent(rig)


def test_no_key_typed_is_refused(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, key="  ")
    with pytest.raises(review.ReviewRefused, match="no key"):
        rig.run()
    assert rig.fake.posts == []


@pytest.mark.parametrize("content", ["", "  \n"])
def test_an_empty_input_is_refused(tmp_path: Path, content: str) -> None:
    rig = make_rig(tmp_path)
    rig.request.inputs[0].write_text(content, encoding="utf-8")
    with pytest.raises(review.ReviewRefused, match="is empty"):
        rig.run()
    nothing_sent(rig)


# --- the test call gates the review ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "words"),
    [
        (reply(""), "EMPTY"),
        (reply(None), "EMPTY"),
        (reply(reasoning=None), "does not report reasoning_tokens"),
        (reply(reasoning="100"), "does not report reasoning_tokens"),
        (reply(reasoning=1025), "over its cap of 1024"),
        (reply(finish="length"), "did not finish"),
    ],
    ids=["empty", "null", "no-count", "count-not-a-number", "over-cap", "cut-off"],
)
def test_the_review_is_not_sent_after_a_bad_test_reply(
    tmp_path: Path, first: review.Response, words: str
) -> None:
    rig = make_rig(tmp_path, Fake([first, reply()]))
    with pytest.raises(review.ReviewFailed, match=words):
        rig.run()
    assert len(rig.fake.posts) == 1
    assert (rig.out / "test-call.raw.json").read_bytes() == first.body
    assert len(rig.charges()) == 1  # it was billed
    assert not (rig.out / "review.md").exists()


# --- a bad review ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("second", "words"),
    [
        (reply(""), "EMPTY"),
        (reply("half a rev", finish="length"), "did not finish"),
        (reply(finish="content_filter"), "did not finish"),
    ],
    ids=["empty", "length", "filtered"],
)
def test_an_empty_or_cut_off_review_fails_is_kept_raw_and_charged(
    tmp_path: Path, second: review.Response, words: str
) -> None:
    rig = make_rig(tmp_path, Fake([reply(cost=0.001), second]))
    with pytest.raises(review.ReviewFailed, match=words):
        rig.run()
    assert not (rig.out / "review.md").exists()
    assert (rig.out / "review.raw.json").read_bytes() == second.body
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.09"]


def test_an_http_error_with_no_usage_is_saved_raw_and_not_charged(tmp_path: Path) -> None:
    refused = review.Response(429, b'{"error": {"message": "slow down"}}')
    rig = make_rig(tmp_path, Fake([refused]))
    with pytest.raises(review.ReviewFailed, match=r"HTTP 429; nothing was charged"):
        rig.run()
    assert (rig.out / "test-call.raw.json").read_bytes() == refused.body and rig.charges() == []


def test_an_http_error_with_usage_is_charged(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake([reply(status=502)]))
    with pytest.raises(review.ReviewFailed, match="HTTP 502; it was charged"):
        rig.run()
    assert len(rig.charges()) == 1


@pytest.mark.parametrize(
    "first",
    [reply(usage=False), review.Response(200, b"not json")],
    ids=["no-usage", "not-json"],
)
def test_a_good_status_with_no_usage_says_a_person_must_look(
    tmp_path: Path, first: review.Response
) -> None:
    rig = make_rig(tmp_path, Fake([first]))
    with pytest.raises(review.ReviewFailed, match="A PERSON MUST LOOK"):
        rig.run()
    assert (rig.out / "test-call.raw.json").read_bytes() == first.body and len(rig.fake.posts) == 1


def test_no_response_at_all_says_it_may_have_been_billed(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake([review.TransportError("timed out")]))
    with pytest.raises(review.ReviewFailed, match="may still have been billed"):
        rig.run()


def test_a_charge_that_cannot_be_appended_prints_the_row_to_add(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(ledger, "append_charge", broken)
    rig = make_rig(tmp_path)
    with pytest.raises(review.ReviewFailed) as caught:
        rig.run()
    message = str(caught.value)
    assert "THE CHARGE IS NOT IN THE LEDGER" in message
    assert '2026-12-14,charge,openrouter,7,0.01,"review.py, billed usage"' in message
    assert (rig.out / "test-call.raw.json").exists() and len(rig.fake.posts) == 1


# --- the command line and the outline ----------------------------------------------------------------


def test_every_parameter_but_the_test_caps_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        review.main(["--model", MODEL])
    error = capsys.readouterr().err
    for name in ("--brief", "--input", "--reasoning-tokens", "--answer-tokens", "--cap", "--line"):
        assert name in error
    assert "--out-dir" in error and "--test-reasoning-tokens" not in error.split("required:")[1]


def test_the_command_line_runs_and_refuses_with_an_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, typed="no")
    r = rig.request
    argv = ["--brief", str(r.brief), "--input", str(r.inputs[0]), "--input", str(r.inputs[1])]
    argv += ["--model", MODEL, "--reasoning-tokens", "3000", "--answer-tokens", "3500"]
    argv += ["--cap", "0.25", "--line", "7", "--out-dir", str(r.out_dir)]
    assert review.main(argv, rig.tools) == review.EXIT_FAILED
    assert "REFUSED: not exactly 'yes'" in capsys.readouterr().err


def test_the_ledger_lines_are_the_ones_a_row_can_name() -> None:
    assert tuple(str(number) for number in range(11)) == review.LINES


def test_outline_reads_only_the_folder_it_is_given(tmp_path: Path) -> None:
    folder = tmp_path / "instrument"
    folder.mkdir()
    (folder / "b.py").write_text(
        '"""Second.\nStill first.\n\nNot shown."""\nx = 1\n', encoding="utf-8"
    )
    (folder / "a.py").write_text("x = 1\n", encoding="utf-8")
    (folder / "data.json").write_text("{}", encoding="utf-8")
    assert review.outline(folder) == [
        "src/nightingale_coxcomb/instrument/a.py",
        "(no docstring)",
        "",
        "src/nightingale_coxcomb/instrument/b.py",
        "Second. Still first.",
        "",
    ]


def test_the_real_outline_names_every_instrument_module_and_sends_nothing() -> None:
    said: list[str] = []

    def never(*_args: object) -> review.Response:
        raise AssertionError("outline sends nothing")

    assert (
        review.main(["outline"], review.Tools(say=said.append, transport=never)) == review.EXIT_OK
    )
    paths = [line for line in said if line.startswith("src/")]
    assert paths == sorted(paths)
    assert {Path(line).name for line in paths} == {p.name for p in review.INSTRUMENT.glob("*.py")}
    assert "(no docstring)" not in said


# --- added 2026-12-13 ~10:40 AM: no reasoning budget, and a length stop continued ----------------------
# The first Phase 2.5 review spent all 6,500 tokens reasoning on Gemini 4 Carbon, which takes no reasoning
# budget, and came back empty ($0.22). These pin the fix.

STOPPED: dict[str, Any] = {
    "content": None,
    "finish": "length",
    "reasoning": 6500,
    "completion": 6500,
    "cost": 0.2,
}


def test_a_cap_on_a_model_that_takes_no_budget_is_refused_before_anything_is_sent(
    tmp_path: Path,
) -> None:
    fake = Fake(reasoning={"mandatory": True, "supported_efforts": ["high", "medium", "low"]})
    rig = make_rig(tmp_path, fake)
    with pytest.raises(review.ReviewRefused, match=r"takes no reasoning budget.*high, medium, low"):
        rig.run()
    nothing_sent(rig)


def test_a_model_listed_with_no_reasoning_entry_is_treated_as_taking_no_budget(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path, Fake(reasoning=None))
    with pytest.raises(review.ReviewRefused, match="takes no reasoning budget"):
        rig.run()
    nothing_sent(rig)


def test_an_effort_is_sent_instead_of_a_cap_and_the_test_cap_check_is_not_made(
    tmp_path: Path,
) -> None:
    fake = Fake(
        [reply(reasoning=5000, cost=0.001), reply()],
        reasoning={"supported_efforts": ["high", "medium", "low"]},
    )
    rig = make_rig(tmp_path, fake, reasoning_effort="low")
    assert rig.run() == review.EXIT_OK
    (_, _, test), (_, _, main_call) = fake.posts
    assert test["reasoning"] == main_call["reasoning"] == {"effort": "low", "exclude": True}
    assert main_call["max_tokens"] == 6500
    assert any("NOT capped" in line for line in rig.said)


def test_an_effort_the_model_does_not_list_is_refused(tmp_path: Path) -> None:
    rig = make_rig(
        tmp_path, Fake(reasoning={"supported_efforts": ["high"]}), reasoning_effort="low"
    )
    with pytest.raises(review.ReviewRefused, match="not 'low'"):
        rig.run()
    nothing_sent(rig)


def test_a_length_stop_is_continued_and_the_steps_joined(tmp_path: Path) -> None:
    fake = Fake(
        [
            reply(cost=0.001),
            reply(**{**STOPPED, "content": "First half, "}, continuation="TOKEN-1"),
            reply("second half.", completion=3000, cost=0.1),
        ]
    )
    rig = make_rig(tmp_path, fake, cap=Decimal("1.00"))
    assert rig.run() == review.EXIT_OK
    _, (_, _, first), (_, _, second) = fake.posts
    assert second["max_tokens"] == 6500 + 6500
    assert second["reasoning"] == first["reasoning"] and second["model"] == first["model"]
    assert second["messages"][:-1] == first["messages"]
    assert second["messages"][-1] == {
        "role": "assistant",
        "content": "",
        "reasoning_details": [
            {"type": "reasoning.encrypted", "id": review.CONTINUATION_ID, "data": "TOKEN-1"}
        ],
    }
    assert (rig.out / "review.md").read_text(encoding="utf-8") == "First half, second half.\n"
    assert (rig.out / "review-2.raw.json").exists() and (rig.out / "review-2.meta.json").exists()
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.20", "0.10"]


def answers(*typed: str) -> Any:
    """An ``ask`` that gives each answer in turn."""
    queue = list(typed)
    return lambda _prompt: queue.pop(0)


# *Changed 2026-12-13 ~11:45 AM (his ask): a step past the cap asks again instead of stopping.*
def test_a_step_past_the_cap_asks_again_and_a_no_stops_with_everything_kept(tmp_path: Path) -> None:
    fake = Fake([reply(cost=0.001), reply(**STOPPED, continuation="TOKEN-1")])
    rig = make_rig(tmp_path, fake)  # --cap 0.25: 0.01 + 0.20 spent; step 2 does not fit
    rig.tools = replace(rig.tools, ask=answers("yes", "no"))
    with pytest.raises(review.ReviewFailed, match=r"you declined step 2.*review resume --out-dir"):
        rig.run()
    assert len(fake.posts) == 2 and not (rig.out / "review.md").exists()
    assert (rig.out / "review.raw.json").exists() and len(rig.charges()) == 2
    assert any("step 2 would pass the cap" in line for line in rig.said)


def test_a_yes_past_the_cap_sends_the_step_and_finishes(tmp_path: Path) -> None:
    fake = Fake(
        [
            reply(cost=0.001),
            reply(**STOPPED, continuation="TOKEN-1"),
            reply("The end.", completion=2000, cost=0.05),
        ]
    )
    rig = make_rig(tmp_path, fake)
    rig.tools = replace(rig.tools, ask=answers("yes", "yes"))
    assert rig.run() == review.EXIT_OK
    assert len(fake.posts) == 3
    assert (rig.out / "review.md").read_text(encoding="utf-8") == "The end.\n"


def test_a_step_over_the_lines_room_is_not_offered(tmp_path: Path) -> None:
    fake = Fake([reply(cost=0.001), reply(**STOPPED, continuation="TOKEN-1")])
    rows = ("2026-12-13,charge,openrouter,7,0.90,test,earlier",)  # 1.25 - 0.90 - 0.21 = 0.14 left
    rig = make_rig(tmp_path, fake, rows=rows, cap=Decimal("0.24"))
    asked: list[str] = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return "yes"

    rig.tools = replace(rig.tools, ask=ask)
    with pytest.raises(review.ReviewFailed, match="over line 7's room"):
        rig.run()
    assert len(asked) == 1 and len(fake.posts) == 2  # only the first "yes"; step 2 never offered


def test_continuations_stop_at_max_steps(tmp_path: Path) -> None:
    stopped = [reply(**STOPPED, continuation=f"T{n}") for n in range(3)]
    rig = make_rig(tmp_path, Fake([reply(cost=0.001), *stopped]), cap=Decimal("10"), max_steps=2)
    with pytest.raises(review.ReviewFailed, match="2 times, the most --max-steps allows"):
        rig.run()
    assert len(rig.fake.posts) == 3 and not (rig.out / "review.md").exists()


def test_a_step_that_writes_more_than_its_room_stops_the_review(tmp_path: Path) -> None:
    fake = Fake(
        [reply(cost=0.001), reply(**STOPPED, continuation="T1"), reply("x", completion=9000)]
    )
    rig = make_rig(tmp_path, fake, cap=Decimal("10"))
    with pytest.raises(review.ReviewFailed, match="more than its room of 6,500"):
        rig.run()
    assert not (rig.out / "review.md").exists()


def test_a_length_stop_with_no_continuation_token_fails_as_before(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake([reply(cost=0.001), reply(**STOPPED)]), cap=Decimal("10"))
    with pytest.raises(review.ReviewFailed, match="EMPTY"):
        rig.run()
    assert len(rig.fake.posts) == 2


# --- resume ----------------------------------------------------------------------------------------


def stopped_folder(tmp_path: Path, cap: str = "0.25") -> Rig:
    """A review that stopped at its length limit after the test call, as on 2026-12-13."""
    rig = make_rig(tmp_path, Fake([reply(cost=0.001), reply(**STOPPED, continuation="TOKEN-1")]))
    rig.tools = replace(rig.tools, ask=answers("yes", "no"))  # no to the step past the cap
    with pytest.raises(review.ReviewFailed, match="you declined step 2"):
        rig.run()
    rig.tools = replace(rig.tools, ask=lambda _prompt: "yes")
    return rig


def test_resume_continues_from_the_saved_request_with_no_test_call(tmp_path: Path) -> None:
    rig = stopped_folder(tmp_path)
    first = json.loads((rig.out / "review.meta.json").read_text(encoding="utf-8"))["request"]
    fake = Fake([reply("The review.", completion=4000, cost=0.15)])
    tools = replace(rig.tools, transport=fake)
    assert review.resume(tools, rig.out, Decimal("0.40"), "7") == review.EXIT_OK
    ((_, _, sent),) = fake.posts
    assert sent["max_tokens"] == 13000 and sent["messages"][:-1] == first["messages"]
    assert sent["reasoning"] == first["reasoning"]
    assert sent["messages"][-1]["reasoning_details"][0]["data"] == "TOKEN-1"
    assert (rig.out / "review.md").read_text(encoding="utf-8") == "The review.\n"
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.20", "0.15"]


def test_resume_says_its_worst_case_and_sends_nothing_without_yes(tmp_path: Path) -> None:
    rig = stopped_folder(tmp_path)
    fake = Fake([])
    said: list[str] = []
    tools = replace(rig.tools, transport=fake, ask=lambda _p: "no", say=said.append)
    with pytest.raises(review.ReviewRefused, match="not exactly 'yes'"):
        review.resume(tools, rig.out, Decimal("0.40"), "7")
    assert fake.posts == [] and not (rig.out / "review-2.raw.json").exists()
    assert any("max_tokens 13,000" in line and "worst case" in line for line in said)


def test_resume_over_its_cap_is_refused_before_the_key(tmp_path: Path) -> None:
    rig = stopped_folder(tmp_path)
    tools = replace(rig.tools, transport=Fake([]))
    with pytest.raises(review.ReviewRefused, match="over --cap"):
        review.resume(tools, rig.out, Decimal("0.10"), "7")


@pytest.mark.parametrize("problem", ["finished", "not-stopped", "empty-folder", "key"])
def test_resume_refuses_what_it_cannot_continue(tmp_path: Path, problem: str) -> None:
    rig = stopped_folder(tmp_path)
    tools = replace(rig.tools, transport=Fake([]))
    out = rig.out
    if problem == "finished":
        (out / "review.md").write_text("done\n", encoding="utf-8")
    elif problem == "not-stopped":
        out = tmp_path / "other"
        out.mkdir()
        (out / "review.raw.json").write_bytes(reply().body)
        (out / "review.meta.json").write_text(
            json.dumps(
                {"status": 200, "request": {"model": MODEL, "max_tokens": 6500, "messages": []}}
            ),
            encoding="utf-8",
        )
    elif problem == "empty-folder":
        out = tmp_path / "empty"
        out.mkdir()
    else:
        tools = replace(tools, environ={review.KEY_VARIABLE: KEY})
    with pytest.raises(review.ReviewRefused):
        review.resume(tools, out, Decimal("0.40"), "7")


def test_a_fresh_review_into_a_stopped_folder_points_to_resume(tmp_path: Path) -> None:
    rig = stopped_folder(tmp_path)
    with pytest.raises(review.ReviewRefused, match="continued with `resume`"):
        review.review(replace(rig.tools, transport=Fake([])), rig.request)


def test_the_real_review_is_three_steps_and_review_md_is_their_text_joined() -> None:
    """The 2026-12-13 review: two steps stopped at their room, the third finished. Read only, nothing sent."""
    out = Path(__file__).resolve().parents[1] / "docs/phases/evidence/phase-2.5/review"
    body, done = review._load_steps(out)
    assert [(a.prompt_tokens, a.completion_tokens) for a in done] == [
        (17788, 6500),
        (24290, 6500),
        (30790, 4142),
    ]
    assert [a.finish_reason for a in done] == ["length", "length", "stop"]
    assert body["reasoning"] == {"max_tokens": 3000, "exclude": True}
    joined = "".join(a.text for a in done)
    assert (out / "review.md").read_text(encoding="utf-8") == joined + (
        "" if joined.endswith("\n") else "\n"
    )
    price = review.Price(Decimal("0.000004"), Decimal("0.00002"), Decimal(0))
    assert (
        review._next_step(body, done, price, body["max_tokens"], 23250) is None
    )  # nothing to resume


def test_the_next_steps_input_counts_the_last_steps_output_again() -> None:
    body = {"model": MODEL, "max_tokens": 100, "messages": [{"role": "user", "content": "x"}]}
    stopped = review.Answer(
        "", "length", 90, prompt_tokens=1000, completion_tokens=100, continuation={"id": "c"}
    )
    price = review.Price(Decimal(1), Decimal(10), Decimal(0))
    following = review._next_step(body, [stopped], price, 100, 1)
    assert following is not None and following.worst == Decimal(1100 + 100 * 10)


# --- chunks: several reviews for one yes (Phase 5 Part B, step 7) -----------------------------------


def chunk_rig(tmp_path: Path, *replies: Any, **changes: Any) -> Rig:
    return make_rig(tmp_path, Fake(replies=[reply(cost=0.0012), *replies]), **changes)


def test_chunks_sends_each_input_alone_for_one_yes_one_key_and_one_test_call(
    tmp_path: Path,
) -> None:
    rig = chunk_rig(tmp_path, reply("First."), reply("Second."), cap=Decimal("0.50"))
    assert review.chunks(rig.tools, rig.request) == review.EXIT_OK
    assert rig.events == ["ask", "getpass"] and len(rig.fake.posts) == 3
    first, second = (body["messages"][1]["content"] for _, _, body in rig.fake.posts[1:])
    assert "the spec text" in first and "effort" not in first
    assert "effort" in second and "the spec text" not in second
    assert (rig.out / "spec" / "review.md").read_text() == "First.\n"
    assert (rig.out / "settings" / "review.md").read_text() == "Second.\n"
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.09", "0.09"]


def test_chunks_never_passes_its_cap_and_goes_on_from_where_it_stopped(tmp_path: Path) -> None:
    # A chunk's worst case is about $0.13, and the first costs $0.09 and the test call $0.01.
    rig = chunk_rig(tmp_path, reply("First."), cap=Decimal("0.20"))
    with pytest.raises(review.ReviewFailed, match="stopped before chunk 2 of 2"):
        review.chunks(rig.tools, rig.request)
    assert rig.events == ["ask", "getpass"] and len(rig.fake.posts) == 2
    assert not (rig.out / "settings").exists()
    rig.fake.replies = [reply(cost=0.0012), reply("Second.")]
    assert review.chunks(rig.tools, rig.request) == review.EXIT_OK
    assert (rig.out / "settings" / "review.md").read_text() == "Second.\n"
    with pytest.raises(review.ReviewRefused, match="every chunk is finished"):
        review.chunks(rig.tools, rig.request)


@pytest.mark.parametrize(
    "bad", [reply("Half", finish="length"), reply(""), reply(status=502, usage=False)]
)
def test_a_failed_chunk_stops_the_rest_and_is_tried_again_in_a_new_folder(
    tmp_path: Path, bad: review.Response
) -> None:
    rig = chunk_rig(tmp_path, bad, cap=Decimal("0.50"))
    with pytest.raises(review.ReviewFailed):
        review.chunks(rig.tools, rig.request)
    assert len(rig.fake.posts) == 2 and not (rig.out / "spec" / "review.md").exists()
    kept = (rig.out / "spec" / "review.raw.json").read_bytes()
    rig.fake.replies = [reply(cost=0.0012), reply("First."), reply("Second.")]
    assert review.chunks(rig.tools, rig.request) == review.EXIT_OK
    assert (rig.out / "spec-try2" / "review.md").read_text() == "First.\n"
    assert (rig.out / "spec" / "review.raw.json").read_bytes() == kept == bad.body


def test_no_chunk_is_sent_after_a_bad_test_call(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, Fake(replies=[reply("")]), cap=Decimal("0.50"))
    with pytest.raises(review.ReviewFailed, match="test call"):
        review.chunks(rig.tools, rig.request)
    assert len(rig.fake.posts) == 1


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"typed": "y"}, "not exactly"),
        ({"cap": Decimal("0.10")}, "over --cap"),  # under one chunk's worst case
        ({"cap": Decimal("1.50")}, "over line 7's room"),  # the whole cap must fit the line
        ({"environ": {"OPENROUTER_API_KEY": "x"}}, "is set in the environment"),
    ],
)
def test_chunks_refuses_before_anything_is_sent(
    tmp_path: Path, changes: dict[str, Any], words: str
) -> None:
    rig = make_rig(tmp_path, **changes)
    with pytest.raises(review.ReviewRefused, match=words):
        review.chunks(rig.tools, rig.request)
    nothing_sent(rig)


def test_two_chunks_with_one_file_name_are_refused(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    twice = replace(rig.request, inputs=(rig.request.inputs[0],) * 2)
    with pytest.raises(review.ReviewRefused, match="same file name"):
        review.chunks(rig.tools, twice)
    nothing_sent(rig)


def test_the_chunks_command_is_wired_to_the_command_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, typed="no")
    r = rig.request
    argv = ["chunks", "--brief", str(r.brief), "--input", str(r.inputs[0]), "--model", MODEL]
    argv += ["--reasoning-tokens", "3000", "--answer-tokens", "3500", "--cap", "0.25"]
    assert (
        review.main([*argv, "--line", "7", "--out-dir", str(r.out_dir)], rig.tools)
        == review.EXIT_FAILED
    )
    assert "REFUSED: not exactly 'yes'" in capsys.readouterr().err
    assert any("1 chunk(s) to send" in line for line in rig.said)


def held(reason: str = "in_flight_budget_exhausted") -> review.Response:
    error = {"message": "held", "code": 402, "metadata": {"reason": reason}}
    return review.Response(402, json.dumps({"error": error}).encode())


def test_openrouters_hold_is_waited_out_and_nothing_is_lost_or_charged_twice(
    tmp_path: Path,
) -> None:
    rig = chunk_rig(
        tmp_path, reply("First."), held(), held(), reply("Second."), cap=Decimal("0.50")
    )
    slept: list[float] = []
    tools = replace(rig.tools, sleep=slept.append)
    assert review.chunks(tools, rig.request) == review.EXIT_OK
    assert slept == [review.HELD_WAIT_SECONDS] * 2 and rig.events == ["ask", "getpass"]
    assert (rig.out / "settings-try3" / "review.md").read_text() == "Second.\n"
    assert not (rig.out / "settings" / "review.md").exists()
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.09", "0.09"]


def test_the_hold_is_not_waited_out_for_ever_and_no_other_402_is_waited_for(tmp_path: Path) -> None:
    slept: list[float] = []
    waits = review.MAX_HELD_WAITS
    rig = chunk_rig(tmp_path, *[held()] * (waits + 1), cap=Decimal("0.50"))
    with pytest.raises(review.ReviewFailed, match=f"waited for {waits} times"):
        review.chunks(replace(rig.tools, sleep=slept.append), rig.request)
    assert len(slept) == waits
    other = chunk_rig(tmp_path, held("no_credits"), cap=Decimal("0.50"), out_dir=tmp_path / "b")
    with pytest.raises(review.ReviewFailed, match="HTTP 402"):
        review.chunks(replace(other.tools, sleep=slept.append), other.request)
    assert len(slept) == waits
