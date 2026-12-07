# The local skeleton run and the resume test, for real

> **Evidence for Phase 1 step 8** (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §11; Definition of done,
> item 2, "once for real"). Run **2026-12-07, 2:58-3:04 PM CST**, by Opus 5.5 in Claude Code. Free: every call is
> to the local Ollama. Nothing was paid, and no key was asked for.

## What ran

| | |
|---|---|
| Ollama | **0.40.17** at `http://localhost:11434` (WSL) |
| Model | **`qwen3.5:4b`**, the stand-in for the open model Phase 2's bake-off picks |
| Settings | `benchmark/settings/skeleton.toml` as committed at step 7, plus the `[skeleton]` pair below; `num_ctx` 16,384, `num_predict` 4,096, temperature 0, seed 20261207 |
| Commit | `d1f3b6a` (step 7), with the working tree changed only by `pick-pair` and a comment in the settings file |

**`pick-pair`** drew **`trec-20212` / `NCT02917525`**: the first draw of `random.Random(20261207)` over the 15,437
TREC 2021 pairs, sorted by patient, then trial. It appended a `[skeleton]` section to the settings file. It is never
redrawn: the command refuses once the section exists.

## The three run folders, under `benchmark/runs/dev/`

1. **`skeleton-local`**: `local --run skeleton-local`, the skeleton's pair, 2 calls. Sent 2, 35 seconds, exit 0.
2. **`resume-test`**: the first attempt at the resume test, which **did not interrupt**. Claude's script started the
   run with a plain `&` from a non-interactive shell. Bash starts such a background job with SIGINT **ignored**
   (`SigIgn` `0x6` for that child, checked afterwards), and Python installs no Ctrl-C handler when SIGINT is ignored
   at startup. So the signal sent after the second reply did nothing, and the run sent all 6 calls and exited 0.
   **It was not a fault of the runner**, and a Ctrl-C typed in a terminal does not meet it. The folder is kept as what
   it is: a complete, uninterrupted run of the same 3 pairs, which the comparison below uses.
3. **`resume-test-2`**: **the resume test.** `local --run resume-test-2 --pairs 3`: 3 seeded pairs, 6 calls. The
   draw keeps its first pair whatever the count, so the first pair is the skeleton's; the others are
   `trec-202166` / `NCT04150991` and `trec-202117` / `NCT00060372`. Started with job control on (`set -m`; the
   child's `SigIgn` was `0`).

## The resume test

- **15:01:56** started. **15:02:22** the second reply file appeared, and the script sent SIGINT (Ctrl-C) at once.
- The command printed `INTERRUPTED. Every reply saved so far was kept ... Run the same command again to resume.`
  and **exited 130**. No traceback.
- **The folder then held:** `run.json`; both of the skeleton pair's request and reply files; and **the third call's
  request file, with no reply** (`trec-202166__NCT04150991__inc`): the call that was in flight. No attempt file.
  Every file was hashed (SHA-256).
- **15:02:30** the same command again: `local resume-test-2: sent 4, skipped 2 (already saved), no reply 0`, exit
  0, in 1 minute 52 seconds.
- **No re-send:** 2 skipped, 4 sent, 6 in all. The in-flight call was sent again, as it should be: it had no reply.
- **No overwrite:** all 6 files the interrupt left were **byte-identical** afterwards (`sha256sum -c`, every one
  `OK`), including the in-flight call's request file, which the resumed run checked against its own and did not
  rewrite. Every file is read-only on disk (`-r--r--r--`).

## What the replies say (parsed by `instrument/parser.py`, read from the saved records)

| Request | Criteria | Prompt / reply tokens | Seconds | Parsed |
|---|---|---|---|---|
| `trec-20212__NCT02917525__inc` | 3 | 1,230 / 323 | 7-17 | **unparseable** (all 3) |
| `trec-20212__NCT02917525__exc` | 11 | 1,319 / 777 | 15-16 | ok: 8 not enough information, 1 excluded, 1 not excluded, 1 not applicable |
| `trec-202166__NCT04150991__inc` | 6 | 1,128 / 379 | 8 | ok: 3 not included, 2 included, 1 not enough information |
| `trec-202166__NCT04150991__exc` | 4 | 1,117 / 1,300 | 26-28 | ok: 4 not enough information |
| `trec-202117__NCT00060372__inc` | 38 | 2,899 / 2,565 | 58-72 | ok: 30 not enough information, 4 included, 4 not included |
| `trec-202117__NCT00060372__exc` | **0** | 1,527 / 59 | 2 | **unparseable** (no criteria to score) |

Every reply ended `done_reason: "stop"`, far inside the window (the largest, 2,899 + 2,565, is a third of 16,384).
**Every request that ran in more than one folder gave byte-identical reply content** (the skeleton's 2 calls in all
three folders; the other 4 in `resume-test` and `resume-test-2`): at temperature 0 and a fixed seed, an interrupted
and resumed run gave the same answers as an uninterrupted one. The time fields differ; the content does not.

## Two findings, recorded and not acted on

1. **The skeleton's inclusion reply is malformed JSON, by the model.** Each criterion opens a list (`"0": [`), puts
   key-value pairs inside it (`"relevant_sentences": [...]`, `"label": "included"`) and closes it with `}`. The
   parser follows `planning/07` §6.1 ("nothing else is repaired"), finds no candidate object, and calls it
   unparseable, which is right. It is the same on all three runs. This is a fact about the 4B stand-in model, for
   Phase 2's bake-off and its unparseable rate; not a parser change. (Ollama's structured-output `format` option is
   not used, and adding it would be a change to the request, the instrument's side; not proposed here.)
2. **A call with no criteria is sent.** `NCT00060372`'s exclusion section is empty, so its call carries 0 criteria;
   it was sent, the model wrote a made-up three-key object, and the parser (which takes only `{}` for such a call)
   called it unparseable. **Nothing is scored on it**, so no accuracy moves; but on a Claude arm it is a paid call,
   and it adds to the unparseable count. **Whether to skip a call with no criteria, or count it apart, is his
   decision before the lock (Phase 2.5),** and is noted in `KNOWN-GAPS.md`. **Counted from the request builder alone
   (free, TREC 2021 only): 1,278 of the 30,874 TREC 2021 calls have no criteria (4.1%), 1,178 exclusion and 100
   inclusion, from 1,093 trials.** Whether any of the test set's calls do was not looked at (the test patients are
   not opened before `eval-v1`); a call with no criteria has nothing for a physician to have labeled, so it may not
   be among them at all.

## The truncation check, once for real (added at step 12's audit, 2026-12-07 ~4:52 PM)

Definition of done item 5 asks for the check to fail an oversized prompt "once for real". Step 6 measured Ollama's
own behaviour live; the runner's check had been shown against fakes. So it was run live too, free, by Opus: the
`local` command's own code (`cli.Runner.local`) with a **throwaway copy of the settings, `num_ctx` 2,048 and
`num_predict` 1,024**, its run folders in the session's scratchpad (not committed; no committed record touched).

1. **A prompt over the window:** `trec-202117` / `NCT00060372`, the 38-criterion inclusion call, 2,899 tokens.
   Ollama answered **HTTP 400**, `request (2899 tokens) exceeds the available context size (2048 tokens), try
   increasing it`: the text it gives when `"truncate": false` reaches it (step 6, (a2)), so the runner's body carries
   it. The runner raised `RequestRejected` ("This is our request, not the arm's failure; no reply record was
   written"), saved one attempt record and the request, and **no reply**; the run stopped at the first call.
2. **A prompt that fits, with a reply that fills the window:** the skeleton's pair. The inclusion call answered inside
   the window (1,230 + 323) and passed. The exclusion call stopped at **1,319 + 729 = 2,048** with `done_reason:
   "length"`: the reply was **saved first**, then the runner raised **`WindowFilled`** ("the reply stopped because the
   window was full, not at its own cap ... not an answer ... start a new run ID with new settings"), and the run
   stopped.

Both as built (IMPLEMENTATION §7 and step 6b). One wording fixed with it: the "refused by the API" message said earlier
replies were "kept and charged", which a local run is not; it now says "(and charged, by a paid command; a local run
is free)".
