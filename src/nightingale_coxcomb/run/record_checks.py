"""The record checks (Phase 3 IMPLEMENTATION doc §11; scope Delivers 8): read-only, before the reveal.

Every official record is checked against the lock, the fixed run set, the ledger and the tag's date, and the
result is a table of checks, each passed or failed with what it found. **It reads provenance, stop reasons,
usage and file names only, never a reply's text, a label or a judgment**, so running it reveals no score.

- **Lock:** every official record's ``lock_sha256`` is ``lock.json``'s, and every commit it names holds frozen
  files that match the lock **and a scoring lock that matches its ``assemble.py`` and names this lock**.
- **Complete:** every run of the fixed set has one record for each of its calls, and no Batch open.
- **Model:** every reply's requested model is its run's; answering models listed; a Claude reply from another
  model named (it is scored "no reply", the deviations log's entry 4); **a probe reply from another model
  fails**.
- **Settings:** every run's pin (``run.json``, ``probe-run.json``) equals what the gate sends for its arm.
- **After the tag:** every official record started after the archive's visit, 2026-12-14T14:42:27Z.
- **Test patients only where they belong:** no file under ``benchmark/runs/dev/`` names or holds ``sigir-``;
  no ``trec-`` file under ``benchmark/runs/official/``.
- **Local identity:** every base-arm and probe reply carries the lock's Ollama version and model digest.
- **Money:** every collected official Batch that billed a reply has one line 2 charge, equal to its replies'
  billed usage **at the prices the Batch recorded at submit**, rounded up to the cent.
- **Records never edited:** ``runs-check`` passes **and no official file is untracked** (runs-check reads git,
  so an uncommitted record would pass it unread).
- **Frozen files:** the tree's frozen files equal the lock.

**Rehearsal mode** (``record-checks --rehearsal``) runs the same checks by the same code over
``official.REHEARSAL_CHECKED`` in ``benchmark/runs/dev/``: its 5 calls and probeable patients, money on
line 1, untracked files looked for in those folders only, and **no scoring lock required** (§16b item 2),
which the Lock row says. It is never the reveal's mode.

Run code, not frozen.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.run import lock, lock_scoring, official, probe, runs_check, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    AnthropicSettings,
    BatchRecord,
    CollectedRecord,
    OllamaSettings,
    RunRecord,
    load,
)

TAG_VISIBLE_UTC = "2026-12-14T14:42:27Z"  # the Software Heritage visit (tag-record.md §5)


@dataclass
class Check:
    name: str
    problems: list[str] = field(default_factory=list)
    found: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems


@dataclass(frozen=True)
class Inputs:
    """What the checks read, handed in so a test builds them in ``tmp_path``."""

    root: Path
    lock_sha256: str
    locked: lock.LockFile
    settings_for: Callable[[str], AnthropicSettings | OllamaSettings]  # arm -> what the gate sends
    test_ids: Sequence[str]  # each run's calls: the 210 test request IDs (the rehearsal: its 5)
    probe_patients: Sequence[str]  # the sampled patients whose notes can be probed
    rows: Sequence[ledger.Row]
    prices: pricing.PriceFile
    frozen_at: Callable[[str], list[str]]  # commit -> its frozen files' differences from the lock
    runs_ok: Callable[[], tuple[int, list[str]]] = field(default=lambda: (0, []))
    scoring_at: Callable[[str], list[str]] = field(
        default=lambda _commit: []
    )  # commit -> its problems
    untracked_official: Callable[[], list[str]] = field(
        default=lambda: []
    )  # untracked files in the checked runs' folders (the rehearsal's, in rehearsal mode)
    # The mode. The defaults are the official one; ``default_inputs(rehearsal=True)`` sets all three.
    specs: Sequence[official.RunSpec] = official.OFFICIAL
    money_line: str = spend.OFFICIAL_LINE
    require_scoring_lock: bool = True


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"{path} is not a JSON object")
    return value


def _reply_files(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.reply.json")) + sorted(folder.glob("*.probe-reply.json"))


def frozen_at_commit(root: Path, locked: lock.LockFile) -> Callable[[str], list[str]]:
    """A function: commit -> every frozen file whose bytes at that commit differ from the lock's hash."""
    cache: dict[str, list[str]] = {}

    def check(commit: str) -> list[str]:
        if commit not in cache:
            found: list[str] = []
            members = dict(locked.files)
            for frozen in (locked.sets.prompt, locked.sets.instrument):
                members.update(frozen.files)
            for name, digest in sorted(members.items()):
                body = lock.bytes_at(root, commit, name)
                if body is None or hashlib.sha256(body).hexdigest() != digest:
                    found.append(name)
            cache[commit] = found
        return cache[commit]

    return check


def scoring_at_commit(root: Path, lock_sha256: str) -> Callable[[str], list[str]]:
    """A function: commit -> what is wrong with the scoring lock at that commit (empty if nothing): it must be
    there, name this ``lock.json``, and hash that commit's own ``assemble.py`` (D2)."""
    cache: dict[str, list[str]] = {}

    def check(commit: str) -> list[str]:
        if commit in cache:
            return cache[commit]
        try:
            names = lock.git(root, "ls-tree", "--name-only", commit, "benchmark/").split()
        except lock.LockError as error:
            return [str(error)]
        locks = sorted(
            (name for name in names if Path(name).name.startswith("lock-scoring")),
            key=lambda name: lock_scoring.number_of(Path(name)),
        )
        if not locks:
            cache[commit] = ["no scoring lock in this commit"]
            return cache[commit]
        body = lock.bytes_at(root, commit, locks[-1])
        try:
            scoring = lock_scoring.ScoringLock.model_validate_json(body or b"", strict=True)
        except ValueError:
            cache[commit] = [f"{locks[-1]} cannot be read at this commit"]
            return cache[commit]
        found: list[str] = []
        if scoring.lock_sha256 != lock_sha256:
            found.append(f"{locks[-1]} names another lock.json")
        for name, digest in scoring.files.items():
            source = lock.bytes_at(root, commit, name)
            if source is None or hashlib.sha256(source).hexdigest() != digest:
                found.append(f"{name} differs from {locks[-1]} at this commit")
        cache[commit] = found
        return found

    return check


def run_checks(inputs: Inputs) -> list[Check]:
    root = inputs.root
    checks = {
        name: Check(name)
        for name in (
            "Lock",
            "Complete",
            "Model",
            "Settings",
            "After the tag",
            "Test patients only where they belong",
            "Local identity",
            "Money",
            "Records never edited",
            "Frozen files",
        )
    }
    commits: set[str] = set()
    for spec in inputs.specs:
        folder = root / spec.base / spec.run_id
        expected = list(inputs.probe_patients) if spec.kind == "probe" else list(inputs.test_ids)
        if not folder.is_dir():
            checks["Complete"].problems.append(f"{spec.run_id}: no run folder")
            continue
        names = {
            path.name.removesuffix(".probe-reply.json" if spec.kind == "probe" else ".reply.json")
            for path in _reply_files(folder)
        }
        missing = [item for item in expected if item not in names]
        extra = sorted(names - set(expected))
        if missing or extra:
            checks["Complete"].problems.append(
                f"{spec.run_id}: {len(missing)} calls with no record, {len(extra)} records not in the run"
            )
        submitted = [
            p for p in folder.glob("batch-*.json") if not p.name.endswith(".collected.json")
        ]
        collected = list(folder.glob("batch-*.collected.json"))
        if len(submitted) != len(collected):
            checks["Complete"].problems.append(f"{spec.run_id}: a Batch is open")
        checks["Complete"].found.append(f"{spec.run_id}: {len(names)} records")

        sent = inputs.settings_for(spec.arm)
        pin_path = folder / (probe.RUN_FILE if spec.kind == "probe" else "run.json")
        settings_problems = len(checks["Settings"].problems)
        if not pin_path.is_file():
            checks["Settings"].problems.append(f"{spec.run_id}: no pin")
        elif spec.kind == "probe":
            pinned = _json(pin_path)
            if pinned.get("settings") != sent.model_dump(mode="json"):
                checks["Settings"].problems.append(
                    f"{spec.run_id}: its pin is not the base arm's settings"
                )
            if "probe" not in pinned:
                checks["Settings"].problems.append(
                    f'{spec.run_id}: its pin has no "probe" key (the options the probe sends)'
                )
            elif pinned["probe"] != probe.probe_options():
                checks["Settings"].problems.append(
                    f'{spec.run_id}: its pin\'s "probe" key is not the options the probe sends'
                )
        else:
            pin = load(RunRecord, pin_path.read_bytes())
            if pin.settings != sent:
                checks["Settings"].problems.append(
                    f"{spec.run_id}: its pin is not the gate's settings"
                )
        if len(checks["Settings"].problems) == settings_problems:
            checks["Settings"].found.append(
                f"{spec.run_id}: pin matches the base arm's settings and the probe's options"
                if spec.kind == "probe"
                else f"{spec.run_id}: pin matches the gate's settings"
            )

        answering: dict[str, int] = {}
        read = 0  # reply records read for After the tag
        local = 0  # answered replies whose Ollama identity was checked
        for path in _reply_files(folder):
            read += 1
            reply = _json(path)
            provenance = reply.get("provenance", {})
            if provenance.get("lock_sha256") != inputs.lock_sha256:
                checks["Lock"].problems.append(
                    f"{spec.run_id}/{path.name}: not eval-v1's lock hash"
                )
            commit = provenance.get("git_commit")
            if isinstance(commit, str):
                commits.add(commit)
            else:
                checks["Lock"].problems.append(f"{spec.run_id}/{path.name}: no commit")
            started = provenance.get("started_utc")
            if not isinstance(started, str) or started <= TAG_VISIBLE_UTC:
                checks["After the tag"].problems.append(
                    f"{spec.run_id}/{path.name}: started {started}"
                )
            if reply.get("outcome") != "reply":
                continue
            if provenance.get("requested_model") != getattr(sent, "model", None):
                checks["Model"].problems.append(
                    f"{spec.run_id}/{path.name}: requested another model"
                )
            model = str(provenance.get("answering_model"))
            answering[model] = answering.get(model, 0) + 1
            if model != provenance.get("requested_model"):
                other = f"{spec.run_id}/{path.name}: answered by {model}"
                (
                    checks["Model"].problems if spec.kind == "probe" else checks["Model"].found
                ).append(other)
            if spec.arm == "base":
                part = provenance.get("ollama") or {}
                if (
                    part.get("version") != inputs.locked.local.ollama_version
                    or part.get("model_digest") != inputs.locked.local.base_digest
                ):
                    checks["Local identity"].problems.append(f"{spec.run_id}/{path.name}")
                local += 1
        checks["Model"].found.append(f"{spec.run_id}: {answering}")
        checks["After the tag"].found.append(f"{spec.run_id}: {read} records read")
        if spec.arm == "base":
            checks["Local identity"].found.append(
                f"{spec.run_id}: {local} replies, Ollama {inputs.locked.local.ollama_version}, "
                f"digest {inputs.locked.local.base_digest[:12]}"
            )

        if spec.kind == "batch":
            for path in sorted(collected):
                batch = load(CollectedRecord, path.read_bytes())
                if not batch.succeeded:
                    continue
                gone = [i for i in batch.succeeded if not (folder / f"{i}.reply.json").is_file()]
                if gone:
                    checks["Money"].problems.append(
                        f"{spec.run_id} {batch.batch_id}: {len(gone)} billed replies are missing "
                        f"(first: {gone[0]}), so its charge cannot be checked"
                    )
                    continue
                recorded = load(BatchRecord, (folder / f"batch-{batch.n}.json").read_bytes())
                if recorded.prices is None:
                    checks["Money"].problems.append(
                        f"{spec.run_id} {batch.batch_id}: the Batch recorded no prices at submit"
                    )
                    continue
                records = [store.read_reply(folder, request_id) for request_id in batch.succeeded]
                due = spend.charge_for(records, recorded.prices.as_price_file()).amount
                rows = [
                    row
                    for row in inputs.rows
                    if row.kind == "charge" and spend.batch_already_charged([row], batch.batch_id)
                ]
                line = inputs.money_line
                if len(rows) != 1 or rows[0].line != line or rows[0].amount != due:
                    checks["Money"].problems.append(
                        f"{spec.run_id} {batch.batch_id}: {len(rows)} charge row(s); "
                        f"due ${due} on line {line}"
                    )
                else:
                    checks["Money"].found.append(
                        f"{spec.run_id} {batch.batch_id}: ${due}, line {line}"
                    )

    if not inputs.require_scoring_lock:
        checks["Lock"].found.append("the scoring lock is not required for the rehearsal")
    matched = "both locks match" if inputs.require_scoring_lock else "frozen files match"
    for commit in sorted(commits):
        differs = inputs.frozen_at(commit)
        scoring = inputs.scoring_at(commit) if inputs.require_scoring_lock else []
        if differs:
            checks["Lock"].problems.append(
                f"commit {commit[:12]}: frozen files differ: {differs[:3]}"
            )
        if scoring:
            checks["Lock"].problems.append(f"commit {commit[:12]}: {'; '.join(scoring[:3])}")
        if not differs and not scoring:
            checks["Lock"].found.append(f"commit {commit[:12]}: {matched}")

    scanned = {"dev": 0, "official": 0}
    for path in (root / official.DEV_RUNS).rglob("*"):
        if path.is_file():
            scanned["dev"] += 1
            if path.name.startswith("sigir-") or b"sigir-" in path.read_bytes():
                checks["Test patients only where they belong"].problems.append(f"dev: {path.name}")
    for path in (root / official.OFFICIAL_RUNS).rglob("*"):
        if path.is_file():
            scanned["official"] += 1
            if path.name.startswith("trec-"):
                checks["Test patients only where they belong"].problems.append(
                    f"official: {path.name}"
                )
    checks["Test patients only where they belong"].found.append(
        f"{scanned['dev']} files read in dev/, {scanned['official']} in official/"
    )

    code, lines = inputs.runs_ok()
    (
        checks["Records never edited"].problems if code else checks["Records never edited"].found
    ).extend(lines)
    untracked = inputs.untracked_official()
    if untracked:
        kind = "rehearsal" if any(spec.rehearsal for spec in inputs.specs) else "official"
        checks["Records never edited"].problems.append(
            f"{len(untracked)} {kind} files are not committed (first: {untracked[0]}): runs-check cannot "
            "vouch for a record git has never held. Commit the run folders first"
        )
    differences = lock.differences(root, inputs.locked)
    checks["Frozen files"].problems.extend(differences)
    locked = inputs.locked
    count = len(locked.files) + len(locked.sets.prompt.files) + len(locked.sets.instrument.files)
    checks["Frozen files"].found.append(f"{count} frozen files match the lock")
    return list(checks.values())


def lines(checks: Sequence[Check]) -> list[str]:
    out = ["| Check | Passed | Found |", "|---|---|---|"]
    for check in checks:
        detail = "; ".join(check.problems or check.found) or "nothing to report"
        out.append(f"| {check.name} | {'yes' if check.passed else '**NO**'} | {detail} |")
    return out


def default_inputs(
    root: Path,
    settings_for: Callable[[str], AnthropicSettings | OllamaSettings],
    test_ids: Sequence[str],
    probe_patients: Sequence[str],
    prices: pricing.PriceFile,
    *,
    rehearsal: bool = False,
) -> Inputs:
    """The real inputs for the tree at ``root``. ``rehearsal`` picks the rehearsal's runs, line, lock rule and
    folders; ``test_ids`` and ``probe_patients`` are then the rehearsal's."""
    locked, lock_sha256 = lock.load(root / lock.LOCK)
    specs = official.REHEARSAL_CHECKED if rehearsal else official.OFFICIAL
    run_folders = (
        [(spec.base / spec.run_id).as_posix() for spec in specs]
        if rehearsal
        else [official.OFFICIAL_RUNS.as_posix()]
    )
    return Inputs(
        root=root,
        lock_sha256=lock_sha256,
        locked=locked,
        settings_for=settings_for,
        test_ids=test_ids,
        probe_patients=probe_patients,
        rows=ledger.read_rows(root / ledger.LEDGER),
        prices=prices,
        frozen_at=frozen_at_commit(root, locked),
        runs_ok=lambda: runs_check.check(root),
        scoring_at=scoring_at_commit(root, lock_sha256),
        untracked_official=lambda: [
            entry[3:]
            for entry in lock.status_entries(root, "--untracked-files=all", "--", *run_folders)
            if entry.startswith("??")
        ],
        specs=specs,
        money_line=spend.LINE if rehearsal else spend.OFFICIAL_LINE,
        require_scoring_lock=not rehearsal,
    )
