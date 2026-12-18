"""The runner's commands against fakes: the order of a paid command, every refusal, the charge, the exits.

Nothing here sends a request, asks a real terminal for a key, reads a pinned input or touches the real ledger,
settings or ``benchmark/runs/``. A ``Rig`` builds a ``Runner`` whose terminal, clock, client, ledger and
folders are fakes or live in ``tmp_path``. The fake key below is obviously not one, and a test checks it never
reaches a file or the screen.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, cli, eval_settings, gate, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    GitState,
    ModelMismatch,
    NotAnAnswer,
    load_settings,
)
from tests import inputs
from tests.fake_backends import (
    FakeAnthropic,
    FakeOllama,
    as_client,
    errored,
    status_error,
    succeeded,
)
from tests.runs import GIT_COMMIT, HEX, TREC_ID, a_call, anthropic_message

ROOT = Path(__file__).resolve().parents[1]
KEY = "not-a-real-key-spend-tests-only"
TODAY = date(2026, 12, 8)
PAIR = (TREC_ID, "NCT00000001")
PAIRS = [(TREC_ID, f"NCT{n:08d}") for n in range(1, 31)]
YES_PROMPT = "Type yes to spend: "

OPENROUTER = "2026-12-02,charge,openrouter,0,0.97,OpenRouter activity,08 review"
BALANCE = "2026-12-05,balance,anthropic,,10.85,Console,start"
MONTH = "2026-12-07,month_spend,anthropic,,5.00,Console,read"
ROOMY = (OPENROUTER, BALANCE, MONTH)
HEADER = "date,kind,provider,line,amount_usd,source,note"

INC = f"{TREC_ID}__NCT00000001__inc"
EXC = f"{TREC_ID}__NCT00000001__exc"


@pytest.fixture(autouse=True)
def the_real_files_are_untouched() -> Iterator[None]:
    """No test in this module may append to the real ledger or write under the real ``benchmark/runs/``."""
    runs = ROOT / "benchmark/runs"

    def snapshot() -> tuple[bytes, list[str]]:
        names = sorted(str(p) for p in runs.rglob("*")) if runs.exists() else []
        return (ROOT / ledger.LEDGER).read_bytes(), names

    before = snapshot()
    yield
    assert snapshot() == before


def settings_without_the_pair() -> str:
    """The real settings file with its ``[skeleton]`` section (and the comment ``pick-pair`` wrote above it)
    cut off, so each test sets its own pair or none. ``pick-pair`` appends the section last (step 8)."""
    text = (ROOT / "benchmark/settings/skeleton.toml").read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if "[skeleton]\n" not in lines:
        return text
    cut = lines.index("[skeleton]\n")
    if cut and lines[cut - 1].startswith("# Drawn by `pick-pair`"):
        cut -= 1
    kept = "".join(lines[:cut]).rstrip("\n") + "\n"
    assert "[skeleton]" not in kept and "[anthropic]" in kept and "[ollama]" in kept
    return kept


def calls_for(pairs: Sequence[cli.Pair]) -> list[MatchingCall]:
    return [
        a_call(nct, kind, patient) for patient, nct in pairs for kind in ("inclusion", "exclusion")
    ]


@dataclass
class Rig:
    """A ``Runner`` with every outside thing replaced, and a record of what it was asked."""

    runner: cli.Runner
    client: FakeAnthropic
    root: Path
    events: list[str] = field(default_factory=list)
    said: list[str] = field(default_factory=list)
    keys_given: list[str] = field(default_factory=list)  # what make_client was handed
    typed: list[str] = field(
        default_factory=list
    )  # the canned answers to input(), consumed in order

    @property
    def ledger_file(self) -> Path:
        return self.runner.ledger_path

    @property
    def settings(self) -> Path:
        return self.runner.settings_path

    def run_dir(self, run_id: str = "r1") -> Path:
        return self.runner.runs_base / run_id

    def charges(self) -> list[ledger.Row]:
        return [
            r
            for r in ledger.read_rows(self.ledger_file)
            if r.kind == "charge" and r.provider == "anthropic"
        ]

    def count(self, name: str) -> int:
        return sum(1 for event in self.events if event == name)

    def nothing_sent(self) -> None:
        """No paid call of any kind was made, and no run folder was created."""
        assert self.client.sent == [] and self.client.batches.created == []
        assert not self.run_dir().exists()


def make_rig(
    tmp_path: Path,
    *,
    ledger_rows: Sequence[str] = ROOMY,
    typed: Sequence[str] = ("yes",),
    environ: dict[str, str] | None = None,
    client: FakeAnthropic | None = None,
    pair: cli.Pair | None = PAIR,
    prices_date: str = "2026-12-07",
    ollama: FakeOllama | None = None,
    getpass_returns: str = KEY,
    input_tokens: int = 1000,
) -> Rig:
    tmp_path.mkdir(parents=True, exist_ok=True)
    events: list[str] = []
    client = client or FakeAnthropic(input_tokens=input_tokens)
    client.on_create = lambda _body: events.append("create")
    count = client.messages.count_tokens

    def counted(**kwargs: Any) -> Any:
        events.append("count")
        return count(**kwargs)

    client.messages.count_tokens = counted
    answers = list(typed)
    rig = Rig(runner=cli.Runner(), client=client, root=tmp_path, events=events, typed=answers)

    ledger_path = tmp_path / "spend-ledger.csv"
    ledger_path.write_text("\n".join([HEADER, *ledger_rows]) + "\n", encoding="utf-8")
    settings_path = tmp_path / "skeleton.toml"
    skeleton = ""
    if pair is not None:
        skeleton = (
            f'\n[skeleton]\npatient_id = "{pair[0]}"\nnct_id = "{pair[1]}"\nseed = 20261207\n'
        )
    settings_path.write_text(settings_without_the_pair() + skeleton, encoding="utf-8")
    prices_path = tmp_path / "prices.toml"
    prices_path.write_text(
        (ROOT / "benchmark/prices.toml")
        .read_text(encoding="utf-8")
        .replace('date_read = "2026-12-10"', f'date_read = "{prices_date}"'),
        encoding="utf-8",
    )

    def getpass(prompt: str) -> str:
        events.append("getpass")
        return getpass_returns

    def ask(prompt: str) -> str:
        events.append(f"ask:{prompt}")
        return answers.pop(0)

    def make_client(key: str) -> backends.Client:
        events.append("make_client")
        rig.keys_given.append(key)
        return as_client(client)

    rig.runner = cli.Runner(
        environ=environ if environ is not None else {},
        getpass=getpass,
        ask=ask,
        say=rig.said.append,
        today=lambda: TODAY,
        make_client=make_client,
        http=ollama or FakeOllama(),
        settings_path=settings_path,
        prices_path=prices_path,
        ledger_path=ledger_path,
        runs_base=tmp_path / "runs",
        models_check_out=tmp_path / "evidence" / "models-check.json",
        pair_index=lambda: list(PAIRS),
        build_calls=calls_for,
        trec_ids=lambda: frozenset({TREC_ID}),
        git=lambda: GitState(GIT_COMMIT, True),
        inputs=lambda: {"trec2021-queries": HEX},
    )
    return rig


# --- the order of a paid command ---------------------------------------------------------


def test_a_paid_command_runs_in_the_documented_order_and_charges_line_1(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    assert rig.runner.standard("r1") == cli.EXIT_OK
    assert rig.events == [
        "getpass",
        "make_client",
        "count",
        "count",
        f"ask:{YES_PROMPT}",
        "create",
        "create",
    ]
    assert [c["messages"][0]["role"] for c in rig.client.sent] == ["user", "user"]
    assert sorted(store.saved_replies(rig.run_dir())) == sorted([INC, EXC])
    (charge,) = [r for r in rig.charges() if r.line == "1"]
    assert (str(charge.amount), charge.source, charge.date) == (
        "0.01",
        "runner, billed usage",
        TODAY,
    )
    assert "run r1" in charge.note and "2 billed replies" in charge.note
    assert any("ledger: charged $0.01 to line 1 for run r1" in line for line in rig.said)
    assert any("Worst case" in line for line in rig.said)  # the figures were printed before the yes


def test_the_env_key_is_refused_before_anything_else_is_read(tmp_path: Path) -> None:
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        rig = make_rig(tmp_path / name.lower(), environ={name: ""})
        rig.settings.unlink()  # proves the settings were never read
        with pytest.raises(spend.SpendRefused, match=name):
            rig.runner.standard("r1")
        assert rig.events == [] and rig.client.counted == []
        rig.nothing_sent()


def test_models_check_and_batch_collect_refuse_the_env_key_too(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, environ={"ANTHROPIC_API_KEY": "x"})
    for command in (rig.runner.models_check, lambda: rig.runner.batch_collect("r1")):
        with pytest.raises(spend.SpendRefused):
            command()
    assert rig.events == []


def test_a_stale_price_file_is_refused_before_any_prompt_or_count(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, prices_date="2026-11-07")  # 31 days before today
    with pytest.raises(pricing.PriceError, match="re-read https://platform"):
        rig.runner.standard("r1")
    assert rig.events == [] and rig.client.counted == []
    rig.nothing_sent()


def test_a_price_file_30_days_old_is_not_stale(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, prices_date="2026-11-08")
    assert rig.runner.standard("r1") == cli.EXIT_OK


def test_a_test_patient_is_refused_before_the_key_prompt_the_client_or_a_backend(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path, pair=("sigir-20141", "NCT00000001"))
    with pytest.raises(Refused, match="sigir-20141"):
        rig.runner.standard("r1")
    assert rig.events == []  # no getpass, no make_client, no count
    rig.nothing_sent()


@pytest.mark.parametrize("command", ["standard", "batch_submit", "batch_collect"])
def test_every_paid_command_refuses_a_test_patient_before_getpass(
    tmp_path: Path, command: str
) -> None:
    rig = make_rig(tmp_path, pair=("sigir-201519", "NCT00000001"))
    with pytest.raises(Refused):
        getattr(rig.runner, command)("r1")
    assert rig.events == []


def test_the_local_command_refuses_a_test_patient_too(tmp_path: Path) -> None:
    ollama = FakeOllama()
    rig = make_rig(tmp_path, pair=("sigir-20141", "NCT00000001"), ollama=ollama)
    with pytest.raises(Refused):
        rig.runner.local("r1", None)
    assert ollama.requests == [] and not rig.run_dir().exists()


def test_a_missing_skeleton_pair_is_a_setup_error_before_any_prompt(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, pair=None)
    with pytest.raises(cli.SetupError, match="pick-pair"):
        rig.runner.standard("r1")
    assert rig.events == []


@pytest.mark.parametrize("run_id", ["", "Has Capitals", "../escape", "a" * 65, "-leading"])
def test_a_bad_run_id_is_refused_and_creates_nothing(tmp_path: Path, run_id: str) -> None:
    rig = make_rig(tmp_path)
    with pytest.raises(cli.SetupError, match="run ID"):
        rig.runner.standard(run_id)
    assert rig.events == [] and not (tmp_path / "runs").exists()


def test_a_blank_key_is_refused_and_no_client_is_made(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, getpass_returns="   ")
    with pytest.raises(spend.SpendRefused, match="no key"):
        rig.runner.standard("r1")
    assert "make_client" not in rig.events
    rig.nothing_sent()


# --- every spend refusal: counted, refused, nothing sent, nothing written ------------------


def at_cap(amount: str) -> str:
    return f"2026-12-03,charge,anthropic,1,{amount},runner,line 1 nearly full"


REFUSALS = [
    pytest.param(
        {"ledger_rows": (OPENROUTER, at_cap("1.249"), BALANCE, MONTH)},
        "line 1's room",
        id="expected-cost-over-line-1",
    ),
    pytest.param(
        {
            "ledger_rows": (OPENROUTER, "2026-12-05,balance,anthropic,,0.001,Console,thin", MONTH),
            "typed": ["0.00", "5.00", "yes"],
        },
        "computed balance",
        id="worst-case-over-the-balance",
    ),
    pytest.param(
        {
            "ledger_rows": (
                OPENROUTER,
                "2026-12-03,charge,anthropic,2,18.998,runner,workspace",
                BALANCE,
                MONTH,
            )
        },
        "workspace's room",
        id="worst-case-over-the-workspace-room",
    ),
    pytest.param(
        {
            "ledger_rows": (
                OPENROUTER,
                BALANCE,
                "2026-12-07,month_spend,anthropic,,19.99,Console,org",
            ),
            "input_tokens": 95_000,
            "typed": ["10.85", "19.99", "yes"],
        },
        "organization's room",
        id="worst-case-over-the-organization-room",
    ),
    pytest.param({"typed": [""]}, "not exactly 'yes'", id="empty-answer"),
    pytest.param({"typed": ["y"]}, "not exactly 'yes'", id="y"),
    pytest.param({"typed": ["YES"]}, "not exactly 'yes'", id="YES"),
    pytest.param({"typed": ["yes "]}, "not exactly 'yes'", id="yes-with-a-space"),
]


@pytest.mark.parametrize("command", ["standard", "batch_submit"])
@pytest.mark.parametrize(("options", "why"), REFUSALS)
def test_a_refused_check_sends_nothing_and_writes_nothing_to_the_run_folder(
    tmp_path: Path, command: str, options: dict[str, Any], why: str
) -> None:
    rig = make_rig(tmp_path, **options)
    before = rig.ledger_file.read_text(encoding="utf-8").splitlines()
    with pytest.raises(spend.SpendRefused, match=why):
        getattr(rig.runner, command)("r1")
    assert len(rig.client.counted) == 2  # the free counts were made, for both requests
    rig.nothing_sent()  # no create, no Batch, no run folder
    after = rig.ledger_file.read_text(encoding="utf-8").splitlines()
    assert [row for row in after if "charge" in row and "runner, billed" in row] == []
    # Only the two reading rows may have been added (when a fresh reading was due and typed).
    assert after[: len(before)] == before and len(after) - len(before) in (0, 2)


def test_a_count_that_fails_refuses_before_the_yes(tmp_path: Path) -> None:
    client = FakeAnthropic()
    client.count_error = status_error(500)
    rig = make_rig(tmp_path, client=client)
    with pytest.raises(backends.CountFailed):
        rig.runner.standard("r1")
    assert f"ask:{YES_PROMPT}" not in rig.events
    rig.nothing_sent()


# --- the fresh reading, through the command ------------------------------------------------


def test_a_fresh_reading_typed_at_the_prompt_is_written_before_the_yes(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, ledger_rows=(OPENROUTER,), typed=["10.80", "4.20", "yes"])
    assert rig.runner.standard("r1") == cli.EXIT_OK
    kinds = [r.kind for r in ledger.read_rows(rig.ledger_file)]
    assert kinds == ["charge", "balance", "month_spend", "charge"]
    assert rig.events.count(f"ask:{YES_PROMPT}") == 1
    assert "standard run r1" in ledger.read_rows(rig.ledger_file)[1].note


# --- a resume sends, counts and charges only what is left -----------------------------------


def test_a_resume_counts_only_the_requests_still_to_send_and_a_finished_run_spends_nothing(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path, typed=["yes", "yes"])
    assert rig.runner.standard("r1") == cli.EXIT_OK
    assert len(rig.client.counted) == 2 and len(rig.charges()) == 1

    # One reply is lost (as a restart after an interrupted run would find it): only that one is redone.
    lost = rig.run_dir() / f"{EXC}.reply.json"
    lost.chmod(0o644)
    lost.unlink()
    assert rig.runner.standard("r1") == cli.EXIT_OK
    assert len(rig.client.counted) == 3  # two before, one now
    assert len(rig.client.sent) == 3
    assert any("Requests: 1 to claude-haiku-5-5" in line for line in rig.said)
    assert [str(r.amount) for r in rig.charges()] == ["0.01", "0.01"]
    assert "1 billed reply" in rig.charges()[1].note

    # Nothing is left: it says so, asks for no key, counts nothing and charges nothing.
    events_before, ledger_before = list(rig.events), rig.ledger_file.read_bytes()
    assert rig.runner.standard("r1") == cli.EXIT_OK
    assert rig.events == events_before and rig.ledger_file.read_bytes() == ledger_before
    assert any("nothing to send" in line and "Nothing spent" in line for line in rig.said)


# --- the charge: never lost, never doubled ------------------------------------------------


def test_the_charge_is_appended_when_standard_is_interrupted_and_the_interrupt_goes_on(
    tmp_path: Path,
) -> None:
    client = FakeAnthropic([anthropic_message(), KeyboardInterrupt()])
    rig = make_rig(tmp_path, client=client)
    with pytest.raises(KeyboardInterrupt):
        rig.runner.standard("r1")
    assert sorted(store.saved_replies(rig.run_dir())) == [INC]
    (charge,) = rig.charges()
    assert (
        str(charge.amount) == "0.01" and "run r1" in charge.note and "1 billed reply" in charge.note
    )


def test_the_charge_is_appended_when_a_stopping_error_ends_standard(tmp_path: Path) -> None:
    other_model = {**anthropic_message(), "model": "claude-sonnet-5-5"}
    rig = make_rig(tmp_path, client=FakeAnthropic([anthropic_message(), other_model]))
    with pytest.raises(ModelMismatch):
        rig.runner.standard("r1")
    (charge,) = rig.charges()  # both replies were saved and billed, the mismatched one included
    assert "2 billed replies" in charge.note


def test_an_error_before_any_reply_charges_nothing(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, client=FakeAnthropic([status_error(400)]))
    with pytest.raises(backends.RequestRejected):
        rig.runner.standard("r1")
    assert rig.charges() == []


def test_a_reply_whose_usage_cannot_be_read_is_raised_after_the_readable_one_is_charged(
    tmp_path: Path,
) -> None:
    class OddUsage(FakeAnthropic):
        """The second reply's usage is unreadable by the time it is saved (as if the API changed shape)."""

        def _create(self, **body: Any) -> Any:
            raw = super()._create(**body)
            if len(self.sent) == 2:
                reply = {**anthropic_message(), "usage": "n/a"}
                message = SimpleNamespace(model="claude-haiku-5-5", model_dump=lambda mode: reply)
                return SimpleNamespace(parse=lambda: message, headers=raw.headers)
            return raw

    rig = make_rig(tmp_path, client=OddUsage())
    with pytest.raises(spend.UnreadableUsage) as caught:
        rig.runner.standard("r1")
    assert EXC in str(caught.value) and INC not in str(caught.value)
    (charge,) = rig.charges()
    assert "1 billed reply" in charge.note  # the readable one, charged first


# --- the Batch: submit, collect, and a charge once per Batch ----------------------------------


def submit_and_end(rig: Rig, results: list[Any] | None = None) -> None:
    rig.runner.batch_submit("r1")
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = results or [succeeded(EXC), succeeded(INC)]  # any order


def test_submit_sends_one_batch_and_charges_nothing_yet(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    assert rig.runner.batch_submit("r1") == cli.EXIT_OK
    (created,) = rig.client.batches.created
    assert sorted(r["custom_id"] for r in created) == sorted([INC, EXC])
    assert rig.client.sent == []  # the Batch API, not the standard one
    assert rig.charges() == []
    assert any("by the Batch API (half price)" in line for line in rig.said)
    assert any("batch-collect --run r1" in line for line in rig.said)


def test_a_batch_not_yet_ended_charges_nothing_and_writes_nothing(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    rig.runner.batch_submit("r1")
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    assert rig.charges() == [] and store.saved_replies(rig.run_dir()) == set()


def test_a_collected_batch_is_charged_once_at_the_batch_price_with_its_id(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    (charge,) = rig.charges()
    assert str(charge.amount) == "0.01"
    assert "batch msgbatch_1" in charge.note and "run r1" in charge.note
    assert "2 billed replies" in charge.note and charge.line == "1"


def test_a_batch_collected_twice_is_charged_once(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    rig.runner.batch_collect("r1")
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK  # "no open batch": nothing to collect
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    assert len(rig.charges()) == 1


def test_a_batch_collected_but_not_charged_is_charged_by_the_next_collect(tmp_path: Path) -> None:
    """The collect finished writing and died before the charge was appended: the next one charges it."""
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    rig.runner.batch_collect("r1")
    text = rig.ledger_file.read_text(encoding="utf-8").splitlines()
    rig.ledger_file.write_text(
        "\n".join(text[:-1]) + "\n", encoding="utf-8"
    )  # the charge row is gone
    assert rig.charges() == []
    rig.runner.batch_collect("r1")
    assert len(rig.charges()) == 1


def test_an_interrupted_collect_charges_nothing_and_the_next_one_charges_every_reply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    real_save = store.save_reply

    def interrupt_after_the_first(directory: Path, record: Any) -> None:
        real_save(directory, record)
        raise KeyboardInterrupt

    monkeypatch.setattr(store, "save_reply", interrupt_after_the_first)
    with pytest.raises(KeyboardInterrupt):
        rig.runner.batch_collect("r1")
    assert len(store.saved_replies(rig.run_dir())) == 1 and rig.charges() == []
    monkeypatch.setattr(store, "save_reply", real_save)
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    (charge,) = rig.charges()
    assert "2 billed replies" in charge.note  # including the one the interrupted collect wrote


def test_an_expired_request_is_not_billed(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig, [succeeded(INC), errored(EXC, "overloaded_error")])
    rig.runner.batch_collect("r1")
    (charge,) = rig.charges()
    assert "1 billed reply" in charge.note


def test_a_batch_cannot_be_submitted_while_one_is_open_and_asks_for_no_key(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, typed=["yes", "yes"])
    rig.runner.batch_submit("r1")
    events = list(rig.events)
    with pytest.raises(backends.OpenBatch, match="run batch-collect --run r1 first"):
        rig.runner.batch_submit("r1")
    assert rig.events == events and len(rig.client.batches.created) == 1


def test_collect_in_a_run_that_does_not_exist_says_so_and_asks_for_no_key(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    assert rig.events == [] and any("nothing to collect" in line for line in rig.said)


# --- the key is held in memory only ----------------------------------------------------------


def test_the_key_goes_only_to_the_client_and_is_never_printed_or_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, typed=["yes", "yes", "yes"])
    assert cli.main(["models-check"], runner=rig.runner) == cli.EXIT_OK
    assert cli.main(["standard", "--run", "r1"], runner=rig.runner) == cli.EXIT_OK
    rig.runner.batch_submit("r2")
    out = capsys.readouterr()
    assert (
        rig.keys_given == [KEY] * 3
    )  # held for each command, handed to nothing but the client factory
    assert KEY not in out.out and KEY not in out.err and not any(KEY in line for line in rig.said)
    leaked = [
        str(path)
        for path in tmp_path.rglob("*")
        if path.is_file() and KEY.encode() in path.read_bytes()
    ]
    assert leaked == []
    assert any(
        path.is_file() for path in tmp_path.rglob("*.reply.json")
    )  # the search saw real files


def test_the_key_is_not_in_a_refusals_message_either(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, typed=["no"])
    assert cli.main(["standard", "--run", "r1"], runner=rig.runner) == cli.EXIT_FAILED
    out = capsys.readouterr()
    assert KEY not in out.out + out.err


# --- the exits: three kinds of stop, kept apart, no traceback ---------------------------------


def run_main(rig: Rig, *argv: str) -> int:
    return cli.main(list(argv), runner=rig.runner)


def test_a_resumable_stop_says_run_it_again_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama = FakeOllama([backends.HttpFailure("connection refused")])
    rig = make_rig(tmp_path, ollama=ollama)
    assert run_main(rig, "local", "--run", "r1") == cli.EXIT_ERROR
    err = capsys.readouterr().err
    assert "STOPPED, and it can be resumed" in err and "Run it again to resume" in err
    assert "start a new run ID" not in err and "Traceback" not in err


def test_a_run_that_cannot_be_resumed_says_start_a_new_run_id_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    other_model = {**anthropic_message(), "model": "claude-sonnet-5-5"}
    rig = make_rig(tmp_path, client=FakeAnthropic([other_model]))
    assert run_main(rig, "standard", "--run", "r1") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "THIS RUN CANNOT BE RESUMED" in err and "Start a new run ID" in err
    assert "Run it again to resume" not in err and "Traceback" not in err
    assert len(rig.charges()) == 1  # the reply that was saved was billed and charged


def test_a_changed_setup_says_start_a_new_run_id_too(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path)
    assert run_main(rig, "local", "--run", "r1") == cli.EXIT_OK
    text = rig.settings.read_text(encoding="utf-8")
    rig.settings.write_text(text.replace("num_ctx = 16384", "num_ctx = 8192"), encoding="utf-8")
    capsys.readouterr()
    assert run_main(rig, "local", "--run", "r1") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "THIS RUN CANNOT BE RESUMED" in err and "settings.num_ctx" in err
    assert "Start a new run ID" in err and "Traceback" not in err


@pytest.mark.parametrize(
    ("argv", "settings", "words"),
    [
        (
            ["standard", "--run", "r1"],
            {"pair": ("sigir-20141", "NCT00000001")},
            "not a TREC 2021 patient",
        ),
        (["standard", "--run", "r1"], {"typed": ["no"]}, "not exactly 'yes'"),
        (["standard", "--run", "r1"], {"prices_date": "2026-01-01"}, "re-read"),
        (["standard", "--run", "r1"], {"environ": {"ANTHROPIC_API_KEY": "x"}}, "ANTHROPIC_API_KEY"),
        (["local", "--run", "r1"], {"pair": None}, "pick-pair"),
        (["official", "--arm", "haiku"], {}, "the official send path is Phase 3's"),
    ],
    ids=[
        "test-patient",
        "declined",
        "stale-prices",
        "env-key",
        "no-pair",
        "official",
    ],
)
def test_a_refused_check_says_what_was_refused_and_that_nothing_was_sent(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    settings: dict[str, Any],
    words: str,
) -> None:
    rig = make_rig(tmp_path, **settings)
    assert run_main(rig, *argv) == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert err.startswith("REFUSED") and words in err
    assert "Nothing was sent." in err and "Traceback" not in err
    rig.nothing_sent()


def test_an_api_rejection_says_so_and_is_not_called_a_refused_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, client=FakeAnthropic([status_error(400)]))
    assert run_main(rig, "standard", "--run", "r1") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "REFUSED BY THE API" in err and "No reply was recorded" in err and "Traceback" not in err


def test_ctrl_c_exits_130_with_its_own_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, client=FakeAnthropic([anthropic_message(), KeyboardInterrupt()]))
    assert run_main(rig, "standard", "--run", "r1") == cli.EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "INTERRUPTED" in err and "Run the same command again to resume" in err
    assert len(rig.charges()) == 1


def test_an_unreadable_usage_after_a_stop_names_both(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    class OddThenStop(FakeAnthropic):
        """The first reply is saved with a usage that cannot be read; the second call is Ctrl-C."""

        def _create(self, **body: Any) -> Any:
            raw = super()._create(**body)  # raises the KeyboardInterrupt on the second call
            reply = {**anthropic_message(), "usage": None}
            message = SimpleNamespace(model="claude-haiku-5-5", model_dump=lambda mode: reply)
            return SimpleNamespace(parse=lambda: message, headers=raw.headers)

    rig = make_rig(tmp_path, client=OddThenStop([anthropic_message(), KeyboardInterrupt()]))
    assert run_main(rig, "standard", "--run", "r1") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "A PERSON MUST LOOK" in err and INC in err
    assert "It was raised while handling: KeyboardInterrupt" in err  # the stop is not lost
    assert rig.charges() == []  # nothing readable to charge


@pytest.mark.parametrize(
    ("error", "code", "words"),
    [
        (backends.RunStopped("x"), cli.EXIT_ERROR, "can be resumed"),
        (NotAnAnswer("x"), cli.EXIT_FAILED, "CANNOT BE RESUMED"),
        (store.RunSetupChanged("x"), cli.EXIT_FAILED, "CANNOT BE RESUMED"),
        (store.RequestChanged("x"), cli.EXIT_FAILED, "CANNOT BE RESUMED"),
        (backends.OllamaChanged("x"), cli.EXIT_FAILED, "CANNOT BE RESUMED"),
        (Refused("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (spend.SpendRefused("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (spend.Declined("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (gate.GateClosed("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (pricing.PriceError("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (backends.CountFailed("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (backends.OpenBatch("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (ledger.LedgerError("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (cli.SetupError("x"), cli.EXIT_FAILED, "REFUSED: x"),
        (backends.RequestRejected("x"), cli.EXIT_FAILED, "REFUSED BY THE API"),
        (spend.UnreadableUsage("x"), cli.EXIT_FAILED, "A PERSON MUST LOOK"),
        (backends.BatchError("x"), cli.EXIT_FAILED, "A PERSON MUST LOOK"),
        (KeyboardInterrupt(), cli.EXIT_INTERRUPTED, "INTERRUPTED"),
    ],
    ids=lambda value: type(value).__name__ if isinstance(value, BaseException) else None,
)
def test_each_kind_of_error_has_its_own_message_and_exit_code(
    error: BaseException, code: int, words: str
) -> None:
    said: list[str] = []
    assert cli.exit_code_for(error, said.append) == code
    assert words in said[0]


def test_an_error_that_is_not_one_of_ours_is_left_to_traceback() -> None:
    assert cli.exit_code_for(ZeroDivisionError("a bug"), lambda _line: None) is None
    assert cli.exit_code_for(ValueError("a bug"), lambda _line: None) is None


def test_the_three_kinds_of_stop_are_not_one_another() -> None:
    assert not issubclass(NotAnAnswer, backends.RunStopped)
    assert not issubclass(store.RunSetupChanged, backends.RunStopped)
    assert not issubclass(backends.RunStopped, NotAnAnswer)


def test_the_official_command_refuses_with_a_runner_that_would_read_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Without ``--dry-run`` it is refused before anything is read, even by a default ``Runner``."""
    assert cli.main(["official", "--arm", "base"]) == cli.EXIT_FAILED
    assert "nothing was read or sent" in capsys.readouterr().err


def test_a_command_without_its_run_id_and_an_unknown_argument_are_usage_errors() -> None:
    for argv in (
        ["standard"],
        ["batch-collect"],
        ["local"],
        ["pick-pair", "--bogus"],
        ["official"],
        ["official", "--arm", "gpt", "--dry-run"],  # `fine` and `teacher` are arms since Part 2
        ["official", "--arm", "haiku", "--anything"],
    ):
        with pytest.raises(SystemExit) as stop:
            cli.main(argv)
        assert stop.value.code == 2


# --- local: free, no key, resumable -------------------------------------------------------------


def test_local_runs_the_skeletons_pair_without_a_key_and_a_second_run_skips_everything(
    tmp_path: Path,
) -> None:
    ollama = FakeOllama()
    rig = make_rig(tmp_path, ollama=ollama)
    assert rig.runner.local("r1", None) == cli.EXIT_OK
    assert rig.events == []  # no getpass, no client
    assert sorted(store.saved_replies(rig.run_dir())) == sorted([INC, EXC])
    assert len(ollama.chat_bodies) == 2
    assert rig.runner.local("r1", None) == cli.EXIT_OK
    assert len(ollama.chat_bodies) == 2  # nothing re-sent
    assert any("skipped 2" in line for line in rig.said)
    assert rig.charges() == []  # a local run costs nothing


def test_local_with_pairs_draws_n_seeded_pairs_both_kinds(tmp_path: Path) -> None:
    ollama = FakeOllama()
    rig = make_rig(tmp_path, ollama=ollama, pair=None)
    assert rig.runner.local("resume-test", 3) == cli.EXIT_OK
    chosen = cli.draw_pairs(PAIRS, 3)
    expected = sorted(f"{p}__{n}__{k}" for p, n in chosen for k in ("inc", "exc"))
    assert sorted(store.saved_replies(rig.run_dir("resume-test"))) == expected
    assert len(ollama.chat_bodies) == 6


@pytest.mark.parametrize("pairs", [0, -1, 31])
def test_local_refuses_a_pair_count_outside_the_index(tmp_path: Path, pairs: int) -> None:
    rig = make_rig(tmp_path, ollama=FakeOllama())
    with pytest.raises(cli.SetupError, match="--pairs"):
        rig.runner.local("r1", pairs)


# --- the seeded draw and pick-pair ---------------------------------------------------------------


def test_the_draw_is_deterministic_distinct_and_independent_of_input_order() -> None:
    first = cli.draw_pairs(PAIRS, 10)
    assert first == cli.draw_pairs(PAIRS, 10)
    assert first == cli.draw_pairs(
        list(reversed(PAIRS)), 10
    )  # sorted inside, so order is irrelevant
    assert len(set(first)) == 10 and set(first) <= set(PAIRS)
    assert first != cli.draw_pairs(PAIRS, 10, seed=1)


def test_the_first_pair_drawn_is_the_same_whatever_the_count() -> None:
    assert (
        cli.draw_pairs(PAIRS, 1)[0] == cli.draw_pairs(PAIRS, 3)[0] == cli.draw_pairs(PAIRS, 30)[0]
    )
    assert cli.draw_pairs(PAIRS, 3) == cli.draw_pairs(PAIRS, 30)[:3]


def test_the_draw_is_pinned_so_a_change_of_algorithm_fails_loudly() -> None:
    """The seed is 20261207 (IMPLEMENTATION doc §9). ``random.Random(20261207).randrange(30)`` gives the
    positions 4, 25, 3, 29, 22 (run by hand); in the sorted 30-pair index those are NCT 5, 26 and 4.
    """
    assert cli.PAIR_SEED == 20261207
    assert cli.draw_pairs(PAIRS, 3) == [
        (TREC_ID, "NCT00000005"),
        (TREC_ID, "NCT00000026"),
        (TREC_ID, "NCT00000004"),
    ]


def test_the_real_index_has_15437_pairs_and_the_real_draw_is_pinned() -> None:
    """Reads the pinned inputs: skipped in CI by name, never locally. Nothing is written."""
    inputs.require("trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab")
    index = cli.trec_pair_index()
    assert len(index) == 15437 and index == sorted(index)
    skeleton = cli.draw_pairs(index, 1)
    assert skeleton == [("trec-20212", "NCT02917525")]  # what `pick-pair` will write in step 8
    built = cli.build_calls_for(skeleton)
    assert [(c.patient_id, c.nct_id, c.kind) for c in built] == [
        ("trec-20212", "NCT02917525", "inclusion"),
        ("trec-20212", "NCT02917525", "exclusion"),
    ]


def test_pick_pair_writes_the_skeleton_section_and_the_file_still_loads(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, pair=None)
    before = rig.settings.read_text(encoding="utf-8")
    assert rig.runner.pick_pair() == cli.EXIT_OK
    after = rig.settings.read_text(encoding="utf-8")
    assert after.startswith(before)  # appended: nothing above was touched
    drawn = cli.draw_pairs(PAIRS, 1)[0]
    pair = load_settings(rig.settings).skeleton
    assert pair is not None and (pair.patient_id, pair.nct_id, pair.seed) == (*drawn, 20261207)
    assert "Drawn by `pick-pair` on 2026-12-08" in after


def test_pick_pair_never_redraws(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)  # a pair is already there
    before = rig.settings.read_bytes()
    with pytest.raises(cli.SetupError, match="never redrawn"):
        rig.runner.pick_pair()
    assert rig.settings.read_bytes() == before


def test_the_real_settings_file_holds_the_pair_step_8_drew() -> None:
    # Until step 8 (2026-12-07) this test said the file held no pair; `pick-pair` then wrote this one.
    pair = load_settings(ROOT / "benchmark/settings/skeleton.toml").skeleton
    assert pair is not None
    assert (pair.patient_id, pair.nct_id, pair.seed) == ("trec-20212", "NCT02917525", 20261207)


def test_a_settings_file_with_a_malformed_skeleton_section_is_refused(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    rig.settings.write_text(
        rig.settings.read_text(encoding="utf-8") + 'extra = "no"\n', encoding="utf-8"
    )
    with pytest.raises(cli.SetupError, match="cannot read the settings"):
        rig.runner.standard("r1")


# --- models-check ------------------------------------------------------------------------------


def test_models_check_reads_the_three_ids_and_writes_the_evidence_once(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    assert rig.runner.models_check() == cli.EXIT_OK
    assert rig.client.retrieved == ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
    out = rig.runner.models_check_out
    assert out is not None
    record = json.loads(out.read_text(encoding="utf-8"))
    assert record["checked_on"] == "2026-12-08"
    assert [m["id"] for m in record["models"]] == list(cli.CLAUDE_MODEL_IDS)
    assert KEY not in out.read_text(encoding="utf-8")
    assert out.stat().st_mode & 0o222 == 0  # write-once: read-only
    assert rig.client.sent == [] and rig.client.counted == []  # free: no create, no count
    with pytest.raises(store.AlreadyWritten):
        rig.runner.models_check()


def test_models_check_writes_nothing_if_any_model_cannot_be_read(tmp_path: Path) -> None:
    client = FakeAnthropic()
    client.missing_models = {"claude-opus-5-5"}
    rig = make_rig(tmp_path, client=client)
    with pytest.raises(backends.ModelsCheckFailed, match="claude-opus-5-5"):
        rig.runner.models_check()
    out = rig.runner.models_check_out
    assert out is not None and not out.exists()


def test_models_check_writes_where_the_settings_inputs_say(tmp_path: Path) -> None:
    """With no path given, it is ``eval-v1.toml``'s ``[inputs] models_check``: Phase 2.5's, not Phase 1's."""
    rig = make_rig(tmp_path)
    settings = tmp_path / eval_settings.EVAL_SETTINGS
    settings.parent.mkdir(parents=True)
    settings.write_bytes((ROOT / eval_settings.EVAL_SETTINGS).read_bytes())
    rig.runner.models_check_out = None
    rig.runner.root = tmp_path
    assert rig.runner.models_check() == cli.EXIT_OK
    out = tmp_path / "docs/phases/evidence/phase-2.5/models-check.json"
    assert json.loads(out.read_text(encoding="utf-8"))["models"]
    assert eval_settings.load_eval_settings(settings).inputs.models_check == (
        eval_settings.MODELS_CHECK.as_posix()
    )


def test_models_check_refuses_unreadable_settings_before_the_key_is_asked_for(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    rig.runner.models_check_out = None
    rig.runner.root = tmp_path
    with pytest.raises(eval_settings.EvalSettingsError):
        rig.runner.models_check()
    assert rig.events == []


# --- the guarantees that hold for the whole module --------------------------------------------


def test_a_second_test_rig_shares_nothing_with_the_first(tmp_path: Path) -> None:
    one, two = make_rig(tmp_path / "one"), make_rig(tmp_path / "two")
    one.runner.standard("r1")
    assert two.client.sent == [] and len(two.charges()) == 0
    assert one.ledger_file != ROOT / ledger.LEDGER and one.runner.runs_base != ROOT / store.DEV_RUNS


# --- Opus's review of step 7 (2026-12-07): a charge is never lost under "nothing was sent" ---------------

FUTURE_ROW = "2026-12-09,balance,anthropic,,10.85,Console,a typo for 12-08"  # TODAY is 2026-12-08


@pytest.mark.parametrize("command", ["standard", "batch-submit"])
def test_a_ledger_row_after_today_is_refused_before_the_key_prompt(
    tmp_path: Path, command: str, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = make_rig(tmp_path, ledger_rows=(*ROOMY, FUTURE_ROW))
    before = rig.ledger_file.read_bytes()
    assert run_main(rig, command, "--run", "r1") == cli.EXIT_FAILED
    assert "dated 2026-12-09, after today" in capsys.readouterr().err
    assert rig.events == [] and rig.ledger_file.read_bytes() == before
    rig.nothing_sent()


def test_batch_collect_refuses_a_row_after_today_before_the_key_prompt(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    with rig.ledger_file.open("a", encoding="utf-8") as handle:
        handle.write(FUTURE_ROW + "\n")
    events = list(rig.events)
    with pytest.raises(spend.SpendRefused, match="after today"):
        rig.runner.batch_collect("r1")
    assert rig.events == events and backends.open_batches(rig.run_dir()) != []


def _spoil_ledger_during_send(rig: Rig, line: str) -> None:
    """While the replies go out, a row lands in the ledger that the charge's append will refuse."""
    record = rig.client.on_create
    assert record is not None

    def on_create(body: Any) -> None:
        record(body)
        if line not in rig.ledger_file.read_text(encoding="utf-8"):
            with rig.ledger_file.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    rig.client.on_create = on_create


@pytest.mark.parametrize(
    ("spoiler", "why"),
    [(FUTURE_ROW, "date order"), ("not,a,row", "row 5")],
    ids=["a-row-after-today", "a-malformed-row"],
)
def test_a_charge_that_cannot_be_appended_says_so_and_gives_the_row_never_nothing_was_sent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], spoiler: str, why: str
) -> None:
    rig = make_rig(tmp_path)
    _spoil_ledger_during_send(rig, spoiler)
    assert run_main(rig, "standard", "--run", "r1") == cli.EXIT_FAILED
    assert len(rig.client.sent) == 2  # both were sent and billed
    err = capsys.readouterr().err
    assert "THE CHARGE IS NOT IN THE LEDGER" in err and "$0.01" in err and why in err
    assert "Nothing was sent" not in err and "will NOT add it" in err and "Traceback" not in err
    (hand_row,) = [line for line in err.splitlines() if line.startswith("2026-12-08,charge,")]
    (row,) = ledger.parse_ledger(f"{HEADER}\n{hand_row}\n")  # the row to paste is a real ledger row
    assert (row.line, str(row.amount), row.source) == ("1", "0.01", "runner, billed usage")
    assert "run r1" in row.note and "2 billed replies" in row.note


def test_a_batch_charge_that_cannot_be_appended_is_safe_to_paste_and_to_collect_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig(tmp_path)
    submit_and_end(rig)
    good = rig.ledger_file.read_text(encoding="utf-8")
    real_collect = backends.batch_collect

    def collect_then_spoil(*args: Any, **kwargs: Any) -> Any:
        result = real_collect(*args, **kwargs)
        rig.ledger_file.write_text(good + "not,a,row\n", encoding="utf-8")
        return result

    monkeypatch.setattr(backends, "batch_collect", collect_then_spoil)
    assert run_main(rig, "batch-collect", "--run", "r1") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "THE CHARGE IS NOT IN THE LEDGER" in err and "run batch-collect again" in err
    assert "Nothing was sent" not in err
    (hand_row,) = [line for line in err.splitlines() if line.startswith("2026-12-08,charge,")]
    monkeypatch.setattr(backends, "batch_collect", real_collect)
    # He pastes the row by hand AND collects again: still one charge, because the row names the Batch.
    rig.ledger_file.write_text(good + hand_row + "\n", encoding="utf-8")
    assert rig.runner.batch_collect("r1") == cli.EXIT_OK
    assert len(rig.charges()) == 1


def test_a_run_holding_a_non_answer_is_refused_before_the_key_prompt_on_resume(
    tmp_path: Path,
) -> None:
    other_model = {**anthropic_message(), "model": "claude-sonnet-5-5"}
    rig = make_rig(tmp_path, client=FakeAnthropic([other_model]), typed=("yes", "yes"))
    with pytest.raises(ModelMismatch):
        rig.runner.standard("r1")
    events, ledger_before = list(rig.events), rig.ledger_file.read_bytes()
    with pytest.raises(NotAnAnswer):
        rig.runner.standard("r1")
    assert rig.events == events and rig.ledger_file.read_bytes() == ledger_before


def test_a_changed_setup_is_refused_before_the_key_prompt_on_resume(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, client=FakeAnthropic([anthropic_message(), status_error(400)]))
    with pytest.raises(backends.RequestRejected):
        rig.runner.standard("r1")
    text = rig.settings.read_text(encoding="utf-8")
    rig.settings.write_text(
        text.replace("max_tokens = 8000", "max_tokens = 9000"), encoding="utf-8"
    )
    events = list(rig.events)
    with pytest.raises(store.RunSetupChanged, match="max_tokens"):
        rig.runner.standard("r1")
    assert rig.events == events


def test_the_resume_precheck_writes_nothing_to_a_fresh_run(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, typed=("no",))
    with pytest.raises(spend.Declined):
        rig.runner.standard("r1")
    rig.nothing_sent()  # no run folder, so no run.json either
