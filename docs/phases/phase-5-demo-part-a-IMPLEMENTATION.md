# Phase 5 — The Demo, Part A (the terms, the stories, the snapshot, the hard rules, the sample, the splitter): IMPLEMENTATION

> **CORRECTED 2026-12-27: D2 was wrong.** NLM's condition index hides trials that name a cancer and lets in ones that don't. The condition rule now reads the trial's own title, conditions and keywords, and the draw was corrected: `phase-6.5-trial-finder-IMPLEMENTATION.md` §3 item 1
> and §13.1. Where this doc describes rule 2 or counts what passed, that doc governs.
>
> **Drafted 2026-12-21 ~1:50-2:05 AM (Opus). APPROVED 2026-12-21 ~2:12 AM (his), D1-D8 all as recommended (§19);
> the amendments of §3 are applied at step 0.** **Step 0 [done 2026-12-21 ~9:30 AM]:** the amendment block on the
> scope doc and the planning patches, except `planning/07` §12, which is hashed and is not edited (§3's last
> paragraph). *As drafted:* nothing in it had run. Written
> immediately after Phase 4 closed, from the approved scope doc `phase-5-demo.md` (its findings 1-7, Delivers 1-7 and
> 17, decisions 1-5, its amendment block and "Left for the IMPLEMENTATION docs"); `planning/06` (all of it);
> `planning/02` §2.6 and §5; `planning/05` §3.1, §4.4, §5, §5.1 and §5.3; `planning/07` §12; `planning/04` §3.1-§3.9;
> `planning/03` §2.3, §3.3 and §4; `planning/01` §2, §3, §5 and §6; `planning/09` §4, §6.3 and §10; the Phase 6 scope
> doc (findings 2, 5 and 6, Delivers 1-3, its amendments to this phase); the calendar check; the Phase 4 Part 2
> IMPLEMENTATION doc §10 (the note carried to this phase); `benchmark/results/eval-v1.json`; and the code this part
> builds on (`instrument/sentences.py`, `wording.py`, `fetch.py`, `run/store.py`). Every outside fact below was
> checked live that night unless it says otherwise (§2).
> Each step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.

**The point of this part, in one line:** freeze four made-up stories and a dated snapshot of real recruiting trials,
choose which trials each story is shown by rules in code that no model touches, and cut each chosen trial's criteria
into rules by a splitter that has been scored against a known answer before it touches a story's trial; all of it
free, and all of it fixed before Part B's first model call.

**Why Part B gets its own doc** (the scope doc's decision 2, his, 2026-12-06): Part B's prompts, record schema,
review sheet and cost depend on what this part measures (how many rules the sampled trials hold, what the splitter
cuts, what the stories say), so its doc is written from those facts, immediately before it is built. This doc fixes
what Part B inherits and cannot change: the frozen stories, the snapshot, the sample and the split (§14), and it
carries forward what was measured tonight for Part B's design (§21).

## 1. What this part delivers

Scope Delivers 1-7, and the first half of 17:

- **ClinicalTrials.gov's current terms read by him in a browser** before any trial text is committed, recorded in
  `docs/DATA-LICENSES.md`, with a test that refuses a committed snapshot without that record (§5);
- **four fact sheets**, each fact sourced to NCI's PDQ patient summaries (§6);
- **four stories**, drafted by Claude in a parent's plain register, **read and edited line by line by him**, checked,
  then frozen, hashed and numbered by sentence (§7);
- **the demo's settings**, committed before the snapshot: each story's search term, NLM index term, exact age and the
  sample's seed (§8.1);
- **the snapshot**: one dated, write-once fetch of every recruiting study for each story's condition (§8);
- **the hard rules in code**, with unit tests on real records: age, condition, recruiting at one or more US sites,
  and (D5) criteria the splitter can cut; every trial set aside kept with its reasons (§9);
- **the splitter**, developed on one half of a known-answer set and **scored once on the other half** (§11, §12);
- **the seeded sample** of up to 8 per story (§10), and **each sampled trial's rules as the splitter cut them**, each
  split read against its record (§13);
- **the published figures this part owns** (`planning/07` §12: the selection rule and seed, the counts, the
  set-asides by reason, the splitter's score and failures) (§14);
- **the first half of the plain-English explanation**, `docs/demo-explained.md`: how the demo chooses and splits a
  trial (§15).

**Cost: $0.** No model is called in this part.

## 2. Facts checked live 2026-12-21 (~1:50-2:30 AM)

| Fact | What was found | How |
|---|---|---|
| The API | v2, **version 2.0.5, data timestamp 2026-12-18T10:00:05**; no key needed | `GET /api/v2/version` |
| The terms page | **A script shell to a fetch**: `about-site/terms-conditions`, `about-site/disclaimer`, `data-api/about-api` and `data-api/api` all return the same 272-character body. **It still needs his browser** (scope decision 3) | four fetches |
| One request per condition | `query.cond`, `filter.overallStatus=RECRUITING`, `pageSize=1000`: **neuroblastoma 108, medulloblastoma 40, osteosarcoma 132, acute lymphoblastic leukemia 469** recruiting studies, each in one page (no `nextPageToken`); 721 unique across the four | four requests, 1.5 s apart, saved to the session's scratch only, **not to the repo** |
| What each record carries | `eligibilityCriteria` (one markdown block), `minimumAge` / `maximumAge` (units seen: Years, Months, Weeks, Days, Hours, Minutes), each location's own `status` and `country`, and **NLM's condition index** (`derivedSection.conditionBrowseModule`: `meshes` and `ancestors`) on 712 of 749 | the same responses |
| The criteria's form | **Markdown, nested**: `*` bullets indented under `*` bullets, `o` and `•` sub-bullets, escaped characters (`\[1\]`, `\>`), and headings mid-block ("Tier 2 Specific Inclusion Criteria"); one heading was glued onto the end of the rule before it ("...are NOT eligible for the study General"). Of 721: **622 have exactly one "Inclusion Criteria" and one "Exclusion Criteria" heading**; 34 have neither; 21 only an exclusion heading; 16 only an inclusion heading; 28 repeat one or both (cohorts). 231 have nested bullets. **297 of 721 contain "eligib..."** in the trial's own text (Phase 6 finding 5, now measured) | a script over the responses |
| Length and rule counts | Criteria median 2,906-5,802 characters by condition, longest 19,543 (medulloblastoma 5,802, close to `planning/03` §2.3's 4,851); **bullet lines per trial: median 18-29, 90th percentile 49-79** | the same |
| The hard rules, prototyped on the scratch fetch at the proposed ages (§8.1) | age and a US site recruiting: **neuroblastoma 52, medulloblastoma 23, osteosarcoma 65, ALL 85** pass | a script; *the snapshot's own counts will differ* |
| The search term alone is broad | `query.cond` expands synonyms (good: "Acute Lymphocytic Leukemia", "Osteogenic Sarcoma") and also returns neighbours (an adult glioblastoma study for medulloblastoma, Ewing sarcoma studies for osteosarcoma). **NLM's index names the story's cancer, directly or as an ancestor, on 97 of 108, 37 of 40, 107 of 132 and 349 of 469** | the same |
| NIH's `trial_info.json` | 448,631 trials; **fields: `inclusion_criteria` and `exclusion_criteria` as two separate texts** (paragraphs split by blank lines), plus title, phase, diseases, drugs, summary. **No combined block, no ages, no dates.** NIH's own code (`TrialGPT.py`, `parse_criteria`) only numbers paragraphs of already-separated text; it does not separate inclusion from exclusion | the local pinned copy (Phase 2) and the pinned `TrialGPT.py` |
| **NIH's split against today's text** | **252 of the 749 fetched studies are in NIH's file; in 147 of them, every one of NIH's criterion paragraphs is found word for word in today's block** (whitespace, bullets and escapes normalized; NIH's own skip rule applied). Median share found: 100% | a script over the scratch fetch and the pinned file |
| NCI's PDQ patient summaries | all four answer at their pages (HTTP 200): childhood ALL, childhood CNS embryonal tumors (medulloblastoma), osteosarcoma, neuroblastoma; and NCI's reuse policy page | four fetches |
| Sonnet 5.5 on the benchmark (the demo's model) | **"not enough information" recall 43.8%** (120 of 274; 95% 35.3-52.1). Of the 105 times it gave a reassuring label ("not excluded" or "included") where the physicians said "not enough information", **44 cited no sentence and 61 cited one** | `eval-v1.json`, and the committed replies read through the frozen assembly (`eval-v1-sonnet`), counted, nothing written |
| The local-model bar (`planning/07` §12) | open base minus Sonnet **-18.8 points** (563 vs 742 of 959); the bar needs the lower end above -3 | `eval-v1.json` |
| The repo root | **15 entries of the cap's 16** | `make root-check` |
| CI's inputs | CI fetches only the label file and `retrieved_trials.json`; **not Punkt and not NIH's trial file** | `.github/workflows/ci.yml` |

## 3. What writing this doc found, and the amendments

**The scope doc was written 2026-12-06, from the plan alone.** Phase 4 ran in its place in the calendar, and none of
Part A began in the weeks the calendar check gave it (week 1-2: "the terms, the fact sheets ... the stories drafted
and edited by him, the snapshot, the hard rules, the splitter"). So this doc reviewed the scope doc against
everything since. **Most of it stands.** What changes, each applied at step 0 as a dated amendment block on the scope
doc (and the planning patches named), on his approval:

1. **The calendar** (§16). Part A was meant to run in the benchmark's waits; there are no waits left. Every Phase 5
   day is now on the path to v1.0, and Phases 6 and 7 follow it. D8.

2. **The splitter's known answer** (scope finding 5 and Delivers 7). The scope doc planned to score the splitter on
   "NIH's own text, never on a re-fetched record compared with NIH's split", because a trial's text may have changed.
   Tonight's measurement answers that concern directly: **147 current records hold every NIH paragraph word for word.**
   On those, NIH's inclusion/exclusion assignment is a known answer for today's markdown, the form the splitter must
   actually cut. NIH's text rejoined and re-split would test only NIH's old plain format, which no story's trial is
   in. **Proposed: score on the 147-style set, halved by seed, the splitter tuned on one half and scored once on the
   other** (§12). D1.

3. **The condition rule was never defined.** `planning/02` §2.6 lists "condition" as a hard rule; the search term
   alone returns neighbours (§2). **Proposed: NLM's own index decides** (the study's condition MeSH terms or their
   ancestors name the story's cancer), a rule no model and no reading of ours is in. D2.

4. **What one "rule" is.** A third of the blocks nest bullets: "Bone marrow function (within 72 hours prior to
   randomisation):" over three counts. The scope doc's "numbered rules" did not say whether that is one rule or
   three. **Proposed: three, each carrying the line above it as its lead-in**, shown together on the card in the
   trial's words (§11.2). D3.

5. **Group headings are not all groups.** Headings mid-block are of two kinds: cohort headings ("Stratum 2",
   "Cohort B", "Part 2 - CLOSED") and topic headings ("Disease specific", "Organ function"). `planning/06` §7's example
   card says "This rule is for the trial's relapsed-disease group", which is an interpretation code cannot make
   reliably. **Proposed: the card quotes the heading as written** ("Listed under: ..."), never says what group it is.
   A patch to `planning/06` §7's example and a note to Phase 6's Delivers 3. D4.

6. **Some blocks cannot be split without guessing.** 55 of 721 (7.6%) have no inclusion heading before rules (34 with
   no headings at all, 21 with only "Exclusion Criteria"). The text before the exclusion heading is *probably*
   inclusion; the rule is never to guess (`planning/02` §2.6 step 4). **Proposed: a fourth hard rule, applied before
   the sample: a trial whose rules the published splitter cannot place is set aside, with that reason shown**, so
   every trial a story is shown is read rule by rule. D5.

7. **NIH's consent sentence would put words in a parent's mouth.** NIH's pipeline appends "The patient will provide
   informed consent, and will comply with the trial protocol without any practical issues." to every note (the
   benchmark keeps it, `benchmark/prompts/matching-v1/consent.txt`). In a made-up story it is a fact no parent wrote,
   and it would turn every consent rule into "doesn't seem to stand in the way". **Proposed: the stories carry no
   such sentence**; consent rules then read as "the story doesn't say; ask the care team", which is true. D6.

8. **The fifth story.** The 12/17 re-plan decided four stories (his). The scope doc still says the fifth is "proposed
   in the IMPLEMENTATION doc and chosen by him". **Proposed: four, no fifth**, and the line closed. D7.

9. **The local model's demo bar is settled** (Delivers 16): -18.8 points against a -3 bar (§2). Nothing is built;
   the scope doc's Delivers 16 is marked closed by its rule. No decision.

10. **The evidence rule catches about two in five, not all** (§2; Part B's, carried in §21). Measured on adult notes,
    Sonnet cited a sentence on 61 of the 105 reassuring labels the physicians called "not enough information", so the
    "cites at least one story sentence" check passes them. The check stays (it catches the other 44); his read of the
    explanations is the backstop, which means Part B's review sheet must put the cited sentences beside each
    explanation. Nothing in Part A changes; recorded so Part B's doc starts from it. No decision here.

11. **Small things the scope doc did not say:** where the demo lives (§4, one root entry, which reaches the cap); that
    the stories' ages are fixed in a committed file before the snapshot (§8.1), so no age can be chosen after seeing
    which trials pass; and that CI has no Punkt and no NIH file, so what CI checks is the committed outputs (§4.3).

**Planning patches on approval** (dated, each noted in its status line): `planning/06` §7 (D4's card example) and
§6.1 (four stories, D7); `planning/02` §2.6 steps 2 and 4 (D2's condition rule, D5's fourth rule, D3's lead-ins);
`planning/04` §3.3 (D1's known answer); ~~`planning/07` §12's splitter line (the held-out half)~~. The Phase 6 scope doc
gets an amendment line (D4, and D5's set-aside reason on the story page).

*Corrected at step 0, 2026-12-21:* **`planning/07` is not patched.** It is one of the files `benchmark/lock.json`
hashes, so any edit fails `make lock-check` and closes the official gate; `benchmark/deviations-eval-v1.md` records
that `07` "is never edited again". Its splitter line, "its score against NIH's split trials (`04` §3.3)", stays true
under D1, and the held-out half is recorded in `04` §3.3, which it points to. **[done 2026-12-21]:** the scope doc's
amendment block; `planning/06` §6.1 and §7; `planning/02` §2.6 steps 2 and 4; `planning/04` §3.3; the Phase 6 scope
doc's amendment; each with its status line.

## 4. Where things live

### 4.1 Data: `demo/` (the root's sixteenth entry, at the cap)

```
demo/
  settings.toml            the stories' search terms, index terms, ages; the seeds (§8.1). Committed before the snapshot
  stories/<id>/facts.md    the fact sheet (§6)
  stories/<id>/story-v1.txt          the story as he approved it (§7)
  stories/<id>/story-v1.json         frozen: text, SHA-256, numbered sentences, Punkt's SHA-256 (write-once)
  snapshot/<date>/         raw API responses as served, the request of each, version.json, SHA256SUMS (write-once)
  selection/<id>.json      every fetched study: passed, or set aside with every reason; US sites; counts
  splitter/known-answer.json   NIH's paragraphs for the known-answer set, and trial_info.json's SHA-256 (§12.1)
  splitter/draw.json       the dev and test halves, by seed
  splitter/lock-v1.json    splitter.py's SHA-256, written before the test half is scored
  splitter/score-test-v1.json  the one scoring (write-once); score-dev.json as development goes
  sample/<id>.json         the passed trials, each one's draw value, the sampled ones
  split/<NCT ID>.json      each sampled trial's units (§11.3)
  split-read.md            Claude's read of each sampled trial's split against its record (§13)
```

The root goes from 15 to 16 entries, the cap. Nothing else is planned at the root before v1.0; anything that would
need a seventeenth goes inside an existing folder, or the cap is raised by his decision with a reason.

### 4.2 Code: `src/nightingale_coxcomb/demo/`

`settings.py`, `ctgov.py` (the fetch), `hard_rules.py`, `splitter.py`, `splitter_score.py`, `sample.py`,
`stories.py` (freeze and number), and a command, `python -m nightingale_coxcomb.demo <command>`. **Standard library
only**, except `stories.py`, which imports `instrument/sentences.py` read-only (Punkt) for the freeze. Nothing in
`instrument/` changes, so `lock-check` stays green. Tests in `tests/demo/`, with real records from the snapshot as
fixtures once the terms allow them.

### 4.3 What CI checks

CI has neither Punkt nor NIH's file, so **every derived file is committed, and CI recomputes what it can from
committed files alone**: `make demo-check` (inside `make check`) rebuilds `selection/`, `sample/`, `split/` and the
current splitter score from the snapshot, the settings and `known-answer.json`, and fails on any byte that differs;
checks each story's JSON against its `.txt` (hash, and the sentences joined back to the text); and runs the word
check over the stories. The two local-only steps (numbering with Punkt, extracting NIH's paragraphs) get their own
`*-check` targets outside `check`, as `count-local-check` is.

## 5. ClinicalTrials.gov's terms (step 1, his browser)

- **He opens** `https://clinicaltrials.gov/about-site/terms-conditions` (and the disclaimer and the API's "about"
  page if the terms point to them) in a browser, and reads for four things: may the records be republished (on a
  site and in a public repo), and on what conditions; the attribution wording; contact details in records; any stated
  request rate. **He pastes the relevant paragraphs into the session** with the page's date if it shows one; Claude
  records them, quoted, in `docs/DATA-LICENSES.md` with the date read, and updates the table's ClinicalTrials.gov row.
- **If the terms allow it** (expected for a US government registry; `planning/01` §3's archived terms asked for
  attribution and no marketing use of emails): proceed. The site will attribute ClinicalTrials.gov, link every trial
  by NCT ID, show the snapshot date, and show no contact emails or phone numbers (the records carry them; the site
  never shows them; Phase 6's test).
- **If they forbid redistribution:** stop before any fetch is committed, and re-plan with him: the scope doc's named
  fallback (the records hold positions into the text, not the text; the site links instead), which is a Phase 6
  redesign.
- **The guard:** a test fails if any file exists under `demo/snapshot/` and `DATA-LICENSES.md` has no dated
  ClinicalTrials.gov terms entry. It makes "read before the first commit of trial text" a check, not a promise.
- **The rate:** the whole snapshot is four requests (§2), each at least 1 second apart, with back-off on HTTP 429
  (wait 10 s, then 30 s, then stop). The fetch has a fixed `User-Agent` naming the project's repository, no personal
  detail.

## 6. The fact sheets (step 2, Claude; his read)

One file per story, `demo/stories/<id>/facts.md`, in fields, not prose:

| Field | Example of what goes in it |
|---|---|
| Age (years and months), sex, first name | 4 years 5 months |
| Region | "the Midwest" (no state finer than a region, `planning/06` §6.2) |
| Diagnosis, as a parent would name it, and as the care team would | "leukemia, the ALL kind" / B-cell acute lymphoblastic leukemia |
| How it was found | the first signs, what tests, roughly when |
| Treatment so far and roughly when | phases, surgery, radiation, transplant, by month |
| Major events | relapse, a hospital stay, a complication |
| Day to day now | school, energy, eating, mood |
| What a parent would know | the names of the phases, the port, "the MRI was clear" |
| What a parent would not know | lab values, exact doses, staging details beyond what the team said aloud |
| Invented texture | a sibling, a pet, a hobby; **generic, marked "invented"** |
| Sources | each clinical fact's PDQ page, section and access date |

**The four, from `planning/06` §6.1:**

| id | Cancer | Age (proposed) | Point in treatment |
|---|---|---|---|
| `all` | acute lymphoblastic leukemia | 4 years 5 months | newly diagnosed, in the first month of treatment |
| `medullo` | medulloblastoma | 9 years 2 months | after surgery, before or starting radiation |
| `osteo` | osteosarcoma | 15 years 7 months | in treatment (chemotherapy after surgery) |
| `nb` | neuroblastoma | 6 years 10 months | relapsed, after first-line treatment for high-risk disease |

The ages sit away from the common limits (1, 2, 18, 21 years) so that no story's sample turns on a unit question; the
hard rules are tested at the limits anyway (§9.1).

**Rules for the sheet:** every clinical fact is traced to a PDQ patient summary (`planning/06` §6.2; NCI's reuse
policy allows it with credit); nothing from a case report, news story, fundraising page or social media about a real
child (`planning/04` §3.6); Claude reads no real child's story while drafting. **A fresh Opus session checks each
clinical fact against its cited PDQ section** and records a line per fact (found / not found), so a sheet is not only
Claude's own word.

**Step 2, as drafted 2026-12-21 ~12:15 PM** (`demo/stories/<id>/facts.md`, four sheets; awaiting the fresh-session
check, then his read). **Found while drafting:** NCI's neuroblastoma patient information is **no longer a PDQ
summary**: `cancer.gov/types/neuroblastoma/patient/neuroblastoma-treatment-pdq` now redirects to a general
"Neuroblastoma Treatment" page (`/types/neuroblastoma/treatment`), and the patient information is nine separate NCI
pages (symptoms, diagnosis, stages and risk groups, treatment by risk group among them), all updated October 23, 2024,
none labeled PDQ; the sheet cites five. **Source-checked 2026-12-21 by a fresh subagent** (`demo/stories/source-check.md`):
no fact NOT FOUND, every page date matched, ten rows corrected as it proposed. The `nb` sheet
cites those pages; the PDQ health professional summary is not used, because the rule is patient-education sources
(`planning/06` §6.2). The other three are PDQ patient summaries (ALL updated April 15, 2025; medulloblastoma December
2, 2024; osteosarcoma February 25, 2025). **What the sources do not state is never made a clinical fact:** phase
lengths, intervals between treatments, a named chemotherapy combination, a port, a shunt and the number of
transplants are absent or marked *story choice* on each sheet. The facts are restated, never copied, so no NCI text
is reused; the credit line becomes "NCI's patient information (PDQ summaries and NCI patient pages)".

## 7. The stories (step 3, Claude drafts; he edits every line; then frozen)

### 7.1 The draft

From the fact sheet alone, by Claude, in a parent's plain voice (scope decision 1): **first person, a parent
speaking**, about 150-250 words, 10-16 sentences; the details a parent knows; no lab values. Written to read
naturally: varied sentence length, concrete details, no list-like rhythm, no summing-up last line. **What a story never
holds:** any word on `planning/06` §4.1's list ("hope", "fight", "beat" and the rest, which a parent might naturally
say: here they are not used); any surname, town, school, hospital or doctor's name; any detail not on the fact sheet.

### 7.2 His edit

He reads each draft line by line and edits it (in the file, or by telling Claude the change). **Medical wording is
flagged** with a neutral alternative as he goes (`CLAUDE.md`). Each story is approved by him on its own, by name.
*The story is Claude's prose shown to families at his request (scope decision 1); the about page will say how the
stories were made, in his words (Phase 6).*

### 7.3 The checks, then the freeze

- **The word check** (`wording.check`, voice `own`) over each story: clean, or the story is reworded before freezing.
  An `allow` line is not used for a story.
- **The real-child check:** every detail is on the fact sheet, every clinical fact sourced, every texture detail
  marked invented and generic; the first name is a common one. Recorded per story.
- **The freeze** (`demo story-freeze <id>`): writes `story-v1.json` once, holding the text, its SHA-256, the
  sentences numbered from 0 by the pinned Punkt (`instrument/sentences.py`, the splitter that numbers the benchmark's
  TREC notes; scope finding 6), **with no consent sentence (D6)**, and the SHA-256 of the Punkt zip it used. A changed
  story is `story-v2`, a new file; every later record names the version it read.
- **Claude reads the numbered sentences back** before he approves the freeze: a sentence Punkt cut in the wrong place
  (after "Dr." or "a.m.") is fixed by rewording the story, never by editing the numbering.

## 8. The snapshot (step 5)

### 8.1 The settings, committed first

`demo/settings.toml`: per story, the `query.cond` term, the NLM index term (D2: "Neuroblastoma", "Medulloblastoma",
"Osteosarcoma", "Precursor Cell Lymphoblastic Leukemia-Lymphoma"), the age in years and months, and the region; one
seed for the sample (`20261221`) and one for the splitter's halves (`20261222`). **Committed before the fetch**, so
neither an age nor a seed is chosen after the trials are seen.

### 8.2 The fetch

`demo snapshot`: for each story, `GET /api/v2/studies?query.cond=<term>&filter.overallStatus=RECRUITING&pageSize=1000
&countTotal=true`, following `nextPageToken` if one appears; then `GET /api/v2/version`. **No age or location filter
in the query**: those are the hard rules' job, so every set-aside has a recorded reason. Each response is saved as
served, write-once (`run/store.write_once`), beside a file with its exact URL, the UTC time and the HTTP status;
`version.json` holds the API version and data timestamp; `SHA256SUMS` covers all. One snapshot, one date, for all four
stories. *Expected size:* about 14 MB of JSON (a few MB in git's compressed store). The snapshot is never re-fetched
in place; a rebuild (Part B's second Sonnet build, if a snapshot change needs one) is a new dated folder.

**The full-search link** for each story page (`planning/02` §2.6 step 3): the site's own search for the same term and
status, its URL form checked by him in the browser at step 1, and recorded with the count it showed. The page says
"8 of the N recruiting studies that passed these checks", where N is this snapshot's count, and the link shows today's
list, which the page says may differ.

**[done 2026-12-21 ~9:28 AM, step 1]** The form, checked by him in his browser:
`https://clinicaltrials.gov/search?cond=<term>&aggFilters=status:rec` (the term URL-encoded, e.g.
`cond=acute%20lymphoblastic%20leukemia`). Each page read "Viewing 1-10 out of N studies for: <term> | Recruiting
studies", and **N matched the API's `countTotal` of the night before exactly: neuroblastoma 108, medulloblastoma 40,
osteosarcoma 132, acute lymphoblastic leukemia 469**, so the site's search and the snapshot's query are the same query.
The snapshot's own counts are the ones the page shows; these are recorded only as the check.

## 9. The hard rules (step 4 code, step 5 run)

### 9.1 The four rules, in order, every failing reason recorded

1. **Age.** The story's age, in **completed units of each limit's own unit** (a child of 4 years 5 months is 4 in
   years and 53 in months; weeks, days and smaller units are counted on the calendar from a fixed reference birth date), must be at
   least `minimumAge` and at most `maximumAge`; a missing limit is no limit. "18 Years" as a maximum therefore admits
   any 18-year-old, as the registry's convention reads. Unit tests at every boundary and in every unit seen (Years,
   Months, Weeks, Days, Hours, Minutes), and a refusal on any age string not of the form `<number> <unit>`.
2. **Condition (D2).** The story's NLM index term is among the study's `conditionBrowseModule` `meshes` or
   `ancestors`. A study with no index at all is set aside with that reason ("not indexed by condition").
3. **A US site recruiting** (`planning/08` M9). At least one location with `country` "United States" and its own
   `status` "RECRUITING". Location is shown (every US site, its city, state and status), never used to set a trial
   aside otherwise.
4. **The rules can be placed (D5).** The published splitter (version-locked, §12) places every rule in inclusion or
   exclusion without a failure (§11.4). Applied last, so its count is visible apart from the other three.

Every study fetched appears in `selection/<id>.json`: passed, or set aside **with every rule it fails**, in plain
words the site can show ("open to ages 12 to 39"; "no US site is recruiting"; "its conditions, as ClinicalTrials.gov
indexes them, don't include neuroblastoma"; "its rules aren't separated into the trial's own inclusion and exclusion
lists, so this site can't read it rule by rule"). **No trial is dropped silently, and none is chosen by a model.**

### 9.2 Tests on real records

Fixtures cut from the snapshot (one record per case): each age unit, a missing maximum, a boundary on each side,
"N/A", a record with no condition index, an index term reached only by ancestor, a study recruiting abroad with US
sites "NOT_YET_RECRUITING", a study with one recruiting US site among many closed ones. Each fixture names its NCT ID.

## 10. The sample (step 7)

**Rule:** for each story, every trial that passed the four rules gets a draw value, the SHA-256 of
`"<seed>:<story id>:<NCT ID>"`; the **8 lowest are shown** (all of them if fewer than 8 passed). The order shown on
the site is by NCT ID (Phase 6 decision 2), not by draw. Written to `sample/<id>.json` with every passed trial's draw
value, so anyone can recompute it with one line of code. *Why not Python's `random`:* its output for a given seed is
not promised across versions; a hash is.

The sample is drawn **after** the splitter is locked (D5's rule uses it), from the snapshot as committed.

## 11. The splitter (step 4 code; step 6 development)

### 11.1 What it takes and gives

It takes one `eligibilityCriteria` block and returns its **units**, in the block's order, which together cover every
non-blank character of the block exactly once (a property test over all 721 records: nothing the trial says is ever
lost, `planning/08` H1).

### 11.2 The kinds of unit

- **Section heading:** a line naming "Inclusion Criteria" or "Exclusion Criteria" (any case, bold or not, with or
  without a prefix such as "Stratum 1" or "Key"). It sets the section for what follows. With a prefix, the prefix
  also opens a heading (below).
- **Heading:** a short line that is not a bullet, ends without a sentence's full stop, and is followed by rules (for
  example "Tier 2 Specific Inclusion Criteria", "Cohort B:", "Organ function"). Headings stack until the next heading at
  the same or a shallower level, or the next section heading. **Every enclosing heading is kept, quoted, on each rule
  (D4).**
- **Lead-in:** a bullet or line that has bullets nested under it ("Bone marrow function (within 72 hours prior to
  randomisation):"). Not judged; **carried on each rule under it, and shown with it** (D3).
- **Rule:** a bullet with nothing nested under it, or a paragraph that is not a heading or a lead-in; continuation lines
  belong to the bullet above them. **Every rule is judged in Part B, and every rule is shown.**

Each unit records: its kind, its position (1, 2, 3 ... in the block's order; Phase 5's amendment, Phase 6 decision 2),
its **section**, its headings, its lead-ins, the exact slice of the block it came from (start and end offsets, and the
text as served), and the text with markdown's escapes removed (`\[` to `[`, `\>` to `>`), which is how the site shows
it. A unit is always a slice of the record, so the site can show nothing that is not the trial's own text.

### 11.3 The output for a sampled trial

`split/<NCT ID>.json`: the NCT ID, the snapshot date, the splitter's version and SHA-256, and the units. Part B adds the
judgments and explanations beside these, never inside them.

### 11.4 Failures (logged, shown, never guessed)

- **Unplaced rules:** any rule before the first section heading (this is what D5's fourth hard rule reads).
- **A section heading inside a rule's text** (the glued-heading case, "...for the study General"): detected where a
  rule's text ends with a known heading word after a sentence's end; the rule is split at that point only if the
  heading is a section heading, and otherwise the case is logged for the read in §13.
- **An empty section** (a heading with no rules under it before the next): logged, not a failure.

Counts of each, over the whole snapshot, are published (§14).

**As built (step 4b, 2026-12-21).** Section headings are read more widely than "ends with": with words after the phrase
("Exclusion Criteria for all strata:"), on one line with a rule, glued mid-line, "Non-Inclusion Criteria" (exclusion),
"Criteria for exclusion:". **Added at the Opus review: a line that only mentions a list never moves the rules after it.**
"Absence of any exclusion criteria" inside an inclusion list is a rule (as first built it was read as a heading, and put
every rule after it on the wrong list with no failure logged). A line that **opens** a list and names the other one, or
both, without being a readable heading ("Patients will be excluded if:") leaves what follows unplaced, so rule 4 sets the
trial aside. Rule 4 also fails a block with no rule at all.

## 12. The splitter's score (step 6)

### 12.1 The known answer (D1)

**The set:** every study in the snapshot that is in NIH's `trial_info.json` and whose NIH paragraphs are **all** found
word for word in today's block (after normalizing whitespace, bullet marks and markdown escapes on both sides; NIH's
own skip rule applied: paragraphs under 5 characters, and those containing "inclusion criteria" or "exclusion
criteria", are not criteria). About 147 by tonight's count. `demo splitter-known-answer` (local only; it reads the
1.17 GB file) writes `splitter/known-answer.json`: per study, NIH's paragraphs with their side (inclusion or
exclusion), and the file's SHA-256. NIH's file is public domain (`DATA-LICENSES.md`), so the extract is committed and
CI can recompute the score from it.

**The halves:** by draw value (the SHA-256 of `"<splitter seed>:<NCT ID>"`), the lower half is **dev**, the upper
**test**, written to `splitter/draw.json` before the splitter is written. The dev half is read freely during
development; **the test half is not opened** until the splitter is locked.

### 12.2 What is scored, fixed now

For each NIH paragraph in a study, its position in today's block is found, and the units it overlaps are read.

- **The score: section agreement**, the share of NIH paragraphs whose every overlapping unit is in the same section as
  NIH put it. This is the error that reverses a rule's meaning (`planning/04` §3.3). Reported with its count, a 95%
  Wilson interval (descriptive; paragraphs within a trial are not independent, and the page says so), and per trial
  (the share of trials with every paragraph agreeing).
- **Descriptive, beside it:** boundary agreement (the share of NIH paragraphs that are exactly one unit, or exactly one
  lead-in with its rules); trials set aside by the fourth hard rule; each failure kind's count.

### 12.3 The one scoring

When development on the dev half is done: `splitter/lock-v1.json` records `splitter.py`'s SHA-256 (his commit),
then `demo splitter-score --test` writes `score-test-v1.json` once. **That first score is the published one.** If
section agreement on the test half is below 98%, or any disagreement on reading is a splitter defect, the splitter
goes back to development **on the dev half**, a `v2` is locked and scored, and both scores are published, the first
never replaced. Every test-half disagreement is read and named in the record either way.

**As built (step 4b, 2026-12-21, two changes at the Opus review).** (1) **Headings count in the score**, as §12.2's
"every overlapping unit" says. The step's prompt had narrowed it to rules and lead-ins, which scored every heading NIH
keeps as a paragraph ("Organ function:") as a disagreement; headings are about 2% of units, enough by themselves to
miss the 98% line. Found before any known answer was extracted. A disagreement is now `wrong_section` (the other list:
the meaning reversed) or `unplaced` (no list: rule 4 sets the trial aside). (2) **The lock names the yardstick too**:
`known_answer.py`, `splitter_score.py`, `known-answer.json` and `draw.json`, each committed before the lock, as the
benchmark's own lock covers its scorer; `--test` refuses if any has changed.
**Disclosed:** the splitter was designed on 100 records fetched to scratch (95 unique), read by Claude; some may fall in
the test half. No NIH text and no comparison was seen. **And the order differs from §12.1**, which has the halves drawn
before the splitter is written: v1 was written at step 4, before the snapshot the draw needs. The draw's seed was
committed first (`1611617`), and no test-half score can exist before the lock. The published record says both.

**As built (step 6, 2026-12-22, the dev half).** The known answer holds **134** studies and 2,799 paragraphs (237 of the
721 are in NIH's file; the "about 147" above was a scratch count, before this rule was in code); 67 dev, 67
test. **Dev: 1,264 of 1,385 paragraphs agree, 91.3%** (95% 89.7% to 92.6%), in 58 of 67 trials; the same before and
after development. All 121 disagreements were traced, and **none is a rule the splitter put on the wrong list**:

| Paragraphs | Trials | What it is |
|---|---|---|
| 46 `wrong_section` | 5 | **NIH's file contradicts the trial's own heading.** 40 are in two two-stage trials (NCT04318678, NCT04897321), where NIH's file keeps the second inclusion list under exclusion; 4 in NCT05272371; one each in NCT05054257 (the word "General" before "Exclusion Criteria") and NCT05192980 ("Non-Inclusion Criteria" kept as inclusion). Checked by code: the record heading above every one of the 46 names the list we gave it |
| 75 `unplaced` | 4 | **The record has no inclusion or exclusion heading.** NIH's file calls it all inclusion; the splitter refuses, and rule 4 sets the trial aside (§11.4). In NCT01804634 that includes a list the record itself calls "Criteria for recipient ineligibility" |

**What development changed** (reading dev-half trials, and NCT04055220, a step-4 design record in neither half): context
only. No character of any of the 721 records moved to another list, and 682 are placeable, as before. "2." is read
beside "1." however far in it starts (NCT04329728's age rule was a lead-in, so it would not have been judged); a colon
heading ends at a later paragraph, or where the numbering before it goes on; bullets after a numbered colon item are
under it until its next number; after a bulleted one, **only the first** is, and the item is logged as **`open_list`**, a
new failure kind that sets nothing aside; an item inside a line ("T-cell All • Relapsed ..."; "I-1. ... I-2. ...") is its
own rule; a footnote does not replace a heading; an age on a line of its own is a rule. **Not fixable from the text:** a
heading with no colon stays over everything to the next heading (NCT02508038, "Solid Tumor" over "Life expectancy"),
since nothing in the record says where it ends; step 7's read names these in the sampled trials.

**The 98% trigger, replaced (his, 2026-12-22 ~9:27 AM, after the dev score and before the lock or any test-half
score).** §12.3 sent the splitter back whenever the score is under
98%. Dev shows the score can be 91% with no splitter error, so the trigger could demand a v2 with nothing to fix.
**In its place:** the score stays exactly as defined and is published first; each test-half disagreement is named as the
splitter's error, NIH's file contradicting the record, or a record with no heading, each listed with its trial; and
**any** splitter error, not a percentage, sends it back for a v2. The published record says the rule changed after the dev half was seen.

**The test half, scored once (v1, 2026-12-22 ~11:02 AM, lock committed first in `c81ca93`): 1,375 of 1,414 paragraphs
agree, 97.2%** (95% 96.3% to 98.0%), in 64 of 67 trials. This is the published first score. All 39 disagreements read:

| Paragraphs | Trial | Whose |
|---|---|---|
| 19 `unplaced` | NCT01137643 | No inclusion or exclusion heading in the record; refused, set aside by rule 4 |
| 17 `wrong_section` | NCT01790152 | **NIH's file.** The record has one heading, "Inclusion Criteria:"; NIH's file cuts at the words "are not exclusion criteria for P9754 survivors" inside an inclusion rule, and calls the rest exclusion |
| 2 `unplaced` | NCT03721068 | Two paragraphs above the record's first heading; refused, so rule 4 sets the trial aside |
| 1 `wrong_section` | NCT03721068 | **The splitter's error.** "Exclusion Criteria for the Study Subjects meeting any of the following exclusion criteria will not be able to participate ..." is a heading run into a sentence. It was read as a rule, so it and the four exclusion rules under it ("Pregnant or breastfeeding" among them) stayed on the inclusion list, with nothing logged |

**The score understates that error:** NIH's file dropped the four rules, so one paragraph is counted where five units are
wrong. Rule 4 set this trial aside for its first two paragraphs, not for the error. **Looked for across the snapshot by
code** (lines that open by naming the other list and are not read as its heading): one more trial, NCT06735495,
"Exclusion Criteria：(If meet any ...", whose colon is the full-width character. Neither trial passed the four rules. The
search finds only headings at a line's start.

**So the splitter goes back for a v2** (the rule above). Its fix is general and tested on invented lines: a line that
opens with a list's name and is not a heading we can read must not leave the rules after it on the other list. Both
scores are published. **v2's test-half score is not independent of this finding**, and the record will say so.

**v2, built 2026-12-22 (before its lock).** Looking for more of the same outside the test half found a third shape,
NCT07695012, where the heading is stuck to the end of a rule after a section number ("... sterilised) 4.3 Exclusion
Criteria"). Three changes: a line at the margin that opens with a list's name and is not a readable heading leaves what
follows **unplaced** when it names the other list, so rule 4 sets the trial aside; full-width punctuation is read as
plain; a numbered heading at a rule's end is cut off. Against v1, five of the 721 records changed lists: the test half's
NCT03721068 is now refused rather than guessed; NCT06735495, NCT07695012, NCT06686108 and NCT07297576 (neither half)
are now read correctly. 685 are placeable (682 before). Dev is the same, 1,264 of 1,385. **The scoring code, the known
answer and the draw are the ones v1's lock names.** `lock-v1.json` and `score-test-v1.json` stay; `demo check` holds them to
each other, and `summary.json` publishes both versions' scores. v1's score is committed together with v2's code (his
call: fewer commits); v1 itself, and its lock, are in `c81ca93`, so its score can be rebuilt there.

**v2's test half, scored once (2026-12-22, lock written from `6fa91f5`): 1,375 of 1,414, 97.2%**, the same count as v1
and the same 39 paragraphs. One changed kind: NCT03721068's missed heading is now `unplaced`, not `wrong_section`. So
the 39 are 22 refused (19 under no heading at all, 3 in NCT03721068, which rule 4 sets aside) and 17 that are NIH's file
against the record (NCT01790152). **No rule in the test half is on the wrong list by the splitter's doing, so there is no
v3.** The equal score is the point made above: this measure cannot tell a refused rule from a reversed one, so the kinds
are published beside it. The same trials pass selection as under v1: 63 / 19 / 40 / 50.
**What is not shown by this:** NIH's file covers 237 of the 721 records and 134 were usable, so a heading missed in some
other way could still sit in a trial outside them; step 7's read of every sampled trial is the check on the ones shown.

## 13. The split of the sampled trials, read (step 7)

After the sample is drawn, `demo split` writes `split/<NCT ID>.json` for each sampled trial (up to 32). **Claude reads
every one against its record** and writes `split-read.md`: per trial, the unit count, anything misplaced, any heading
read as a rule or a rule as a heading, any lead-in misplaced. **A defect found is fixed in the splitter**, never by
hand-editing a split file: a new version, locked and scored on the test half as §12.3 says, and everything downstream
re-run (the fourth hard rule and therefore the sample can move by a trial; recorded). *Estimated, not measured:* 600 to
900 rules across the 32 trials (§2's bullet-line counts).

**As built (step 7, 2026-12-22, the first read, under v2).** The sample is 32 different trials, 8 a story, none shared
between stories; v2 cut them into 870 rules and 119 lead-ins. Claude read every unit beside the record's own lines.
**No rule was on the wrong list.** The errors were in what a rule carries with it, and in what counts as a rule:

| Trial | Story | The splitter's error |
|---|---|---|
| NCT04696029 | medullo | The three rules of "Cohort 2- Molecular Very High Risk" carried a lead-in ending "Cohort 1- Molecular High Risk:", and the Cohort 2 line was itself a rule |
| NCT06465199 | nb | One lead-in, ending "NB participants with active disease need to meet the following criteria:", was carried by the rules for ETMR/ATRT, DIPG and Ewing sarcoma/osteosarcoma too |
| NCT07390539 | medullo | The rules for "--Non-measurable disease" were under "--Measurable disease"; the last word of an item ("discretion.") was a rule |
| NCT07932808 | nb | Exclusions 1 and 2 (under 1 year of age; progressive disease) were a lead-in over exclusions 3 to 7, so they would not have been judged |
| NCT05096481, NCT06172296, NCT07477457, NCT06465199 | medullo, nb, osteo, nb | A line ending in a colon was a rule of its own, apart from the list or paragraph it introduces ("Normal ECHO defined as:"); logged as `open_list` |

**So there is a v3** (any splitter error sends it back, §12.3's step 6 note). A line that opens a group inside an item
is its own lead-in, for that group only; numbers that go on from an item's own are beside it; a numbered item ending in
a colon leads a list numbered in another style, or the one paragraph after it; a word cut onto the next line rejoins
its item. **Against v2, over the 721 records: no character changed lists, the same 685 are placeable, 76 records changed**,
and Claude read the change in each. `open_list` is logged 157 times (226 before). Dev is the same, 1,264 of 1,385.

**A hole found on invented blocks, not in any record, and closed:** a line such as "Exclusion:" set in under an item was
taken as the item's own words, so what followed stayed on the inclusion list with nothing logged. v2 had it too. Now
such a line, however far in, leaves what follows unplaced. Checked on 240,000 random blocks and the 721 records: none
breaks it.

**Disclosed:** none of the seven trials with an error is in either half of the known answer. Reading the 76 changed
records did show changed lines from three test-half trials (NCT04308330, NCT04807881, NCT05800210) and one dev-half
trial (NCT01371630), so v3's test score, like v2's, is not independent.

**v3, locked and scored once (2026-12-22 ~4:55 PM, lock written from `10b294c`): 1,375 of 1,414, 97.2%**, with exactly
v2's 39 disagreements (§12.3), none the splitter's error. The same trials pass (63 / 19 / 40 / 50) and the sample is the
same 32. The seven changed splits were read again and are right, so there is no v4. Now 861 rules and 140 lead-ins;
per trial, `demo/split-read.md`. **The score is the same for v2 and v3 because it only checks which list a rule is on**;
what v3 fixes, it cannot see.

**Not fixable from the text, so left as the record has it:** a group's name with no colon at the end of the rule before
it, and "Age" over every rule (NCT07932808); bullets set in under the wrong item (NCT07698899); several rules run
together in one line (NCT05857969, NCT07477457, and 1 and 2 in NCT07932808); a rule cut short (NCT07357519).

## 14. What this part publishes (its share of `planning/07` §12)

In `demo/summary.json` (schema-versioned, Phase 6 Delivers 2) and a short table in the evidence folder:
the selection rule and both seeds; per story, how many studies were fetched, how many passed, how many were set aside
by each rule (a study can fail several; counted per rule and as "set aside" once), and how many were sampled; the
snapshot's date, API version and data timestamp; the splitter's version, its test-half score with its interval and
count, the dev-half score beside it, boundary agreement, and each failure kind's count over the whole snapshot.
Part B adds its own figures to the same file.

**What Part B inherits and cannot change:** the frozen stories (`story-v1.json`), the snapshot, the selection, the
sample and the split files as committed at Part A's close. A change to any of them is a new version with a reason.

## 15. The plain-English explanation (`docs/demo-explained.md`, first half)

Written as Part A goes, no jargon, for him first (`planning/05` §5): **how the demo chooses and reads a trial**: why a
search term is not enough and what the four hard rules do; why the sample is drawn by a recipe and not chosen; what
the splitter does to a block of criteria, what a lead-in and a heading are, and why a rule is never hidden or guessed;
why the splitter is scored on half a known answer and not the whole. **A short check for him at the end** (three or
four questions). Part B adds the second half: why a story's silence is not reassurance, and what a reading-level
formula can and cannot tell.

## 16. The calendar

**Where the build stands against it** (the calendar check's §4, his 12/06 framing: report each session): the benchmark
track is done, well ahead of the table (Phase 4 closed 12/20; the table had arm 5's rule on 1/04 and Part 2 after
it). The demo
track is behind it: the table had Part A beginning in week 1 and closing in week 3 (12/21-12/27); it begins now.

**Estimate, not measured** (Horizon Compact's pace, as the calendar check used, and this project's: Phases 1, 1.5, 2, 3 and 4 ran at
or faster than the fast end of their ranges, Phase 2.5 a day past its slow end):

| Work | Days | Lands about |
|---|---|---|
| Part A (this doc): terms, sheets, stories and his edit, the code, the snapshot, the splitter scored, the sample | 3-5 | 12/24-12/26 |
| Part B: its doc, prompts on Haiku, the Sonnet build, **his read of 600-900 explanations** | 4-6 | 12/30-01/01 |
| Phase 6: the site (Part A family pages need Part B's records; Part B results and methods need only Phases 3-4) | 6-10 | 01/08-01/11 |
| Phase 7: the review, the audit, `noindex` off, v1.0 | 4-6 | 01/14-01/17 |

**The honest reading:** 1/17 holds at the faster half of every range, with no day off over Christmas and New Year
(none named, his 12/06 decision). Two levers keep it from depending on luck. **First, Phase 6 Part B** (results and
methods pages, the re-scoring check, request reconstruction) needs nothing from Phase 5 and can be built in Phase 5's
waits: his editing of the stories, his read of the explanations, the Sonnet batch. **Second, the cut list** still has
items 2-4 (three stories; one Sonnet build; the probe is already run, so 4 is moot). D8.

**Re-read at Part A's close (D8), 2026-12-22: 1/17 kept (his, ~5:08 PM).** Part A closed in two days (12/21-12/22) against 3 to 5,
two to four days before its estimate. With the ranges above unchanged and Part B starting 12/23:

| Work | Days | Lands |
|---|---|---|
| Part B | 4-6 | 12/26-12/28 |
| Phase 6 | 6-10 | 01/01-01/07 |
| Phase 7 | 4-6 | **01/05-01/13** |

These are still estimates, with no day off in them. **Recommended: keep 1/17**, and use the four days or more it now has
over the slow end for rest and for his read of the explanations: 861 rules, near the top of the 600 to 900 estimated, and
up to about 30 more if Part B judges the lead-ins too (§21). No cut is needed now. Phase 6 Part B's doc was not started in
Part A's waits, because there were none.

## 17. Definition of done (Part A's share of the scope doc's)

1. **ClinicalTrials.gov's terms are read and recorded** before the first commit of trial text; the guard test passes
   (scope DoD 1).
2. **The four stories are frozen:** sourced fact sheets, each fact checked; drafted, edited by him line by line,
   approved by name; word-checked; hashed; numbered (scope DoD 2).
3. **Every fetched study is accounted for:** set aside with every reason, or passed; and every passed one sampled or
   not by the published rule, its draw value recorded (scope DoD 3, the first two of its three ways).
4. **The splitter is scored once** on the held-out half of the known answer and tested on real pediatric records with
   groups; its score, failures and every test disagreement recorded (scope DoD 4).
5. **Every sampled trial is split, and each split read** against its record (§13).
6. **`make check` and CI are green**, `demo-check` inside it; the stories pass the word check; the explanation's first
   half exists.

### 17a. The DoD audit, 2026-12-22 ~5:15 PM (at the close)

| # | Met? | The proof |
|---|---|---|
| 1 | **yes** | Read in his browser and recorded in `DATA-LICENSES.md` in `6fe4d58`, before the first trial text (the snapshot, `00ffb44`); `tests/test_demo_terms_guard.py` passes |
| 2 | **yes** | Four sheets, checked by a fresh session (`demo/stories/source-check.md`, ten rows corrected); four stories frozen with their hashes and sentences (`694fe2e`, `9aeecee`). *Edited line by line:* he read all four and approved them as drafted, changing nothing |
| 3 | **yes** | `demo/selection/`: every one of the 469 / 40 / 108 / 132 fetched is passed or has every rule it fails; `demo/sample/`: every passed one has its draw value; both rebuilt by `demo-check` |
| 4 | **yes, read with its note** | Each version scored once on the held-out half: v1, v2 and v3 all 97.2%, every disagreement read (§12.3, §13). **Only v1's is a first look.** Tested on all 721 real records, and on a real trial's groups (`tests/demo/test_real_records.py`) |
| 5 | **yes** | 32 of 32, `demo/split-read.md`: no rule on the wrong list. v3 was written after the sample was seen; the sample came out the same 32 |
| 6 | **yes, pending one read** | Every part of `make check` green at the close; `docs/demo-explained.md`, first half (his answers to its four questions pending). **CI on the closing commit is read after his push** |

**Spend in Part A: $0.** v1 stands at $8.31 of $30.

## 18. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-21: D1-D8 his ~2:12 AM, all (a); the amendments and patches ~9:30 AM, `07` excepted (§3)]** | He reads this doc and takes D1-D8; the amendment block on the scope doc and the planning patches (§3) | him; Opus | with step 4 |
| 1 **[done 2026-12-21 ~9:30 AM: terms, API pages and disclaimer read by him and recorded in `DATA-LICENSES.md`; redistribution allowed on conditions; no official rate found (searched; third-party reports ~50/min, unverified); guard test `tests/test_demo_terms_guard.py`; the full-search link form checked by him, four counts equal to the API's (§8.2)]** | **The terms** in his browser (§5), and the full-search link form; `DATA-LICENSES.md`; the guard test | him (about 10 minutes); Opus records | his, small, **first** |
| 2 **[done 2026-12-21 ~12:44 PM: four sheets drafted, source-checked by a fresh subagent (`demo/stories/source-check.md`, ten rows corrected), read by him: "it all looks really good"]** | The four fact sheets (§6); the fresh-session source check | Opus drafts; fresh Opus checks; he reads | with step 3 |
| 3 **[drafts written 2026-12-21 ~1:00 PM, `demo/stories/<id>/story-v1.txt`, 189-218 words, 14-15 sentences each, word check clean; **approved by him ~12:48 PM, all four unchanged**; real-child check done, `demo/stories/real-child-check.md`; **frozen 2026-12-21 ~3:15 PM** (his OK; after 4a's commit `1611617`): `story-v1.json` for all four, 14 / 14 / 15 / 14 sentences (all, medullo, nb, osteo), each cut at its own full stops, read back before the freeze; `demo-check` and `story-check` pass]** | The four stories: drafts, **his line-by-line edit**, the checks, the freeze (§7) | Opus drafts; him; Opus freezes | his, per story or together |
| 4 **[prompts written 2026-12-21 ~1:45 PM, split in two (his OK): 4a `scratch/p5-s4a-settings-fetch-rules-freeze-prompt.md` (settings, fetch, rules 1-3, selection, story freeze, `demo-check`, the large-file exclude for `demo/snapshot/`); 4b `scratch/p5-s4b-splitter-score-sample-prompt.md` (splitter, known answer, halves, score, lock, rule 4, sample, split, summary), run after 4a is reviewed and committed; a 100-record design sample in gitignored `scratch/ctgov-sample/`]** **[4a built 2026-12-21 ~3:00 PM (Sonnet, report `scratch/p5-s4a-report.md`), reviewed ~3:30 PM (Opus): no defect in the fetch, the rules, the selection or the freeze; one fix at review, `demo/check.py` and `demo/cli.py` taken off `STDLIB_ONLY` (they load nltk through `stories.py`); `make check` 3,369 passed, web 145. Dispositions of its notes: real-record fixtures for the hard rules (§9.2) are added at step 5 from the committed snapshot, by Opus, so §9.2 stands; selection file sizes are checked at step 5 before the commit (its estimate about 410 KB for `all`); step 5 runs away from ClinicalTrials.gov's weekday refresh (about 8 AM Central); a stopped fetch leaves a partial folder that he deletes by hand, by design (never re-fetched in place); the age words are "open to ages 12 years to 39 years", more exact than §9.1's example when units differ; "not indexed by condition" is noted for Phase 6's wording. Real Punkt numbers the four stories at their own full stops (14, 14, 14, 15 sentences)]** **[4b built 2026-12-21 ~3:55 PM (Sonnet, report `scratch/p5-s4b-report.md`), reviewed ~4:05 PM (Opus): one defect fixed (a rule mentioning the other list moved the rules after it, §11.4's note), one error in the prompt fixed (headings in the score, §12.3's note), the lock widened to the yardstick; 93 of the 95 scratch blocks placeable (92 as built); `make check` 3,484, web 145. Nothing extracted, drawn, scored or locked. **For step 6, in order:** commit the known answer and the draw; develop on dev; commit `splitter.py`; lock, `demo select`, one commit; then the test half. **Dev-half work already known:** a colon heading stays over later rules it does not cover (NCT04055220: E10 to E25 quoted under a note on who with HIV may take part); a flat list under a colon item (50 rules, 20 trials) loses its lead-in; merged paragraphs. `SELECTION_WORDS` in `sample.py` is Claude's placeholder, his to rewrite in Phase 6]** | The code: settings, fetch, hard rules, splitter, scoring, sample, freeze, `demo-check`, the tests, on fakes and on the scratch fetch | **Sonnet from a `scratch/` prompt; Opus reviews** | his, C-code |
| 5 **[done 2026-12-21 ~4:25 PM: `demo snapshot` ran in 11 seconds at 4:18 PM Central, his OK; `demo/snapshot/2026-12-21/`, 13.7 MB, API 2.0.5, data processed 2026-12-21T10:00:04; **469 / 40 / 108 / 132** (all, medullo, nb, osteo), equal to the counts he read in his browser; 721 distinct studies. Rules 1-3 pass **67 / 20 / 48 / 57**. Real-record tests in `tests/demo/test_real_records.py`, read from the snapshot in place, not cut out of it; every age unit occurs, no record says "N/A" (that case stays on an invented one). The splitter's coverage holds on all 721. `selection/all.json` is 769 KB, under the 1,024 KB hook; rule 4 will add a little. As the splitter stands, rule 4 would set aside 20 / 2 / 11 / 10 (a count only; no block read)]** | `settings.toml` committed; **then** the snapshot; the selection by rules 1-3 | Opus runs; him commits | his: settings, then the snapshot |
| 6 **[done 2026-12-22 ~11:58 AM: v1 97.2% with one splitter error, v2 97.2% with none (§12.3). In order: extracted (134 studies, 547 KB), drawn (67 / 67), developed on dev (91.3%; none of the 121 disagreements a wrong list by the splitter; §12.3's note). Committed `3748ad0`; the 98% trigger replaced (his); locked, and `demo select` with rule 4: 63 / 19 / 40 / 50 pass. **Test half scored once (v1): 97.2%, 39 disagreements read, one the splitter's error (§12.3).** v2 built (three missed-heading shapes). Locked, rule 4 on, scored once]** | The known answer extracted, halves drawn; splitter development on dev; **lock-v1; the test half scored once** (§12) | Opus | his: lock, then the score |
| 7 **[done 2026-12-22 ~5:05 PM: 32 trials sampled and split, every one read (`demo/split-read.md`); no rule on the wrong list; v2 errors in seven trials, fixed in v3 (`10b294c`), locked and scored 97.2%; the same 32 trials (§13)]** | Rule 4; the sample; the split of the sampled trials; **Claude's read of each** (§13) | Opus | his: v3, then the rest |
| 8 **[done 2026-12-22 ~5:15 PM: `demo/summary.json`, `evidence/phase-5/part-a-figures.md`, `docs/demo-explained.md` first half, the audit (§17a); steps 7 and 8 in one commit, his call]** | `summary.json`, the explanation's first half, the close: DoD, START HERE, ROADMAP | Opus; him | his close commit, pushed, CI green |

**In the waits** (steps 2-3 are his reading time): Phase 6 Part B's IMPLEMENTATION doc and build (D8), and step 4's
code, which needs nothing from the stories.

## 19. Decisions for him

Recommendations are Claude's; each decision is his. **All eight decided 2026-12-21 ~2:12 AM (his), as
recommended: (a) each.**

**D1. The splitter's known answer** (§3 item 2, §12).
- (a) **Recommended: today's records that still hold NIH's text word for word** (about 147), halved by seed; the
  splitter developed on one half and **scored once on the other**, the first score published. It tests the format the
  stories' trials are actually in, against NIH's assignment.
- (b) As the scope doc wrote it: NIH's own two texts joined back into one block and re-split. Safe from text drift,
  but it tests only NIH's old plain format, which none of the demo's trials is in.

**D2. The condition rule** (§3 item 3).
- (a) **Recommended: NLM's index decides**: the study's condition MeSH terms or their ancestors name the story's
  cancer. A broad "solid tumors" study that does not name it is set aside with that reason, and stays one click away
  in the full search.
- (b) A word list of our own over the study's listed conditions. More inclusive, but the list is our judgment.
- (c) No condition rule: the API's search decides. Lets neighbours through (an adult glioblastoma study for a
  medulloblastoma story).

**D3. What one rule is** (§3 item 4).
- (a) **Recommended: each innermost bullet is a rule, carrying the line(s) above it as a lead-in**, shown together on
  the card in the trial's words. One judgment per condition the trial actually states.
- (b) Each top-level bullet with everything under it is one rule. Fewer cards, but one label over several conditions.

**D4. Headings** (§3 item 5).
- (a) **Recommended: quoted as written** ("Listed under: Stratum 2 (Children and Adolescents)"), never interpreted
  as a group by code. Patches `planning/06` §7's example; Phase 6 shows the quote.
- (b) Classified by keywords (cohort, stratum, part, tier) into "group" or "topic", and only groups shown as "This
  rule is for the trial's ... group". Reads better when right; when wrong, it tells a parent a rule does or does not
  apply to their child's group.

**D5. Trials whose rules cannot be placed** (§3 item 6).
- (a) **Recommended: a fourth hard rule, before the sample**, set aside with its reason shown. Every trial a story is
  shown is then read rule by rule. The sample comes after the splitter is locked.
- (b) Sampled like any other, shown with its whole criteria text unsplit and unjudged, and a line that it could not be
  read rule by rule. Keeps the sample independent of the splitter; leaves 2-3 of the 32 trials with no reading.

**D6. NIH's consent sentence** (§3 item 7).
- (a) **Recommended: none in the stories.** Consent rules then read "the story doesn't say".
- (b) Appended, as the benchmark does. Matches NIH's shape exactly; puts a sentence no parent wrote into every story.

**D7. The fifth story** (§3 item 8). (a) **Recommended: four, no fifth; the line closed.** (b) A fifth, a cancer of
infancy, added now: one more fact sheet, story and edit, and about 200 more explanations to read.

**D8. The calendar** (§16).
- (a) **Recommended: Phase 6 Part B goes into Phase 5's waits**: its IMPLEMENTATION doc once this doc is approved,
  built while he edits stories and reads explanations; and **the 1/17 target is re-read at Part A's close** with the
  measured days, where a lever (three stories, one Sonnet build) or a later date is his call.
- (b) Strictly in order: Phase 5, then 6, then 7.

**D9. The linking page's request** (*added 2026-12-21 ~9:35 AM, found at step 1*). **DECIDED 2026-12-21 ~9:41 AM
(his): (a), as recommended.**
ClinicalTrials.gov's "Linking to This Site" page (June 28, 2024) asks: "please do not make static copies of studies or
search results. Instead, use a link to the ClinicalTrials.gov site to perform a new search or display the latest
version of an existing study." The demo is a static copy by design. The Terms (January 31, 2023), which say they
govern all use of the data, allow "publication or distribution" on conditions that include keeping it current and
showing the processing date (`DATA-LICENSES.md`). The page's stated reason is that the public get current information.
- (a) **Recommended: keep the snapshot, and meet the page's reason on every page.** The demo is a dated, worked example
  over made-up stories, not a list of trials to consider. Each story page leads with the live full search, each trial
  links to its live record, and the snapshot date, the data's processing date and "the live record governs" sit beside
  every trial. The methods page states the request and why the demo still copies. A frozen copy is what makes every
  rule's judgment checkable against the text it read; a live fetch would let the text drift under the judgments.
- (b) (a), and **he also asks NLM** through Customer Support (his words, his account) whether a dated demo of this kind
  is acceptable. The work goes on meanwhile; their answer, if it comes before Phase 7, decides. Holiday response times
  are unknown.
- (c) **No copy: the fallback** (the scope doc's known risk). The repo holds each rule's position, not its text, and the
  site links out. Breaks "every rule shown in the trial's own words" (`planning/08` H1) unless the browser fetches the
  live text, which then drifts from the frozen judgments. A Phase 6 redesign.

## 20. Smaller choices (any of them his to overrule)

1. **The stories are told by a parent, in the first person**, all four, the teenager's included (`planning/06` §6.2;
   a story in the teenager's own voice is the alternative).
2. **The seeds**, `20261221` (the sample) and `20261222` (the splitter's halves), fixed in this doc.
3. **The draw by SHA-256**, not Python's `random` (§10).
4. **The snapshot committed whole, as served** (§8.2), about 14 MB, rather than requesting fewer fields: the record
   is what the API sent.
5. **The ages** in §6's table, chosen away from common limits.
6. ~~**The 98% line** for re-developing the splitter (§12.3)~~; it decided nothing about publishing. *Replaced
   2026-12-22 (his):* any splitter error sends it back (§12.3's step 6 note).
7. **The fact-check by a fresh session** (§6), and **Claude's read of each sampled split** (§13).
8. **Contact details never shown** on the site, though the records carry them (§5).

## 21. Carried to Part B (measured tonight; Part B's doc starts from these)

- **The evidence rule catches about two in five** of Sonnet's unsupported reassuring labels on the benchmark (44 of
  105, §2). His review sheet puts each rule, its label, **the cited sentences in full** and the explanation side by
  side, so he can see whether a cited sentence supports the label. Part B also weighs **the same rule in the other
  direction**: a "may stand in the way" with no cited sentence (Sonnet: 14 of 41 "not included" labels on "not enough
  information") shown as "the story doesn't say". That is a change to `planning/06` §4.2, his to make in Part B's doc.
- **Rule counts**: about 600-900 rules (§13's estimate; Part A measures the real number), so about that many
  explanations to read. Decision 5 keeps any count safe; the count sets his reading time.
- **Calls and cost**: the explanation call per rule or per trial is open (`planning/03` §3.3 assumed per trial; the
  scope doc's "sees only the checked judgment, the rule's text and the cited sentences" reads per rule). At Phase 3's
  measured Sonnet batch rates ($1 / $5 per million tokens in and out, from `eval-v1-sonnet`'s usage and its $0.65), a
  build is *estimated* at about $1-3, inside line 6; measured by Part B on Haiku first.
- **The prices file** was read 2026-12-10; the runner refuses it after 2027-01-09, so Part B re-reads the page
  regardless.
- **The Anthropic balance**: about $7.68 by the ledger's last dashboard reading less the charges after it, *if no
  other project's key has spent since 12/16* (the balance is shared, `planning/09` F6); lines 5-6 cap at $5.50. Read
  from the dashboard at Part B's first paid call.
- **"Eligible" in 297 of 721 blocks**: the word check skips the trial's quoted text by its markup (Phase 6 finding 5).
- **Lead-ins that are requirements themselves** (*added 2026-12-22, step 7's read*). D3 judges the innermost bullets
  only. In about 30 of the sample's 140 lead-ins (Claude's reading) the line above states a requirement of its own, and
  so gets no label. The clearest: NCT05096481's "Patients must have a diagnosis of medulloblastoma that is recurrent,
  progressive or refractory" has one bullet under it, on measurable disease, and the medulloblastoma story is newly
  diagnosed. **Recommended for Part B's doc:** judge a lead-in too when it states a requirement. The split does not
  change; the number of judgments does.
- **Rules that read against their list** (*added 2026-12-22*), as the record has them: "No history of other cancer" on an
  exclusion list (NCT01853631); signed consent on one (NCT06172296); "Male sex at birth and commitment to acceptable form
  of contraception ... as an inclusion criterion" on one (NCT06235125); an exclusion list whose one rule is "None"
  (NCT00588068). Part B's prompt and his review need to expect them.
- **Set-asides are many** (for neuroblastoma, about 56 of 108): the story page needs a compact form for them (Phase 6).

## 22. Deliberately not in this part

- **Any model call**: prompts, judgments, explanations, builds, the reading level (Part B).
- **The demo record's schema beyond the split** (Part B), and **any page** (Phase 6).
- **The NCI definitions** (Phase 6, after its policy is re-read).
- **A Spanish version, more conditions, "type your own story"** (after v1.0).
- **Re-fetching the snapshot**, unless Part B's rebuild needs it (a new dated folder).

## 23. What is uncertain, named

- **The terms** (expected to allow it; §5 has the stop). *Read 2026-12-21:* allowed on conditions; the linking page's
  request not to make static copies is D9, decided (a) the same morning.
- **The splitter's score.** Unknown by design; the dev half shows how hard it is before the test half is opened.
- **How many trials rule 4 sets aside** (about 7.6% of blocks by tonight's heading count, *estimated*).
- **Whether a story's sample is thin**: medulloblastoma had 23 passing rules 1 and 3 tonight; rules 2 and 4 can only
  lower it, and 8 is the most shown. A sample under 8 is shown as it is, with the count.
- **His editing time** for four stories, and **the calendar** (§16).

## Sources checked live 2026-12-21

- ClinicalTrials.gov API v2: `/api/v2/version`; `/api/v2/studies` for the four conditions, recruiting, one page each.
- ClinicalTrials.gov's terms, disclaimer and API pages (a script shell to a fetch; for his browser).
- NCI PDQ patient summaries: `cancer.gov/types/leukemia/patient/child-all-treatment-pdq`,
  `cancer.gov/types/brain/patient/child-cns-embryonal-treatment-pdq`, `cancer.gov/types/bone/patient/osteosarcoma-treatment-pdq`,
  `cancer.gov/types/neuroblastoma/patient/neuroblastoma-treatment-pdq`; NCI's `policies/copyright-reuse` (all HTTP 200;
  their text is read at step 2).
- In the repo: `benchmark/results/eval-v1.json`; `benchmark/runs/official/eval-v1-sonnet` through the frozen
  assembly (read only); NIH's `trial_info.json` and `TrialGPT.py` at their pins.
