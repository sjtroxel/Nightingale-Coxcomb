"""The held-out slice and the orderings (Phase 4 Part 1 IMPLEMENTATION doc §5)."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.arm5 import draws
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.run import cli
from tests import inputs

ROOT = Path(__file__).resolve().parents[1]
PATIENTS = [f"trec-2021{n}" for n in range(1, 76)]


def calls(per_patient: tuple[int, int, int] = (3, 2, 4)) -> list[draws.LabeledCall]:
    """``per_patient`` = how many pairs of labels 2, 1, 0 each patient has, both kinds each."""
    out: list[draws.LabeledCall] = []
    nct = 0
    for patient in PATIENTS:
        for label, n in zip(draws.LABELS, per_patient, strict=True):
            for _ in range(n):
                nct += 1
                for kind in rb.KINDS:
                    request_id = rb.request_id(patient, f"NCT{nct:08d}", kind)
                    out.append(draws.LabeledCall(patient, label, request_id))
    return out


def test_the_held_out_slice_is_the_same_written_out_draw_as_cli_draw_pairs() -> None:
    found = draws.held_out(PATIENTS, 20261202)
    index = [(patient, "") for patient in PATIENTS]
    assert found == [patient for patient, _ in cli.draw_pairs(index, 10, 20261202)]
    assert len(set(found)) == 10
    assert draws.held_out(list(reversed(PATIENTS)), 20261202) == found, "order of input is nothing"


def test_the_held_out_seed_is_read_from_the_official_settings() -> None:
    assert draws.held_out_seed(ROOT / "benchmark/settings/eval-v1.toml") == 20261202


def test_a_slice_needs_ten_patients() -> None:
    with pytest.raises(draws.DrawError):
        draws.held_out(PATIENTS[:9], 1)


def test_the_ordering_interleaves_2_1_0_and_every_prefix_is_balanced() -> None:
    by = {
        label: [f"trec-20211__NCT{label}{n:07d}__inc" for n in range(20)] for label in draws.LABELS
    }
    by[0] = by[0][:5]  # one stratum runs out
    found = draws.ordering(by, 20261217)
    assert sorted(found) == sorted(i for ids in by.values() for i in ids)
    labels = [int(i.split("__NCT")[1][0]) for i in found]
    assert labels[:6] == [2, 1, 0, 2, 1, 0]
    for k in range(1, 16):  # while all three strata last
        for label in draws.LABELS:
            assert math.floor(k / 3) <= labels[:k].count(label) <= math.ceil(k / 3)
    assert labels[15:] == [2, 1] * 15, "the exhausted stratum is skipped"
    assert draws.ordering(by, 20261217) == found
    assert draws.ordering(by, 20261218) != found


def test_each_stratum_is_sorted_then_shuffled_so_the_input_order_is_nothing() -> None:
    by = {label: [f"trec-20211__NCT{label}000000{n}__inc" for n in range(8)] for label in (2, 1, 0)}
    shuffled = {label: list(reversed(ids)) for label, ids in by.items()}
    assert draws.ordering(by, 5) == draws.ordering(shuffled, 5)


def test_an_unknown_label_is_refused() -> None:
    with pytest.raises(draws.DrawError):
        draws.ordering({3: ["x"]}, 1)


def test_the_build_splits_by_the_held_out_slice() -> None:
    built = draws.build(PATIENTS, calls(), 20261202)
    held = set(built.held_out)
    assert {i.split("__")[0] for i in built.validation} == held
    assert not {i.split("__")[0] for i in built.training} & held
    assert len(built.training) == 65 * 9 * 2 and len(built.validation) == 10 * 9 * 2
    assert built.counts["training"] == {2: 390, 1: 260, 0: 520}


def test_a_patient_outside_trec_is_refused() -> None:
    bad = [*calls(), draws.LabeledCall("sigir-20141", 2, "sigir-20141__NCT00000001__inc")]
    with pytest.raises(draws.DrawError, match="outside TREC"):
        draws.build(PATIENTS, bad, 1)


def test_write_once_refuses_before_writing_any_and_check_compares_bytes(tmp_path: Path) -> None:
    built = draws.build(PATIENTS, calls(), 20261202)
    draws.write(tmp_path, built, "2026-12-17")
    held = draws.load_held_out(tmp_path / draws.HELD_OUT)
    assert (held.seed, list(held.patients)) == (20261202, list(built.held_out))
    assert draws.check(tmp_path, built) == [], "another day does not matter: the date is the file's"
    assert draws.read_ordering(tmp_path / draws.ORDER_TRAINING) == list(built.training)
    assert (tmp_path / draws.ORDER_TRAINING).stat().st_mode & 0o222 == 0
    with pytest.raises(draws.DrawError, match="already exists"):
        draws.write(tmp_path, built, "2026-12-17")
    for name in (draws.ORDER_TRAINING, draws.ORDER_VALIDATION):
        (tmp_path / name).unlink()
    with pytest.raises(draws.DrawError, match="already exists"):
        draws.write(tmp_path, built, "2026-12-17")
    assert not (tmp_path / draws.ORDER_TRAINING).exists(), "nothing was written"
    assert any("is missing" in p for p in draws.check(tmp_path, built))


def test_check_sees_a_changed_byte(tmp_path: Path) -> None:
    built = draws.build(PATIENTS, calls(), 20261202)
    draws.write(tmp_path, built, "2026-12-17")
    path = tmp_path / draws.ORDER_VALIDATION
    path.chmod(0o644)
    path.write_bytes(path.read_bytes()[:-1] + b"x\n")
    assert draws.check(tmp_path, built) == [f"{draws.ORDER_VALIDATION} differs from the rebuild"]


def test_a_long_training_ordering_is_cut_to_its_first_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(draws, "MAX_ORDER_BYTES", 100)
    monkeypatch.setattr(draws, "ORDER_CUT_LINES", 3)
    ids = [f"trec-20211__NCT{n:08d}__inc" for n in range(10)]
    data, cut = draws.training_file(ids)
    assert cut and data.decode().split("\n")[:-1] == ids[:3]
    assert draws.training_file(ids[:2]) == (draws.order_bytes(ids[:2]), False)


@pytest.mark.parametrize(
    "text",
    [
        "trec-20211__NCT00000001__inc",  # no newline: it may be cut short
        "trec-20211__NCT00000001__inc\nsigir-20141__NCT00000001__inc\n",
        "trec-20211__NCT00000001__inc\ntrec-20211__NCT00000001__inc\n",
        "trec-20211__NCT00000001__inc\n\n",
    ],
)
def test_a_bad_ordering_file_is_refused(tmp_path: Path, text: str) -> None:
    path = tmp_path / "order.txt"
    path.write_text(text, encoding="ascii")
    with pytest.raises(draws.DrawError):
        draws.read_ordering(path)


def test_the_labeled_calls_are_the_builders_own_ids_on_the_real_file() -> None:
    inputs.require("trec2021-queries", "trec2021-retrieved-trials")
    labeled = draws.load_labeled_calls(inputs.MANIFEST, inputs.RAW)
    pairs = rb.load_trec_pairs(inputs.MANIFEST, inputs.RAW)
    expected = {rb.request_id(p.patient_id, p.nct_id, k) for p in pairs for k in rb.KINDS}
    assert {c.request_id for c in labeled} == expected
    assert len(labeled) == len(expected) == 30874
    by = draws.by_label(labeled, {c.patient_id for c in labeled})
    assert {label: len(ids) // 2 for label, ids in by.items()} == {2: 4550, 1: 4776, 0: 6111}


def env(tmp_path: Path, said: list[str]) -> arm5_cli.Env:
    (tmp_path / "benchmark/settings").mkdir(parents=True)
    source = ROOT / "benchmark/settings/eval-v1.toml"
    (tmp_path / "benchmark/settings/eval-v1.toml").write_bytes(source.read_bytes())
    return arm5_cli.Env(
        say=said.append,
        root=tmp_path,
        trec_ids=lambda: frozenset(PATIENTS),
        labeled_calls=calls,
    )


def test_the_command_prints_counts_and_first_ids_and_writes_only_with_write(tmp_path: Path) -> None:
    said: list[str] = []
    runner = env(tmp_path, said)
    assert arm5_cli.main(["draws"], runner) == arm5_cli.EXIT_OK
    assert not (tmp_path / draws.HELD_OUT).exists()
    assert any(line.startswith("training: 1170 calls") for line in said)
    assert sum(1 for line in said if line.startswith("  trec-")) == 10
    assert arm5_cli.main(["draws", "--write"], runner) == arm5_cli.EXIT_OK
    assert arm5_cli.main(["draws", "--check"], runner) == arm5_cli.EXIT_OK
    assert arm5_cli.main(["draws", "--write"], runner) == arm5_cli.EXIT_FAILED
