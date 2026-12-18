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
4. no tracked file differs from ``HEAD``, so the commit every reply records is the code that ran, **with one
   exception** (*added 2026-12-15, Phase 3 IMPLEMENTATION doc D6, his*): ``docs/spend-ledger.csv`` may differ
   if ``HEAD``'s copy is a byte-for-byte prefix of the file on disk, i.e. rows were only appended (a charge
   at collect, a Console reading at submit). It is read by the spend checks, never by a request, and without
   the exception every Batch after the first would need a commit of one ledger row;
5. for ``base``, Ollama's version and the model's digest, read live, equal the lock's. Neither endpoint runs a
   model. An Ollama that cannot be read fails the check.

On success it returns the SHA-256 of ``lock.json``'s bytes, which Phase 3 writes into each official reply's
``lock_sha256``.

**Phase 4 Part 2 (IMPLEMENTATION doc §5.1; Part 2's step 2 prompt)** adds the arms ``teacher`` and
``fine``. Check 1 also wants every arm-5 stage lock the arm needs (``teacher``: stages 1 and 2; ``fine``:
1, 2 and 3) to exist, to be committed in ``HEAD`` and to match the tree. Check 3 for ``teacher``: the
settings it would send are stage 1's ``[teacher.settings]``, and those are the base arm's in
``eval-v1.toml`` (every one); for ``fine``: ``[local]``'s, every one, with the model ``FINE_MODEL``. Check
5 reads live: ``teacher`` through the tunnel (``TEACHER_HOST``), the version stage 1 names and the digest
stage 2 names; ``fine`` at ``[local].host``, the lock's version and the digest stage 3 names.
``addendum_lock_sha256`` is what a Part 2 run writes into each reply beside ``lock.json``'s hash. The four
Phase 3 arms' checks and messages are what they were.

**``check_tag_checkout``** (§10.3) was to be what official scoring calls first: ``HEAD`` is the tag's
commit, no tracked file differs, the lock is in that commit and the frozen files match it. *Superseded
2026-12-15 (Phase 3 IMPLEMENTATION doc D2, his; the deviations log, entry 2):* the tag holds no code that
reads a run folder, so the scoring calls **``check_scoring``** instead: the lock committed and matching, the
tree clean (check 4, with its ledger exception), and the scoring lock (``benchmark/lock-scoring.json``)
committed and matching ``assemble.py``. ``check_scoring_lock`` is that last part alone, which every official
send also requires.

The other half of the gate, a test patient refused before any client, key prompt or backend is built, is
``backends.check_calls``, which every development command runs right after it builds its calls; the official
dry run runs ``backends.check_official_calls`` instead. Run code, not frozen: the tests pin what it refuses.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from functools import partial
from pathlib import Path

from nightingale_coxcomb.arm5 import addendum, lock_arm5
from nightingale_coxcomb.run import backends, eval_settings, lock, lock_scoring
from nightingale_coxcomb.run.records import AnthropicSettings, OllamaSettings

LOCK = lock.LOCK
TAG = "eval-v1"
LEDGER = "docs/spend-ledger.csv"  # check 4's one exception (D6)
NO_LOCK = "no lock: `eval-v1` is not tagged (Phase 2.5)"
PHASE3_ARMS = ("haiku", "sonnet", "opus", "base")
PART2_ARMS = ("teacher", "fine")
LOCAL_ARMS = ("base", *PART2_ARMS)  # the arms sent to an Ollama
ARMS = (*PHASE3_ARMS, *PART2_ARMS)
# Phase 4 Part 2: the teacher's pod is reached through `ssh -N -L 11435:127.0.0.1:11434` (Part 1 §7.3), so its
# host is this machine; arm 5's model is the name `ollama create` gives the exported GGUF.
TEACHER_HOST = "http://127.0.0.1:11435"
FINE_MODEL = "nc-qwen3.5-4b-fine"
# The stage whose lock is the highest one an arm needs: its hash goes into every reply (provenance).
ADDENDUM_STAGE = {"teacher": 2, "fine": 3}

IdentityReader = Callable[[str, str], backends.OllamaIdentity]  # (host, model)
read_ollama: IdentityReader = partial(backends.read_identity, backends.urllib_http)


class GateClosed(Exception):
    """The official gate refused. Nothing was sent."""


def _refusal(command: str, failures: list[str]) -> GateClosed:
    return GateClosed("\n".join(f"{command} refused: {line}" for line in failures))


def request_settings(
    arm: str, settings: eval_settings.EvalSettings, root: Path | None = None
) -> AnthropicSettings | OllamaSettings:
    """What an official arm sends under ``eval-v1.toml``: the settings its request bodies are built from.

    ``root`` is needed for ``teacher`` alone (stage 1's ``[teacher.settings]`` is read from the checkout); a
    ``teacher`` asked for without one is refused, never guessed.
    """
    if arm not in ARMS:
        raise GateClosed(f"official refused: the lock names no arm {arm!r}")
    if arm == "teacher":
        if root is None:
            raise GateClosed(
                "official refused: the teacher's settings are stage 1's; a checkout is needed"
            )
        try:
            stage1 = addendum.load_stage1(root)
        except addendum.AddendumError as error:
            raise GateClosed(
                f"official refused: the teacher's settings cannot be read: {error}"
            ) from error
        sampling = stage1.teacher.settings
        return OllamaSettings(
            host=TEACHER_HOST,
            model=stage1.teacher.model,
            num_ctx=sampling.num_ctx,
            num_predict=sampling.num_predict,
            seed=sampling.seed,
            top_k=sampling.top_k,
            top_p=sampling.top_p,
            presence_penalty=sampling.presence_penalty,
            think=sampling.think,
        )
    if arm in ("base", "fine"):
        local = settings.local
        return OllamaSettings(
            host=local.host,
            model=local.base_model if arm == "base" else FINE_MODEL,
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


# The sampling values the teacher and arm 5 share with the base arm, every one (§5.1's "the base arm's").
_SAMPLING = ("num_ctx", "num_predict", "seed", "top_k", "top_p", "presence_penalty", "think")


def _part2_failures(
    arm: str, root: Path, settings: eval_settings.EvalSettings, sent: OllamaSettings
) -> list[str]:
    """Check 3 for ``teacher`` and ``fine``. Each line is ``(what differs, found, expected)``.

    ``teacher``: what would be sent equals stage 1's ``[teacher.settings]`` and model, and stage 1's sampling
    values and Ollama version equal ``eval-v1.toml``'s (the base arm's, every one). ``fine``: what would be
    sent is ``[local]``'s, every value, with the model ``FINE_MODEL``.
    """
    local = settings.local
    pairs: list[tuple[str, object, object]] = []
    if arm == "teacher":
        try:
            stage1 = addendum.load_stage1(root)
        except addendum.AddendumError as error:
            return [f"the settings for teacher cannot be read: {error}"]
        stated = stage1.teacher.settings
        pairs.append(("the model it would send", sent.model, stage1.teacher.model))
        pairs.append(("the host it would send to", sent.host, TEACHER_HOST))
        pairs += [
            (f"{name} it would send", getattr(sent, name), getattr(stated, name))
            for name in _SAMPLING
        ]
        pairs += [
            (
                f"stage 1's {name} against the base arm's",
                getattr(stated, name),
                getattr(local, name),
            )
            for name in _SAMPLING
        ]
        pairs.append(
            (
                "stage 1's Ollama version against the base arm's",
                stage1.teacher.ollama_version,
                local.ollama_version,
            )
        )
    else:
        pairs.append(("the model it would send", sent.model, FINE_MODEL))
        pairs.append(("the host it would send to", sent.host, local.host))
        pairs += [
            (
                f"{name} it would send against the base arm's",
                getattr(sent, name),
                getattr(local, name),
            )
            for name in _SAMPLING
        ]
    return [
        f"{arm}: {what} differs: {mine!r}, expected {theirs!r}"
        for what, mine, theirs in pairs
        if mine != theirs
    ]


def _arm_failures(arm: str, root: Path, locked: lock.LockFile) -> list[str]:
    """Check 3."""
    if arm not in ARMS:
        return [f"the lock names no arm {arm!r}"]
    try:
        settings = eval_settings.load_eval_settings(root / lock.SETTINGS)
        sent = request_settings(arm, settings, root)
    except (eval_settings.EvalSettingsError, ValueError, GateClosed) as error:
        return [f"the settings for {arm} cannot be read: {error}"]
    pairs: list[tuple[str, object, object]]
    if arm in PART2_ARMS:
        assert isinstance(sent, OllamaSettings)
        failures = _part2_failures(arm, root, settings, sent)
        if arm == "fine" and settings.local.ollama_version != locked.local.ollama_version:
            failures.append(
                f"fine's Ollama version differs from eval-v1: {settings.local.ollama_version!r}, "
                f"the lock has {locked.local.ollama_version!r}"
            )
        return failures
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


def stages_needed(arm: str) -> range:
    """The arm-5 stages whose locks an arm needs: none, 1 and 2 (``teacher``), or 1, 2 and 3 (``fine``)."""
    return range(1, ADDENDUM_STAGE.get(arm, 0) + 1)


def _stage_lock_failures(arm: str, root: Path) -> list[str]:
    """Part of check 1 for ``teacher`` and ``fine``: every stage lock the arm needs exists, is committed in
    ``HEAD`` and matches the tree (``lock_arm5.differences``). Each failure is named."""
    failures: list[str] = []
    for stage in stages_needed(arm):
        try:
            path = lock_arm5.current(root, stage)
            if path is None:
                failures.append(f"stage {stage}'s arm-5 lock does not exist (needed by {arm})")
                continue
            if not lock.committed_in_head(root, path.as_posix()):
                failures.append(f"{path.as_posix()} is not committed in HEAD")
            failures += [
                f"{path.name}: {found}"
                for found in lock_arm5.differences(root, stage, lock_arm5.load(root / path))
            ]
        except lock_arm5.LockArm5Error as error:
            failures.append(f"stage {stage}'s arm-5 lock cannot be read: {error}")
    return failures


def addendum_lock_sha256(arm: str, root: Path) -> str | None:
    """The SHA-256 of the bytes of the highest stage lock ``arm`` needs (stage 2's for ``teacher``, stage 3's
    for ``fine``); ``None`` for the four Phase 3 arms. A lock that is missing is refused, never ``None``."""
    stage = ADDENDUM_STAGE.get(arm)
    if stage is None:
        return None
    try:
        path = lock_arm5.current(root, stage)
        if path is None:
            raise GateClosed(f"official refused: stage {stage}'s arm-5 lock does not exist")
        return hashlib.sha256((root / path).read_bytes()).hexdigest()
    except (lock_arm5.LockArm5Error, OSError) as error:
        raise GateClosed(
            f"official refused: stage {stage}'s arm-5 lock cannot be read: {error}"
        ) from error


def _lock_not_committed(root: Path, lock_path: Path) -> list[str]:
    """Part of check 1: an untracked lock would pass the clean-tree check without being in HEAD."""
    if lock.committed_in_head(root, lock_path.as_posix()):
        return []
    return [f"{lock_path.as_posix()} is not committed in HEAD"]


def ledger_only_appended(root: Path) -> bool:
    """Whether ``HEAD``'s ledger is a byte-for-byte prefix of the ledger on disk (rows only appended)."""
    before = lock.head_bytes(root, LEDGER)
    try:
        now = (root / LEDGER).read_bytes()
    except OSError:
        return False
    return before is not None and now.startswith(before)


def _tree_failures(root: Path) -> list[str]:
    """Check 4, with D6's one exception: the ledger, if rows were only appended."""
    try:
        entries = lock.status_entries(root, "--untracked-files=no")
    except lock.LockError as error:
        return [str(error)]
    failures: list[str] = []
    for entry in entries:
        path = entry[3:]
        if path == LEDGER and "D" not in entry[:2] and ledger_only_appended(root):
            continue
        failures.append(f"a tracked file differs from HEAD: {path}")
    return failures


def _ollama_failures(
    root: Path, locked: lock.LockFile, reader: IdentityReader, arm: str = "base"
) -> list[str]:
    """Check 5, read from the running server.

    ``base``: ``[local].host``, the lock's model, version and digest. ``teacher``: ``TEACHER_HOST`` (the
    tunnel), stage 1's version, stage 2's digest. ``fine``: ``[local].host``, the lock's version, stage 3's
    digest.
    """
    try:
        local = eval_settings.load_eval_settings(root / lock.SETTINGS).local
        if arm == "teacher":
            stage1, stage2 = addendum.load_stage1(root), addendum.load_stage2(root)
            host, model = TEACHER_HOST, stage1.teacher.model
            version, digest = stage1.teacher.ollama_version, stage2.teacher.ollama_manifest_digest
            source = "the teacher's addendum"
        elif arm == "fine":
            stage3 = addendum.load(3, root)
            assert isinstance(stage3, addendum.Stage3)
            host, model = local.host, FINE_MODEL
            version, digest = locked.local.ollama_version, stage3.ollama_manifest_digest
            source = "arm 5's addendum"
        else:
            host, model = local.host, locked.local.base_model
            version, digest = locked.local.ollama_version, locked.local.base_digest
            source = "eval-v1"
        identity = reader(host, model)
    except (
        eval_settings.EvalSettingsError,
        addendum.AddendumError,
        backends.RunStopped,
    ) as error:
        return [f"Ollama could not be checked: {error}"]
    failures = []
    if identity.version != version:
        failures.append(
            f"Ollama's version differs from {source}: {identity.version}, the lock has {version}"
        )
    if identity.model_digest != digest:
        failures.append(
            f"the digest of {model} differs from {source}: "
            f"{identity.model_digest}, the lock has {digest}"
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
    failures += _stage_lock_failures(arm, root)
    failures += _tree_failures(root)
    if arm == "base" or arm in PART2_ARMS:
        failures += _ollama_failures(root, locked, reader, arm)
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


def check_scoring_lock(root: Path, command: str = "official") -> None:
    """``GateClosed`` unless the scoring lock exists, is committed in ``HEAD`` and matches (D2)."""
    failures = lock_scoring.check(root)
    if failures:
        raise _refusal(command, failures)


def check_scoring(*, root: Path, lock_path: Path = LOCK) -> str:
    """The reveal's gate (D2): the lock and the scoring lock both committed and matching, the tree clean
    (check 4, with its ledger exception). The lock's SHA-256, or ``GateClosed`` naming every failure."""
    if not (root / lock_path).exists():
        raise GateClosed(NO_LOCK)
    try:
        locked, sha256 = lock.load(root / lock_path)
    except lock.LockError as error:
        raise _refusal("official scoring", [str(error)]) from error
    failures = _lock_not_committed(root, lock_path)
    failures += lock.differences(root, locked)
    failures += _tree_failures(root)
    failures += lock_scoring.check(root)
    if failures:
        raise _refusal("official scoring", failures)
    return sha256
