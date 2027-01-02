"""Builds all 2,100 official requests by the methods page's seven steps, with none of the project's code.

Phase 6 Part B IMPLEMENTATION doc §9, its first part: before a fresh session is asked, the page's own
rules must make every request. Steps 1 to 5 are written here as the page states them; the two bodies of
step 6 and the models' names are read from the built page itself. Each request is written as step 7 says,
and its SHA-256 must be the one saved beside the request that was sent.

Needs ``make fetch`` and ``npm --prefix web run build`` first. Sends nothing. From the repo's root:

    uv run --no-sync python -I docs/phases/evidence/phase-6/requests-rebuilt/by_the_page.py
"""

import hashlib
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]

RAW = Path("benchmark/inputs/raw")
PROMPTS = Path("benchmark/prompts/matching-v1")
PAGE = Path("web/dist/methods/index.html")
RUNS = Path("benchmark/runs/official")
# Each run, and the row of the page's table of setups that names its model.
ROWS = {
    "eval-v1-opus": 0,
    "eval-v1-sonnet": 1,
    "eval-v1-haiku": 2,
    "eval-v1-haiku-run2": 2,
    "eval-v1-haiku-run3": 2,
    "eval-v1-haiku-run4": 2,
    "eval-v1-haiku-run5": 2,
    "eval-v1-fine": 3,
    "eval-v1-base": 4,
    "eval-v1-teacher": 5,
}


def rules(text: str) -> str:
    """Step 3, and the sixth line of step 4."""
    pieces = [piece.strip() for piece in text.split("\n\n")]
    left = [
        piece
        for piece in pieces
        if "inclusion criteria" not in piece.lower()
        and "exclusion criteria" not in piece.lower()
        and len(piece) >= 5
    ]
    return "".join(f"{number}. {piece}\n" for number, piece in enumerate(left))


def messages() -> dict[str, tuple[str, str]]:
    """Steps 1 to 5: each request's system message and user message, by its name."""
    table = pq.read_table(RAW / "hf-labels/data/train-00000-of-00001.parquet")
    rows = table.select(["patient_id", "note", "trial_id"]).to_pylist()
    notes = {row["patient_id"]: row["note"] for row in rows}
    own: dict[tuple[str, str], Any] = {}
    anyones: dict[str, Any] = {}
    trials = (RAW / "nih-github/dataset/sigir/retrieved_trials.json").read_text(encoding="utf-8")
    for patient in json.loads(trials):
        for group in ("0", "1", "2"):
            for trial in patient.get(group, []):
                own[patient["patient_id"], trial["NCTID"]] = trial
                anyones.setdefault(trial["NCTID"], trial)
    extract = json.loads(Path("benchmark/testset/trials-from-trial-info-v1.json").read_text())
    records = {trial["nct_id"]: trial["record"] for trial in extract["trials"]}

    def prompt(name: str) -> str:
        return (PROMPTS / name).read_text(encoding="utf-8").removesuffix("\n")

    made = {}
    for who, nct in {(row["patient_id"], row["trial_id"]) for row in rows}:
        trial = own.get((who, nct)) or anyones.get(nct) or records[nct]
        for kind, short in (("inclusion", "inc"), ("exclusion", "exc")):
            shown = (
                f"Title: {trial['brief_title']}\n"
                f"Target diseases: {', '.join(trial['diseases_list'])}\n"
                f"Interventions: {', '.join(trial['drugs_list'])}\n"
                f"Summary: {trial['brief_summary']}\n"
                f"{kind.capitalize()} criteria:\n "
                f"{rules(trial[f'{kind}_criteria'])}\n"
            )
            user = prompt("user.txt").replace("{patient}", notes[who], 1)
            made[f"{who}__{nct}__{short}"] = (
                prompt(f"system-{kind}.txt"),
                user.replace("{trial}", shown, 1),
            )
    return made


def fill(value: Any, words: dict[str, str]) -> Any:
    if isinstance(value, str):
        return words.get(value, value)
    if isinstance(value, list):
        return [fill(one, words) for one in value]
    if isinstance(value, dict):
        return {key: fill(one, words) for key, one in value.items()}
    return value


def main() -> int:
    page = PAGE.read_text(encoding="utf-8")

    def block(name: str) -> Any:
        found = re.search(rf'<pre data-code="{name}">(.*?)</pre>', page, re.DOTALL)
        assert found is not None, name
        return json.loads(html.unescape(found.group(1)))

    setups = re.search(r'<table[^>]*aria-labelledby="setups".*?</table>', page, re.DOTALL)
    assert setups is not None
    bodies = re.findall(r"<tr.*?</tr>", setups.group(0), re.DOTALL)[1:]
    models = [html.unescape(re.findall(r"<td[^>]*>(.*?)</td>", row)[0]) for row in bodies]
    made = messages()
    total = same = 0
    for run, row in ROWS.items():
        body = block("claude" if row < 3 else "local")
        saved_files = {
            path.name.removesuffix(".request.json") for path in (RUNS / run).glob("*.request.json")
        }
        assert saved_files == made.keys(), run
        for name, (system, user) in made.items():
            words = {
                "[the model]": models[row],
                "[the system message]": system,
                "[the user message]": user,
            }
            text = json.dumps(
                fill(body, words), sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            saved = json.loads((RUNS / run / f"{name}.request.json").read_text(encoding="utf-8"))
            total += 1
            if hashlib.sha256(text.encode("utf-8")).hexdigest() == saved["body_sha256"]:
                same += 1
            else:
                print(f"differs: {run} {name}")
    print(f"{same} of {total} requests are the same as the ones that were sent")
    return 0 if same == total == 2100 else 1


if __name__ == "__main__":
    sys.exit(main())
