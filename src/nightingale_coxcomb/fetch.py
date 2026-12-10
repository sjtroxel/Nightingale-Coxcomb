"""The pinned fetch: download the benchmark's inputs, and prove each one is the exact file the study names.

Every input is listed in ``benchmark/inputs/manifest.toml`` with a URL that names a commit or revision, never
a branch (one source, ``nih-ftp``, has no commits to name: see below), and with facts each download must match
(Phase 0 IMPLEMENTATION doc, §6):

- ``bytes``: the size;
- ``git_blob``: git's own hash of the file (SHA-1 over ``blob <size>\\0`` and the bytes), where the source
  publishes one. It was read from the source's tree before any download, so a match proves the bytes are
  exactly what the pinned commit holds;
- ``sha256``: the hash the project uses everywhere else.

**A source with no pin** (*added 2026-12-09, Phase 2 IMPLEMENTATION doc §5.1*): NIH's FTP folder has no
commits or revisions, so ``nih-ftp``'s URL is a fixed path under its prefix. Its file is anchored by ``bytes``
and ``sha256`` (trusted on first use: the first download's hash, taken the day it was downloaded) and by
``last_modified``, a recorded outside anchor (the server's ``Last-Modified`` at that download, as an RFC 3339
UTC string). ``last_modified`` is **required for a pinless source and refused for a pinned one** (a commit
pins those). It is **not checked against the server** at a later download: the recorded ``sha256`` already
pins the bytes exactly, so a changed file fails on its hash whatever its date says.

**Files fetched on request** (*same date*): an entry with ``on_request = true`` is skipped by a plain
``fetch``, which says so and prints the command that fetches it (``fetch --only <id>``), and is fetched or
verified by ``--only``. The 1.17 GB trial file is one, so ``make fetch`` stays a minute's work.

A download goes to ``<dest>.part``, is checked, and only then is renamed into place; a failed check deletes
the ``.part`` file and stops. A file already present is verified and never downloaded over: a mismatch fails
and names it. Downloads land in ``benchmark/inputs/raw/``, which git ignores.

**The test set rule** (``docs/planning/05`` §2): this module hashes NIH's files, the SIGIR test patients and
the physicians' labels among them. It never parses or prints their contents, and it sends nothing to any
model.

Modes (``python -m nightingale_coxcomb.fetch <mode>``):

- ``fetch``: verify what is present, download what is missing (``make fetch``; the one target that uses the
  network). ``--only <id>`` (repeatable; *added 2026-12-08, Phase 1.5*) limits it to the named inputs, so CI
  fetches the 176 KB label file and nothing else; an ID not in the manifest is an error. Entries marked
  ``on_request`` are skipped unless named.
- ``check``: the manifest is well formed and pinned (``make manifest-check``; offline, never downloads).

Exit codes: 0 every file matches, or the manifest is good; 1 a check failed; 2 the fetch could not run (a
network error, an unreadable manifest). Standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import re
import sys
import tomllib
import urllib.request
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

EXIT_OK = 0
EXIT_MISMATCH = 1
EXIT_ERROR = 2

MANIFEST = Path("benchmark/inputs/manifest.toml")
RAW = Path("benchmark/inputs/raw")

USER_AGENT = "nightingale-coxcomb-fetch"
TIMEOUT_SECONDS = 120.0
CHUNK_BYTES = 1 << 20

# Each source's URL prefix and the [pins] key of its pin (a 40-character commit or revision, which follows the
# prefix directly), or None for a source with no pin: its URL is the prefix and the file's path.
SOURCES: dict[str, tuple[str, str | None]] = {
    "nih-github": ("https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/", "nih_github_commit"),
    "hf-labels": (
        "https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/resolve/",
        "hf_revision",
    ),
    # Punkt's sentence-splitting data, which NIH's pipeline numbers each patient note with (added 2026-12-07,
    # Phase 1 IMPLEMENTATION doc §4).
    "nltk-data": ("https://raw.githubusercontent.com/nltk/nltk_data/", "nltk_data_commit"),
    # NIH's FTP folder: no commits, so no pin. The file is held by `bytes`, `sha256` and a recorded
    # `last_modified` (added 2026-12-09, Phase 2 IMPLEMENTATION doc §5.1).
    "nih-ftp": ("https://ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/", None),
    # The open model's tokenizer, pinned to the revision the export was made from (added 2026-12-09, Phase 2
    # IMPLEMENTATION doc §10.2). A model repo's LFS file has no usable git blob, so it is held by `sha256`.
    "hf-qwen": ("https://huggingface.co/Qwen/Qwen3.5-4B/resolve/", "qwen_revision"),
}
# Sources whose files all have a published git blob id. Hugging Face stores large files in LFS, where the
# git blob is the pointer, not the file, so a blob id is optional there.
BLOB_REQUIRED = {"nih-github", "nltk-data"}
REQUIRED_FIELDS = ("id", "source", "url", "dest", "bytes", "sha256")
OPTIONAL_FIELDS = ("git_blob", "last_modified", "on_request")
BRANCH_NAMES = ("main", "master", "HEAD", "refs")

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_RFC3339_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

# Takes (url, timeout in seconds) and yields the body in chunks. Tests pass a fake: they never use the
# network.
Opener = Callable[[str, float], Iterator[bytes]]


class ManifestError(Exception):
    """The manifest is malformed or not pinned."""


class CheckFailed(Exception):
    """A file does not match the manifest."""


@dataclass(frozen=True)
class Entry:
    id: str
    source: str
    url: str
    dest: str
    bytes: int
    sha256: str
    git_blob: str | None
    # A pinless source's recorded outside anchor (an RFC 3339 UTC string); None for a pinned source.
    last_modified: str | None = None
    # Skipped by a plain `fetch`; fetched or verified by `fetch --only <id>`.
    on_request: bool = False


# --- the manifest ------------------------------------------------------------


def _string(table: dict[str, Any], key: str, where: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise ManifestError(f"{where}: `{key}` must be a non-empty string")
    return value


def _rfc3339_utc(value: object, where: str) -> str:
    """``2024-05-28T11:14:46Z``: a real date and time, UTC, with the ``Z`` (a TOML date is not a string)."""
    if not isinstance(value, str) or not _RFC3339_UTC.fullmatch(value):
        raise ManifestError(
            f"{where}: `last_modified` must be an RFC 3339 UTC string like 2024-05-28T11:14:46Z"
        )
    try:
        datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise ManifestError(f"{where}: `last_modified` is not a real date and time") from error
    return value


def parse_manifest(text: str) -> list[Entry]:
    """Parse and check the manifest. Raises ManifestError naming the first problem found."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ManifestError(f"not valid TOML: {error}") from error
    pins = data.get("pins")
    if not isinstance(pins, dict):
        raise ManifestError("missing the [pins] table")
    for _, pin_key in SOURCES.values():
        if pin_key is None:
            continue
        pin = pins.get(pin_key)
        if not isinstance(pin, str) or not _HEX40.fullmatch(pin):
            raise ManifestError(f"[pins] `{pin_key}` must be a 40-character commit or revision id")
    files = data.get("file")
    if not isinstance(files, list) or not files:
        raise ManifestError("no [[file]] tables")

    entries: list[Entry] = []
    for number, table in enumerate(files, start=1):
        where = f"[[file]] #{number}"
        if not isinstance(table, dict):
            raise ManifestError(f"{where}: not a table")
        unknown = set(table) - {*REQUIRED_FIELDS, *OPTIONAL_FIELDS}
        if unknown:
            raise ManifestError(f"{where}: unknown field(s) {sorted(unknown)}")
        for key in REQUIRED_FIELDS:
            if key not in table:
                raise ManifestError(f"{where}: missing `{key}`")
        file_id = _string(table, "id", where)
        where = f"{where} ({file_id})"
        source = _string(table, "source", where)
        if source not in SOURCES:
            raise ManifestError(f"{where}: unknown source {source!r}")
        url = _string(table, "url", where)
        dest = _string(table, "dest", where)
        size = table["bytes"]
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            raise ManifestError(f"{where}: `bytes` must be a positive integer")
        sha256 = _string(table, "sha256", where)
        if not _HEX64.fullmatch(sha256):
            raise ManifestError(f"{where}: `sha256` must be 64 lowercase hex characters")
        git_blob = table.get("git_blob")
        if git_blob is None:
            if source in BLOB_REQUIRED:
                raise ManifestError(f"{where}: `git_blob` is required for {source}")
        elif not isinstance(git_blob, str) or not _HEX40.fullmatch(git_blob):
            raise ManifestError(f"{where}: `git_blob` must be 40 lowercase hex characters")

        prefix, pin_key = SOURCES[source]
        last_modified = table.get("last_modified")
        if pin_key is None:
            if last_modified is None:
                raise ManifestError(
                    f"{where}: `last_modified` is required for {source} (it has no commit to pin it)"
                )
            last_modified = _rfc3339_utc(last_modified, where)
        elif last_modified is not None:
            raise ManifestError(
                f"{where}: `last_modified` is refused for {source}: its pinned commit already fixes the file"
            )
        on_request = table.get("on_request", False)
        if not isinstance(on_request, bool):
            raise ManifestError(f"{where}: `on_request` must be true or false")

        # The pin: the URL is the source's prefix, its pinned commit, then the file's path in that commit.
        # A pinless source has the prefix, then the path.
        if pin_key is None:
            pinned = prefix
            if not url.startswith(pinned):
                raise ManifestError(f"{where}: the URL must start with {pinned}")
        else:
            pinned = prefix + pins[pin_key] + "/"
            if not url.startswith(pinned):
                raise ManifestError(
                    f"{where}: the URL must start with {pinned} (the pinned {pin_key}), not a branch"
                )
        repo_path = url[len(pinned) :]
        segments = repo_path.split("/")
        if any(segment in BRANCH_NAMES for segment in segments) or "?" in repo_path:
            raise ManifestError(f"{where}: the URL names a branch or carries a query")
        # The destination mirrors the source: <source>/<path in the pinned commit>.
        pure = PurePosixPath(dest)
        if pure.is_absolute() or ".." in pure.parts or dest != f"{source}/{repo_path}":
            raise ManifestError(f"{where}: `dest` must be {source}/{repo_path}")
        entries.append(
            Entry(file_id, source, url, dest, size, sha256, git_blob, last_modified, on_request)
        )

    for field in ("id", "dest"):
        values = [getattr(entry, field) for entry in entries]
        duplicates = sorted({value for value in values if values.count(value) > 1})
        if duplicates:
            raise ManifestError(f"duplicate `{field}`: {duplicates}")
    return entries


def load_manifest(path: Path) -> list[Entry]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ManifestError(f"cannot read {path}: {error}") from error
    return parse_manifest(text)


# --- hashing -----------------------------------------------------------------


@dataclass(frozen=True)
class Digests:
    bytes: int
    git_blob: str
    sha256: str


def digests(path: Path) -> Digests:
    """The size, git blob id and SHA-256 of a file, read once in chunks (one input is 46 MB)."""
    size = path.stat().st_size
    blob = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_BYTES):
            blob.update(chunk)
            sha.update(chunk)
    return Digests(size, blob.hexdigest(), sha.hexdigest())


def mismatch(entry: Entry, found: Digests) -> str | None:
    """Which check fails, with expected and found values (hashes only, never content); None if all pass."""
    if found.bytes != entry.bytes:
        return f"size: expected {entry.bytes:,} bytes, found {found.bytes:,}"
    if entry.git_blob is not None and found.git_blob != entry.git_blob:
        return f"git blob id: expected {entry.git_blob}, found {found.git_blob}"
    if found.sha256 != entry.sha256:
        return f"SHA-256: expected {entry.sha256}, found {found.sha256}"
    return None


# --- the fetch ---------------------------------------------------------------


def fetch_command(entry: Entry) -> str:
    """The command that fetches this input: ``make fetch``, or ``fetch --only <id>`` for one on request."""
    if entry.on_request:
        return f"`uv run --no-sync python -m nightingale_coxcomb.fetch fetch --only {entry.id}`"
    return "`make fetch`"


def _urlopen(url: str, timeout: float) -> Iterator[bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        while chunk := response.read(CHUNK_BYTES):
            yield chunk


def _download(entry: Entry, part: Path, opener: Opener) -> str | None:
    """Write the body to ``part``. Stops early, returning the problem, if it runs past the expected size."""
    written = 0
    with part.open("wb") as handle:
        for chunk in opener(entry.url, TIMEOUT_SECONDS):
            written += len(chunk)
            if written > entry.bytes:
                return f"size: ran past the expected {entry.bytes:,} bytes"
            handle.write(chunk)
    return None


def fetch_one(entry: Entry, raw: Path, opener: Opener) -> str:
    """Verify or download one file. Returns "ok" or "downloaded"; raises CheckFailed or OSError."""
    target = raw / entry.dest
    if target.exists():
        if not target.is_file():
            raise CheckFailed(f"{target} exists and is not a file")
        problem = mismatch(entry, digests(target))
        if problem:
            raise CheckFailed(
                f"{entry.dest} does not match the manifest ({problem}). It was not overwritten: "
                f"delete it and run {fetch_command(entry)} again if this is expected."
            )
        return "ok"
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    try:
        problem = _download(entry, part, opener) or mismatch(entry, digests(part))
        if problem:
            raise CheckFailed(f"{entry.dest}: the download failed its check ({problem})")
        part.replace(target)
    except BaseException:
        # A failed check, a network error or an interrupt: no partial or unverified file is left behind.
        part.unlink(missing_ok=True)
        raise
    return "downloaded"


def read_verified(file_id: str, manifest: Path = MANIFEST, raw: Path = RAW) -> tuple[bytes, Entry]:
    """An input's bytes, read once and checked against its manifest entry before they are returned.

    *Added 2026-12-07 (Phase 1):* the request builder and the sentence splitter parse exactly the bytes that
    were hashed, so a file cannot change between its check and its use. Raises CheckFailed if the file is
    missing or does not match, naming ``make fetch`` (or ``fetch --only <id>`` for an input on request);
    ManifestError if the id is not in the manifest.

    *Changed 2026-12-09 (Phase 2):* the hashes are taken over the body without building a copy of it
    (``b"blob <size>\\0" + body`` would hold a second 1.17 GB for the trial file); the values are the same.
    """
    entries = {entry.id: entry for entry in load_manifest(manifest)}
    if file_id not in entries:
        raise ManifestError(f"no input with id {file_id!r} in {manifest}")
    entry = entries[file_id]
    path = raw / entry.dest
    try:
        body = path.read_bytes()
    except FileNotFoundError as error:
        raise CheckFailed(f"{entry.dest} is missing: run {fetch_command(entry)}") from error
    size = len(body)
    blob = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
    blob.update(body)
    problem = mismatch(entry, Digests(size, blob.hexdigest(), hashlib.sha256(body).hexdigest()))
    if problem:
        raise CheckFailed(f"{entry.dest} does not match the manifest ({problem})")
    return body, entry


def run_fetch(
    manifest: Path, raw: Path, opener: Opener = _urlopen, only: Sequence[str] = ()
) -> int:
    try:
        entries = load_manifest(manifest)
    except ManifestError as error:
        print(f"fetch COULD NOT RUN: the manifest is bad: {error}", file=sys.stderr)
        return EXIT_ERROR
    if only:
        known = {entry.id for entry in entries}
        unknown = sorted(set(only) - known)
        if unknown:
            print(f"fetch COULD NOT RUN: no input with id {unknown} in {manifest}", file=sys.stderr)
            return EXIT_ERROR
        entries = [entry for entry in entries if entry.id in set(only)]
    skipped: list[Entry] = []
    if not only:
        # A file on request is fetched by name only: a plain fetch says so and moves on (added 2026-12-09).
        skipped = [entry for entry in entries if entry.on_request]
        entries = [entry for entry in entries if not entry.on_request]
    counts = {"ok": 0, "downloaded": 0}
    for entry in skipped:
        print(
            f"  {'skipped':<10} {entry.dest} ({entry.bytes:,} bytes, on request): "
            f"{fetch_command(entry)} fetches it"
        )
    for entry in entries:
        try:
            outcome = fetch_one(entry, raw, opener)
        except CheckFailed as error:
            print(f"fetch FAILED: {error}", file=sys.stderr)
            return EXIT_MISMATCH
        except OSError as error:
            # Network errors (URLError, HTTPError, timeouts) and disk errors are OSErrors.
            print(f"fetch COULD NOT RUN: {entry.dest}: {error}", file=sys.stderr)
            return EXIT_ERROR
        counts[outcome] += 1
        print(f"  {outcome:<10} {entry.dest} ({entry.bytes:,} bytes)")
    print(
        f"fetch: {len(entries)} files{' (--only)' if only else ''}, all checksums match "
        f"({counts['downloaded']} downloaded, {counts['ok']} already present)"
        + (f"; {len(skipped)} skipped, on request" if skipped else "")
    )
    return EXIT_OK


def run_check(manifest: Path) -> int:
    try:
        entries = load_manifest(manifest)
    except ManifestError as error:
        print(f"manifest-check FAILED: {error}", file=sys.stderr)
        return EXIT_MISMATCH
    total = sum(entry.bytes for entry in entries)
    on_request = sum(entry.on_request for entry in entries)
    print(
        f"manifest-check: {len(entries)} files, all pinned, {total:,} bytes in all"
        + (f" ({on_request} on request)" if on_request else "")
    )
    return EXIT_OK


def main(argv: Sequence[str] | None = None, opener: Opener = _urlopen) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.fetch",
        description="Download the benchmark's pinned inputs and verify every checksum.",
    )
    parser.add_argument("mode", choices=["fetch", "check"])
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="ID",
        help="fetch only this input (repeatable); fetch mode only",
    )
    args = parser.parse_args(argv)
    if args.mode == "check":
        if args.only:
            parser.error("--only applies to fetch mode only")
        return run_check(args.manifest)
    return run_fetch(args.manifest, args.raw, opener, args.only)


if __name__ == "__main__":
    sys.exit(main())
