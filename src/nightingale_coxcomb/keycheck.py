"""The key check: refuse any API key, in any file, message or version, before it can reach the public repo.

The repo has been public since its first commit, so a key that is committed is a key that is published
(`docs/planning/04` §4.3, `05` §3.1). The bootstrap's `detect-private-key` hook matches only private-key file
headers, not API keys (Phase 0 scope doc, finding 1). This is the check that does.

Each rule is a provider's own key prefix followed by a minimum run of key characters, and the prefix must not
follow a letter or a digit. There is no generic "long random string" rule, because a noisy check is a check
that gets bypassed. The report never prints the matched text: a key printed into a terminal or a CI log is a
second leak. Standard library only, so it runs before any dependency is installed.

Modes (``python -m nightingale_coxcomb.keycheck <mode>``):

- ``staged``: the staged version of every added, copied, modified or renamed path, read from the index (the
  pre-commit hook).
- ``message <file>``: a commit message (the commit-msg hook).
- ``tracked``: every file ``git ls-files`` lists, from the working tree (``make check``, locally and in CI).
- ``history``: every object reachable from any ref: each version of each file, each commit message, each
  annotated tag message (``make check``). A key committed and then deleted is still in the history.

Exit codes: 0 clean; 1 a key found; 2 the check could not run, which is a refusal too.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

EXIT_CLEAN = 0
EXIT_FOUND = 1
EXIT_ERROR = 2

# A prefix may not continue a word or a number: "xsk-ant-..." is not a key prefix, but "_sk-ant-..." and
# "=sk-ant-..." are.
_BOUNDARY = r"(?<![A-Za-z0-9])"

# Variable names that hold these providers' keys. Matched in any capitalization, optionally quoted
# (JSON, YAML).
_KEY_VARIABLES = (
    "ANTHROPIC_API_KEY",
    "OPENROUTER_API_KEY",
    "HF_TOKEN",
    "HUGGING_FACE_HUB_TOKEN",
    "RUNPOD_API_KEY",
    "GITHUB_TOKEN",
    "GH_TOKEN",
)

# Binary detection, as git does it: a NUL byte near the start.
_BINARY_SNIFF_BYTES = 8000


@dataclass(frozen=True)
class Rule:
    """One kind of key. The ``shown`` group is the only part of a match ever printed."""

    name: str
    pattern: re.Pattern[str]


RULES: tuple[Rule, ...] = (
    # Anthropic: sk-ant-<type tag>-<body>, for example the api03 and admin01 tags.
    Rule(
        "anthropic", re.compile(_BOUNDARY + r"(?P<shown>sk-ant-)[a-z0-9]{2,12}-[A-Za-z0-9_-]{20,}")
    ),
    # OpenRouter: sk-or-v1- and 64 hex characters, loosened to any short version tag.
    Rule("openrouter", re.compile(_BOUNDARY + r"(?P<shown>sk-or-)[a-z0-9]{1,4}-[A-Za-z0-9]{20,}")),
    # Hugging Face: hf_ and the token body (sources disagree on its length; 30 or more covers them).
    Rule("huggingface", re.compile(_BOUNDARY + r"(?P<shown>hf_)[A-Za-z0-9]{30,}")),
    # GitHub: the classic token prefixes, and fine-grained personal access tokens.
    Rule("github", re.compile(_BOUNDARY + r"(?P<shown>gh[pousr]_)[A-Za-z0-9]{36,}")),
    Rule("github", re.compile(_BOUNDARY + r"(?P<shown>github_pat_)[A-Za-z0-9_]{22,}")),
    # RunPod: rpa_ for keys made since its scoped keys; legacy keys have no prefix (the next rule's job).
    Rule("runpod", re.compile(_BOUNDARY + r"(?P<shown>rpa_)[A-Za-z0-9]{20,}")),
    # Any key, in any format, pasted beside its variable's name: a value of 20 or more key characters that
    # includes a digit. The digit keeps placeholders such as `your_api_key_here` from matching.
    Rule(
        "assignment",
        re.compile(
            _BOUNDARY
            + r"(?P<shown>(?:"
            + "|".join(_KEY_VARIABLES)
            + r"))[\"']?\s*[=:]\s*[\"']?(?=[A-Za-z0-9_-]*[0-9])[A-Za-z0-9_-]{20,}",
            re.IGNORECASE,
        ),
    ),
)


@dataclass(frozen=True)
class Finding:
    """A key found. ``shown`` is the safe part only: a prefix or a variable name, never the key."""

    location: str
    line: int
    rule: str
    shown: str

    def report(self) -> str:
        return f"KEY FOUND [{self.rule}] {self.location}:{self.line}: {self.shown}[redacted]"


@dataclass
class Result:
    """What one run scanned and found."""

    findings: list[Finding]
    scanned: int
    skipped_binary: list[str]


class KeyCheckError(Exception):
    """The check could not run. Never treated as a pass."""


def scan_text(text: str, location: str) -> list[Finding]:
    """Every match of every rule in ``text``, in order of position."""
    found: list[tuple[int, Finding]] = []
    for rule in RULES:
        for match in rule.pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            found.append((match.start(), Finding(location, line, rule.name, match.group("shown"))))
    found.sort(key=lambda pair: pair[0])
    return [finding for _, finding in found]


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:_BINARY_SNIFF_BYTES]


def _scan_bytes(data: bytes, location: str, result: Result) -> None:
    if is_binary(data):
        result.skipped_binary.append(location)
        return
    result.scanned += 1
    result.findings.extend(scan_text(data.decode("utf-8", errors="replace"), location))


def _git(repo: Path, args: Sequence[str], stdin: bytes | None = None) -> bytes:
    try:
        completed = subprocess.run(
            ["git", *args], cwd=repo, input=stdin, capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise KeyCheckError("git is not installed") from error
    if completed.returncode != 0:
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        raise KeyCheckError(f"git {' '.join(args)} failed: {stderr}")
    return completed.stdout


def _nul_separated(data: bytes) -> list[str]:
    return [item.decode("utf-8", errors="surrogateescape") for item in data.split(b"\x00") if item]


def scan_staged(repo: Path) -> Result:
    """The staged content of every added, copied, modified or renamed path, read from the index."""
    result = Result([], 0, [])
    paths = _nul_separated(
        _git(repo, ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"])
    )
    for path in paths:
        # A file name can carry a key too.
        result.findings.extend(scan_text(path, f"path {path}"))
        _scan_bytes(_git(repo, ["cat-file", "blob", f":{path}"]), path, result)
    return result


def scan_message(message_file: Path) -> Result:
    result = Result([], 0, [])
    try:
        data = message_file.read_bytes()
    except OSError as error:
        raise KeyCheckError(
            f"cannot read the commit message file {message_file}: {error}"
        ) from error
    _scan_bytes(data, "commit message", result)
    return result


def scan_tracked(repo: Path) -> Result:
    """Every file ``git ls-files`` lists (tracked or staged), read from the working tree."""
    result = Result([], 0, [])
    for path in _nul_separated(_git(repo, ["ls-files", "-z"])):
        result.findings.extend(scan_text(path, f"path {path}"))
        file = repo / path
        if not file.is_file():
            # Deleted in the working tree but not yet staged; `staged` and `history` cover its content.
            continue
        _scan_bytes(file.read_bytes(), path, result)
    return result


def _history_objects(repo: Path) -> list[tuple[str, str]]:
    """(object id, path or "") for every object reachable from any ref, each object once."""
    seen: dict[str, str] = {}
    for line in (
        _git(repo, ["rev-list", "--objects", "--all"])
        .decode("utf-8", "surrogateescape")
        .splitlines()
    ):
        object_id, _, path = line.partition(" ")
        if object_id and object_id not in seen:
            seen[object_id] = path
    # Annotated tags are not listed by rev-list's object walk as tag objects in every case; add them.
    for line in (
        _git(repo, ["for-each-ref", "--format=%(objectname) %(objecttype)", "refs/tags"])
        .decode()
        .splitlines()
    ):
        object_id, _, object_type = line.partition(" ")
        if object_type == "tag" and object_id not in seen:
            seen[object_id] = ""
    return list(seen.items())


def _read_batch(repo: Path, object_ids: Iterable[str]) -> Iterator[tuple[str, str, bytes]]:
    """(object id, type, content) for each id, through one `git cat-file --batch`."""
    ids = list(object_ids)
    if not ids:
        return
    output = _git(repo, ["cat-file", "--batch"], stdin=("\n".join(ids) + "\n").encode())
    position = 0
    for _ in ids:
        header_end = output.index(b"\n", position)
        header = output[position:header_end].decode()
        parts = header.split(" ")
        if len(parts) != 3:
            raise KeyCheckError(f"unexpected `git cat-file` header: {header}")
        object_id, object_type, size_text = parts
        start = header_end + 1
        end = start + int(size_text)
        yield object_id, object_type, output[start:end]
        position = end + 1  # cat-file follows each object's content with a newline


def scan_history(repo: Path) -> Result:
    """Every version of every file, every commit message and every annotated tag message, from any ref."""
    result = Result([], 0, [])
    objects = _history_objects(repo)
    paths = dict(objects)
    for object_id, object_type, content in _read_batch(repo, (oid for oid, _ in objects)):
        short = object_id[:10]
        if object_type == "blob":
            path = paths.get(object_id, "")
            _scan_bytes(content, f"blob {short} ({path})" if path else f"blob {short}", result)
        elif object_type in ("commit", "tag"):
            _scan_bytes(content, f"{object_type} {short}", result)
        # Trees hold only names and ids; the names are scanned as each blob's path below.
    for object_id, path in objects:
        if path:
            result.findings.extend(scan_text(path, f"path {path} (object {object_id[:10]})"))
    return result


def _repo_root(start: Path) -> Path:
    return Path(_git(start, ["rev-parse", "--show-toplevel"]).decode().strip())


def run(mode: str, message_file: Path | None = None, cwd: Path | None = None) -> Result:
    if mode == "message":
        if message_file is None:
            raise KeyCheckError("the message mode needs the commit message file")
        return scan_message(message_file)
    repo = _repo_root(cwd or Path.cwd())
    if mode == "staged":
        return scan_staged(repo)
    if mode == "tracked":
        return scan_tracked(repo)
    if mode == "history":
        return scan_history(repo)
    raise KeyCheckError(f"unknown mode: {mode}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.keycheck",
        description="Refuse API keys before they reach the public repo.",
    )
    parser.add_argument("mode", choices=["staged", "message", "tracked", "history"])
    parser.add_argument(
        "message_file", nargs="?", type=Path, help="the commit message file (message mode)"
    )
    args = parser.parse_args(argv)
    try:
        result = run(args.mode, args.message_file)
    except KeyCheckError as error:
        print(f"key check ({args.mode}) COULD NOT RUN, so it refuses: {error}", file=sys.stderr)
        return EXIT_ERROR
    for location in result.skipped_binary:
        print(f"key check ({args.mode}): skipped binary {location}")
    if result.findings:
        for finding in result.findings:
            print(finding.report(), file=sys.stderr)
        print(
            f"key check ({args.mode}): {len(result.findings)} key(s) found. Nothing may be committed or pushed "
            "with a key in it. Remove it, and if it was real, revoke it at the provider now: a key that "
            "reached a commit must be treated as exposed.",
            file=sys.stderr,
        )
        return EXIT_FOUND
    print(f"key check ({args.mode}): clean, {result.scanned} scanned")
    return EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
