"""The official settings file, ``benchmark/settings/eval-v1.toml``: read, and written once from its sources.

Phase 2.5 IMPLEMENTATION doc §6.5. **Every value comes from a file, never from a doc or from memory:**

- the Claude arms' effort, ``max_tokens`` and the extra Haiku runs from the pilot's written summary
  (``docs/phases/evidence/phase-2.5/pilot-summary.json``; the three rules of §6, his confirmation on
  2026-12-11 recorded in the IMPLEMENTATION doc's §14a and in ``pilot-summary.md``);
- the local arms' model, digests and quantization from the export record (``benchmark/export/record.md``), and
  the context size, the reply cap and **Ollama's version** from the local proof (``LOCAL_PROOF``);
- the seeds from where they already live (``instrument/intervals.py`` and ``pilot.toml``), and the held-out
  slice's from ``planning/07`` §3.

*Changed 2026-12-13 (his decision, Phase 2.5 step 4's review): Ollama updated itself to 0.40.22, and he
chose to stay on it.* The proof was re-run on 0.40.22 into ``evidence/phase-2.5/``; the version is read now
from the proof's own ``identity`` (what ``/api/version`` said as it ran), not the export record, which
says truly that the export was made on 0.40.21. The proof is refused unless it passed, and unless the model it
measured has the record's digest and quantization. Phase 2's proof stays where it is.

**The file is written once** (``store.write_once``, refused if it exists) and frozen at the lock.
``EvalSettings`` reads it: every field is required and an unknown key is refused, so nothing is defaulted.

The local sampling options are the ones ``planning/07`` §5 fixes (Phase 2 D3, 2026-12-09, his): ``top_k`` 20,
``top_p`` 0.95, ``presence_penalty`` 0, thinking off for both local arms (``planning/07`` §5, ``08`` M2). The
local seed is the evaluation seed (smaller choice 6).
"""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

from nightingale_coxcomb.instrument.intervals import SEED as BOOTSTRAP_SEED
from nightingale_coxcomb.run import pilot
from nightingale_coxcomb.run.records import FLOOR_CTX

EVAL_SETTINGS = Path("benchmark/settings/eval-v1.toml")
EXPORT_RECORD = Path("benchmark/export/record.md")
LOCAL_PROOF = Path("docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json")
MODELS_CHECK = Path("docs/phases/evidence/phase-2.5/models-check.json")

LOCAL_HOST = "http://localhost:11434"
LOCAL_TOP_K = 20
LOCAL_TOP_P = 0.95
LOCAL_PRESENCE_PENALTY = 0.0
HELD_OUT_SLICE_SEED = 20261202  # planning/07 §3, "Held-out training slice"

_SHA256 = re.compile(r"[0-9a-f]{64}")
_VERSION = re.compile(r"\d+\.\d+\.\d+")


class EvalSettingsError(Exception):
    """The settings cannot be written or read as asked. Nothing was written."""


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ClaudeArms(_Frozen):
    """The three Claude arms: one effort and one ``max_tokens`` for all three (``planning/07`` §5)."""

    models: dict[str, str]
    effort: Literal["medium", "high"]  # never `low` unless he chooses it (planning/07 §5)
    max_tokens: int
    extra_haiku_runs: int
    fallbacks: Literal["none"]

    @model_validator(mode="after")
    def _sane(self) -> Self:
        if dict(self.models) != dict(pilot.MODELS):
            raise ValueError(f"the Claude arms are {dict(pilot.MODELS)}, not {self.models}")
        if self.max_tokens <= 0 or self.max_tokens % pilot.ROUND_TO:
            raise ValueError(f"max_tokens is a positive multiple of {pilot.ROUND_TO}")
        if not 0 <= self.extra_haiku_runs <= pilot.EXTRA_HAIKU_RUNS:
            raise ValueError(f"extra_haiku_runs is 0 to {pilot.EXTRA_HAIKU_RUNS}")
        return self


class LocalArms(_Frozen):
    """Arms 4 and 5 share everything here but the model (the fine-tuned arm's model is Phase 4's)."""

    host: str
    base_model: str
    base_digest: str
    gguf_sha256: str
    quantization: str
    ollama_version: str
    num_ctx: int
    num_predict: int
    seed: int
    top_k: int
    top_p: float
    presence_penalty: float
    think: Literal[False]  # thinking off for both local arms (planning/07 §5)

    @model_validator(mode="after")
    def _sane(self) -> Self:
        if not self.host.startswith(("http://", "https://")):
            raise ValueError(f"host must be an http(s) URL: {self.host!r}")
        for name in ("base_digest", "gguf_sha256"):
            if not _SHA256.fullmatch(getattr(self, name)):
                raise ValueError(f"{name} is a 64-character lowercase hex digest")
        if self.num_ctx < FLOOR_CTX or not 0 < self.num_predict < self.num_ctx:
            raise ValueError("num_ctx must be at least the floor, and num_predict inside it")
        if self.top_k < 0 or not 0 <= self.top_p <= 1:
            raise ValueError("top_k must not be negative, and top_p is between 0 and 1")
        return self


class Seeds(_Frozen):
    bootstrap: int
    held_out_slice: int
    pilot: int


class Inputs(_Frozen):
    pilot_summary: str
    models_check: str
    local_proof: str


class EvalSettings(_Frozen):
    claude: ClaudeArms
    local: LocalArms
    seeds: Seeds
    inputs: Inputs


def load_eval_settings(path: Path = EVAL_SETTINGS) -> EvalSettings:
    """The official settings. A missing or unknown key is an error: nothing is defaulted."""
    try:
        return EvalSettings.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:  # pydantic's ValidationError is a ValueError
        raise EvalSettingsError(f"cannot read the official settings {path}: {error}") from error


# --- reading the sources -------------------------------------------------------------------------


def _one(pattern: str, text: str, what: str) -> str:
    found = re.findall(pattern, text)
    if len(set(found)) != 1:
        raise EvalSettingsError(
            f"the export record names {what} {len(set(found))} ways, not once: {sorted(set(found))}"
        )
    return str(found[0])


def _proof_version(proof: Mapping[str, Any], digest: str, quantization: str) -> str:
    """Ollama's version from a proof that passed on the record's model. Refused otherwise."""
    identity, call = proof.get("identity"), proof.get("proof_call")
    if not isinstance(identity, Mapping) or not isinstance(call, Mapping):
        raise EvalSettingsError("the local proof has no 'identity' or no 'proof_call'")
    if call.get("refused") is not False or call.get("window_check") != "ok":
        raise EvalSettingsError(
            f"the local proof did not pass: refused {call.get('refused')!r}, "
            f"window check {call.get('window_check')!r}"
        )
    if (identity.get("model_digest"), identity.get("quantization")) != (digest, quantization):
        raise EvalSettingsError(
            f"the local proof measured {identity.get('model_digest')!r} "
            f"({identity.get('quantization')!r}), not the export record's {digest} ({quantization})"
        )
    version = identity.get("version")
    if not isinstance(version, str) or not _VERSION.fullmatch(version):
        raise EvalSettingsError(f"the local proof's Ollama version is not a version: {version!r}")
    return version


def local_from_record(record: str, proof: Mapping[str, Any], seed: int) -> LocalArms:
    """The local arms' section: the model from the export record's text; sizes and version from the proof."""
    settings = proof.get("settings")
    if not isinstance(settings, Mapping):
        raise EvalSettingsError("the local proof has no 'settings' object")
    digest = _one(r"manifest digest `([0-9a-f]{64})`", record, "the manifest digest")
    quantization = _one(r"Quantize to `([A-Za-z0-9_]+)`", record, "the quantization")
    return LocalArms(
        host=LOCAL_HOST,
        base_model=_one(r"ollama create ([A-Za-z0-9._:-]+)", record, "the model"),
        base_digest=digest,
        gguf_sha256=_one(r"\.gguf` \*\*[\d,]+ bytes, SHA-256 `([0-9a-f]{64})`", record, "the GGUF"),
        quantization=quantization,
        ollama_version=_proof_version(proof, digest, quantization),
        num_ctx=int(settings["num_ctx"]),
        num_predict=int(settings["num_predict"]),
        seed=seed,
        top_k=LOCAL_TOP_K,
        top_p=LOCAL_TOP_P,
        presence_penalty=LOCAL_PRESENCE_PENALTY,
        think=False,
    )


def claude_from_summary(summary: Mapping[str, Any]) -> ClaudeArms:
    """The Claude arms' section, read from the pilot's written summary. Refused if a rule chose nothing."""
    chosen = summary["rule_1"]["chosen"]
    if chosen is None:
        raise EvalSettingsError(
            "the pilot's Rule 1 chose no effort level: the decision is his (§6.1), and the settings "
            "are not written until he makes it"
        )
    return ClaudeArms(
        models=dict(pilot.MODELS),
        effort=chosen,
        max_tokens=int(summary["rule_2"]["max_tokens"]),
        extra_haiku_runs=int(summary["rule_3"]["extra_haiku_runs"]),
        fallbacks="none",
    )


def build(
    summary: Mapping[str, Any],
    record: str,
    proof: Mapping[str, Any],
    pilot_seed: int,
    *,
    pilot_summary: Path = pilot.SUMMARY_JSON,
    models_check: Path = MODELS_CHECK,
    local_proof: Path = LOCAL_PROOF,
) -> EvalSettings:
    return EvalSettings(
        claude=claude_from_summary(summary),
        local=local_from_record(record, proof, seed=BOOTSTRAP_SEED),
        seeds=Seeds(bootstrap=BOOTSTRAP_SEED, held_out_slice=HELD_OUT_SLICE_SEED, pilot=pilot_seed),
        inputs=Inputs(
            pilot_summary=pilot_summary.as_posix(),
            models_check=models_check.as_posix(),
            local_proof=local_proof.as_posix(),
        ),
    )


# --- writing ---------------------------------------------------------------------------------------


def _q(text: str) -> str:
    return json.dumps(text)  # a TOML basic string is a JSON string for these values


def render(settings: EvalSettings) -> str:
    """The file's text. Read back and compared before it is written (``check_round_trip``)."""
    c, lo, s, i = settings.claude, settings.local, settings.seeds, settings.inputs
    models = ", ".join(f"{arm} = {_q(model)}" for arm, model in c.models.items())
    return "\n".join(
        [
            "# The official settings (Phase 2.5 IMPLEMENTATION doc §6.5). Written once by",
            "# `pilot-summary --write-settings` from the files in [inputs] and the export record; frozen at the",
            "# lock. Never edited by hand: a change is a new file, a new lock and a new tag.",
            "",
            "[claude]  # the three Claude arms; effort, max_tokens and extra_haiku_runs by the pilot's three rules",
            f"models = {{ {models} }}",
            f"effort = {_q(c.effort)}",
            f"max_tokens = {c.max_tokens}",
            f"extra_haiku_runs = {c.extra_haiku_runs}  # his confirmation, 2026-12-11",
            f"fallbacks = {_q(c.fallbacks)}  # planning/07 §5",
            "",
            "[local]  # arms 4 and 5 share everything here but the model",
            f"host = {_q(lo.host)}",
            f"base_model = {_q(lo.base_model)}",
            f"base_digest = {_q(lo.base_digest)}",
            f"gguf_sha256 = {_q(lo.gguf_sha256)}",
            f"quantization = {_q(lo.quantization)}",
            f"ollama_version = {_q(lo.ollama_version)}",
            f"num_ctx = {lo.num_ctx}",
            f"num_predict = {lo.num_predict}",
            f"seed = {lo.seed}  # the evaluation seed (smaller choice 6)",
            f"top_k = {lo.top_k}",
            f"top_p = {lo.top_p}",
            f"presence_penalty = {lo.presence_penalty}",
            f"think = {str(lo.think).lower()}",
            "",
            "[seeds]  # every seed the analysis or a later draw uses (planning/07 §3)",
            f"bootstrap = {s.bootstrap}  # instrument/intervals.py SEED; also the memorization probe's",
            f"held_out_slice = {s.held_out_slice}",
            f"pilot = {s.pilot}  # for the record",
            "",
            "[inputs]  # what the settings came from",
            f"pilot_summary = {_q(i.pilot_summary)}",
            f"models_check = {_q(i.models_check)}  # written on tag day (§11 step 1)",
            f"local_proof = {_q(i.local_proof)}",
            "",
        ]
    )


def check_round_trip(settings: EvalSettings, text: str) -> None:
    """The rendered text must read back to exactly the settings it was rendered from."""
    read = EvalSettings.model_validate(tomllib.loads(text))
    if read != settings:
        raise EvalSettingsError("the rendered settings do not read back to the same values")
