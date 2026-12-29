"""What a run's replies came to, for Opus to read: ``demo/finder/reports/<run>.md`` (§9.4).

The counts first (kinds against Phase 5's own reading, checks failed, faults the reader found, the money),
then every line of every trial with its plain words. Written again each time; the replies are the record.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import batchfiles
from nightingale_coxcomb.demo.roles import evened
from nightingale_coxcomb.finder import order, plain, rehearsal, runs
from nightingale_coxcomb.finder.snapshot import Snapshot
from nightingale_coxcomb.run import spend
from nightingale_coxcomb.run.records import BatchPrices


def cost_of(stage: batchfiles.Stage, model: str) -> tuple[Decimal, int, int, int]:
    """(dollars, exact; input tokens; output tokens; lines asked about) of a stage's collected replies."""
    total, tokens_in, tokens_out, lines = Decimal(0), 0, 0, 0
    for batch in stage.batches:
        if batch.collected is None or batch.batch is None or batch.replies is None:
            continue
        rates = BatchPrices.model_validate(batch.batch["prices"]).as_price_file()
        for request_id, reply in batch.replies.items():
            if reply["result"].get("type") != "succeeded":
                continue
            usage = reply["result"]["message"].get("usage")
            total += spend.usage_cost(usage, model, rates.rates(model, "batch"))
            billed = spend.usage_tokens(usage)
            tokens_in, tokens_out = tokens_in + billed[0], tokens_out + billed[1]
            lines += len(batch.requests[request_id]["positions"])
    return total, tokens_in, tokens_out, lines


def _kinds(found: runs.Evaluation) -> list[str]:
    """Each line the writer and Phase 5 call by different names. Phase 5 kept exceptions as notes."""
    rows = []
    for nct_id, lines in found.written.items():
        if nct_id not in found.inputs.known.listed:
            continue  # nobody has read a trial of the build line by line
        trial = found.inputs.trials[nct_id]
        for line in trial.asked():
            said, known = lines[line.position].kind, found.inputs.known.kind(nct_id, line)
            if said is not None and said != known:
                rows.append(
                    f"- {nct_id} [{line.position}] ({line.section}): {said}, and Phase 5 said {known}: "
                    f"{evened(line.text)[:160]}"
                )
    return rows


def _line(found: runs.Evaluation, nct_id: str, line: plain.Line, blind: bool) -> list[str]:
    margin = "  " * len(line.lead_ins)
    if line.heading:
        return [f"- **{evened(line.text)}**"]
    rows = [f"{margin}- [{line.position}] {evened(line.text)}"]
    words = found.written.get(nct_id, {}).get(line.position)
    if words is None:
        return rows
    under = f"{margin}  - "
    read = found.read.get(nct_id)
    if read is not None and not blind and line.position in (read.choices or ()):
        rows.append(f"{under}the reader calls this a choice")
    if words.kind != plain.RULE:
        rows.append(f"{under}({words.kind})")
    if words.means or words.ask:
        grade = "" if words.grade is None else f" (grade {words.grade:.1f})"
        rows += [f"{under}means: {words.means}{grade}", f"{under}ask: {words.ask}"]
    rows += [f"{under}FAILED: {failure}" for failure in words.failures]
    if not blind:
        rows += [f"{under}GONE, by code: {what}" for what in found.missing(nct_id, line.position)]
        if found.kept_back(nct_id, line.position):
            rows.append(f"{under}KEPT BACK by code: against its list, or unclear")
        gap = found.gaps.get(nct_id, {}).get(line.position)
        if gap is not None and (gap.gone or gap.withholds):
            size = "SERIOUS" if gap.withholds else "minor"
            rows.append(f"{under}gone, {size}: {gap.failure or '; '.join(gap.gone)}: {gap.why}")
    if not blind:
        rows += [
            f"{under}PLANTED, {one.kind}, and sent as: {one.means} / {one.ask}"
            for one in found.plants
            if one.key == (nct_id, line.position)
        ]
    rows += [f"{under}warning: {warning}" for warning in words.warnings]
    for fault in read.faults if read and not blind else ():
        if fault.position == line.position:
            size = "SERIOUS" if fault.serious else "minor"
            rows.append(f"{under}reader, {size}, {fault.fault}: {fault.why}")
    return rows


def first_lines(snapshot: Snapshot, trials_dir: Path, done: frozenset[str] = frozenset()) -> int:
    """How many lines the first two groups of §9.5 have to explain, less the trials that are ``done``."""
    placed: dict[str, plain.Trial] = {}
    for path in sorted(trials_dir.glob("NCT*.json")):
        if b'"lines": null' not in path.read_bytes():
            placed[path.stem] = plain.load_trial(trials_dir, snapshot.studies[path.stem], path.stem)
    first, second, *_ = order.groups(snapshot.studies, placed)
    return sum(len(placed[nct_id].asked()) for nct_id in (*first, *second) if nct_id not in done)


def measure(
    found: runs.Evaluation,
    verdicts: Mapping[rehearsal.Key, tuple[str, str]],
    lines_first: int,
    rows: Sequence[ledger.Row],
) -> rehearsal.Measured:
    """A rehearsal's counts, for ``rehearsal.bar``. Every trial must have been written and read."""
    if (
        len(found.written) != len(found.inputs.trials)
        or len(found.read) != len(found.read_calls)
        or sum(len(lines) for lines in found.gaps.values())
        != sum(len(call.positions) for call in found.gaps_calls)
        or not found.gaps_calls
    ):
        raise batchfiles.RunError("the rehearsal is not all written and read yet")
    withheld = frozenset(
        (nct_id, fault.position)
        for nct_id, read in found.read.items()
        for fault in read.faults
        if fault.serious
    ) | frozenset(
        (nct_id, position)
        for nct_id, position in rehearsal.with_words(found.written)
        if found.missing(nct_id, position)
        or found.kept_back(nct_id, position)
        or found.gap_withholds(nct_id, position)
    )
    odd: dict[rehearsal.Key, bool] = {}
    miscalled = lines = failed = 0
    for nct_id, trial in found.inputs.trials.items():
        for line in trial.asked():
            words = found.written[nct_id][line.position]
            known = found.inputs.known.kind(nct_id, line)
            lines += 1
            odd_one = known in ("against_list", "unclear")
            # A number or a group gone from the words is lost to a check in code too, unless it was planted.
            # So is a true rule that code takes for a line its list turns round.
            failed += bool(
                words.failures
                or plain.missing(line, words)
                or (plain.kept_back(trial, line, words) and not odd_one)
            )
            if odd_one:
                odd[nct_id, line.position] = not found.shown(nct_id, line.position)
            elif known == plain.RULE and words.kind not in (None, plain.RULE):
                miscalled += 1
    a_line = Decimal(0)
    for model, stage in (
        (runs.MODELS[plain.WRITE], found.write_stage),
        (runs.MODELS[plain.GAPS], found.gaps_stage),
        (runs.MODELS[plain.READ], found.read_stage),
    ):
        total, _, _, asked = cost_of(stage, model)
        a_line += total / asked
    return rehearsal.Measured(
        plants={plant.key: plant.kind for plant in found.plants},
        withheld=withheld,
        unread=sum(read.failure is not None for read in found.read.values())
        + sum(
            all(found.gaps[call.nct_id][p].failure is not None for p in call.positions)
            for call in found.gaps_calls
        ),
        verdicts=verdicts,
        odd=odd,
        rules_miscalled=miscalled,
        lines=lines,
        failed=failed,
        whole_failed=sum(result.failure is not None for result in found.whole.values()),
        cost_a_line=a_line,
        lines_first=lines_first,
        room=spend.line_room(rows, runs.LEDGER_LINE),
    )


def writer_rows(found: runs.Evaluation) -> rehearsal.Writer:
    """The rows of the bar that need no reader, counted as ``measure`` counts them."""
    lines = lost = miscalled = odd = odd_kept = 0
    for nct_id, trial in found.inputs.trials.items():
        for line in trial.asked():
            words = found.written[nct_id][line.position]
            known = found.inputs.known.kind(nct_id, line)
            gone = bool(words.failures or plain.missing(line, words))
            kept = plain.kept_back(trial, line, words)
            lines += 1
            if known in ("against_list", "unclear"):
                odd += 1
                odd_kept += kept or gone or not words.shown_to_reader
                lost += gone
            else:
                lost += gone or kept
                miscalled += known == plain.RULE and words.kind not in (None, plain.RULE)
    whole = sum(result.failure is not None for result in found.whole.values())
    return rehearsal.Writer(lines, lost, miscalled, whole, odd, odd_kept)


def planting(found: runs.Evaluation, seed: int, count: int) -> str:
    """The lines in the order the seed gives, for the planted mistakes: each with its rule and its words."""
    out = []
    # A line that code keeps back anyway could carry a mistake that no reader has to find.
    open_lines = [
        key
        for key in rehearsal.with_words(found.written)
        if not found.missing(*key) and not found.kept_back(*key)
    ]
    for nct_id, position in rehearsal.draw(open_lines, seed, "plant")[:count]:
        trial = found.inputs.trials[nct_id]
        line = next(one for one in trial.lines if one.position == position)
        words = found.written[nct_id][position]
        out += [f"{nct_id} [{position}] ({line.section})"]
        out += [f"  above: {evened(text)}" for text in plain.sources_of(trial, line)[1:][-3:]]
        out += [f"  rule: {evened(line.text)}", f"  means: {words.means}", f"  ask: {words.ask}"]
    return "\n".join(out)


def _section(title: str, rows: list[str]) -> list[str]:
    return ["", f"## {title}", "", *(rows or ["None."])]


def _money(name: str, model: str, stage: batchfiles.Stage) -> str:
    total, tokens_in, tokens_out, lines = cost_of(stage, model)
    if not lines:
        return f"- {name}: nothing collected"
    return (
        f"- {name}: ${total:.4f} for {lines} lines, ${total / lines:.6f} a line ({tokens_in:,} tokens in, "
        f"{tokens_out:,} out)"
    )


def _setting(record: Mapping[str, object] | None) -> str:
    if record is None:
        return "not asked yet"
    prompt = record["prompt"]
    assert isinstance(prompt, Mapping)
    return f"{record['model']}, {prompt['version']}, effort {record['effort']}"


BLIND = (
    "The reader has read this run. What it found is left out until Opus's own read is written down."
)


def render(found: runs.Evaluation, blind: bool = False, words_from: str | None = None) -> str:
    """``blind`` leaves out everything the reader said, so that a second read is not led by the first."""
    written = [
        (nct_id, words) for nct_id, lines in found.written.items() for words in lines.values()
    ]
    kinds = Counter(words.kind for _, words in written if words.kind)
    shown = sum(found.shown(nct_id, words.position) for nct_id, words in written)
    faults = [(n, fault) for n, read in found.read.items() for fault in read.faults]
    sizes = Counter((fault.fault, fault.serious) for _, fault in faults)
    out = [
        f"# Finder run {found.run['run_id']} ({found.run['kind']})",
        "",
        f"Writer: {_setting(found.run['writer'])}. Reader: {_setting(found.reader)}.",
        *(
            [f"The words are {words_from}'s, read again; writing them was paid for there."]
            if words_from
            else []
        ),
        "",
        f"- Trials written: {len(found.written)} of {len(found.inputs.trials)}; read: {len(found.read)}",
        f"- Lines: {len(written)}; failed a check: {sum(bool(w.failures) for _, w in written)}; plain "
        f"words that would be shown: {'(left out)' if blind else shown}",
        *(f"- {kind}: {kinds[kind]}" for kind in plain.KINDS if kinds[kind]),
        _money("Writer", runs.MODELS[plain.WRITE], found.write_stage),
        _money("Second reader (gaps)", runs.MODELS[plain.GAPS], found.gaps_stage),
        _money("Reader", runs.MODELS[plain.READ], found.read_stage),
    ]
    out += _section(
        "Whole calls that failed",
        [f"- {i}: {result.failure}" for i, result in found.whole.items() if result.failure]
        + [f"- r-{n}: {read.failure}" for n, read in found.read.items() if read.failure],
    )
    out += _section(
        "Lines that failed a check",
        [
            f"- {n} [{words.position}]: {'; '.join(words.failures)}"
            for n, words in written
            if words.failures
        ],
    )
    out += _section("Kinds that differ from Phase 5's", _kinds(found))
    out += _section(
        "The reader's faults",
        [BLIND]
        if blind
        else [
            f"- {fault}, {'serious' if serious else 'minor'}: {count}"
            for (fault, serious), count in sorted(sizes.items())
        ],
    )
    ignored = sum(result.ignored for result in found.whole.values())
    ignored += sum(read.ignored for read in found.read.values())
    out += _section("Entries for lines never asked about", [f"- {ignored}"] if ignored else [])
    for nct_id in found.written:
        trial = found.inputs.trials[nct_id]
        rows = [row for line in trial.lines for row in _line(found, nct_id, line, blind)]
        out += _section(f"{nct_id}: {evened(trial.title)}", rows)
    return "\n".join(out) + "\n"


def write_report(finder_dir: Path, found: runs.Evaluation, blind: bool = False) -> Path:
    path = finder_dir / "reports" / f"{found.run['run_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    source = runs.words_from(finder_dir / "runs" / found.run["run_id"])
    path.write_text(render(found, blind, source), encoding="utf-8")
    return path
