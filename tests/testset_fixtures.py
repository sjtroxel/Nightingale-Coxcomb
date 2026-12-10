"""Shared builders for the test set's readers, the SIGIR loader, the extract and its command (Phase 2 step 1).

Nothing here reads a real input. The parquet rows carry **sentinel strings** where a real file holds text, so
each test can prove a reader never lets a column it was not asked for reach a record or an error; the
``MUST-NOT-BE-PRINTED`` markers stand for a patient's, a criterion's and a trial's text, so a test of the
command can prove none of them is printed.

``write_world`` builds a small made-up copy of the three inputs the extract command reads (the label file, the
SIGIR file and ``trial_info.json``) and a manifest that names them, all in a temporary folder.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.request_builder import Kind
from tests.label_fixtures import SENTINEL, parquet_bytes

PATIENT_TEXT = "PATIENT-NOTE-MUST-NOT-BE-PRINTED"
CRITERION_TEXT = "CRITERION-TEXT-MUST-NOT-BE-PRINTED"
TRIAL_TEXT = "TRIAL-TEXT-MUST-NOT-BE-PRINTED"
NEVER_PRINTED = (PATIENT_TEXT, CRITERION_TEXT, TRIAL_TEXT, SENTINEL)

# The six columns the answer side of the label file holds: the readers here never ask for them.
ANSWER_COLUMNS = (
    "expert_eligibility",
    "expert_sentences",
    "gpt4_eligibility",
    "gpt4_sentences",
    "gpt4_explanation",
    "explanation_correctness",
)


def fixture_row(
    annotation_id: int,
    patient: str = "patient-0",
    trial: str = "NCT00000001",
    kind: Kind = "inclusion",
    *,
    note: str = f"1. {PATIENT_TEXT}.",
    criterion_text: str | None = f"{CRITERION_TEXT} for rule {{n}}",
) -> dict[str, Any]:
    """One row of the label file: every answer column holds the sentinel, as a real file holds an answer."""
    text = None if criterion_text is None else criterion_text.replace("{n}", str(annotation_id))
    return {
        "annotation_id": annotation_id,
        "patient_id": patient,
        "trial_id": trial,
        "criterion_type": kind,
        "criterion_text": text,
        "note": note,
        **dict.fromkeys(ANSWER_COLUMNS, SENTINEL),
        "trial_title": f"{SENTINEL} title",
        "training": True,
    }


def fixture_rows() -> list[dict[str, Any]]:
    """Four rows, three patients, three trials; patient-0 repeats its note on both its rows."""
    return [
        fixture_row(10, "patient-0", "NCT00000001", "inclusion", note=f"1. {PATIENT_TEXT} zero."),
        fixture_row(11, "patient-0", "NCT00000001", "exclusion", note=f"1. {PATIENT_TEXT} zero."),
        fixture_row(12, "patient-1", "NCT00000002", "inclusion", note=f"1. {PATIENT_TEXT} one."),
        fixture_row(13, "patient-2", "NCT00000003", "exclusion", note=f"1. {PATIENT_TEXT} two."),
    ]


# --- made-up trials and files --------------------------------------------------


def made_up_trial(nct_id: str, **extra: Any) -> dict[str, Any]:
    """A trial record in the shape of NIH's: the fields ``print_trial`` reads, plus a few it does not."""
    record: dict[str, Any] = {
        "brief_title": f"{TRIAL_TEXT} title of {nct_id}",
        "phase": "Phase 2",
        "drugs": ["drug a"],
        "drugs_list": ["drug a"],
        "diseases": ["a disease"],
        "diseases_list": ["a disease"],
        "enrollment": "20",
        "inclusion_criteria": f"inclusion criteria:\n\n {TRIAL_TEXT} first rule\n\n {TRIAL_TEXT} second rule",
        "exclusion_criteria": f"exclusion criteria:\n\n {TRIAL_TEXT} excluded thing",
        "brief_summary": f"{TRIAL_TEXT} summary",
    }
    record.update(extra)
    return record


def trial_info_bytes(trials: dict[str, dict[str, Any]]) -> bytes:
    """What NIH's file looks like: ``json.dump(..., indent=4)``, with no closing newline."""
    return json.dumps(trials, indent=4).encode("utf-8")


def sigir_bytes(lists: dict[str, list[dict[str, Any]]]) -> bytes:
    """The SIGIR file's shape: a list of patients, each with its trials under ``"0"``, ``"1"`` and ``"2"``."""
    return json.dumps(
        [
            {"patient_id": patient, "patient": PATIENT_TEXT, "0": [], "1": [], "2": trials}
            for patient, trials in lists.items()
        ]
    ).encode("utf-8")


# --- a small manifest and the three files it names ------------------------------

GH = "https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/{}/"
HF = "https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/resolve/{}/"
FTP = "https://ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/"
COMMIT = "1" * 40
REVISION = "2" * 40
NLTK_COMMIT = "3" * 40
QWEN_REVISION = "4" * 40


@dataclass(frozen=True)
class World:
    manifest: Path
    raw: Path
    extract: Path


def _blob(body: bytes) -> str:
    return hashlib.sha1(f"blob {len(body)}\0".encode() + body, usedforsecurity=False).hexdigest()


def write_world(
    root: Path, label_rows: list[dict[str, Any]], sigir: bytes, trial_info: bytes | None
) -> World:
    """Write the three inputs under ``root/raw``, and a manifest naming them under their real ids.

    ``trial_info=None`` leaves ``trial_info.json`` out of ``raw`` (the manifest still names it).
    """
    raw = root / "raw"
    labels = parquet_bytes(root / "labels.parquet", label_rows)
    files = [
        (
            "hf-criterion-labels",
            "hf-labels",
            HF.format(REVISION),
            "data/labels.parquet",
            labels,
            None,
        ),
        (
            "sigir-retrieved-trials",
            "nih-github",
            GH.format(COMMIT),
            "dataset/sigir/retrieved_trials.json",
            sigir,
            None,
        ),
    ]
    lines = [
        "[pins]",
        f'nih_github_commit = "{COMMIT}"',
        f'hf_revision = "{REVISION}"',
        f'nltk_data_commit = "{NLTK_COMMIT}"',
        f'qwen_revision = "{QWEN_REVISION}"',
    ]
    for file_id, source, prefix, path, body, _ in files:
        dest = f"{source}/{path}"
        (raw / dest).parent.mkdir(parents=True, exist_ok=True)
        (raw / dest).write_bytes(body)
        lines += [
            "",
            "[[file]]",
            f"id = {json.dumps(file_id)}",
            f"source = {json.dumps(source)}",
            f"url = {json.dumps(prefix + path)}",
            f"dest = {json.dumps(dest)}",
            f"bytes = {len(body)}",
            f"sha256 = {json.dumps(hashlib.sha256(body).hexdigest())}",
        ]
        if source == "nih-github":
            lines.append(f"git_blob = {json.dumps(_blob(body))}")
    # The trial file's entry holds the hash of the file as it should be; `raw` holds it, or does not.
    if trial_info is not None:
        known = trial_info
        (raw / "nih-ftp").mkdir(parents=True, exist_ok=True)
        (raw / "nih-ftp/trial_info.json").write_bytes(trial_info)
    else:
        known = b"{}"
    lines += [
        "",
        "[[file]]",
        'id = "nih-trial-info"',
        'source = "nih-ftp"',
        f'url = "{FTP}trial_info.json"',
        'dest = "nih-ftp/trial_info.json"',
        f"bytes = {len(known)}",
        f"sha256 = {json.dumps(hashlib.sha256(known).hexdigest())}",
        'last_modified = "2024-05-28T11:14:46Z"',
        "on_request = true",
    ]
    manifest = root / "manifest.toml"
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return World(manifest, raw, root / "testset" / "trials-v1.json")
