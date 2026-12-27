"""The build's published figures (Part B doc §13): ``demo/figures.json``, and the same numbers as tables in
``docs/phases/evidence/phase-5/part-b-figures.md``.

Everything here is counted from the saved replies and the records, so ``demo-check`` can count it again. **No
figure is an accuracy.** The demo has no answer key, and what the models' reads caught is not one either.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any

from nightingale_coxcomb.demo import (
    builds,
    judgments,
    reading,
    reads,
    records,
    requests,
    to_json_bytes,
)

SCHEMA_VERSION = 1
FILE = "figures.json"
TABLES = Path("docs/phases/evidence/phase-5/part-b-figures.md")
TARGET_GRADE = 8.0  # planning/06 §9


def _share(count: int, of: int) -> dict[str, Any]:
    return {"count": count, "of": of, "share": round(count / of, 6) if of else None}


def _spread(values: Iterable[float]) -> dict[str, Any]:
    found = sorted(values)
    if not found:
        return {"count": 0}
    return {
        "count": len(found),
        "lowest": round(found[0], 2),
        "median": round(median(found), 2),
        "highest": round(found[-1], 2),
        "at_or_below_8": sum(value <= TARGET_GRADE for value in found),
    }


def _one(values: set[str]) -> str:
    (value,) = values  # every build is by the same model, or the figures cannot name one
    return value


def _kind(failure: str) -> str:
    """A failed check's name: the words before the colon, or the whole of it."""
    return "never word" if failure.startswith("never word") else failure.split(":")[0]


def figures(parts: Sequence[builds.Part], built: Mapping[str, bytes]) -> dict[str, Any]:
    """``built`` is ``records.build_all``'s result, so what is counted as shown is what a page can show.

    A trial that a build explained and the corrected draw left out is counted nowhere here: the whole first
    build's own counts are in the Part B doc §18."""
    mine_of = [(part.found, n) for part in parts for n in part.found.run["trials"] if n in built]
    stories = {n: found.inputs.trials[n].story_id for found, n in mine_of}
    judged = [r for found, n in mine_of for r in found.results[n].values()]
    asked = [r for r in judged if r.decided_by == judgments.BY_MODEL]
    explained = [x for found, n in mine_of for x in found.explained[n].values()]
    passed = [x for x in explained if x.passed]
    failed = Counter(_kind(r.failure) for r in asked if r.failure is not None)
    returned = [r for r in asked if "quote" in r.raw]  # a line with no item back quoted nothing
    clear = [r for r in asked if r.model_label in ("included", "not excluded")]
    lines = {n: json.loads(body)["lines"] for n, body in built.items()}
    every = [line for trial in lines.values() for line in trial]
    shown = [line for line in every if line["shown"]]
    by_story: dict[str, Any] = {}
    for story_id in sorted({stories[n] for n in lines}):
        mine = [x for n in lines if stories[n] == story_id for x in lines[n]]
        labels = Counter(x["judgment"]["label"] for x in mine if x["label_shown"])
        by_story[story_id] = {
            "trials": sum(stories[n] == story_id for n in lines),
            "lines": len(mine),
            "explanations_shown": sum(x["shown"] for x in mine),
            "labels_shown": {label: labels[label] for label in requests.SITE_LABELS},
        }
    smog = {
        n: round(
            reading.smog(
                [t for x in lines[n] if x["shown"] for t in x["explanation"].values() if t]
            ),
            2,
        )
        for n in sorted(lines)
        if any(x["shown"] for x in lines[n])
    }
    keys = {key for part in parts for key in part.read.models}
    keys |= {part.read.tie_break.reader for part in parts if part.read.tie_break is not None}
    names = [name for key, name in reads.NAMES.items() if key in keys]
    return {
        "schema_version": SCHEMA_VERSION,
        "run_ids": [part.found.run["run_id"] for part in parts],
        "model": _one({part.found.run["model"] for part in parts}),
        "lines": {
            "all": len(every),
            "by_role": dict(sorted(Counter(x["role"] for x in every).items())),
            "judged_by_the_model": len(asked),
            "settled_in_code": len(judged) - len(asked),
        },
        "judgments": {
            "quote_matches": _share(len(returned) - failed["quote"], len(returned)),
            "passed_every_check": _share(sum(r.passed for r in asked), len(asked)),
            "failed_by_check": dict(sorted(failed.items())),
            "nothing_in_the_way_with_a_cited_sentence": _share(
                sum(not r.changed for r in clear), len(clear)
            ),
            "changed_by_the_evidence_rule": dict(
                sorted(Counter(str(r.model_label) for r in asked if r.changed).items())
            ),
        },
        "explanations": {
            "made": len(explained),
            "label_matches": _share(
                sum(not any(f.startswith("label:") for f in x.failures) for x in explained),
                len(explained),
            ),
            "passed_every_check": _share(len(passed), len(explained)),
            "failed_by_check": dict(
                sorted(Counter(_kind(f) for x in explained for f in x.failures).items())
            ),
            "shown": _share(len(shown), len(explained)),
        },
        "reads": {
            "models": {name: sum(name in x["read_by"] for x in every) for name in names},
            "explanations_shown_that_a_person_read": 0,
            "withheld": {
                why: sum(x["not_shown_because"] == why for x in every)
                for why in (records.BY_LABEL, records.BY_READER)
            },
        },
        "reading_level": {
            "flesch_kincaid_by_explanation": _spread(
                x["reading_grade"] for x in shown if x["reading_grade"] is not None
            ),
            "smog_by_trial": {**_spread(smog.values()), "trials": smog},
        },
        "stories": by_story,
    }


def _percent(share: Mapping[str, Any]) -> str:
    of = f"{share['count']:,} of {share['of']:,}"
    return of if share["share"] is None else f"{of} ({100 * share['share']:.1f}%)"


def _names(counts: Mapping[str, int]) -> str:
    return "; ".join(f"{name}: {count}" for name, count in counts.items()) or "none"


def _levels(spread: Mapping[str, Any]) -> str:
    if not spread["count"]:
        return "none shown yet"
    return (
        f"{spread['lowest']} to {spread['highest']}, median {spread['median']}; "
        f"{spread['at_or_below_8']} of {spread['count']} at grade 8 or below"
    )


def tables(data: Mapping[str, Any]) -> str:
    """``part-b-figures.md``, from ``figures`` alone."""
    judged, explained, level = data["judgments"], data["explanations"], data["reading_level"]
    grade, smog = level["flesch_kincaid_by_explanation"], level["smog_by_trial"]
    rows = [
        (
            f"Rules and lead-ins in the {sum(x['trials'] for x in data['stories'].values())} records",
            f"{data['lines']['all']:,}",
        ),
        ("Of them, by role", _names(data["lines"]["by_role"])),
        (
            "Judged by the model / settled in code",
            f"{data['lines']['judged_by_the_model']} / {data['lines']['settled_in_code']}",
        ),
        (
            "Quote check: the rule quoted back word for word, of those that came back",
            _percent(judged["quote_matches"]),
        ),
        ("Judgments that passed every check", _percent(judged["passed_every_check"])),
        ("Judgments that failed, by check", _names(judged["failed_by_check"])),
        (
            'Evidence check: "nothing in the way" labels that cite a sentence',
            _percent(judged["nothing_in_the_way_with_a_cited_sentence"]),
        ),
        (
            "Labels the evidence rule changed, by what they were",
            _names(judged["changed_by_the_evidence_rule"]),
        ),
        (
            "Label-match check: the explanation carries its judgment's label",
            _percent(explained["label_matches"]),
        ),
        ("Explanations that passed every check", _percent(explained["passed_every_check"])),
        ("Explanations that failed, by check", _names(explained["failed_by_check"])),
        ("Taken off by the models' reads", _names(data["reads"]["withheld"])),
        ("**Explanations a page can show**", f"**{_percent(explained['shown'])}**"),
        ("Explanations each model read", _names(data["reads"]["models"])),
        (
            "**Explanations shown that a person read**",
            f"**{data['reads']['explanations_shown_that_a_person_read']} of {explained['shown']['count']}**",
        ),
        (
            "Flesch-Kincaid grade, each explanation shown",
            _levels(grade),
        ),
        (
            "SMOG grade, each trial's explanations together",
            f"{_levels(smog)} (the target)",
        ),
    ]
    out = [
        "# Phase 5 Part B: the published figures",
        "",
        "From `demo/figures.json`, which `make demo-check` counts again from the saved replies and compares. **None of",
        "these is an accuracy.** The demo has no answer key. What the models' reads found, and how each was tested, is",
        "in the Part B IMPLEMENTATION doc §18c to §18g.",
        "",
        f"Counted over the trials the site shows, from {' and '.join(f'`{run}`' for run in data['run_ids'])}. *Changed 2026-12-27:* the draw was",
        "corrected (Phase 6.5 IMPLEMENTATION doc, D6). The first draw's own counts are in the Part B doc §18.",
        "",
        "| Figure | Value |",
        "|---|---|",
        *(f"| {name} | {value} |" for name, value in rows),
        "",
        "## By story",
        "",
        "For the methods page only, never beside a trial. A label is counted where a page can show it.",
        "",
        "| Story | Trials | Rules and lead-ins | Explanations shown | "
        + " | ".join(requests.SITE_LABELS)
        + " |",
        "|---|---|---|---|" + "---|" * len(requests.SITE_LABELS),
    ]
    out += [
        f"| `{story}` | {x['trials']} | {x['lines']} | {x['explanations_shown']} | "
        + " | ".join(str(x["labels_shown"][label]) for label in requests.SITE_LABELS)
        + " |"
        for story, x in data["stories"].items()
    ]
    return "\n".join(out) + "\n"


def files(
    demo_dir: Path, parts: Sequence[builds.Part], built: Mapping[str, bytes]
) -> dict[Path, bytes]:
    """``path -> bytes`` for the two files."""
    data = figures(parts, built)
    return {
        demo_dir / FILE: to_json_bytes(data),
        demo_dir.parent / TABLES: tables(data).encode("utf-8"),
    }


def write(wanted: Mapping[Path, bytes]) -> None:
    for path, body in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
