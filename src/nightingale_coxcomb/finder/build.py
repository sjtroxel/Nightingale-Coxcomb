"""The build of the plain words: which trials, what is paid for already, how big a Batch may be (§9.5, §9.6).

It decides and measures; ``run.py`` spends. Three rules:

1. **Only a lock whose rehearsal met the bar is built.** ``passed`` looks for a rehearsal that ran the very
   bytes of ``lock.toml`` and whose ``result.json`` says ``met``.
2. **Nothing is paid for twice.** Trials that a rehearsal wrote and read under the same prompts, models and
   settings are left out of the build, and so are the trials of an earlier build. A saved reply of any
   run to a request the build would send, the same byte for byte, is used in its place
   (``runs.answers``). The checks in code are run over both again.
3. **A Batch is as large as four limits let it be.** Its projection, 1.5 times the measured cost, fits line
   8's room; its measured cost leaves the ``RESERVE``; and its true worst case is at most half of the balance
   and of the organization's room, and within the workspace's. (Past half, ``spend.authorize`` asks for a
   fresh reading of the Console before every Batch.)
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.finder import lock, order, plain, rehearsal, report, runs, snapshot
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run import spend

# Of ``order.py``: the trials that take nobody over 30, and since 2026-12-29 (his) the treatment
# trials that take nobody over 40.
GROUPS = 3
LOST_IN_100 = 3  # the bar's own row, held to again before a reader is paid
WITHHELD_IN_100 = 25  # of the lines read; the rehearsal that passed had 14
ENOUGH_READ = 200  # lines, before that share says anything


def passed(finder_dir: Path, body: bytes) -> str:
    """The rehearsal that ran this very lock and met the bar. Without one, nothing is built."""
    for path in sorted((finder_dir / "runs").glob(f"*/{lock.NAME}")):
        run_id = path.parent.name
        if path.read_bytes() != body or runs.load_run(path.parent)["kind"] != runs.REHEARSAL:
            continue
        result = rehearsal.folder(finder_dir, run_id) / rehearsal.RESULT
        if result.is_file():
            found = json.loads(result.read_bytes())
            if found["run"] == run_id and found["met"] is True:
                return run_id
    raise RunError("no rehearsal of this lock has met the bar, so nothing is built")


def published(finder_dir: Path) -> tuple[str, ...]:
    """Every trial of the first ``GROUPS`` groups, in the order the methods page publishes."""
    found = snapshot.load(snapshot.latest(finder_dir / "snapshot"))
    placed = [
        path.stem
        for path in sorted((finder_dir / "trials").glob("NCT*.json"))
        if b'"lines": null' not in path.read_bytes()
    ]
    return tuple(n for group in order.groups(found.studies, placed)[:GROUPS] for n in group)


def in_order(nct_ids: Collection[str], wanted: Sequence[str]) -> list[str]:
    """``nct_ids`` in the published order. One that is no longer listed comes last."""
    place = {nct_id: index for index, nct_id in enumerate(wanted)}
    return sorted(nct_ids, key=lambda n: (place.get(n, len(place)), n))


def measured_in(finder_dir: Path, run_id: str, passed_run: str) -> str:
    """The run that says what a line costs: the last build before this one that paid for every stage, which
    is many times the size of a rehearsal; or, when there is none, the rehearsal."""
    found = []
    for path in sorted((finder_dir / "runs").glob("*/run.json")):
        run = runs.load_run(path.parent)
        if run["kind"] != runs.BUILD or run["run_id"] == run_id:
            continue
        if all(report.cost_of(runs.stage_of(path.parent, s), m)[3] for s, m in runs.MODELS.items()):
            found.append((run["date"], run["run_id"]))
    return str(max(found)[1]) if found else passed_run


def a_line(finder_dir: Path, measured: str, own: runs.Evaluation | None) -> dict[str, Decimal]:
    """What a line costs at each stage: as ``measured_in`` has it, or this build if that is higher."""
    found = {}
    for stage, model in runs.MODELS.items():
        costs = []
        states = [runs.stage_of(finder_dir / "runs" / measured, stage)]
        if own is not None:
            states.append(own.stage(stage))
        for state in states:
            total, _, _, lines = report.cost_of(state, model)
            if lines:
                costs.append(total / lines)
        if not costs:
            raise RunError(f"{measured} has no measured cost for the {stage} stage")
        found[stage] = max(costs)
    return found


def still_to_come(costs: Mapping[str, Decimal], stage: str, pending: int, lines: int) -> Decimal:
    """The rest of the build at its measured cost: what is left of this stage, and every line of the later
    ones."""
    later = plain.STAGES[plain.STAGES.index(stage) + 1 :]
    return costs[stage] * pending + sum((costs[one] * lines for one in later), Decimal(0))


def most_at_once(rows: Sequence[ledger.Row], today: date) -> Decimal:
    """The largest worst case that passes the three money checks and needs no fresh reading. A reading that is
    missing or out of date limits nothing here: ``spend.authorize`` asks for it and checks again."""
    limits = [spend.workspace_room(rows, today)[0]]
    balance = spend.balance_reading(rows)[1]
    organization = spend.organization_reading(rows, today)[1]
    limits += [room / 2 for room in (balance, organization) if room is not None]
    return min(limits)


def fits(
    counted: Sequence[spend.Counted],
    lines: Sequence[int],
    *,
    rates: pricing.Rates,
    cost: Decimal,
    most: Decimal,
    room: Decimal,
) -> int:
    """How many of these requests, from the first, one Batch may hold. ``lines`` are each request's own."""
    asked = 0
    worst = Decimal(0)
    for index, (one, its_lines) in enumerate(zip(counted, lines, strict=True)):
        asked += its_lines
        worst += spend.worst_case([one], rates)
        measured = cost * asked
        if (
            worst > most
            or measured * spend.PROJECTION_HEADROOM > room
            or measured > room - rehearsal.RESERVE
        ):
            return index
    return len(counted)


def lost(found: runs.Evaluation) -> tuple[int, int]:
    """(lines lost to the code's checks, lines written), counted as the bar counts them."""
    gone = lines = 0
    for nct_id, written in found.written.items():
        for line in found.inputs.trials[nct_id].asked():
            words = written[line.position]
            lines += 1
            gone += bool(words.failures or plain.missing(line, words))
    return gone, lines


def withheld(found: runs.Evaluation) -> tuple[int, int]:
    """(lines the readers were sent and that are not shown, all they were sent), of the trials read."""
    sent = held = 0
    for call in found.read_calls:
        if call.nct_id in found.read:
            sent += len(call.positions)
            held += sum(not found.shown(call.nct_id, position) for position in call.positions)
    return held, sent
