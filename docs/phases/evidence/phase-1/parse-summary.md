# Every reply of Phase 1, parsed

> **Evidence for Phase 1 step 11** (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §11; Definition of done,
> item 1, "the parse summary in evidence"). Made **2026-12-07 ~4:50 PM CST** by Opus 5.5, offline, from the saved
> records only: no model was called. **Nothing here is scored.** These are TREC 2021 development replies, read to show
> the path works end to end; the scorer, and any accuracy, is Phase 1.5's.

## How

Every reply file under `benchmark/runs/dev/` (five runs, 18 replies) was read with `store.read_reply`, turned into
the parser's view with `records.view_of` (which re-checks the answering model and, for Ollama, the window), and
parsed with `instrument/parser.py`'s `parse`, the call's kind taken from its request ID and its criterion count from
its saved request record. The same code Phase 1.5's scorer will call; nothing was repaired or re-read live.

## The calls

| Run | Backend | Request | Criteria | Call outcome | Criterion answers |
|---|---|---|---|---|---|
| `skeleton-local` | ollama | `trec-20212__NCT02917525__exc` | 11 | ok | 8 not enough information; 1 excluded; 1 not applicable; 1 not excluded |
| `skeleton-local` | ollama | `trec-20212__NCT02917525__inc` | 3 | unparseable | 3 unparseable |
| `skeleton-standard` | anthropic-standard | `trec-20212__NCT02917525__exc` | 11 | ok | 9 not excluded; 1 excluded; 1 not applicable |
| `skeleton-standard` | anthropic-standard | `trec-20212__NCT02917525__inc` | 3 | ok | 2 included; 1 not included |
| `skeleton-batch` | anthropic-batch | `trec-20212__NCT02917525__exc` | 11 | ok | 8 not excluded; 1 excluded; 1 not applicable; 1 not enough information |
| `skeleton-batch` | anthropic-batch | `trec-20212__NCT02917525__inc` | 3 | ok | 2 included; 1 not included |
| `resume-test` | ollama | `trec-202117__NCT00060372__exc` | 0 | unparseable | none (no criteria) |
| `resume-test` | ollama | `trec-202117__NCT00060372__inc` | 38 | ok | 30 not enough information; 4 included; 4 not included |
| `resume-test` | ollama | `trec-20212__NCT02917525__exc` | 11 | ok | 8 not enough information; 1 excluded; 1 not applicable; 1 not excluded |
| `resume-test` | ollama | `trec-20212__NCT02917525__inc` | 3 | unparseable | 3 unparseable |
| `resume-test` | ollama | `trec-202166__NCT04150991__exc` | 4 | ok | 4 not enough information |
| `resume-test` | ollama | `trec-202166__NCT04150991__inc` | 6 | ok | 3 not included; 2 included; 1 not enough information |
| `resume-test-2` | ollama | `trec-202117__NCT00060372__exc` | 0 | unparseable | none (no criteria) |
| `resume-test-2` | ollama | `trec-202117__NCT00060372__inc` | 38 | ok | 30 not enough information; 4 included; 4 not included |
| `resume-test-2` | ollama | `trec-20212__NCT02917525__exc` | 11 | ok | 8 not enough information; 1 excluded; 1 not applicable; 1 not excluded |
| `resume-test-2` | ollama | `trec-20212__NCT02917525__inc` | 3 | unparseable | 3 unparseable |
| `resume-test-2` | ollama | `trec-202166__NCT04150991__exc` | 4 | ok | 4 not enough information |
| `resume-test-2` | ollama | `trec-202166__NCT04150991__inc` | 6 | ok | 3 not included; 2 included; 1 not enough information |

## Totals

| Backend | Calls | Parsed `ok` | Unparseable | Cut off, refused, no reply | Criteria answered / asked |
|---|---|---|---|---|---|
| Haiku 5.5, standard API | 2 | 2 | 0 | 0 | 14 / 14 |
| Haiku 5.5, Batch | 2 | 2 | 0 | 0 | 14 / 14 |
| `qwen3.5:4b` on Ollama (three runs, 14 replies, 6 distinct requests) | 14 | 9 | 5 | 0 | 129 / 138 |

No criterion came back "missing" and no label was outside its call's own set.

- **The 5 unparseable local replies are two causes, each repeated across runs** (the local model gives byte-identical
  content run to run, step 8): the skeleton's inclusion call, where the model wrote malformed JSON (each criterion
  opens a list and closes it as an object), 3 times; and `NCT00060372`'s exclusion call, which has **no criteria**,
  twice. Both are recorded in `local-skeleton-and-resume.md`, with what each leaves to decide.
- **The four Claude replies are the same two requests sent twice**, once by each API: 13 of 14 labels agree, and
  exclusion criterion 7 differs ("not excluded" standard, "not enough information" Batch;
  `first-paid-call.md`).
- **`resume-test` is an uninterrupted run, not a resume** (its Ctrl-C never arrived; `local-skeleton-and-resume.md`).
  Its replies and `resume-test-2`'s parse to the same answers, call for call.

## The ledger

`make ledger-check`, 2026-12-07 after step 10: line 1 **$0.02 of $1.25** (two rows, `skeleton-standard` and the Batch
`msgbatch_01CQPRv7ztrbt7qTyAnKEX5u`); the total **$0.99 of $30**, of which $0.97 is `planning/08`'s review. The exact
cost of Phase 1's paid calls is $0.0019927 ($0.0013613 + $0.0006314); rounding each command's charge up to the cent
made it $0.02.
