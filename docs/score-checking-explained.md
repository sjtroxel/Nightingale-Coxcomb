# How a score is checked, explained

Written 2026-12-08, at the close of Phase 1.5. What "GPT-4 scored 87.3%" means, how this project re-scores it from
NIH's own file, where the interval comes from, and the three checks that keep the number on the page honest. Every
number below is from the committed files (`benchmark/results/reference-gpt4.json`, `web/src/data/page.json`) or the
known-answer record, `docs/phases/evidence/phase-1.5/known-answers.md`. The as-built record is
`docs/phases/phase-1.5-score-and-publish-IMPLEMENTATION.md`.

## What a score is here

NIH's TrialGPT benchmark is a file of **judgments**. Each one pairs one patient's written case description with one
rule of one clinical trial, and says how the rule stands for that patient (for an inclusion rule: included, not
included, not enough information, or not applicable; for an exclusion rule: excluded, not excluded, and the same last
two). Physicians labeled each
judgment, and their agreed label is the **consensus**. A model's score is simple counting: **of all the judgments, on
how many did the model give the same label as the consensus?**

The file also holds the answers GPT-4 gave in NIH's own study. So the scorer can be checked before any model of this
project is run: score GPT-4's saved answers and see whether NIH's published figure comes out.

## The re-score

The scorer reads the label file (pinned by its checksum in the manifest), and for each of the **1,015** judgments
compares GPT-4's label with the consensus. **886 agree: 886 / 1,015 = 0.872906, which rounds to NIH's published
0.873.** It also reproduces the split NIH published, 0.899 on inclusion rules and 0.859 on exclusion rules, and three
figures this project uses later (how often GPT-4 caught a rule that rules a patient out, 28 of 33; how often its
"rules out" calls were right, 28 of 42; and its evidence sentences: on all 405 rows where the physicians marked any, every sentence GPT-4 cited is among
theirs).

**Two judgments are left out of every later score** (`benchmark/exclusions/exclusions-v1.toml`): their "rule" is an
empty text and the single word "none", which no model can judge. On the remaining **1,013**, GPT-4 agrees on 884. The
page shows the 1,015 figure, because that is the one NIH published; every arm of this project will be scored on the
1,013.

**The floor:** a script that reads nothing and gives one fixed answer per kind of rule ("not enough information" on
every inclusion rule, "not excluded" on every exclusion rule) agrees on 656 of 1,013, **64.8%**. Any model's score means something only as distance above that.

## The interval: re-drawing patients

87.3% is one measurement on one set of judgments. If NIH had happened to pick different patients, it would have come
out a little different. The interval says how different, by **re-drawing**:

1. The 1,015 judgments come from **53 patients**. Draw 53 patients at random from those 53, **with replacement**
   (some patients come up twice, some not at all).
2. Score GPT-4 on every judgment of the drawn patients, counting a patient twice if drawn twice.
3. Do that **10,000 times**, with a fixed seed (20261202), so the same re-draws come out on every run and every
   machine.
4. Sort the 10,000 scores. The middle 95% of them, from the 2.5th percentile to the 97.5th, is the **95% interval:
   0.834101 to 0.906578**, shown as 83.4% to 90.7%.

**Why patients and not judgments:** about 19 judgments come from each patient's one description, so they are not
independent. If the model misreads a description, several judgments go wrong together. Re-drawing single judgments
would treat them as independent and give an interval too narrow; re-drawing whole patients keeps each description's
judgments together.

**The same 10,000 re-draws serve every figure and every arm.** When two arms are compared later, both are scored on
the same re-drawn patients each time, so the difference between them is measured on equal footing (the "paired" form).

## The three checks

1. **The known answers** (tests, run in CI with the label file fetched): the counts above, and the interval
   **within a tolerance fixed before it was run**. The planning work measured 0.834 to 0.907; this code gave 0.834101 to
   0.906578, inside the 0.003 allowed. It was run once, with the result told to him first: a tolerance chosen after
   seeing the number would prove nothing.
2. **`make score-check`** (inside `make check`, so in CI): the two result files are rebuilt in memory and compared
   **byte for byte** with the committed ones. Each file carries the SHA-256 of every instrument file its figures came
   from, so changing any scoring code without re-scoring fails CI. A published number cannot quietly drift from the
   code that made it.
3. **The page cannot type a number.** Every number on `nightingale-coxcomb.vercel.app` is a slot (`{correct}`, `{n}`,
   `{percent}`, `{interval}`, `{level}`) filled from `page.json` when the page renders; the sentences around them
   hold no digits of their own. A test checks that the page's 87.3%, as a proportion, equals NIH's published 0.873, on
   every build. And the page shows the commit it was built from, linked on GitHub, so anyone can find the exact code.

## A short check

1. The page says 87.3%, but GPT-4's score in this project's later comparisons will be on 1,013 judgments, not 1,015.
   Why, and roughly how much does it change the figure?
2. Why does the interval re-draw the 53 patients instead of the 1,015 judgments? What would go wrong the other way?
3. Someone edits `instrument/scorer.py` and forgets to run `make score`. What stops that from reaching the page?
4. The interval's tolerance (0.003) was set before the interval was computed. Why does the order matter?
