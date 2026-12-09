# Phase 2 — The Test Set and the Local Model (v0.2)

> **Scope doc.** Written 2026-12-06, before any Phase 2 code, from `planning/05` §2, §3.1, §4.2, §4.5 and §5 (Phase
> 2's row), `planning/09` F2-F4, §4, §6.3 and §10 (Phase 2's row), `planning/07` (every `TBD`, §3-§5, §9, §11 and §14),
> `planning/03` §5 and §6, `planning/04` §1.2, §1.3, §1.5, §1.7, §1.8 and §7, `planning/01` §1, §2 and §4, the Phase 1
> and Phase 1.5 scope docs, and Horizon Compact's Phase 3.5 scope doc and tag record, read 2026-12-06. Live checks that
> day are marked *checked live 2026-12-06*.
> **APPROVED 2026-12-06 (his)**, with all seven decisions at the end taken as recommended. The planning patches they
> need were applied the same day (`planning/05` status line and §2; `planning/07` §5 and §14; `planning/03` §4 and §5).
>
> **Split 2026-12-06 (his, decision 1):** `planning/05`'s Phase 2 is now two phases. This doc covers **the test set and
> the local model** (free, local work: the test set built and aligned, the export, the bake-off, the context size).
> **The pilot and the tag** are **Phase 2.5 `pilot-and-tag`**, `docs/phases/phase-2.5-pilot-and-tag.md`. The seven
> decisions were made on this doc before the split and are recorded here; decisions 4-6 are Phase 2.5's to build.
> Recorded in `planning/05`'s status line and `docs/ROADMAP.md` §3.
>
> **Amended 2026-12-09 (his, approving the IMPLEMENTATION doc; its §2-§3 give the measurements).** Measured that
> morning from the inputs (counts and IDs only; no label column read):
> 1. **The alignment review is about 113 rows, not "the 44".** Matched against NIH's *numbered* criteria, 900 rows
>    match on a unique 60-character prefix (rule A), and the rest are 63 inside one criterion, 8 on identical
>    duplicates, 3 settled by full text, 11 unmatched, and 28 on the trials read from `trial_info.json`. Delivers 3 and
>    DoD 3 read "every row outside rule A", and the sample of 100 is drawn from A's 900, not "the 971". The rules for
>    each kind are the IMPLEMENTATION doc's §7.1 (D1): part-of matched, duplicates to the lowest number, **every
>    judgment on a criterion that would carry two or more excluded** (12 criteria, 32 judgments).
> 2. **3 trials are missing, not 4** (Delivers 1, DoD 1): the fourth pair's trial is in the SIGIR file under other
>    patients, with an identical record.
> 3. **Decision 3's risk did not happen:** the pinned Punkt reproduces the label file's numbering on 52 of 52 notes;
>    one test patient is in the label file only.
> 4. **Ollama is 0.40.21** (it updated itself); the truncation measurement is re-run on the version the phase ends on.
> 5. **The local requests send every sampling option** (D3; the library model's `presence_penalty 1.5` acted
>    unseen), and **the export has one route to `q4_k_m`**, llama.cpp's converter, text model only (finding 7).
>
> **Amended 2026-12-09 ~2:40 PM (his): the alignment read is delegated.** Delivers 3 and DoD 3's "read by him" become:
> **every answer line of the review sheet is filled by Claude (Opus 5.5, in Claude Code), label-blind, with a reason
> for every answer that is not `agree`; he reads the disagreements with the proposals and the one policy they rest
> on, and any answer he changes is his.** His reasons: 221 answer lines is a lot of reading, and he accepts that
> Claude checking rules Claude wrote is a weaker check than an independent reader (an outside model's read through
> OpenRouter was offered and declined). Nothing about label-blindness changes: the sheet carries no label, no
> consensus and no patient note, and Claude reads it as he would. The methods page says who read it (`planning/05`
> §2's row, patched the same day).
>
> **The third scope doc of the series** (after Phases 1 and 1.5). Phase 2.5's follows, then Phases 3-7, one at a time,
> then the calendar check. This phase's IMPLEMENTATION doc is written and approved immediately before it is built.

## What this phase is for

**Everything about the test set and the local arms that the tag will freeze, settled on free, local work.** The test
set is built from pinned inputs and hashed; every labeled rule is lined up with the rule the prompt shows, without the
answer key in view; the open model is chosen on TREC 2021 patients and exported from its publisher's weights; and the
context size is fixed by counting, never by sending a test prompt to a model. Phase 2.5 then runs the pilot, fills
`planning/07` and tags `eval-v1`.

**Nothing on the test set has been seen by any arm when this phase ends** (`planning/05` §2). Test prompts exist on
disk, hashed and counted, and no model has read one.

**The test of a good Phase 2:** a stranger can rebuild the test set from the pinned inputs and get the same hashes;
can check, row by row, why each of the 44 unmatched rules was matched or excluded, and see that no label was in view
when it was decided; and can see that the open model was chosen on measurements that contain no score.

## What scoping found

1. **This is the heaviest phase in the plan, and it has two halves with different risks.** `planning/05` §5.1 calls
   it "the heaviest phase" and puts it in week 2, beside the 12/17 re-plan and Phase 5's start. Its row held two kinds
   of work: **free, local work that can run into the unknown** (building and aligning the test set, NIH's 1.17 GB
   file, the export path that has never run, the bake-off) and **a paid run followed by a one-way door** (the pilot,
   filling `07`, a review, the lock and the tag). Horizon Compact gave its tag a phase of its own (Phase 3.5,
   `prereg-v1`), split out of its Phase 3 on 2026-10-04. Decision 1: split.

2. **The bake-off and the pilot cannot peek at accuracy, because TREC 2021 has no criterion-level labels.** TREC's
   `qrels` are judgments of a whole trial for a patient, not of each rule (`planning/01` §2), so no score on a rule
   can be computed on them. The rule that the open model and the settings are chosen "never by test score"
   (`planning/04` §1.6) is therefore built into the data, not only promised. It also means **the pilot cannot tell
   which effort level is more accurate**: the level is chosen in advance, for cost and for replies that finish, and
   stated beside every score as a setting (`planning/04` §1.8). Decision 4.

3. **Alignment can be done without seeing a single label.** Lining a labeled rule up with the numbered rule the prompt
   shows compares two texts: the label file's criterion text and the trial's criterion list. The consensus label and
   GPT-4's label are not needed. `planning/05` §2 allowed the author to read the labels during alignment and said the
   methods page would admit it; a label-blind review is stronger, and costs nothing. Decision 2.

4. **The test prompts' sentence numbers have two possible sources.** The label file holds each SIGIR note "already
   sentence-numbered" (`planning/01` §1), and the physicians' evidence sentences refer to those numbers. NIH's
   pipeline numbers notes with nltk's Punkt at run time (Phase 1 scope doc, finding 6), and a 2026 Punkt may not split
   exactly as NIH's did. Whether the two agree, and whether the label file's notes already carry the consent sentence,
   is *unverified*; checking it reads test-set inputs, which this phase may do (`planning/05` §2, last row). Decision 3.

5. **The context size must be measured without sending a test prompt to a model.** `planning/07` §5 sets the local
   context from "the largest test prompt plus its answer, with headroom". Measuring that through Ollama would run the
   test prompt through the model, which is the thing `planning/05` §2 forbids before the tag, even with no answer
   generated. **So test prompts are counted by a tokenizer, never by a model:** the open model's own tokenizer file,
   pinned, and Anthropic's free counting endpoint for the Claude arms. The counting endpoint returns a number and no
   answer, so it is not an arm seeing the patient. Stated here so it is a decision on the record, not a quiet
   assumption. The same tokenizer serves Phase 1's truncation check if Phase 1 chooses it (Phase 1 scope doc,
   finding 7).
   **Amended 2026-12-07 (his):** Phase 1 did not choose it. Ollama 0.40.17 refuses an over-long prompt (HTTP 400)
   rather than cutting it (`docs/phases/evidence/phase-1/ollama-truncation.md`), so Phase 1's check is that refusal,
   asked for with `"truncate": false`, plus a window check on every reply and a `num_ctx` floor of 2,048. **Phase 2
   re-runs `measure-ollama` on its chosen model, exported**, and decides then whether a reference count from this
   tokenizer is added to the check.

6. **The export probably fits on the laptop.** `planning/05` §4.5 step 0 left the host's RAM unchecked. *Checked
   2026-12-06:* the laptop has **15.7 GB of RAM** and an **RTX 4050 Laptop GPU with 6 GB**; `.wslconfig` sets no
   memory limit, so WSL takes its default and shows 7 GB; the disk has 884 GB free. Raising WSL's limit to about 12 GB
   in `.wslconfig` covers the converter's estimated 10 GB (his edit, then a WSL restart), so **a rental for the base
   arm's export is unlikely**. The converter's real peak memory is still *unmeasured*; newer converters load tensors
   one at a time and may need far less (*unverified*). This closes `planning/09` §4's "the host laptop's RAM".

7. **Two things about the export path are untested, and the timebox meets both first.** *Unverified:* whether
   Qwen3.5's vision parts need anything special in a text-only export (`planning/05` §4.5), and whether Ollama 0.40.17
   loads a home-made GGUF of this architecture at all (Ollama runs some newer models on its own engine, which may not
   accept every imported file). The timebox tries the plan's path first. If it fails inside the session, the fallback
   is already decided (`planning/09` F4): the base arm on Ollama's library `qwen3.5:4b`, its provenance saying so,
   and arm 5 moved to v1.1.

8. **NIH's large file has no published hash.** *Checked live 2026-12-06:* `trial_info.json` on NIH's FTP site
   answers with **1,172,415,692 bytes, last modified 2024-05-28**, matching `planning/01` §2. Unlike the GitHub and
   Hugging Face files, its source publishes no checksum, so the first download's SHA-256 is trusted on first use and
   recorded, with the size and date as the only outside anchors. Decision 7.

9. **The test set's largest call is larger than anything the pilot can run.** The largest test call shows 29 criteria
   (`planning/03` §2.1), and the reply grows with the number of criteria (`planning/04` §1.5: about 2,000 visible
   tokens for 29). TREC calls average 7.1 criteria (`planning/03` §2.2). Counting the criteria in each built test
   prompt is reading inputs, which this phase does anyway, so **Part A records the largest criterion count in the test
   set**, and Phase 2.5 sizes `max_tokens` for it rather than for the largest TREC call it happened to sample.

10. **`planning/07` §5 asked for "exact dated IDs"; the current IDs carry no date.** *From the claude-api reference
    (cached 2026-11-03):* the 5.5 models are named `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`, and
    "never append date suffixes". So the tag records each ID as the API names it, the Models API's record of it on tag
    day, and the model each reply reports (Phase 1 scope doc, Delivers 4). `planning/07` §5 patched 2026-12-06.

## Delivers

In build order. All free and local.

1. **The 4 missing test pairs** (`planning/01` §2, decision 7): `trial_info.json` fetched through the existing fetch,
   pinned by size, date and its recorded SHA-256 (finding 8), and the 4 trials read from it in NIH's format; any not
   found is excluded with its reason. The file is large, so it is fetched on request, never in CI.
2. **The test-set builder:** Phase 1's request builder, opened to SIGIR patients for building only. It writes the 210
   prompt pairs (105 pairs, inclusion and exclusion) to versioned files, hashed (`planning/05` §4.2), each note
   numbered as decision 3 sets, and records each call's criterion count (finding 9). **It never calls a backend.** The
   dev runner still refuses every SIGIR patient, and the official gate stays closed until Phase 2.5's lock.
3. **The alignment review** (`planning/04` §1.3), label-blind (decision 2):
   - each of the **44** labeled criteria that do not match on their first 60 characters is shown beside its trial's
     numbered criteria, with a proposed match or a proposed exclusion and the reason; **he reads every one**;
   - **a seeded sample of 100 of the 971 prefix matches** is checked by eye. If none is wrong, the error rate is under
     about 3% at 95% confidence (the rule of three); **if any is wrong, all 971 are checked**, by code first and then by
     eye on whatever the code flags;
   - the result is the **alignment map** (each labeled judgment to its call and criterion number) and the **exclusion
     list, second version** (Phase 1.5's two rows plus each reason found here), both versioned and published;
   - **no label is displayed** at any step: the review's tool reads the criterion-text columns only, as Phase 1.5's
     scorer reads the label columns only.
4. **The counts** (`planning/03` §6 check 2): exact input tokens for every test prompt and every pilot-candidate TREC
   prompt from Anthropic's free counting endpoint, per Claude model, replacing `planning/03`'s 3.5 characters per
   token; the largest prompt, TREC or test, counted in the open model's own tokenizer (finding 5); and the largest
   criterion count in the test set (finding 9). Line 2 of `planning/03` §4 re-projected on real input counts.
5. **The export first, timeboxed to one session** (`planning/05` §4.5, `planning/09` F4): the publisher's weights for
   the candidate model, pinned by revision, converted to GGUF at `q4_k_m` by one pinned path, loaded into Ollama with
   the same chat template and settings as the library copy, and **checked on TREC calls to parse like the library
   copy** (`planning/08` L4). WSL's memory raised first if needed (finding 6). If the session ends without a working
   export, the fallback is taken and recorded the same day, and arm 5's move to v1.1 goes into `ROADMAP.md`.
6. **The bake-off** (`planning/01` §4, `planning/04` §1.5, §1.8), on 3-5 TREC 2021 patients, through `qwen3.5:4b`,
   `gemma4:e4b` and `qwen3:8b`: whether each fits fully on the card at the real context size (`ollama ps`), its speed,
   whether its replies are valid JSON in NIH's format, and, for the methods page only, its time with thinking on and
   off. **His choice of model** (`planning/09` §6.3; *recommended: Qwen3.5-4B*), recorded with the measurements. If he
   picks another model, step 5 applies to it. The export runs first so a failed export is known before the bake-off
   result can tempt anyone; the bake-off's measurements of the library copy and the exported copy are both kept.
7. **The context size** for both local arms: the largest prompt plus its answer, with headroom, counted (finding 5);
   the truncation check from Phase 1 passing on the largest TREC prompt at that size.
8. **The plain-English explanation** (`planning/05` §5): **quantization and the export**: what bf16, GGUF and
   `q4_k_m` mean, why the base arm is exported rather than downloaded, and what "the only difference is the adapter"
   protects. With a short check.

## The rules this phase must not break

- **No arm sees a test patient.** Test prompts are built, hashed and counted, never sent to a model for an answer or
  a prefill. The context size is measured by a tokenizer (finding 5). The bake-off uses TREC 2021 only.
- **Nothing is chosen by a score.** No criterion-level score exists on TREC (finding 2), and no arm's score on the
  test set exists before the tag.
- **No label is in view during alignment** (decision 2), and alignment never changes the prompt except to fix
  alignment (`planning/05` §2, last row); every change is logged with its reason, and a changed prompt is a new
  version (`matching-v2`), never an edit (`planning/05` §3.1).
- **No paid call.** Token counting is free; the export and the bake-off run on the laptop.
- **Nothing official runs**, and the official gate stays closed.

## Explicitly not in this phase

- **The pilot, the settings it fixes, `planning/07` filled, the review, the lock and the tag.** Phase 2.5.
- **Any official run**, the extra Haiku runs, and the memorization probe (after the tag, `planning/07` §11). Phase 3.
- **Scoring any arm.** Phase 3.
- **The teacher, the rented GPU for training, the toy run, training files.** Phase 4. A short rental for the base
  export only if the laptop cannot do it (finding 6), from Phase 4's pooled $8 (`planning/05` §4.5).
- **The demo and the site.** Phases 5 and 6. Phase 5 may start in parallel (`planning/05` §5).
- **Retuning the prompt for any arm.** Every arm gets NIH's prompt; if the bake-off shows the local model cannot
  produce NIH's format at all, `planning/07` §5's output-format row is reopened for every arm at once, before the tag.

## Definition of done

1. **The 4 missing pairs are found or excluded,** each with its reason; `trial_info.json` pinned (finding 8).
2. **The test set is built and hashed:** every prompt file written once, from pinned inputs, by the builder that never
   calls a backend; numbered as decision 3 sets, with every note where an nltk re-split disagrees recorded; each
   call's criterion count recorded.
3. **Alignment is done:** all 44 decided with reasons and read by him (*amended 2026-12-09: filled by Claude, the
   disagreements decided by him; see the amendment at the top*); the sample of 100 checked (and all 971 if the
   rule fired); the alignment map and the exclusion list committed; the final N known; **no label displayed during
   the review**, by construction of the tool and recorded.
4. **Token counts recorded** for every test and pilot-candidate prompt per Claude model, the largest prompt counted in
   the open model's tokenizer, the largest criterion count recorded, and line 2 re-projected on real input counts.
5. **The export:** a working `q4_k_m` GGUF of the publisher's weights in Ollama that parses like the library copy on
   TREC calls, inside one session; or the fallback taken, recorded, and arm 5 moved to v1.1 in `ROADMAP.md`.
6. **The bake-off measured,** his choice of model recorded with the measurements, and the context size fixed with the
   truncation check passing at that size.
7. **`make check` and CI green,** and the phase spent $0 (or a rental, if one was needed, in the ledger).
8. **The plain-English explanation of quantization and the export exists.**

## Prerequisites

- **Phases 1 and 1.5 closed:** the request builder, backends, runner and parser (Phase 1); the label reader and the
  exclusion list's first version (Phase 1.5).
- **Local, checked 2026-12-06:** 15.7 GB of host RAM, 6 GB of GPU memory, 884 GB of free disk; Ollama 0.40.17 with
  `qwen3.5:4b`, `qwen3:8b` and `qwen3:14b` (`gemma4:e4b` is pulled in the bake-off).
- **His:** a `.wslconfig` memory line and a WSL restart, if the export needs them; the key, typed for the token counts
  (free calls still need it); his reading of the 44; his choice of model.

## Cost

**$0.** The bake-off and the export run on the laptop; token counting is free; NIH's file is free. A rental for the
export only if finding 6 is wrong, from Phase 4's pooled $8, entered in the ledger.

## Known risks

- **Calendar.** Week 2 holds this phase, Phase 2.5, the 12/17 re-plan and Phase 5's start (`planning/05` §5.1). The
  export's timebox and its decided fallback keep this phase bounded.
- **The 44 hide a pattern** (`planning/05` §7): if NIH's numbering differs from the trial text systematically, the
  builder changes. That is why alignment is done before anything runs, and why a fix is a new prompt version.
- **The export fails, or Ollama will not load the file** (finding 7). One session, then the fallback.
- **Gemma 4 E4B's real memory use is unknown** (8.0B parameters in all, `planning/01` §4). The bake-off measures it;
  a model that does not fit fully is ruled out for speed, not for accuracy.
- **The label file's notes and an nltk re-split disagree on many notes** (decision 3). The label file's numbering
  governs the test prompts either way; a large disagreement is recorded for the methods page, because TREC prompts
  (pilot, teacher) are numbered by nltk.
- **Reading test-set inputs** (`planning/05` §2, last row) is allowed and published; the label-blind tool keeps it to
  texts and criterion counts.

## Decisions for him

Recommendations are Claude's; each decision is his. All seven made 2026-12-06, on this doc before the split, as
recommended. Each keeps its original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), split.** *Was:* **One phase or two.**
   - (a) **Recommended: split.** **Phase 2 `test-set-and-local-model`** (v0.2: the test set aligned and hashed, the
     export, the bake-off, the context size; free and local) and **Phase 2.5 `pilot-and-tag`** (v0.2.5: the pilot,
     `07` filled, the review, the lock and the tag). This half carries the unknowns (the export, the 44); Phase 2.5 is
     the paid run and the one-way door, which Horizon Compact gave a phase of its own. The pilot needs only Phase 1, so
     it can run in this phase's waits if the calendar check says so.
   - (b) One phase, as `planning/05` has it.
2. **DECIDED 2026-12-06 (his): (a), label-blind.** `planning/05` §2's last row patched. *Was:* **How the alignment
   review is done.**
   - (a) **Recommended: label-blind** (finding 3). The review shows criterion texts only, never a label; Claude
     proposes a match or exclusion for each of the 44 with its reason, and **he reads every one**. The sample of the
     971 is checked the same way. The methods page can then say that alignment was decided without seeing the answer
     key, which is stronger than `planning/05` §2's disclosure.
   - (b) As `planning/05` §2 allowed: labels may be read during the review, and the methods page says so.
3. **DECIDED 2026-12-06 (his): (a), the label file's numbered notes.** `planning/07` §5's prompt row patched. *Was:*
   **Where the test prompts' sentence numbers come from** (finding 4).
   - (a) **Recommended: the label file's own numbered notes**, the numbering the physicians' evidence refers to and,
     as far as the file shows, the numbering GPT-4 was given. The builder checks whether an nltk re-split agrees and
     records every note where it does not; the consent sentence is added only if the file's notes lack it. TREC prompts
     (the bake-off, the pilot, the teacher) keep nltk, since TREC has no numbered notes; the format is the same.
   - (b) An nltk re-split of every SIGIR note, as NIH's pipeline does, accepting that a 2026 Punkt may number some
     notes differently from the key's.
4. **DECIDED 2026-12-06 (his): (a), then AMENDED the same day (his): no `low`.** His words: "we'll probably stay at
   medium or high for most stuff, I've heard bad things about low tbh". **The pilot runs `medium` and `high`**, and
   the official level is set by Phase 2.5 decision 1's rule (`high` if it passes both tests, else `medium`; `low` only
   if he chooses it). Built in Phase 2.5. `planning/03` §4.2 and §5 and `planning/07` §5 patched. *Was:* **The pilot's
   two effort levels** (finding 2).
   - (a) **Recommended: `medium` as the proposed level, `low` one below.** `medium` is Haiku 5.5's and Opus 5.5's
     default (Sonnet 5.5's is `high`); Opus is about two-thirds of line 2 in every scenario (`planning/03` §3.1), so
     effort is the largest cost lever (`planning/03` §4.2); and these are short, rule-by-rule judgments. The pilot
     then shows whether `medium` replies finish inside a `max_tokens` the budget allows. The level is a stated setting
     beside every score.
   - (b) `high` proposed, `medium` below: more thinking and a larger line 2 (by how much, only the pilot would show),
     with no way to see on TREC whether it buys accuracy.
5. **DECIDED 2026-12-06 (his): (a), a small outside review before the lock. Built in Phase 2.5.** `planning/03` §4
   line 7 and `planning/07` §14 patched. *Was:* **A review of the filled `07` before the lock.**
   - (a) **Recommended: yes, by another vendor's model, small**, as Horizon Compact's Phase 3.5 did: the filled `07`,
     the settings file and the pilot's summary, asked what would let a result be bent or a claim overstated. **Capped
     at $0.25 and paid from line 7's room** (the pre-launch review's central $1.00 against its $1.25 cap), with the
     reasoning budget split from the answer and a test call first (`planning/08` §6, the empty-reply lesson). Line 7
     becomes "outside reviews, pre-tag and pre-launch"; its cap is unchanged.
   - (b) No outside review: Claude reviews in a fresh session, and he reads it.
6. **DECIDED 2026-12-06 (his): (a), Horizon Compact's three. Built in Phase 2.5.** `planning/07` §14 patched.
   *Was:* **How the tag is made checkable.**
   - (a) **Recommended:** a committed lock file, then **a tag protection rule** on GitHub so `eval-*` tags cannot be
     moved or deleted, **a copy of the repository at that commit in Software Heritage's public archive**, and **a
     GitHub release** pointing at the tag; every value written to a tag record. All free; each checked live in the
     Phase 2.5 IMPLEMENTATION doc.
   - (b) The lock file and the tag only.
7. **DECIDED 2026-12-06 (his): (a), fetch NIH's file.** *Was:* **The 4 missing test pairs** (finding 8).
   - (a) **Recommended: fetch NIH's `trial_info.json` (1.17 GB)** and read the 4 trials from it, pinned by size, date
     and its first-download SHA-256. Free, and it keeps the test set at NIH's 105 pairs if they are there.
   - (b) Exclude the 4 pairs now, with their judgments, and say so on the methods page.

## Left for the IMPLEMENTATION doc

The export's exact path and tools (Unsloth's GGUF export or llama.cpp's converter at a pinned version; the same path
for both local arms, so Phase 4 uses it on the rented machine), its timebox's start and end, and the `.wslconfig`
line; the open model's tokenizer file and pin; the file layout of the test set, the alignment map and the exclusion
list; the review tool's columns; the sample's seed; the bake-off's patients, seed and measurements; the headroom rule
for the context size; how `trial_info.json` is fetched on request and kept out of CI; the order of his commits.
