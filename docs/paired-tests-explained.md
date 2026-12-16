# Paired tests, explained

Written 2026-12-16 at the close of Phase 3, from the frozen code (`instrument/comparisons.py`,
`instrument/intervals.py`) and `planning/07` §7 and §9. **Written after the reveal, not before it as the IMPLEMENTATION
doc's §15 planned:** the first five sections describe only what the frozen code does and would read the same whatever
the scores were; the last section, marked as such, reads this phase's numbers with them. The as-built record is
`docs/phases/phase-3-official-runs-IMPLEMENTATION.md`.

## One score is not enough: the interval

Each arm's headline is its accuracy over N, the share of the 959 physician-labeled judgments it got right. That
figure depends on which patients happened to be in the benchmark. A different 53 patients from the same kind of
population would have given a somewhat different figure. The 95% interval says how far it might plausibly move.

The judgments are not independent: one patient contributes between 3 and 43 of them, and a model that misreads a
patient's note tends to miss several of that patient's rules together. So the interval is computed by **re-drawing
patients, not judgments**: 10,000 times, pick 53 patients at random with replacement (some twice, some not at all),
recompute the accuracy over their judgments, and take the middle 95% of the 10,000 results (seed 20261202, so it is
the same every time). Treating the 959 judgments as independent would make the interval look about 40% narrower than
the data supports (`07` §7.1).

## Comparing two arms: why "paired" sees more

Suppose two arms' 95% intervals overlap. It is tempting to say they cannot be told apart. That reading throws
information away.

Think of two students taking the same exam. Some questions are hard for everyone. If you compare the students' two
total scores, each with its own margin of error, the hard questions add uncertainty to both totals. If instead you
look question by question at where they **differ**, the questions both got right and both got wrong cancel out, and
what is left is the real gap between them.

The paired comparison does that. On each of the same 10,000 re-draws of patients, it computes **arm A's accuracy minus
arm B's** on exactly those patients, and the interval is taken over those 10,000 differences. A patient who is hard
for both arms pulls both scores down together and leaves the difference almost untouched. So the paired interval is
narrower than the two separate intervals suggest, and **two arms whose separate intervals overlap can still be
distinguishable**. The code refuses to compare two results unless they were scored on the same judgments in the
same order (`check_paired`).

## Why the primary comparisons get a 98.3% interval

A 95% interval has a 5% chance of excluding zero when there is in fact no difference: a false alarm. Make three such
comparisons and the chance that at least one raises a false alarm is close to 15%.

The project named its three questions before any run (`07` §7.2): **P1**, the free laptop model against Haiku; **P2**,
the fine-tuned model against the free one; **P3**, Opus against Haiku. To keep the false-alarm rate for the three
together at 5%, each gets a third of it: 5% / 3 = 1.67%, so a **98.3% interval**. P2 keeps its share even while it has
not been run, so the other two are not loosened after the fact. Every other comparison is descriptive, at 95%, and
the code gives it no wording at all.

## What "not distinguishable" does and does not mean

The wording is chosen by code (`wording_of`), never by hand: if the paired 98.3% interval excludes zero, the two arms
are **"distinguishable on this benchmark"**; if it includes zero (an endpoint at exactly zero counts as including
it), they are **"not distinguishable on this benchmark"**. Never "equal", never "as good as".

"Not distinguishable" means **this benchmark cannot tell**, not that the arms are the same. With 959 judgments from 53
patients, small differences are invisible. How small is stated: **the smallest detectable difference**, (z for the
interval + z for 80% power) × √(k·d / n), where n is 959, d is the share of judgments where exactly one of the two
arms is right, and k is how much the patient clustering inflates the variance. Before any run it was computed from
assumptions (d = 0.10, k = 3): **about 5.7 points**. After the runs, each primary recomputes it from the two arms'
real disagreement and the re-draws' real variance, and both figures are published (`07` §7.2).

"Distinguishable" is also narrower than it sounds. It says the gap is unlikely to come from which patients were in
the benchmark. It says nothing about whether the gap matters to a reader, and it is measured against the physicians'
answer key, which was built starting from GPT-4's answers (`07` §2.1).

## Why the five Haiku runs measure Haiku's noise, and only Haiku's

The Claude arms cannot be held still. The API refuses a `temperature` on these models, so the same request can come
back with a different answer. Running Haiku five times on the same 210 requests shows how much **one model's score
moves from run to run** with nothing else changed (`07` §9, defined by the deviations log's entry 3): each run's
accuracy and interval, the range from the lowest run to the highest, and the share of judgments on which all five runs
agree.

What it does not measure:

- **Sonnet's and Opus's run-to-run noise.** Each ran once. Their wobble may be larger or smaller than Haiku's.
- **Anything the paired interval already covers.** The paired interval asks "would a different set of patients give
  a different gap?". The five runs ask "would the same patients, asked again, give a different score?". These are
  different sources of uncertainty, and neither interval includes the other.

So the official Haiku figure everywhere is run 1's, as fixed before any run, and the spread is reported beside it as a
caution, never averaged in and never used to pick a run.

## This phase's numbers, read with the above (written after the reveal)

From `benchmark/results/eval-v1.json` and `eval-v1-extras.json`:

- **Haiku 74.0% (69.1 to 78.6) and Opus 79.1% (75.1 to 82.7): the separate intervals overlap.** P3's paired difference
  is **+5.1 points, 98.3% interval 1.2 to 9.2: distinguishable on this benchmark.** That is the overlap-versus-paired
  point above, on real data. Its measured smallest detectable difference is 5.4 points (with power): a 5.1-point gap
  sits right at what this benchmark can see.
- **P1:** the free model minus Haiku, **-15.3 points, 98.3% interval -22.8 to -7.6: distinguishable.** Read beside the
  cut-off rates, as `07` §7.2 requires: 0.4% (base) and 0.6% (Haiku), so the gap does not come from the base model's
  loops. On the 867 judgments both parsed, the base model scored 64.1% and Haiku 76.1%.
- **The five Haiku runs** scored 74.0, 76.4, 73.6, 72.3 and 74.8%, **a range of 4.2 points**; all five agree on 784 of
  959 judgments (81.8%). Set beside P3: Opus's 759 correct against each Haiku run's count would have given gaps of
  5.1, 2.7, 5.5, 6.9 and 4.4 points (simple subtraction, not a frozen figure). P3 uses run 1, as fixed in advance; the
  spread says that a single run's gap of this size carries run-to-run noise that the paired interval does not include.
- **Every comparison with GPT-4** (87.8%) is secondary and carries the anchoring caveat: the key was built from GPT-4's
  answers.

## A short check

1. Haiku's and Opus's 95% intervals overlap, yet P3 is "distinguishable". Which judgments drop out of a paired
   comparison, and why does that make its interval narrower?
2. Why does each primary comparison use 98.3% and not 95%? What would change if a fourth primary were added after the
   scores were seen?
3. A future P2 comes back "not distinguishable on this benchmark", with a smallest detectable difference of 6 points.
   What may be said about whether fine-tuning helped, and what may not?
4. The paired interval and the five Haiku runs each describe a kind of uncertainty. Name each one's, and say why
   neither covers the other.
