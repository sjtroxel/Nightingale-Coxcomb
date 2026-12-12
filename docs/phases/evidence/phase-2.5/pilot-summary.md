# The pilot, read by its three rules (Phase 2.5, step 2-3)

Six runs, 2026-12-11, TREC 2021 calls only (`benchmark/settings/pilot.toml`: 4 drawn calls and the 29-criterion fixed
call `trec-202111__NCT00625846__exc`), by the Batch API, `max_tokens` 7,500. The authority is
`pilot-summary.json` beside this file, written once by `pilot-summary --write`; this is the short reading of it.

| run | replies | cut off | parsed in full | mean thinking | visible per criterion | mean cost per call | turnaround |
|---|---|---|---|---|---|---|---|
| pilot-haiku-medium | 5 | 0 | 5 | 753.20 | 65.40 | $0.000417 | 83 s |
| pilot-haiku-high | 5 | 0 | 5 | 968.00 | 66.19 | $0.000472 | 169 s |
| pilot-sonnet-medium | 5 | 0 | 5 | 0.00 | 44.00 | $0.003676 | 103 s |
| pilot-sonnet-high | 5 | 0 | 5 | 0.00 | 49.45 | $0.003905 | 122 s |
| pilot-opus-medium | 5 | 0 | 5 | 108.60 | 53.40 | $0.009229 | 116 s |
| pilot-opus-high | 5 | 0 | 5 | 232.80 | 58.36 | $0.010887 | 104 s |

**The rules** (IMPLEMENTATION doc §6; code committed before the first Batch, `08142ac`):

1. **Effort `high`.** Both levels passed: 0 of 15 cut off at each; line 2's projection $3.5994 at `high`, $3.0649 at
   `medium`, against $13.00 (the unscaled figures, for the record only: $4.8084 and $4.1965).
2. **`max_tokens` 6,000.** T 2,354 (the largest thinking), V29 1,535 (the largest visible reply to the fixed call),
   L 3,889 (the largest output), all Haiku `high`; 1.5 x max(T + V29, L) = 5,833.5, up to the next 500. The Opus
   official Batch's true worst case at 6,000: $13.28.
3. **4 extra Haiku runs.** Line 2's room after the projection $9.4006; one Haiku run projected the same way $0.1263.

**Hand-checked by Opus, 2026-12-11:** each figure recomputed from the run numbers (the projection per arm: Haiku
$0.1263, Sonnet $0.8645, Opus $2.6086).

**His confirmation, 2026-12-11 ~12:22 PM: all three as the rules chose** (effort `high`, `max_tokens` 6,000, 4 extra
Haiku runs).

**Read with this:** Sonnet 5.5 did not think on any of its 10 replies (documented Sonnet 5.5 behavior on JSON answers,
checked live 2026-12-11; his decision the same morning: the design unchanged, reported as a result). Detail in the
IMPLEMENTATION doc's §14a, step 2.
