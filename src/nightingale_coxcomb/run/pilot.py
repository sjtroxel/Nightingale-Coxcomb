"""The pilot: its draw, its order, the reading of its replies and **the three rules, in code**.

(Phase 2.5 IMPLEMENTATION doc §5 and §6; scope decisions 1 and 3; D1-D5, all decided 2026-12-10.)

**The point of this module is that the rules are code committed before the first pilot Batch**, so the
official settings (the effort level, ``max_tokens`` and the number of extra Haiku runs) come from rules
written before the run that informs them. Nothing here sends anything, asks for a key or reads the test
set's prompts.

**Four parts, none of which sends anything:**

*The draw* (``draw_pilot``, ``render_toml``): the pilot's 5 TREC 2021 calls, written once to
``benchmark/settings/pilot.toml`` by ``pick-pilot`` and never redrawn. The fixed call is the TREC call with
the most criteria at or below the test set's largest (``bakeoff.fixed_call``, D1). The other 4 are drawn by
``random.Random(PILOT_SEED)``, by position over every TREC 2021 call with 1 to ``test_set_largest`` criteria
(less the fixed call) sorted by request ID, with the same position loop as ``cli.draw_pairs`` (never
``random.sample``, so the draw is the same on every Python). The file lists the 4 in draw order, then the
fixed call.

*The order* (``PILOT_ORDER``, ``refuse_out_of_order``): six runs, one Batch each, cheapest first. A run may be
submitted only when every run before it in the order is **complete**: every Batch it submitted is collected,
every one of its 5 calls has a reply record (an answer or a "no reply"), and every collected Batch's ID is
named in a ledger charge row.

*The reading* (``read_run``, ``read_reply``): from the saved records only, per reply, the tokens (input,
output, **thinking**, visible), the stop reason, what the frozen parser makes of it, and its cost at the Batch
price. A reply whose thinking tokens cannot be read makes its run **not assessable**, never zero.

*The rules* (``summarize``): Rule 1 the effort level, Rule 2 ``max_tokens``, Rule 3 the extra Haiku runs, each
printed with its inputs. Money is ``Decimal`` throughout and every check fails closed.

It follows ``run/``'s rules: it may import ``instrument/``, and nothing in ``instrument/`` imports it. **No
source file under ``run/`` contains the test set's folder name** (``tests/test_architecture.py``): the test
set's own numbers are the literals below, each checked against its source by a test, so none can go stale.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.parser import UnknownStop, anthropic_view, parse
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import bakeoff, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    PILOT_CALLS,
    PILOT_MAX_TOKENS,
    CollectedRecord,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    Settings,
    load,
)

PILOT_SETTINGS = Path("benchmark/settings/pilot.toml")
SUMMARY_JSON = Path("docs/phases/evidence/phase-2.5/pilot-summary.json")

PILOT_SEED = (
    20261210  # the day the doc was approved; chosen before any draw (IMPLEMENTATION doc §16 item 1)
)
PILOT_DRAWN = 4  # seeded calls; the fixed call makes the fifth

# The three arms and the two levels, and **the order the runs must go in** (D3): cheapest first.
MODELS: Mapping[str, str] = {
    "haiku": "claude-haiku-5-5",
    "sonnet": "claude-sonnet-5-5",
    "opus": "claude-opus-5-5",
}
EFFORTS = ("medium", "high")
PILOT_ORDER: tuple[tuple[str, str], ...] = (
    ("haiku", "medium"),
    ("haiku", "high"),
    ("sonnet", "medium"),
    ("sonnet", "high"),
    ("opus", "medium"),
    ("opus", "high"),
)

# --- the constants of the rules -------------------------------------------------------------------
# Each is a literal with a test that checks it against its source (tests/test_pilot.py), so it cannot go
# stale. The test set's numbers are literals, not read from the test set: no run/ file may name its folder.
TEST_CALLS = 210  # the test set's record, testset-v1.toml, [calls]
TEST_CRITERIA = 1094  # the same record: the criteria shown in all 210 calls
TEST_INPUT_TOKENS = (
    305851  # per arm: the test counts of docs/phases/evidence/phase-2/token-counts.json
)
LINE_2_CAP = Decimal(
    "13.00"
)  # line 2's cap when the pilot chose its level (planning/03 §4; since lowered)
HEADROOM = Decimal("1.5")  # scope decision 1 and 3: the margin on every projection
ROUND_TO = 500  # D4: max_tokens is rounded up to the next 500
CUT_OFFS_ALLOWED = 1  # of a level's 15 replies (scope decision 1)
EXTRA_HAIKU_RUNS = 4  # D5: the most extra Haiku runs; one is the fallback

COUNTS_PATH = Path("docs/phases/evidence/phase-2/token-counts.json")


class PilotError(Exception):
    """The pilot cannot be run, read or written as asked. Nothing was sent."""


def run_id_for(arm: str, effort: str) -> str:
    """``pilot-<arm>-<effort>``: made here, never typed, so the order check can find every run."""
    if arm not in MODELS:
        raise PilotError(f"--arm is one of {', '.join(MODELS)}, not {arm!r}")
    if effort not in EFFORTS:
        raise PilotError(f"--effort is one of {', '.join(EFFORTS)}, not {effort!r}")
    return f"pilot-{arm}-{effort}"


# --- the draw -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class PilotDraw:
    seed: int
    test_set_largest: int
    fixed_call: str
    calls: tuple[str, ...]  # the 4 seeded calls in draw order, then the fixed call
    criteria: Mapping[str, int]  # request ID -> criterion count, for the 5


def pilot_pool(calls: Sequence[MatchingCall], test_set_largest: int) -> list[MatchingCall]:
    """Every TREC 2021 call with 1 to ``test_set_largest`` criteria, less the fixed call, by request ID.

    A call with no criteria tests nothing, and a call above the test set's largest is bigger than any test
    call (the same two exclusions as the bake-off's, Phase 2 §9).
    """
    fixed = bakeoff.fixed_call(calls, test_set_largest)
    return sorted(
        (
            call
            for call in calls
            if call.request_id != fixed.request_id and 0 < call.criterion_count <= test_set_largest
        ),
        key=lambda call: call.request_id,
    )


def draw_pilot(
    calls: Sequence[MatchingCall],
    *,
    test_set_largest: int,
    seed: int = PILOT_SEED,
    count: int = PILOT_DRAWN,
) -> PilotDraw:
    """The pilot's calls. ``calls`` is every TREC 2021 call, built with ``check_calls``'s guard in force.

    1. The fixed call (``bakeoff.fixed_call``). 2. ``count`` distinct positions over the pool, drawn with
    ``random.Random(seed)`` by the position loop ``cli.draw_pairs`` and ``bakeoff.draw_bakeoff`` use. 3. The
    order: the drawn calls in draw order, then the fixed call last.
    """
    fixed = bakeoff.fixed_call(calls, test_set_largest)
    pool = pilot_pool(calls, test_set_largest)
    rng = random.Random(seed)
    chosen = [pool[position] for position in bakeoff._positions(rng, len(pool), count)]
    final = [*chosen, fixed]
    return PilotDraw(
        seed=seed,
        test_set_largest=test_set_largest,
        fixed_call=fixed.request_id,
        calls=tuple(call.request_id for call in final),
        criteria={call.request_id: call.criterion_count for call in final},
    )


def _quoted(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _criteria(count: int) -> str:
    return f"{count} criterion" if count == 1 else f"{count} criteria"


def render_toml(draw: PilotDraw, settings: Settings, drawn_on: date) -> str:
    """The text of ``benchmark/settings/pilot.toml``. Deterministic: the same draw, settings and date give the
    same bytes. The ``[anthropic]`` block is a template (the pilot commands replace the model per arm and the
    effort per level); the ``[ollama]`` block is copied from ``settings`` (the skeleton's), unread here.
    """
    a, o = settings.anthropic, settings.ollama
    lines = [
        f"# Drawn by `pick-pilot` on {drawn_on.isoformat()}: the pilot's 5 TREC 2021 calls (Phase 2.5 IMPLEMENTATION",
        "# doc §5.1, D1). Written once, never redrawn: `pick-pilot` refuses when this file exists.",
        "#",
        "# The rule: the fixed call is the TREC call with the most criteria at or below the test set's largest",
        f"# ({draw.test_set_largest}), ties to the lowest request ID. random.Random({draw.seed}) then draws {PILOT_DRAWN} distinct",
        "# positions over every other TREC 2021 call with 1 to that many criteria, sorted by request ID, by the same",
        "# position loop as the skeleton's and the bake-off's draws. The 4 are listed in draw order, the fixed call last.",
        "# The same 5 calls go to all three arms at both effort levels.",
        "",
        "# The template: `pilot-submit` and `pilot-collect` replace the model (per arm) and the effort (per level) in",
        "# memory, so each run's run.json and every reply's provenance carry what was sent. max_tokens is the pilot's.",
        "[anthropic]",
        f"model = {_quoted(a.model)}",
        f"effort = {_quoted(a.effort)}",
        f"max_tokens = {PILOT_MAX_TOKENS}",
        "",
        "# The settings model requires this section; the pilot never reads it (it sends nothing to Ollama).",
        "[ollama]",
        f"host = {_quoted(o.host)}",
        f"model = {_quoted(o.model)}",
        f"num_ctx = {o.num_ctx}",
        f"num_predict = {o.num_predict}",
        f"seed = {o.seed}",
        f"top_k = {o.top_k}",
        f"top_p = {o.top_p}",
        f"presence_penalty = {o.presence_penalty}",
        f"think = {'true' if o.think else 'false'}",
        "",
        "[pilot]",
        f"seed = {draw.seed}",
        f"fixed_call = {_quoted(draw.fixed_call)}",
        f"test_set_largest = {draw.test_set_largest}",
        f"max_tokens = {PILOT_MAX_TOKENS}",
        "calls = [",
        *(
            f"  {_quoted(request_id)},  # {_criteria(draw.criteria[request_id])}"
            for request_id in draw.calls
        ),
        "]",
        "",
    ]
    return "\n".join(lines)


# --- is a run complete? (the order check, and `--write`) ------------------------------------------


def _collected_records(directory: Path) -> list[CollectedRecord]:
    return [
        load(CollectedRecord, path.read_bytes())
        for path in sorted(directory.glob("batch-*.collected.json"))
    ]


def _submitted_batches(directory: Path) -> list[Path]:
    return sorted(
        path for path in directory.glob("batch-*.json") if not path.name.endswith(".collected.json")
    )


def incomplete_reason(
    directory: Path, call_ids: Sequence[str], rows: Sequence[ledger.Row]
) -> str | None:
    """What a run lacks to be complete, or None if it is. **Complete** means all three:

    1. every Batch the folder submitted has a ``collected.json``;
    2. every one of its calls has a reply record (an answer or a "no reply");
    3. every collected Batch's ID is named in a ledger **charge** row (``spend.batch_already_charged``).

    A folder that does not exist, or holds no Batch, lacks all of them. Nothing is written.
    """
    if not directory.is_dir():
        return "it has no run folder: nothing was submitted"
    submitted = _submitted_batches(directory)
    if not submitted:
        return "it has no submitted Batch"
    collected = _collected_records(directory)
    uncollected = len(submitted) - len(collected)
    if uncollected > 0:
        return f"{uncollected} submitted Batch(es) are not collected (run `pilot-collect`)"
    have = store.saved_replies(directory)
    absent = [request_id for request_id in call_ids if request_id not in have]
    if absent:
        return (
            f"{len(absent)} of its {len(call_ids)} calls have no reply record (first: {absent[0]})"
        )
    uncharged = [
        record.batch_id
        for record in collected
        if not spend.batch_already_charged(rows, record.batch_id)
    ]
    if uncharged:
        return f"its collected Batch {uncharged[0]} is not named in a ledger charge row"
    return None


def refuse_out_of_order(
    runs_base: Path, arm: str, effort: str, call_ids: Sequence[str], rows: Sequence[ledger.Row]
) -> None:
    """``PilotError`` unless every run before this one in ``PILOT_ORDER`` is complete (D3).

    Called by ``pilot-submit`` **before the key is asked for**. It names the first run that is not complete
    and what it lacks. A run that is itself complete is not this check's business ("nothing to send").
    """
    target = (arm, effort)
    if target not in PILOT_ORDER:
        raise PilotError(f"{arm} at {effort} is not one of the pilot's six runs")
    for earlier_arm, earlier_effort in PILOT_ORDER[: PILOT_ORDER.index(target)]:
        earlier = run_id_for(earlier_arm, earlier_effort)
        reason = incomplete_reason(runs_base / earlier, call_ids, rows)
        if reason is not None:
            raise PilotError(
                f"{run_id_for(arm, effort)} is not sent yet: the pilot goes cheapest first, and "
                f"{earlier} is not complete: {reason}. Nothing was sent"
            )


# --- reading the replies --------------------------------------------------------------------------


@dataclass(frozen=True)
class ReplyReading:
    """One saved reply, as the rules read it. ``problem`` says why it cannot be assessed (and then the numbers
    that depend on it are None); a "no reply" record is a reading with ``outcome == "no reply"``."""

    request_id: str
    criteria: int
    outcome: str  # "reply" | "no reply"
    problem: str | None
    input_tokens: int | None
    output_tokens: int | None
    thinking_tokens: int | None
    visible_tokens: int | None
    stop_reason: str | None
    cut_off: bool
    parse_outcome: str | None  # the parser's CallOutcome
    statuses: tuple[str, ...]
    cost: Decimal | None  # at the Batch price, unrounded

    @property
    def assessable(self) -> bool:
        return self.problem is None

    @property
    def parsed_in_full(self) -> bool:
        return (
            self.assessable
            and self.criteria > 0
            and len(self.statuses) == self.criteria
            and all(status == "ok" for status in self.statuses)
        )

    @property
    def failure_kinds(self) -> tuple[str, ...]:
        """Each kind of failure this call had: the parser's outcome if it is not ``ok``, else ``missing``
        and/or ``invalid label``. Empty for a call parsed in full."""
        if not self.assessable or self.parsed_in_full:
            return ()
        if self.parse_outcome not in (None, "ok"):
            return (str(self.parse_outcome),)
        return tuple(kind for kind in ("missing", "invalid label") if kind in self.statuses)


def _whole(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _unreadable(request: RequestRecord, why: str, outcome: str = "reply") -> ReplyReading:
    return ReplyReading(
        request_id=request.request_id,
        criteria=request.criterion_count,
        outcome=outcome,
        problem=why,
        input_tokens=None,
        output_tokens=None,
        thinking_tokens=None,
        visible_tokens=None,
        stop_reason=None,
        cut_off=False,
        parse_outcome=None,
        statuses=(),
        cost=None,
    )


def read_reply(directory: Path, request_id: str, prices: pricing.PriceFile) -> ReplyReading:
    """One saved reply and its request, read as the rules need. Never prints or keeps a prompt or reply text.

    Thinking tokens come from ``usage.output_tokens_details.thinking_tokens`` and are **required**: absent or
    not a whole number is a ``problem``, never zero. A "no reply" record is a problem too, and is reported as
    such. The parse is the frozen parser's, through the very path scoring will use.
    """
    request = load(RequestRecord, (directory / f"{request_id}.request.json").read_bytes())
    record: ReplyRecord = store.read_reply(directory, request_id)
    if record.outcome == "no reply" or record.reply is None:
        return _unreadable(request, "a 'no reply' record", outcome="no reply")
    reply = record.reply
    try:
        billed_in, billed_out = spend.billed_tokens(record)
    except ValueError as error:
        return _unreadable(request, f"usage unreadable ({error})")
    usage = reply["usage"]  # billed_tokens proved it is a mapping
    details = usage.get("output_tokens_details")
    thinking = _whole(details.get("thinking_tokens")) if isinstance(details, Mapping) else None
    if thinking is None:
        return _unreadable(
            request, "usage.output_tokens_details.thinking_tokens is not a whole number"
        )
    if thinking > billed_out:
        return _unreadable(
            request, f"thinking tokens ({thinking}) exceed the output tokens ({billed_out})"
        )
    stop_reason = reply.get("stop_reason")
    try:
        parsed = parse(
            anthropic_view(reply), kind=request.kind, criterion_count=request.criterion_count
        )
    except (UnknownStop, KeyError, TypeError) as error:
        return _unreadable(
            request, f"the reply cannot be read for the parser ({type(error).__name__})"
        )
    model = record.provenance.requested_model
    try:
        cost = pricing.cost(prices.rates(model, "batch"), billed_in, billed_out)
    except pricing.PriceError as error:
        return _unreadable(request, f"no price ({error})")
    return ReplyReading(
        request_id=request_id,
        criteria=request.criterion_count,
        outcome="reply",
        problem=None,
        input_tokens=billed_in,
        output_tokens=billed_out,
        thinking_tokens=thinking,
        visible_tokens=billed_out - thinking,
        stop_reason=stop_reason if isinstance(stop_reason, str) else None,
        cut_off=stop_reason == "max_tokens",
        parse_outcome=parsed.outcome,
        statuses=tuple(answer.status for answer in parsed.answers),
        cost=cost,
    )


@dataclass(frozen=True)
class RunReading:
    """One of the six runs: whether it is complete, why it is not assessable (if it is not), its replies."""

    arm: str
    effort: str
    run_id: str
    complete: bool
    incomplete: str | None
    problems: tuple[str, ...]  # why the run is not assessable (empty if it is)
    replies: tuple[ReplyReading, ...]
    batch_ids: tuple[str, ...]
    turnaround_seconds: tuple[int | None, ...]  # per collected Batch; None if not recorded

    @property
    def assessable(self) -> bool:
        return self.complete and not self.problems and len(self.replies) == PILOT_CALLS


def _seconds_between(created: str | None, ended: str | None) -> int | None:
    if created is None or ended is None:
        return None
    start = datetime.strptime(created, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    end = datetime.strptime(ended, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    return int((end - start).total_seconds())


def read_run(
    runs_base: Path,
    arm: str,
    effort: str,
    call_ids: Sequence[str],
    rows: Sequence[ledger.Row],
    prices: pricing.PriceFile,
) -> RunReading:
    """A run's folder, read. A missing or partial folder is a reading with a reason, not an error."""
    run_id = run_id_for(arm, effort)
    directory = runs_base / run_id
    why = incomplete_reason(directory, call_ids, rows)
    problems: list[str] = []
    replies: list[ReplyReading] = []
    batch_ids: list[str] = []
    turnarounds: list[int | None] = []
    if directory.is_dir():
        pin = directory / "run.json"
        if pin.is_file():
            settings = load(RunRecord, pin.read_bytes()).settings
            expected = (MODELS[arm], effort, PILOT_MAX_TOKENS)
            found = (
                getattr(settings, "model", None),
                getattr(settings, "effort", None),
                getattr(settings, "max_tokens", None),
            )
            if found != expected:
                problems.append(f"run.json pins {found}, not {expected}")
        for record in _collected_records(directory):
            batch_ids.append(record.batch_id)
            turnarounds.append(_seconds_between(record.batch_created_utc, record.batch_ended_utc))
        have = store.saved_replies(directory)
        for request_id in call_ids:
            if request_id in have:
                replies.append(read_reply(directory, request_id, prices))
    if why is not None:
        problems.append(f"not complete: {why}")
    for reading in replies:
        if reading.problem is not None:
            problems.append(f"{reading.request_id}: {reading.problem}")
    return RunReading(
        arm=arm,
        effort=effort,
        run_id=run_id,
        complete=why is None,
        incomplete=why,
        problems=tuple(problems),
        replies=tuple(replies),
        batch_ids=tuple(batch_ids),
        turnaround_seconds=tuple(turnarounds),
    )


# --- the numbers per arm and level ----------------------------------------------------------------


@dataclass(frozen=True)
class ArmLevel:
    """One arm at one level: its 5 replies' figures. Only meaningful when the run is assessable."""

    arm: str
    effort: str
    assessable: bool
    problems: tuple[str, ...]
    replies: int
    cut_offs: int
    parsed_in_full: int
    failures: Mapping[str, int]  # failure kind -> calls with it
    mean_thinking: Decimal | None  # sum of thinking / replies
    visible_per_criterion: Decimal | None  # sum of visible / sum of criteria (pooled)
    mean_cost_per_call: Decimal | None  # at the Batch price
    total_thinking: int | None
    total_visible: int | None
    total_criteria: int
    term: Decimal | None  # this arm's term of the level's projection


def arm_level(run: RunReading, rates_in: Decimal, rates_out: Decimal) -> ArmLevel:
    """The figures of one run. ``rates_in`` and ``rates_out`` are the arm's Batch prices per million."""
    replies = run.replies
    failures: Counter[str] = Counter()
    for reading in replies:
        failures.update(reading.failure_kinds)
    base: dict[str, Any] = {
        "arm": run.arm,
        "effort": run.effort,
        "assessable": run.assessable,
        "problems": run.problems,
        "replies": len(replies),
        "cut_offs": sum(reading.cut_off for reading in replies),
        "parsed_in_full": sum(reading.parsed_in_full for reading in replies),
        "failures": dict(failures),
        "total_criteria": sum(reading.criteria for reading in replies),
    }
    if not run.assessable:
        return ArmLevel(
            **base,
            mean_thinking=None,
            visible_per_criterion=None,
            mean_cost_per_call=None,
            total_thinking=None,
            total_visible=None,
            term=None,
        )
    total_thinking = sum(_required(reading.thinking_tokens) for reading in replies)
    total_visible = sum(_required(reading.visible_tokens) for reading in replies)
    total_cost = sum((_cost_of(reading) for reading in replies), Decimal(0))
    count = Decimal(len(replies))
    mean_thinking = Decimal(total_thinking) / count
    visible_per_criterion = Decimal(total_visible) / Decimal(base["total_criteria"])
    term = (
        HEADROOM
        * (
            Decimal(TEST_INPUT_TOKENS) * rates_in
            + (Decimal(TEST_CALLS) * mean_thinking + Decimal(TEST_CRITERIA) * visible_per_criterion)
            * rates_out
        )
        / pricing.PER_MILLION
    )
    return ArmLevel(
        **base,
        mean_thinking=mean_thinking,
        visible_per_criterion=visible_per_criterion,
        mean_cost_per_call=total_cost / count,
        total_thinking=total_thinking,
        total_visible=total_visible,
        term=term,
    )


def _required(value: int | None) -> int:
    if value is None:  # an assessable reading always has it: a None here is a programming error
        raise PilotError("an assessable reply is missing a token count")
    return value


def _cost_of(reading: ReplyReading) -> Decimal:
    if reading.cost is None:
        raise PilotError("an assessable reply is missing its cost")
    return reading.cost


# --- the three rules ------------------------------------------------------------------------------


@dataclass(frozen=True)
class LevelResult:
    """Rule 1 for one level: the projection, the figure printed beside it, and why it passes or not."""

    effort: str
    assessable: bool
    cut_offs: int
    replies: int
    projection: Decimal | None  # line 2's projection at this level, scaled to the test set (D2)
    unscaled: Decimal | None  # mean cost per call x 210 x 1.5: printed for the record, never used
    passes: bool
    reasons: tuple[str, ...]


def level_result(effort: str, arms: Sequence[ArmLevel]) -> LevelResult:
    replies = sum(a.replies for a in arms)
    cut_offs = sum(a.cut_offs for a in arms)
    reasons: list[str] = []
    assessable = len(arms) == len(MODELS) and all(a.assessable for a in arms)
    projection: Decimal | None = None
    unscaled: Decimal | None = None
    if not assessable:
        names = ", ".join(a.arm for a in arms if not a.assessable) or "an arm with no reading"
        reasons.append(f"not assessable ({names}): the rule does not choose it")
    else:
        projection = sum((_term(a) for a in arms), Decimal(0))
        unscaled = sum((_mean_cost(a) * Decimal(TEST_CALLS) * HEADROOM for a in arms), Decimal(0))
        if cut_offs > CUT_OFFS_ALLOWED:
            reasons.append(
                f"{cut_offs} of {replies} replies are cut off (at most {CUT_OFFS_ALLOWED} may be)"
            )
        if projection > LINE_2_CAP:
            reasons.append(f"line 2's projection ${projection:.4f} is over ${LINE_2_CAP}")
    passes = assessable and not reasons
    return LevelResult(
        effort, assessable, cut_offs, replies, projection, unscaled, passes, tuple(reasons)
    )


def _term(arm: ArmLevel) -> Decimal:
    if arm.term is None:
        raise PilotError("an assessable arm is missing its projection term")
    return arm.term


def _mean_cost(arm: ArmLevel) -> Decimal:
    if arm.mean_cost_per_call is None:
        raise PilotError("an assessable arm is missing its mean cost")
    return arm.mean_cost_per_call


def round_up(amount: Decimal, to: int = ROUND_TO) -> int:
    """``amount`` rounded up to the next multiple of ``to``: Decimal, never float."""
    return int((amount / Decimal(to)).to_integral_value(rounding=ROUND_CEILING)) * to


@dataclass(frozen=True)
class MaxTokensResult:
    """Rule 2: ``max_tokens = round up to the next 500 of 1.5 x max(T + V29, L)``."""

    thinking_largest: int  # T: the largest thinking among the chosen level's 15 replies
    visible_largest_29: int  # V29: the largest visible among its replies to the fixed call
    output_largest: int  # L: the largest total output among its 15 replies
    unrounded: Decimal  # 1.5 x max(T + V29, L)
    max_tokens: int
    opus_worst_case: Decimal  # the Opus Batch's true worst case at this max_tokens


def max_tokens_result(
    chosen: Sequence[RunReading],
    fixed_call: str,
    opus_counts: Sequence[int],
    opus_batch_rates: pricing.Rates,
) -> MaxTokensResult:
    """Rule 2 at the chosen level, over its 15 replies, and the Opus Batch's worst case beside it."""
    replies = [reading for run in chosen for reading in run.replies]
    fixed = [reading for reading in replies if reading.request_id == fixed_call]
    if len(replies) != PILOT_CALLS * len(MODELS) or len(fixed) != len(MODELS):
        raise PilotError("rule 2 needs 15 replies, 3 of them to the fixed call")
    thinking = max(_required(reading.thinking_tokens) for reading in replies)
    visible_29 = max(_required(reading.visible_tokens) for reading in fixed)
    longest = max(_required(reading.output_tokens) for reading in replies)
    unrounded = HEADROOM * Decimal(max(thinking + visible_29, longest))
    max_tokens = round_up(unrounded)
    return MaxTokensResult(
        thinking_largest=thinking,
        visible_largest_29=visible_29,
        output_largest=longest,
        unrounded=unrounded,
        max_tokens=max_tokens,
        opus_worst_case=opus_worst_case(opus_counts, max_tokens, opus_batch_rates),
    )


def opus_worst_case(counts: Sequence[int], max_tokens: int, rates: pricing.Rates) -> Decimal:
    """Over the test calls: each Opus count x 1.05 rounded up plus 100 at the input price, plus ``max_tokens``
    at the output price, exactly as ``spend.worst_case`` does for a Batch."""
    return sum(
        (pricing.cost(rates, spend.padded_input(count), max_tokens) for count in counts), Decimal(0)
    )


@dataclass(frozen=True)
class ExtraRuns:
    """Rule 3: how many extra Haiku runs fit under line 2's cap at the chosen level."""

    room: Decimal  # 13.00 less the chosen level's projection
    one: Decimal  # Haiku's term of the projection: what one more Haiku run costs, projected
    count: int  # 4, 1 or 0


def extra_runs(projection: Decimal, haiku_term: Decimal) -> ExtraRuns:
    """4 if four more Haiku runs fit in the room, else 1 if one does, else 0 (D5)."""
    room = LINE_2_CAP - projection
    if EXTRA_HAIKU_RUNS * haiku_term <= room:
        count = EXTRA_HAIKU_RUNS
    elif haiku_term <= room:
        count = 1
    else:
        count = 0
    return ExtraRuns(room=room, one=haiku_term, count=count)


# --- the summary ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Summary:
    runs: tuple[RunReading, ...]  # in PILOT_ORDER
    arms: tuple[ArmLevel, ...]  # in PILOT_ORDER
    levels: tuple[LevelResult, ...]  # high, then medium
    chosen: str | None
    max_tokens: MaxTokensResult | None
    extra: ExtraRuns | None
    all_complete: bool
    needs_him: tuple[str, ...]  # reasons a person decides (a level not assessable)


def summarize(
    runs: Sequence[RunReading],
    *,
    fixed_call: str,
    prices: pricing.PriceFile,
    opus_counts: Sequence[int],
) -> Summary:
    """Rules 1-3 over the six runs. Pure: nothing is read, printed or written here."""
    if [(run.arm, run.effort) for run in runs] != list(PILOT_ORDER):
        raise PilotError("the six runs must be given in the pilot's order")
    arms: list[ArmLevel] = []
    for run in runs:
        rates = prices.rates(MODELS[run.arm], "batch")
        arms.append(arm_level(run, rates.input, rates.output))
    levels = tuple(
        level_result(effort, [a for a in arms if a.effort == effort])
        for effort in ("high", "medium")
    )
    chosen = _choose(levels)
    needs_him = tuple(
        f"{level.effort} is not assessable: the rule does not choose it, and that goes to him"
        for level in levels
        if not level.assessable
    )
    max_tokens: MaxTokensResult | None = None
    extra: ExtraRuns | None = None
    if chosen is not None:
        chosen_runs = [run for run in runs if run.effort == chosen]
        max_tokens = max_tokens_result(
            chosen_runs, fixed_call, opus_counts, prices.rates(MODELS["opus"], "batch")
        )
        level = next(level for level in levels if level.effort == chosen)
        haiku = next(a for a in arms if a.arm == "haiku" and a.effort == chosen)
        extra = extra_runs(_projection(level), _term(haiku))
    return Summary(
        runs=tuple(runs),
        arms=tuple(arms),
        levels=levels,
        chosen=chosen,
        max_tokens=max_tokens,
        extra=extra,
        all_complete=all(run.complete for run in runs),
        needs_him=needs_him,
    )


def _choose(levels: Sequence[LevelResult]) -> str | None:
    """Rule 1's choice over ``levels`` (high first): the first level that passes, **but a level that is not
    assessable stops the rule** (his call, 2026-12-10). Not assessable is not failed: falling through to
    ``medium`` because a ``high`` reply is missing would let a missing reply pick the setting, so the rule
    chooses nothing and the decision goes to him (``needs_him``)."""
    for level in levels:
        if not level.assessable:
            return None
        if level.passes:
            return level.effort
    return None


def _projection(level: LevelResult) -> Decimal:
    if level.projection is None:
        raise PilotError("a chosen level is always assessable")
    return level.projection


def load_test_counts(path: Path = COUNTS_PATH) -> dict[str, list[int]]:
    """Each Claude model's input-token counts of the **210 test calls**, from the saved counts file.

    The file also holds two TREC counts a model (Phase 2 step 6); they are left out. Fails closed: the file
    must say it is complete and hold ``TEST_CALLS`` counts a model that sum to ``TEST_INPUT_TOKENS``, or the
    literals of this module are stale and nothing is computed.
    """
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        trec = set(document["trec_calls"].values())
        found: dict[str, list[int]] = {}
        for model in MODELS.values():
            counts = document["models"][model]["counts"]
            found[model] = [
                count for request_id, count in sorted(counts.items()) if request_id not in trec
            ]
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as error:
        raise PilotError(f"cannot read the saved token counts {path}: {error!r}") from error
    if document.get("complete") is not True:
        raise PilotError(f"{path} does not say its counts are complete")
    for model, counts in found.items():
        if (
            len(counts) != TEST_CALLS
            or sum(counts) != TEST_INPUT_TOKENS
            or any(isinstance(count, bool) or not isinstance(count, int) for count in counts)
        ):
            raise PilotError(
                f"{path}: {model} has {len(counts)} test counts summing to {sum(counts)}, not "
                f"{TEST_CALLS} summing to {TEST_INPUT_TOKENS}: the constants of run/pilot.py are stale"
            )
    return found


# --- printing and writing -------------------------------------------------------------------------


def _fixed(value: Decimal | None, places: int = 2) -> str:
    return "n/a" if value is None else f"{value:.{places}f}"


def _usd(value: Decimal | None, places: int = 4) -> str:
    return "n/a" if value is None else f"${value:,.{places}f}"


def _turnaround(run: RunReading) -> str:
    if not run.turnaround_seconds:
        return "not recorded"
    return ", ".join("not recorded" if s is None else f"{s} s" for s in run.turnaround_seconds)


def _failures(arm: ArmLevel) -> str:
    return "; ".join(f"{kind} {n}" for kind, n in sorted(arm.failures.items())) or "none"


def lines(summary: Summary) -> list[str]:
    """What ``pilot-summary`` prints: counts, tokens, costs and IDs only; never a prompt, reply or note."""
    out: list[str] = ["The pilot, as the three rules read it (Phase 2.5 IMPLEMENTATION doc §6)", ""]
    runs = {(run.arm, run.effort): run for run in summary.runs}
    for arm in summary.arms:
        run = runs[(arm.arm, arm.effort)]
        head = f"{run.run_id}: {arm.replies} replies"
        if not arm.assessable:
            out.append(f"{head}; NOT ASSESSABLE: {'; '.join(arm.problems) or 'unknown'}")
            continue
        out.append(
            f"{head}; cut off {arm.cut_offs}; parsed in full {arm.parsed_in_full}; failures "
            f"{_failures(arm)}; mean thinking {_fixed(arm.mean_thinking)}; visible per criterion "
            f"{_fixed(arm.visible_per_criterion)}; mean cost per call {_usd(arm.mean_cost_per_call, 6)}; "
            f"turnaround {_turnaround(run)}"
        )
    out.append("")
    out.append(
        "Rule 1, the effort level (high first; a level passes if assessable, at most 1 cut off, and"
    )
    out.append(f"line 2's projection at or under ${LINE_2_CAP}):")
    for level in summary.levels:
        verdict = "PASSES" if level.passes else "does not pass"
        out.append(
            f"  {level.effort}: projection {_usd(level.projection)}; unscaled (record only, never used) "
            f"{_usd(level.unscaled)}; cut off {level.cut_offs} of {level.replies}; {verdict}"
            + (f" ({'; '.join(level.reasons)})" if level.reasons else "")
        )
    if summary.chosen is None:
        # With nothing chosen, no level before the first unassessable one passed: that level stopped the rule.
        stopped = next((level.effort for level in summary.levels if not level.assessable), None)
        if stopped is not None:
            out.append(
                f"  chosen: none ({stopped} is not assessable, so the rule stops there and chooses "
                "nothing: the decision goes to him)"
            )
        else:
            out.append(
                "  chosen: none (neither level passes: the levers in planning/03 §4.2 go to him)"
            )
        return [*out, *_him(summary)]
    out.append(f"  chosen: {summary.chosen}")
    result = summary.max_tokens
    extra = summary.extra
    assert result is not None and extra is not None  # both are set whenever a level is chosen
    out.append("")
    out.append(
        f"Rule 2, max_tokens at {summary.chosen}: T {result.thinking_largest} (largest thinking), "
        f"V29 {result.visible_largest_29} (largest visible reply to the fixed call), "
        f"L {result.output_largest} (largest output); 1.5 x max(T + V29, L) = {result.unrounded}; "
        f"max_tokens {result.max_tokens}"
    )
    out.append(
        f"  the Opus Batch's true worst case at {result.max_tokens}: {_usd(result.opus_worst_case, 2)}"
    )
    out.append("")
    out.append(
        f"Rule 3, extra Haiku runs: room {_usd(extra.room)}, one run {_usd(extra.one)}; extra runs: "
        f"{extra.count}"
    )
    return [*out, *_him(summary)]


def _him(summary: Summary) -> list[str]:
    return (
        ["", *(f"FOR HIM: {reason}" for reason in summary.needs_him)] if summary.needs_him else []
    )


def markdown(summary: Summary) -> list[str]:
    """A short table for Opus to put in ``pilot-summary.md``."""
    out = [
        "| run | replies | cut off | parsed in full | mean thinking | visible per criterion | "
        "mean cost per call | turnaround |",
        "|---|---|---|---|---|---|---|---|",
    ]
    runs = {(run.arm, run.effort): run for run in summary.runs}
    for arm in summary.arms:
        run = runs[(arm.arm, arm.effort)]
        if not arm.assessable:
            out.append(f"| {run.run_id} | {arm.replies} | not assessable | | | | | |")
            continue
        out.append(
            f"| {run.run_id} | {arm.replies} | {arm.cut_offs} | {arm.parsed_in_full} | "
            f"{_fixed(arm.mean_thinking)} | {_fixed(arm.visible_per_criterion)} | "
            f"{_usd(arm.mean_cost_per_call, 6)} | {_turnaround(run)} |"
        )
    return out


def _text(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def document(summary: Summary, *, pilot_sha256: str, calls: Sequence[str]) -> dict[str, Any]:
    """The JSON the summary writes: every per-reply number and intermediate figure, Decimals as strings."""
    return {
        "constants": {
            "cut_offs_allowed": CUT_OFFS_ALLOWED,
            "extra_haiku_runs_most": EXTRA_HAIKU_RUNS,
            "headroom": str(HEADROOM),
            "line_2_cap": str(LINE_2_CAP),
            "pilot_max_tokens": PILOT_MAX_TOKENS,
            "round_to": ROUND_TO,
            "test_calls": TEST_CALLS,
            "test_criteria": TEST_CRITERIA,
            "test_input_tokens": TEST_INPUT_TOKENS,
        },
        "pilot_toml_sha256": pilot_sha256,
        "calls": list(calls),
        "runs": [
            {
                "run_id": run.run_id,
                "arm": run.arm,
                "effort": run.effort,
                "complete": run.complete,
                "incomplete": run.incomplete,
                "assessable": run.assessable,
                "problems": list(run.problems),
                "batch_ids": list(run.batch_ids),
                "turnaround_seconds": list(run.turnaround_seconds),
                "replies": [
                    {
                        "request_id": r.request_id,
                        "criteria": r.criteria,
                        "outcome": r.outcome,
                        "problem": r.problem,
                        "input_tokens": r.input_tokens,
                        "output_tokens": r.output_tokens,
                        "thinking_tokens": r.thinking_tokens,
                        "visible_tokens": r.visible_tokens,
                        "stop_reason": r.stop_reason,
                        "cut_off": r.cut_off,
                        "parse_outcome": r.parse_outcome,
                        "statuses": list(r.statuses),
                        "parsed_in_full": r.parsed_in_full,
                        "cost": _text(r.cost),
                    }
                    for r in run.replies
                ],
            }
            for run in summary.runs
        ],
        "arm_levels": [
            {
                "arm": a.arm,
                "effort": a.effort,
                "assessable": a.assessable,
                "replies": a.replies,
                "cut_offs": a.cut_offs,
                "parsed_in_full": a.parsed_in_full,
                "failures": dict(sorted(a.failures.items())),
                "total_criteria": a.total_criteria,
                "total_thinking": a.total_thinking,
                "total_visible": a.total_visible,
                "mean_thinking": _text(a.mean_thinking),
                "visible_per_criterion": _text(a.visible_per_criterion),
                "mean_cost_per_call": _text(a.mean_cost_per_call),
                "projection_term": _text(a.term),
            }
            for a in summary.arms
        ],
        "rule_1": {
            "levels": [
                {
                    "effort": level.effort,
                    "assessable": level.assessable,
                    "cut_offs": level.cut_offs,
                    "replies": level.replies,
                    "projection": _text(level.projection),
                    "unscaled": _text(level.unscaled),
                    "passes": level.passes,
                    "reasons": list(level.reasons),
                }
                for level in summary.levels
            ],
            "chosen": summary.chosen,
            "needs_him": list(summary.needs_him),
        },
        "rule_2": None
        if summary.max_tokens is None
        else {
            "thinking_largest_T": summary.max_tokens.thinking_largest,
            "visible_largest_29_V29": summary.max_tokens.visible_largest_29,
            "output_largest_L": summary.max_tokens.output_largest,
            "unrounded": str(summary.max_tokens.unrounded),
            "max_tokens": summary.max_tokens.max_tokens,
            "opus_worst_case": str(summary.max_tokens.opus_worst_case),
        },
        "rule_3": None
        if summary.extra is None
        else {
            "room": str(summary.extra.room),
            "one_haiku_run": str(summary.extra.one),
            "extra_haiku_runs": summary.extra.count,
        },
    }


def document_bytes(summary: Summary, *, pilot_sha256: str, calls: Sequence[str]) -> bytes:
    text = json.dumps(
        document(summary, pilot_sha256=pilot_sha256, calls=calls), sort_keys=True, indent=2
    )
    return (text + "\n").encode("utf-8")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
