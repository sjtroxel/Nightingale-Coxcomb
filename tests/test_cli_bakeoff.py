"""The runner's bake-off commands against fakes (Phase 2 step 5): ``pick-bakeoff``, ``local`` with its
overrides and ``--calls bakeoff``, and ``bakeoff-summary``.

Nothing here sends a request, reads a pinned input or a test-set file, or touches the real settings or
``benchmark/runs/``: every path is in ``tmp_path`` and Ollama is a fake. The made-up TREC world and the fake
run folders come from ``tests/bakeoff_fixtures.py``.
"""

from __future__ import annotations

import json
import tomllib
from collections.abc import Iterator, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, bakeoff, cli, store
from nightingale_coxcomb.run.records import (
    OllamaSettings,
    PhaseOneOllamaSettings,
    RunRecord,
    load,
    load_settings,
)
from tests.bakeoff_fixtures import NOT_JSON, Saved, full_reply, started, world, write_run
from tests.fake_backends import FakeOllama, ollama_ok
from tests.runs import SETTINGS, TREC_ID, a_call
from tests.test_cli import (
    PAIRS,
    TODAY,
    Rig,
    calls_for,
    make_rig,
    run_main,
    settings_without_the_pair,
)

ROOT = Path(__file__).resolve().parents[1]
GUARDED = ("benchmark/settings", "benchmark/runs")


@pytest.fixture(autouse=True)
def the_real_settings_and_runs_are_untouched() -> Iterator[None]:
    def snapshot() -> list[tuple[str, int]]:
        return sorted(
            (str(path), path.stat().st_size)
            for folder in GUARDED
            for path in (ROOT / folder).rglob("*")
            if path.is_file()
        )

    before = snapshot()
    yield
    assert snapshot() == before


# --- a bake-off settings file in the fake world ---------------------------------------------------


def request_ids() -> list[str]:
    """21 distinct request IDs in the fake TREC world of ``test_cli`` (patient ``trec-20211``): both kinds of
    the first ten pairs, then the fixed call, last."""
    first = [f"{TREC_ID}__{nct}__{kind}" for _, nct in PAIRS[:10] for kind in ("inc", "exc")]
    return [*first, f"{TREC_ID}__{PAIRS[10][1]}__exc"]


def bakeoff_file(path: Path, ids: list[str] | None = None) -> Path:
    ids = ids or request_ids()
    calls = ",\n".join(f'  "{request_id}"' for request_id in ids)
    path.write_text(
        settings_without_the_pair()
        + f'\n[bakeoff]\nseed = 20261209\nfixed_call = "{ids[-1]}"\ntest_set_largest = 29\n'
        + f"calls = [\n{calls},\n]\n",
        encoding="utf-8",
    )
    return path


def distinct(pairs: Sequence[cli.Pair]) -> list[MatchingCall]:
    """The rig's calls, each with its own user text, so the order a run sends them in can be read."""
    return [replace(call, user=f"USER {call.request_id}") for call in calls_for(pairs)]


def a_bakeoff_rig(tmp_path: Path, ollama: FakeOllama | None = None) -> tuple[Rig, Path, FakeOllama]:
    ollama = ollama or FakeOllama()
    rig = make_rig(tmp_path, ollama=ollama, pair=None)
    rig.runner.build_calls = distinct
    return rig, bakeoff_file(tmp_path / "bakeoff.toml"), ollama


def sent_order(ollama: FakeOllama) -> list[str]:
    return [body["messages"][1]["content"].removeprefix("USER ") for body in ollama.chat_bodies]


# --- local --calls bakeoff ------------------------------------------------------------------------


def test_local_over_the_bakeoff_runs_the_files_calls_in_the_files_order(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    assert rig.runner.local("b1", None, settings=settings, calls="bakeoff") == cli.EXIT_OK
    assert sent_order(ollama) == request_ids()
    assert sorted(store.saved_replies(rig.run_dir("b1"))) == sorted(request_ids())
    assert any("sent 21" in line for line in rig.said) and rig.events == []


def test_first_keeps_the_first_n_of_the_bakeoffs_calls(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    assert rig.runner.local("b3", None, settings=settings, calls="bakeoff", first=3) == cli.EXIT_OK
    assert sent_order(ollama) == request_ids()[:3]
    # a later, larger command resumes the same folder: the three are skipped, not re-sent
    assert rig.runner.local("b3", None, settings=settings, calls="bakeoff", first=5) == cli.EXIT_OK
    assert sent_order(ollama) == request_ids()[:5]
    assert any("skipped 3" in line for line in rig.said)


@pytest.mark.parametrize("first", [0, -1, 22])
def test_first_outside_the_calls_is_refused_before_anything_is_sent(
    tmp_path: Path, first: int
) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    with pytest.raises(cli.SetupError, match="--first must be between 1 and 21"):
        rig.runner.local("b1", None, settings=settings, calls="bakeoff", first=first)
    assert ollama.requests == [] and not rig.run_dir("b1").exists()


def test_first_without_calls_is_refused(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, ollama=FakeOllama())
    with pytest.raises(cli.SetupError, match=r"--first .* needs --calls"):
        rig.runner.local("r1", None, first=2)
    assert not rig.run_dir().exists()


def test_pairs_and_calls_cannot_be_combined(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    with pytest.raises(cli.SetupError, match="--pairs and --calls cannot be combined"):
        rig.runner.local("b1", 2, settings=settings, calls="bakeoff")
    assert ollama.requests == [] and not rig.run_dir("b1").exists()
    code = run_main(
        rig,
        "local",
        "--run",
        "b1",
        "--pairs",
        "2",
        "--calls",
        "bakeoff",
        "--settings",
        str(settings),
    )
    assert code == cli.EXIT_FAILED


def test_calls_takes_only_bakeoff(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    with pytest.raises(cli.SetupError, match="--calls takes `bakeoff`"):
        rig.runner.local("b1", None, settings=settings, calls="skeleton")
    assert ollama.requests == []


def test_calls_bakeoff_is_refused_when_the_settings_have_no_bakeoff_section(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, ollama=FakeOllama())  # the skeleton settings: no [bakeoff]
    with pytest.raises(cli.SetupError, match=r"no \[bakeoff\].*pick-bakeoff"):
        rig.runner.local("r1", None, calls="bakeoff")
    assert not rig.run_dir().exists()


def test_a_bakeoff_call_that_is_not_a_trec_2021_patients_is_refused_before_anything(
    tmp_path: Path,
) -> None:
    rig, _, ollama = a_bakeoff_rig(tmp_path)
    ids = [*request_ids()[:-2], "trec-20212__NCT00000001__inc", request_ids()[-1]]
    other = bakeoff_file(tmp_path / "other.toml", ids)
    with pytest.raises(Refused, match="trec-20212"):
        rig.runner.local("b1", None, settings=other, calls="bakeoff")
    assert ollama.requests == [] and not rig.run_dir("b1").exists()


def test_a_call_the_builder_does_not_make_is_refused(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    rig.runner.build_calls = lambda pairs: distinct(pairs)[:-1]
    with pytest.raises(cli.SetupError, match="did not make these bake-off calls"):
        rig.runner.local("b1", None, settings=settings, calls="bakeoff")
    assert ollama.requests == []


# --- the overrides --------------------------------------------------------------------------------


def test_the_overrides_reach_the_body_the_pin_and_the_provenance(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    code = run_main(
        rig,
        "local",
        "--run",
        "t1",
        "--settings",
        str(settings),
        "--calls",
        "bakeoff",
        "--first",
        "2",
        "--think",
        "--num-predict",
        "8192",
        "--presence-penalty",
        "1.5",
    )
    assert code == cli.EXIT_OK
    for body in ollama.chat_bodies:
        assert body["think"] is True
        assert body["options"]["num_predict"] == 8192 and body["options"]["presence_penalty"] == 1.5
        assert body["options"]["top_k"] == 20 and body["options"]["seed"] == 20261207
    pin = load(RunRecord, (rig.run_dir("t1") / "run.json").read_bytes())
    assert isinstance(pin.settings, OllamaSettings)
    assert (pin.settings.think, pin.settings.num_predict, pin.settings.presence_penalty) == (
        True,
        8192,
        1.5,
    )
    for request_id in request_ids()[:2]:
        part = store.read_reply(rig.run_dir("t1"), request_id).provenance.ollama
        assert part is not None
        assert (part.think, part.num_predict, part.presence_penalty) == (True, 8192, 1.5)
        assert part.size_bytes == 4_000_000_000 and part.size_vram_bytes == 4_000_000_000
        request = load_request(rig.run_dir("t1"), request_id)
        assert request["think"] is True and request["options"]["presence_penalty"] == 1.5


def load_request(directory: Path, request_id: str) -> dict[str, Any]:
    record = json.loads((directory / f"{request_id}.request.json").read_text(encoding="utf-8"))
    body: dict[str, Any] = record["body"]
    return body


def test_no_override_leaves_the_files_own_values(tmp_path: Path) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    rig.runner.local("t0", None, settings=settings, calls="bakeoff", first=1)
    (body,) = ollama.chat_bodies
    assert body["think"] is False and body["options"]["presence_penalty"] == 0
    assert body["options"]["num_predict"] == 4096 and body["model"] == "qwen3.5:4b"


def test_the_model_override_changes_the_model_asked_and_the_one_identity_is_read_for(
    tmp_path: Path,
) -> None:
    ollama = FakeOllama([ollama_ok(model="other:1b")] * 21)
    ollama.model = "other:1b"
    rig, settings, _ = a_bakeoff_rig(tmp_path, ollama)
    rig.runner.local("m1", None, settings=settings, calls="bakeoff", first=2, model="other:1b")
    assert {body["model"] for body in ollama.chat_bodies} == {"other:1b"}
    pin = load(RunRecord, (rig.run_dir("m1") / "run.json").read_bytes())
    assert pin.settings.model == "other:1b"
    part = store.read_reply(rig.run_dir("m1"), request_ids()[0]).provenance.ollama
    assert part is not None and part.model_digest == "d" * 64


@pytest.mark.parametrize(
    "override",
    [{"num_predict": 16384}, {"num_predict": 0}, {"presence_penalty": "x"}],
    ids=["no-room", "zero", "not-a-number"],
)
def test_an_override_that_does_not_validate_is_refused_before_anything_is_sent(
    tmp_path: Path, override: dict[str, object]
) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    with pytest.raises(cli.SetupError, match="overrides are refused"):
        rig.runner.local("t1", None, settings=settings, calls="bakeoff", **override)  # type: ignore[arg-type]
    assert ollama.requests == [] and not rig.run_dir("t1").exists()


def test_a_run_cannot_be_resumed_under_different_overrides_the_pin_does_its_job(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig, settings, ollama = a_bakeoff_rig(tmp_path)
    base = [
        "local",
        "--run",
        "p1",
        "--settings",
        str(settings),
        "--calls",
        "bakeoff",
        "--first",
        "1",
    ]
    assert run_main(rig, *base, "--think") == cli.EXIT_OK
    capsys.readouterr()
    assert run_main(rig, *base) == cli.EXIT_FAILED  # the same run, without --think
    err = capsys.readouterr().err
    assert "THIS RUN CANNOT BE RESUMED" in err and "settings.think: was True, now False" in err
    assert len(ollama.chat_bodies) == 1, "nothing was sent the second time"


def test_a_phase_one_folder_cannot_be_resumed_under_the_new_settings(tmp_path: Path) -> None:
    """A folder pinned the Phase 1 way (five fields) is refused by the pin, naming the four missing."""
    rig, settings, _ = a_bakeoff_rig(tmp_path)
    folder = rig.run_dir("old")
    folder.mkdir(parents=True)
    old_pin = load(RunRecord, (ROOT / "benchmark/runs/dev/skeleton-local/run.json").read_bytes())
    assert isinstance(old_pin.settings, PhaseOneOllamaSettings)
    (folder / "run.json").write_bytes(
        (ROOT / "benchmark/runs/dev/skeleton-local/run.json").read_bytes()
    )
    with pytest.raises(store.RunSetupChanged, match=r"settings\.top_k"):
        rig.runner.local("old", None, settings=settings, calls="bakeoff", first=1)


def test_a_failed_api_ps_read_is_said_once_by_the_command_and_the_run_finishes(
    tmp_path: Path,
) -> None:
    ollama = FakeOllama()
    ollama.ps = backends.HttpFailure("refused")
    rig, settings, _ = a_bakeoff_rig(tmp_path, ollama)
    assert rig.runner.local("n1", None, settings=settings, calls="bakeoff", first=4) == cli.EXIT_OK
    notes = [line for line in rig.said if line.startswith("note:")]
    assert len(notes) == 1 and "/api/ps" in notes[0]
    for request_id in request_ids()[:4]:
        part = store.read_reply(rig.run_dir("n1"), request_id).provenance.ollama
        assert part is not None and part.size_bytes is None and part.size_vram_bytes is None


# --- pick-bakeoff ---------------------------------------------------------------------------------


def a_picking_rig(tmp_path: Path) -> Rig:
    rig = make_rig(tmp_path, pair=None)
    counts = {
        "trec-202103__NCT00030002__exc": 29,
        "trec-202105__NCT00050001__exc": 29,
        "trec-202102__NCT00020003__inc": 141,
        "trec-202101__NCT00010001__inc": 0,
    }
    rig.runner.all_calls = lambda: world(trials_per_patient=4, counts=counts)
    rig.runner.bakeoff_path = tmp_path / "settings" / "bakeoff.toml"
    rig.runner.bakeoff_path.parent.mkdir()
    return rig


def test_pick_bakeoff_writes_the_file_once_and_prints_ids_counts_and_patients(
    tmp_path: Path,
) -> None:
    rig = a_picking_rig(tmp_path)
    assert rig.runner.pick_bakeoff() == cli.EXIT_OK
    path = rig.runner.bakeoff_path
    settings = load_settings(path)
    assert settings.bakeoff is not None
    draw = bakeoff.draw_bakeoff(rig.runner.all_calls(), test_set_largest=29)
    assert settings.bakeoff.calls == draw.calls
    assert path.read_text(encoding="utf-8") == bakeoff.render_toml(
        draw, load_settings(rig.settings), TODAY
    )
    assert settings.bakeoff.fixed_call == "trec-202103__NCT00030002__exc"
    printed = "\n".join(rig.said)
    for request_id in draw.calls:
        count = draw.criteria[request_id]
        noun = "criterion" if count == 1 else "criteria"
        assert f"{request_id}: {count} {noun}" in printed
    assert all(patient in printed for patient in draw.patients)
    assert "(the fixed call)" in printed and "no call has more criteria than" in printed
    assert len([line for line in rig.said if "__NCT" in line and line.startswith("  ")]) == 21
    assert all(draw.criteria[request_id] <= 29 for request_id in draw.calls)


def test_pick_bakeoff_refuses_when_the_file_exists_before_anything_is_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.bakeoff_path.write_text("# his\n", encoding="utf-8")
    rig.settings.unlink()  # a read of the settings would fail differently

    def forbidden() -> list[MatchingCall]:
        raise AssertionError("the draw's inputs were read before the existence check")

    rig.runner.all_calls = forbidden
    assert run_main(rig, "pick-bakeoff") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "already exists" in err and "never redrawn" in err and "Nothing was sent" in err
    assert rig.runner.bakeoff_path.read_text(encoding="utf-8") == "# his\n"


def test_pick_bakeoff_a_second_call_refuses_and_leaves_the_first_alone(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.pick_bakeoff()
    first = rig.runner.bakeoff_path.read_bytes()
    with pytest.raises(cli.SetupError, match="already exists"):
        rig.runner.pick_bakeoff()
    assert rig.runner.bakeoff_path.read_bytes() == first


def test_pick_bakeoff_draws_under_the_runners_largest_count(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.test_set_largest = 4
    rig.runner.pick_bakeoff()
    chosen = load_settings(rig.runner.bakeoff_path).bakeoff
    assert chosen is not None and chosen.test_set_largest == 4
    # at 4 the most criteria any call has is 4, shared; the lowest request ID is the fixed call
    assert chosen.fixed_call == "trec-202101__NCT00010001__exc"
    drawn = bakeoff.draw_bakeoff(rig.runner.all_calls(), test_set_largest=4)
    assert all(drawn.criteria[request_id] <= 4 for request_id in chosen.calls)


def test_a_draw_that_fails_writes_nothing(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.all_calls = lambda: world(patients=4, trials_per_patient=1)
    with pytest.raises(bakeoff.BakeoffError, match="fewer than 5"):
        rig.runner.pick_bakeoff()
    assert not rig.runner.bakeoff_path.exists()


def test_pick_bakeoff_is_a_command_and_exits_0(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    assert run_main(rig, "pick-bakeoff") == cli.EXIT_OK
    assert (
        tomllib.loads(rig.runner.bakeoff_path.read_text(encoding="utf-8"))["bakeoff"]["seed"]
        == 20261209
    )


def test_the_runners_largest_count_is_the_test_set_records() -> None:
    """The literal in run/cli.py (kept there so no run/ module names the test set's folder) must equal the
    test set's record; a rebuilt test set with another largest count fails here, not silently."""
    record = tomllib.loads(Path("benchmark/testset/testset-v1.toml").read_text(encoding="utf-8"))
    assert cli.TEST_SET_LARGEST == record["calls"]["largest_criterion_count"] == 29
    assert cli.Runner().test_set_largest == cli.TEST_SET_LARGEST
    assert Path("benchmark/settings/bakeoff.toml") == cli.BAKEOFF_SETTINGS
    assert cli.Runner().bakeoff_path == cli.BAKEOFF_SETTINGS


# --- bakeoff-summary ------------------------------------------------------------------------------


def a_summary_rig(tmp_path: Path) -> tuple[Rig, FakeOllama]:
    ollama = FakeOllama()
    rig = make_rig(tmp_path, ollama=ollama, pair=None)
    calls = [replace(a_call(f"NCT0000000{n}"), criterion_count=2) for n in range(1, 4)]
    exported = SETTINGS.ollama.model_copy(update={"model": "nc-qwen3.5-4b-base:latest"})
    write_run(
        rig.runner.runs_base,
        "lib",
        [Saved(c, full_reply(2), started=started(i + 1)) for i, c in enumerate(calls)],
    )
    write_run(
        rig.runner.runs_base,
        "exp",
        [
            Saved(c, full_reply(2) if i < 2 else NOT_JSON, started=started(i + 1))
            for i, c in enumerate(calls)
        ],
        settings=exported,
    )
    return rig, ollama


def test_bakeoff_summary_prints_a_row_per_run_and_the_comparison_and_sends_nothing(
    tmp_path: Path,
) -> None:
    rig, ollama = a_summary_rig(tmp_path)
    assert (
        run_main(rig, "bakeoff-summary", "--runs", "lib", "exp", "--compare", "lib", "exp")
        == cli.EXIT_OK
    )
    lines = rig.said
    assert lines[0] == bakeoff.HEADER and lines[1] == bakeoff.RULE
    assert lines[2].startswith("| lib |") and lines[3].startswith("| exp |")
    assert "3 of 3" in lines[2] and "2 of 3" in lines[3]
    assert any(line.startswith("compare lib (library) with exp (exported)") for line in lines)
    assert any("PASSES" in line and "DOES NOT" not in line for line in lines)
    assert ollama.requests == [] and ollama.chat_bodies == [] and rig.events == []


def test_bakeoff_summary_without_compare_prints_only_the_table(tmp_path: Path) -> None:
    rig, _ = a_summary_rig(tmp_path)
    assert run_main(rig, "bakeoff-summary", "--runs", "exp") == cli.EXIT_OK
    assert len(rig.said) == 3 and not any(line.startswith("compare") for line in rig.said)


def test_bakeoff_summary_compare_can_name_runs_outside_the_runs_list(tmp_path: Path) -> None:
    rig, _ = a_summary_rig(tmp_path)
    assert (
        run_main(rig, "bakeoff-summary", "--runs", "lib", "--compare", "lib", "exp") == cli.EXIT_OK
    )
    assert len(rig.said) == 2 + 1 + 4


def test_bakeoff_summary_refuses_a_missing_run_a_bad_id_and_mismatched_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig, _ = a_summary_rig(tmp_path)
    assert run_main(rig, "bakeoff-summary", "--runs", "nope") == cli.EXIT_FAILED
    assert "no run 'nope' to read" in capsys.readouterr().err
    assert run_main(rig, "bakeoff-summary", "--runs", "Bad_ID") == cli.EXIT_FAILED
    assert "must match" in capsys.readouterr().err
    other = SETTINGS.ollama.model_copy(update={"presence_penalty": 1.5})
    write_run(
        rig.runner.runs_base,
        "pen",
        [
            Saved(
                replace(a_call("NCT00000001"), criterion_count=2), full_reply(2), started=started(1)
            )
        ],
        settings=other,
    )
    assert (
        run_main(rig, "bakeoff-summary", "--runs", "lib", "--compare", "lib", "pen")
        == cli.EXIT_FAILED
    )
    assert "did not use the same calls" in capsys.readouterr().err


def test_the_summary_command_is_usage_checked() -> None:
    for argv in (["bakeoff-summary"], ["bakeoff-summary", "--runs"], ["pick-bakeoff", "--bogus"]):
        with pytest.raises(SystemExit) as stop:
            cli.main(argv)
        assert stop.value.code == 2


def test_the_settings_type_is_unchanged_for_the_skeleton_commands(tmp_path: Path) -> None:
    """``local`` with no new flag is what it was: the skeleton's pair, the skeleton's settings."""
    ollama = FakeOllama()
    rig = make_rig(tmp_path, ollama=ollama)
    assert rig.runner.local("s1", None) == cli.EXIT_OK
    assert len(ollama.chat_bodies) == 2
    pin = load(RunRecord, (rig.run_dir("s1") / "run.json").read_bytes())
    assert isinstance(pin.settings, OllamaSettings) and pin.settings.top_k == 20
