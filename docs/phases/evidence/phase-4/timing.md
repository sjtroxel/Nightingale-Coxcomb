# Phase 4 Part 1: the timing run

| Run | P | Valid | Wall s | s / valid | eval_count mean / median / max | prompt count differs | differs from P=1 | size_vram max |
|---|---|---|---|---|---|---|---|---|
| arm5-timing-p1 | 1 | 19 of 20 | 344.8 | 18.15 | 634 / 410 / 1868 | 0 | - | 18214216007 |
| arm5-timing-p4 | 4 | 19 of 20 | 140.8 | 7.41 | 606 / 426 / 1776 | 0 | 17 of 20 | 21906126274 |
| arm5-toy-teacher (pooled) | 4 | 28 of 30 | 205.6 | 7.34 | 667 / 618 / 1974 | 0 | 0 of 0 | 21906126274 |

**The rule chooses parallel 4** (arm5-timing-p4), at 7.37 s per valid answer with the pooled runs.
