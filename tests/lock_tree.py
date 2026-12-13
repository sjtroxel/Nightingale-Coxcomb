"""A synthetic checkout for the lock and gate tests: small stand-ins at every frozen path, in ``tmp_path``.

So the tests keep holding in CI after the real lock exists (Phase 2.5 IMPLEMENTATION doc §10.4). The settings
file is the real ``eval-v1.toml``'s text (identities and options only); the test set is 210 made-up calls.
Nothing here reads the real test set.
"""

from __future__ import annotations

import json
from pathlib import Path

from nightingale_coxcomb.run import count_tokens, eval_settings, lock
from tests.runs import git

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_TEXT = (ROOT / eval_settings.EVAL_SETTINGS).read_text(encoding="utf-8")
SETTINGS_VERSION = eval_settings.load_eval_settings(
    ROOT / eval_settings.EVAL_SETTINGS
).local.ollama_version

PROMPT_FILE = f"{lock.PROMPT_DIR}/user.txt"
PARSER = f"{lock.INSTRUMENT_DIR}/parser.py"
# One file of each frozen kind.
ONE_OF_EACH = (
    lock.SPEC,
    PROMPT_FILE,
    lock.TEST_SET,
    lock.TEST_SET_RECORD,
    lock.ALIGNMENT,
    lock.EXCLUSIONS,
    lock.SETTINGS,
    lock.INPUTS,
    PARSER,
    "src/nightingale_coxcomb/score.py",
    "src/nightingale_coxcomb/fetch.py",
)


def put(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def request_ids() -> list[str]:
    half = count_tokens.EXPECTED_TEST_CALLS // 2
    return [
        f"sigir-20141__NCT{n:08d}__{kind}" for n in range(1, half + 1) for kind in ("inc", "exc")
    ]


def test_set_text() -> str:
    lines = []
    for request_id in request_ids():
        patient, nct, kind = request_id.split("__")
        lines.append(
            json.dumps(
                {
                    "request_id": request_id,
                    "patient_id": patient,
                    "nct_id": nct,
                    "kind": "inclusion" if kind == "inc" else "exclusion",
                    "system": "a made-up system text",
                    "user": "a made-up user text",
                    "criterion_count": 2,
                    "prompt_version": "matching-v1",
                    "prompt_sha256": "0" * 64,
                    "numbering": "label-file",
                }
            )
        )
    return "\n".join(lines) + "\n"


def build(root: Path, *, commit: bool = True) -> Path:
    """The frozen files and the ``[inputs]`` the settings name, committed in a new repository."""
    root.mkdir(parents=True, exist_ok=True)
    put(root, lock.SPEC, "the spec\n")
    for name in ("consent.txt", "system-exclusion.txt", "system-inclusion.txt", "user.txt"):
        put(root, f"{lock.PROMPT_DIR}/{name}", f"{name}\n")
    put(root, lock.TEST_SET, test_set_text())
    put(root, lock.TEST_SET_RECORD, "version = 1\n")
    put(root, lock.ALIGNMENT, "{}\n")
    put(root, lock.EXCLUSIONS, "version = 2\n")
    put(root, lock.SETTINGS, SETTINGS_TEXT)
    put(root, lock.INPUTS, "[files]\n")
    put(root, f"{lock.INSTRUMENT_DIR}/__init__.py", "")
    put(root, PARSER, "x = 1\n")
    for name in lock.INSTRUMENT_EXTRA:
        put(root, name, "y = 1\n")
    put(root, lock.UV_LOCK, "version = 1\n")
    for name in eval_settings.load_eval_settings(root / lock.SETTINGS).inputs.model_dump().values():
        put(root, name, "{}\n")
    put(root, ".gitignore", "__pycache__/\nignored_*.py\n")
    if commit:
        git(root, "init", "-q", "-b", "main")
        commit_all(root, "the tree")
    return root


def commit_all(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def locked(root: Path) -> Path:
    """A committed tree with its committed lock, as on tag day."""
    build(root)
    lock.write(root)
    commit_all(root, "the lock")
    return root
