# Phase 1.5 — Score and Publish (v0.1.5): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-08, immediately before the build, from the
> approved scope doc `phase-1.5-score-and-publish.md` (its Delivers 1-12, its two decisions and its five amendment
> blocks), `planning/07` §1-§8, §11, §13 and §14, `planning/06` §4.1, §5, §7, §8.2 and §11, `planning/02` §2.7, and
> Horizon Compact's Phase 1.5 IMPLEMENTATION doc and `web/` folder, read the same morning. Every version and outside
> fact below was checked live that day. **APPROVED 2026-12-08 ~2:35 AM (his), D1-D7 all as recommended (§15).** Each step is marked `[done]`
> with its date when it lands. It may turn out wrong; it may not be silently wrong.

## 1. What this phase delivers

**The whole analysis, frozen-ready, proved on NIH's saved GPT-4 answers and on constructed arms, and one public page
showing the re-scored figure.** In detail:
- the label reader, which never decodes a patient note;
- the exclusion list, first version;
- the scorer and every figure `planning/07` §6.3 and §8 name;
- the interval code and the comparisons of §7;
- the memorization probe's match rule (§11);
- the results JSON writer;
- the page's data file, which CI recomputes and compares byte for byte;
- `web/`, with his words, deployed to `nightingale-coxcomb.vercel.app` under `noindex`;
- the plain-English explanation of how a score is checked.

**$0.** No model call. The definition of done is the scope doc's eight items; §13 maps each to its proof.

**Nothing here is a result.** No arm's reply is read. The only real input scored is NIH's own GPT-4 file, published in
2024; every other figure is proved on predictions built in the tests.

## 2. Versions and facts, checked live 2026-12-08

**The version rule for `web/`** (Horizon Compact's): exact versions in `package.json`, a committed `package-lock.json`,
`npm ci` everywhere, and **no version younger than 14 days on the day it is installed** (cut-off 2026-11-24 for an
install on 2026-12-08; re-checked on the build's day).

| Thing | Choice | Checked against |
|---|---|---|
| `pyarrow` (the label reader) | **26.0.1** (2026-11-03); one wheel, 52.5 MiB for cp313 manylinux x86_64, **no runtime dependency** (not even numpy); **ships no type information** (no `py.typed`, no `.pyi`; checked in an installed copy) | PyPI JSON API; a throwaway install in the scratchpad |
| The other parquet readers, weighed (D1) | `duckdb` 2.0.1, 23.8 MiB; `polars` 2.2.0, 1.0 MiB plus its 49.7 MiB runtime; `fastparquet` 2026.11.0, which pulls in pandas, numpy and cramjam | PyPI JSON API |
| Node, npm | **22.20.0, 11.6.2** (local; CI pins the same Node) | `node --version`, `npm --version` |
| Vite | **8.3.8** (2026-11-11; 8.4.2 is a day old) | npm registry, release times |
| React, React DOM | **19.3.1** (2026-10-14) | npm |
| TypeScript | **7.0.2** (2026-07-08) | npm |
| `@vitejs/plugin-react` | **6.3.0** (2026-11-09; 6.3.1 is six days old) | npm |
| Vitest; jsdom | **4.1.12** (2026-10-15); **29.1.1** (2026-04-30): Horizon Compact's working pair. Vitest 5.1.1 (2026-11-18) and jsdom 31.0.1 now pass the 14-day rule, but nothing here needs them (§16, choice 1) | npm |
| Testing Library React; DOM | **16.3.3**; **10.4.2** | npm |
| Prettier | **3.10.1** (2026-11-12; 3.10.2 is five days old) | npm |
| `axe-core` | **4.14.1** (2026-11-16) | npm |
| `@types/react`; `@types/react-dom`; `@types/node` | **19.3.0**; **19.3.0**; **22.20.5** (the newest 22.x at least 14 days old) | npm |
| Vercel CLI | **68.6.0** through `npx` (2026-12-03), the version Phase 0 deployed with; 68.7.0 is a day old | npm |
| `actions/setup-node`; `actions/cache` | **`@v7`** (newest v7.2.0, 2026-12-02); **`@v6`** (v6.1.0, 2026-06-26); both floating major tags exist | GitHub API, releases and `git/refs/tags` |
| Vercel's prebuilt path | `vercel pull`, then `vercel build --prod`, which writes `.vercel/output` in the Build Output API format, then `vercel deploy --prebuilt --prod`, which uploads it without building on Vercel | Vercel's docs through Context7 (`/websites/vercel`: "Deploying from CLI", "vercel build") |

**The label file, read 2026-12-08 for its schema and for aggregate counts only** (a throwaway script in the
scratchpad, `pyarrow` 26.0.1, `columns=` projection; no note, criterion text or explanation was read or printed, and
no bootstrap was run, so §8's tolerance is set before any interval is computed):
- **1,015 rows in two row groups, 14 columns**, Snappy-compressed, written by `parquet-cpp-arrow` 14.0.2:
  `annotation_id` (int64, 0 to 1,014, unique), `patient_id`, `note`, `trial_id`, `trial_title`, `criterion_type`,
  `criterion_text`, `gpt4_explanation`, `explanation_correctness`, `gpt4_sentences`, `expert_sentences`,
  `gpt4_eligibility`, `expert_eligibility` (strings) and `training` (bool, 881 true).
- **The patient notes are a column of the same file** (`note`). So "never loads the patient notes" (scope Delivers 1)
  rests on column projection: parquet stores each column separately, and `pyarrow.parquet.read_table(...,
  columns=...)` decodes only the columns named. That is the design below (§4.1).
- 53 patients, 103 trials, 105 patient-trial pairs; 356 inclusion and 659 exclusion rows. Both sentence columns are
  JSON lists of integers on every row (no nulls). Every label in both label columns is already in normal form
  (lower case, single spaces) and inside its type's four.

**Every planning figure reproduced by that independent script** (it is not this phase's code; §13 makes the phase's
own code match these):

| Figure | Planning value | 2026-12-08 |
|---|---|---|
| GPT-4 on 1,015 | 886, 0.873 (`07` §1) | **886** |
| on inclusion; on exclusion | 0.899 (356); 0.859 (659) | **320 of 356; 566 of 659** |
| GPT-4 on 1,013 (after 883, 886) | not stated | **884 of 1,013 = 0.8727** (both excluded rows are exclusion rules of `sigir-201519`, and GPT-4 had both right) |
| The floor on 1,013 | 656 (`07` §1) | **656** |
| Ruling-out recall; precision | 28 of 33; 28 of 42 "from the outside review's reasoning" (`07` §6.3) | **28 of 33; 28 of 42: precision confirmed** |
| Evidence precision | 1.000 on 405 rows (`07` §2.1) | **519 of 519 GPT-4 sentences, on 405 rows (on 1,015)** |
| Evidence recall | not stated | **519 of 627 consensus sentences = 0.828** (pooled, §16 choice 3) |
| Judgments per patient | 5 to 43, median 18 (`07` §7.1) | **5, 18, 43** |
| Patients behind the small figures | not stated | the 33 ruling-out labels sit on **22** patients, GPT-4's 42 on **25**; "not enough information" on 52 |

## 3. The layout

```
src/nightingale_coxcomb/
    instrument/                   Phase 2.5's lock hashes this folder; new files only, nothing of Phase 1's changes
        labels.py                 the label reader: pyarrow, eight named columns, never `note` (§4.1)
        exclusions.py             reads benchmark/exclusions/exclusions-v<n>.toml, applies it (§4.2)
        predictions.py            Prediction; built from a parsed criterion answer (§4.3)
        scorer.py                 one prediction per judgment -> correct or a failure kind (§5)
        intervals.py              the seeded patient re-draws, the percentile interval, the paired form (§8)
        comparisons.py            P1-P3 and the secondaries, their wording, the smallest detectable difference (§9)
        analysis.py               every figure of 07 §6.3 for one arm, from the scorer and the intervals (§6)
        costs.py                  cost and time per judgment (07 §8), from usage and timing given to it (§7)
        memorization.py           the probe's note split and match rule (07 §11; §10)
        results.py                the results JSON, schema v1, byte-deterministic (§11)
    score.py                      `python -m nightingale_coxcomb.score write|check`: the make targets (§11)
    wording.py                    the word check over any text with a source label (§12.4); not instrument
benchmark/
    exclusions/exclusions-v1.toml 883 and 886, each with its reason and source
    results/reference-gpt4.json   NIH's GPT-4 answers through the whole analysis; committed; CI recomputes it
web/                              Vite + React + TypeScript; its own lock file; everything the site needs (§12)
    src/data/page.json            the page's data; written by `make score`; committed; CI recomputes it
    vercel.json                   build settings and the headers (noindex, the content security policy)
docs/
    score-checking-explained.md   the plain-English layer
    phases/evidence/phase-1.5/    the known-answer run, the tolerance check, the deploy record
```

**The root goes to 15 of 16** with `web/`. **`instrument/` may not import `run/`** (unchanged). **Only
`instrument/labels.py` may import `pyarrow`**, so the untyped library sits behind one typed edge (a `mypy` override,
as nltk's, and an architecture rule). `wording.py` is standard library only. `score.py` imports `instrument/` and
`fetch.py`, never `run/`.

**Why the analysis lives in `instrument/`:** the scope doc's amendment item 1 and Phase 3 decision 1: everything that
decides a figure is frozen by the lock, and the lock hashes this folder. `score.py` only reads files and calls it.
*For Phase 2.5, named now:* the reader's behaviour also depends on `pyarrow`'s version, so the lock should record
`uv.lock`'s hash beside the folder's (a line for that doc, not this one).

## 4. The inputs: labels, exclusions, predictions

### 4.1 The label reader (`instrument/labels.py`)

- **Reads verified bytes:** `fetch.read_verified("hf-criterion-labels")`, the Phase 1 pattern, so the bytes parsed
  are the bytes hashed. They are opened in memory (`pyarrow.BufferReader`); nothing is unpacked to disk.
- **Reads eight named columns and no other** (*corrected 2026-12-08 at the step 2 review: this line said nine;
  the file has 14 columns, eight read and six never*)**:** `annotation_id`, `patient_id`, `trial_id`, `criterion_type`,
  `expert_eligibility`, `expert_sentences`, `gpt4_eligibility`, `gpt4_sentences`, and none of `note`,
  `criterion_text`, `trial_title`, `gpt4_explanation`, `explanation_correctness` or `training`. The list is one
  constant, `COLUMNS`.
- **Returns plain, frozen Python records**, never a pyarrow object: `Judgment(annotation_id, patient_id, trial_id,
  kind, consensus, consensus_sentences)` for each row, and GPT-4's answers separately as `Prediction`s (§4.3), so
  GPT-4 is never part of the answer key's type.
- **Checks what it reads and refuses anything else:** unique IDs; a kind of `inclusion` or `exclusion`; each label
  in its kind's four, compared exactly (no normalizing an answer key); the sentence columns as JSON lists of
  non-negative integers. One malformed row stops the read, naming the row's ID and field, never its text.
- **Tests:** `COLUMNS` holds exactly those eight; `read_table` is called with `columns=COLUMNS` (a recording stand-in);
  the result's schema names are exactly `COLUMNS`; a small parquet fixture built in the test, whose `note` column
  holds a sentinel string, comes back with the sentinel nowhere in the result; the refusals, one per field. **Phase 2's
  two narrow readers** (criterion texts for the label-blind alignment tool; the numbered notes for the test-set
  builder) follow the same pattern, each with its own constant and test (scope amendment item 2).
- *As built 2026-12-08 (step 2):* **one value, two functions.** `parse_labels(body, read_table=pq.read_table)` and
  `load_labels(manifest, raw, read_table)` (which reads through `fetch.read_verified`, then parses those same bytes)
  both return `Labels(judgments, gpt4, sha256)`: the answer key and GPT-4's answers as `ok` `Prediction`s in the same
  row order, and the SHA-256 of the bytes parsed. The seam is the `read_table` argument, so a test passes a recording
  wrapper. **Installed pyarrow 26.0.1:** `read_table(source, *, columns=None, ...)` takes a **list or dict** for
  `columns` (a tuple raises `ValueError`), so the call is `columns=list(COLUMNS)`; `BufferReader(obj)` takes bytes.
  Added to the refusals above: a table whose column names are not exactly `COLUMNS` (the second line of defence if
  `columns=` is ever dropped: all 14 columns would come back and be refused), an empty file, an empty `patient_id` or
  `trial_id`, an `annotation_id` that is not an integer (a `bool` is not), and any pyarrow, key, value or OS error at
  the edge, turned into a `LabelFileError` that names no value. No error message carries a cell's text: it names the
  row's `annotation_id` (or its row position when the ID itself is bad) and the field.

### 4.2 The exclusion list (`benchmark/exclusions/exclusions-v1.toml`, `instrument/exclusions.py`)

```toml
version = 1
[[exclude]]
annotation_id = 883
patient_id = "sigir-201519"
trial_id = "NCT02213809"
reason = "the criterion text is empty: not a rule a model can judge"
source = "planning/07 §4; decided 2026-12-02 (his), §15 item 2"
```

and the same for 886 ("the criterion text is the single word 'none'", `NCT00806091`). Every field is required. The
file is versioned as the prompts are: never edited in place, a change is `exclusions-v2.toml` (Phase 2 adds the
alignment review's rows), and its SHA-256 goes into every results file. **Applying it refuses a row whose ID is not
in the label file, or whose patient or trial does not match that row**, so a typo cannot exclude the wrong judgment.
It returns the kept judgments and the excluded ones, with their reasons, for the results JSON (`07` §13).

*As built 2026-12-08 (step 2):* **both rows confirmed against the label file's `annotation_id`, `patient_id` and
`trial_id` columns alone:** 883 is `sigir-201519` with `NCT02213809`; 886 is `sigir-201519` with `NCT00806091`.
`load_exclusions(path)` reads the bytes once and hashes and parses those bytes; the default path is the relative
`benchmark/exclusions/exclusions-v1.toml`, as `fetch.MANIFEST` is. The reader also refuses a list with no
`[[exclude]]` entry, a `version` that is not a positive integer, an unknown top-level key and an empty string field.
`apply(judgments, exclusions)` returns `Applied(kept, excluded, version, sha256)`, with `excluded` a tuple of
`ExcludedJudgment(judgment, reason, source)`; it refuses judgments that repeat an ID as well as the three cases above.
A duplicate entry is refused in `apply`, not at parse time. The reason for 886 reads "the criterion text is the single
word 'none': not a rule a model can judge" (this doc had only the first half).

### 4.3 Predictions (`instrument/predictions.py`)

`Prediction(annotation_id, outcome, label, sentences)`:
- `outcome` is one of the parser's seven kinds, imported from `instrument/parser.py` so the two cannot drift: `ok`,
  `unparseable`, `missing`, `invalid label`, `cut off`, `refused`, `no reply`;
- `label` is present if and only if `outcome` is `ok`;
- `sentences` is a tuple of sentence IDs, or `None` when the arm gave none that can be read.

`from_answer(annotation_id, answer)` turns one of the parser's `CriterionAnswer`s into a `Prediction`. A call-level
outcome (`cut off`, `refused`, `no reply`, `unparseable`) passes through unchanged. For an `ok` answer, the sentence
IDs are read from the second element of NIH's triple; anything there that is not a list of non-negative integers
becomes `None`, which counts as citing nothing in the evidence figures and changes no label. **Which call and
criterion number belong to which `annotation_id` is alignment, and alignment is Phase 2's;** this function takes the
ID as given.

*As built 2026-12-08 (step 2):* **what `raw` is for an `ok` answer** (`parser._read_label`): a list of exactly three
whose third element is a string, so the second element always exists for anything the parser produces. `from_answer`
still does not rely on it: a `raw` that is not a list, or has fewer than two elements, reads as `None` sentences
with the label kept. The second element must be a **list** (not a tuple or string) of non-negative integers, none a
`bool` or a float, or it reads as `None`; an empty list is a real, empty citation `()`. The constructor refuses, in
addition to label-iff-`ok`: an unknown outcome, a non-integer ID, and **sentences on a non-`ok` outcome**. An `ok`
answer with no label (hand-built; the parser cannot make one) raises `PredictionError`. `is_sentence_ids` is shared
with the label reader, so the file's lists and an arm's lists pass one test.

## 5. The scorer (`instrument/scorer.py`)

`score(judgments, predictions)` returns, for each judgment, **correct** or **wrong with its kind**: a prediction that
is `ok` with a label different from the consensus is wrong as `wrong label`, and any other outcome is wrong as itself.

- **Exactly one prediction per judgment, or it refuses.** A judgment with no prediction, a prediction for an ID that
  is not a judgment, or two for one ID is a `ScoringError`, never a silent pass and never a quiet "missing": the
  pipeline must supply "no reply" explicitly (`07` §6.1, §6.4 item 1: "nothing missing is ever counted as a pass").
- **An `ok` prediction whose label is outside its judgment's four is a `ScoringError` too.** The parser cannot make
  one (it files such a reply as `invalid label`), so one reaching the scorer is a bug upstream, and it is surfaced
  rather than counted. NIH's GPT-4 labels are all in their sets (§2).
- **Correct** is exact equality with the consensus label (both already normalized: the parser's, and the file's
  checked form). `07` §6.1 items 2-3.

*As built 2026-12-08 (step 2):* `score(judgments, predictions)` returns `tuple[Scored, ...]`, one
`Scored(judgment, prediction, verdict)` per judgment **in the judgments' order** whatever the predictions' order.
`Verdict` is the eight kinds: `correct`, `wrong label`, and the six failure kinds. It also refuses two judgments with
one ID. Its errors name up to ten IDs, sorted, and no text. `summarize(results, kind=None)` returns
`Summary(n, counts)` (every kind present, zeros included; construction refuses counts that do not cover the kinds or
do not add up to `n`), over all results or over one rule kind; `Summary.correct` is the count. No figure is built
beyond those counts. The `ok` label check is exact set membership, so a label the parser would have normalized
(`"Included"`) reaching the scorer is a `ScoringError` like any other outside label.

**The known-answer checks** (scope Delivers 4), as tests that read the pinned file and **run in CI** (§12.6):
**886 of 1,015 = 0.873; 320 of 356 = 0.899; 566 of 659 = 0.859; 884 of 1,013** (GPT-4's re-score after the two
exclusions, the figure later results sit beside). Each count is asserted as an integer; the paper's rounded figures
are asserted as the rounding of those counts.

**The scorer's own tests** (`07` §6.4; item 4 is the parser's, done in Phase 1):
1. **An arm that answers nothing** (every prediction `unparseable`; then every prediction `no reply`; then a mix of
   all six failure kinds) scores **0 of 1,013**, with every judgment in exactly one kind and the kinds summing to N.
2. **The constant-per-type script** ("not enough information" on every inclusion rule, "not excluded" on every
   exclusion rule) scores **exactly 656 of 1,013**.
3. **Copying the consensus scores 1,013 of 1,013; copying GPT-4's saved labels scores 884 of 1,013.**
4. (The parser's, Phase 1.)
5. **The paired bootstrap of two identical arms gives exactly 0 with a zero-width interval** (§8).

Items 1-3 and 5 run on the real 1,013 judgments in CI, and the same constructions also run on a small made-up label
set (three patients) that needs no input file, so the logic is tested where the file is absent too.

## 6. The figures for one arm (`instrument/analysis.py`)

All from one `score(...)` and one set of re-draws (§8), for any arm (GPT-4's saved answers included, as the
reference). Each proportion carries its count, its denominator and its 95% interval; counts with no denominator to
speak of (the confusion matrix) carry counts only.

| Figure (`07`) | Definition |
|---|---|
| **Accuracy over N** (§6.3, the headline) | correct / N; every failure counts as wrong |
| **On inclusion rules; on exclusion rules** | the same over each kind's judgments |
| **Accuracy among parsed answers only** | correct / judgments whose outcome is `ok` |
| **The failure rate by kind** | for each of the six failure kinds, its count / N (and `wrong label` / N beside them) |
| **Confusion matrix, per rule kind** | rows: the consensus's four labels; columns: the arm's four labels, then the six failure kinds |
| **Recall of "not enough information"** | judgments the arm labeled "not enough information" / judgments whose consensus is that label (293 on 1,015) |
| **Ruling-out recall** | judgments where the arm gave the consensus's ruling-out label / the 33 with a ruling-out consensus ("excluded" 10, "not included" 23) |
| **Ruling-out precision** | of the judgments the arm labeled "excluded" or "not included", those whose consensus is that same label |
| **Jointly parsed accuracy** (per pair, §9) | each arm's accuracy over the judgments both arms answered `ok` |
| **Evidence precision and recall** (descriptive only, `07` §2.1) | over the rows whose consensus cites at least one sentence (405 on 1,015): the arm's cited sentences found among the consensus's, pooled over those rows; recall the same the other way. An arm's `None` counts as citing nothing |
| **Cost and time** (§8) | §7 |

**The known answers on GPT-4's file** (scope Delivers 4, DoD 1), as CI tests: **ruling-out recall 28 of 33,
ruling-out precision 28 of 42, evidence precision 519 of 519 sentences (1.000) on 405 rows, evidence recall 519 of
627.** The same figures on 1,013 are asserted too: both excluded rows cite no sentence on either side and carry
"not excluded" from both GPT-4 and the consensus (checked 2026-12-08), so every one is expected unchanged, and the
test asserts the values rather than assuming it.
**The rest** (parsed-only, kinds, confusion, "not enough information" recall, jointly parsed) are proved on
constructed arms whose answers are known: for example, an arm that is `ok` on half the judgments and `cut off` on the
rest, whose parsed-only accuracy and failure rate follow from the construction.

*As built 2026-12-08 (step 4a):* `analyse(scored, redraws)` returns one frozen `ArmFigures`: `n`, the proportions
`accuracy`, `inclusion`, `exclusion`, `parsed_only`, `nei_recall`, `ruling_out_recall`, `ruling_out_precision` (each
an `Interval` at 95%), `rates` (an `Interval` for each of the seven kinds that are not `correct`, in `VERDICTS`
order), `confusion` (a `ConfusionMatrix` per rule kind: counts only, with the fixed rows and columns) and
`evidence` (`Evidence`: the row count, and precision and recall as `Interval`s, **an interval on a descriptive
figure being this build's choice**, so the shape is the same as every other proportion). The shapes are frozen so a
figure cannot be edited after it is made; `rates` and `confusion` are read-only mappings, and `ArmFigures` refuses
a result in which `correct` and the seven rates do not add up to N, each over N. **One public `figure_counts`**
builds every figure's per-patient `(numerator, denominator)` over **every** patient of the re-draws, by the names
in `FIGURES`, and `analyse` builds its intervals from exactly that; accuracy over N is `comparisons.accuracy_counts`
as it stands, and every other figure goes through one private builder, `_pooled`, which refuses a judgment whose
patient is not among the re-draws. Evidence is counted as **sets** of sentence IDs (§16 choice 3 and the prompt), on
the judgments whose consensus cites at least one; a `None` prediction cites none. The label order is one constant
per kind (`LABEL_ORDER`) and the ruling-out label another (`RULING_OUT`); a test holds each order's set to
`parser.LABELS[kind]`. `floor_predictions` is the instrument's own copy, a tuple of `ok` predictions with no
sentences, held equal to the fixture's by test on the made-up set and on the real file. A zero denominator is
"none predicted" (estimate `None`, left-out count carried), proved by an arm that never rules out and an arm that
answers nothing. Known answers on both N: `evidence/phase-1.5/known-answers.md`.

## 7. Cost and time (`instrument/costs.py`)

`07` §8, as pure functions of numbers handed to them, so `instrument/` reads no price file and no run record:
- **Cost per judgment and per 1,000 judgments** from each call's billed usage (input, output, cache read and cache
  write tokens; thinking is in output) at a given price per million (`Decimal`), at the Batch price and the standard
  price, divided by N. Cache tokens are priced at the input price, as `run/spend.py` does. **The two must agree:** a
  test charges the same usages through both and compares to the cent fraction (the test may import both; the
  instrument may not import `run/`).
- **Time:** for a local arm, seconds per judgment and per call, with the one-time model load reported apart; for a
  Claude arm, the batch's total turnaround only, never a per-call time (`07` §8, last item).
- Arm 5's one-time costs are separate inputs, never spread per judgment.

Proved on constructed usages and times; nothing real is costed in this phase.

*As built 2026-12-08 (step 4a):* the inputs are two frozen, self-refusing types, `Usage` (four token counts, each a
non-negative `int`, never a `bool` or a float) and `Price` (a positive, finite `Decimal` per million for input and
output; a float or an int is refused). `arm_cost(usages, price, n)` returns `Cost(total, per_judgment, per_1000,
calls, n)`, all `Decimal` and unrounded; `claude_cost` returns `ClaudeCost(batch, standard)` from the same usages.
Every operation runs in **one fixed `Context` of 50 digits**, never the ambient one (a test squeezes the ambient
context to 5 digits and gets the identical result): the total is exact, and a division by `n` is the correctly
rounded quotient at 50 digits, per 1,000 computed from the total and not from the rounded per-judgment figure. The
agreement test builds each usage as a saved reply's `usage`, reads it with `spend.billed_tokens` and prices it with
`prices.cost`, and the totals are **exactly equal** (3 usages by hand, and 210 usages at three prices). Time for a
local arm is `local_time(call_seconds, load_seconds, device, n)` returning `LocalTime` (total by `math.fsum`, so it
does not depend on the order of the calls; per call; per judgment over `n`; the load beside them and in none of
the three). **A Claude arm's time is `BatchTime`, one field, `batch_seconds`, a tuple of each batch's turnaround, on
a slotted frozen class**, so no per-call or per-judgment figure can be read off it or hung on it; it has no sum
either, because batches may overlap and a sum of turnarounds is not a duration (a choice this doc did not make).
`OneTimeCosts` is a tuple of labelled `OneTimeCost` amounts (a zero is allowed, a repeated label is not) with a
`total_usd` and no division.

## 8. The interval code (`instrument/intervals.py`)

**The re-draws** (`07` §7.1): the patients sorted by ID; `random.Random(20261202)`; for each of **10,000** re-draws,
53 draws of `rng.randrange(53)`, with replacement. **One set of re-draws serves every figure and every arm**, so
every paired comparison uses the same draws by construction. Each re-draw sums, over the drawn patients (a patient
drawn twice counts twice), the per-patient counts each figure needs, and computes the figure as a ratio of those sums
(the ratio estimator: total correct over total judgments in the re-drawn set, not the mean of patients' accuracies).

**The percentile interval:** the 10,000 values sorted; the endpoint at probability p is the linear interpolation at
position p × 9,999 (Hyndman and Fan's type 7, numpy's default). 95% uses p = 0.025 and 0.975. The primary comparisons'
98.3% is **exactly 1 - 0.05/3**, so p = 0.05/6 and 1 - 0.05/6 (§16, choice 5).

**A re-draw where a figure's denominator is zero** (an arm that never says "excluded", for its precision) is D6.

**Fixed against drift:** the generator's output is pinned by a test that hashes the first 100 re-draws' patient
indices; a Python change that alters `randrange` fails it loudly (Python is pinned to 3.13 already).

**The tolerance check** (scope finding 2, DoD 3; D2). The planning figure, **0.834 to 0.907** on GPT-4's saved
answers, was measured 2026-12-02 by code that left no script. The check: this code's 95% interval on GPT-4's 1,015
judgments (the set that day's figure was most likely measured on; the 1,013 figure is recorded beside it) must have
**each endpoint within 0.003 of the planning value**. The number is set here, before the code exists and before any
interval has been computed (§2). Why 0.003: an endpoint from 10,000 re-draws carries a Monte Carlo error of about
0.0005 (the 2.5th percentile's standard error, at the interval's measured spread); two independent implementations
then differ by about 0.0007, plus up to 0.0005 from the planning figure's rounding. 0.003 is over three times that,
and still small enough to catch a real difference of method, such as averaging patients' accuracies instead of
pooling judgments, which is what a miss would most likely mean. **A miss is investigated and recorded; the seed and
the code are never changed until the figure agrees.** Once it passes, this code's figure is the reference, and the
planning figure is kept beside it.

**The paired form:** for two arms on the same judgments, the difference of their figures in each re-draw; the
interval as above. Two identical arms give a difference of exactly 0.0 in every re-draw (the same arithmetic on the
same counts), so a zero-width interval at 0 (`07` §6.4 item 5).

*As built 2026-12-08 (step 3a):* `make_redraws(patients, count=10_000, seed=20261202)` returns a frozen `Redraws`
(`patient_ids` sorted, `seed`, `count`, `draws` in draw order, `multiplicities` per re-draw); it refuses no
patients, a repeated patient, and a `count` or `seed` that is not an `int`. `interval(counts, redraws,
alpha=0.05)` returns a frozen `Interval(numerator, denominator, estimate, alpha, low, high, left_out)`;
`paired_interval(counts_a, counts_b, redraws, alpha=0.05)` returns a `PairedInterval` of the same kind carrying
both arms' pooled counts, a separate shape so the reader can see which arm had no denominator. Both take
`alpha`, and `ALPHA_PRIMARY = 0.05 / 3`. Settled where the doc was silent: **a re-draw's left-out count is
returned in every case**, so a zero denominator on the data shows `left_out == 10,000` beside "none
predicted"; **the estimate is kept when more than 500 are left out** (only the interval goes); the 500 is read
as the module constant `MAX_LEFT_OUT` at call time (not a parameter), so a test can hold it at a measured
count; `percentile` and `draws_digest` (the SHA-256 the pin test records: the first 100 re-draws' indices as
comma-separated decimals, in draw order) are public for the tests' sake. The endpoint is `low + fraction * (next
- low)`, not a weighted sum, so equal neighbours give exactly that value and a zero-width interval is exactly
zero width. The tolerance check is not built: nothing here has been run on the label file or on GPT-4's answers. *(Run once after review, 2026-12-08: passed; §14a.)* *(Step 3b, 2026-12-08: one extraction, `paired_values(counts_a, counts_b, redraws)`, public, returning the kept differences in re-draw order and the left-out count; `paired_interval` now calls it and sorts a copy. No behaviour changed; `comparisons.py` reads the values for `k` and re-implements none of the arithmetic.)*

## 9. The comparisons (`instrument/comparisons.py`)

- **Primary** (`07` §7.2): **P1** open base vs Haiku 5.5, **P2** open fine-tuned vs open base, **P3** Opus 5.5 vs
  Haiku 5.5, named by arm IDs in one constant. Each: the paired difference in points, its 98.3% interval, and **the
  wording, chosen by code: "distinguishable on this benchmark" if the interval excludes zero, otherwise "not
  distinguishable on this benchmark"**, the only two strings either can produce. Zero inside or on the interval's
  edge is "not distinguishable". P2 is computed only if arm 5 is present (it may not ship).
- **Secondary, descriptive, 95%:** every other pair; each arm against GPT-4's saved answers on the same N, **carrying
  §2.1's caveat as a field of the comparison** (`gpt4_anchoring: true`), so no writer can lose it; the teacher against
  the student. No secondary gets a "distinguishable" wording.
- **Jointly parsed accuracy** for each primary pair (§6).
- **The smallest detectable difference** (`07` §7.2; D5): from the share of judgments where exactly one of the two arms
  is correct (`d`), N and the clustering factor `k`: **(z for the 98.3% interval + z for 80% power) × √(k × d / N)**.
  Before any run, with `07`'s assumptions (d = 10%, k = 3, N = 1,013): **5.6 points** (4.1 without the power term;
  `07`'s "4-6" brackets both). After the runs, `d` is measured, and `k` is measured as the paired bootstrap's variance
  over the variance independent judgments would give; both figures are published.

**Tests on constructed arms whose differences are known:** two identical arms (0, zero width, "not distinguishable");
on a made-up label set where every patient has a multiple of three judgments, an arm right on every judgment against
one wrong on exactly a third of each patient's ("distinguishable", the difference exactly a third in every re-draw);
an arm better by one judgment on the real 1,013 ("not distinguishable": the re-draws that miss that patient give 0); the
smallest detectable difference before the run equals the 5.6 above to the decimal; the GPT-4 caveat field on every
GPT-4 comparison and on no other.

*Dated note, 2026-12-08 ~10:20 AM (Opus, writing step 3b's prompt; his to strike):* **the teacher-beats-base rule
(`07` §10.7) is added to this module.** This section did not list it, but Phase 4 applies it "by the frozen analysis
from a checkout of the tag" (`phase-4-fine-tuned-arm.md` Part 2 item 7), and nothing between here and the tag builds
the analysis, so it must exist before Phase 2.5's lock: the paired difference teacher minus base at 95%, the rule
holding only if the interval lies wholly above zero; returned as an interval and a boolean, no wording. Also settled
in the prompt, where this section was silent: the **arm IDs** (`claude-opus-5-5`, `claude-sonnet-5-5`,
`claude-haiku-5-5`, `open-base`, `open-fine-tuned`; references `gpt-4` and `teacher`); a primary whose arm is missing
is **recorded as absent, never dropped**; `k`'s independent-judgment variance is `(d - estimate²) / N`; and
`accuracy_counts` keys every patient (3a review carry (a)). Built from `scratch/p1.5-s3b-comparisons-prompt.md`.

*As built 2026-12-08 (step 3b):* `instrument/comparisons.py`, built from `scratch/p1.5-s3b-comparisons-prompt.md`; its
constants are the prompt's (`ARM_IDS`, `GPT4`, `TEACHER`, `PRIMARY`, the two wording strings, `D_ASSUMED`,
`K_ASSUMED`, `POWER`), plus `OPEN_BASE`, `OPEN_FINE_TUNED` and `KNOWN_IDS`. **Shapes** (all frozen): `Comparison(a, b,
difference: PairedInterval, gpt4_anchoring)` is every comparison that is not a primary and has **no wording field**;
its constructor refuses two equal or unknown IDs and a `gpt4_anchoring` that is not exactly "GPT-4 is one side".
`PrimaryResult(comparison, wording, jointly_parsed, detectable)` is the only type with a wording. `Primary(name, a, b,
missing, result)` is computed (`missing == ()`) or absent (`result is None`, the missing IDs in the primary's own
order), and its constructor refuses both and neither. `JointlyParsed(n, a, b)` holds two 95% `Interval`s;
`MeasuredDetectable(d, k, with_power, line_only)`; `TeacherRule(comparison, holds)` (a `Comparison`, so it carries
the GPT-4 field too, false); `BeforeRun(n, d, k, alpha, power, with_power, line_only)`; and `Comparisons(n, primaries,
secondaries, teacher_rule, before_run)` is what `compare(results, redraws)` returns. Also public: `accuracy_counts`,
`check_paired`, `compare_pair(a, scored_a, b, scored_b, redraws, alpha)` (one comparison after its own pairing
check), `wording_of`, `smallest_detectable_difference` and `ComparisonError`.

**Settled where the prompt was silent.** `accuracy_counts(..., only=...)` also refuses an ID in `only` that is not a
judgment. `check_paired` compares every result with the first present in `KNOWN_IDS` order, refuses an empty
result, a repeated annotation ID and no results at all, and names the result's ID and the first differing
annotation ID (or the first extra one, for a result of another length); it runs first in `compare`, then
`accuracy_counts` refuses re-draws that do not fit. The secondaries come in this order: unordered arm pairs not
primary (`itertools.combinations` over `ARM_IDS`, so the earlier arm is `a`), then each arm against GPT-4 in
`ARM_IDS` order, then teacher against the fine-tuned student; **the teacher against the base arm is the rule, not
a secondary.** `k` is computed in integers: with `p` judgments only `a` got right, `q` only `b` right, `m = p + q`
and `N` judgments, the independent-judgments variance `(d - estimate^2) / N` is `(m N - (p - q)^2) / N^3`, so "the two
never disagree" and "every judgment is a one-way disagreement" are exactly zero, not near it; both give `k = None`
and no figure. The test re-derives `k` from the literal formula in floats and agrees to 1e-12. A result list may be a
list or a tuple, and the mapping's order does not matter. No timing is asserted: `compare` with all seven IDs on the
real 1,013 took about 1.0 s here.

## 10. The memorization probe's rule (`instrument/memorization.py`; D7)

`07` §11 fixes the probe (after the tag, open base model only, 10 SIGIR notes, the first half given, 50 tokens at
temperature 0, a match at 10 or more words in a row) and leaves three details, which decide its result and so are
frozen here:
- **Which notes:** 10 of the 53 test patients, sampled from the sorted IDs with `random.Random(20261202)`, the
  project's analysis seed.
- **The first half:** the note's numbered sentences (Phase 2's test-set numbering), cut after the first sentence at
  which the running character count reaches half the note's.
- **The match:** words are maximal runs of letters and digits, compared lower-cased; **a continuation matches if it
  shares a run of 10 or more consecutive words with the note's held-back half, anywhere in it.** The longest run for
  each note is recorded too, as description.

Tested on made-up notes only. **No test patient's note is read in this phase** (the probe runs in Phase 3).

*As built 2026-12-08 (step 4a):* `probe_patients` refuses fewer than 10 IDs, a repeat, and an empty or non-string ID,
and returns `random.Random(SEED).sample(sorted(ids), 10)` in sampled order (`SEED` imported from `intervals.py`).
**Pinned on 53 constructed IDs `p00` to `p52`**: `p10, p39, p19, p00, p46, p08, p32, p15, p34, p45`, a value read off
Python 3.13.14 and not worked out by hand (as step 3a's draw digest was). `split_note` returns the given and the held-back
halves as tuples of the sentences' own texts, and raises `UnprobeableNote` (a `MemorizationError`) for fewer than
two sentences, no characters, or a cut after the last sentence; each message says which, by counts, and carries no
text. `words` cuts the maximal runs of letters and digits (`[^\W_]+`) **from the text as written and lower-cases each
word afterwards**: the other order splits "\u0130stanbul" in two, because its lower case ends in a combining mark that
is not a letter. `match_continuation` finds the longest run of consecutive words shared anywhere in the
continuation and anywhere in the held-back half (dynamic programming, sentence boundaries ignored) and returns
`MatchResult(longest_run, matches)`, which refuses a `matches` that is not `longest_run >= 10`. **The not-probed rule is
`summarize_probe(sampled, results)`:** `results` maps each sampled patient to a `MatchResult` or `None` (not
probed); it refuses a result for a patient that was not sampled and a sampled patient with no result, so no one can
be swapped in; `ProbeSummary` reports `probed`, `matched` and `not_probed` (IDs, in sampled order), and a note not
probed is in no other count. It has no "no match" count to put one in.

*Changed at Opus's step 4a review, 2026-12-08 (his yes to both):* **(1) a held-back half of fewer than 10 words cannot
be probed.** No continuation can share 10 words in a row with it, so the note would count as a no-match it could never
have been anything but, which leans the probe toward "no contamination"; `split_note` raises `UnprobeableNote` for it
(words counted by `words`, across the held-back sentences), and the summary reports it as not probed. **(2) Both texts
are put in Unicode's composed form (NFC) before they are cut into words**, so an accented letter typed as a letter and
a separate combining mark is the same word as its one-character form (step 4a's noticed item (b)). Neither is in `07`
§11, which leaves these details to this section, so no planning patch.

## 11. The results JSON and the page's data (`instrument/results.py`, `score.py`)

**Schema v1** (`"schema": "nightingale-coxcomb/results/v1"`): the inputs' identities (the label file's revision and
SHA-256, the exclusion list's version and SHA-256); **the SHA-256 of each instrument source file the figures come
from** (D3); N; the excluded judgments with reasons; per arm, every §6 figure as `{count, of, value, interval}`, the
confusion matrices and the kinds; the comparisons with their wording and caveat field; the smallest detectable
difference before and after; the floor; GPT-4's re-score; and the memorization result when there is one. A test pins
the key set, and a golden file built from a constructed arm is compared byte for byte.

**Byte-deterministic on the same inputs** (scope amendment, Phase 6 item 1): keys sorted; two-space indent; UTF-8;
one trailing newline; every float rounded to six places; no time, no path, no host, no commit. The seeded re-draws
make the intervals identical run to run.

**Two files are written now, both committed, both recomputed by `make check` and CI and compared byte for byte:**
- `benchmark/results/reference-gpt4.json`: NIH's GPT-4 answers through the whole analysis (as the reference, never
  an arm), on 1,013 and on 1,015. It proves the writer on real data and measures what Phase 6's re-scoring check will
  cost in CI.
- `web/src/data/page.json` (schema `nightingale-coxcomb/page/v1`): the page's figures only: 886 of 1,015, 0.873, its
  interval, the published 0.873 beside it, the re-score on 1,013, the label file's revision and SHA-256, and the
  instrument hashes. It sits inside `web/`, so a deploy from `web/` carries it (the scope doc's last known risk).

**Targets:** `make score` writes both; `make score-check` (in `make check`) writes them to a temporary folder and fails
on any byte that differs from the committed copy, naming the file and the first differing line. **Its runtime in CI
is recorded** at step 5 (Phase 6 needs it).

*As built 2026-12-08 (step 4b):* **`instrument/results.py`** is `serialize` (the one function both files go
through), `results_bytes`, `reference_bytes` and `page_bytes`, over `Identities` (the label file's ID, revision and
SHA-256, and the instrument hashes) and `ArmResult` (an `ArmFigures` with its optional `ClaudeCost`, `LocalTime` or
`BatchTime`, and `OneTimeCosts`); the exclusion list's version and SHA-256 are read off the `Applied`, so they
cannot disagree with it. It is pure: a test scans its imports for anything that reads a file, a clock or a host.
**The converter** rounds every float to six places and writes `-0.0` as `0.0`, refuses NaN and infinity naming the
key path, keeps a `bool` a `bool`, writes a `Decimal` as a string (a cost's `total` and a one-time amount exact with
trailing zeros dropped, `per_judgment` and `per_1000` quantized to 10 places, `ROUND_HALF_EVEN`, under its own
50-digit context), and refuses any type it does not know by name; exact types only, so an `IntEnum` or an
`OrderedDict` is refused too. **Only `reference_bytes` can write `as_published`**: it is a keyword-only argument no
other function has (a test reads the signatures), and it refuses figures that are not over every one of the label
file's judgments. **Inner keys** (`snake_case` mirrors of the shapes' field names; the ones chosen here are marked
*): a figure is `count`*, `of`*, `value`*, `interval` (`level`*, `low`, `high`, or `null`) and `left_out`; a paired
figure is `numerator_a`, `denominator_a`, `numerator_b`, `denominator_b`, `value`*, `interval`, `left_out`; a result's
`figures` has the `ArmFigures` fields by name (`rates` keyed by verdict, `confusion` keyed by kind as `rows`,
`columns`, `cells`, `evidence` as `rows`, `precision`, `recall`); `cost` is `batch` and `standard`, each `total`,
`per_judgment`, `per_1000`, `calls`, `n`; `time` is `{kind: "local", device, total_seconds, per_call_seconds,
per_judgment_seconds, load_seconds, calls, n}` or `{kind: "batch", batch_seconds}` (`kind`*); `one_time_costs` is
`items` (`label`, `usd`) and `total_usd`*; `comparisons` is `n`, `primaries` (`name`, `a`, `b`, `missing`, `result`
with `comparison`, `wording`, `jointly_parsed` as `n`, `a`, `b`, and `detectable` as `d`, `k`, `with_power`,
`line_only`), `secondaries` (`a`, `b`, `gpt4_anchoring`, `difference`), `teacher_rule` (`comparison`, `holds`) and
`before_run`; `memorization` is `probed`, `matched`, `not_probed` and `entries` (`patient_id`, `probed`*,
`longest_run`, `matches`); `as_published` is `n`, `figures`, `published` (`source`, `accuracy`, `inclusion`,
`exclusion`: NIH's three published figures, constants with `planning/07 §1` named) and `matches_published`* (each
figure's estimate rounded to three places equals the published one). The page is `schema`, `gpt4_all_judgments`*,
`published_accuracy`, `gpt4_after_exclusions`*, `labels` (`revision`, `sha256`) and `instrument`. **`score.py`**
builds both files from the real inputs (`Paths`, every default relative to the repo root, every one a parameter),
`write` writes them and prints each path and its byte count, `check` builds the same bytes in memory and reports
**every** file that is missing or differs (first differing line, "run `make score` and commit the result"), then
prints the elapsed seconds. Exit codes: 0, 1 for any failure (a file that differs, or an input that is missing,
mismatched or malformed: `make fetch` is named), 2 for a usage error. **The consequence, said once more:** any edit
to any file in `instrument/` changes a hash, so `make check` fails until `make score` is run and the result
committed. Verified and measured: §14a.

*Changed at Opus's step 4b review, 2026-12-08 (his yes):* the writer also checks that what it is handed comes from **one scoring**, not merely that it names the same results: every comparison written (each computed primary, each secondary, the teacher rule's) must carry, as its two pooled counts, exactly the accuracy counts of the two results handed in (`compare` builds both from `accuracy_counts`), and the re-draws must be over exactly the kept judgments' patients. Before this, comparisons built from another scoring of the same arms at the same N would have been written beside figures they did not come from (the case is Phase 3's runner assembling results from records). 2 tests.

## 12. The page (`web/`)

### 12.1 What it shows

Plain and unstyled beyond legibility (`planning/06` §8.3): browser fonts, no colors of its own, one column. In this
order, every sentence his (§12.3):
1. **What this is:** a build in progress of an independent project.
2. **The figure:** GPT-4, as NIH published it, agreed with the physicians' consensus on **886 of 1,015** judgments,
   **87.3%** (its interval), on written case descriptions of adult patients (`06` §5). The numbers are slots filled
   from `page.json`, never typed into a sentence, so his words cannot drift from the scorer.
3. **`07` §2.1's caveat**, beside it: the physicians labeled with GPT-4's answers in front of them.
4. **The notice, as far as it applies** (scope finding 5): information to discuss with the care team, not advice or a
   decision; not tested on children's medical records. **The independence line:** not affiliated with or endorsed by
   NIH, NCI or ClinicalTrials.gov; no logos.
5. **NIH's citation** (quoted, from `docs/DATA-LICENSES.md`), a link to the repository, and **the commit the page was
   built from** (§12.5).

### 12.2 The files

- `package.json` (exact versions, §2; `engines.node` `>=22.13.0 <23` as Horizon Compact's), `package-lock.json`,
  `tsconfig.json` (Horizon Compact's strict set), `vite.config.ts`, `index.html` (`<meta name="robots"
  content="noindex">`, the title "Nightingale Coxcomb", no favicon), `src/main.tsx`, `src/App.tsx`, `src/copy.json` and
  `src/copy.ts` (its typed reader), `src/data/page.json`, the tests, `scripts/check-dist.mjs`, `vercel.json`.
- **`npm run check`**: `prettier --check .`, `tsc --noEmit`, `vitest run`, `vite build`, `node scripts/check-dist.mjs`.
  **`make web-check`** runs it; `make check` runs `web-check`; `make install` adds `npm --prefix web ci`.

### 12.3 The copy file and his words

`web/src/copy.json`, **keyed by page** (scope amendment, Phase 6 item 3), so Phase 6 grows it rather than replaces it:

```json
{ "pages": { "skeleton": { "entries": [
  { "key": "what-this-is", "voice": "own", "text": "[his: ...]" },
  { "key": "figure", "voice": "own", "text": "[his: ... {correct} of {n} ... {percent} ({interval}) ...]",
    "slots": ["correct", "n", "percent", "interval"] },
  { "key": "citation", "voice": "quoted", "source": "NCBI's TrialGPT README at 1b3242c", "text": "Qiao Jin, ..." }
] } } }
```

- **`voice`** is `own` (the site speaking) or `quoted` (with a required `source`): what the word check reads (scope
  amendment, Phase 6 item 2).
- **A test fails while any `[his:` placeholder remains**, Horizon Compact's rule, so the page commit cannot land
  without his words. **A second test fails if a `figure` entry lacks any of its slots,** or if the rendered page does
  not show the count, the percent and the interval together (`06` §11 item 4).
- **His, to write:** what-this-is (one or two sentences); the figure sentence, around its four slots; the caveat; the
  notice and the independence line. **Claude drafts only labels** ("Source code", "Built from commit", "Citation"),
  each listed for his approval at step 6, and the citation is NIH's text. **Wording flags for his drafts** (`06` §4.1,
  §4.3; flagged here so nothing is a surprise at review): the interval needs a plain gloss at first use (for example
  "a range the true figure likely falls in"); "accuracy" is allowed but "as accurate as a doctor" and any physician
  comparison beyond `06` §5's template are not; "trial" at first mention is "clinical trial"; "adult patients" is
  required by the template; "excluded", "eligible" and "matches" never appear in the site's voice.

### 12.4 The word check (`wording.py`; scope decision 2, Phase 5 decision 4)

- **Over any sequence of `(text, voice, where)`**, so Phase 5 calls it on stories and explanations and Phase 6 on the
  whole site. `quoted` text is skipped; `own` text is checked.
- **The terms:** `06` §4.1's never column as patterns with word boundaries, case folded: eligible, qualifies, can
  join, can enroll, disqualified, ruled out, excluded, matches you / your child with trials, finds trials for you,
  cure, breakthrough, promising, hope, fight, battle, warrior, beat, AI doctor, as accurate as a doctor, validated,
  arm or arms; and **"trial" alone at its first mention on a page** (the first `trial` or `trials` in the page's own
  voice, in reading order, must be "clinical trial(s)"). The context-dependent rows ("excluded as a verdict", "hope as
  a promise") are matched whatever the context, and an entry may carry an `allow` line with a term and a reason,
  printed on every run, as Horizon Compact's name guard did.
- **Tests:** every term caught; quoted text skipped; the first-mention rule both ways; `allow` honoured and
  printed. **A pytest test runs it over `web/src/copy.json`**, so `make check` fails on a never word in his copy, and a
  Vitest test checks that the page renders the entries in the file's order (so "first mention" means what a reader
  sees first).

### 12.5 The commit, `noindex`, and the built files

- **The commit:** `vite.config.ts` reads `git rev-parse HEAD` and `git status --porcelain` at build time and defines
  two constants; the page shows the commit, linked to it on GitHub, and says so if the tree was not clean. A deploy is
  refused from a dirty tree (§12.7).
- **`noindex` twice:** the meta tag in `index.html`, and `X-Robots-Tag: noindex` in `web/vercel.json`'s headers.
  **The same headers carry a content security policy** (`default-src 'none'; script-src 'self'; style-src 'self';
  img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`
  and `Referrer-Policy: no-referrer`, as Horizon Compact's; `npm run preview` serves the same policy, so a violation
  shows locally.
- **`check-dist.mjs`** fails on: no robots meta with `noindex` in `dist/index.html`; any script, stylesheet, font or
  image from another host (a link a reader clicks is allowed; a request the page makes is not); an inline script, a
  `<style>` element or a `style` attribute; JavaScript over 100 KB gzipped; any `[his:` left in the built files.
- **`vercel.json`** also states `framework: "vite"`, `buildCommand: "npm run build"`, `outputDirectory: "dist"`, so the
  build does not depend on what Phase 0's placeholder left in the project's dashboard settings.

### 12.6 Accessibility, and CI

- **`axe-core` in Vitest (jsdom), no violations**, as Horizon Compact's; plus a heading order test (one `h1`, no
  skipped level) and every link's text non-empty. *Named limit:* axe cannot measure color contrast in jsdom. The page
  sets no colors, so its contrast is the browser's default text on its default background, AA by construction; the
  review step checks it at 200% zoom, in light and dark modes, with the browser's own audit.
- **CI** (`.github/workflows/ci.yml`): `actions/setup-node@v7` with Node 22.20.0 and npm's cache keyed on
  `web/package-lock.json`; `npm --prefix web ci`; **`actions/cache@v6` on `benchmark/inputs/raw/hf-labels/`, keyed on
  the manifest's hash**; then `python -m nightingale_coxcomb.fetch fetch --only hf-criterion-labels`, which verifies the
  cached file's checksum or downloads the 176 KB file and checks it (scope Delivers 8). **`fetch --only <id>`** is new
  (a repeatable option; an unknown ID is an error). `tests/inputs.py`'s `require` stops skipping in CI for the inputs
  CI fetches (one constant, `IN_CI`), so the known-answer tests **run** there, and a missing label file fails CI
  rather than skipping.

### 12.7 The deploy (scope decision 1; D4)

1. **Once:** `vercel link` from `web/` to the existing `nightingale-coxcomb` project (writes `web/.vercel/`, which git
   ignores), then `vercel pull --yes --environment=production`.
2. **`make deploy-check`** (no network but the Vercel build's own): the tree is clean; `HEAD` equals `origin/main`, so
   the commit on the page exists on GitHub; `npx vercel@68.6.0 build --prod` from `web/`; then it checks
   `.vercel/output`: the robots meta in the static `index.html`, and `X-Robots-Tag: noindex` and the content security
   policy in `config.json`'s routes. It prints the deploy command and stops.
3. **His command, typed:** `npx vercel@68.6.0 deploy --prebuilt --prod` from `web/`.
4. **The live check:** the response headers of `https://nightingale-coxcomb.vercel.app` carry `x-robots-tag:
   noindex`; the page shows the commit just deployed; the placeholder is gone. Recorded in
   `evidence/phase-1.5/deploy.md`.

*As built 2026-12-08 (step 5, Sonnet; Opus review pending):* §12.1-§12.6 are built as written, with these additions
and departures (the numbers, the checks and the choices are in §14a). **Files:** beside §12.2's list, `.prettierrc`
(Horizon Compact's three keys), `src/globals.d.ts` (the types of the two build constants), `src/build.ts` (the
constants, the repository URL, `commitUrl`), `src/format.ts` (the one module that formats a number) and `src/data.ts`
(the page file's reader). **The copy file** has ten entries in reading order: `what-this-is`, `figure`, `caveat`,
`notice`, `independence` (his; placeholders now), then `citation-label`, `citation` (quoted: NIH's TrialGPT citation
from `DATA-LICENSES.md`, with the markdown italics dropped), `source-code-label`, `built-from-label` and
`built-from-dirty` (labels, drafted by Claude for his approval at step 6). **The page** is one `h1` (the name), five
paragraphs and one `dl` (citation, source code, built-from commit); no other heading, and no stylesheet at all.
**The interval** is written "83.4% to 90.7%"; the word "to" is Claude's, for his approval. **The page file's reader**
reads `gpt4_all_judgments` and `published_accuracy` only, refuses a `null` interval by name (§14a, step 4b's item (h):
a figure shown as its count alone is for Phase 6's many figures, and is not built) and refuses a value that is not its
count over its total. **`vite.config.ts`** exports `SECURITY_HEADERS`, `readBuildState` and `configFor`, so the tests
can reach each; it throws in every mode outside a git checkout (Vitest's included). **`wording.py`** has 21 terms and
the first-mention rule; an entry's `where` is `page/key`. **`make check`** now runs `... score-check wording-check
keys root-check ledger-check runs-check manifest-check web-check`. **CI** runs `actions/setup-node@v7` (its inputs
checked against its `action.yml`), then `npm --prefix web ci`.

## 13. Definition of done, and the proof of each

| # | Scope doc item | Proof |
|---|---|---|
| 1 | CI re-scores GPT-4 to 886 of 1,015, 0.899 and 0.859, and checks ruling-out recall 28 of 33, precision 28 of 42, evidence precision 1.000 on 405 | the known-answer tests, run (not skipped) in CI; the run's ID |
| 2 | `07` §6.4 items 1, 2, 3 and 5 in CI; every other figure tested on constructed arms, the wording and the schema included | the tests (§5, §6, §9, §11) |
| 3 | The interval reproduces 0.834 to 0.907 within its tolerance; its own figure recorded | the tolerance test; `evidence/phase-1.5/known-answers.md` |
| 4 | The committed JSON matches what the scorer produces, in CI | `make score-check`, in CI |
| 5 | The live page as Delivers 9, every sentence his, `noindex` in the built files and the live response, the placeholder gone | `check-dist.mjs`; `make deploy-check`; `evidence/phase-1.5/deploy.md` |
| 6 | The word check and the accessibility test pass | the tests |
| 7 | `make check` and CI green, `web-check` included; the root under its cap | CI's run on the closing commit; `make root-check` |
| 8 | The explanation of how a score is checked exists; $0 spent | `docs/score-checking-explained.md`; `make ledger-check` unchanged |

### 13a. The DoD audit, 2026-12-08 ~4:50 PM (at the close)

| # | Met? | The proof |
|---|---|---|
| 1 | **yes** | The known-answer tests run, not skipped, in CI: run 48171651827 (`b960498`) passed 1,733 with 8 skipped, all 8 the TREC-input tests CI does not fetch (`CI=true pytest -rs` lists them: `tests/inputs.py` and `test_sentences.py`, none a label test). 886 of 1,015, 0.899, 0.859, 28 of 33, 28 of 42, 1.000 on 405: `evidence/phase-1.5/known-answers.md` |
| 2 | **yes** | §5, §6, §9, §11 tests (steps 2-4, §14a); item 5 on the real file (step 3b) |
| 3 | **yes** | 0.834101 to 0.906578 against 0.834 to 0.907, tolerance 0.003, run once (step 3a); `tests/test_interval_tolerance.py`; the evidence file |
| 4 | **yes** | `score-check` matched both files in CI (runs 48145715037 and 48171651827) |
| 5 | **yes** | The live check, `evidence/phase-1.5/deploy.md`: `x-robots-tag: noindex` and the policy in the live response, the robots meta in the HTML, commit `5980a24` clean, no `[his:`, Phase 0's placeholder replaced; `make deploy-check` exit 0. *Every sentence his:* drafted by Opus at his request and approved by him as drafted (step 6; his choice on that pass) |
| 6 | **yes** | `wording-check` and the axe tests pass in `make check` and CI |
| 7 | **yes, pending one read** | `make check` exit 0 at the close (`web-check` included); CI green on `b960498`; `root-check` 15 of 16. **Item 7's CI run on the closing commit is read after his commit** |
| 8 | **yes** | `docs/score-checking-explained.md` (his answers to its four-question check pending); `docs/spend-ledger.csv` unchanged since `a3e8fcd`, so **$0** in this phase |

## 14. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-08 ~2:35 AM: all seven as recommended]** | He reads this doc and takes D1-D7. The `runs-check` fix and the KNOWN-GAPS entries of 2026-12-08 (uncommitted) ride with C1 | him | C1 |
| 1 **[done 2026-12-08: Opus; §14a]** | `uv add pyarrow==26.0.1`, `uv.lock`; the `mypy` override; the architecture rules (§3); `fetch --only`; `tests/inputs.py`'s `IN_CI`; CI's label fetch and cache (no Node yet) | Claude (Sonnet, from a `scratch/` prompt) | C1 |
| 2 **[done 2026-12-08: Sonnet; Opus reviewed; §14a]** | `labels.py`, `exclusions-v1.toml` and `exclusions.py`, `predictions.py`, `scorer.py`; the known-answer counts; `07` §6.4 items 1-3 | Sonnet; Opus reviews | C2 |
| 3 **[done 2026-12-08: 3a and 3b, Sonnet; Opus reviewed both; §14a]** | `intervals.py`, then **the tolerance check, run once by Opus with him told the result first**; `comparisons.py`; item 5; the evidence file | Opus (the check), Sonnet (the rest) | C3 |
| 4 **[4a and 4b done 2026-12-08: Sonnet; Opus reviewed both, §14a; C4 his, one commit]** | `analysis.py`, `costs.py`, `memorization.py`, `results.py`, `score.py`; the two committed JSON files; `make score`, `make score-check`; the CI runtime | Sonnet; Opus reviews | C4 |
| 5 **[done 2026-12-08: Sonnet; Opus reviewed, three changes (§14a); C5 with step 6]** | `web/` (§12.2-12.6), `make web-check`, `make install`'s npm step, CI's Node steps; `wording.py` and its tests; the copy file with placeholders | Sonnet; Opus reviews | C5 (with step 6) |
| 6 **[words in and `make check` green 2026-12-08, drafted by Opus at his request and approved by him; his browser review done ~3:45 PM; §14a]** | **His words** into `copy.json`; the drafted labels approved; Claude reads every sentence against `06` and flags; the review at phone and desktop widths, light and dark, 200% zoom | him; Claude flags | C5 |
| 7 **[done 2026-12-08: deployed `5980a24`, live check passed; `evidence/phase-1.5/deploy.md`]** | `vercel link`, `vercel pull`; `make deploy-check`; **his deploy command**; the live check | him, Claude reading | C6 |
| 8 **[done 2026-12-08: his answers to the check pending]** | `docs/score-checking-explained.md`, with a short check; version `0.1.5`; `ROADMAP.md`, `KNOWN-GAPS.md`; the DoD audit | Claude; he answers the check | C6 |

**The commits are his**, each after `make check` passes, `phase 1.5: ...`. The exact files in each are listed when it
is ready. **Steps 2-4 do not wait on his words, and his words do not wait on steps 2-4**: he can write while the
analysis is built. Against the calendar: 4 to 6 days were planned (`calendar-check.md`), closing in week 2 (12/14-12/20)
before Phase 2's code. Phase 1 closed on week 1's first day, so a close around 12/12-12/14 keeps the plan's margin.

### 14a. As built (newest last)

**Step 1, 2026-12-08 ~2:50 AM (Opus, in session; no Sonnet prompt, it was small).** Built as the table says:
- **`pyarrow==26.0.1`** in `pyproject.toml` and `uv.lock`; a `mypy` override beside nltk's; the architecture test
  gains `test_only_the_label_reader_imports_pyarrow` by a dated note (it passes on zero importers until step 2).
- **`fetch --only <id>`**, repeatable, fetch mode only (`check --only` is a usage error, exit 2); an ID not in the
  manifest downloads nothing and exits 2; a present file is verified, never trusted. 6 tests.
- **`tests/inputs.py`'s `IN_CI`** (`hf-criterion-labels`): `require` now skips in CI only when a test needs an input
  outside it. **`tests/test_ci_inputs.py`** (5 tests) keeps the workflow's `--only` IDs equal to `IN_CI`, checks the
  fetch comes before `make check`, and pins both sides of the skip rule.
- **CI:** `actions/cache@v6` on `benchmark/inputs/raw/hf-labels`, keyed on the manifest's hash, then `fetch --only
  hf-criterion-labels`, before `make check`. No test needs the label file yet, so the first CI run proves the fetch
  and the cache only; step 2's known-answer tests are the first to use it.
- **Mutation checks, by hand, each restored and re-run green:** (a) the `--only` filter removed failed
  `test_only_fetches_the_named_inputs_and_nothing_else`; (b) `require` skipping in CI whatever it is asked for
  **at first made `test_in_ci_..._fails_if_one_is_missing` skip, not fail** (`pytest.skip` escapes
  `pytest.raises`); the test now turns a skip into a failure, and the mutation fails it.
- `make check` exit 0, **886 passed** (874 before; 12 added). The CI command run locally: `1 files (--only), all
  checksums match`.

**Step 2, 2026-12-08 (Sonnet, from `scratch/p1.5-s2-labels-scorer-prompt.md`; Opus review pending).** Built, and
nothing of Phase 1's `instrument/` changed (`parser.py`, `request_builder.py`, `request_body.py` and `sentences.py`
are untouched):
- **`instrument/labels.py`** (the only pyarrow importer; the architecture test now bites on one importer),
  **`instrument/exclusions.py`** with `benchmark/exclusions/exclusions-v1.toml`, **`instrument/predictions.py`** and
  **`instrument/scorer.py`**; the as-built notes are in §4.1-§4.3 and §5. No bootstrap or interval was built or run,
  and no evidence file was created (the tolerance check and `known-answers.md` are step 3's).
- **Choices this doc did not make:** `parse_labels` and `load_labels` return one `Labels` value rather than two
  functions; the extra refusals listed in §4.1 (an empty file, an empty patient or trial ID, a column-name check as
  the second guard behind `columns=`); `columns=list(COLUMNS)` because pyarrow 26.0.1 refuses a tuple; a list of no
  `[[exclude]]` entries is refused; a non-`ok` `Prediction` may not carry sentences; `Scored` and `Summary` shapes (§5);
  duplicate sentence IDs and unsorted sentence lists in the file are not refused (the doc did not ask).
- **Confirmed from the label file's ID columns only:** 883 is `sigir-201519` / `NCT02213809`; 886 is `sigir-201519` /
  `NCT00806091`; both as §4.2 had them. The known counts reproduced through the phase's own code before any test was
  written: 886 of 1,015; 320 of 356; 566 of 659; 884 of 1,013; 53 patients.
- **Tests added: 208** (`make check` **1,094 passed**, from 886): `test_labels.py` 79 (the reader, on a parquet
  fixture whose `note` and `criterion_text` hold a sentinel), `test_exclusions.py` 30, `test_predictions.py` 57,
  `test_scorer.py` 29 (`07` §6.4 items 1-3 on a made-up set of three patients, 18 judgments, counted by hand, floor
  9, GPT-4's made-up answers 14 right), `test_known_answers.py` 13 (the same items and NIH's figures on the real file;
  run under `CI=1` to confirm they run and do not skip). Shared builders: `tests/label_fixtures.py`.
- **Mutation checks, by hand, each restored and re-run green** (failures counted over the five new test files):
  (1) `read_table` without `columns=`: **85 failed**, among them `test_read_table_is_asked_for_exactly_the_eight_columns`
  and `test_the_sentinel_comes_back_nowhere` (the schema check refuses the 14-column table, so every reader test
  and every real-file test fails with it); (2) a missing prediction scored as `no reply`: **2 failed**,
  `test_a_judgment_with_no_prediction_is_refused` and `test_a_refusal_scores_nothing`; (3) labels normalized before
  checking: **10 failed**, all of `test_a_label_that_differs_only_in_case_or_spacing_is_refused`; (4) `apply` ignoring
  a patient mismatch: **1 failed**, `test_a_wrong_patient_is_refused`; (5) an `ok` label outside its set counted as
  `wrong label`: **6 failed**, `test_an_ok_label_outside_its_kinds_four_is_refused` and the five cases of
  `test_a_label_the_parser_would_have_normalized_is_still_outside_the_set_here`; (6) the exclusion list not applied:
  **10 failed**, among them `test_gpt4_after_the_two_exclusions_is_884_of_1013`. Every mutation was caught by a test
  written for it; none needed a new test added afterwards.
- **`make check` exit 0, 1,094 passed** (886 before; 208 added); ruff, mypy strict and the pre-commit hooks pass
  on the new files; the root is 14 of 16.
- **Opus review, 2026-12-08 ~9:40 AM.** Read all five modules, the five test files and the fixtures; `make check`
  re-run (exit 0, 1,094 passed) and `test_known_answers.py` under `CI=1` (13 ran, none skipped). **One fix:**
  `COLUMNS` holds **eight** names, not nine (the file's 14 are eight read and six never); the miscount was this doc's
  (§3, §4.1) and the step's prompt, and the build carried it into `labels.py`'s docstrings and two error messages, and
  into test names and a `NINE` constant. All corrected to eight; no behaviour changed. **One extra mutation:** the
  consensus and GPT-4 label columns read swapped. Accuracy is symmetric under that swap, so the 886, 320, 566 and 884
  tests cannot see it; it fails 23 tests, among them `test_a_good_file_comes_back_as_plain_records` and, on the real
  file, the floor test (656). **Checked and kept as built:** 886's reason text matches `07` §4 ("Neither is a rule a
  model can judge"); a non-`ok` prediction carries no sentences, so an `invalid label` answer's citations count as
  none in the evidence figures, which are descriptive only (`07` §2.1); `Judgment` checks nothing at construction
  (only the reader, which checks every field, and tests build one); the relative default paths follow `fetch`'s.

**Step 3a, 2026-12-08 (Sonnet, from `scratch/p1.5-s3a-intervals-prompt.md`; Opus review and the tolerance check
pending).** `instrument/intervals.py` and `tests/test_intervals.py`; no existing file changed. Standard library
only. **No interval was computed on the label file, on GPT-4's answers or on any scored result**, in a test, a
script or a print; no tolerance test and no evidence file exist (the check is step 3's, Opus's, run once).
- **Built:** as §8's as-built note: `make_redraws`, `Redraws`, `interval`, `Interval`, `paired_interval`,
  `PairedInterval`, `percentile`, `draws_digest`, `IntervalError`, and the five constants. One figure over 10,000
  re-draws of a constructed 53-patient set took **0.017 s** (the paired form 0.031 s; building the 10,000 re-draws
  0.10 s, once, shared by everything).
- **Installed Python checked, not remembered:** 3.13.14's `randrange(n)` with no `stop` is `_randbelow(n)`, which
  is `getrandbits(n.bit_length())` redrawn while `>= n` (so a draw can consume more than one generator word, and
  the pin test is what catches a change). `statistics.quantiles(..., method="inclusive")` is type 7, interpolating
  `(data[j] * (n - delta) + data[j+1] * delta) / n`; it agrees with `percentile` to float rounding at 0.025, 0.975,
  0.05/6 and 1 - 0.05/6 on lists of 2 to 10,000 values, so the tests compare with `pytest.approx`, not `==`.
- **Pinned:** the SHA-256 of the first 100 re-draws' indices for 53 patients at the seed,
  `88a7e569371ff864ccac038a7f8932aa237ee6233c64bf3da4bec0cb9c8d0078`.
- **Choices this doc and the prompt did not make:** those in §8's as-built note, and also: `paired_interval`'s
  `alpha` defaults to 0.05 like `interval`'s; `alpha` refuses a bool, a non-number and NaN as well as the range;
  a count pair must be a `tuple` of two `int`s (a float or a list is refused); `Redraws` checks its own shape at
  construction; **the two seeds the D6 boundary tests use (424 leaves out exactly 500 re-draws, 567 exactly
  501) were found by searching seeds 1-3,000 on constructed counts only** (patients `p00`-`p02` the only ones
  with a denominator), and the tests re-derive both counts independently from `Redraws.draws`.
- **Tests added: 64** (`make check` **1,158 passed**, from 1,094): the pinned digest, the draw order against a
  fresh `random.Random`, sorted-before-drawing, determinism; type 7 by hand and against the standard library as
  an independent oracle; the pooled ratio against the mean of ratios; a patient drawn twice; zero-width
  intervals; D6 at 500 and 501, far over, zero on the data, no row as (0, 0), left out of one figure only, and
  not counted as 0; the paired form (identical arms exactly 0.0 down to `alpha = 1e-12`, a constant difference
  exactly 0.5, the sign, the oracle on differences, either arm's zero denominator, one `Redraws` only); 98.3%
  against 95%; every refusal.
- **Mutation checks, by hand, each restored and re-run green:** (1) the mean of patients' ratios: **3 failed**
  (`test_the_estimate_is_the_pooled_ratio_not_the_mean_of_ratios`, `test_the_intervals_endpoints_are_the_independent_oracles_on_the_redraw_values`,
  `test_501_left_out_has_no_interval_only_the_count_and_the_estimate`); (2) nearest-rank percentile: **13 failed**,
  among them `test_percentile_by_hand` and every length of `test_percentile_agrees_with_the_standard_librarys_type_7`;
  (3) arm b given its own re-draws (a second generator, seed + 1): **3 failed**
  (`test_identical_arms_give_exactly_zero_in_every_redraw_and_a_zero_width_interval`, the paired oracle, and
  `test_either_arms_zero_denominator_leaves_a_redraw_out`); (4) a zero-denominator re-draw counted as 0: **7
  failed**, among them `test_exactly_500_left_out_still_has_an_interval` and
  `test_a_zero_denominator_redraw_is_not_counted_as_zero`; (5) patients not sorted: **1 failed**,
  `test_patients_are_sorted_before_drawing`; (6) the seed changed by one: **2 failed**,
  `test_the_generator_is_pinned` and `test_the_constants_are_what_the_docs_say`. Every mutation was caught by a
  test written for it; none needed a new test added afterwards. (A first attempt at (3) did not apply, because
  the formatter had split the line the script matched; it was rewritten and re-run, and the result above is of the
  rewritten one.)
- **`make check` exit 0, 1,158 passed** (1,094 before; 64 added); ruff, mypy strict and the hooks pass; the root
  is 14 of 16.
- **Opus review, 2026-12-08 ~10:00 AM.** Read `intervals.py` and `test_intervals.py` whole; confirmed the test file
  imports no real data; `make check` re-run (exit 0, 1,158 passed). **No fix needed.** Checked and kept as built:
  the multiplicity sums equal summing the drawn patients (integer arithmetic, so exact); identical arms give
  `x/y - x/y`, exactly 0.0; `percentile` at `j >= k - 1` returns the last value. **Two carries, not fixed:** (a) a
  patient missing from `counts` is silently (0, 0), right for a figure some patients have no rows in (ruling-out
  precision) and wrong for accuracy if a builder drops one; **step 4's `analysis.py` builds every figure's counts
  over all 53 patients, and its tests assert the key set**; (b) `percentile` does not check `p` itself (only
  `_check_alpha` does, upstream), harmless while it stays a helper.
- **The tolerance check, run once by Opus, 2026-12-08 ~10:05 AM: PASSED.** GPT-4 on 1,015, 95%: **0.834101 to
  0.906578** against the planning 0.834 to 0.907 (low +0.0001, high -0.0004; tolerance 0.003); on 1,013, 0.833718 to
  0.906361. Record: `evidence/phase-1.5/known-answers.md`. This code's figure is now the reference:
  **`tests/test_interval_tolerance.py`** (6 tests; `make check` exit 0, **1,164 passed**) holds the D2 rule and pins the four figures (1,015 and 1,013, 95%
  and 98.3%) to float rounding; it reads the real file, so it runs in CI. `test_intervals.py` still reads none.

**Step 3b, 2026-12-08 (Sonnet, from `scratch/p1.5-s3b-comparisons-prompt.md`; Opus reviewed, entry after this one).**
`instrument/comparisons.py`, `tests/test_comparisons.py`, and the one extraction in `intervals.py`. Standard library
only; `tests/test_intervals.py` and `tests/test_interval_tolerance.py` pass **unmodified** (70 tests).
- **Built:** as §9's as-built note (shapes, order, what was settled). The extraction is `paired_values` (§8's note).
  `NormalDist().inv_cdf` and `statistics.pvariance` as installed (3.13.14): z at 1 - 0.05/6 is 2.3939797998, z at 0.80
  is 0.8416212336, and `pvariance` is the population variance (a tuple or a generator both work). **The before-run
  smallest detectable difference at n = 1,013: 0.0557 (0.055681) with the power term, 0.0412 (0.041198) without**;
  5.6 and 4.1 points.
- **On the real file** (record: `evidence/phase-1.5/known-answers.md`): item 5, GPT-4's answers against themselves,
  estimate, low and high exactly 0.0, left out 0, `NOT_DISTINGUISHABLE` at 95% and 98.3%. A result better by one
  judgment (annotation 20, `sigir-20141`, exclusion, "not enough information" corrected to "not excluded"):
  estimate `885/1013 - 884/1013` = 0.000987, 98.3% interval **0.0 to 0.003976, `NOT_DISTINGUISHABLE`**, the low
  exactly 0.0 (the re-draws that miss that patient give 0.0). `compare` with all seven IDs on the 1,013: **about
  1.0 s**.
- **Choices this prompt did not make:** those in §9's as-built note, and also: the tests' `result` builder takes
  failure kinds by annotation ID; the "95% against 98.3%" teacher test uses a 53-patient synthetic set (four patients
  with the base wrong on two of four judgments: 95% low 0.0094, 98.3% low exactly 0.0, found by a scratch search on
  constructed data only); the tests build the seven real-file arms from the label columns (the consensus copy,
  GPT-4's saved answers, the same with every seventh answer `unparseable`, the constant-per-type script, a
  floor/consensus mix, and the consensus with every fifth label wrong), so no figure of theirs is asserted.
- **Tests added: 69** (`make check` **1,233 passed**, from 1,164): the wording and its edges, identical results,
  the third-wrong difference in both orders, primaries computed and absent, alphas, the secondaries (the seven
  pairs), no wording on a secondary, the GPT-4 field (on every comparison, and the constructor's refusal), jointly
  parsed (including a patient with none and nothing jointly parsed), `accuracy_counts` (every refusal and the
  explicit (0, 0)), the pairing check (different judgments, another order, fewer or more, unknown ID, empty,
  repeated), `d` and `k` (by hand, none, one-way), the smallest detectable difference (5.6, 4.1, monotone, refusals),
  the teacher rule (holds, identical, straddling, worse, 95% not 98.3%, absent), the extraction, and the real-file
  tests (item 5, better by one, all seven IDs).
- **Mutation checks, by hand, each restored and re-run green** (failures counted over `test_comparisons.py`):
  (1) the wording counting zero on an endpoint as distinguishable: **5 failed** (the edges `0.0, 0.2` and `0.0, 0.0`,
  identical results, item 5, better-by-one); (2) primaries at 95%: **3 failed**
  (`test_every_comparison_carries_the_alpha_it_was_asked_for` among them); (3) P1's sides swapped: **5 failed**;
  (4) `gpt4_anchoring` true on every comparison: **33 failed** (the constructor refuses the contradiction); (5) jointly
  parsed over each result's own `ok` set: **4 failed**, among them `test_jointly_parsed_is_not_each_results_own_ok_set`;
  (6) the smallest detectable difference with no power term by default: **4 failed**, among them
  `test_the_before_run_figure_is_5_6_points_and_4_1_without_the_power_term`; (7) `k`'s denominator as `d / N`: **2
  failed** (`test_k_follows_the_papers_variance_over_the_independent_judgments_variance`, the by-hand one); (8) the
  teacher rule at 98.3%: **3 failed** (`test_the_rule_uses_95_not_98_3` among them), and with `low >= 0`: **1 failed**
  (`test_the_rule_fails_on_two_identical_results_where_low_is_exactly_zero`); (9) `accuracy_counts` dropping an empty
  patient instead of refusing: **2 failed**. Every mutation was caught by a test written for it; none needed a
  test added afterwards.
- **`make check` exit 0, 1,233 passed** (1,164 before; 69 added); ruff, mypy strict and the hooks pass; the root is
  14 of 16.
- **Noticed, not fixed:** (a) `paired_interval` now builds each arm's vectors twice (once for the totals, once inside
  `paired_values`), 53 items each, cheap and not timed on its own; (b) the jointly parsed intervals on a
  three-patient made-up set leave out 347 of 10,000 re-draws where a patient has none (measured), under D6's 500 but not by a wide margin, which
  is why that test asserts the interval's presence follows the count rather than assuming it; (c) `check_paired`
  compares judgments, not that each `Scored`'s prediction ID matches its judgment's (`score` guarantees it; a
  hand-built `Scored` could break it); (d) step 4's `analysis.py` should reuse `accuracy_counts` as is.

**Opus review of step 3b, 2026-12-08 ~10:55 AM.** Read `comparisons.py`, the extraction and the tests against the
prompt and §9; **one fix applied, the rest accepted.** Checked independently with the installed Python: z 2.39398
and 0.84162, the before-run 0.0557 and 0.0412, and (1 - 1/53)^53 = 0.364 (the share of re-draws missing one
patient, so the better-by-one low is exactly 0.0, as reported). `k`'s integer form is `(d - estimate^2) / N` exactly.
Mutations (1) and (8, `low >= 0`) re-run by Opus: caught, as reported; the module restored byte for byte.
- **Fixed: the derived fields are now refused by construction, as `gpt4_anchoring` already was.** A hand-built
  `PrimaryResult` accepted a wording its interval did not give and a 95% comparison; a `TeacherRule` accepted a
  `holds` that contradicted its low, a 98.3% comparison and the wrong sides; a `Primary` accepted a name and sides not
  in `PRIMARY` and missing IDs not its own. Each constructor now refuses these (`PrimaryResult`: alpha is
  `ALPHA_PRIMARY` and the wording is `wording_of` the interval; `TeacherRule`: teacher minus base, 95%, an interval,
  `holds is (low > 0)`; `Primary`: `(name, a, b)` in `PRIMARY`, missing a sub-tuple of its sides in order). Why
  before the lock: step 4's writer and anything that rebuilds these from JSON can then carry no wording, level or
  outcome the code did not choose. 3 tests added, shown failing on the module before the fix. **`make check` exit 0,
  1,236 passed.**
- **Accepted as built:** the shapes; `compare_pair`; `check_paired`'s rules; the secondaries' order; the teacher
  against the base arm as the rule only. The noticed items (a)-(d) above stand as written: (a) costs nothing that
  matters; (c) is guaranteed by `score`, and nothing in the build hands a `Scored` in by hand.
- **Named, not changed (for the methods page, step 4 or 5):** the formula's variance is `k × d / N` while `k` is
  measured against `(d - estimate^2) / N`, so the measured figure is slightly conservative, by a factor of
  sqrt(d / (d - estimate^2)) (about 0.5% at d = 0.10 and a 3-point difference). This is what §9 and the prompt say;
  it is not a bug. And a pair whose per-patient difference is the same in every re-draw gives `k = 0` and a smallest
  detectable difference of 0.0: possible on constructed sets only, but the methods page should not print "0.0
  points" without saying why, should it ever occur.

**Step 4a, 2026-12-08 (Sonnet, from `scratch/p1.5-s4a-analysis-costs-probe-prompt.md`; Opus review pending).**
`instrument/analysis.py`, `instrument/costs.py`, `instrument/memorization.py`, their three test files, one change to
`tests/test_architecture.py`, and the evidence section; **no existing `instrument/` file changed** (`git status`: three
new modules, three new test files, the architecture test, the evidence file and this doc). Standard library only, no
network, no model call, no Anthropic key; no patient note read (the reader never decodes one, and `memorization.py` is
tested on made-up notes only). 4b was not started.
- **Built:** as §6, §7 and §10's as-built notes. Shapes: `ArmFigures`, `ConfusionMatrix`, `Evidence`; `Usage`, `Price`,
  `Cost`, `ClaudeCost`, `LocalTime`, `BatchTime`, `OneTimeCost`, `OneTimeCosts`; `MatchResult`, `ProbeEntry`,
  `ProbeSummary`. All frozen, each refusing at construction what makes no sense (the reason is in the docstrings: the
  results writer, and Phase 2.5's lock, then cannot meet a value the code would not have made).
- **The architecture-test gap Opus found, fixed.** `STDLIB_ONLY` now names `instrument/intervals.py`,
  `instrument/comparisons.py` and the three new modules, with a dated paragraph in the test's docstring (*Changed
  2026-12-08 (Phase 1.5 step 4a)*). **Shown failing:** a temporary `import numpy` after `from __future__ import
  annotations` in each of the five, run against `test_the_guarded_modules_import_only_the_standard_library`, failed with
  `non-standard-library imports in a standard-library-only module: ['instrument/<file>.py:<line> numpy']` for every
  one; each file was restored (`git status` shows `intervals.py` and `comparisons.py` unmodified; the three new ones
  restored by copy) and the test re-run green. `test_the_check_catches_third_party_imports` is untouched.
- **Verified on the installed Python (3.13.14), not remembered:** `[^\W_]+` on Unicode text: `_`, `-`, `,`, `'` split
  words ("don't" is `don`, `t`); accented letters do not ("caf\u00e9", "na\u00efve" are one word each); digits join
  letters ("5mg" is one word); a CJK run is one word. **Lower-casing before cutting splits "\u0130stanbul"** (its lower
  case is "i" plus a combining dot above, not a letter, so `\w` stops), cutting first and lower-casing each word does not:
  that is the order built. `random.Random(20261202).sample(sorted(ids), 10)` for `p00` to `p52`: `p10, p39, p19, p00,
  p46, p08, p32, p15, p34, p45`, and the unsorted list gives another ten. `Decimal`: `Context(prec=50).divide`,
  `scaleb(-6, ctx)` is an exact division by a million, an ambient context of 5 digits changes nothing here, and a
  comparison with a `NaN` raises `InvalidOperation` (so `is_finite` is checked first).
- **Known answers through `analyse`** (`evidence/phase-1.5/known-answers.md`, which has every figure with its count,
  denominator, estimate, 95% interval and left-out count, both confusion matrices, the floor and the runtime): **886 of
  1,015 and 884 of 1,013; inclusion 320 of 356; exclusion 566 of 659 (564 of 657 on the 1,013); ruling-out recall 28 of 33
  and precision 28 of 42; evidence precision 519 of 519 on 405 rows and recall 519 of 627, on both N**; "not enough
  information" recall 255 of 293; the floor 656 of 1,013. The accuracy interval equals step 3's reference (0.834101 to
  0.906578). **`analyse` runs in about 0.27 s on the 1,013** (five runs, 0.263 to 0.279 s; the re-draws, built once, take
  about 0.1 s): well under §18's estimate of a second an arm.
- **Choices the prompt did not make:** the figure shapes above, and `figure_counts` public beside `analyse` (so a test
  reads exactly the mapping the intervals are built from); evidence precision and recall as `Interval`s (the prompt
  said every proportion is one); `floor_predictions` returns a tuple; the cost arithmetic in a fixed 50-digit `Context`
  (the prompt said "exact", and a division by `n` is not, so what is exact is the total); `n` must be above zero and an
  arm needs at least one usage; **`BatchTime` has no total across batches** (batches may overlap, so a sum of
  turnarounds is not a duration); seconds are floats, summed by `math.fsum`; `OneTimeCost` allows zero, refuses a repeated
  label; `MatchResult` refuses a `matches` that is not `longest_run >= 10`; `summarize_probe` takes the sampled IDs and
  refuses a result set that is not exactly those (a replacement patient is an error); the unprobeable-note messages
  state counts only; `split_note` and `match_continuation` take sentence texts as sequences and refuse a bare `str`.
- **Tests added: 127** (`make check` **1,363 passed**, from 1,236): `test_analysis.py` 39 (every figure by hand on the
  made-up set; the copying arm, the half-and-half arm, the arm that never rules out, the one that rules out once, the one
  that answers nothing; the evidence cases; the key set of every figure; every refusal; the floor; GPT-4 on the real file
  at both N, run under `CI=1` to confirm none skips), `test_costs.py` 51 (by hand, the agreement test, every refusal),
  `test_memorization.py` 37 (the pinned sample, the cuts, the words, the match, the summary).
- **Mutation checks, by hand, each restored byte for byte and re-run green** (failures counted over the three new test
  files): (1) the headline over parsed answers instead of N: **3 failed**, the one that matters being
  `test_an_arm_ok_on_the_even_ids_and_cut_off_on_the_odd_ones` (GPT-4's real answers are all `ok`, where parsed-only and
  N coincide, so only a constructed arm can see this one; the other two are the refusal tests, which see the changed
  error type); (2) ruling-out precision's denominator as the consensus's: **5 failed**, among them
  `test_gpt4s_known_answers_on_1015` (28 of 42 becomes 28 of 33) and the never-rules-out arm; (3) evidence over every
  judgment: **2 failed**, `test_a_sentence_cited_twice_is_one_piece_of_evidence` and
  `test_an_arm_citing_on_a_row_whose_consensus_cites_none_is_outside_both_figures`; (4) evidence by lists: **1
  failed**, the sentence-cited-twice test; (5) a rate leaving out `wrong label`: **14 failed**; (6) a builder dropping
  patients with none: **5 failed**, among them the three key-set tests and
  `test_a_patient_with_none_of_a_figures_denominator_is_an_explicit_zero_zero`; (7) cache tokens not charged: **6
  failed**, including both agreement tests; (8) per judgment over the calls: **4 failed**,
  `test_per_judgment_is_over_the_judgments_not_the_calls` among them; (9) the match required to start at the held-back
  half's first word (D7 (b)): **3 failed**, `test_a_run_that_starts_midway_through_the_held_back_half_matches` among them;
  (10) words not lower-cased: **7 failed**; (11) the cut at `2 x running > total`: **1 failed**,
  `test_a_sentence_that_lands_exactly_on_half_is_in_the_given_half`; (12) the probe sample from the unsorted IDs: **1
  failed**, `test_the_sample_is_taken_from_the_sorted_ids_whatever_the_order_given` (the pinned-sample test cannot see it,
  because `p00` to `p52` are already sorted; the shuffled input does). Every mutation was caught by a test written for
  it; none needed one added afterwards, though the answers-nothing test was added for a case the prompt's list did not
  name (an arm with no `ok` answer, where parsed-only accuracy is "none predicted"). (A first attempt at (1) did not
  apply, because the formatter had rewrapped the line the script matched; it was rewritten and re-run, and the result
  above is of the rewritten one.)
- **`make check` exit 0, 1,363 passed** (1,236 before; 127 added); ruff, mypy strict and the hooks pass; the root is
  14 of 16.
- **Noticed, not fixed:** (a) **`dataclasses.asdict(figures)` raises `TypeError: cannot pickle 'mappingproxy' object`,
  and so does `json.dumps(figures.rates)`**, because `rates` and `confusion` are read-only mappings (as `Summary.counts`
  is). 4b's writer has to build its dicts by hand, which it must in any case (sorted keys, rounded floats, `None` as
  `null`); if Opus would rather the shapes serialize on their own, `rates` and `confusion` become tuples of pairs, a
  small change before the lock. (b) **A decomposed accent splits a word**: "na" + "e" + U+0308 + "ve" is `nae`, `ve`,
  because a combining mark is not a letter to `\w`, so a continuation in decomposed form would not match the same text in
  composed form. The rule as written (maximal runs of letters and digits) does this, and normalizing first would be a
  new rule; clinical notes are overwhelmingly ASCII, so it is named here for Opus and him, not changed. (c) `analyse`
  refuses re-draws with a patient who has no judgment (it reuses `accuracy_counts` as the prompt said), so it cannot run
  on a subset of the patients without re-draws of the subset: fine for 53 of 53, and a thing for anyone who scores a part.
  (d) A figure with zero counts (every failure kind on GPT-4) has a zero-width interval, `0.0` to `0.0`: true, and a page
  should show "0 of 1,015" and not an interval. (e) A single-file `mypy tests/test_x.py` run writes a cache in which the
  next whole-project `mypy` fails with "Module 'nightingale_coxcomb' has no attribute 'fetch'"; `mypy --no-incremental`
  is clean. The project's own `make typecheck` was green throughout; this is only a trap for a hand-run single file.
- **For 4b's writer:** the figure names are `analysis.FIGURES`; every proportion is an `Interval` (estimate, `low` and
  `high` may each be `None`, and `left_out` always present), so the writer must carry `None` as `null` and the left-out
  count beside every interval; `Cost`, `ClaudeCost` and `OneTimeCosts` are `Decimal` at 50 digits, so they must go out as
  strings, rounded for display by the writer; `rates` and `confusion` are keyed by the verdict and by the kind, and want
  sorting or a fixed order (`RATE_KINDS`, `KINDS`); `ProbeSummary`'s counts are properties, not fields, so a writer
  reads `probed`, `matched` and `not_probed` by name; `ArmFigures` carries no arm ID (the writer attaches it).

**Opus's review of step 4a, 2026-12-08 ~12:30 PM; two rule changes, his yes, ~12:37 PM.** `make check` re-run by
Opus: exit 0, 1,363 passed. All three modules read in full against the prompt: every figure's denominator, the keying
of every re-draws patient through `_pooled`, the ruling-out label held to the kind, evidence as sets, the floor's own
copy; in `costs.py` the cache rule, `BatchTime`'s single field and `OneTimeCosts`' lack of division. **Four mutations
of Opus's own, beyond the prompt's twelve:** ruling-out recall's numerator ignoring the kind, caught; the confusion
matrix with consensus and answer swapped, caught; cache writes charged at the output price, caught (the agreement
test); per 1,000 computed from the rounded per-judgment figure, **survived, and is equivalent at 50 digits** (no value
changes), so no test was added. `src/` sets no `cache_control`, so the cache fields should be zero on every official
reply and the cache rule should not come into play.
- **Changed (his yes to both; §10's dated note):** (1) **a held-back half of fewer than `MATCH_WORDS` words is
  unprobeable** (`split_note`, by `words`, across the held-back sentences); (2) **`words` normalizes to NFC first**
  (4a's noticed item (b)). The cut tests' helper now builds sentences of one-letter words (`("x " * n)[:n]`, so `n`
  characters are `ceil(n / 2)` words) and the cut tests' lengths are ten times the old ones, the same arithmetic; the
  text-order test gained a fifth sentence so its held-back half is 11 words. **5 tests added** (the helper's own; the
  9-word refusal and 10-word cut, across sentences too; the held-back words counted as the match counts them;
  a decomposed accent as one word; a decomposed continuation matching a composed half), and a short-tail case added to
  the no-text and which-case tests. **Shown failing first:** with the word-count check disabled, 3 failed (the new
  refusal test, the which-case test, the no-text test); with NFC removed, 2 failed (the two decomposed tests); each
  restored and re-run green.
- **Carried to 4b, no change now:** the shapes stay as built (`rates` and `confusion` read-only mappings; the writer
  builds its dicts by hand, as it must for sorted keys and rounding); a zero-count figure's 0-to-0 interval is shown on
  a page as "0 of N"; evidence precision and recall are descriptive and never enter a comparison; `random.sample`'s
  output is not promised across Python versions by its docs, and the pinned 53-ID test is the guard (`requires-python`
  is `>=3.13,<3.14`). Noticed items (c) and (e) need nothing.
- **His call, 2026-12-08 ~12:37 PM: 4a and 4b land as one commit, C4.**

**Step 4b, 2026-12-08 (Sonnet, from `scratch/p1.5-s4b-results-score-prompt.md`; Opus review pending).** New:
`instrument/results.py`, `score.py`, `tests/results_fixtures.py`, `tests/test_results.py`, `tests/test_score.py`, the two
goldens in `tests/golden/`, and the two committed files `benchmark/results/reference-gpt4.json` and
`web/src/data/page.json`. Changed: `Makefile` (`score`, `score-check`, the latter in `check` after `test`),
`tests/test_architecture.py`. **No existing `instrument/` file changed**, 4a's three included. Baseline confirmed
first: `make check` **1,368 passed**, exit 0, as the prompt said. No network, no model call, no key; `make fetch` not
run; no note read (the reader never decodes one, and nothing new reads the `note` column).
- **Built:** as §11's as-built note, which lists the schema's inner keys. `results.py` is standard library only and
  pure. `score.py` builds GPT-4 on the 1,013 and on all 1,015, the floor on the 1,013 (`accuracy_counts` and
  `interval`, not a whole `analyse`), `compare({"gpt-4": ...})`, one set of re-draws over the 53 patients of the kept
  judgments for both N, and the SHA-256 of all 15 `.py` files directly in `instrument/`, then calls the writer.
  `make score` wrote **17,986 bytes** (`reference-gpt4.json`) and **2,143 bytes** (`page.json`). The reference file's
  primaries are absent with their IDs named (`P1`: `open-base`, `claude-haiku-5-5`; `P2`: `open-fine-tuned`,
  `open-base`; `P3`: `claude-opus-5-5`, `claude-haiku-5-5`), no secondaries, no teacher rule, the before-run figures
  at 1,013 (5.6 and 4.1 points): the "absent, named" path proved on real data.
- **Read back from the committed reference file** (every count an integer read from the JSON, asserted by
  `test_score.py`): `as_published` **886 of 1,015**, inclusion **320 of 356**, exclusion **566 of 659**, all three
  matching NIH's 0.873, 0.899 and 0.859; the re-score **884 of 1,013**; ruling-out recall **28 of 33**, precision
  **28 of 42**; evidence precision **519 of 519 on 405 rows**, recall 519 of 627; "not enough information" recall 255
  of 293; the floor **656 of 1,013**; the accuracy interval on the 1,015 **0.834101 to 0.906578**, equal to step 3's
  reference to six places (and 0.833718 to 0.906361 on the 1,013). Full table: `evidence/phase-1.5/known-answers.md`.
- **Choices the prompt did not make:** (1) `Identities` carries the label ID, revision, SHA-256 and the instrument
  hashes, and the exclusion list's version and hash come from the `Applied`, so the two cannot disagree. (2)
  `ArmResult` bundles an arm's figures with its optional blocks. (3) `reference_bytes` and `page_bytes` are separate
  public functions beside `results_bytes`, and `as_published` is a keyword-only argument of `reference_bytes` alone
  (the prompt asked for a name "only the reference file can carry"). (4) `as_published` also carries NIH's three
  published figures and `matches_published` (an estimate rounded to three places equals the published one): "the
  comparison with NIH's paper" read as that. (5) **The writer cross-checks what it is handed and refuses a mismatch:**
  every result's N and the floor's and the comparisons' equal the kept count; each primary's `missing` equals what the
  results lack; no secondary names a result not handed in; the teacher rule exists exactly when the teacher and the
  base arm do; `as_published` is over kept plus excluded, and the page's two figures over kept plus excluded and kept.
  (6) `time.kind` and memorization's per-entry `probed` flag, so a reader never infers a type from missing keys. (7)
  An exact amount has its trailing zeros dropped (`2.40` is `"2.4"`), so two equal amounts are written alike; a
  quantized one keeps its 10 places; `-0` is `"0"`. (8) `draws_digest` is **not** written: seed, count and patient
  count say how the re-draws were made, and the digest's use is the generator's pin test, not a reader's. (9) The
  page's keys `gpt4_all_judgments` and `gpt4_after_exclusions`, not named by the prompt. (10) A string that cannot be
  encoded as UTF-8 (a lone surrogate, which `json.dumps` lets through) is refused naming its path. (11) In `score.py`:
  `Paths`, `build()`, `first_difference` (1-based; a file that only lacks the final newline differs at the line past
  the last), `check` reports every failing file rather than stopping at the first and prints the elapsed line on
  failure too, **exit 1 for every failure including a missing or mismatched input** (the prompt gave 2 only to the
  usage error), the label revision taken from the manifest URL and refused unless exactly one `/resolve/<40 hex>/`
  is in it. (12) The content tests read a fresh build, not the committed golden: only two tests compare the golden
  files' bytes, so each other test is sensitive to the writer on its own (a first draft read the files, and mutation
  8 showed only the byte tests could see it). (13) The key-set pin lists every leaf path (108) with a dict that has
  exactly a figure's, an interval's or a paired figure's keys collapsed to `= figure` or `= paired`, those three key
  sets being literals of their own; a figure that gains or loses a key does not collapse and so shows. (14) The
  made-up exclusion list in the fixtures names ID 19 first, so the sort by `annotation_id` is shown, not assumed.
- **Verified on the installed Python (3.13.14), not remembered:** `round(-1e-9, 6)` is `-0.0` and `json.dumps` writes
  it `-0.0`; `round` returns a float; a float under 1e-4 prints in exponent form (`1e-05`: valid JSON, deterministic;
  none occurs in the four real or committed files, checked by grep); `allow_nan=False` raises `ValueError` on NaN and
  both infinities; `sort_keys` with a mixed int and str key raises `TypeError`, and with only int keys writes them as
  strings, so the converter refuses a non-`str` key itself; `json.dumps` rejects a `mappingproxy`, a `set` and a
  `Decimal`; `indent=2` writes `[]` and `{}` for empty ones; `ensure_ascii=False` writes UTF-8 and lets a lone
  surrogate through, which only `.encode()` rejects; `Decimal.quantize` under the ambient 28 digits raises
  `InvalidOperation` on a 42-digit value, and under `Context(prec=50)` works; half-even gives `...25` to `...2` and
  `...35` to `...4`; `format(Decimal, "f")` never uses an exponent but writes `-0` and `0.0000000000` as stored, so
  the converter fixes the sign of zero; `normalize()` drops trailing zeros and also needs the explicit context.
- **Tests added: 121** (`make check` **1,489 passed**, from 1,368): `test_results.py` 78 (the converter's rules, one
  per test; one figure's shape on the real `interval()` code including more than 500 left out; the two goldens
  byte for byte; the key set pinned; byte-determinism, in a second interpreter under two other `PYTHONHASHSEED`s; the
  scan for a time, path, host, user or commit, and that the scan has teeth; the writer's purity by its imports; every
  refusal), `test_score.py` 41 (check, write, usage, inputs, revision, hashes, and the real-data answers read from the
  committed JSON), `test_architecture.py` 2. Pytest's runtime rose from about 18 s to about 35 s.
- **Architecture:** `instrument/results.py` and `score.py` are in `STDLIB_ONLY`; a new test holds `score.py` to
  `instrument/` and `fetch` only, reading the imported **names** too, with a teeth test over six spellings; a dated
  paragraph in the file's docstring. **Shown failing on temporary edits, each restored byte for byte (SHA-256
  checked):** `import numpy` in `results.py` and in `score.py` each failed the standard-library test, naming the file
  and line; `from nightingale_coxcomb import fetch, run`, `from nightingale_coxcomb.run import store` and
  `from nightingale_coxcomb import fetch, ledger` in `score.py` each failed the new rule.
- **Mutation checks, by hand, each restored byte for byte and re-run green.** Any edit to a file in `instrument/`
  also fails five tests that hold the committed files to the code (`test_check_passes_on_the_committed_files`,
  `..._byte_for_byte_what_the_scorer_builds`, `..._hold_exactly_that_set_of_hashes`, the write-then-check round trip,
  `test_one_changed_byte_...`): that is D3 working, and they are left out of the counts below. (1) floats not rounded:
  **7 failed** (`test_a_float_is_rounded_to_six_places`, both goldens, the figure and level tests, the local time);
  (2) `-0.0` left as is: **1**, `test_negative_zero_is_written_as_zero` (no figure in the constructed set rounds to
  `-0.0`, so only the constructed case sees it, as the prompt said); (3) `sort_keys` dropped: **4**, both goldens and
  the two ordering tests; (4) one instrument file left out of the hashes: **2**, the folder-listing test and the new-file
  test, and the committed files' hash set; (5) `check` comparing parsed JSON: **3** (the prefix and final-newline
  test, `test_check_compares_bytes_not_parsed_json`, the stale-file write test); a first attempt had no `json`
  import in `score.py` and failed on the `NameError`, so it was redone with the import; (6) `as_published` built on the
  1,013: `build` raises the writer's guard, so every test that builds fails (3 of the five above, which build for real),
  and **with the guard removed too**, `test_as_published_built_on_the_scored_judgments_is_refused` fails; (7) a
  primary absent written without its missing IDs: **5** (the bare golden, the absent-primary test, the bare-block
  tests, the reference test); (8) `gpt4_anchoring` false for GPT-4: **3**, the anchoring test and both goldens;
  (9) an interval written when more than 500 re-draws were left out (the ends as nulls inside an object): **6**, the
  more-than-500 test, the none-predicted test, the half-interval test and both goldens; (10) a `Decimal` written as a
  float: **6**, the cost, the forty-two-digit, the half-even, the Decimal and the one-time tests, and the golden.
  **None passed the tests;** one change to the tests came out of them (12 above).
- **`make check` exit 0, 1,489 passed**; ruff, mypy strict and the hooks pass; the root is **15 of 16** (`web/` now
  exists, holding only `src/data/page.json`). **`make score-check`**: five runs, **0.87 to 0.94 s** in process and
  **1.18 to 1.31 s** wall (`uv run` and the imports included); CI's runtime is read from C4's run.
- **Hooks:** `pre-commit run --all-files` sees only files git tracks, and the two JSON files and the goldens are new,
  so it was run as `pre-commit run --files` over every file this step added or changed: all passed, and a SHA-256
  of each file before and after shows **no fixer rewrote one** (`indent=2` with `sort_keys` writes no trailing
  whitespace, one final newline).
- **Noticed, not fixed:** (a) **the existing instrument rule has a gap:** `from nightingale_coxcomb import run` inside
  `instrument/` is reported by `imports()` as `nightingale_coxcomb`, so `test_the_instrument_never_imports_run_code`
  does not see it (`import nightingale_coxcomb.run.store` and the relative forms it does). The new `score.py` rule
  reads the names; the older one is outside this step and is left for Opus. (b) The reference file's `excluded[].source`
  carries the project's own text "decided 2026-12-02": a decision date from the exclusion list, not a time the run took,
  so the no-date scan of the committed files cuts those two strings out first (the constructed files have none).
  (c) `before_run.k` is the integer `3` (the constant `K_ASSUMED` is an int) while its neighbours are floats; harmless to
  a reader. (d) Floats under 1e-4 would print as `1e-05`; none does now. (e) No `.gitattributes` pins `eol=lf`: a CRLF
  checkout would fail the byte comparison; WSL and CI are Linux, so it is only named for Phase 6. (f) The two files carry
  the hash of all 15 `instrument/` files including `__init__.py`; `score.py` is outside `instrument/` and is not hashed
  (the prompt's choice), so an edit to it changes no byte. (g) A figure with a zero count has the interval 0 to 0 (4a's
  (d)); the page should show "0 of N". (h) **For step 5:** Prettier in `web/` must ignore `src/data/page.json`, or its
  formatting would break the byte comparison; the page's numbers are the file's six-place values, so the page rounds
  them for display (0.872906 is 87.3%) and never recomputes; it should show a figure whose `interval` is `null` as its
  count alone; `labels.revision` and `instrument` are there for a "built from" line, and the commit comes from git at
  build time (D3); the page file exists before `web/` has a `package.json`.

**Opus's review of step 4b, 2026-12-08 ~1:30 PM; two fixes, his yes, ~1:38 PM.** Read `results.py`, `score.py`, both
committed files, the Makefile and architecture diffs, and the tests; re-ran `make check` (1,489 passed, `score-check`
0.94 s) before changing anything. Checked against the repo: NIH's three published figures (0.873, 0.899, 0.859) are
`07` §1's, line 58, so `matches_published`'s constants are written down and not invented; neither committed file is
git-ignored; `analysis.py` and `intervals.py` both refuse a judgment whose patient is not among the re-draws, so
building `as_published` over the kept patients' re-draws cannot silently drop a patient. **Sound as built:** one
serializer that fails closed; `as_published` reachable only through `reference_bytes`; the key set pinned against a
written-out list, not against the golden; GPT-4's known answers read back from the real file; the `score.py` import
rule sees every spelling. **One overstatement, in Sonnet's chat report only** ("refuses comparisons built from
different results"): the writer checked which results were present, not their counts. This doc's item (5) above was
exact. **The two fixes, his yes:**

- **(1) The writer checks the counts, not only the IDs** (§11's dated note). `_check_fits` now refuses a comparison
  whose pooled counts are not its two results' accuracy counts, naming the comparison, the result and both pairs of
  numbers, and re-draws over other patients than the kept judgments', naming the counts and up to ten IDs each way. 2
  tests (`test_comparisons_whose_counts_are_not_the_results_figures_are_refused`, which covers a primary and a
  secondary; `test_redraws_over_other_patients_than_the_scored_judgments_are_refused`, a patient too many and one too
  few), **each shown failing with its check disabled** (`DID NOT RAISE`), the file restored and its SHA-256 matched.
  No output changed: both goldens are byte-identical. `results.py`'s hash did change, so `make score` was re-run and
  **only the `instrument/results.py` line of each committed file changed**; the record's digests are updated by a
  dated note in `evidence/phase-1.5/known-answers.md`.
- **(2) The instrument's import rule sees `from nightingale_coxcomb import run`** (4b's noticed item). New
  `test_the_instrument_imports_only_the_instrument_and_fetch`, narrower than the old rule: nothing of the package but
  `instrument/` and `fetch` (which three instrument files import for `read_verified`). Its helper adds the alias
  spelling to `imports()`, which resolves relative imports from the module's own package. A teeth test covers six
  spellings, absolute and relative. Shown on a temporary `from nightingale_coxcomb import run` appended to
  `instrument/scorer.py`: **the new rule failed and the old one passed**, which is the gap; restored, SHA-256 matched.
  The old test is kept (it costs nothing and its name says the rule plainly).

`make check` **1,493 passed** (4 added), `score-check` 1.04 s. **For C4:** the commit holds 4a and 4b, and must `git
add` the untracked `web/`, `benchmark/results/`, `tests/golden/`, `tests/results_fixtures.py` and every new module and
test. The repo root is 15 of 16; a `.gitattributes` pinning LF (4b's noticed CRLF item) would take the last place, and
his git has no `core.autocrlf` and CI is Linux, so it waits for Phase 6. The suite rose from about 18 s to about 39 s;
the slowest new tests are the determinism ones (about 3 s), accepted.

**Step 5, 2026-12-08 (Sonnet, from `scratch/p1.5-s5-web-prompt.md`; Opus review pending; lands with step 6 as C5, his
commit).** New: `web/` (`package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `index.html`,
`vercel.json`, `.prettierrc`, `.prettierignore`, `scripts/check-dist.mjs`, and in `src/`: `main.tsx`, `App.tsx`,
`copy.json`, `copy.ts`, `data.ts`, `format.ts`, `build.ts`, `globals.d.ts` and eight test files),
`src/nightingale_coxcomb/wording.py`, `tests/test_wording.py`. Changed: `Makefile`, `.github/workflows/ci.yml`,
`tests/test_architecture.py` (`wording.py` in `STDLIB_ONLY`, with its dated paragraph), this doc. Baseline confirmed
first: `make check` **1,493 passed**, as the prompt said. **No `instrument/` file, no `score.py`, no `page.json` was
changed** (`page.json`'s SHA-256 is `23d25bc0a3f0ee838ef49dd75b5f93626150070ac8d65dc44bca60a530d4182c` before, after
`prettier --check`, after every teeth run and at the end). No model call, no key, no Vercel command; the network was
the npm registry (`npm install`, `npm view`), GitHub's read API (`actions/setup-node`'s `action.yml` and tags) and
Context7's documentation.
- **Versions installed (exactly §2's table, no `^`):** `vite` 8.3.8, `react` and `react-dom` 19.3.1, `typescript` 7.0.2,
  `@vitejs/plugin-react` 6.3.0, `vitest` 4.1.12, `jsdom` 29.1.1, `@testing-library/react` 16.3.3, `@testing-library/dom`
  10.4.2, `prettier` 3.10.1, `axe-core` 4.14.1, `@types/react` and `@types/react-dom` 19.3.0, `@types/node` 22.20.5.
  **The 14-day re-check, today, from each package's own `time` record:** all 14 direct dependencies were published on or
  before 2026-11-24 (newest: `axe-core` 4.14.1 on 2026-11-16, `prettier` 3.10.1 on 11-12, `vite` 8.3.8 on 11-11,
  `@vitejs/plugin-react` 6.3.0 on 11-09), so none was swapped. (The rule is for direct dependencies; the lock's other 145 of
  its 159 packages are whatever npm resolved.) Plain `npm install`: **no peer-dependency warning and no
  `EBADENGINE`**; `npm audit` **0 vulnerabilities**. **The lock file was not a fixed point on its first write:** a second
  `npm install` changed it (I did not keep the first lock to diff it; the settled one has 52 optional packages), and from then on `npm install` and `npm ci` leave it
  byte-identical (checked over two more install/`ci` cycles). `npm ci` from the settled lock succeeds. `npm ls` calls
  `@emnapi/wasi-threads` and `tslib` "extraneous": they are the optional WebAssembly fallback of Rolldown's native
  binding, recorded in the lock as optional, and `npm ci` installs them (112 packages, against `npm install`'s 110).
  The lock is 84,626 bytes.
- **Built:** as §12.2-§12.6 and the as-built note at the end of §12 say. `make web-check` (`npm --prefix web run
  check`) is last in `check`; `make wording-check` follows `score-check`; `make install` checks for `npm` (clear
  message, as for `uv`) and runs `npm --prefix web ci`; CI has `actions/setup-node@v7` (`node-version: "22.20.0"`,
  `cache: npm`, `cache-dependency-path: web/package-lock.json`) and `npm --prefix web ci` between the label fetch and
  `make check`. `tests/test_ci_inputs.py` (which reads the workflow for `--only`) still passes.
- **Every label drafted, for his approval at step 6** (each is an `own`-voice entry of `copy.json`, so the word check
  reads it): `citation-label` **"Citation"**; `source-code-label` **"Source code"**; `built-from-label` **"Built from
  commit"**; `built-from-dirty` **"This build includes changes that were not committed."**; and the word **"to"** that
  joins the interval's two ends ("83.4% to 90.7%"; `src/format.ts`). Not words of anyone's: the `h1` is the project's
  name; the source-code link's text is the repository's address; the commit link's text is the first seven characters
  of the SHA. The citation is `docs/DATA-LICENSES.md`'s TrialGPT entry, quoted (a test compares it with that file),
  **with the two markdown asterisks around the journal's name dropped**: the page renders text, not markdown.
- **Every placeholder's hint** (what goes there, never a draft): `what-this-is` "what this is, in one or two
  sentences: a build in progress of an independent project; if the word is used, "clinical trial" in full at its first
  mention"; `figure` "the figure, around its four slots `{correct}`, `{n}`, `{percent}` and `{interval}`: whose answers
  these are (GPT-4, as NIH published them), what they agreed with, and on what kind of patient descriptions (written
  case descriptions of adult patients, as 06 section 5 requires); a plain gloss of the interval at its first use; no
  comparison with a doctor beyond 06 section 5"; `caveat` "the caveat of 07 section 2.1, beside the figure: that the
  physicians labeled with GPT-4's answers in front of them, and what that means for reading the figure"; `notice` "the
  notice, as far as it applies to this page: information to discuss with the care team, not advice or a decision; not
  tested on children's medical records; no word from the never list of 06 section 4.1"; `independence` "the independence
  line: not affiliated with or endorsed by NIH, NCI or ClinicalTrials.gov; the page shows no logos".
- **The inflections chosen** (the `wording.py` docstring lists them; each is a test): `eligible` also ineligible,
  eligibility, ineligibility; `qualifies` also qualify, qualified, qualifying (**not** "qualification" or
  "unqualified"); `can join` and `can enroll`: can, cannot, can't (straight or curly apostrophe), could, couldn't, able
  to, unable to, then at most one word, then join or enroll or enrol, also "be enrolled" and "be joined"; `disqualified`
  also disqualify and its forms; `ruled out`: rule, rules, ruled, ruling, then out, **space or hyphen** ("ruling-out
  recall" is caught); `excluded` also exclude, excludes, excluding (**not** "exclusion": `06` §4.2 and §4.3 make it the
  trial's term of art); `match` also matches, matched, matching (wider than §4.1's phrase, because §12.3 names
  "matches"); `finds trials for you`: find, finds, finding, found, up to two words, trial(s) or studies, for you or your;
  `cure` also cures, cured, curing, curable, curative; `breakthrough` also "break-through" and "break through";
  `promising` also promise, promises, promised; `hope` also hopes, hoped, hoping, hopeful, hopefully, hopefulness,
  **hopeless**, hopelessly, hopelessness; `fight` also fights, fighting, fighter(s), fought; `battle` also battles,
  battled, battling; `warrior` also warriors; `beat` also beats, beaten, beating; `AI doctor` also "AI doctors",
  "AI-doctor", "A.I. doctor"; `as accurate as a doctor`: accurate, good, reliable, precise or right, then a, an, the,
  your, any or nothing, then doctor, physician, clinician, human or expert, either number; `validated` also validate,
  validates, validating, **validation**; `arm` also arms. **Not caught, on purpose** (word boundaries): heartbeat,
  armchair, alarm, firearm, firefighter, matchless, mismatch, rematch, secure, accurate, invalid, validity. **The
  first-mention rule's edges:** "clinical" must come directly before (a space, several, a newline or a hyphen);
  `trial-level`, `pre-trial` and `trial's` are mentions (a hyphen is a word boundary), so they are checked, and
  `clinical trial-level` passes; `TrialGPT` and `ClinicalTrials.gov` are not mentions (no boundary before "Trial"), and
  neither uses up the first mention; `quoted` text is skipped whatever it holds and neither fails nor uses up the first
  mention; an entry that allows `trial` exempts its own first mention; "clinical" at the end of one entry does not
  carry into the next.
- **Choices the prompt did not make:** (1) The labels are `own`-voice entries in `copy.json`, so the word check holds
  them to the never list as well. (2) The page's citation block is a `dl` (`dt` the label, `dd` the text or link), the
  only structure beyond the `h1` and five paragraphs; no `h2`, so the heading test has one level to check. (3) The
  reader reads `published_accuracy` (the 0.873 test needs it) and **not** `labels`, `instrument` or
  `gpt4_after_exclusions`, which the page does not show; **the label file's revision is not on the built-from line**,
  because neither §12.1 nor §12.5 asks for it. (4) The reader also refuses a value that is not its count over its total
  (to within half a millionth) and an interval whose low is above its high. (5) `index.html` has no stylesheet because
  the page has none; the policy's `style-src 'self'` has nothing to allow. (6) Links open in the same tab (no
  `target`). (7) `vite.config.ts` throws outside a git checkout **in every mode, Vitest's included**, so a tree
  without git cannot test either. (8) The file-reading tests (`headers`, `build`, `index`, `prettierignore`) run in
  Vitest's `node` environment (a per-file docblock): jsdom's `import.meta.url` is not a `file:` URL (the error was
  "The URL must be of scheme file"). (9) `check-dist.mjs` checks every tag that makes the browser request something
  (`script`, `link`, `img`, `source`, `video`, `audio`, `track`, `iframe`, `frame`, `embed`, `object`, `input`) for a
  host, a protocol-relative URL or a `data:` URI; `a href` is free. It does **not** read the built JavaScript for URLs
  (the repository links are in it). (10) `wording.py`'s `read_copy` takes the file's text, not a path (the command
  reads the file); an `allow` that names no known term is refused; every `allow` of every entry is printed on every
  run, with "(nothing in the entry needed it)" when it matched nothing. (11) `make wording-check` fails with make's own
  exit 2 when the command exits 1; the command's codes are 0, 1, 2 as the prompt says. (12) A test file for
  `.prettierignore` (teeth 9, below). (13) No `installCommand` in `vercel.json`, because the prompt names the three
  keys; see "for step 7".
- **Verified against the installed tools, not memory.** Vite's `define`: Context7 says a value is a JSON-serializable
  string, and a test shows Vitest applies it (the constants are a 40-character SHA and a boolean in a test run).
  `preview.headers`: **`vite preview` run and `curl -I`'d: the HTML and the script asset each carry all four headers,
  word for word**; the server was then stopped (port 4173 checked closed). Vercel's `headers` shape
  (`source`, a `headers` list of `key` and `value`) and `framework`, `buildCommand`, `outputDirectory`: Context7,
  `/websites/vercel`. `actions/setup-node`: `action.yml` at tag `v7` (GitHub's API) lists `node-version`, `cache` and
  `cache-dependency-path`; the `v7` tag exists and the newest release is v7.2.0 (2026-12-02). Vitest's jsdom: as above.
  `axe-core`: ran with `rules: {"color-contrast": {enabled: false}}`, no violation on the page, clean or from an unclean
  tree. Prettier: `getFileInfo(path, {ignorePath})` reports `src/data/page.json` ignored. npm's `--prefix`: `npm
  --prefix web ci` and `... run check` run from the repo root. **`toFixed(1)` on this runtime** (Node 22.20.0): 83.45
  gives "83.5" and 83.55 gives "83.5" (so the half-up case that a float gets wrong is 0.8355, not 0.8345).
- **Tests added:** Python **+221** (`test_wording.py`; `test_architecture.py` gained only the list entry): `make check`
  **1,714 passed** (from 1,493). Vitest **131 in 8 files**: `App` 13, `build` 11, `copy` 35, `data` 32, `format` 30,
  `headers` 4, `index` 3, `prettierignore` 3.
- **The two failures by design, and the fill run.** `make check` as it stands exits 2: every Python-side check passes
  (ruff, mypy, 1,714 pytest, `score-check`, `wording-check`, `keys`, `root-check` at **15 of 16**, `ledger-check`,
  `runs-check`, `manifest-check`), then `web-check`: Prettier and `tsc` pass, Vitest runs 131 and **130 pass; the one
  failure is `his words are written`**, naming `what-this-is`, `figure`, `caveat`, `notice` and `independence`. **`npm
  run check` joins its steps with `&&`, so it stops there: `vite build` and `check-dist.mjs` do not run inside `make
  check` until his words are written.** Run directly, the build succeeds (**71,995 bytes of JavaScript gzipped, 70.3
  KB**) and `check-dist.mjs` fails on exactly one rule, the `[his:` one. **Fill run (once, temporary):** `copy.json`
  copied to the scratchpad (SHA-256 `0354bdfb...006d`), each of the five placeholders replaced by "Placeholder text for
  <key>." (the figure's keeping its four slots), formatted by Prettier: **`make check` exit 0**, 1,714 pytest, Vitest 8
  files and 131 tests, Vite's build, `check-dist: 2 files in dist/`, **71,558 bytes gzipped (69.9 KB; budget 100 KB)**,
  `check-dist: ok`; the real file was restored and its SHA-256 equals the first (`0354bdfb...006d`). The fake text is
  nowhere.
- **Teeth** (each broken, run, restored with the file's SHA-256 or bytes compared, re-run green; on the fill, so
  nothing else was red): **(1)** robots meta removed from `index.html`: `index.test.ts` ("asks search engines not to
  index") and `check-dist` ("no robots meta tag that says noindex"). **(2)** `style={{ color: "red" }}` on a `p` in
  `App.tsx`: the Vitest test "sets no style" only; **`check-dist` does not see it** (React sets it at runtime, and the
  built HTML has no `style` attribute), so Vitest is the one guard. **(3)** a script from `example.com` in
  `index.html`: `index.test.ts` (two scripts) and `check-dist` ("asks for another host"). **(4)** "eligible" in
  `citation-label`: `wording-check` (`skeleton/citation-label: never word "eligible"`), and in pytest the real-file test,
  the default-path test and the run-as-command test; Vitest does not, by design. **(5)** "a trial" in `what-this-is`
  before any "clinical trial": the same three, `skeleton/what-this-is: "trial" at its first mention`. **(6)**
  `{interval}` dropped from the figure's text only: `copy.ts` refuses the file on import (two Vitest files fail to
  load, naming the key) and `wording.py`'s reader refuses it too; dropped from the text and `slots` both: the
  four-slots test, "shows the count, the percent and the interval together" and "takes every number from the page's
  data". **(7)** two paragraphs swapped in `App.tsx`: "renders the entries in the file's order". **(8)** one header
  changed in `vercel.json` only: "are the same set in vercel.json and in the preview server". **(9)** `src/data/` removed
  from `.prettierignore`: **it passed every check**: today's `page.json` is already in Prettier's own layout, so
  `prettier --check` was clean, `prettier --write` left it byte-identical and `score-check` matched. **A test was added
  that catches it** (`prettierignore.test.ts`: Prettier's own `getFileInfo` says `page.json`, the lock file, `dist/` and
  `node_modules/` are ignored and the page's source is not) and the break was re-run: it fails. **(10)** `formatPercent`
  by `toFixed` on the float: **the 0.8345 test did not fail on this runtime** (83.45 happens to round up); the **0.8355
  row failed** ("83.5%" for "83.6%"), plus four that ride on `toFixed` not refusing bad input. The integer method is
  kept, and 0.8355 is in the table beside 0.8345. **Beyond the ten:** `check-dist` broken eight more ways in a built
  `dist/` (a stylesheet, a protocol-relative image, a `data:` image, a font preload from another host, an inline
  script, a `<style>` element, a `style` attribute, a robots tag saying `index`) and a ninth by 110 KB of random bytes
  added to the script (182,107 bytes gzipped against the 102,400 budget): each failed with its own message, and the
  restored build passed. **`wording.py`, ten mutations** (a form dropped; a word boundary dropped; quoted text no longer skipped;
  every mention checked; "clinical" no longer required; an allowance ignored; the text put in a message; "hopeless"
  dropped; the hyphen after "clinical" dropped; the hyphen in "ruling-out" dropped): each failed one or more named
  tests. A first run gave two wrong answers because two same-size edits in the same second reused a stale `.pyc`; the
  runs above were repeated with bytecode off.
- **Hooks:** `pre-commit run --files` over the **30** files this step added or changed (untracked files are not seen by
  `--all-files`; the two uncommitted doc files of Opus's were left out): every hook passed (key check, ruff format and
  check, large files, merge conflicts, YAML, private key, end-of-file, trailing whitespace; TOML had no file), and the
  SHA-256 of all 30 before and after are **identical: no fixer rewrote a file**. `package-lock.json` is 84,626 bytes,
  far under the 1,024 KB cap. **`make keys` scans tracked files and the history only, so it did not see the untracked
  lock file; the key scanner (`keycheck.scan_text`) was run over all 30 files, the lock file and its 159 integrity
  hashes included: 0 findings.** `make root-check`: **15 of 16**, unchanged (everything is under `web/`).
- **Noticed, not fixed:** (a) **Two readers of one file** (`copy.ts` and `wording.read_copy`) refuse the same things by
  the same words; the parity is kept by two mirrored tables of refusals, not by one shared fixture, so Phase 6 can
  drift one without the other failing. (b) The page's copy and its slot names (`correct`, `n`, `percent`, `interval`)
  are fixed in `App.tsx`; a fifth slot (the interval's level, 95%, which `page.json` has and the reader does not read)
  is a code change, not a copy change. (c) `check-dist` reads the built HTML and CSS, not the JavaScript: a runtime
  `style` or an `element.src =` from code would pass it (teeth 2 shows the Vitest test catching the first). (d) The
  page shows "This build includes changes..." for any build from a tree with uncommitted files, so a build on his
  laptop before C5 says so; the deploy is refused from a dirty tree anyway (§12.7). (e) No browser run: the CSP is
  checked by `curl` on `vite preview` and by the policy's own tests, not by a browser's violation events as Horizon
  Compact did; the 200% zoom, light and dark and phone-width review is step 6's. (f) `.prettierrc` and four `src/`
  files are not in §12.2's list (the as-built note at the end of §12 names them).
- **For step 6 (his words):** the five placeholders are `what-this-is`, `figure`, `caveat`, `notice`, `independence`.
  **His text is JSON:** a double quote inside a sentence is written `\"`, and `npm --prefix web run format` lays the
  file out as Prettier wants (the check fails on a file it would change). **The figure sentence must keep all four
  slots** (`{correct}`, `{n}`, `{percent}`, `{interval}`), each once or more, and declare nothing else; the page fills
  them as "886", "1,015", "87.3%" and "83.4% to 90.7%". "Trial" at its first mention must be "clinical trial"; "match",
  "hope", "beat", "arm", "excluded", "validated" and the rest of §12.4 are caught in every form listed above, and a
  word the context makes harmless needs an `allow` entry with a reason. The word check also reads the five labels
  above; his approval of them (and of "to") is a step-6 item.
- **For step 7 (the deploy):** (a) `vercel.json` states `framework`, `buildCommand` and `outputDirectory` but **no
  `installCommand`**, so `vercel build` will run Vercel's default install in `web/`; with a lock file that is `npm
  install` (not `ci`), which can rewrite the lock if it disagrees with `package.json`. Worth reading in
  `make deploy-check`'s output, or adding `"installCommand": "npm ci"`. (b) `vercel build` must carry `vercel.json`'s
  headers into `.vercel/output/config.json` (§18's open item): not tested here, since no Vercel command was run. (c)
  The build refuses outside a git checkout, so `vercel build` must run from the clone, not from an exported folder.

**Step 5, Opus's review, 2026-12-08 ~3:15 PM.** `make check` re-run as Sonnet left it: the same result (1,714 pytest;
Vitest 130 of 131, the one failure `his words are written`); `page.json` and `copy.json` unchanged. The number
formatting, the teeth, the readers, `check-dist.mjs`, the headers and the CI steps hold up. **Three changes, his yes:**
- **The word check missed verdict and comparison phrasings** (each run through it first and shown passing): "may
  join", "might enroll" (the modals stopped at can and could), "incurable" (no word boundary before "curable"), "more
  accurate than doctors", "better than a doctor". Added: may, might, will, won't, would, wouldn't, should, shouldn't to
  the modals; incurable, curably, incurably to `cure`; "more/less accurate (reliable, precise) than", "better/worse
  than" and "outperform(s, ed, ing)" to the doctor comparison. Five harmless phrasings added to the not-caught list
  ("It will help.", "Better than the floor.", "More accurate than chance.", "Procure.", "Securely."). *Named limit:* a
  word list is a floor; "a good fit for this clinical trial" and "the right trial for your child" pass it, and
  Claude's line-by-line read of his words (step 6) is the guard for those.
- **The first-mention rule ran over the whole file as one page**: the command concatenated every page, so a second
  page's first bare "trial" would have passed (no page has one yet; Phase 6 would). `read_copy_pages` added; the
  command checks each page on its own; `check` is documented as one page's entries. Two tests (the command on a
  two-page file fails naming `b/one`; the reader keeps pages apart).
- **The slot `{level}`** (his call, on Opus's recommendation): `page.json` holds the interval's level (0.95), and a
  gloss that says "95%" would otherwise type a number into a sentence. `data.ts` reads `interval.level` and refuses it
  missing, not a number, 0, 1 or above 1 (5 tests); `formatLevel` writes 0.95 as "95%" and 0.983 as "98.3%" (6
  tests); `App.tsx` fills it; the figure entry declares it. It is the one optional slot: the copy test requires the
  four and allows only `level` beside them. Shown biting: with the `level` value removed from `App.tsx`, all 13 page
  tests fail (12 on "no value for the slot {level}", the thirteenth on the same error before its own).
- **After:** `make check` 1,741 pytest (+27); Vitest 142 in 8 files (+11), 141 pass, the one failure by design.
  `page.json` SHA-256 still `23d25bc0...`.

**Step 6, 2026-12-08 ~3:05 PM (his words; drafted by Opus at his request, approved by him as drafted).** He asked
Opus to draft the five sentences for his approval (an exception to the "his words" rule, his, on this pass; the text
carries Claude's watermark, told him). The five entries of `web/src/copy.json` now hold them; no `[his:` is left. The
figure uses all five slots and renders "...on 886 of the 1,015 judgments: 87.3%, the figure NIH published. The range
83.4% to 90.7% is a 95% confidence interval: on many more judgments like these, GPT-4's figure would likely fall inside
it." Two wording choices, his yes: the interval's gloss speaks of "many more judgments like these" rather than "the
true figure"; `06` §5's second sentence (each physician's own labels against the consensus, 88.7-90.0%) is left off,
because §12.1 does not place it and its numbers are not in `page.json`. **The four labels and the word "to" approved
as drafted** (his, on Opus's recommendation). The word check passes on every entry. **`make check` exit 0:** 1,741
pytest, Vitest 142 of 142, the build, `check-dist: ok`, **72,218 bytes of JavaScript gzipped (70.5 KB)**. `page.json`
SHA-256 unchanged. `pre-commit run --files` over all 33 changed and new files: every hook passed. **The browser
review, his, ~3:45 PM** (`npm run preview`, Chrome): desktop width and iPhone 16 width (393 px) render every entry in
order with no sideways scroll; 200% zoom good. In an Incognito window the Network panel shows two requests, the page
and its one script, both same-origin; the one console error is DevTools' own request for
`/.well-known/appspecific/...`, blocked by the policy's `default-src 'none'` (the built files never name it; checked
by search). In his normal window two more errors were his extensions, gone in Incognito. `/favicon.ico` is a 404 by
design (no favicon, §12.2). The dark-mode check is moot: the page declares no `color-scheme`, so the browser shows it
black on white in either mode (a `color-scheme` meta is a Phase 6 design choice, not made here). The browser's own
accessibility audit was not run (axe in Vitest covers it, contrast aside). **Next: his C5.**

**C5's CI failure and its fix, 2026-12-08 ~4:05 PM (Opus).** C5 is `5a74af1`, pushed; **its CI run 48169363711 failed
at `npm --prefix web ci`**: "`npm ci` can only install packages when your package.json and package-lock.json are in
sync... Missing: `@emnapi/core@2.0.0-beta.2`, `@emnapi/runtime@2.0.0-beta.2` from lock file". **Cause:** his laptop's
npm is **11.6.2**; CI's is **10.9.3**, the npm that ships with Node 22.20.0 (the run's "Environment details"). npm 11
wrote a lock without the two packages that Rolldown's optional WebAssembly fallback (`@rolldown/binding-wasm32-wasi`)
names, since that fallback is never installed on x64; npm 10's `npm ci` requires them. Local `npm ci` passed because it
was npm 11. Step 5's "the lock was not a fixed point on its first write" (above) was likely the same difference
showing. Step 5's prompt never named npm's version, only Node's: a gap in Opus's prompt. **Fix:** the lock rewritten by
`npx npm@10.9.3 install` from `web/`: it adds exactly those two entries and drops npm 11's `"peer": true` flags; **no
package's version changed**. Proved: the old lock under `npm@10.9.3 ci` in a scratch folder fails with CI's two
`Missing:` lines; the new lock under `npm@10.9.3 ci` and `npm@11.6.2 ci` both install 112 packages and leave the lock
byte-identical. **A guard:** `web/src/lockfile.test.ts` checks what npm 10 checks, that every dependency of every
package in the lock resolves to a lock entry where Node would look; shown failing on the old lock (naming both
packages) and passing on the new. **Rule from here:** the lock is written with `npx npm@10.9.3 install` from `web/`,
never his global npm 11; the test catches a slip locally. Vitest 144 in 9 files.

**Step 7, part 1, 2026-12-08 ~4:25 PM (Opus): `make deploy-check` built.** The fix commit `b960498` is CI-green (run
48171651827). New: `src/nightingale_coxcomb/deploy.py` (standard library only, in `STDLIB_ONLY` with a dated note)
and `tests/test_deploy.py` (17 tests); `make deploy-check` (not in `check`: it needs the network and a linked folder).
It refuses, in order: a tree that is not clean; `HEAD` not equal to the local `origin/main`; no
`web/.vercel/project.json` (it prints the link and pull commands); a failed `npx --yes vercel@68.6.0 build --prod`;
a tree made dirty by the build; and in `web/.vercel/output`, no robots `noindex` meta in `static/index.html`, any
`vercel.json` header missing from or different in `config.json`'s routes (names compared without case: §18's open
item, checked rather than assumed), a `[his:` in any built file, or a built script without `HEAD`'s full SHA. Then it
prints `npx vercel@68.6.0 deploy --prebuilt --prod` and stops. **`vercel.json` gains `"installCommand": "npm ci"`**
(step 5's step-7 note (a); Vercel's docs through Context7 say the property overrides the project's install): without
it `vercel build` runs `npm install` with his npm 11, which would rewrite the lock mid-build and the page would say
"not committed" (the after-build clean check would refuse it). `make check` 1,758 pytest, Vitest 144.

**Step 7, part 2, and step 8, 2026-12-08 ~4:15-4:50 PM.** Deploy-check commit `5980a24`, pushed. **His link and pull**
from `web/`; the link wrote `web/.env.local` (an OIDC token) and its own `web/.gitignore`; the root `.gitignore`
already ignores both secrets files, so Vercel's `.gitignore` was moved out and the tree left clean. **`make
deploy-check` exit 0** (run by Opus; it uploads nothing): `config.json` carries all four headers, closing §18's open
item. **His deploy command**, then the live check (Opus): every item passed; the live script is byte-identical to the
checked build. Record: `evidence/phase-1.5/deploy.md`. **Found after:** `make check` failed at Prettier, which read
Vercel's new `web/.vercel/` folder; `.vercel/` added to `web/.prettierignore`, and `prettierignore.test.ts` gains a
test, shown failing without the line. **Step 8:** `docs/score-checking-explained.md` with a four-question check (his
answers pending); version **`0.1.5`** (`pyproject.toml`, `__init__.py`, `uv.lock` by `uv lock --offline`);
`docs/ROADMAP.md`; `docs/KNOWN-GAPS.md`; the DoD audit (§13a). **Phase 1.5 closed**, item 7's CI read pending on his
closing commit.

## 15. Decisions for him

Recommendations are Claude's; each decision is his. **All seven DECIDED 2026-12-08 (his): (a), as recommended.**

- **D1. The parquet library.**
  - (a) **Recommended: `pyarrow` 26.0.1.** It is the reference implementation (the file was written by Arrow's own C++
    writer, 14.0.2), it has no runtime dependency, and its column projection is what makes "never decodes a note"
    true. Its size, 52.5 MiB, costs a few seconds of CI install from uv's cache and nothing at runtime; its missing
    types are one override and one module. It is the library Hugging Face's own tooling reads these files with.
  - (b) `duckdb` 2.0.1: half the size, also projects columns, but reads the file through SQL, a second language in
    the instrument, and a reader the file's writer was not tested against.
  - (c) `polars` or `fastparquet`: no smaller in practice (polars' runtime is 49.7 MiB), and fastparquet brings pandas
    and numpy.
- **D2. The interval's tolerance.**
  - (a) **Recommended: each endpoint within 0.003 of 0.834 and 0.907, on the 1,015 judgments**, the 1,013 figure
    recorded beside it (§8 gives the reasoning). Tight enough to catch a difference of method, loose enough that two
    honest implementations pass.
  - (b) 0.005: passes more easily, and could hide a ratio-versus-mean difference.
  - (c) 0.001: a real chance of failing on Monte Carlo noise alone, which would then be investigated for nothing.
- **D3. What ties the public number to the code** (an amendment to scope Delivers 7, which says the JSON holds "the
  commit that scored it").
  - (a) **Recommended: the committed JSON holds the SHA-256 of every instrument file the figures come from, and of
    the label file and the exclusion list; the page shows the commit it was built from.** A committed file cannot hold
    its own commit (committing it changes the commit), and CI's byte comparison would fail on every later commit.
    The hashes tie the number to the exact code, and a stale file fails CI.
  - (b) The JSON holds the commit, and CI ignores that one field when comparing. The comparison is no longer byte for
    byte, and Phase 6 builds on it.
- **D4. How the deploy is built.**
  - (a) **Recommended: built on the laptop with `vercel build --prod` from a clean tree whose `HEAD` is pushed, then
    `vercel deploy --prebuilt --prod`.** What is uploaded is exactly what `make deploy-check` inspected; the commit
    comes from git; no source is built on Vercel's side.
  - (b) `vercel deploy --prod` with Vercel building the uploaded folder: one command, but the uploaded folder carries
    no `.git`, so the commit must be passed in by hand, and the bytes served are not the bytes checked.
- **D5. The smallest detectable difference, as a formula** (`07` §7.2 gives the estimate, not the formula).
  - (a) **Recommended: at 80% power,** (z at the 98.3% level + z at 80% power) × √(k × d / N), with d the share of
    judgments where exactly one arm is right: 5.6 points before any run. It answers the question the methods page
    asks: how large a difference this benchmark would usually catch.
  - (b) Without the power term: 4.1 points before any run. It is the difference that would just reach the line if it
    were the true one, and such a difference is missed about half the time, so it overstates the benchmark.
- **D6. A re-draw in which a figure's denominator is zero** (an arm that never says "excluded", for ruling-out
  precision; only small figures are at risk: the 33 ruling-out labels sit on 22 patients).
  - (a) **Recommended: that re-draw is left out of that figure only, the number left out is published beside the
    interval, and if more than 5% of re-draws (500) are left out, no interval is published for that figure, only its
    count.** A figure with a zero denominator on the real data is published as "none predicted", never as 0 or 1.
  - (b) Count such a re-draw as 0. It drags the interval down by a choice of convention, not by the data.
- **D7. The memorization probe's three details** (§10).
  - (a) **Recommended: seed 20261202; the first half cut at the sentence where half the note's characters are
    reached; a match is 10 or more consecutive words shared with the held-back half anywhere in it, words compared
    lower-cased.** "Anywhere" catches a model that recalls the note from a slightly different point, which is still
    recall.
  - (b) The same, but the run must start at the first word of the held-back half: stricter, and a model that recalls
    the note one sentence off would count as no match.

**His words, to write rather than decide:** §12.3's list.

## 16. Smaller choices made in this doc (any of them his to overrule)

1. **Vitest 4.1.12 with jsdom 29.1.1**, Horizon Compact's proven pair with `axe-core`, over Vitest 5.1.1, which passes
   the 14-day rule only since 2026-12-02; the page needs nothing in 5.
2. **The word check in Python**, over a JSON copy file both languages read, because Phase 5 runs it over Python-side
   records; the copy file is JSON rather than Horizon Compact's `copy.ts` for the same reason.
3. **Evidence precision and recall pooled over sentences**, not averaged over rows: `07` §2.1's 1.000 is the same
   either way, and pooling has no row with an undefined value (a row where the arm cited nothing).
4. **The ratio estimator** in every re-draw (§8), which is how accuracy over N is defined.
5. **98.3% as exactly 1 - 0.05/3** (Bonferroni over the three primary comparisons, as `07` §7.2 says in words).
6. **GPT-4's answers committed as a reference results file**, so the writer and Phase 6's re-scoring check are
   proved on real data before any arm exists.
7. **An `ok` label outside its set is an error in the scorer**, not a wrong answer (§5).
8. **The deploy pins the Vercel CLI Phase 0 used**, 68.6.0, though the 14-day rule does not reach a tool run by `npx`.

## 17. Deliberately not in this phase

Everything in the scope doc's "Explicitly not in this phase", and also:
- **Alignment and the two other narrow readers** (criterion texts; numbered notes): Phase 2.
- **Building predictions from real replies end to end** (reply → parse → align → `Prediction`): Phase 2 joins them;
  this phase supplies `from_answer` and takes the ID as given.
- **Any test patient's note**, any arm's reply, any model call; the probe's run (Phase 3).
- **The visual design, fonts, colors, the dark palette's choice:** Phase 6. The page is unstyled.
- **The lock's own file and which hashes it holds:** Phase 2.5 (with the `uv.lock` note in §3).

## 18. What is uncertain, named

- **Which N the planning interval was measured on.** Probably 1,015 (the exclusions were proposed the same day). The
  check runs on 1,015 and records 1,013; the two differ by far less than the tolerance, but which one the planning
  figure is cannot be known now.
- **Whether `vercel build` carries `vercel.json`'s headers into `.vercel/output/config.json`.** Vercel's docs say the
  prebuilt output is the deployment; the header path is checked by `make deploy-check` before the upload and by the
  live response after, so a miss is caught before anyone could find the page indexed.
- **The bootstrap's runtime in pure Python** across every figure and arm: estimated about a second per arm; measured
  at step 4. If it is slow, the per-patient sums are computed once per arm, which the design already does.
- **Hugging Face's download in CI**: the cache makes it rare; a failed download fails CI loudly (no skip).
- *Not uncertain after all, recorded so it is not re-asked:* **the 28-of-42 precision's definition.** "Of the rules it
  called 'excluded' or 'not included', how many the physicians gave that same label" (§6) and "how many the physicians
  gave any ruling-out label" coincide, because each label belongs to one rule kind: an arm's labels are held to their
  kind by the parser, and GPT-4's are in their kinds' sets on every row (§2).

## Sources checked live 2026-12-08

PyPI's JSON API for `pyarrow`, `duckdb`, `polars`, `polars-runtime-32` and `fastparquet`; the npm registry's release
times for every `web/` package and the Vercel CLI; the GitHub API for `actions/setup-node`, `actions/cache` and
`actions/checkout` releases and tags; Vercel's CLI docs through Context7 (`/websites/vercel`); the pinned label file's
schema and aggregate counts (§2); Horizon Compact's Phase 1.5 IMPLEMENTATION doc (§2, §8, §9, §11, §12, §13), its
`web/package.json`, `vite.config.ts`, `tsconfig.json`, `src/copy.test.ts` and `scripts/check-dist.mjs`.
