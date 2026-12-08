"""Constructed inputs for the results writer and its two golden files.

Nothing here reads the label file or a patient note: the made-up three-patient set of ``label_fixtures.py``
(18 judgments), two more judgments that an exclusion list takes out, five arms plus GPT-4 and the teacher,
made-up prices and made-up seconds, and fixed fake hashes. Every path of ``instrument/results.py`` is
exercised by ``golden_full``; ``golden_bare`` has every optional block ``null`` and one primary absent.

**Regenerating the goldens** is a deliberate, reviewed act, never automatic: after a deliberate change to the
writer, run ``uv run --no-sync python -m tests.results_fixtures`` and read the diff of
``tests/golden/results-constructed.json`` and ``tests/golden/results-bare.json`` before committing it.
``python -m tests.results_fixtures --stdout full|bare`` writes one file's bytes to the standard output, which
is how the hash-seed test builds them in a second interpreter.
"""

from __future__ import annotations

import contextlib
import functools
import getpass
import json
import platform
import re
import sys
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb.instrument.analysis import ArmFigures, analyse, floor_predictions
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    OPEN_BASE,
    OPEN_FINE_TUNED,
    TEACHER,
    Comparisons,
    accuracy_counts,
    compare,
)
from nightingale_coxcomb.instrument.costs import (
    BatchTime,
    OneTimeCost,
    OneTimeCosts,
    Price,
    Usage,
    batch_time,
    claude_cost,
    local_time,
)
from nightingale_coxcomb.instrument.exclusions import Applied, apply, parse_exclusions
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    Interval,
    Redraws,
    interval,
    make_redraws,
)
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.memorization import (
    MatchResult,
    ProbeSummary,
    probe_patients,
    summarize_probe,
)
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.results import (
    ArmResult,
    Identities,
    page_bytes,
    reference_bytes,
    results_bytes,
)
from nightingale_coxcomb.instrument.scorer import Scored, score
from tests.label_fixtures import Failure, made_up_judgments, ok_predictions

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = ROOT / "tests" / "golden"
GOLDEN_FULL = GOLDEN_DIR / "results-constructed.json"
GOLDEN_BARE = GOLDEN_DIR / "results-bare.json"

OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
HAIKU = "claude-haiku-5-5"

REVISION = "ab" * 20
LABELS_SHA = "cd" * 32
INSTRUMENT = {
    f"instrument/{name}.py": f"{index:064x}" for index, name in enumerate(("a", "b", "c"), 1)
}

# Two judgments the made-up exclusion list takes out, on patient p3 (who keeps six others).
EXTRA = (
    Judgment(18, "p3", "NCT90000018", "inclusion", "included", (0,)),
    Judgment(19, "p3", "NCT90000019", "exclusion", "not excluded", ()),
)
EXCLUSION_TOML = b"""version = 3

[[exclude]]
annotation_id = 19
patient_id = "p3"
trial_id = "NCT90000019"
reason = "a made-up reason, listed first but with the higher ID"
source = "made-up source B"

[[exclude]]
annotation_id = 18
patient_id = "p3"
trial_id = "NCT90000018"
reason = "a made-up reason"
source = "made-up source A"
"""

# Each arm: the judgments it gets wrong (a wrong label) and the failure kinds it fails with.
WRONG: dict[str, tuple[int, ...]] = {
    OPUS: (),
    SONNET: (0,),
    HAIKU: (0, 6),
    OPEN_FINE_TUNED: (0, 6, 12),
    GPT4: (1, 5, 10, 16),
    TEACHER: (3,),
}
FAILING: dict[str, dict[int, Failure]] = {
    SONNET: {4: "cut off"},
    HAIKU: {9: "refused"},
    OPEN_BASE: {2: "unparseable", 3: "no reply", 8: "cut off"},
}
PRICES = {
    "batch": Price(Decimal("0.50"), Decimal("2.50")),
    "standard": Price(Decimal("1.00"), Decimal("5.00")),
}
USAGES = {
    OPUS: (Usage(1000, 200), Usage(1500, 250, cache_read_tokens=100, cache_write_tokens=50)),
    SONNET: (Usage(900, 180), Usage(1400, 220)),
    HAIKU: (Usage(800, 150), Usage(1300, 190, cache_read_tokens=10)),
}


FORBIDDEN_KEYS = frozenset(
    {
        "timestamp",
        "date",
        "datetime",
        "generated",
        "generated_at",
        "created",
        "created_at",
        "host",
        "hostname",
        "path",
        "user",
        "username",
        "commit",
    }
)


def _all_keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return {*value, *(key for item in value.values() for key in _all_keys(item))}
    if isinstance(value, list):
        return {key for item in value for key in _all_keys(item)}
    return set()


def leaks(
    body: bytes, allowed_hex40: Collection[str] = (), exempt: Collection[str] = ()
) -> list[str]:
    """What a written file carries that must never be there: a time, a path, a host, a user or a commit.

    ``allowed_hex40`` are the 40-hex strings that are meant to be there (the label file's revision).
    ``exempt`` are the project's own texts that may hold a date (an exclusion's ``source`` names the day it
    was decided); they are cut out before the scan. Returns what it found, empty if the file is clean.
    """
    text = body.decode("utf-8")
    for own in exempt:
        text = text.replace(own, "")
    found: list[str] = []
    for needle in ("/home", "/Users", "/tmp", str(ROOT)):
        if needle in text:
            found.append(f"a path ({needle!r})")
    year = date.today().year
    patterns = {
        "a drive path": r"[A-Za-z]:\\",
        "a date in this year": rf"\b{year}-\d{{2}}-\d{{2}}\b",
        "a timestamp": r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}",
        "a clock time": r"\b\d{2}:\d{2}:\d{2}\b",
    }
    found += [name for name, pattern in patterns.items() if re.search(pattern, text)]
    found += [
        f"a 40-hex id ({digest})"
        for digest in re.findall(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])", text)
        if digest not in allowed_hex40
    ]
    names = {platform.node()}
    with contextlib.suppress(KeyError, OSError):  # no user database in a bare container
        names.add(getpass.getuser())
    found += [f"this machine's name ({name})" for name in names if len(name) >= 4 and name in text]
    if "commit" in text.lower():
        found.append("the word commit")
    found += [
        f"a key named {key!r}" for key in sorted(_all_keys(json.loads(body)) & FORBIDDEN_KEYS)
    ]
    return found


@dataclass(frozen=True)
class Constructed:
    identities: Identities
    applied: Applied
    redraws: Redraws
    kept: tuple[Judgment, ...]
    scored: Mapping[str, tuple[Scored, ...]]
    floor: Interval
    comparisons: Comparisons
    results: Mapping[str, ArmResult]
    memorization: ProbeSummary
    gpt4_all: ArmFigures


def judgments_with_extras() -> tuple[Judgment, ...]:
    return (*made_up_judgments(), *EXTRA)


def _predictions(
    rid: str, judgments: tuple[Judgment, ...], failing: Mapping[int, Failure]
) -> list[Prediction]:
    if rid == OPEN_BASE:
        base = list(floor_predictions(judgments))  # never rules anyone out, cites nothing
    elif rid in (OPUS, GPT4, TEACHER):
        wrong = frozenset(WRONG.get(rid, ()))
        base = [
            Prediction(p.annotation_id, "ok", p.label, j.consensus_sentences)
            for p, j in zip(ok_predictions(judgments, wrong), judgments, strict=True)
        ]
    else:
        base = ok_predictions(judgments, frozenset(WRONG.get(rid, ())))
    return [
        Prediction(p.annotation_id, failing[p.annotation_id], None, None)
        if p.annotation_id in failing
        else p
        for p in base
    ]


def scored_arm(rid: str, judgments: tuple[Judgment, ...] | None = None) -> tuple[Scored, ...]:
    judged = judgments or made_up_judgments()
    return score(judged, _predictions(rid, judged, FAILING.get(rid, {})))


def _applied() -> Applied:
    return apply(judgments_with_extras(), parse_exclusions(EXCLUSION_TOML))


def _memorization() -> ProbeSummary:
    sampled = probe_patients(f"p{i:02d}" for i in range(53))
    results: dict[str, MatchResult | None] = {
        patient: MatchResult(longest_run, longest_run >= 10)
        for patient, longest_run in zip(sampled, (0, 3, 12, 5, 0, 10, 9, 2, 1, 4), strict=True)
    }
    results[sampled[3]] = None  # one note that could not be probed
    return summarize_probe(sampled, results)


@functools.cache
def constructed(arms: tuple[str, ...]) -> Constructed:
    """The inputs for the arms named (every value is immutable, so the result is cached; a test of
    determinism calls ``constructed.cache_clear()`` first)."""
    applied = _applied()
    kept = applied.kept
    redraws = make_redraws(("p1", "p2", "p3"))
    scored = {rid: scored_arm(rid) for rid in arms}
    floor = interval(
        accuracy_counts(score(kept, floor_predictions(kept)), redraws), redraws, ALPHA_95
    )
    results: dict[str, ArmResult] = {}
    for rid, rows in scored.items():
        figures = analyse(rows, redraws)
        results[rid] = ArmResult(figures)
    gpt4_all = analyse(
        score(
            judgments_with_extras(),
            ok_predictions(judgments_with_extras(), frozenset(WRONG[GPT4])),
        ),
        redraws,
    )
    return Constructed(
        Identities("labels-made-up", REVISION, LABELS_SHA, INSTRUMENT),
        applied,
        redraws,
        kept,
        scored,
        floor,
        compare(scored, redraws),
        results,
        _memorization(),
        gpt4_all,
    )


def _full_results(base: Constructed) -> dict[str, ArmResult]:
    """The same results with every optional block filled where an arm has one."""
    local = {
        OPEN_BASE: local_time([1.5, 2.25, 0.75, 3.0], 4.0, "made-up laptop", 18),
        OPEN_FINE_TUNED: local_time([1.25, 2.0, 0.5, 2.75], 3.5, "made-up laptop", 18),
    }
    one_time = OneTimeCosts(
        (
            OneTimeCost("made-up teacher answers", Decimal("2.40")),
            OneTimeCost("made-up training run", Decimal("1.1")),
        )
    )
    filled: dict[str, ArmResult] = {}
    for rid, arm in base.results.items():
        cost = (
            claude_cost(USAGES[rid], PRICES["batch"], PRICES["standard"], 18)
            if rid in USAGES
            else None
        )
        time: BatchTime | None = batch_time([3600.0, 1800.5]) if rid == SONNET else None
        filled[rid] = ArmResult(
            arm.figures,
            cost=cost,
            time=local.get(rid, time),
            one_time_costs=one_time if rid == OPEN_FINE_TUNED else None,
        )
    return filled


ALL = (OPUS, SONNET, HAIKU, OPEN_BASE, OPEN_FINE_TUNED, GPT4, TEACHER)
BARE = (OPUS, SONNET, HAIKU, OPEN_BASE, GPT4)  # no fine-tuned arm, so P2 is absent; no teacher


def golden_full() -> bytes:
    base = constructed(ALL)
    return results_bytes(
        base.identities,
        base.applied,
        base.redraws,
        _full_results(base),
        base.floor,
        base.comparisons,
        base.memorization,
    )


def golden_bare() -> bytes:
    base = constructed(BARE)
    return results_bytes(
        base.identities, base.applied, base.redraws, base.results, base.floor, base.comparisons
    )


def reference_constructed() -> bytes:
    base = constructed((GPT4,))
    return reference_bytes(
        base.identities,
        base.applied,
        base.redraws,
        base.results,
        base.floor,
        base.comparisons,
        as_published=base.gpt4_all,
    )


def page_constructed() -> bytes:
    base = constructed((GPT4,))
    return page_bytes(base.identities, base.applied, base.gpt4_all, base.results[GPT4].figures)


def main(argv: list[str]) -> int:
    builders = {"full": golden_full, "bare": golden_bare}
    if argv[:1] == ["--stdout"] and len(argv) == 2 and argv[1] in builders:
        sys.stdout.buffer.write(builders[argv[1]]())
        return 0
    if argv:
        print("usage: python -m tests.results_fixtures [--stdout full|bare]", file=sys.stderr)
        return 2
    GOLDEN_DIR.mkdir(exist_ok=True)
    for path, build in ((GOLDEN_FULL, golden_full), (GOLDEN_BARE, golden_bare)):
        body = build()
        path.write_bytes(body)
        print(f"wrote {path.relative_to(ROOT)} ({len(body):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
