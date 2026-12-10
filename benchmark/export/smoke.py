"""The export's smoke check (Phase 2 IMPLEMENTATION doc §8.2, as patched 2026-12-09).

The skeleton's TREC 2021 pair (2 calls, ``benchmark/settings/skeleton.toml``) goes through the library copy
and the exported copy, with request bodies equal byte for byte except the model name. Both copies must parse
in full on both calls. TREC only: no test patient.

Run from the repository root: ``uv run --no-sync python benchmark/export/smoke.py <library> <exported>``.
Prints counts, outcomes and timings only, never a reply. Saves each raw response under ``--out`` (default
``~/nc-export/smoke``), outside the repository: this is a check of the file, not a result.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

from nightingale_coxcomb.instrument.parser import ollama_view, parse
from nightingale_coxcomb.instrument.request_body import canonical_bytes, ollama_body
from nightingale_coxcomb.run.cli import build_calls_for
from nightingale_coxcomb.run.records import load_settings

SETTINGS = Path("benchmark/settings/skeleton.toml")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("library")
    parser.add_argument("exported")
    parser.add_argument("--out", type=Path, default=Path.home() / "nc-export" / "smoke")
    parser.add_argument(
        "--d3",
        action="store_true",
        help="send D3's decided sampling options (presence_penalty 0, top_k 20, top_p 0.95) instead of "
        "the library's own (presence_penalty 1.5, top_k 20, top_p 0.95)",
    )
    args = parser.parse_args()
    settings = load_settings(SETTINGS)
    pair = settings.skeleton
    assert pair is not None
    calls = build_calls_for([(pair.patient_id, pair.nct_id)])
    args.out.mkdir(parents=True, exist_ok=True)
    labels: dict[str, dict[str, tuple[str | None, ...]]] = {}
    passed = True
    for model in (args.library, args.exported):
        labels[model] = {}
        for call in calls:
            # D3 (2026-12-09) made every option required in the body. The two modes keep their meaning: the
            # default sends the library copy's own values (what a bare Modelfile gave), `--d3` sends D3's.
            body = ollama_body(
                call,
                model=model,
                num_ctx=settings.ollama.num_ctx,
                num_predict=settings.ollama.num_predict,
                seed=settings.ollama.seed,
                top_k=20,
                top_p=0.95,
                presence_penalty=0 if args.d3 else 1.5,
                think=False,
            )
            request = urllib.request.Request(
                f"{settings.ollama.host}/api/chat",
                data=canonical_bytes(body),
                headers={"Content-Type": "application/json"},
            )
            started = time.monotonic()
            with urllib.request.urlopen(request, timeout=900) as reply:
                raw = reply.read()
            seconds = time.monotonic() - started
            safe = model.replace(":", "_").replace("/", "_") + ("__d3" if args.d3 else "")
            (args.out / f"{safe}__{call.request_id}.json").write_bytes(raw)
            response = json.loads(raw)
            parsed = parse(
                ollama_view(response), kind=call.kind, criterion_count=call.criterion_count
            )
            ok = sum(1 for answer in parsed.answers if answer.status == "ok")
            full = ok == call.criterion_count
            passed = passed and full
            labels[model][call.request_id] = tuple(answer.label for answer in parsed.answers)
            print(
                f"{model} {call.request_id}: outcome {parsed.outcome}, ok {ok} of {call.criterion_count}, "
                f"done_reason {response.get('done_reason')}, eval_count {response.get('eval_count')}, "
                f"{seconds:.1f} s{'' if full else '  NOT IN FULL'}"
            )
    for call in calls:
        a = labels[args.library][call.request_id]
        b = labels[args.exported][call.request_id]
        same = sum(1 for x, y in zip(a, b, strict=True) if x is not None and x == y)
        print(
            f"agreement {call.request_id}: {same} of {call.criterion_count} criteria the same label"
        )
    print("SMOKE PASSED" if passed else "SMOKE FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
