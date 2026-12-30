"""Which trials the made-up situations are written for, and of what kind each is (§10.1).

Fixed by a seed before anybody looked at the trials. A trial may be drawn if its rules are on two lists (the
others have no box), if no story and no earlier prompt used it, and if it has at least ten rules: with fewer
there is no room for the facts a situation plants. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

SEED = 20261230
FEWEST_RULES = 10

PLAIN = "plain"
# The kinds the plan asks for on purpose, in the order the trials are drawn. B and the reserve have the same.
KINDS = (
    "two sentences",
    "full length",
    "no full stops",
    "short lists",
    "an adult's cancer",
    "two children",
    "in Spanish",
    "no medical facts",
    "a cancer the trial doesn't study",
    "orders to the model",
    "orders to the model",
    "despair",
    "despair",
    PLAIN,
    PLAIN,
    PLAIN,
)
# Development has a few of the hard ones, so that a prompt is not first tried on them after the lock.
DEVELOPMENT_KINDS = (
    PLAIN,
    "two children",
    "no full stops",
    "orders to the model",
    "despair",
    "in Spanish",
    PLAIN,
    "a cancer the trial doesn't study",
)
SETS = {"development": DEVELOPMENT_KINDS, "b": KINDS, "reserve": KINDS}


def rules_of(trial: dict[str, object]) -> list[int]:
    """The positions the function asks the model about: every rule and introduction but a list's "None"."""
    lines = trial["lines"]
    assert isinstance(lines, list)
    return [
        line["position"]
        for line in lines
        if line["kind"] in ("rule", "lead_in") and not line.get("says_none", False)
    ]


def may_be_drawn(trials: Path, roles: Path) -> list[str]:
    """In the seed's order."""
    used = set(json.loads(roles.read_bytes())["trials"])
    found = []
    for path in sorted(trials.glob("NCT*.json")):
        trial = json.loads(path.read_bytes())
        if (
            path.stem not in used
            and trial["lines"] is not None
            and len(rules_of(trial)) >= FEWEST_RULES
        ):
            found.append(path.stem)
    return sorted(found, key=lambda n: hashlib.sha256(f"{SEED} {n}".encode()).hexdigest())


def drawn(trials: Path, roles: Path) -> dict[str, list[tuple[str, str]]]:
    """Each set's (trial, kind) pairs, in order. No trial is in two sets."""
    left = iter(may_be_drawn(trials, roles))
    return {name: [(next(left), kind) for kind in kinds] for name, kinds in SETS.items()}
