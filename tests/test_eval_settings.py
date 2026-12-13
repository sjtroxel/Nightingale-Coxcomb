"""The official settings file (Phase 2.5 IMPLEMENTATION doc §6.5): built from its sources, written once, read
strictly. The real sources are the committed files, so these tests also check that the values the rules chose
are the ones the file carries."""

from __future__ import annotations

import json
import shutil
import tomllib
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from nightingale_coxcomb.instrument.intervals import SEED
from nightingale_coxcomb.run import cli, pilot, store
from nightingale_coxcomb.run import eval_settings as es

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / pilot.SUMMARY_JSON
RECORD = ROOT / es.EXPORT_RECORD
PROOF = ROOT / es.LOCAL_PROOF
PILOT_TOML = ROOT / pilot.PILOT_SETTINGS


def _summary() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(SUMMARY.read_text(encoding="utf-8"))
    return data


def _built() -> es.EvalSettings:
    return es.build(
        _summary(),
        RECORD.read_text(encoding="utf-8"),
        json.loads(PROOF.read_text(encoding="utf-8")),
        pilot_seed=20261210,
    )


def test_the_settings_carry_what_the_pilots_rules_chose() -> None:
    built = _built()
    summary = _summary()
    assert built.claude.effort == summary["rule_1"]["chosen"] == "high"
    assert built.claude.max_tokens == summary["rule_2"]["max_tokens"] == 6000
    assert built.claude.extra_haiku_runs == summary["rule_3"]["extra_haiku_runs"] == 4
    assert built.claude.models == dict(pilot.MODELS)
    assert built.claude.fallbacks == "none"


def test_the_local_section_is_read_from_the_export_record_and_the_proof() -> None:
    local = _built().local
    assert local.base_model == "nc-qwen3.5-4b-base"
    assert local.base_digest == "2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1"
    assert local.gguf_sha256 == "added93fb73e9a0db709b49e8373d7d684b45e15f14e8a1f37061b32a5cc8718"
    assert local.quantization == "Q4_K_M"
    assert local.ollama_version == "0.40.22"  # from the proof, not the record (changed 2026-12-13)
    assert (local.num_ctx, local.num_predict) == (16384, 8192)
    assert (local.top_k, local.top_p, local.presence_penalty, local.think) == (20, 0.95, 0.0, False)
    assert local.seed == SEED


def test_the_seeds_are_the_ones_already_in_force() -> None:
    seeds = _built().seeds
    pilot_seed = tomllib.loads(PILOT_TOML.read_text(encoding="utf-8"))["pilot"]["seed"]
    assert (seeds.bootstrap, seeds.held_out_slice) == (SEED, 20261202)
    assert seeds.pilot == pilot_seed == 20261210


def test_the_rendered_file_reads_back_to_the_same_settings(tmp_path: Path) -> None:
    built = _built()
    text = es.render(built)
    es.check_round_trip(built, text)
    path = tmp_path / "eval-v1.toml"
    path.write_text(text, encoding="utf-8")
    assert es.load_eval_settings(path) == built


def test_a_rule_that_chose_nothing_refuses_the_settings() -> None:
    summary = _summary()
    summary["rule_1"]["chosen"] = None
    with pytest.raises(es.EvalSettingsError, match="chose no effort level"):
        es.claude_from_summary(summary)


def test_a_record_naming_two_digests_is_refused() -> None:
    record = RECORD.read_text(encoding="utf-8") + "\nmanifest digest `" + "0" * 64 + "`\n"
    with pytest.raises(es.EvalSettingsError, match="manifest digest 2 ways"):
        es.local_from_record(record, json.loads(PROOF.read_text(encoding="utf-8")), seed=SEED)


# *Added 2026-12-13:* Ollama's version comes from a proof that passed, on the export record's model.
def _proof() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(PROOF.read_text(encoding="utf-8"))
    return data


@pytest.mark.parametrize(
    ("part", "key", "value", "words"),
    [
        ("proof_call", "refused", True, "did not pass"),
        ("proof_call", "window_check", "over", "did not pass"),
        ("identity", "model_digest", "0" * 64, "not the export record's"),
        ("identity", "quantization", "Q8_0", "not the export record's"),
        ("identity", "version", "latest", "not a version"),
        ("identity", "version", None, "not a version"),
    ],
)
def test_a_proof_that_failed_or_measured_another_model_is_refused(
    part: str, key: str, value: object, words: str
) -> None:
    proof = _proof()
    proof[part][key] = value
    with pytest.raises(es.EvalSettingsError, match=words):
        es.local_from_record(RECORD.read_text(encoding="utf-8"), proof, seed=SEED)


def test_the_record_still_says_the_export_was_made_on_0_40_21() -> None:
    # The export record is history and stays true; the version in force is the proof's.
    assert "Ollama 0.40.21 (the Windows app)" in RECORD.read_text(encoding="utf-8")


def _as_dict() -> dict[str, Any]:
    return tomllib.loads(es.render(_built()))


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("claude", "effort", "low"),
        ("claude", "max_tokens", 6100),
        ("claude", "extra_haiku_runs", 5),
        ("claude", "fallbacks", "default"),
        ("claude", "models", {"haiku": "claude-haiku-5-5"}),
        ("local", "think", True),
        ("local", "base_digest", "2270a565"),
        ("local", "num_predict", 16384),
        ("local", "num_ctx", 1024),
    ],
)
def test_a_bad_value_is_refused(section: str, key: str, value: object) -> None:
    data = _as_dict()
    data[section][key] = value
    with pytest.raises(ValidationError):
        es.EvalSettings.model_validate(data)


def test_an_unknown_or_missing_key_is_refused() -> None:
    data = _as_dict()
    data["claude"]["temperature"] = 0
    with pytest.raises(ValidationError):
        es.EvalSettings.model_validate(data)
    data = _as_dict()
    del data["seeds"]["pilot"]
    with pytest.raises(ValidationError):
        es.EvalSettings.model_validate(data)


def _runner(tmp_path: Path, said: list[str], *, with_summary: bool = True) -> cli.Runner:
    summary = tmp_path / "pilot-summary.json"
    if with_summary:
        shutil.copyfile(SUMMARY, summary)
    return cli.Runner(
        say=said.append,
        pilot_path=PILOT_TOML,
        pilot_summary_out=summary,
        eval_settings_out=tmp_path / "settings" / "eval-v1.toml",
        export_record=RECORD,
        local_proof=PROOF,
    )


def test_write_settings_writes_the_file_once(tmp_path: Path) -> None:
    said: list[str] = []
    runner = _runner(tmp_path, said)
    assert cli.main(["pilot-summary", "--write-settings"], runner=runner) == cli.EXIT_OK
    written = runner.eval_settings_out
    loaded = es.load_eval_settings(written)
    assert (loaded.claude.effort, loaded.claude.max_tokens) == ("high", 6000)
    assert loaded.inputs.pilot_summary == runner.pilot_summary_out.as_posix()
    with pytest.raises(store.AlreadyWritten):
        runner.pilot_write_settings()
    assert cli.main(["pilot-summary", "--write-settings"], runner=runner) == cli.EXIT_FAILED


def test_write_settings_is_refused_before_the_summary_is_written(tmp_path: Path) -> None:
    said: list[str] = []
    runner = _runner(tmp_path, said, with_summary=False)
    with pytest.raises(es.EvalSettingsError, match="run `pilot-summary --write` first"):
        runner.pilot_write_settings()
    assert not runner.eval_settings_out.exists()


def test_write_and_write_settings_are_separate_steps(tmp_path: Path) -> None:
    said: list[str] = []
    with pytest.raises(SystemExit):
        cli.main(["pilot-summary", "--write", "--write-settings"], runner=_runner(tmp_path, said))
