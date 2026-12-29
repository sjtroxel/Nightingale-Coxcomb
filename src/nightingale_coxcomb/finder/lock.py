"""The plain words' lock: ``demo/finder/lock.toml`` (§9.4). Standard library only.

Once development has settled the prompts, the lock names them, the models and their settings, the seed, and
the hash of ``plain.py``, whose checks decide what is shown. The rehearsal and the build run only what it
names. A change to any of it is a new lock, and a new rehearsal: the old one's result says nothing about it.
"""

from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo.requests import Prompt
from nightingale_coxcomb.finder import plain
from nightingale_coxcomb.finder.plain import PlainError, Setting

NAME = "lock.toml"
CHECKS = Path(plain.__file__)
_KEYS = {"schema_version", "date", "seed", "checks_generation", "checks_sha256", *plain.STAGES}


@dataclass(frozen=True)
class Lock:
    seed: int
    stages: Mapping[str, tuple[Prompt, Setting]]
    body: bytes


def load(finder_dir: Path, checks: Path = CHECKS) -> Lock:
    """The lock, if everything it names is still what it was."""
    path = finder_dir / NAME
    try:
        body = path.read_bytes()
        found: dict[str, Any] = tomllib.loads(body.decode("utf-8"))
        if set(found) != _KEYS or found["schema_version"] != 1 or type(found["seed"]) is not int:
            raise PlainError(f"{path}: does not hold exactly {', '.join(sorted(_KEYS))}")
        if found["checks_generation"] != plain.LATEST:
            raise PlainError(f"{path}: does not name the newest checks, {plain.LATEST}")
        if hashlib.sha256(checks.read_bytes()).hexdigest() != found["checks_sha256"]:
            raise PlainError(f"{path}: {checks.name} has changed since it was locked")
        stages = {}
        for stage in plain.STAGES:
            named = found[stage]
            prompt = plain.load_prompt(finder_dir / "prompts", stage, named["prompt"])
            if prompt.sha256 != named["prompt_sha256"]:
                raise PlainError(f"{path}: {prompt.version} has changed since it was locked")
            stages[stage] = (
                prompt,
                Setting(
                    named["model"],
                    named["effort"],
                    named["max_tokens"],
                    named.get("cache", False) is True,
                ),
            )
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise PlainError(f"{path}: cannot be read ({type(error).__name__})") from error
    return Lock(found["seed"], stages, body)
