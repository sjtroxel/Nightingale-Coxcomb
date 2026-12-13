"""The official gate: it opens only for the files, settings and models the lock names (Phase 2.5
IMPLEMENTATION doc §10).

**``check_official``** runs every check, collects every failure and raises **one** ``GateClosed`` naming them
all (Horizon Compact's form). With no lock it says ``NO_LOCK`` and checks nothing else; a lock it cannot
read is refused the same way. The checks:

1. the lock exists, parses, its ``lock_version`` is known, and it is committed in ``HEAD`` (*added
   2026-12-13, Opus's review*: an untracked lock passes check 4, and the commit each reply records would not
   hold it);
2. every frozen file's and set's hash equals the lock's (``lock.differences``, the one hashing code);
3. the arm is one the lock names, and what it would send (``request_settings``, the same object the request
   bodies are built from) equals the lock's model, effort and ``max_tokens``, or model and digest;
4. no tracked file differs from ``HEAD``, so the commit every reply records is the code that ran;
5. for ``base``, Ollama's version and the model's digest, read live, equal the lock's. Neither endpoint runs a
   model. An Ollama that cannot be read fails the check.

On success it returns the SHA-256 of ``lock.json``'s bytes, which Phase 3 writes into each official reply's
``lock_sha256``.

**``check_tag_checkout``** (§10.3) is what official scoring calls first: ``HEAD`` is the tag's commit, no
tracked file differs, the lock is in that commit and the frozen files match it.

The other half of the gate, a test patient refused before any client, key prompt or backend is built, is
``backends.check_calls``, which every development command runs right after it builds its calls; the official
dry run runs ``backends.check_official_calls`` instead. Run code, not frozen: the tests pin what it refuses.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path

from nightingale_coxcomb.run import backends, eval_settings, lock
from nightingale_coxcomb.run.records import AnthropicSettings, OllamaSettings

LOCK = lock.LOCK
TAG = "eval-v1"
NO_LOCK = "no lock: `eval-v1` is not tagged (Phase 2.5)"
ARMS = ("haiku", "sonnet", "opus", "base")

IdentityReader = Callable[[str, str], backends.OllamaIdentity]  # (host, model)
read_ollama: IdentityReader = partial(backends.read_identity, backends.urllib_http)


class GateClosed(Exception):
    """The official gate refused. Nothing was sent."""


def _refusal(command: str, failures: list[str]) -> GateClosed:
    return GateClosed("\n".join(f"{command} refused: {line}" for line in failures))


def request_settings(
    arm: str, settings: eval_settings.EvalSettings
) -> AnthropicSettings | OllamaSettings:
    """What an official arm sends under ``eval-v1.toml``: the settings its request bodies are built from."""
    if arm not in ARMS:
        raise GateClosed(f"official refused: the lock names no arm {arm!r}")
    if arm == "base":
        local = settings.local
        return OllamaSettings(
            host=local.host,
            model=local.base_model,
            num_ctx=local.num_ctx,
            num_predict=local.num_predict,
            seed=local.seed,
            top_k=local.top_k,
            top_p=local.top_p,
            presence_penalty=local.presence_penalty,
            think=local.think,
        )
    claude = settings.claude
    return AnthropicSettings(
        model=claude.models[arm], effort=claude.effort, max_tokens=claude.max_tokens
    )


def _arm_failures(arm: str, root: Path, locked: lock.LockFile) -> list[str]:
    """Check 3."""
    if arm == "fine":
        return ["the arm 'fine' is not in this lock: arm 5 is Phase 4's addendum"]
    if arm not in ARMS:
        return [f"the lock names no arm {arm!r}"]
    try:
        settings = eval_settings.load_eval_settings(root / lock.SETTINGS)
        sent = request_settings(arm, settings)
    except (eval_settings.EvalSettingsError, ValueError) as error:
        return [f"the settings for {arm} cannot be read: {error}"]
    pairs: list[tuple[str, object, object]]
    if isinstance(sent, OllamaSettings):
        pairs = [
            ("model", sent.model, locked.local.base_model),
            ("digest", settings.local.base_digest, locked.local.base_digest),
            ("Ollama version", settings.local.ollama_version, locked.local.ollama_version),
        ]
    else:
        pairs = [
            ("model", sent.model, getattr(locked.claude, arm)),
            ("effort", sent.effort, locked.claude.effort),
            ("max_tokens", sent.max_tokens, locked.claude.max_tokens),
        ]
    return [
        f"{arm}'s {name} differs from eval-v1: {mine!r}, the lock has {theirs!r}"
        for name, mine, theirs in pairs
        if mine != theirs
    ]


def _lock_not_committed(root: Path, lock_path: Path) -> list[str]:
    """Part of check 1: an untracked lock would pass the clean-tree check without being in HEAD."""
    if lock.committed_in_head(root, lock_path.as_posix()):
        return []
    return [f"{lock_path.as_posix()} is not committed in HEAD"]


def _tree_failures(root: Path) -> list[str]:
    """Check 4."""
    try:
        entries = lock.status_entries(root, "--untracked-files=no")
    except lock.LockError as error:
        return [str(error)]
    return [f"a tracked file differs from HEAD: {entry[3:]}" for entry in entries]


def _ollama_failures(root: Path, locked: lock.LockFile, reader: IdentityReader) -> list[str]:
    """Check 5, read from the running server."""
    try:
        host = eval_settings.load_eval_settings(root / lock.SETTINGS).local.host
        identity = reader(host, locked.local.base_model)
    except (eval_settings.EvalSettingsError, backends.RunStopped) as error:
        return [f"Ollama could not be checked: {error}"]
    failures = []
    if identity.version != locked.local.ollama_version:
        failures.append(
            f"Ollama's version differs from eval-v1: {identity.version}, "
            f"the lock has {locked.local.ollama_version}"
        )
    if identity.model_digest != locked.local.base_digest:
        failures.append(
            f"the digest of {locked.local.base_model} differs from eval-v1: "
            f"{identity.model_digest}, the lock has {locked.local.base_digest}"
        )
    return failures


def check_official(
    arm: str, *, root: Path, lock_path: Path = LOCK, reader: IdentityReader = read_ollama
) -> str:
    """Every check for one official arm. The lock's SHA-256, or ``GateClosed`` naming every failure."""
    if not (root / lock_path).exists():
        raise GateClosed(NO_LOCK)
    try:
        locked, sha256 = lock.load(root / lock_path)
    except lock.LockError as error:
        raise _refusal("official", [str(error)]) from error
    failures = _lock_not_committed(root, lock_path)
    failures += lock.differences(root, locked)
    failures += _arm_failures(arm, root, locked)
    failures += _tree_failures(root)
    if arm == "base":
        failures += _ollama_failures(root, locked, reader)
    if failures:
        raise _refusal("official", failures)
    return sha256


def check_tag_checkout(tag: str = TAG, *, root: Path, lock_path: Path = LOCK) -> str:
    """Official scoring only from the tag (§10.3). The lock's SHA-256, or ``GateClosed`` naming every
    failure."""
    failures: list[str] = []
    try:
        head = lock.head_commit(root)
        tagged = lock.git(root, "rev-list", "-n", "1", f"refs/tags/{tag}").strip()
        if head != tagged:
            failures.append(f"HEAD is {head[:12]}, not the commit {tag} points to ({tagged[:12]})")
    except lock.LockError as error:
        failures.append(f"the tag {tag} cannot be read: {error}")
    failures += _tree_failures(root)
    sha256 = ""
    if not (root / lock_path).exists():
        failures.append(NO_LOCK)
    else:
        failures += _lock_not_committed(root, lock_path)
        try:
            locked, sha256 = lock.load(root / lock_path)
            failures += lock.differences(root, locked)
        except lock.LockError as error:
            failures.append(str(error))
    if failures:
        raise _refusal("official scoring", failures)
    return sha256
