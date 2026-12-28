"""The record checks (Phase 3 IMPLEMENTATION doc §11): every check passes on a complete official tree, and
each names what breaks it. On a synthetic locked checkout (``tests/lock_tree.py``) with two made-up test
calls a run; no real record is read.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import (
    gate,
    lock,
    lock_scoring,
    official,
    probe,
    record_checks,
    spend,
    store,
)
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.eval_settings import load_eval_settings
from nightingale_coxcomb.run.records import (
    AnthropicSettings,
    Backend,
    BatchPrices,
    BatchRecord,
    CollectedRecord,
    OllamaSettings,
    ReplyRecord,
    RunRecord,
    dump,
)
from tests import lock_tree, old_prices
from tests.runs import a_call, anthropic_message, ollama_response, provenance

ROOT = lock_tree.ROOT
PRICES = pricing.load_prices(old_prices.PATH, today=date(2026, 12, 15))
CALLS = [a_call(patient="sigir-1"), a_call(patient="sigir-1", kind="exclusion")]
IDS = [call.request_id for call in CALLS]
STARTED = "2026-12-16T10:00:00Z"


def tree(
    tmp_path: Path,
    specs: tuple[official.RunSpec, ...] = official.OFFICIAL,
    patient: str = "sigir-1",
    line: str = "2",
) -> tuple[Path, record_checks.Inputs]:
    calls = [a_call(patient=patient), a_call(patient=patient, kind="exclusion")]
    ids = [call.request_id for call in calls]
    root = lock_tree.locked(tmp_path / "tree")
    locked, lock_sha = lock.load(root / lock.LOCK)
    settings = load_eval_settings(root / lock.SETTINGS)

    def settings_for(arm: str) -> AnthropicSettings | OllamaSettings:
        return gate.request_settings(arm, settings)

    rows: list[str] = ["date,kind,provider,line,amount_usd,source,note"]
    for number, spec in enumerate(specs, start=1):
        folder = root / spec.base / spec.run_id
        folder.mkdir(parents=True)
        sent = settings_for(spec.arm)
        if spec.kind == "probe":
            pin = {
                "backend": "ollama-generate",
                "settings": sent.model_dump(mode="json"),
                "probe": probe.probe_options(),
            }
            (folder / probe.RUN_FILE).write_text(json.dumps(pin, sort_keys=True, indent=2) + "\n")
            reply = {
                "outcome": "reply",
                "reply": {"response": "x"},
                "provenance": {
                    "lock_sha256": lock_sha,
                    "git_commit": locked.written_from_commit,
                    "started_utc": STARTED,
                    "requested_model": sent.model,
                    "answering_model": sent.model,
                    "ollama": {
                        "version": locked.local.ollama_version,
                        "model_digest": locked.local.base_digest,
                    },
                },
            }
            (folder / f"{patient}.probe-reply.json").write_text(json.dumps(reply))
            continue
        backend: Backend = "ollama" if spec.kind == "local" else "anthropic-batch"
        store.pin_run(
            folder,
            RunRecord(
                backend=backend,
                settings=sent,
                prompt_version="matching-v1",
                prompt_sha256="0" * 64,
                inputs={},
                created_utc=STARTED,
            ),
        )
        records: list[ReplyRecord] = []
        for call in calls:
            changes: dict[str, object] = {
                "requested_model": sent.model,
                "answering_model": sent.model,
                "lock_sha256": lock_sha,
                "git_commit": locked.written_from_commit,
                "started_utc": STARTED,
            }
            if backend == "ollama":
                part = provenance("ollama").ollama
                assert part is not None
                changes["ollama"] = part.model_copy(
                    update={
                        "version": locked.local.ollama_version,
                        "model_digest": locked.local.base_digest,
                    }
                )
                body = ollama_response()
            else:
                body = {**anthropic_message(), "model": sent.model}
            record = ReplyRecord(
                request_id=call.request_id,
                outcome="reply",
                reply=body,
                provenance=provenance(backend, **changes),
            )
            store.save_reply(folder, record)
            records.append(record)
        if spec.kind == "batch":
            batch_id = f"msgbatch_01Test{number:02d}"  # a real Batch ID's shape: letters, digits, _
            store.write_once(
                folder / "batch-1.json",
                dump(
                    BatchRecord(
                        n=1,
                        batch_id=batch_id,
                        request_ids=tuple(ids),
                        created_utc=STARTED,
                        prices=BatchPrices(
                            model=sent.model,
                            date_read=PRICES.date_read.isoformat(),
                            source_url=PRICES.source_url,
                            prices=PRICES.for_model(sent.model),
                        ),
                    )
                ),
            )
            store.write_once(
                folder / "batch-1.collected.json",
                dump(
                    CollectedRecord(
                        n=1,
                        batch_id=batch_id,
                        collected_utc=STARTED,
                        succeeded=tuple(ids),
                        resubmit=(),
                        no_reply=(),
                        rejected=(),
                        canceled=(),
                    )
                ),
            )
            amount = spend.charge_for(records, PRICES).amount
            rows.append(
                f"2026-12-16,charge,anthropic,{line},{amount:.2f},runner,"
                f"run {spec.run_id}; batch {batch_id}"
            )
    path = root / "ledger.csv"
    path.write_text("\n".join(rows) + "\n")
    inputs = record_checks.Inputs(
        root=root,
        lock_sha256=lock_sha,
        locked=locked,
        settings_for=settings_for,
        test_ids=ids,
        probe_patients=[patient],
        rows=ledger.read_rows(path),
        prices=PRICES,
        frozen_at=lambda _commit: [],
        runs_ok=lambda: (0, ["runs-check: fine"]),
    )
    return root, inputs


def failed(inputs: record_checks.Inputs) -> dict[str, list[str]]:
    return {c.name: c.problems for c in record_checks.run_checks(inputs) if not c.passed}


def test_a_complete_official_tree_passes_every_check(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path)
    checks = record_checks.run_checks(inputs)
    assert [c.name for c in checks if not c.passed] == []
    assert len(checks) == 10
    text = "\n".join(record_checks.lines(checks))
    assert "| Money | yes |" in text and "**NO**" not in text


@pytest.mark.parametrize("rehearsal", [False, True], ids=["official", "rehearsal"])
def test_every_passing_check_says_what_it_read(tmp_path: Path, rehearsal: bool) -> None:
    """The rehearsal's finding 1 (2026-12-16): a check that passed on no records read the same as one that
    passed on all of them. Each passing check now names what it read, per run where it reads runs."""
    _, inputs = rehearsal_tree(tmp_path) if rehearsal else tree(tmp_path)
    checks = record_checks.run_checks(inputs)
    assert "nothing to report" not in "\n".join(record_checks.lines(checks))
    found = {c.name: c.found for c in checks}
    specs = list(inputs.specs)
    for spec in specs:
        expected = 1 if spec.kind == "probe" else 2
        assert f"{spec.run_id}: {expected} records read" in found["After the tag"]
        assert any(line.startswith(f"{spec.run_id}: pin matches") for line in found["Settings"])
    base = [spec for spec in specs if spec.arm == "base"]
    assert base and len(found["Local identity"]) == len(base)
    for spec, line in zip(base, found["Local identity"], strict=True):
        expected = 1 if spec.kind == "probe" else 2
        assert line.startswith(f"{spec.run_id}: {expected} replies, Ollama ")
    assert found["Frozen files"] == [
        f"{len(inputs.locked.files) + len(inputs.locked.sets.prompt.files) + len(inputs.locked.sets.instrument.files)} frozen files match the lock"
    ]
    assert found["Test patients only where they belong"][0].endswith("in official/")


def test_a_run_with_no_reply_records_shows_zero_read(tmp_path: Path) -> None:
    """A folder emptied of its replies fails Complete, and After the tag says it read none."""
    root, inputs = tree(tmp_path)
    spec = inputs.specs[0]
    for path in (root / spec.base / spec.run_id).glob("*.reply.json"):
        path.chmod(0o644)
        path.unlink()
    checks = {c.name: c for c in record_checks.run_checks(inputs)}
    assert not checks["Complete"].passed
    assert f"{spec.run_id}: 0 records read" in checks["After the tag"].found


def _edit_reply(folder: Path, request_id: str, change: Callable[[dict[str, Any]], None]) -> None:
    path = folder / f"{request_id}.reply.json"
    record = json.loads(path.read_text())
    change(record)
    path.chmod(0o644)
    path.write_text(json.dumps(record))


def test_each_fault_is_named_by_its_check(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    runs = root / official.OFFICIAL_RUNS
    _edit_reply(
        runs / "eval-v1-haiku", IDS[0], lambda r: r["provenance"].update(lock_sha256="0" * 64)
    )
    _edit_reply(
        runs / "eval-v1-sonnet",
        IDS[0],
        lambda r: r["provenance"].update(started_utc="2026-12-14T00:00:00Z"),
    )
    _edit_reply(
        runs / "eval-v1-base", IDS[0], lambda r: r["provenance"]["ollama"].update(version="0.40.23")
    )
    (runs / "eval-v1-opus" / f"{IDS[1]}.reply.json").chmod(0o644)
    (runs / "eval-v1-opus" / f"{IDS[1]}.reply.json").unlink()
    dev = root / official.DEV_RUNS / "a-dev-run"
    dev.mkdir(parents=True)
    (dev / "sigir-1__NCT00000001__inc.reply.json").write_text("{}")
    found = failed(inputs)
    assert "not eval-v1's lock hash" in found["Lock"][0]
    assert "eval-v1-sonnet" in found["After the tag"][0]
    assert "eval-v1-base" in found["Local identity"][0]
    assert "eval-v1-opus: 1 calls with no record" in found["Complete"][0]
    assert "eval-v1-opus" in found["Money"][0] and "billed replies are missing" in found["Money"][0]
    assert (
        "dev: sigir-1__NCT00000001__inc.reply.json"
        in found["Test patients only where they belong"][0]
    )


def test_a_charge_that_does_not_match_the_replies_is_named(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path)
    rows = [row for row in inputs.rows if "eval-v1-sonnet" not in row.note]
    found = failed(record_checks.Inputs(**{**inputs.__dict__, "rows": rows}))
    assert list(found) == ["Money"] and "eval-v1-sonnet" in found["Money"][0]


def test_a_commit_whose_frozen_files_differ_fails_the_lock_check(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path)
    found = failed(record_checks.Inputs(**{**inputs.__dict__, "frozen_at": lambda _c: ["docs/x"]}))
    assert list(found) == ["Lock"] and "frozen files differ" in found["Lock"][0]


def test_frozen_at_commit_reads_the_bytes_of_each_commit(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    check = record_checks.frozen_at_commit(root, inputs.locked)
    assert check(lock.head_commit(root)) == []
    lock_tree.put(root, lock.SPEC, "changed\n")
    lock_tree.commit_all(root, "a changed spec")
    assert check(lock.head_commit(root)) == [lock.SPEC]


def test_the_calls_are_two_and_made_up(tmp_path: Path) -> None:
    assert all(isinstance(call, MatchingCall) for call in CALLS) and len(set(IDS)) == 2


# --- the gaps the second review found -------------------------------------------------------------------


def _with(inputs: record_checks.Inputs, **changes: Any) -> record_checks.Inputs:
    return record_checks.Inputs(**{**inputs.__dict__, **changes})


def test_money_fails_on_a_wrong_amount_or_a_charge_on_another_line(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path)
    for row in inputs.rows:
        assert row.kind != "charge" or row.amount > 0
    wrong_amount = [
        dataclasses.replace(row, amount=row.amount + 1) if "eval-v1-sonnet" in row.note else row
        for row in inputs.rows
    ]
    found = failed(_with(inputs, rows=wrong_amount))
    assert list(found) == ["Money"] and "eval-v1-sonnet" in found["Money"][0]
    wrong_line = [
        dataclasses.replace(row, line="1") if "eval-v1-opus" in row.note else row
        for row in inputs.rows
    ]
    found = failed(_with(inputs, rows=wrong_line))
    assert list(found) == ["Money"] and "eval-v1-opus" in found["Money"][0]


def test_money_fails_on_a_batch_with_no_recorded_prices(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    path = root / official.OFFICIAL_RUNS / "eval-v1-sonnet" / "batch-1.json"
    record = json.loads(path.read_text())
    record["prices"] = None
    path.chmod(0o644)
    path.write_text(json.dumps(record))
    found = failed(inputs)
    assert list(found) == ["Money"] and "recorded no prices" in found["Money"][0]


def test_model_complete_and_settings_each_name_their_fault(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    runs = root / official.OFFICIAL_RUNS
    _edit_reply(
        runs / "eval-v1-haiku", IDS[1], lambda r: r["provenance"].update(requested_model="claude-x")
    )
    store.write_once(
        runs / "eval-v1-sonnet" / "batch-2.json",
        dump(
            BatchRecord(n=2, batch_id="msgbatch_01Open", request_ids=(IDS[0],), created_utc=STARTED)
        ),
    )
    pin = runs / "eval-v1-probe" / probe.RUN_FILE
    pinned = json.loads(pin.read_text())
    pinned["settings"]["seed"] = 1
    pin.write_text(json.dumps(pinned))
    found = failed(inputs)
    assert "eval-v1-haiku" in found["Model"][0]
    assert "eval-v1-sonnet: a Batch is open" in found["Complete"]
    assert "eval-v1-probe: its pin is not the base arm's settings" in found["Settings"]


def test_a_run_pin_that_is_not_the_gates_settings_fails(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    folder = root / official.OFFICIAL_RUNS / "eval-v1-opus"
    record = json.loads((folder / "run.json").read_text())
    record["settings"]["max_tokens"] = 7000
    (folder / "run.json").chmod(0o644)
    (folder / "run.json").write_text(json.dumps(record))
    assert failed(inputs) == {"Settings": ["eval-v1-opus: its pin is not the gate's settings"]}


def test_a_probe_reply_from_another_model_fails(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    path = root / official.OFFICIAL_RUNS / "eval-v1-probe" / "sigir-1.probe-reply.json"
    record = json.loads(path.read_text())
    record["provenance"]["answering_model"] = "qwen3.5:4b"
    path.write_text(json.dumps(record))
    found = failed(inputs)
    assert list(found) == ["Model"] and "eval-v1-probe" in found["Model"][0]


def test_a_trec_file_in_an_official_folder_and_a_test_id_inside_a_dev_file_fail(
    tmp_path: Path,
) -> None:
    root, inputs = tree(tmp_path)
    (
        root / official.OFFICIAL_RUNS / "eval-v1-haiku" / "trec-20211__NCT1__inc.reply.json"
    ).write_text("{}")
    dev = root / official.DEV_RUNS / "a-dev-run"
    dev.mkdir(parents=True)
    (dev / "batch-1.json").write_text('{"request_ids": ["sigir-1__NCT00000001__inc"]}')
    problems = failed(inputs)["Test patients only where they belong"]
    assert any("official: trec-20211" in line for line in problems)
    assert "dev: batch-1.json" in problems


def test_uncommitted_official_files_fail_records_never_edited(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path)
    found = failed(
        _with(inputs, untracked_official=lambda: ["benchmark/runs/official/eval-v1-haiku/x"])
    )
    assert (
        list(found) == ["Records never edited"]
        and "not committed" in found["Records never edited"][0]
    )


def test_a_commit_without_a_matching_scoring_lock_fails_the_lock_check(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    check = record_checks.scoring_at_commit(root, inputs.lock_sha256)
    assert check(lock.head_commit(root)) == ["no scoring lock in this commit"]
    assemble_path = "src/nightingale_coxcomb/assemble.py"
    lock_tree.put(root, assemble_path, "x = 1\n")
    lock_tree.commit_all(root, "the assembly")
    lock_scoring.write(root)
    lock_tree.commit_all(root, "the scoring lock")
    assert check(lock.head_commit(root)) == []
    lock_tree.put(root, assemble_path, "x = 2\n")
    lock_tree.commit_all(root, "a later assembly")
    assert check(lock.head_commit(root)) == [
        f"{assemble_path} differs from benchmark/lock-scoring.json at this commit"
    ]
    found = failed(_with(inputs, scoring_at=check))
    assert list(found) == ["Lock"]


# --- Settings: the probe's own options ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (lambda pin: pin.pop("probe"), 'eval-v1-probe: its pin has no "probe" key'),
        (
            lambda pin: pin["probe"].update(num_predict=8192),
            'eval-v1-probe: its pin\'s "probe" key is not the options the probe sends',
        ),
    ],
)
def test_a_probe_pin_without_the_probes_options_fails_settings(
    tmp_path: Path, change: Callable[[dict[str, Any]], Any], said: str
) -> None:
    root, inputs = tree(tmp_path)
    path = root / official.OFFICIAL_RUNS / "eval-v1-probe" / probe.RUN_FILE
    pin = json.loads(path.read_text())
    change(pin)
    path.write_text(json.dumps(pin))
    found = failed(inputs)
    assert list(found) == ["Settings"] and found["Settings"][0].startswith(said)


# --- the official mode stays itself -------------------------------------------------------------------


def test_the_official_mode_refuses_a_charge_on_line_1(tmp_path: Path) -> None:
    _, inputs = tree(tmp_path, line="1")
    found = failed(inputs)
    assert list(found) == ["Money"] and "on line 2" in found["Money"][0]


def test_the_official_mode_requires_the_scoring_lock(tmp_path: Path) -> None:
    root, inputs = tree(tmp_path)
    check = record_checks.scoring_at_commit(root, inputs.lock_sha256)
    found = failed(_with(inputs, scoring_at=check))
    assert list(found) == ["Lock"] and "no scoring lock in this commit" in found["Lock"][0]


# --- rehearsal mode ------------------------------------------------------------------------------------


def with_a_ledger(root: Path) -> None:
    """``default_inputs`` reads the ledger from its real place."""
    (root / ledger.LEDGER).parent.mkdir(parents=True, exist_ok=True)
    (root / ledger.LEDGER).write_text("date,kind,provider,line,amount_usd,source,note\n")


def rehearsal_tree(tmp_path: Path, line: str = "1") -> tuple[Path, record_checks.Inputs]:
    root, inputs = tree(tmp_path, specs=official.REHEARSAL_CHECKED, patient="trec-1", line=line)
    return root, _with(
        inputs,
        specs=official.REHEARSAL_CHECKED,
        money_line=spend.LINE,
        require_scoring_lock=False,
        scoring_at=lambda _commit: ["no scoring lock in this commit"],
    )


def test_a_complete_rehearsal_tree_passes_every_check_without_a_scoring_lock(
    tmp_path: Path,
) -> None:
    _, inputs = rehearsal_tree(tmp_path)
    checks = record_checks.run_checks(inputs)
    assert [c.name for c in checks if not c.passed] == []
    found = {c.name: c.found for c in checks}
    assert found["Lock"][0] == "the scoring lock is not required for the rehearsal"
    assert all("both locks" not in line for line in found["Lock"])
    assert any(line.endswith("frozen files match") for line in found["Lock"])
    assert len(found["Complete"]) == 3 and "line 1" in found["Money"][0]


def test_a_rehearsal_charge_on_line_2_fails_money(tmp_path: Path) -> None:
    _, inputs = rehearsal_tree(tmp_path, line="2")
    found = failed(inputs)
    assert list(found) == ["Money"] and "rehearsal-haiku" in found["Money"][0]
    assert "on line 1" in found["Money"][0]


def test_the_superseded_rehearsal_probe_folder_is_not_checked(tmp_path: Path) -> None:
    root, inputs = rehearsal_tree(tmp_path)
    old = root / official.DEV_RUNS / "rehearsal-probe"
    old.mkdir()
    (old / probe.RUN_FILE).write_text('{"backend": "ollama-generate", "settings": {}}')
    (old / "trec-1.probe-reply.json").write_text('{"outcome": "reply", "provenance": {}}')
    assert failed(inputs) == {}


def test_each_mode_looks_for_untracked_files_in_its_own_folders(tmp_path: Path) -> None:
    """On the tree's real git: nothing in it has been committed."""
    root, made = rehearsal_tree(tmp_path)
    with_a_ledger(root)
    for name in ("rehearsal-probe", "another-dev-run", "../official/eval-v1-haiku"):
        folder = root / official.DEV_RUNS / name
        folder.mkdir(parents=True)
        (folder / "x.json").write_text("{}")

    def untracked(rehearsal: bool) -> list[str]:
        inputs = record_checks.default_inputs(
            root, made.settings_for, [], [], PRICES, rehearsal=rehearsal
        )
        return inputs.untracked_official()

    rehearsed = untracked(True)
    assert {path.split("/")[3] for path in rehearsed} == {
        "rehearsal-base",
        "rehearsal-probe-2",
        "rehearsal-haiku",
    }
    assert all(path.startswith("benchmark/runs/dev/") for path in rehearsed)
    assert untracked(False) == ["benchmark/runs/official/eval-v1-haiku/x.json"]


def test_an_untracked_rehearsal_folder_fails_records_never_edited(tmp_path: Path) -> None:
    root, inputs = rehearsal_tree(tmp_path)
    with_a_ledger(root)
    real = record_checks.default_inputs(
        root, inputs.settings_for, inputs.test_ids, inputs.probe_patients, PRICES, rehearsal=True
    )
    assert real.specs == official.REHEARSAL_CHECKED and real.money_line == spend.LINE
    assert not real.require_scoring_lock
    found = failed(_with(inputs, untracked_official=real.untracked_official))
    assert list(found) == ["Records never edited"]
    assert "rehearsal files are not committed" in found["Records never edited"][0]
