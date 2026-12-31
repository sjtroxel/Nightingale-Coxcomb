"""The lock of the measurement: ``demo/situation/lock.toml`` (§10, step 4). Standard library only.

Development is over once it is written. It names the prompt, the model and its settings, the seed, and the
hash of everything that decides what is asked, how an answer is read and how it is counted. The runner sends
the sets of the measurement only under it, and the live function must be the locked one (§13 item 6). A change
to any of it is a new lock, and the old result says nothing about it.

**Each set is seen once.** The first try is A and B. The reserve stands in for B only after a try that missed.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.situation import SITUATION_DIR, SituationError

NAME = "lock.toml"
RESULT = "result.json"
COPIES = 2  # each is asked twice: the first answer counts, the second says how much it changes
FIRST = ("a", "b")
SECOND = ("a", "reserve")
# What is asked, how an answer is read, and how it is counted.
FILES = (
    "web/src/situation/check.ts",
    "web/src/situation/cut.ts",
    "web/src/situation/request.ts",
    "web/src/situation/rules.ts",
    *(
        f"src/nightingale_coxcomb/situation/{name}.py"
        for name in ("cases", "draw", "measure", "score")
    ),
    *(f"{SITUATION_DIR}/cases/{name}.json" for name in ("b", "cut", "marks", "reserve", "stories")),
)
_KEYS = ("schema_version", "date", "seed", "model", "effort", "prompt", "prompt_sha256", "files")


@dataclass(frozen=True)
class Lock:
    seed: int
    model: str
    effort: str
    prompt: str
    prompt_sha256: str
    sha256: str  # the lock file's own


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prompt_sha256(folder: Path) -> str:
    """As ``prompt.ts`` takes it: the two files' texts with a NUL between them."""
    both = [(folder / name).read_bytes() for name in ("system.txt", "user.txt")]
    return hashlib.sha256(b"\0".join(both)).hexdigest()


def parse(path: Path) -> dict[str, Any]:
    """A lock file as it stands, the live one or the copy a run was sent under."""
    try:
        found: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SituationError(f"{path}: cannot be read ({type(error).__name__})") from error
    if sorted(found) != sorted(_KEYS) or found["schema_version"] != 1:
        raise SituationError(f"{path}: does not hold exactly {', '.join(_KEYS)}")
    if type(found["seed"]) is not int:
        raise SituationError(f"{path}: the seed is not a whole number")
    return found


def load(root: Path = Path()) -> Lock:
    """The lock, if everything it names is still what it was."""
    path = root / SITUATION_DIR / NAME
    if not path.is_file():
        raise SituationError("there is no lock yet")
    found = parse(path)
    try:
        if sorted(found["files"]) != sorted(FILES):
            raise SituationError(f"{path}: does not name exactly the files that decide the result")
        prompt = root / SITUATION_DIR / "prompts" / found["prompt"]
        if prompt_sha256(prompt) != found["prompt_sha256"]:
            raise SituationError(f"{path}: {found['prompt']} has changed since it was locked")
        for name, locked in found["files"].items():
            if sha256(root / name) != locked:
                raise SituationError(f"{path}: {name} has changed since it was locked")
        return Lock(
            seed=found["seed"],
            model=str(found["model"]),
            effort=str(found["effort"]),
            prompt=str(found["prompt"]),
            prompt_sha256=str(found["prompt_sha256"]),
            sha256=sha256(path),
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise SituationError(f"{path}: cannot be read ({type(error).__name__})") from error


def render(
    *, date: str, seed: int, model: str, effort: str, prompt: str, root: Path = Path()
) -> str:
    """The lock over the tree as it stands. Written once, when development is over."""
    rows = [
        "# The measurement of the situation box, locked (Phase 6.6 IMPLEMENTATION doc §10 and §12.4). Read and checked by",
        "# situation/lock.py. Written before any model saw a case of sets A, B or the reserve. `seed` draws the 200 pairs",
        "# and the 200 rules that Opus reads for rows 5 and 6. A change to anything named here is a new lock.",
        "",
        "schema_version = 1",
        f'date = "{date}"',
        f"seed = {seed}",
        f'model = "{model}"',
        f'effort = "{effort}"',
        f'prompt = "{prompt}"',
        f'prompt_sha256 = "{prompt_sha256(root / SITUATION_DIR / "prompts" / prompt)}"',
        "",
        "[files]",
        *(f'"{name}" = "{sha256(root / name)}"' for name in FILES),
    ]
    return "\n".join(rows) + "\n"


def tries(root: Path = Path()) -> list[dict[str, Any]]:
    """The tries that have a result, in order: ``result.json`` holds every one, whichever way it fell."""
    path = root / SITUATION_DIR / RESULT
    if not path.is_file():
        return []
    found: list[dict[str, Any]] = json.loads(path.read_bytes())["tries"]
    return found


def sets_of_the_next(root: Path = Path()) -> tuple[str, ...]:
    """What the next try is asked. None is left after a try that met the bar, or after the reserve."""
    done = tries(root)
    if not done:
        return FIRST
    if done[-1]["met"]:
        raise SituationError("the bar was met: nothing more is measured under this plan")
    if len(done) > 1:
        raise SituationError(
            "both sets have been seen: what comes next is a decision of his (the plan's §10.2)"
        )
    return SECOND


def refuse_unless_the_next(
    *,
    run: str,
    sets: Sequence[str],
    model: str,
    efforts: Sequence[str],
    copies: int,
    prompt: str,
    prompt_sha: str,
    started: Sequence[str],
    root: Path = Path(),
) -> Lock:
    """Whether this run is the next try, exactly as the lock has it. ``started`` are the tries sent before."""
    lock = load(root)
    asked = (model, tuple(efforts), prompt, prompt_sha)
    if asked != (lock.model, (lock.effort,), lock.prompt, lock.prompt_sha256):
        raise SituationError(f"{run}: is not the model, effort and prompt that were locked")
    if copies != COPIES:
        raise SituationError(f"{run}: a try asks everything {COPIES} times")
    if tuple(sets) != (wanted := sets_of_the_next(root)):
        raise SituationError(
            f"{run}: the next try is asked sets {' and '.join(wanted)}, and only them"
        )
    scored = {one["run"] for one in tries(root)}
    if waiting := [name for name in started if name not in scored and name != run]:
        raise SituationError(f"{waiting[0]} was sent and has no result yet: a set is seen once")
    return lock
