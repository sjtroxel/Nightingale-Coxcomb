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
) -> review.Response:
    document: dict[str, Any] = {
        "choices": [{"message": {"content": content}, "finish_reason": finish}]
    }
    if usage:
        details = {} if reasoning is None else {"reasoning_tokens": reasoning}
        document["usage"] = {
            "prompt_tokens": 1000,
            "completion_tokens": 500,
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
    posts: list[tuple[str, dict[str, str], dict[str, Any]]] = field(default_factory=list)
    gets: list[str] = field(default_factory=list)

    def __call__(
        self, method: str, url: str, headers: Mapping[str, str], body: bytes | None, timeout: float
    ) -> review.Response:
        if method == "GET":
            self.gets.append(url)
            assert not headers and body is None  # the public list: no key
            return review.Response(
                200, json.dumps({"data": [{"id": self.listed, "pricing": self.pricing}]}).encode()
            )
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
    assert review.LINES == ("0", "1", "2", "3", "4", "5", "6", "7")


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
