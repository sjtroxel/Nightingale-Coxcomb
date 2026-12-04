# 01 — Data Sources

- **Status:** DRAFT, 2026-12-01. Every fact marked *verified* was checked live on 2026-12-01 unless another date is
  given. Unverified items are marked so.
- **Patched 2026-12-03 (his, `09` §7):** §7 item 4 closed.
- **Patched 2026-12-04 (his, Phase 0 scope doc decision 5):** §6 the licenses file lives in `docs/`, not the root.
- **Patched 2026-12-03 (his, `08` §5 and §8):** §1 two measured counts for `07`; §3 sites' own recruiting status
  (M9); §6 the teacher's license and `DATA-LICENSES.md` (A6).
- **Reads with:** `00-DESIGN-BRIEF` §5 (the measurement) and §6 (the demo).
- **Four sources:** NIH's physician labels (the answer key), NIH's TrialGPT repository (prompt, patients, trials),
  ClinicalTrials.gov (the demo's live trials), and an open-weights model (the local arms).

---

## 1. The answer key: NIH's physician labels

**Where:** Hugging Face dataset `ncbi/TrialGPT-Criterion-Annotations`, one parquet file (176 KB), not gated, last
modified 2026-08-30. *Verified.*

**License: public domain.** The card says `license: other`, `license_name: public-domain`; its LICENSE file is NCBI's
US Government Work notice ("freely available to the public for use ... have not placed any restriction on its use
or reproduction"), with a request to cite the TrialGPT authors. *Verified; this closes `00` §9 check 2.*

**Contents, counted from the file:**

| what | count |
|---|---|
| rows (patient-criterion judgments) | 1,015 |
| patients | 53 (all SIGIR 2016) |
| patient-trial pairs | 105 |
| inclusion / exclusion criteria | 356 / 659 |

Columns: the patient note (already sentence-numbered), trial ID and title, criterion type and text, the physicians'
label and evidence sentences, GPT-4's label, evidence and explanation, a rating of GPT-4's explanation, and a
`training` flag.

**Physician labels (the consensus answer):** not excluded 484 · not enough information 293 · included 150 · not
applicable 55 · not included 23 · excluded 10. **GPT-4's agreement with them, recomputed from the file: 0.873**,
matching the paper. *Verified.* Two things for `07`: "not enough information" is 29% of the key, so how a model
handles missing facts drives the score; and GPT-4 said "not applicable" 119 times against the physicians' 55.
*Measured 2026-12-03:* only 33 labels rule a patient out ("excluded" 10, "not included" 23; `07` §6.3); and 364 of
the 482 "not excluded" exclusion labels (on the final 1,013) cite no sentence of the note, which is why the demo
needs `06` §4.2's evidence rule.

**The `training` column is not a train/test split.** It is true on 881 rows and false on 134. GPT-4 matches the
physicians on every one of the 881 and on only 5 of the 134. So the flag marks, roughly, the rows where GPT-4 was
right; the card has no prose explaining it. *Counted; the meaning is inferred, not documented.* Two consequences:

1. **None of the 1,015 is ever used for training, whatever the flag says** (`00` §4, principle 5).
2. **Contamination risk is real, not hypothetical.** A public set of 881 "correct" judgments invites fine-tuning on
   it. Any open model fine-tuned on this benchmark by anyone may have seen the answers. The local arms use base
   models from their publishers, not community fine-tunes, and the methods page says this risk exists.

One row has an empty criterion text; `07` decides how it is handled.

## 2. NIH's TrialGPT repository

**Where:** `github.com/ncbi-nlp/TrialGPT`. Latest commit 2025-01-24 ("Fix typo"). *Verified.* (The record of
2026-11-29 says "updated 2026-11-25". That was GitHub's activity date, not a code change.)

**License: public domain**, the same NCBI notice, with a citation request: Jin, Wang, Floudas, Chen, Gong,
Bracken-Clarke, Xue, Yang, Sun, Lu, *Matching Patients to Clinical Trials with Large Language Models*. *Verified.*

**What it provides:**

- **The matching prompt,** in `trialgpt_matching/TrialGPT.py`. One call covers all of a trial's inclusion criteria,
  or all of its exclusion criteria, and returns per-criterion reasoning, evidence sentence IDs and a label as JSON.
  `run_matching.py` appends one sentence to every note: "The patient will provide informed consent, and will comply
  with the trial protocol without any practical issues." *Verified.* This is the starting prompt for every arm.
- **Patients and candidate trials** for three cohorts, in `dataset/{sigir,trec_2021,trec_2022}/` (`queries.jsonl`,
  `retrieved_trials.json`, `qrels/`). *Verified.*
- **Larger files on NCBI's FTP site** (`ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/`, all dated 2024-05-28):
  `trial_info.json` (1.17 GB, every trial's parsed record), and the TREC 2021 and 2022 corpora (about 137 MB
  each). *Verified to exist; not downloaded.*

**Can the 105 test pairs be rebuilt from these files?** Mostly:

- **101 of the 105 pairs** have their trial in `sigir/retrieved_trials.json`. The other 4 are probably in
  `trial_info.json`. *Unverified.*
- **971 of the 1,015 criteria** match their trial's text on the first 60 characters. The other 44 need a closer
  match. The pipeline needs a step that lines up each labeled criterion with the numbered criterion the prompt shows
  the model, and that step is tested on its own before any official run (`02`, `07`).

**The training patients.** `trec_2021/queries.jsonl` has 75 patients and **none of them is a test patient**
(checked by ID). They are the proposed source for teacher answers (`00` §5.4). Some trials may appear in both
cohorts. That does not matter, because the split is by patient.

**The patients are written case descriptions, not medical records** (the README calls them "synthetic patients").

## 3. ClinicalTrials.gov (the demo's live trials)

**Where:** the REST API v2, `clinicaltrials.gov/api/v2/`. Version 2.0.5, data timestamp 2026-11-30. **No key is
needed:** every request on 2026-12-01 worked without one. *Verified.*

**A test query** for recruiting neuroblastoma studies open to children under 10 returned 72 studies. *Verified.*
That is enough material for the demo.

**What each study record gives the hard-rule checks** (`00` §4, principle 3): `minimumAge`, `maximumAge`,
`stdAges` (CHILD / ADULT / OLDER_ADULT), `overallStatus` (for example RECRUITING), conditions and locations.
**Each location carries its own `status` and `country`** (*verified 2026-12-03*), and they matter: in a first page of
20 "recruiting" acute lymphoblastic leukemia studies, not filtered by age, **15 had no US site listed as
recruiting**. So the hard rule reads the sites' own status (`02` §2.6, `08` M9), and location is shown, never used to
set a trial aside.
**The criteria come as one free-text block**, inclusion and exclusion together. NIH's files have them already split,
so the demo needs a splitting step NIH's pipeline did not. Note also that `stdAges` CHILD includes trials open to
all ages, not only pediatric trials.

**Rate limit: not published** in the API's own specification (searched 2026-12-01). The site's documentation pages
load by script and could not be read by fetch. Third-party guides say about 50 requests per minute per IP.
*Unverified.* The plan: at most one request per second, back off on HTTP 429. The demo needs a few hundred requests
in all, once per snapshot.

**Terms of use: not yet verified on the current site.** The retired classic site's terms said that any publication
or distribution of the data should attribute the source to ClinicalTrials.gov, and that email addresses in the data
must not be used for marketing. Archived versions add that some content may be subject to third-party copyright.
*Not current; check the live page in a browser before launch.* Planned regardless: attribute ClinicalTrials.gov,
link every trial to its record by NCT ID, show the snapshot date, and show no contact emails.

## 4. The open model (the local arms)

**Checked live 2026-12-01** (Hugging Face model pages, Ollama's library, and third-party 6 GB guides). The
third-party guides agree that **a 4B-class model is the right size for a 6 GB card.** An 8B model only fits with a
small context; the 2026-11-30 smoke test confirmed this on his card (30% CPU / 70% GPU).

| candidate | license | released | in Ollama | notes |
|---|---|---|---|---|
| **Qwen3.5-4B** | Apache-2.0 | 2026-02-27 | `qwen3.5:4b`, **already pulled (3.4 GB)** | 4.7B parameters; newest small model in its family; the guides' most common pick for 6 GB |
| Gemma 4 E4B | Apache-2.0 | 2026-03-02 | `gemma4:e4b` | "Effective 4B": 8.0B parameters in all, so its memory use needs measuring |
| Phi-4-mini | MIT | 2025-02 | `phi4-mini` | 3.8B parameters; older |
| Qwen3.5-9B | Apache-2.0 | 2026-02-27 | `qwen3.5:9b` | would split CPU/GPU like the 8B |
| Qwen3-8B | Apache-2.0 | 2025-04 | `qwen3:8b`, already pulled | measured 2026-11-30: 18 tokens/s, split 30/70 |

Not candidates: the newest Qwen family, Qwen3.8 (August 2026), has no size under 27B on Hugging Face; Llama 3.2 3B is
older and its license is gated.

**Claude's recommendation: Qwen3.5-4B**, subject to the bake-off below:
- It is the newest small model here with a plain open license.
- It should fit the card fully, leaving room for the prompt.
- It is already on his machine.
- The same model is easy to fine-tune on a rented GPU (bf16 LoRA, about 10 GB; Unsloth advises against QLoRA on Qwen3.5, `05` §4.5).

**A bake-off to choose, using no test data:** run NIH's prompt on 3 to 5 TREC 2021 patients (not test patients)
through `qwen3.5:4b`, `gemma4:e4b` and `qwen3:8b`. Compare whether each fits fully (`ollama ps`), its speed, and
whether its output is valid JSON in NIH's format. That costs nothing and takes under an hour. **The model is chosen
before any test-set run, and never by its score on the test set**, because choosing a model by its test score would
bias the result.

## 5. The demo's patient stories

**Written for the project, made up, and labeled as made up on every page** (`00` §6). Each story is modeled on how
that kind of cancer typically presents, from public patient-education sources (named in `06`), not on any real
child. Who drafts them and how they are reviewed is decided in `06`; his wording governs anything a reader sees.

## 6. Licensing and attribution, in one place

| source | license / terms | obligation |
|---|---|---|
| Physician labels (Hugging Face) | public domain (NCBI) | cite the TrialGPT paper |
| TrialGPT code, prompt, cohort files | public domain (NCBI) | cite the TrialGPT paper |
| SIGIR 2016, TREC 2021/2022 cohorts | the README asks that each be cited | cite all three (citations in the README) |
| ClinicalTrials.gov | current terms not yet read | attribute, link records, show snapshot date |
| Qwen3.5-4B (if chosen) | Apache-2.0 | keep the license notice with any shared weights or adapter |
| Qwen3.5-27B, the teacher (`05` §5.2) | Apache-2.0 (*re-read on the model card before use*) | keep its notice with the published teacher answers, if they are published |
| NCI Dictionary of Cancer Terms, PDQ summaries (`06` §4.3, §6.2) | free reuse with credit; no NCI logo or PDQ trademark on adapted material | credit NCI where quoted |

**This table becomes `docs/DATA-LICENSES.md` in Phase 0** (*patched 2026-12-04*: this said the repo root) (*added 2026-12-03, `08` §8 A6*), as Musical
Mycelium's did, and is kept current there.

## 7. Open items

**His:**
1. The open model, after the bake-off (§4). Recommended: Qwen3.5-4B.

**Claude's, before later docs depend on them:**
1. Find the 4 missing test pairs in `trial_info.json`, and the 44 criteria that need a closer match (§2).
2. Read ClinicalTrials.gov's current terms. This needs a browser: he opens the page, or a later fetch works.
3. Measure the memory use of `gemma4:e4b` and `qwen3.5:4b` with a real prompt (the bake-off).
4. ~~Name the patient-education sources for the stories (`06`).~~ *Closed: NCI's PDQ summaries (`06` §6.2; `09` §4).*

**Where the files live:** NIH's repository and the label file were downloaded to temporary session folders for
these checks. The project repo fetches them by script, pinned to the commit and file versions above, so nothing
depends on those folders.
