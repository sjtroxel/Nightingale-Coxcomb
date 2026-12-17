"""The size rule (Phase 4 Part 1 IMPLEMENTATION doc §11), on fixed inputs worked by hand."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.arm5 import size
from tests.test_arm5_addendum import measurements_file

D = Decimal


def inputs(**changes: str) -> size.SizeInputs:
    values = {
        "price_usd_per_hour": "0.72",  # $0.0002 a second, $0.012 a minute
        "seconds_per_valid_answer": "4",
        "setup_minutes": "20",
        "train_tokens_per_second": "1000",
        "mean_training_tokens": "1000",
        "export_minutes": "10",
        "transfer_minutes": "5",
    }
    values.update(changes)
    return size.SizeInputs(**{k: D(v) for k, v in values.items()})


def test_every_term_is_the_docs_formula() -> None:
    r = size.compute(inputs(), D("0"))
    # a = (4 s x $0.0002 + $0.24 setup / 1000) x 1.25 = (0.0008 + 0.00024) x 1.25
    assert r.a == D("0.0013")
    # t = 3.3 passes x 1000 tokens / 1000 per s x $0.0002 x 1.25
    assert r.t == D("0.000825")
    assert (r.setup_cost, r.export_cost, r.transfer_cost) == (D("0.24"), D("0.12"), D("0.06"))
    assert r.test_cost == D("0.273")
    assert r.fixed == D("0.693")
    assert r.remaining == D("8.00")
    assert r.fits == int((D("8.00") - D("0.693")) // (D("1.1") * D("0.0013") + D("0.000825")))
    assert r.fits == 3240 and (r.n, r.validation, r.viable) == (3000, 300, True)


def test_under_the_cap_n_is_the_floor_and_v_the_ceiling() -> None:
    r = size.compute(inputs(), D("5.00"))
    assert r.fits == int((D("3.00") - D("0.693")) // D("0.002255")) == 1023
    assert (r.n, r.validation, r.viable) == (1023, 103, True)


def test_n_below_1000_cuts_arm_5() -> None:
    r = size.compute(inputs(), D("6.00"))
    assert (r.n, r.viable) == (579, False) and r.validation == 58
    assert any("cut by the rule" in line for line in size.lines(r))


@pytest.mark.parametrize("spent", ["7.50", "8.00", "9.00"])
def test_nothing_left_after_the_fixed_costs_is_n_zero(spent: str) -> None:
    r = size.compute(inputs(), D(spent))
    assert (r.fits, r.n, r.validation, r.viable) == (0, 0, 0, False)


@pytest.mark.parametrize(
    "name",
    [
        "price_usd_per_hour",
        "seconds_per_valid_answer",
        "train_tokens_per_second",
        "mean_training_tokens",
    ],
)
def test_a_zero_rate_is_refused_never_read_as_free(name: str) -> None:
    with pytest.raises(size.SizeError):
        size.compute(inputs(**{name: "0"}), D("0"))


def test_gpu_spend_is_every_gpu_charge_and_no_reading(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(
        "date,kind,provider,line,amount_usd,source,note\n"
        "2026-12-02,charge,openrouter,0,0.97,x,y\n"
        "2026-12-18,balance,gpu,,8.00,console,deposit\n"
        "2026-12-18,charge,gpu,3,0.04,console,terminate test\n"
        "2026-12-19,charge,gpu,4,1.50,console,rental\n",
        encoding="utf-8",
    )
    assert size.gpu_spent(ledger.read_rows(path)) == D("1.54")


def test_the_command_prints_every_term(tmp_path: Path) -> None:
    said: list[str] = []
    env = arm5_cli.Env(say=said.append, ledger_path=tmp_path / "ledger.csv")
    (tmp_path / "ledger.csv").write_text(
        "date,kind,provider,line,amount_usd,source,note\n", encoding="utf-8"
    )
    argv = ["size", "--measurements", str(measurements_file(tmp_path))]
    assert arm5_cli.main(argv, env) == arm5_cli.EXIT_OK
    text = "\n".join(said)
    for term in ("a (", "t (", "F (", "R = $8.00", "floor(", "N = min(3000", "N >= 1000"):
        assert term in text, term
    assert arm5_cli.main(["size", "--measurements", str(tmp_path / "none.json")], env) == 1
