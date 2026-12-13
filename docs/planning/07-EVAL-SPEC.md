# 07 — Evaluation Spec

- **Status:** APPROVED 2026-12-02 (his five decisions in §15). **Filled 2026-12-11; taggable once reviewed and read**
  (§14): every value that waited on the pilot or the bake-off is filled from the run it came from, on TREC 2021
  patients only (`05` §5). The model-ID row's Models API record is taken on tag day (§14.1). Then this file and the
  files it names are hashed and tagged `eval-v1` (§14), and only then does any arm see a test patient.
- **Patched 2026-12-13 ~1:00 PM (his, accepting the outside review's resolutions,
  `docs/phases/evidence/phase-2.5/review-resolutions.md`):** §2.1 Rule 4 and §17 qualified (finding 5); §5 the local
  proof's repetition loop recorded with its evidence, Sonnet 5.5's zero thinking stated, a stale 8,000 corrected
  (findings 1, 4, 9); §6.3 each arm's thinking reported, the 405 rows' scope (4, 9); §6.4 the floor on the final list
  (9); §7.1 the cluster sizes on 959, the estimator, the zero rule, a coverage caveat (6, 9); §7.2 local comparisons
  read beside cut-off rates (1); §9 the five runs' spread is Haiku's (4); §10 the fallback teacher's threshold, the
  strata, a cap on training settings, §10.7's wording (3); §11 narrowed (8); §12 the bar is the base arm's (9); §14.1
  where temperature is fixed (2). Finding 7 rejected, no change. Every value the tag freezes is unchanged.
- **Patched 2026-12-13 (his, Phase 2.5 step 4's review):** §5 the local arms run on **Ollama 0.40.22**, not
  0.40.21: the Windows app updated itself, he chose to stay on it rather than reinstall, and the local proof was
  re-run on 0.40.22 with the same results (`docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json`).
  `eval-v1.toml` rewritten before the lock; its version is now read from the proof. Its automatic update is turned
  off before the tag (his step, Phase 2.5 IMPLEMENTATION doc §11 step 1).
- **Filled 2026-12-11 (Phase 2.5 step 3, his confirmation ~12:22 PM):** §5 effort `high`, `max_tokens` 6,000 (the
  pilot's rules, `docs/phases/evidence/phase-2.5/pilot-summary.json`); §5 the local model, context size and reply cap
  (Phase 2's bake-off and export); §9 four extra Haiku runs; §14.1 the settings file and the lock. The markers that
  stood for these values are removed, and the older patch notes that named them reworded to say what they waited
  on.
- **Patched 2026-12-03 (his, `08` §5):** §1 the floor is 0.648 (M1); §5 both local arms think off (M2); §6.1 the
  parse rule (M3); §6.3 the 33 ruling-out judgments and the jointly parsed accuracy (M6, L3); §6.4 tests of the scorer
  itself (`08` §8, A6); §7.2 the smallest detectable difference (M5); §8 both prices (L5); §9 the noise-run note
  (`08` §8, A6); §10 the teacher rule (H4, M12); §12 the demo checks (H1, H2, M4, M10); §14 the tag freezes the
  instrument code too (`08` §8, A3).
- **Patched 2026-12-03 (his, `09` §7):** §5 `max_tokens` under the two-check spend rule (F1); §9 noise runs in
  line 2 (F3); §12 (b) on the published stories (F5).
- **Measured 2026-12-02** from NIH's label file (Hugging Face `ncbi/TrialGPT-Criterion-Annotations` at revision
  `1cfcafde94a1560a33b4addc1638664fe28fc059`, file SHA-256 `14c54718...4e5234`) and the TrialGPT paper (arXiv
  2307.15051v5, revised 2024-11-18, the version published in *Nature Communications*). Every number marked
  *measured* was recomputed that day.
- **Patched 2026-12-04 (his, Phase 0 scope doc decision 5):** §14 the prompt file's path is `benchmark/prompts/`.
- **Patched 2026-12-06 (his, Phase 1 scope doc decision 5):** §5 no fallback for any arm, and the answering model is
  checked; §6.1 a refusal counts as wrong, as its own kind; §6.3 the kinds listed.
- **Patched 2026-12-06 (his, Phase 2 scope doc decisions 3-6 and finding 10):** §5 the test notes' numbering, the
  model IDs (the 5.5 IDs carry no date), the proposed effort level; §14 a review before the lock, the lock file, and
  the tag made checkable from outside.
- **Patched 2026-12-06 (his, Phase 2 scope doc decision 4 as amended, Phase 2.5 scope doc decisions 1-3):** §5 no
  `low` effort, the pilot at `medium` and `high`, the level and `max_tokens` by rules written before the pilot; §14
  the frozen set gains the label reader and the code that applies the alignment map and exclusion list, official runs
  are accepted from any commit whose frozen files match the lock, run-code fixes are logged, and official scoring runs
  from a checkout of the tag.
- **Patched 2026-12-06 (his, Phase 3 scope doc decisions 1 and 4):** §6.1 and §6.2 a request that never gets a reply
  ("no reply", after at most 3 retries); §14 the whole analysis is built before the lock (in Phase 1.5).
- **Patched 2026-12-06 (his, Phase 4 scope doc decisions 3 and 4):** §3 and §10.1 the held-out patients' teacher
  answers are the validation set, never trained on; §10.6-§10.7 the teacher's test score runs first, and the
  teacher-beats-base rule is applied before its TREC answers; §10 arm 5's settings live in a dated, hashed addendum.
- **Patched 2026-12-07 (his, before Phase 1 step 3):** §6.1 the object taken is one whose keys are a subset of the
  call's criterion numbers, not exactly them, so a skipped criterion counts as "missing" on that criterion alone.
  §5 the local arms' reply cap (`num_predict`) is a row the bake-off fills (Phase 1 step 5, his).
- **Patched 2026-12-09 (his, Phase 2 IMPLEMENTATION doc D1, D3, D6):** §4 the alignment rules and the measured
  review size; §5 every local sampling option sent in the request, `presence_penalty` 0; §5 the context-size and
  reply-cap rule.
- **Patched 2026-12-09 (Phase 2 step 3c, his approval ~3:40 PM):** §4 the review's exclusions filled and the final N,
  **959**, with GPT-4's re-score; §1 the floor, §6.3 the ruling-out count and §7.2 the detectable difference on the 959.
- **Patched 2026-12-09 ~7:50 PM (his, Phase 2 step 6, D6 revised after the bake-off):** §5 the local arms' context size
  and reply cap are fixed numbers, 16,384 and 8,192, not the formula (the formula's input swung 2-4× between two copies
  of the same model).
  Each 1,013 figure stays, marked as the first exclusion list's.
- **Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D1, D2, D4, D5):** §5 the effort rule's projection scaled to
  the test set, the `max_tokens` rule read on the 29-criterion fixed call; §9 the extra Haiku runs by a rule; §14 the
  frozen set adds `score.py`, `fetch.py` and the inputs manifest.
- **Patched 2026-12-03 (publishability, before the public repo):** §15 a quote of his reply removed (the decisions stand).
- **Read after:** `06`. **Read before:** `09`. **Owner of:** `04` §1.1-§1.8 and §2.3-§2.4.
- **Why this doc exists:** it fixes, before any official run, every choice that could otherwise be made after seeing a
  score: what counts as correct, how failures count, how uncertainty is computed, which comparisons are the headline,
  and what wording each result earns. Horizon Compact called this the pre-registration.

**In plain words, for the pieces that are new** (`00` §10, teach by building): a *judgment* is one rule against one
patient. An *interval* is the range the true score probably sits in, given that only about a thousand judgments were
tested. A *paired comparison* looks at two setups on the same judgments, so it can see smaller differences than two
separate scores can. *Bootstrapping* estimates the interval by re-drawing the test set at random many times and
seeing how much the score moves.

---

## 1. What the benchmark is, from the paper (verified 2026-12-02)

- **The sample:** 105 patient-trial pairs from 53 patients in the SIGIR cohort, 1,015 patient-criterion pairs.
- **The labels:** an inclusion criterion gets one of *included, not included, not enough information, not applicable*;
  an exclusion criterion gets one of *excluded, not excluded, not enough information, not applicable*.
- **The answer key:** three physicians labeled every pair. Where at least two agreed, that label is the consensus;
  where all three differed, they discussed until they agreed.
- **The published scores, recomputed from the file** (*measured*): GPT-4 (version 0613, temperature 0) matches the
  consensus on **886 of 1,015 = 0.873**; on inclusion criteria **0.899** (356), on exclusion criteria **0.859** (659).
  All three match the paper.
- **The physicians' 0.887-0.900** is, by the paper's wording, each physician's own labels scored against the
  consensus. *Inference, not stated in the paper:* since the consensus is a majority that usually includes the
  physician being scored, these figures are likely higher than an independent physician would reach. The site calls
  it "each physician's own labels, compared with the consensus", never "human accuracy".
- **The floor:** a script that answers the most common label for each rule type ("not enough information" on every
  inclusion rule, "not excluded" on every exclusion rule) scores **656 of 1,013 = 0.648** (*measured 2026-12-03*; 658
  of 1,015 before §4's two exclusions). Every arm is reported beside this floor, so a reader can see how much of a
  score is skill. *(Patched 2026-12-03, `08` M1: this line said 0.477, which is one constant label for every rule; a
  constant per rule type is the fairer floor and the higher one.)* *(Patched 2026-12-09, Phase 2 step 3c: on the 959
  that §4's final exclusion list leaves, the floor is **624 of 959 = 0.651**, measured by `make score`; 656 of 1,013 is
  the first list's.)* Every arm will likely sit between about 0.65 and
  0.90, so a score is read as the share of that distance closed, never as a ratio of two scores (`06` §5).

## 2. Two facts about the answer key that every claim must carry

### 2.1 The physicians labeled GPT-4's answers, with GPT-4's answers in front of them

The paper says the annotators "are provided with 1,015 pairs of patient-criterion predictions by TrialGPT", and they
graded GPT-4's explanation before giving their own label. The file shows the effect: **across the 405 rows with at least
one physician evidence sentence, every sentence GPT-4 cited is in the physicians' consensus set** (precision 1.000,
*measured*; the consensus is the union of the annotators' sentences). So the answer key was built starting from GPT-4's
output.

**What that means for this project:** GPT-4 may have a home advantage. Where a physician had no strong view, the
label GPT-4 proposed may have been accepted. An arm that disagrees with GPT-4 on a borderline rule may be marked wrong
for disagreeing with GPT-4 rather than with medicine. The size of that effect cannot be measured from the file.

**Rules that follow:**
1. **The comparison with GPT-4 is reported, but always with this caveat beside it**, and never as the headline (§7.2).
2. **The evidence-sentence score is not used to compare setups.** GPT-4's own sentences define it, so any other model
   is measured partly against GPT-4. It is reported as descriptive only (§6.3).
3. **The methods page states 2.1 in its first section**, beside contamination (§2.2).
4. **The comparisons among the five arms are not affected in the same way,** because none of them was the one the
   physicians saw. They all face the same anchored key, so a difference between two of them is fairer than either's
   difference from GPT-4. *(Qualified 2026-12-13, the outside review, finding 5:)* fairer, not fair: an arm whose answers
   track GPT-4's more closely (through its training data, distillation, or having read the published labels, §2.2)
   could still be favored by the anchored key, and that cannot be measured either.

### 2.2 The models may have seen the test set

Covered in `04` §1.2. The label file, with GPT-4's answers, has been public since 2024, and the patients since 2016.
The memorization probe (§11) is the only check, and it is suggestive at most.

## 3. The split (fixed)

| set | patients | used for | never used for |
|---|---|---|---|
| **Test:** SIGIR, the 53 patients in NIH's label file | 53 | the official runs, once per arm | prompt changes, settings, model choice, training, the teacher choice |
| **Development and training:** TREC 2021 (`01` §2) | 75 | the bake-off, the pilot, the teacher timing run, teacher answers, prompt development for the demo's judgment step | any reported accuracy |
| **Held-out training slice** | 10 of the 75, drawn by seed `20261202` | watching the fine-tune for overfitting (§10): the teacher answers their calls as the **validation set** (*patched 2026-12-06*, Phase 4 decision 4) | training |
| **Reserve:** TREC 2022 | all | nothing in v1 | — |

**The split is by patient, never by call or by trial,** so no patient's text appears on both sides. The training-file
builder enforces it in code (`05` §3.1). A trial may appear in both TREC 2021 and SIGIR; that does not matter, because
the model is judging a patient against a rule.

**Seeds:** every random draw in this project (samples, slices, bootstrap) uses a seed written here or in the
settings file, so anyone re-running gets the same draw.

## 4. What is scored

- **The unit:** one physician-labeled judgment. The prompt shows the model every criterion of a trial (about 1,097
  across the 210 calls, `03` §2.1); only the labeled ones are scored. Answers to unlabeled criteria are kept and
  costed, never scored.
- **Excluded by rule now** (*proposed*, §15 item 2): two rows whose criterion text is empty (`annotation_id` 883,
  `sigir-201519` with `NCT02213809`) or the single word "none" (`annotation_id` 886, `sigir-201519` with `NCT00806091`). Neither is a rule a model
  can judge. **That leaves 1,013.**
- **Excluded after the alignment review, if any** (filled in Phase 2, `04` §1.3): each with its row, its reason, and the
  count. *Patched 2026-12-09 (his, Phase 2 IMPLEMENTATION doc D1, §7.1):* the rules are fixed before the review: a
  criterion inside exactly one numbered criterion is matched to it; identical duplicates go to the lowest number;
  **every judgment on a numbered criterion that would carry two or more is excluded** (12 criteria, 32 judgments
  measured 2026-12-09), since one answer cannot be scored as judgments that may carry different labels; an unmatched
  criterion is excluded with its reason. The review is about 113 rows, not the 44 of `01` §2. The four test pairs missing from `sigir/retrieved_trials.json` are found in `trial_info.json` or excluded the
  same way. *Filled 2026-12-09 (Phase 2 step 3c, the review decided by him, Phase 2 IMPLEMENTATION doc §14a):* the
  review sheet had 221 answer lines, not about 113 (the seeded sample of 100 and 30 more rows of rule A that code
  flagged joined the 91). **`benchmark/exclusions/exclusions-v2.toml` lists 56**, each with its reason and source:
  the first list's 2 (883's reason corrected: its text is null in the label file, not empty), rule E's 32, rule F's 9,
  and 13 excluded by the review (12 of them a judgment spanning a heading criterion and the criteria under it). **That
  leaves N = 959** (1,015 less 56), every one placed on a numbered criterion by `benchmark/alignment/alignment-v1.jsonl`;
  all 53 test patients keep at least 3 judgments. No pair was excluded for a missing trial: all were found.
- **Every exclusion applies to every arm, and to GPT-4's re-score,** which is recomputed on the final set and reported
  beside the published 0.873. *Measured 2026-12-09 (`make score`):* **842 of 959 = 0.878** (95% interval 0.839 to
  0.912), against 884 of 1,013 = 0.873 on the first list. Of the 54 judgments the second list adds, GPT-4 was right on
  42 (0.78): the review, made with no label in view, removed judgments GPT-4 found harder than average, so its
  re-score rises half a point. Every arm is scored on the same 959.
- **The final count, N, is stated on every result.**

## 5. Prompt and settings

| setting | value | notes |
|---|---|---|
| Prompt | NIH's matching prompt, verbatim from `trialgpt_matching/TrialGPT.py` at commit `1b3242c`, with the consent sentence `run_matching.py` appends (`01` §2) | file `prompts/matching-v1`, hashed; one call per trial for inclusion and one for exclusion; NIH's criterion numbering. *Patched 2026-12-06 (Phase 2 scope doc decision 3):* **test notes are numbered as the label file numbers them** (the numbering the physicians' evidence refers to), each note where an nltk re-split disagrees recorded; TREC notes are numbered by nltk, as NIH's pipeline does |
| Claude arms: model IDs | Opus 5.5, Sonnet 5.5, Haiku 5.5: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, recorded at tag time with the Models API's record of each, and the model every reply reports (*patched 2026-12-06*: this said "exact dated IDs"; the 5.5 IDs carry no date) | Message Batches API |
| Claude arms: effort | **`high`** (*filled 2026-12-11*: both levels passed, 0 of 15 cut off at each; projection $3.5994 at `high`, $3.0649 at `medium`; `pilot-summary.json`, rule 1; runs `pilot-*-medium` and `pilot-*-high`; his confirmation). The rule, one value for all three: **`high` if it passes both tests at the pilot (no more than one of its 15 replies cut off at 7,500 tokens; line 2's projection, as `03` §4.1 computes it, at or under $13.00), else `medium` if it passes them; never `low` unless he chooses it** (*patched 2026-12-06*, his: "I've heard bad things about low"; Phase 2 decision 4 as amended, Phase 2.5 decision 1). The pilot runs `medium` and `high`. *Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D2):* **the projection is scaled to the test set**: per arm, 1.5 × [305,851 input tokens × the input price + (210 × the level's mean thinking tokens per call + 1,094 × its visible tokens per criterion, pooled over its replies) × the output price], summed over the three arms; the unscaled figure (cost per call × 210 × 1.5) is printed beside it. The pilot's calls show about twice the test calls' criteria, so the unscaled figure could pick `medium` when `high` fits. *Patched 2026-12-13 (the outside review, finding 4):* one level is not the same thinking on the three models: at `high` in the pilot, Haiku thought about 968 tokens a call, Opus 233, and **Sonnet 5.5 none at all** (documented Sonnet 5.5 behavior on JSON answers; his decision 2026-12-11: the design unchanged, reported as a result). Each arm's thinking is reported (§6.3) | `03` §5 |
| Claude arms: `max_tokens` | **6,000** (*filled 2026-12-11*: T 2,354 + V29 1,535 = 3,889 = L, all Haiku `high`; 1.5 × 3,889 = 5,833.5, up to 6,000; the Opus official Batch's true worst case at 6,000 is $13.28; `pilot-summary.json`, rule 2; his confirmation). The rule as first written: the pilot's largest thinking at the chosen level, plus its largest visible tokens per criterion times the test set's largest criterion count, plus 50%, rounded up to the next 500 (*patched 2026-12-06*, Phase 2.5 decision 3: this said "the pilot's largest reply plus headroom", which sizes the cap on TREC calls with far fewer criteria than the test set's largest). *Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D1, D4):* **1.5 × max(the largest thinking among the chosen level's 15 replies + the largest visible reply (output less thinking) to the 29-criterion fixed call `trec-202111__NCT00625846__exc` at that level, the largest total output among the 15), up to the next 500.** No per-criterion ratio: on a 1-criterion reply it inflates the figure, as Phase 2's bake-off showed | `03` §3.1; checked under `03` §4.1's two-check rule, so it is not capped by line 2's worst case (*`09` F1*) |
| Claude arms: other sampling | the API's defaults, recorded | NIH used temperature 0 for GPT-4; thinking models may not allow it, so it is not forced |
| Local arms: model | **Qwen3.5-4B** (*filled 2026-12-11*, from the bake-off, Phase 2 D5, runs `bakeoff-*`): exported as `nc-qwen3.5-4b-base`, `Q4_K_M`, manifest digest `2270a565...`, GGUF SHA-256 `added93f...`, ~~Ollama 0.40.21~~ **Ollama 0.40.22** (*patched 2026-12-13, his decision:* the Windows app updated itself, and he chose to stay on it; the proof re-run on 0.40.22 with the same results, `docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json`; the export itself was made on 0.40.21, as its record says) (`benchmark/export/record.md`; the full values in the settings file) (recommended Qwen3.5-4B, `01` §4) | publisher's weights, exported to GGUF `q4_k_m` by one path for both arms (`05` §4.5) |
| Local arms: context size | **16,384** (*filled 2026-12-11*, D6 revised, below; the proof `docs/phases/evidence/phase-2/ollama-measure-export.json`). The rule as first written: largest test prompt plus its answer, with headroom. ~~*Patched 2026-12-09 (his, Phase 2 IMPLEMENTATION doc D6):* the largest test prompt in the model's own tokenizer, plus the chat template's measured overhead, plus the reply cap, × 1.2, up to the next 1,024~~ **Patched 2026-12-09 ~7:50 PM (his, D6 revised): 16,384**, provided the largest test prompt (the model's own tokenizer plus the template's measured overhead) plus the reply cap fits in it, else up to the next 1,024 that fits; the bake-off measured the exported model fully on the GPU at 16,384 (*Re-proved 2026-12-13 on Ollama 0.40.22, the same results: `docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json`.*) | the same for both arms; truncation check on every call (`04` §1.5) |
| Local arms: reply cap (`num_predict`) | **8,192** (*filled 2026-12-11*, D6 revised, below; the same proof). The rule as first written: the bake-off's largest reply, plus headroom, within the context size above. ~~*Patched 2026-12-09 (D6):* the largest visible reply tokens per criterion × the test set's largest criterion count × 1.5, up to the next 256~~ **Patched 2026-12-09 ~7:50 PM (his, D6 revised): 8,192**, 2.6× the bake-off's longest reply (3,144 tokens, the export on its 29-criterion call) and about the Claude arms' 8,000 (since set to 6,000, above) (*added 2026-12-07*, his: no row capped the local reply, and Ollama's default is unlimited, so a looping model might never stop with `done_reason` "length", the only signal for §6.1's "cut off" on a local arm) **Patched 2026-12-13 (the outside review, finding 1; his decision, the settings kept):** the proof call (`trec-202175__NCT04284436__exc`, 21 criteria) ran to the cap on both Ollama versions; re-sent with these settings and kept (`docs/phases/evidence/phase-2.5/proof-call-0.40.22.raw.json`), it is **a repetition loop inside its first criterion's reasoning**, criteria 2-21 never reached. About 1 loop in 22 TREC calls seen (none in the bake-off's 21 export calls, 2 unparseable). The settings are not tuned on one loop; the loop rate is read beside every local comparison (§7.2) | the same for both arms; a reply that reaches it counts as "cut off" (§6.1) |
| Local arms: thinking | **off, for both arms** (decided 2026-12-03, `08` M2) | the teacher answers with thinking off (§10), so the student never learns to think; running the base arm with thinking and the fine-tuned arm without would break the pairing. The bake-off still times thinking on and off, for the methods page only (`04` §1.8) |
| Local arms: sampling | temperature 0, seed fixed. *Patched 2026-12-09 (his, Phase 2 IMPLEMENTATION doc D3):* **every option sent in each request, never left to a Modelfile**: `top_k` 20 and `top_p` 0.95 (inert at temperature 0), **`presence_penalty` 0** (the library model ships 1.5, which penalizes repeating label words across criteria) | so a re-run gives the same answers, and no Modelfile or later Ollama default changes either arm unseen |
| Fallbacks | **none for any arm** (*added 2026-12-06*, Phase 1 scope doc decision 5); a reply whose answering model differs from the one requested is an error, not an answer | Opus 5.5 and Sonnet 5.5 accept a server-side setting that re-answers a refused request on another model; here that would put another model's answer under an arm's name |
| Output format constraint | none for any arm: every arm gets the same prompt and is parsed the same way | `04` §1.4; if the bake-off shows the local model cannot produce NIH's format at all, this row is reopened before the tag, for every arm at once |

## 6. Parsing and scoring

### 6.1 What counts as correct

1. The reply is parsed as JSON in NIH's format: per criterion number, the reasoning, the sentence IDs and the label.
   If the reply has text around the JSON, **the JSON object whose keys are that call's criterion numbers is taken**,
   and the last one if there are several (a chatty reply may show an example object first). Nothing else is
   repaired. *(Patched 2026-12-03, `08` M3: this said "the first complete JSON object", which an example would win.)*
   *(Patched 2026-12-07, his, before Phase 1 step 3: "whose keys are that call's criterion numbers" means **a
   non-empty subset of them**, with no key outside them (a call with no criteria takes only `{}`); of the objects not
   nested inside another such object, the one that starts last is taken. Read as "exactly", a reply that skipped one
   criterion would have been unparseable, wrong on every criterion, and the "missing" kind below could never occur.
   Phase 1 IMPLEMENTATION doc §8.)*
2. The label is normalized: lower-cased, outer spaces trimmed, inner spaces collapsed. No synonyms are accepted.
3. **Correct** means the normalized label equals the consensus label, and the label belongs to that criterion type's
   set. An inclusion label on an exclusion rule ("included" for an exclusion criterion) is wrong.
4. **Wrong, and counted as a failure of its kind:** a reply that does not parse (every labeled criterion in that call
   is wrong); a criterion missing from the reply; a label outside the four. **A reply cut off at `max_tokens` counts
   as wrong for every criterion in that call**, reported as its own kind, "cut off". *(Patched 2026-12-03, `08` M3:
   this said such a reply "is parsed as far as it goes", which a standard parser cannot do with broken JSON.)* The
   pilot sets `max_tokens` so this is rare, and its rate is reported per arm. **A reply that stops because the model
   refused** (`stop_reason` "refusal") **counts as wrong for every criterion in that call, reported as its own kind,
   "refused".** It came back, so it is the arm's answer and is never retried (§6.2). *(Added 2026-12-06, Phase 1
   scope doc decision 5: this list had no rule for a refusal.)* **A request that never gets a reply**, after §6.2's
   retries, **counts as wrong for every criterion in that call, reported as its own kind, "no reply".** *(Added
   2026-12-06, Phase 3 scope doc decision 4: every kind above is a kind of reply, so a request that never got one had
   no rule, and the count would otherwise be decided after the arm's other answers were known.)*

### 6.2 Retries

- **Transport failures are retried** with the identical request: an API error, a timeout, a batch request that
  errored or expired. These are not answers. **At most 3 retries** (Batch resubmissions, or local attempts after
  restarting Ollama); after that, the call is "no reply" (§6.1). *(Patched 2026-12-06, Phase 3 scope doc decision 4:
  the retries had no cap.)*
- **Content is never retried.** A reply that came back, however broken, is the arm's answer. Re-drawing until a reply
  parses would be choosing the answer.

### 6.3 What is reported for each arm

**Headline:** accuracy over N, with failures counted as wrong (§6.1).

**Beside it:** accuracy among parsed answers only; the parse-failure rate by kind (unparseable, missing, invalid
label, cut off, refused, no reply); accuracy on inclusion and on exclusion criteria; a confusion matrix per criterion type, like the
paper's; recall of the "not enough information" label in particular, since it is 29% of the key (`01` §1).

**The ruling-out judgments, reported for every arm** (*added 2026-12-03, `08` M6*): only **33 of the 1,013** carry a
label that rules a patient out ("excluded" 10, "not included" 23; *measured*). Flat accuracy hides whether an arm
misses them, and they are the judgments a patient most needs right. For each arm: **recall** on those 33 (how many it
caught) and **precision** (of the rules it called "excluded" or "not included", how many the physicians agreed with),
each with its interval. *Measured on GPT-4's saved answers:* recall 28 of 33, precision 28 of 42. With 33 judgments
the intervals are wide, and the methods page says plainly that this benchmark tests this judgment only lightly.
*(Precision is from Carbon's reasoning in `08b`, which `08` §3 did not carry; recall is `08` M6.)*
*(Patched 2026-12-09, Phase 2 step 3c: on the 959, **32** ruling-out judgments remain, one of the 33 being among the
second list's exclusions; on GPT-4's saved answers, recall 27 of 32 and precision 27 of 40, measured by `make score`.)*

**Accuracy on the judgments both arms parsed** (*added 2026-12-03, `08` L3*), for each pair in §7.2, as a secondary
figure. "Parsed answers only" alone compares two arms on different subsets.

**Descriptive only, not used to compare setups** (§2.1): evidence-sentence precision and recall against the
consensus sentences, on the 405 rows that have any (405 in the whole file of 1,015, §2.1; fewer remain in the final
959, counted by the scorer; *patched 2026-12-13*).

*Added 2026-12-13 (the outside review, finding 4):* **each arm's thinking and visible output tokens per call** (mean, median
and largest), read from the saved replies' usage, are reported descriptively beside its cost. No comparison uses them.

**Not measured:** explanation correctness. The physicians graded only GPT-4's explanations, and nobody grades the
new arms'. The methods page says so.

### 6.4 Tests of the scorer itself (*added 2026-12-03, `08` §8, A6*)

Carried over from Musical Mycelium's evaluation rule: *a metric you have not tried to break is not a metric.* The
0.873 check (`02` §2.4) proves the scorer on one real input. These prove it on inputs whose answer is known by
construction, and they run in CI from Phase 1:

1. **An arm that answers nothing** (every reply empty or unparseable) scores **0**, and every failure is counted by
   kind. Nothing missing is ever counted as a pass.
2. **The constant-per-type script** from §1 scores **exactly the floor**, 656 of 1,013 on the first list and **624 of 959** on the final one (*patched
   2026-12-13*; the tests pin both).
3. **An arm that copies the consensus** scores 1.000, and one that copies GPT-4's saved labels scores GPT-4's
   re-score on the final N.
4. **A reply with an example JSON object before the real one,** a reply cut off mid-object, and a label from the other
   rule type's set each score as §6.1 says.
5. **The paired bootstrap on two identical arms** gives a difference of exactly 0 with a zero-width interval.

## 7. Intervals and comparisons

### 7.1 Intervals: clustered by patient

Judgments are not independent: one patient contributes between 3 and 43 of them on the final 959 (median 18; 5 to 43 in the whole file;
*measured, patched 2026-12-13*), and a model
that misreads a patient tends to miss several of that patient's rules. So the interval is computed by **bootstrapping
patients, not judgments**: 10,000 re-draws of the 53 patients with replacement, seed `20261202`, percentile interval. Each figure is
a **ratio of per-patient sums** on the re-drawn set, never the mean of patients' ratios; a re-draw whose denominator is
zero is left out of that figure and counted, and a zero on the data is "none predicted", with no interval
(`instrument/intervals.py`, frozen; *stated here 2026-12-13, the outside review, finding 6*). With 53 patients, percentile
intervals at the 98.3% level may cover a little less often than they claim; the methods page says so.

**Measured on GPT-4's saved answers: 0.873, 95% interval 0.834 to 0.907,** about 3.6 points either way. Treating the
judgments as independent would have given about 2 points either way, which is the figure `00` §4 principle 7 used and
which understated the uncertainty. *(Patched, §16.)*

### 7.2 Comparisons: paired, with three fixed in advance

A paired comparison uses the same re-draws for both setups and looks at the difference, so it is tighter than two
separate intervals. **The three primary comparisons, fixed here** (*proposed*, §15 item 1):

| # | comparison | the question it answers |
|---|---|---|
| **P1** | Open base vs Haiku 5.5 | How close does a free model on a laptop get to the cheapest Claude model? |
| **P2** | Open fine-tuned vs open base | Does training on the teacher's answers help? (Reported only if arm 5 ships.) |
| **P3** | Opus 5.5 vs Haiku 5.5 | Does paying many times more per judgment buy measurable accuracy? |

**The rule:** each primary comparison's paired difference gets a **98.3% interval** (95% split three ways, so the three
together keep a 5% false-alarm rate). **If the interval excludes zero, the two setups are "distinguishable on this
benchmark", and the difference is stated in points with its interval.** If it includes zero, the wording is "not
distinguishable on this benchmark", never "equal" or "as good as".

**What the benchmark can and can't tell apart, stated before any run** (*added 2026-12-03, `08` M5*): a rough
estimate, assuming two setups disagree on about 10% of judgments and scaling the error by the patient clustering
measured in §7.1 (about three times the variance of independent judgments), puts the **smallest reliably detectable
difference at about 4-6 points** at the 98.3% level. Opus and Haiku may well differ by less. So a "not
distinguishable" P3 is read as "this benchmark can't tell", never as "they are the same". The estimate is re-computed
from the real disagreement rate when the arms are scored, and both figures are published. *(Computed 2026-12-09 at N =
959 by `make score`, on the same assumptions: **5.7 points** with the power term (0.057228), 4.2 without (0.042342);
5.6 and 4.1 at the first list's 1,013.)*

**Comparisons with a local arm are read beside the cut-off rates** (*added 2026-12-13, the outside review, finding 1; his
decision*): the local base model loops on some calls (§5, reply cap), and a looped call is wrong on every criterion in
it (§6.1). P1 and P2 are always stated with both arms' cut-off rates beside them, and a P2 gain that comes mainly from
fewer cut-off calls is named as that, not as better judgment.

**Secondary, all descriptive, 95% intervals, no claim of difference in the headline:** every other pair of arms; each
arm against GPT-4's saved answers (paired, on the same N), always with the §2.1 caveat; the teacher against the
fine-tuned student (§10).

**Why these three:** each answers a question in the project's own story (`00` §3), and none needs a result to choose
it. A comparison chosen after seeing which arm did best would be a forking path (`04` §1.6).

## 8. Cost and time

- **Cost per judgment** for each Claude arm: the billed cost of every official call in that arm, at the Batch price on
  the run date (read live and recorded), divided by N. Thinking tokens are included, because they are billed. Also
  stated per 1,000 judgments, which is easier to read. **Reported at both the Batch price and the standard price**
  (*added 2026-12-03, `08` L5*), so the Batch figure is not read as what a live, per-request service would cost.
- **The local arms:** $0 in API money. Reported with seconds per judgment and per call on his laptop's GPU (named), the
  one-time model load reported separately, and a note that electricity is not counted.
- **Arm 5's one-time costs,** the teacher's GPU time and the training run, are reported separately and never spread
  into a per-judgment figure.
- **Time for the Claude arms** is reported as the batch's total turnaround, not per call. Batch time is not latency,
  and comparing it with the laptop's per-call seconds would mislead.

## 9. Run counts

- **One official run per arm.** The laptop arms run at temperature 0 with a fixed seed, so a second run would
  reproduce the first except for small hardware effects. *Proposed:* **drop the second local run** that `04` §1.7
  suggested, since it would not measure anything (§15 item 4).
- **A second Haiku 5.5 run** is the one repeat that measures run-to-run variation. His decision, deferred to the pilot
  (`04` §8). If it happens, both runs are reported, and the first is the official one. *Input for that decision
  (added 2026-12-03, `08` §8, A6):* Musical Mycelium measured its noise floor over **five** identical runs, and
  recorded why: one case failed runs 1-3 and passed runs 4-5, so three runs would have recorded a coin as a
  reproducible failure. Two runs give one difference, not a spread. At the pilot's measured Haiku cost, three extra
  Haiku runs (five in all) are the option to price beside one extra. Either way they are paid from line 2, inside
  its cap (*`09` F3*). *Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D5):* **by a rule written before
  the pilot: four extra runs if line 2's projection at the chosen level (§5) plus four Haiku runs projected the same
  way stays at or under $13.00; else one; else none**, his confirmation recorded. Run in Phase 3, after the three arms.
  **Filled 2026-12-11: four extra runs** (five Haiku runs in all): line 2's room after the projection $9.4006, one
  Haiku run projected the same way $0.1263 (`pilot-summary.json`, rule 3); his confirmation ~12:22 PM.
  *(Added 2026-12-13, finding 4:)* the five runs measure Haiku's run-to-run spread only; it is not assumed for Sonnet,
  which did not think in the pilot, or for Opus.
- **Every run that started is reported,** including any that failed or were abandoned, and why.

## 10. Arm 5's protocol

1. **Teacher answers** come from the open-weights teacher (`04` §2.1, `05` §5.2) on TREC 2021 calls; **the held-out
   slice's 10 patients' calls are answered too, as the validation set for §10.3-§10.4, and never trained on** (§3;
   *patched 2026-12-06, Phase 4 decision 4*: this said "excluding the held-out slice's 10 patients", which left the
   held-out loss with nothing to measure). **Arm 5's settings (the teacher's file, quantization, runtime and settings;
   the held-out slice; the sample's design, seed and size rule; the training settings) are written in a dated addendum
   and hashed before the teacher's first call, and completed with the exported model's digest before arm 5 is scored**
   (*patched 2026-12-06, Phase 4 scope doc*); the gate accepts arm 5's and the teacher's official runs against the
   lock and the addendum. The teacher's test run and its TREC answers use the same file, quantization, runtime and
   settings. Thinking off. As many calls as the Phase 4 cap buys (`05` §5.2). **The teacher
   is the dense Qwen3.5-27B by default** (*decided 2026-12-03, `08` H4*); the faster mixture-of-experts model replaces
   it only if the 27B cannot run on the rented card or cannot produce valid output (*made exact 2026-12-13, the outside review, finding 3*: the replacement is
   **Qwen3.5-35B-A3B**, `05` §5.2, and "cannot produce valid output" means **fewer than 18 of the 20 replies in the
   teacher's TREC timing run**, `05` §5, parse under §6.1). **The calls are sampled stratified
   by TREC 2021's own trial-level relevance labels** (`08` M12), because most TREC candidate trials are ones the
   patient was not eligible for, and a plain random sample would teach a different mix of answers than the test set
   holds. The stratification and its seed are written into the settings file before any teacher call.
   *(Made exact 2026-12-13, finding 3:)* **equal numbers of calls from each of TREC 2021's three trial-level labels**
   (eligible, excluded, not relevant), as far as each label has calls; the addendum sets only the seed and the total.
2. **The training file** drops replies that fail to parse by §6.1's rules, and records how many were dropped.
3. **The training settings** (LoRA rank, learning rate, epochs and the rest) start from Unsloth's guide for Qwen3.5 in
   bf16 and are written into the settings file before training. They may change only on the held-out slice's loss,
   before the arm is scored. *(Made exact 2026-12-13, finding 3:)* **at most three settings are tried**, the guide's
   first; every one tried is reported.
4. **Stopping:** at the epoch with the lowest held-out loss.
5. **The arm is scored on the test set once,** by the same scorer, settings and export path as the base arm (`05`
   §4.5). Any re-train after that score is seen is published as exploratory, never as arm 5 (`05` §2).
6. **The teacher's own test score** is run after the tag, as a reference result beside the student's: it is roughly the
   student's ceiling (`04` §2.3). It is not a sixth arm and is not in the primary comparisons. **It runs first, before
   the teacher's TREC answers** (*patched 2026-12-06, Phase 4 decision 3*), so item 7's rule is applied before the
   training spend.
7. **If the teacher does not beat the base arm** (the 95% interval of the paired difference, teacher minus base, does
   not lie wholly above zero), **arm 5's result is reported as uninterpretable**, whatever the student
   scores (*added 2026-12-03, `08` H4*). A student trained by a teacher no better than itself measures nothing about
   distillation. The rule is fixed here so it cannot be chosen after the scores are seen. **If the rule fails, no
   student is trained**: the teacher's score and the rule's outcome are reported, and arm 5 is reported as
   uninterpretable (*patched 2026-12-06, Phase 4 decision 3*). *(Worded 2026-12-13, the outside review, finding 3:)* the outcome
   is stated as "the teacher's advantage over the base is not distinguishable at N = 959", never as "the teacher is
   no better": on §7.2's assumptions (about 1.8 points of standard error), a real advantage of 3 points would often fail the rule.

## 11. The memorization probe (proposed, local only, free)

After the tag, on the open base model: give it the first half of each of 10 SIGIR patient notes, seeded, and let it
continue for 50 tokens at temperature 0. Report how many continuations match the real note word for word for 10 or
more words in a row. **A match is evidence that the model saw the 2016 notes, and is reported** (not that it saw
the 2024 labels; *narrowed 2026-12-13, the outside review, finding 8*). No match proves little,** and the methods
page says both. It is not run on the Claude arms, where it would cost money and prove as little. *(§15 item 5.)*

## 12. The demo: checks, not accuracy

The demo has no answer key (`00` §6), so it gets no accuracy number. What is measured and published instead:

- **Every rule is shown, always, in the trial's own text as the splitter cut it** (`02` §2.6; *patched 2026-12-03,
  `08` H1*). The quote check no longer decides what a family sees.
- **Quote check:** the share of rules whose text, as the model quoted it back, appears word for word in the trial
  record. It is now a check on the model's reading (did it judge the rule it was given?), not a gate on display. An
  explanation whose quote fails is not shown; the card shows the rule and "no explanation is available for this rule"
  (`06` §7).
- **Label-match check:** the share of explanations whose label matches the judgment they explain (`04` §3.2).
- **Evidence check** (*added 2026-12-03, `08` H2*): the share of "doesn't seem to stand in the way" judgments that
  cite at least one sentence of the story. A judgment without a cited sentence is shown as "the story doesn't say;
  ask the care team" (`06` §4.2), and the count of judgments changed this way is published.
- **Reading level:** Flesch-Kincaid for every explanation; SMOG on each trial page's explanations pooled, because
  SMOG was built for samples of 30 sentences and cannot score a two-sentence explanation (`06` §9; *patched
  2026-12-03, `08` M10*).
- **Trial selection:** the selection rule (`02` §2.6, `08` H3), its seed, and for each story how many trials passed
  the hard rules and how many were sampled.
- **Splitter:** its score against NIH's split trials (`04` §3.3), and the count of split failures in the snapshot.
- **Hard rules:** how many trials each story set aside, by reason.
- **Human review:** how many explanations a person read, of how many shown (`04` §3.2).

**When the local model may replace Sonnet 5.5 in the demo** (the bar `02` §2.6 left to this doc; *made exact
2026-12-13, the outside review, finding 9:* the open base, arm 4, only; the fine-tuned arm is a measurement here, not a
demo candidate): only if (a) **the
lower end of the 95% interval of the paired difference, open base minus Sonnet 5.5, is above -3 points** on the
benchmark (a non-inferiority margin, *patched 2026-12-03, `08` M4*: this said "not distinguishable", but failing to
find a difference is not evidence of no difference, and an underpowered test passes that bar easily), and (b) on the
published stories (*patched 2026-12-03, `09` F5*: this said "development stories", which no doc defined), built only
if (a) passes, its quote, label-match and evidence pass rates are at least Sonnet's. **Expected outcome: it
does not clear (a).** The bar exists so the question is settled by a rule, not by preference.

## 13. What is published

For each arm, in the results JSON and on the methods page: N; accuracy and its interval; the §6.3 breakdowns; the
primary and secondary comparisons with their intervals and wording; cost and time per §8; every setting in §5;
provenance per `02` §2.3; the run log per §9. Also: GPT-4's re-score on the final N; the floor (§1); the exclusion list
with reasons (§4); the deviations log (§14); the smallest-detectable-difference estimate, before and after (§7.2);
the teacher-beats-base result that decides whether arm 5 is interpretable (§10). Raw responses for every official call are committed, so anyone can
re-score them.

## 14. The tag

**Before the tag:** every value that waits on a run filled from the Phase 2 runs, each with the run it came from; the alignment
map and exclusion list frozen; the settings file written. *Patched 2026-12-06 (his, Phase 2 scope doc decisions 5 and
6):* **a review by another vendor's model** of the filled file, the settings file and the pilot's summary, capped at
$0.25 from `03` §4 line 7, each finding fixed or answered before the lock; **his read** of the filled file; then **a
committed lock file** holding the hashes below, and the tag made checkable from outside: **a tag protection rule**
so `eval-*` tags cannot be moved or deleted, **a copy of the commit in Software Heritage's public archive**, and **a
GitHub release**, every value written to a tag record (Horizon Compact's Phase 3.5 practice).

**The tag `eval-v1`** records the SHA-256 of: this file, `benchmark/prompts/matching-v1`, the frozen test set (`05` §4.2), the
alignment map, the exclusion list, the settings file, and **the instrument's source: the code that builds each
request from the prompt file, the parser, the scorer and the interval code** (*patched 2026-12-03, `08` §8, A3*:
this listed the scorer alone; Horizon Compact learned mid-build, in its 2026-10-09 patch, that the prompt frame and
the parsing and failure rules decide results as much as the scorer does, and froze them too), **and the label reader
and the code that applies the alignment map and the exclusion list** (*patched 2026-12-06, Phase 2.5 decision 2*:
they decide which judgments are counted as much as the scorer does). *Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc §9.1, finding 10):* the frozen
code is every `.py` file under `src/nightingale_coxcomb/instrument/` plus `score.py` (which wires the label file, the
exclusion list and the instrument into results) and `fetch.py` (how the label file is checked against the manifest),
and the frozen files add `benchmark/inputs/manifest.toml`; the lock is `benchmark/lock.json`. **An official run is accepted from any commit
whose frozen files match the lock,** and every reply records its commit and the lock's hash; **a fix to run code**
(calling a model, Batch polling, retrying a transport failure, storing a reply) after the tag is logged in the
deviations section with its effect on the runs, since it cannot choose an answer; **the official scoring runs only
from a checkout of the tag.** (*Patched 2026-12-06, Phase 2.5 decision 2*: this said "official runs run from a
checkout of the tag", stricter than Horizon Compact's practice, which froze the analysis to the tag and logged
run-code fixes.) The runner refuses an official run whose hashes do not match (`05` §3.1).

**After the tag, a change is allowed only to fix a bug that affects every arm the same way** (for example, a parsing
bug), and then: it is logged in a **deviations** section at the end of this file with its date and reason; every arm
is re-scored; and the old and new numbers are both published. Anything else, such as a new prompt, a new setting or a
new comparison, is exploratory and published separately (`05` §2).

### 14.1 The settings file and the lock (*added 2026-12-11, Phase 2.5 IMPLEMENTATION doc §7*)

- **The settings file is `benchmark/settings/eval-v1.toml`**, written once by `pilot-summary --write-settings` from
  the pilot's summary, the export record and Phase 2's proof, and read by a model that refuses an unknown or missing
  key. It holds every value §5 fixes for an official run: the Claude arms' models, effort, `max_tokens`, the extra
  Haiku runs and no fallbacks; the local arms' model, digests, quantization, Ollama version, context size, reply cap,
  seed and sampling options, thinking off; and the seeds of §3. *(Added 2026-12-13, the outside review, finding 2:)* two
  values are fixed in the frozen request builder instead (`instrument/request_body.py`, hashed by the lock):
  **temperature 0** for the local arms, and for the Claude arms **no sampling parameter at all** (the API's defaults).
- **The Models API's record of each Claude ID** is read on tag day into
  `docs/phases/evidence/phase-2.5/models-check.json`, which the settings file names.
- **The lock is `benchmark/lock.json`**, and **it is the authority for every hash**: this file, the prompt, the test
  set, the alignment map, the exclusion list, the settings file and the frozen code. A hash quoted anywhere else is a
  copy.

## 15. Decisions for him

**All five decided 2026-12-02, his, as recommended.** Kept below as written.

1. **The three primary comparisons** (§7.2): free vs cheapest Claude, fine-tuned vs base, most expensive Claude vs
   cheapest. *Recommended: yes.* They are the project's three questions, fixed before any result exists.
2. **Exclude the two empty criteria** (§4), leaving 1,013. *Recommended: yes.* Neither is a rule.
3. **State the GPT-4 anchoring prominently** (§2.1): in the methods page's first section and beside every comparison
   with GPT-4. *Recommended: yes.* It is the most important caveat found so far, and it cuts in GPT-4's favor, so
   naming it protects every other arm's result.
4. **Drop the second local run** (§9), since temperature 0 makes it a copy. *Recommended: yes.* The Haiku repeat stays
   deferred to the pilot.
5. **Run the memorization probe on the open model** (§11). *Recommended: yes.* It costs nothing and is honest about what
   it can't show.

## 16. Patches this spec makes to earlier docs (applied 2026-12-02)

- `00` §4, principle 7, and `04` §1.1: "roughly two points either way" becomes **about 3.5 points either way, measured
  with patient-clustered intervals** (§7.1).
- `04` §1.7: the second local run is proposed dropped (§9).
- `06` §5: the physicians' figure is "each physician's own labels, compared with the consensus" (§1).

**Applied 2026-12-03, from `08`** (his decisions in `08` §5; each patch is marked where it lands): §1 (M1), §5 (M2),
§6.1 (M3), §6.3 (M6, L3), §6.4 (`08` §8 A6), §7.2 (M5), §8 (L5), §9 (A6), §10 (H4, M12), §12 (H1, H2, M4, M10, H3),
§13, §14 (A3).

## 17. Bottom line

- **The benchmark is what we thought,** and GPT-4's 0.873 reproduces exactly from the file. Ready to build on.
- **Two findings make the claims smaller and more honest.** The uncertainty is about 3.5 points, not 2. And the
  physicians labeled with GPT-4's answers in front of them, so GPT-4 may have a home advantage that cannot be measured.
  Both go on the methods page. Neither stops the project, and the five arms are compared with each other more fairly than any of them with GPT-4
  (*qualified 2026-12-13*, §2.1 Rule 4).
- **Everything a score could tempt us to change is fixed here first:** what counts as correct, no re-drawing, the three
  headline comparisons, the wording each result earns, and arm 5 scored once.
- **The values left open were the pilot's and the bake-off's to fill** (filled 2026-12-11), on TREC patients only. Then the tag, then the test set.
