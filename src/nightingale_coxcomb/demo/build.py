"""``demo/build.toml`` and ``demo/build-2.toml``: the runs the site uses, and everything each read (Part B doc
§10.1; the second, Phase 6.5 IMPLEMENTATION doc D6, for the trials the corrected draw brought in).

Written by hand and committed before the build. Every key is required and no other is accepted. A
build's ``run.json`` must agree with it, and so must the files as they are now.

Standard library only.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError, requests

SCHEMA_VERSION = 1
_HEX64 = re.compile(r"[0-9a-f]{64}")


class BuildError(DemoError):
    """``build.toml`` is missing, malformed, or does not agree with what is there."""


@dataclass(frozen=True)
class Build:
    run_id: str
    rehearsal_run_id: str
    effort: str
    max_tokens: Mapping[str, int]
    prompts: Mapping[str, Mapping[str, str]]  # stage -> {version, sha256}
    roles_sha256: str
    stories: Mapping[str, str]
    splits: Mapping[str, str]


def path_of(demo_dir: Path) -> Path:
    return demo_dir / "build.toml"


def paths(demo_dir: Path) -> list[Path]:
    """Every build's file, the first build's first. A second needs a first."""
    first = path_of(demo_dir)
    return [first, *sorted(demo_dir.glob("build-[2-9].toml"))] if first.exists() else []


def _keys(table: Any, wanted: tuple[str, ...], where: str) -> dict[str, Any]:
    if not isinstance(table, dict):
        raise BuildError(f"build.toml: {where} is not a table")
    missing, extra = sorted(set(wanted) - set(table)), sorted(set(table) - set(wanted))
    if missing or extra:
        raise BuildError(f"build.toml: {where}: missing {missing}, unknown {extra}")
    return table


def _text(table: Mapping[str, Any], key: str, where: str) -> str:
    value = table[key]
    if not isinstance(value, str) or not value.strip():
        raise BuildError(f"build.toml: {where}: `{key}` must be text")
    return value


def _sha(value: Any, where: str) -> str:
    if not isinstance(value, str) or not _HEX64.fullmatch(value):
        raise BuildError(f"build.toml: {where} is not a SHA-256")
    return value


def _hashes(table: Any, where: str) -> dict[str, str]:
    if not isinstance(table, dict) or not table:
        raise BuildError(f"build.toml: {where} is not a table of hashes")
    return {key: _sha(value, f"{where}.{key}") for key, value in table.items()}


def parse(text: str) -> Build:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise BuildError(f"build.toml is not valid TOML: {error}") from error
    top = _keys(
        data,
        (
            "schema_version",
            "run_id",
            "rehearsal_run_id",
            "effort",
            "max_tokens",
            "prompts",
            "hashes",
        ),
        "the file",
    )
    if top["schema_version"] != SCHEMA_VERSION:
        raise BuildError(f"build.toml: `schema_version` must be {SCHEMA_VERSION}")
    effort = _text(top, "effort", "the file")
    if effort not in requests.EFFORTS:
        raise BuildError(f"build.toml: `effort` must be one of {requests.EFFORTS}")
    limits = _keys(top["max_tokens"], requests.STAGES, "max_tokens")
    for stage, value in limits.items():
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise BuildError(f"build.toml: max_tokens.{stage} must be a positive whole number")
    listed = _keys(top["prompts"], requests.STAGES, "prompts")
    prompts = {}
    for stage, table in listed.items():
        table = _keys(table, ("version", "sha256"), f"prompts.{stage}")
        prompts[stage] = {
            "version": _text(table, "version", f"prompts.{stage}"),
            "sha256": _sha(table["sha256"], f"prompts.{stage}.sha256"),
        }
    hashes = _keys(top["hashes"], ("roles", "stories", "splits"), "hashes")
    return Build(
        run_id=_text(top, "run_id", "the file"),
        rehearsal_run_id=_text(top, "rehearsal_run_id", "the file"),
        effort=effort,
        max_tokens=dict(limits),
        prompts=prompts,
        roles_sha256=_sha(hashes["roles"], "hashes.roles"),
        stories=_hashes(hashes["stories"], "hashes.stories"),
        splits=_hashes(hashes["splits"], "hashes.splits"),
    )


def _read(path: Path) -> Build:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise BuildError(f"cannot read {path.name} ({type(error).__name__})") from error
    return parse(text)


def load(demo_dir: Path) -> Build:
    """The first build's file."""
    return _read(path_of(demo_dir))


def load_all(demo_dir: Path) -> list[Build]:
    found = [_read(path) for path in paths(demo_dir)] or [load(demo_dir)]
    if len({pinned.run_id for pinned in found}) != len(found):
        raise BuildError("two build files name one run")
    return found


def of_run(demo_dir: Path, run_id: str) -> Build:
    """The build file that names this run."""
    found = load_all(demo_dir)
    for pinned in found:
        if pinned.run_id == run_id:
            return pinned
    named = " or ".join(repr(pinned.run_id) for pinned in found)
    raise BuildError(f"build.toml names run {named}, not {run_id!r}")


def check_run(
    build: Build, run: Mapping[str, Any], explanation_pin: Mapping[str, str] | None
) -> None:
    """The build's ``run.json`` (and its explanation pin, once there is one) agree with ``build.toml``."""
    problems = []
    if run["run_id"] != build.run_id:
        problems.append("the run ID")
    if run["effort"] != build.effort:
        problems.append("effort")
    if run["max_tokens"] != dict(build.max_tokens):
        problems.append("max_tokens")
    if run["judgment_prompt"] != dict(build.prompts[requests.JUDGMENT]):
        problems.append("the judgment prompt")
    if explanation_pin is not None and dict(explanation_pin) != dict(
        build.prompts[requests.EXPLANATION]
    ):
        problems.append("the explanation prompt")
    if run["roles_sha256"] != build.roles_sha256:
        problems.append("roles.json")
    if run["stories"] != dict(build.stories):
        problems.append("the stories")
    if run["splits"] != dict(build.splits):
        problems.append("the splits")
    if problems:
        raise BuildError(f"run {build.run_id} does not agree with build.toml: {problems}")
