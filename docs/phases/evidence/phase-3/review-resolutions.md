# Phase 3 steps 1-2: the second Opus's review, and what was done

The review: `review/review.md` (a separate Opus session, 2026-12-15 ~9:40-10:00 AM, from `review/brief.md`; nothing
sent, no file edited; 57 mutations by `review/mutate.py.txt`, kept as text so the commit hooks never rewrite it, 26 caught, 31 survived). Each finding was checked against
the code by the session that wrote it before anything was changed. **His decision, 2026-12-15 ~10:09 AM: make every
fix, and F2 (b).** Nothing in this file changed a frozen file; every change is run code or `assemble.py`, which is
frozen later by `lock-scoring --write`.

| # | Finding | Checked | Fix |
|---|---|---|---|
| F1 | The published cost and `make check` depend on `prices.toml`, which must be re-read every 30 days; after the reveal a re-read would turn `results-check` red for good, and costs would be at the reveal-day price, not the run date's (`07` §8) | **confirmed** in the code (`read_prices` at the reveal; `prices_date_read` in the extras) | Every official Batch records its model's prices, the file's date and page, **in its own `batch-<n>.json` at submit** (`BatchPrices`). The collect charges at those prices; the assembly costs each arm from them (every Batch of an arm must agree, or the build is refused); the record checks' Money check uses them. `prices.toml` is no longer read by the assembly |
| F2 | A reply from another model is "no reply" on first sight, without `07` §6.2's retries, and no log entry | confirmed by reading | **(b), his decision:** the rule kept and logged, `benchmark/deviations-eval-v1.md` entry 4. Its tokens are now left out of the arm's token figures (its cost stays in: it was billed) |
| F3 | A resend does not require its own run's earlier Batch to be charged | confirmed by reading | `official.refuse_uncharged`, before the key |
| F4 | The moved-HEAD message's `git reset --soft` recovery leads to a second refusal (the reviewer reproduced it) | accepted as reported | The message now says **stop and ask**, and why (a stash would take the ledger's new rows); the recovery goes in the runbook (step 4) |
| F5 | A probe reply from another model, or a changed Ollama, is scored as a continuation | confirmed by reading | `assemble.read_probe` counts it as not probed, named with the reason (`probe_not_counted`); the record checks fail on a probe reply from another model |
| F6 | The reveal does not require the record checks; the assembly does not check the requested model | confirmed by reading | `reveal` runs the record checks first and refuses on any failure; `assemble.read_run` refuses a record whose requested model is not its run's |
| F7 | Record checks that pass unread: runs-check with uncommitted folders; Lock without the scoring lock; test patients by file name only | confirmed by reading | "Records never edited" fails while any official file is untracked; "Lock" also checks each commit's scoring lock (present, names this lock, hashes that commit's `assemble.py`); dev folders are scanned by content for `sigir-` |
| F8 | Thinking tokens default to 0 when the field is absent | **confirmed** in the code | Required, as `pilot.py` requires it; the build is refused without it |
| F9 | `models-check` on each Batch day not enforced | confirmed by reading | `official-submit` refuses unless today's `models-check-<date>.json` shows all three models `active` |
| F10 | A rejected request (`invalid_request_error`) is resent by the next submit | confirmed by reading | `official.refuse_after_a_rejection`, before the key. The note-cutting point: **checked, no effect** on the test set: the old line reader and the new number reader give the same sentences on all 210 test prompts (none of the 53 notes has a line break inside a sentence) |
| T1 | 18 real test gaps | accepted | A test for each, in `test_official.py`, `test_assemble.py` and `test_record_checks.py`: the uncommitted scoring lock (the reviewer's most important one), the scoring lock's lock hash, the no-commit Batch record, an open earlier Batch, the projection's amount, the key refusal on both paid commands, the cache fields, the largest load, "all five agree" counting all-wrong, the token median, the probe's sent half and lock hash, a reply naming another request, Money's amount and line, Model, an open Batch, both pins, a `trec-` file in an official folder |
| T2, T3 | Checks before the key repeated later; equivalent mutations | noted | The ledger rule's prefix-not-substring test added (T3's one point worth pinning) |

**The mutation harness rerun after the fixes (2026-12-15 ~10:17-10:35 AM):** 47 caught, 6 survived (three
repeated before-the-key checks, two equivalent, one now pinned by a test), 4 no longer applying and caught when
broken by hand at their new lines; every file identical before and after. `make check` green, 2,824 passed.
The IMPLEMENTATION doc §16c has the detail.
