# Phase 6.5 — The Trial Finder: IMPLEMENTATION

> **APPROVED 2026-12-28 ~7:37 AM (his): D1 to D5, all as recommended.** Drafted 2026-12-27, evening (Opus); D6 was approved that afternoon (~4:15 PM, "asap") and done the same evening (§13.1). **Steps 0 to 4 are done (§13.2 to §13.6); he read the list of cancers on 2026-12-28.** Step 5 was done 2026-12-29 (§13.7), and step 6 the same day (§13.8), its words approved. **Step 7, the close, was done that afternoon (§13.9).** D7 was added 2026-12-31 (§13.10).
> Written from the approved scope doc `phase-6.5-trial-finder.md`; its companion `phase-6.6-own-situation.md`; Phase 6 Part A's IMPLEMENTATION doc (§7, §8, §10, §14); Phase 5 Part B's (§8, §10, §11, §18);
> `planning/03` §4, `planning/06`, `docs/DATA-LICENSES.md`; the code this builds on; and measurements made against ClinicalTrials.gov the same evening (§2).
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

**The point of this phase, in one line:** a parent picks a cancer, an age and a state, sees the clinical trials recruiting now, opens any of them rule by rule in plain words, and leaves with a printed page of questions, and nothing they
picked ever reaches this project.

## 1. What this phase delivers

The scope doc's ten items, unchanged in aim. **Three things change in how, because of what was measured (§3):** a trial is found by its own words, not by NLM's index (D1); a second list holds trials open to a wider group, such as "solid tumors" (D2);
and the money is spent in a published order until it runs out, not on a fixed 212 (§9.5).

**Cost: at most $6.00, line 8** (*$7.15 since 2026-12-28, his; `planning/03` §4*), and $1.23 on line 6 for D6. About $4 to $5 by estimate (§9.4). Everything but the plain words is free.

## 2. Facts measured or checked 2026-12-27

By script, at under one request a second, on data ClinicalTrials.gov processed 2026-12-22. The scripts and records are not in the repo. "Takes children" means the lowest age allowed is under 18.

| Fact | What was found |
|---|---|
| The pool to measure against | One broad search for every kind of cancer returned 942 recruiting trials; 932 take children and have a US site that is itself recruiting |
| Found by the new rule, over 33 cancers | **474 trials name one of them; 144 more name only a wider group. 618 in all.** The locked splitter can place the rules of 563; 55 it can't |
| The 563 | 13,577 rules and 1,606 lead-ins, **15,183 lines**; a median of 21 rules a trial, 97 at most |
| Those with an upper age limit of 30 or less | 238 trials, 222 of them readable, 6,924 lines (the scope doc's 212, counted a new way) |
| What a real search gives | Leukemia (ALL), age 4: 75 trials, 10 with a site in Missouri. Osteosarcoma, 15: 47, 10 in Ohio, none in Wyoming. Neuroblastoma, 6: 52, 17 in California. Retinoblastoma, 1: 8, none in Montana |
| What the trials are | Of the 474: 334 test a treatment, 103 only observe, and 37 are supportive care, tests, prevention and the like |
| **Size of a search** | Asking only for the fields the page needs: **52 KB for the leukemia (ALL) search, was 751**; a median of 12 KB over the 33; 84 KB at most. A wider-group search is 90 to 146 KB. Without the age filter (ages 18 to 21), 32 to 255 KB in five tried |
| The live check of one trial | 6 KB, 0.3 seconds. The text it returns is the same, to the character, as in a search's reply (66 of 66) |
| Do rules change? | 243 trials are in both the 12/21 snapshot and today's data: **none changed its rules.** Only one processing day lies between them, so this says little yet (§8) |
| Prices, a million tokens by Batch | Haiku 5.5 $0.05 in, $0.25 out. **Sonnet 5.6 $1 and $5**, the same as 5.5. Both active; 5.6 not retired before 2027-12-21 |
| Sonnet 5.6's settings | **Its thinking cannot be turned off**, only lowered (`effort: low`), and its default effort is `medium`. A reply that breaks the format can stop with a new reason, `schema_enforcement_failed` |
| Haiku's real use in Phase 5 | Judging a list: about 360 output tokens a line. Explaining one line at a time: about 1,000 a call, most of it thinking |
| The Anthropic balance | $8.08 by the ledger ($9.16 read 12/23, less $1.08 since). The next paid call will ask for a fresh reading |
| Weight of a page | With the story taken out, the longest trial page is 28 KB compressed. All 618 pages come to about 35 MB (*estimated*), against 100 MB an upload. **A preview image for each would add about 85 MB** |

## 3. What writing this doc found

1. **The rule that decides which trials are about a cancer has to change.** Phase 5 asked NLM's index. The index is made by software, and on live data it fails both ways:
   - **It hides trials that belong.** 25 recruiting trials name acute lymphoblastic leukemia and are not indexed under it, 15 of them for people 30 and under. Most say "B-cell ALL", which the index files under *Burkitt lymphoma*, among them a trial comparing blinatumomab with
     and without nivolumab, and one for infants. Gliomas lose 14, Hodgkin lymphoma 8; several have no index terms at all.
   - **It shows trials that don't.** It puts Ewing sarcoma *under* osteosarcoma, so 13 trials that never name osteosarcoma come up for it. Non-Hodgkin lymphoma brings 29 that don't name it, including a study of asthma and one of math skills. And a trial that
     lists its condition as "Pediatric ALL", meaning *all children*, is filed under leukemia.
   - **Fix: read the trial's own words.** A trial is listed when its title, its conditions or its keywords name the cancer (§5.2). It is simpler, a parent can check it, and it is far easier to hold equal in two languages. D1.
2. **A search by a cancer's name misses the trials open to many cancers,** and for a child whose cancer came back those may matter most. Two of Merck's trials for children with relapsed solid tumors name no cancer at all. So there is a second list, for trials that name a
   wider group (D2). **With both lists, 0 to 5 trials a cancer are left that only their rules name.** That is the number finding 9 of the scope doc asked for, and the methods page can state it.
3. **The same fault touches the story pages, which are built.** *(Corrected the same evening, after reading the rules themselves: the first draft said 4 of Jess's 8.)* Three of Nora's 8 trials are not about her leukemia: the Amish and Mennonite registry, the skin color and oxygen
   sensor study, a lymphoma transplant trial. Three of Jess's 8 take Ewing sarcoma and other cancers, and not osteosarcoma; a fourth names no osteosarcoma but takes any bone sarcoma. And **16 trials that do name Nora's leukemia are in her "set aside" list for that reason alone.**
   The fault is in one rule of Phase 5 (its condition rule). **It does not reach the benchmark,** which uses NIH's patients, trials and labels and never this index, nor the four stories, the splitter, the prompts or the site's code. D6.
4. **A wrong filter fails silently.** Asked for `ages:bogus`, the API answers normally with zero trials. If ClinicalTrials.gov renamed the filter we use, the page would tell every parent there is nothing. So **zero trials from the search is treated as a failure, never as an
   answer** (§5.4).
5. **The splitter stays in Python.** It is 844 lines, locked, and took three versions to get right. A second copy in the browser would be a second thing to get wrong, and a rule on the wrong list means its opposite. The browser only asks whether the live text is the text we read (§8).
6. **"Nothing you enter reaches this project" needs one honest addition.** Opening a trial's page asks our host for that page, as on any site, and the page then asks ClinicalTrials.gov about that trial. The words beside the button say so.
7. **`crypto.subtle` does not exist on a page served over plain `http`,** which is how his phone reaches the preview. The freshness check uses a small checksum of its own; nobody is being defended against, only a change noticed.

## 4. The shape of it

- **The search is on the home page, and the results appear there,** under it. No second page to hand a child's details to, and nothing in the address bar.
- **Every trial the finder can list has a page of its own,** `/trials/NCT01234567/`, written at build time as finished HTML like the 32 (D3). Three forms:

| Form | Which | What the page holds |
|---|---|---|
| Explained | as many of the 563 as the money reaches | every rule in the trial's words, plain words, a question, NCI's definitions |
| Not explained yet | the rest of the 563 | the same cards without plain words; one line at the top says so, instead of a line on every card |
| Not in two lists | the 55 | the trial's whole text as it wrote it, unbroken, and the link to its record |

- **A trial that opened after our copy** has no page here. Its result links straight to ClinicalTrials.gov and says why.
- **No label anywhere,** no child's name, no story. The four stories keep their own pages.
- **Without JavaScript:** the search is hidden; the live search's link, NCI's phone line and the four stories stand in its place. A trial's page works whole, but for the freshness check, and says so.

**Files.** New code in `src/nightingale_coxcomb/finder/` (standard library only, but for the runner). Data in `demo/finder/`: `cancers.json`, `snapshot/<date>/`, `expected.json`, `prompts/`, `runs/`, `trials/`. The site's part in `web/src/site/finder/` and `pages/`. **The repo's root does not grow.**
The splitter, the locks, the stories, their records and everything under `instrument/` are not touched.

## 5. The search

### 5.1 The cancers (`demo/finder/cancers.json`)

~~33~~ **34 entries** (*2026-12-28, §13.2*) in five groups, named from NCI's list of childhood cancer treatment summaries (`cancer.gov/publications/pdq/information-summaries/pediatric-treatment`, read today). Each has the name shown, the words searched for, the phrases that name it, its group, and NCI's page.

| Group | Entries |
|---|---|
| Leukemia and other blood cancers | ALL; AML; chronic myeloid leukemia; juvenile myelomonocytic leukemia; myelodysplastic syndrome; Langerhans cell histiocytosis |
| Lymphoma | Hodgkin; non-Hodgkin |
| Brain and spinal cord tumors | medulloblastoma; *(added 2026-12-28)* pineoblastoma, ETMR and other embryonal brain tumors; glioma, including astrocytoma; DIPG and other diffuse midline gliomas; ependymoma; ATRT and other rhabdoid tumors; craniopharyngioma; germ cell tumors in the brain; choroid plexus tumors |
| Bone and soft tissue | osteosarcoma; Ewing sarcoma; rhabdomyosarcoma; other soft tissue sarcomas, including GIST; desmoid tumor; chordoma |
| Other solid tumors | neuroblastoma; retinoblastoma; Wilms and other kidney tumors; hepatoblastoma and other liver cancers; germ cell tumors outside the brain; thyroid; melanoma; adrenocortical; nasopharyngeal; pheochromocytoma and paraganglioma; pleuropulmonary blastoma |

**"Something else, or not sure"** is always the last choice. It leads to the live search and NCI's phone line, and runs nothing. **Left out:** childhood forms of adult cancers NCI also lists (breast, colorectal, bladder and others). They go through that last choice.

### 5.2 The rules, each the same for everyone

1. **Named:** the title, official title, conditions or keywords hold one of the cancer's phrases. Both sides are lower-cased, and anything that isn't a letter or a digit becomes a space, so "B-ALL" and "B ALL" are the same. Whole words only. "Pediatric ALL" alone does not count as leukemia.
   *Added 2026-12-28 (§13.2):* **a phrase with "non" just before it does not count,** so "non-Hodgkin lymphoma" does not name Hodgkin lymphoma. And a cancer may have **exact names,** which count only as a whole condition or keyword, in the trial's own capitals:
   "ALL" does, "All" (the Amish registry's) and "Pediatric ALL" do not. Both hold in rule 2 as well, where they apply.
2. **Wider group:** not named, and the same fields hold a wide phrase of the cancer's group ("solid tumor", "sarcoma", "brain tumor", "leukemia", "hematologic malignancy").
3. **Age.** A parent gives whole years, so a child of 1 is anywhere from 1 to nearly 2. A trial is set aside only when **no** day of that year fits its limits. The trial's own ages are on every result.
4. **A US site that is itself recruiting,** as in Phase 5. The state chooses only the grouping. Puerto Rico is on the list of places; today every trial with a site there also has one in a state.

A trial that fails 3 or 4 is in the closed "set aside" list with its reasons. One that ClinicalTrials.gov returned but that fails 1 and 2 is counted there under one line, "doesn't name this cancer or its wider group", and listed.

### 5.3 The same rules in two languages

Python writes `expected.json`: for every study in the finder's snapshot **and** Phase 5's (721, many of them foreign or for adults), what each rule says for each cancer and each age from 0 to 21. A TypeScript test works out the same from the same records, and any difference
fails. On the four stories' exact ages, the age rule must also equal Phase 5's.

### 5.4 Asking ClinicalTrials.gov

- *Patched 2026-12-29 (§13.8): the filter for children says which side of 18 the age is on, and the page says so.*
- **What is sent:** the cancer's search words, "recruiting", "United States", and "children" (left out for ages 18 to 21), and the list of fields wanted. **Never the age or the state.** The wider list is a second search, sent only when the reader opens it.
- **How:** `fetch` without credentials, so the cookie its API sets is not kept; 15 seconds, then it gives up; every page of results followed; one small call for the date the data was processed, which its Terms ask to be shown.
- **When it fails** (no network, an error, an answer that isn't what we expect, or zero trials): one plain sentence, the live search's link, NCI's phone line. Never an empty list.
- **What it returns is put on the page as text, never as HTML.** A test feeds it a trial whose title is a script.
- **The security policy gains one line,** `connect-src 'self' https://clinicaltrials.gov`, in `vercel.json`, `vite.config.ts` and the test that holds them equal. `'self'` is for our own list of which trials have a page.

### 5.5 The results

1. "ClinicalTrials.gov lists N recruiting trials that name this cancer and take a child of this age", the date of the data, and what the filters can't tell. **The live search is linked first.**
2. **Trials with a site recruiting in the chosen state,** then **the others.** In each, studies that test a treatment, then other studies (registries, surveys, supportive care), by what the record itself says (D4). Inside each, by NCT number. The page says that order means nothing.
3. Each result: the title, the kind of study, the ages, how many places and where, and whether this site has it in plain words.
4. **Closed: trials open to a wider group,** with a sentence on what that means. Then **closed: set aside,** with reasons. Then what the search can miss, and NCI's phone line, whose people search by hand.

**Going back from a trial brings the results back.** The three choices are kept in the browser's own history for that tab, not in the address and not in storage, and the search is asked again. Focus moves to the results' heading, and a screen reader is told how many there are.

## 6. A trial's page

The card he picked, with no story: the number, what it is listed under, the rule in the trial's words; beside it, "Written by an AI model. Not checked by a doctor.", the plain words, the question, NCI's definition of a word, the notice. **Every rule has a question here,** because no label says it isn't needed.
Above the cards: title, number, what kind of study, ages, places by state, the date we copied it, the freshness line (§8), the notice.

- ~~**A line that is not a rule** (a note, an introduction, "None") keeps its place and its quiet form, as on the 32.~~ *Patched 2026-12-29 (§13.7): only "None" does. What the model called a line decides nothing; a note or an introduction can be asked about like any rule.*
- **A line whose plain words were withheld** keeps the rule, "No explanation is available for this rule", and the standing question.
- **The notice's wording changes** for these pages: it now speaks of a made-up child, and there is none here.
- `trial.ts`, ~~`Questions.tsx`~~ and `print.css` are used as they are where they can be (*2026-12-29, §13.7: `RulesToAsk.tsx`, not `Questions.tsx`*); `Card.tsx` splits into the shared half and the story's half, and **the 32 pages must come out of the build unchanged to the byte.**

## 7. Notes that stay on the device

In the gathered questions, checking a box opens a small space to write in, and what is written prints under that question. Each card has a link to its question, so a reader can mark one while reading. The note is held by the open page and nothing else: no storage, no request, and the browser is told not to
remember it. The page says that it is gone when the page closes, or if they go to another page. Without JavaScript there is no note box, and the printed sheet still has its two lines to write on.

**Also asked here, from his phone (12/27): a trial page "is quite long".** These pages lose the label, the "what the story says" part and the closed copy of the story in every card (46% of the words in the file, though most of that was closed on the screen). The gathered
questions are not what makes a page long. **So a 90-rule trial will still be long,** because every rule is always shown; the previews and the fresh readers say how much it matters.

## 8. Is it still current?

When a trial's page opens, a script asks ClinicalTrials.gov for that trial's rules, status and date (6 KB) and compares the rules with a checksum of the text we read. The build writes the checksum with the script's own function, so there is one version of it.

| What it finds | What the reader sees |
|---|---|
| The same rules | "Checked just now: these are the rules on ClinicalTrials.gov today." |
| **Different rules** | **Our cards, their plain words and their questions are hidden.** In their place, the trial's current text, whole, as it wrote it; a sentence that it changed since our copy; the link |
| No longer recruiting | A line saying so, above everything, with the link. The rest stays |
| No answer | "We couldn't check today", the date of our copy, the link. The rest stays |

*This goes past the scope doc, which hid only the plain words.* Old rules shown as if they were current are worse than no cards at all.

**How fast this wears out is not known.** The phase re-reads every trial at its close, and Phase 7 again in launch week; the two counts are published.

## 9. The plain words

### 9.1 Who writes, who reads

**Haiku 5.5 writes, Sonnet 5.6 reads every line,** both by Batch. No story and no child is in any of it. Each line goes to the page only if the code's checks pass and the reader raises nothing serious.

### 9.2 The writer (`plain-v1`)

- **One call a list, at most 25 lines,** cut between groups as in Phase 5. It sees the trial's title and conditions, the whole list as an outline, and the positions to explain. About 540 calls for the first 222 trials.
- **It returns, for each line:** `position`; `starts`, the line's first five words, copied; `kind` (rule, introduction, note, none, reads against its list, unclear); `means`, one or two sentences; `ask`, one question.
- **Built from `explanation-v5`,** whose hard-won lines carry over: which way a rule points, never wider or narrower, what a wait is counted from, whom a rule is about, the never words. Everything about the story and the labels goes. New: "your child" in the question only, never in `means`; and the "only one has to fit" remark is **not written at all**,
  because in Phase 5 it was the commonest serious fault (§18c there).
- `starts` replaces copying the whole line. Phase 5 lost eleven lines at once to one bad copy, and copying doubles the output.

### 9.3 The checks in code, then the reader

**Code** (a line that fails is not shown, and is not asked again): the reply is whole and from the right model; every position once, none added; `starts` is that line's own; the never words; no number that is not in the rule or the lines above it; at most 60 words; a question that ends in a question mark. Reading level is measured, not a failure.
**A line that is not a rule** keeps its plain words out.

**The reader** (`read-v1`, `effort: low`) gets a whole trial at once: each rule, what stands above it, and the plain words, and no hint of who wrote them. It returns only the lines at fault, each with a kind from a fixed list, *serious* or *minor*, and a sentence. *Serious* is as in Phase 5: a parent would believe something false about the trial. **A serious one is withheld.** No
one argues with it: Phase 5's third model rejected most of the strict reader's objections, but settling 7,000 lines that way costs more than the lines are worth.

### 9.4 The rehearsal, and its bar, written before it runs

1. **The first Batch is two requests,** to prove the format and Sonnet 5.6's settings.
2. **Development on Phase 5's eight development trials,** at most three rounds on Haiku. Opus reads every line.
3. **Then the prompts are locked, and tried once on the 32 trials of the stories,** 1,001 lines whose kind is already known and which three models have read. **Twenty mistakes are planted** before the reader sees them: eight rules turned round, and twelve of six other kinds (made wider, made narrower, a wait from the wrong moment, a changed number, an "unless"
   dropped, the wrong person). Opus reads 200 lines drawn by seed, without seeing what the reader said.

**The build may start only if:**

| | Bar |
|---|---|
| The reader finds the planted mistakes | all 8 turned round, and at least 10 of the other 12 |
| What gets past the reader, in Opus's 200 | **no rule told backwards**, and at most 2 lines with any serious fault |
| Kinds | at least 9 of the 10 lines that read against their list or are unclear are flagged; at most 10 of the true rules are called something else |
| Lines lost to code checks | at most 3 in 100, and no whole call |
| Money | the measured cost a line covers at least the first 222 trials inside line 8 |

**If Haiku misses,** the prompt is not tuned on the 32 to pass. It comes back to him with the measured price of Sonnet writing fewer trials. **The bar's weak point, named:** Opus and Sonnet and Haiku are one company's models and can share a blind spot; 200 lines with none backwards still allows about 1 in 70.

**What it should cost** (*estimated; the reader's thinking is the unknown*):

| Piece | Estimate |
|---|---|
| Development and the rehearsal | $0.50 to $0.80 |
| Writing the first 222 trials: about 2.4M tokens in, 3.1M out | $0.90 |
| Reading them: about 1.5M in, 0.2M to 0.4M out | $2.40 to $3.60 |
| Held back for trials that change before the launch | $0.50 |
| **Total** | **$4.30 to $5.80, of $6.00** |

### 9.5 The order, so that stopping anywhere is safe

A trial is explained when all of its lines are written and read. They are done in this order, and **the methods page publishes it:** (1) trials of a treatment with an upper age limit of 30 or less: 171 trials, 6,338 lines; (2) other studies with that limit: 51, 586; (3) trials of a treatment up to 40: 31, 1,339; (4) the rest, youngest limit first. *Expected: 1 and 2 done, 3 if the
reader is cheap.* (*2026-12-28, after the rehearsals: 1 and 2 fit in line 8; 3 does not.*) A parent of a four-year-old with leukemia would then find plain words on 37 of the 75 trials listed, and a parent of a fifteen-year-old with osteosarcoma on 16 of 47, because more of a teenager's trials also take adults.

### 9.6 The runner and the money

- **Its own small runner,** `finder/run.py`, on `run/backends.py` and `run/spend.py`: requests saved before they are sent, replies saved before they are read, write-once, provenance beside them, his typed yes for each Batch. The rehearsal is checked by its true worst case and the build by 1.5 times its measured cost, so it goes in several Batches. *Patched 2026-12-29 (his, ~8:17 AM), for the build only:* one typed yes covers a stage of it, not one Batch (§13.7).
- **`spend.py` learns line 8.** `prices.toml` gains Sonnet 5.6, and the date of the reading becomes today's; many tests read that file at an older fixed date, so they get a copy of their own first (Phase 5 Part B §18a left this).
- **It can open nothing outside `demo/finder/`,** the splitter and Phase 5's list of kinds. A test fails if it reaches a test patient, a story or `scratch/`.
- **`make demo-check` rebuilds every trial's record** from the snapshot and the saved replies, and fails on any difference.

## 10. The home page

What it must do in ten seconds: say what the site is, show the search, and make clear that the four stories are examples. **Two or three throwaway previews, in the look he picked, with the real search working in them** and real results: he picks (step 1). They try different answers to three questions: how much stands above the search; whether the notice comes before or after it;
and how the results and the stories share the page. A trial's page and a page of results are in the same previews, because the rows are new too.

**Whatever he picks:** the notice is above the first result; what is sent is said beside the button; the stories' heading says they are examples. The header gains a way to the search.

## 11. Words

About 45 new pieces: the search and its choices, what is sent, the results and their groups, the wider list, what can be missed, the four freshness lines, the failure sentence, the note box, the new notice, the home page, and changes to about and help. **Drafted by Claude, flagged `draft` in `copy.json`, blocking a deploy until he approves each,** as in Part A. The lines most
likely to be misread go to him first: the count, the wider group, and "different rules".

**The words the site may use of itself** (`planning/06` §4.1 as patched): it *lists* trials that *name* a cancer. It does not match, rank or choose, and "for you" and "for your child" are not said of any list.

## 12. Checks in code, added to Part A's

1. **Two languages, one answer** (§5.3), and every line of every trial on its page exactly once, with plain words only where the record shows them.
2. **Privacy:** in all three browser engines, a search and an opened trial make requests to this site and `clinicaltrials.gov` and nowhere else; the age and state are in none of them; no cookie is kept; nothing is in storage or the address.
3. **Failure:** the network blocked; a slow answer; a 500; a 429; HTML instead of JSON; a missing field; zero trials; a page of results that repeats; a hostile title. Each leaves the reader somewhere useful.
4. **Freshness:** the four rows of §8, with changed records.
5. **`pages.py`** runs over all of the pages. `axe-core` runs over all page forms and a seeded 40 of the trials, not 618, to keep CI near its 7 minutes; the whole set runs once at the close.
6. **Weights:** a page 45 KB as now. **Scripts: 25 KB compressed in all, from 10**; Part A's doc allowed 40. **One preview image for all of the trial pages** (§2), so the rule that each page has its own is loosened for these and no others.
7. `screens.mjs` gains the results and the three forms of a trial's page.
8. **`make finder-live`** (network, not in CI): each of the 34 searches, live, with counts against the last run. For the close, and launch week. *Patched 2026-12-29 (§13.9):* and the five wider searches, and every trial of the snapshot read again.

**Left alone:** Phase 5's snapshot; its selection, sample and records too, but for D6.

## 13. Order of work

He asked for Opus throughout while usage counts half, to 2027-01-03; after that, Sonnet builds and Opus reviews. The scope calendar gives this phase 12/30 to 01/03.

| Step | What | His part | About |
|---|---|---|---|
| **0a** `[done 12/27]` | **D6: the story trials put right** (§13.1), before anything else | typed yes a Batch; two commits | 12/27 |
| **0** `[done 12/28]` | On approval: the dated patches (§15); `cancers.json` (§13.2) | reads the list of cancers | 12/27-12/28 |
| **1** `[done 12/28]` (§13.3) | **The previews:** home, results, a trial's page, with the live search in them | picks; on his phone too | 12/28 |
| **2** `[done 12/28]` (§13.4) | The snapshot; the rules in Python and TypeScript, held equal; `make finder-live` | | 12/29 |
| **3** `[done 12/28]` (§13.5) | The pages of all ~~618~~ 622, without plain words; the freshness check; notes | **commit** | 12/30 |
| **4** `[done 12/28]` (§13.6; the bar met on the fifth try) | The runner and prompts; the first two requests; development; the lock; the rehearsal and its bar | typed yes a Batch; **commit, before the build** | 12/31-01/01 |
| **5** `[done 12/29]` (§13.7) | The build, in Batches; the reader; Opus's sweep of each kind of fault across all trials | typed yes a Batch | 01/01-01/02 |
| **6** `[done 12/29]` (§13.8) | The home page and results, for good; the words | approves the words; **commit, with 5** | 01/01-01/02 |
| **7** `[done 12/29]` (§13.9) | Every screen in three engines; the failure and privacy tests; a fresh reader told nothing; `docs/finder-explained.md`; the close | **commit** | 01/03 |

Steps 5 and 6 can run side by side. *The dates are a sketch.* Nothing is deployed (Phase 6 decision 3).

### 13.1 Step 0a: the corrected draw

**As planned and built, 2026-12-27.** *All of it is done; he approved the two new sentences at ~6:00 PM.*

- **The rule `[done]`.** `hard_rules.condition_rule` reads the trial's title, conditions and keywords for the names in `demo/settings.toml`. Each field is read on its own, so two conditions never join into a name. Rules 1, 3 and 4, the seed and the snapshot are unchanged.
- **The draw `[done]`.** *A small change from what he approved, and in its spirit:* **a trial of the first draw leaves only if it fails the corrected rule,** and the places left go to the next in the same draw order. A plain redraw would have cost Lily a good neuroblastoma trial for a study of a breathing disorder. The eight development trials are passed over, because the
  prompts were tuned on them. **So 25 of the 32 stay, and 7 are new:**

| Story | Left | Came in |
|---|---|---|
| Nora | NCT02990572 (Amish and Mennonite registry), NCT03125642 (lymphoma transplant), NCT06529575 (oxygen sensors) | NCT04276870, NCT05480449, NCT05645718: all for B-cell ALL |
| Jess | NCT06395103, NCT07172958, NCT07188532 (Ewing sarcoma and others), NCT06796543 (soft tissue or bone sarcoma) | NCT01790152, NCT04616560, NCT05235165, NCT06892678: all name osteosarcoma |
| Sam, Lily | none | none |

- **Naming is not taking.** NCT04616560 has osteosarcoma in its title, and its rules as they stand take only Wilms tumor and one other. It stays, because the draw decides; its own rules say so on the page. The finder will list trials like it, so its results page must say that a trial's rules are the last word.
- **Trials that passed the checks:** 68 for Nora (was 63), 21 for Sam (19), 44 for Lily (40), 40 for Jess (50).
- **The first draw is kept** in `demo/first-draw/`, and `build-1` still verifies on it, to the byte: 863 explanations. The 25 carried records did not change by a character. `demo-check` refuses a carried trial that is not the same in both draws.
- **The lines `[done]`.** Claude read the 232 lines of the seven before anything was sent: 186 to judge, 5 settled in code, 41 with no label. `demo/roles.json` has each with its reason.
- **The second build `[done]`** (`build-2`, `demo/build-2.toml`): build-1's prompts, model and settings, unchanged. 186 judgments and 191 explanations, every one past the code's checks. **$0.75.**
- **The reads `[done]`**, as in Phase 5 (Part B doc §11.1). Opus read all 191 and faulted 5. GPT-6.2 Sol read all 191, caught the 4 mistakes planted in what it was sent and 4 of Opus's 5, and showed that Opus had been too lenient on seven more: rules every child in a group must meet, told as "only one has to fit". Of the 43 cards still
  disputed, Gemini 4 Hydrogen upheld 8, and it was right on all 4 planted mistakes and both false objections mixed in. **20 of the 191 are withheld (5 labels, 15 explanations), 171 shown.** No person read them. $0.24 each; the files are in `evidence/phase-6.5/`.
- **The commonest serious fault is the same as in Phase 5,** and it comes from the same place, the judgment's `option` flag. §9.2 already leaves that sentence out of the finder's prompt.
- **What a family can now see:** 32 trials, 1,048 lines, 863 labels and 818 explanations (was 1,001, 836 and 804). Two sentences of the story pages are new, and approved. `waiting.ts` lost two waits with their trials and gained one (NCT06892678, 14 days after chemo).
- **Line 6 closed again at $7.24:** $1.23 for all of this, of the $1.50. Project total $16.06.
- **For the methods page:** that the first draw was wrong, how it was found, what left and what came in.

**The fresh reader** (scope DoD 6) is a new Claude session with no history, given the built site and a made-up child, asked what the site is for and what it would do. Two of them, one as a parent on a phone. **A wrong answer is a fix, tested again by a new one.** His question of 12/27, *how would a parent know how to use this*, is the test.

### 13.2 Step 0: the list of cancers

**As built, 2026-12-28.** `demo/finder/cancers.json`, checked phrase by phrase against the 12/27 records, then each cancer's search run live once. $0. **The draft list had four faults, all fixed:**

- **"Non-Hodgkin lymphoma" counted as naming Hodgkin lymphoma,** because the second name sits whole inside the first: 21 of the 53 trials the draft gave Hodgkin were not about it. The same with "non-rhabdomyosarcoma", once. Hence the "non" rule (§5.2).
- **Four trials whose condition is the bare word "ALL" were missed.** Hence exact names. *Two of the four are still not returned by the search:* ClinicalTrials.gov reads "ALL" as an ordinary word.
- **The words searched for were too narrow.** ClinicalTrials.gov's search for "non-Hodgkin lymphoma" left out 18 of the 82 trials that name one, most of them lymphoblastic lymphoma. Nine searches now ask for two to four names joined by OR. Across all 34, **five trials that name a cancer are still not returned
  for it** (`finder-live` counts them, and the methods page says so).
- **One cancer on NCI's list was missing:** pineoblastoma, ETMR and the other embryonal brain tumors. It is the 34th entry; 10 trials name one.

**The counts now:** 492 trials name a cancer and 133 more name only a wider group, **625 in all** (§2 had 474, 144 and 618; §9.5's groups and the money are counted again at step 2). The largest search is 82 KB. These are replaced by the snapshot's own at step 2.
All the NCI links were opened: each works, and each is a patient page. Choroid plexus tumors have none, so that entry has no link. CML, JMML and MDS share the AML page, which covers them.

**Found on the way, and put right the same morning `[done]` (his, ~7:50 AM):** the story pages use the same matching, and have the "ALL" fault once. Nora's page says of NCT05476770 that it doesn't name her leukemia, and its conditions list "ALL". Two foreign trials there have the same wrong reason beside a right one ("Acute Lymphatic Leukemia", "Leukaemias").
**Her eight trials did not change,** because that trial's place in the seeded draw is far down the order. 69 trials now pass for her (was 68) and 400 are set aside. The "non" fault touches none of the four stories, and the rule has it now all the same. `demo/settings.toml` has a new key, `exact`. $0.

### 13.3 Step 1: the previews

**Made 2026-12-28. HE PICKED C (~8:28 AM; seen on his phone ~8:35 AM, "looks okay").** Claude had recommended B; its menus were far too big on his computer. He likes the size of C's three, and "Or see an example first" for a reader who finds a search too much to start with. Three home pages and a trial's page in its three forms, in `scratch/previews/finder-2026-12-28/` (not in the repo), on a copy of the built site, with the real search and the real freshness check working in them. The wording is Claude's draft.

| Version | What it is | Where the search is on a phone (390 x 844) | What it costs |
|---|---|---|---|
| A, the letterhead | The opening, the notice, then a search in three boxes. Every result is open on the page | starts at 926 px, a second screen | The most to read first |
| B, the sentence | One line on what the site is, then "My child has ___ and is ___. We live in ___." The notice after it. Trials in other states are folded; after a search the four stories shrink to a row | starts at 474 px; the button is on the first screen | Speaks only to a parent; the choices look less like a form |
| C, two ways in | The opening, then the search beside "Or see an example first" with Nora's horse. Trials in other states are folded | starts at 586 px; the button just past the first screen | The example falls below the search on a phone |

**Seen in Chromium** at 360, 390, 820 and 1440 px, morning and night: no sideways scrolling, no small tap target, nothing from `axe-core`, no never word. A search sent the cancer's words and the filters and nothing else; no cookie, storage or address held a choice; the browser's Back brought the results back. A failed
search, a search that returns nothing and the four freshness rows were each seen.

**What making them found:**

1. **Folding the other states matters.** ALL, age 4, Missouri, on a phone: 21,459 px of results with everything open, 4,338 px with the 68 trials in other states folded.
2. **Ages 18 to 21 bring in the adult trials, which §2 did not count.** 1,893 trials name one of the 34 cancers and take someone of 18 to 21; **1,422 of them take no one under 18 and have no page in the 625.** D3 said every trial the finder lists has a page. **DECIDED (his, ~8:35 AM): they are listed, with a short explanation that this site only covers trials that take people under 18 for now, and each leads to ClinicalTrials.gov.** As built in the preview: a closed list of their own, "Trials only for people 18 and older", with the explanation at its head and each trial linked straight to its record; the count above the results says they are there. The wider list has the same.
3. **The wider list is far longer at those ages:** 561 trials for ALL at 19, against 58 to 211 at the ages §16 tried (1 to 15).
4. **A trial's page is still long on a phone,** as §7 said: 26,000 px for a trial of 35 lines, with every rule and question shown. **He looked at one on his phone (~8:35 AM): it looks long, and that can't or shouldn't be helped, because it is long.** Settled; the fresh readers are still asked.
5. **Nothing said what a family outside the United States should do (his).** The search now says that this site covers trials with a place in the United States and links to ClinicalTrials.gov's search of every country; the last choice under State is "I live in another country", which puts that link, for the cancer chosen, above the list.
6. **On a phone C's example fell below the search,** so a link to it now stands right under the opening.
7. **The results looked too much like the page they appeared on (his, ~8:51 AM):** they slid in so smoothly that he "couldn't hardly realize the search was successful". **They now take the page over:** the search, the example and the stories are put away, the picture shrinks to a strip, and a colored bar names what was searched for, with "Change the search". The browser's Back goes
   from a trial to the same place in the list, and from the list to the search, with the choices still made. The address never changes, so nothing chosen is in it. He had floated a page of their own, a modal or a change of color; a modal was not built, because a long list scrolls badly inside one on a phone. *This replaces §4's "the results appear there, under it".*
8. The records can give an age in odd units ("365 days to 30"). The page writes a whole number of years when it is one.

### 13.4 Step 2: the snapshot, and the rules in two languages

**As built, 2026-12-28,** in `src/nightingale_coxcomb/finder/` (standard library only) and `web/src/site/finder/rules.ts`. $0. Nothing on the site uses it yet.

- **The snapshot,** `demo/finder/snapshot/2026-12-28/`: 39 searches (34 cancers, 5 wider groups), 715 trials, 5.5 MB, on data processed that morning. *Differs from Phase 5's way:* the searches ask only for the trials' numbers, and each trial is then asked for once, because many come back in several searches. No contact detail is asked for. A search with no trials stops the fetch (§3 item 4),
  and so does a refresh of the registry's data midway.
- **622 trials will have a page:** 489 name a cancer, 133 only a wider group. The locked splitter can place 568 of them, 15,379 lines. **§9.5's order, counted again:** treatment trials up to 30, 170 trials and 6,299 lines; other studies up to 30, 52 and 596; treatment trials up to 40, 32 and 1,402. So the first 222 are 6,895 lines, about what the estimate in §9.4 was made on (6,924).
- **`expected.json`** holds what every rule says of all the studies in both snapshots, 293 KB, one line a study. The TypeScript rules gave the same answer for every one. On the four stories' studies the finder's age, name and place rules say exactly what Phase 5's say.
- **The tests were tried by breaking the rules on purpose,** seven ways, five of them in the browser's copy: each was caught.
- **`make finder-live`** runs every search now and compares it with the snapshot, in under a minute. *Differs from §12 item 8 and §17:* it does not consult the index, but lists each trial that a search returned and that names nothing on our list. There were 52 on the first run; read by Claude, none is one of the 34 cancers under another name (neurofibromatosis, Niemann-Pick disease,
  "Pediatric ALL" meaning all children, and the like).
- **`finder check` runs inside `make demo-check`,** so CI rebuilds `expected.json` each time.

### 13.5 Step 3: the trial pages, the freshness check, the notes

**As built, 2026-12-28.** $0. 622 pages at `/trials/NCT01234567/`: **567 with the rules on two lists, 55 whole.** Nothing links to them until step 6. Of the 40 pages of before, 37 come out unchanged to the byte, but for the names of the stylesheets and scripts; the other three are the fixes at the end of this section.

- **`demo/finder/trials/`** (`finder/trials.py`, no model): one file a trial, 4 MB, each line on a line of its own, tied to the text it was cut from by a hash. `make demo-check` rebuilds them all. The site reads titles, ages and places from the snapshot itself.
- **The page** is as he saw it in the preview, with three changes. The first press of "Ask about rule 5" puts the rule on the list and leaves the reader where they are; the second goes there. A trial with nothing on one list says so. The date of the check is written out, so that a printed sheet stays true.
- **The live check** (`web/src/site/finder/trial.ts`, 1.4 KB) asks for one trial and nothing else, with no cookie and no saved answer. *Differs from §8:* it does not ask for the date of the last update, which no sentence uses. Its four answers were each seen in Chromium, Firefox and Safari's engine, with made-up replies; "the same rules" was also seen with the real one.
- **Notes** are kept if a rule is unchecked by mistake. Spell-checking is off in them, because some browsers can send what is typed to a spelling service. The words say the notes "may be lost" on leaving, not that they are gone: a browser's Back can bring a page back as it was.
- **43 new pieces of wording are Claude's drafts,** and block a deploy until he approves them at step 6.

**What making them found:**

1. **A page could lose one of the trial's own headings.** The splitter names one heading a level, so of two in a row ("For Groups 4 and 5:", then "Patients must meet all of the following") the rules name only the second, and a page showed only named headings. It touches about a dozen of the 567. The finder's pages show every heading, and a test holds every line and heading of every trial to its page, once, in order.
2. **Five trials' exclusions said they were listed under an inclusion rule,** because the record's indentation runs past "Exclusion Criteria:". The lists were right; that link is dropped.
3. **NCT07148050 is shown whole** though the splitter calls it placeable: its "2. Treatment eligibility" would have been a reason to be turned away. So 567, not §13.4's 568.
4. **For step 4:** a few trials put later checks under their exclusion list (NCT03829540: "Negative pregnancy testing"). The page is faithful to the record; the writer's *reads against its list* must catch them.
5. **The tests used up the laptop's memory and brought it down, three times.** They ran one worker for each of 22 cores, and jsdom keeps every page it has parsed. Windows and Linux share 16 GB, of which about 1.5 GB is free on a working day. Now there are two workers here and four in CI, each with a limit, and each page is closed after its check: 1.3 GB at the peak, in the same minute.

**Found on the story pages, and fixed the same day `[done]` (his yes, ~1:41 PM).** Only three pages changed; they use the heading code of the finder's pages:

- **NCT01790152 (Jess)** lists no exclusions, and its page had that heading with nothing under it. It now says, in words already approved, "The trial lists no rules here."
- **NCT00588068 (Lily)** had lost a heading by fault 1, "PK DRAW INCLUSION CRITERIA (FOR PK DRAWS ONLY):". It is back in its place.
- **NCT04897321 (Lily)** came with the same fix: the trial has two parts, collecting cells and then treatment, each with both lists. Its second "Inclusion criteria" and "Exclusion criteria" now stand where the second part starts; before, the treatment exclusions ran on from the first part's.

**For step 7:** in Firefox at 390 px, tabbing to the longest title on Nora's page shows only its top 41 px. The build before this step does the same.

**How it was tried:** six breaks on purpose, each caught (a lost heading, a wrong order, a rule missing from the list to ask about, live text put in as HTML, the policy without ClinicalTrials.gov, a note missing from the paper).

### 13.6 Step 4: the runner and the prompts

**As built, 2026-12-28 (the free half).** $0; nothing sent. The first paid call waits for his typed yes.

- **`prices.toml` has Sonnet 5.6** ($2 in, $10 out, half that by Batch; read live that day, with the three older prices unchanged). The benchmark's tests read a copy of the old file, `tests/prices-2026-12-10.toml`.
- **`spend.py` knows line 8:** the worst case for a trial run, a projection for a build, as line 6 had.
- **`finder/plain.py`** builds both requests and holds the code's checks; `finder/runs.py` reads a run's folder; `finder/run.py` sends, collects and charges; `finder/report.py` writes what Opus reads. Commands: `finder write`, `read`, `collect`, `report`.
- **The code that sends, collects and charges a Batch is now one copy** for the demo and the finder (`demo/batchrun.py`, `demo/batchfiles.py`), moved out of Phase 5's runner unchanged. Its tests passed as they were.
- **15,316 lines in 1,304 calls** for all 567 trials; the eight development trials are 275 lines in 21 calls. They and the 32 story trials have the same text in this snapshot as in Phase 5's, so Phase 5's kinds can be held against the writer's.
- **How it was tried:** nine breaks on purpose, each caught. A dry run over the real trials writes down every file it opens: nothing of a story, a test patient or `scratch/`.

**Differs from §9:**

1. **The first Batch is the two lists of one small trial, both to Haiku,** and Sonnet's settings are proved by a second Batch of one request, which reads those same lines. A Batch in the runner has one model and one price.
2. **A run can go in parts.** A trial is read once both of its lists are written, so the same run continues after the first two requests, and nothing is paid for twice.
3. **A changed number is always serious,** whatever the reader calls it, as is a rule turned round and a line that reads against its list.
4. **"Fifteen" in a rule may be "15" in the plain words;** Phase 5's only number warnings were of that kind. A number may also come from any heading above the line, since the splitter names only one of two in a row.
5. **"Your child" in the meaning is a warning, not a failure:** it is clumsy, not false.
6. **The rehearsal, its planted mistakes, the lock and the build are not in the runner yet.** They come once development has settled the prompts; until then the runner refuses any trial but the eight.

**The money, from the real sizes** (*the replies' length is the unknown*):

| Piece | Writer | Reader | Worst case, both |
|---|---|---|---|
| The eight development trials, once | $0.02 to $0.05 | $0.08 to $0.15 | $0.78 |
| The rehearsal's 32 | $0.07 to $0.18 | $0.30 to $0.61 | $3.13 |
| The first 221 to explain | $0.48 to $1.16 | $2.02 to $4.12 | in several Batches |

**`dev-1`, its first Batch, 2026-12-28, $0.01:** two replies of two, 9 lines, every check passed, every kind as Phase 5 has it, and Opus found no rule turned round. **It cost $0.000374 a line, about twice the top of the estimate above,** because one reply thought for most of 10,909 tokens over 8 lines.
At that rate the first 221 trials would cost about $2.57 to write, not $0.48 to $1.16. The writer's room for a reply is now 32,000 tokens, and a lower effort is to be tried. For the next prompt: sentences are still long (grade 10 to 13 on six of the nine), and one question asks "Will you sign the consent form?", which presses.

**Its reader's Batch, the same day, $0.01:** Sonnet 5.6 at low effort, one request, the right format, 1,228 tokens out ($0.001 a line, most of it the instructions, on a trial this small). It called two lines serious and two minor, and Opus agrees with all four. **Opus's own read had missed one of the serious ones:** position 13 says only that a legal
representative can't sign for healthy volunteers, and the plain words said that no other person can, which a parent would take to mean them. The other, position 8, left out that same exception. Seven of the nine lines would be shown.

**Next, `dev-2`:** all eight trials, the same prompt, at medium effort, so that only one thing changes and this trial's nine lines can be compared.

**`dev-2` written, 2026-12-28, $0.03 (exactly $0.0297):** 21 replies of 21, none cut off, 275 lines, $0.000108 a line: under a third of `dev-1`'s rate, and inside the first estimate. The longest reply was 13,077 tokens.

- **Kinds:** no true rule was called something else. The writer called 16 of Phase 5's introductions and notes rules, most of them exceptions, or a tumor's name that opens a group.
- **9 of 275 lines failed a check (3.3%; the bar allows 3 in 100):** six for a never word ("half-matched", "cross-match", "meant to cure", "exclude"), one for the 2 of "GD2", one at 62 words, one for skipping the rule's own "Diagnosis:" when it copied the first words.
- **Reading level:** median grade 8.4 of the 246 lines that passed; 26 are above 12.

**Opus's read of all 275, written before the reader saw them. No rule is told backwards. Six lines with a serious fault:**

| Line | Fault |
|---|---|
| NCT04195633 [43] and [44] | minor and major blood group differences are explained the wrong way round, each as the other |
| NCT02508038 [5] | "no HLA identical sibling" became "no full sibling donor" |
| NCT04065399 [27] | "commercially available" treatment became "store-bought" |
| NCT07087002 [38] | the rule is "unwilling or unable"; "unwilling" is gone |
| NCT07087002 [43] | a woman who has recently given birth is shut out by herself; the rule is about breastfeeding after a birth |

**Milder, and for `plain-v2`:** a choice told as enough to be in the trial (NCT01109394 [4], [5]); "children in Cohort 2D", which takes adults only (NCT04065399 [28] to [30]); something added ("as the trial team judges", "after the trial has been explained", "serious" side effects); "The full rule lists more" where there is no more; a birth control rule whose question is about a pregnancy test, which the prompt itself caused;
"greater than a second complete response", which nobody can read (NCT04195633 [11], [16]); "joining the trial".

**`dev-2` read, the same day, $0.11 (exactly $0.1087, or $0.000442 a line):** 8 replies of 8. **17 of the 246 lines withheld, 229 of 275 would be shown.**

- **Opus's six against the reader's list:** it called five of them serious. The sixth, "store-bought", it called minor, so that line would have been shown. That is the one serious fault known to have got past both checks.
- **The reader found more than Opus did.** Opus agrees with 15 of its 17. It had put four of them down as milder (three on "children in Cohort 2D", one unreadable line), and had missed the rest: two routes told as one, a heading run into a rule, an exception that reads the wrong way round, adults who can't decide for themselves. Of the 17, one is wrong
  (NCT04195633 [48], where words our own prompt had suggested were called an addition) and one is strict (NCT07087002 [11]).
- **What that means for the rehearsal:** its bar rests on Opus reading 200 lines, and a quick read by Opus misses things. Those 200 are to be read one at a time, each against its whole trial.
- **The true rate:** about 6 in 100 of the writer's lines had a serious fault under `plain-v1`.
- **The money, measured:** at these rates the first 221 trials cost about $0.74 to write and $3.03 to read. With development, the rehearsal and the $0.50 held back, that is about $5 of the $6.00.

**`plain-v2` and `read-v2`** answer these faults one by one (`demo/finder/prompts/CHANGES.md`). `dev-1` was the test of the format; `dev-2` was round one of the three on Haiku.

**`dev-3` written (`plain-v2`), 2026-12-28, $0.04 (exactly $0.0337):** 21 replies of 21. 10 of 275 lines failed a check (3.6%): seven for length, at 61 to 71 words, one never word, one number, one line left out.

**Opus's read, line by line, written before the reader saw them. Ten lines with a serious fault; none is told backwards:**

| Line | Fault |
|---|---|
| NCT01109394 [3], [4], [5] | three choices joined by "or", each told as if it were the whole trial: "The trial is for healthy people" |
| NCT02508038 [36] | "reproductive potential" told as girls only |
| NCT04065399 [2] | two routes still told as one |
| NCT04065399 [14] | "children" in a group for adults only, though the prompt now warns of it |
| NCT04065399 [18] | the heading run into its end is still told as part of the rule |
| NCT04065399 [19] | two waits, each for its own kind of radiation, told as "two ways to meet this rule". **`plain-v2`'s own words caused this** |
| NCT07087002 [43] | still shuts out a woman only for having given birth |
| NCT07242963 [5] | "radiotherapy and chemotherapy" became "or" |

**Fixed since `dev-2`:** all six mistold terms, the blood groups, the exception after a failed transplant, "unwilling or unable", "signed up". **Milder:** six cancers of NCT04195633 told as "The trial is for ..." and not as choices; "Counting starts on the day the child is signed up" (NCT05400603 [2]) and "The trial does not say what the 7 days are counted up to" (NCT04065399 [25]), both added;
"histologically confirmed" gone (NCT07087002 [2]); some questions say "the child" and some "your child".

**`dev-3` read (`read-v2`), the same day, $0.11 (exactly $0.1022):** **10 of 244 lines withheld, 234 of 275 would be shown** (17 and 229 the round before). Eight of the ten were on the list Opus had written down first. The other two are "child" said of the adults-only group ([16] and [27] of NCT04065399), which Opus had passed over. **Two of Opus's ten got past the reader:**
NCT01109394 [3] and [5], one choice told as the whole trial. `read-v3` names that fault.

**`dev-4` is round three, the last on Haiku:** `plain-v3` and `read-v3`, by one command.

**`dev-4` (`plain-v3`), 2026-12-28, $0.05 (exactly $0.0477, $0.000173 a line, because it now thinks longer):** 21 replies of 21. **3 of 275 lines failed a check (1.1%), inside the bar for the first time:** two for length, one line left out. No never word. One true rule was called "unclear" ("Adequate organ function").

**Opus's read, written with the reader's findings hidden. Seven lines with a serious fault; none is told backwards:**

| Line | Fault |
|---|---|
| NCT04195633 [2], [4], [5] | one cancer of eight choices, told as "The child must have ..." |
| NCT05400603 [5] | the same: neuroblastoma or osteosarcoma, told as "must have" neuroblastoma |
| NCT02013336 [2] | the other way round: a requirement of everyone, told as "This choice is for ..." |
| NCT05400603 [10] | "came back, or did not respond" and also no response to standard treatment: the second half is gone |
| NCT07087002 [43] | the third round that shuts out a woman only for having given birth |

**Fixed since `dev-3`:** the two routes, the two waits, the heading run into a line, and adults in the adults-only group, which every line now says.

**`dev-4` read (`read-v3`), $0.10: 3 of 249 lines withheld, 246 would be shown, and six of Opus's seven got past the reader.** It caught only NCT07087002 [43]. It was right about two that Opus had not listed (NCT04065399 [49], NCT07087002 [35], each an exception left out). Its short list is therefore not good news: the writer had improved, and the reader had stopped finding what was left.
Five of the six are a choice told as a demand, or the reverse, which `read-v3` had been told to look for. **At this rate the rehearsal would fail its bar** (at most 2 lines in 200 with a serious fault past the reader; this is 6 in 246).

**Haiku's three rounds are used. The reader alone gets one more try on `dev-4`'s saved words** (`dev-4b`, `read-v4`): it must list the choices as a part of its answer before it judges. *This differs from §9.4 only in that a reading is repeated; nothing is written again.* The runner can do that now (`read --words-from`), and the copied files must equal the originals.

**`dev-4b` read (`read-v4`), $0.12 (exactly $0.1150):** **it caught five of the six,** with 9 lines withheld and 240 that would be shown. Its lists of choices were right in all eight trials. Of its nine, Opus agrees with eight; the ninth (NCT07242963 [7]) is strict. The one it missed again, NCT05400603 [10], drops half of a rule. **By Opus's list that is 1 line in 240 past the reader.**
*A caution:* `read-v4` was written with those six in view, so this shows that it can catch them, not how often it will. The rehearsal is the test of that.

**Locked, 2026-12-28 (`demo/finder/lock.toml`):** `plain-v3` on Haiku 5.5 at medium effort, `read-v4` on Sonnet 5.6 at low, the seed, and the hash of `finder/plain.py`, whose checks decide what is shown. No model has seen a trial beside a story yet.

**The rehearsal is built (`finder/rehearsal.py`), and nothing of it has run:**

- It takes exactly the 32 trials, only what the lock names, only committed files, and one run a lock.
- **Planting.** The seed puts the writer's lines in an order, and each in turn takes a mistake it can carry, so Opus doesn't pick easy ones. The runner won't send the reader's Batch without all twenty, each tied to the very words it replaces. A line that was changed is never shown.
- **Opus's 200** are drawn by the same seed from the lines that weren't changed, onto a sheet that says nothing of the reader. The verdicts are written to a file before anything is compared.
- `finder bar` prints each row of §9.4's table, met or missed, and writes `demo/finder/rehearsal.json`.
- **One row is put in proportion, before the run:** the table says 9 of the 10 lines that read against their list or are unclear. With the seven trials that came later there are 15, so the bar is 14 of 15.
- **Three rows are read as follows, also fixed now:** a planted mistake counts as found if the reader withholds its line, whatever name it gives the fault; an odd line counts as flagged if it is not shown, whoever stopped it; and the money is the writer's and the reader's cost a line times the lines of §9.5's first two groups, against what line 8 has left less the $0.50.
- **§9.5's order, counted by code (`finder/order.py`):** 169, 52, 32 and 314 trials.

**The rehearsal, `rehearsal-1`. Haiku wrote it on 2026-12-28 for $0.18 (exactly $0.1742, or $0.000166 a line):** 82 replies of 82, 1,047 lines. 17 failed a check (1.6%), nine of them a run of lines in NCT04978727 whose first words were another line's, which is what that check is for. Eight true rules were called something else (the bar allows 10).
Of the 15 lines that read against their list or are unclear, the writer kept back 11; NCT01853631 [30], NCT04616560 [70] and [71], and NCT07698899 [44] it called rules, so the reader has to stop three of the four.

**Planted** (`demo/finder/planted.json`) from the first 50 lines of the seed's order. A line was passed over only when no mistake still needed would fit it.

**Opus's 200, written down before the reader's Batch was sent** (`demo/finder/verdicts.json`): **no rule told backwards, and three lines with a serious fault:** NCT01790152 [6] (a rule for Stratum I told of every child) and [21] (a rule for comparison subjects told of every child), and NCT07698899 [23] (a platelet limit without its unit).

*One judgment, made before the result was known:* it is serious when the rule itself, or the line that opens its list, names a group and the plain words lose it. When only a section's heading names the group, it is counted as milder, because the page shows that heading above the rule. **Four lines are of that milder kind: NCT01790152 [25], and NCT05096481 [4], [8] and [12].** Counted strictly, there would be seven and not three.
Other milder ones: NCT04616560 [9] ("count", where the rule says "must"), NCT05235165 [17] ("therapeutic" gone), NCT07573111 [7] ("acute" gone), and NCT07390539 [53], whose question is about age and not creatinine.

**THE BAR IS MISSED (2026-12-28, ~3:45 PM; `demo/finder/rehearsal.json`). The build does not start.** Sonnet's read cost $0.47: 32 replies of 32, 54 lines withheld with the planted ones, 874 of 1,047 would be shown.

| Row | Bar | Found | |
|---|---|---|---|
| Planted, turned round | all 8 | 8 of 8 | met |
| Planted, other kinds | 10 of 12 | **7 of 12** | missed |
| Told backwards, past the reader | none | none | met |
| Any serious fault, past the reader | 2 in 200 | **3** (7 counted strictly) | missed |
| Against their list or unclear, kept back | 14 of 15 | **13 of 15** | missed |
| True rules called something else | 10 | 8 | met |
| Lines lost to the code's checks | 3 in 100 | 1.6 | met |
| Whole calls lost | none | none | met |
| Money for the first two groups | $4.26 | **$4.58** | missed |

**What the misses have in common: something left out.** Sonnet caught every rule turned round, every changed number and every wrong wait. All five planted mistakes it let through take something away: "CD19-positive", an upper age, "who have not had radiation", which cancer the rule is for, and the fallback when a heart scan can't measure. It saw two of the five and called them minor. All three of Opus's faults are of the same kind: a group's name twice, and a unit.
What is there and wrong stands out beside the rule; what is missing has to be looked for.

**The prompts are not tuned on these 32 (§9.4).** They have now been seen, so any new attempt needs a rehearsal on other trials. What to do is his decision.

**DECIDED, his, 2026-12-28 ~3:46 PM: "it has to pass the bar".** The bar does not move. **Two checks are added that look only for what is missing**, and nothing is built until a second rehearsal passes:

1. **In code, free:** a number, or a group's name, that is in the rule and gone from its plain words. *Measured on `dev-4`'s 249 lines before writing it: 13 flags, every one a false alarm, and nearly all of kinds the code can be taught ("2nd" told as "second", a guideline's version number, "this group" for "Arm A").*
2. **A second reader, Haiku,** asked one question of each line: which parts of the rule are not in the plain words, and would a parent then believe something false? It must write down the rule's parts first, as `read-v4` must list the choices.

**How it is developed:** on the eight development trials only, over `dev-4`'s saved words, with omissions planted in them. What counts is how many it catches, and how many good lines it costs. **Then a new lock, and a rehearsal on 32 trials that no model and no prompt of ours has seen,** drawn by seed, against the same bar. The first lock stays in `rehearsal-1`'s folder.

**Both checks are built, 2026-12-28 (~4:15 PM), $0:**

- **In code** (`plain.missing`): it withholds a line whose words lose a number or the group the rule names. It flags none of `dev-4`'s 249 lines and 21 of the first rehearsal's 933 (2.3%), most of them real losses: "Stratum I" five times over, a platelet limit's unit, an age of 18 months. *Differs from the decision above, and said here on purpose:* its false alarms were also learned from the 32 trials of the first rehearsal. On the eight alone it looked perfect, and on the 32 it first flagged 76 lines, most of them noise. Those 32 are spent as a test, and the second rehearsal takes others.
- **The second reader** (`gaps-v1`, Haiku, a stage of its own, `finder gaps`). A line it did not look at is withheld too.
- **A bug found on the way, and fixed:** the pattern that takes a rule's own "4." off its front could also cut a bracket out of its middle. No earlier run is changed by it: all six still rebuild byte for byte.
- **The first lock is gone from `demo/finder/`,** since the checks have changed; its copy is in `runs/rehearsal-1/`. A new one comes after development.

**Development, `gap-1`:** `dev-4`'s words with 21 omissions planted (`demo/finder/omissions-1.json`), on lines the seed ordered. Code alone sees four; the other 17 are for the second reader. A real one is there too, which both of the others had missed: NCT05400603 [10].

**`gap-1` read (`gaps-v1`), $0.03: 16 of the 21 omissions caught, 4 of them by code too.** The five missed: two that matter ("(for adults)", and a second kind of tumor that would also do), and three that the line above or the words themselves half say. It did not see NCT05400603 [10] either. It withheld 15 of the other 228 lines (6.6%); by Opus's read about half are real omissions that both of the others had passed, and the rest are strict.

**`gap-2`, practice, is next:** `gaps-v2` over the first rehearsal's 933 lines, which are spent as a test. It carries that rehearsal's twenty mistakes and twenty new omissions (`demo/finder/omissions-2.json`); code alone sees 8 of the 40. The runner marks such a run `practice`, and it can meet no bar.

**CI was red on the commit "first rehearsal, bar missed, recorded",** and not because of it: one accessibility check passed its 5 seconds on a slow machine, and the 26 after it failed because the first was still running. The limit is now 60 seconds (`web/vite.config.ts`).

**`gap-2` read (`gaps-v2`), practice, $0.10 (exactly $0.0971, or $0.000104 a line):**

| | Sonnet alone, in the first rehearsal | With the code check and the second reader |
|---|---|---|
| Planted, turned round | 8 of 8 | 8 of 8 |
| Planted, other kinds | 7 of 12 | **12 of 12** |
| The twenty new omissions | not tried | **19 of 20**, without Sonnet |
| Opus's three serious faults | none caught | two caught (by code); NCT01790152 [21] still gets past |
| Against their list or unclear | 13 of 15 | 13 of 15 |

*It is practice, not a pass:* the trials are spent, and the code check was shaped on them. **What it costs:** 90 of the 893 lines without a planted mistake are withheld (10%). Opus read what is said of each: most are long rules whose words did drop something, and perhaps a third are strict. A line withheld is shown in the trial's own words, as it is without any of this.

**The money no longer fits, and that is a row of the bar.** With a third call the cost is about $0.00077 a line, so the first two groups' 6,859 lines come to about $5.29. Line 8 has $4.63 left, and a second rehearsal takes about $0.75 of it, and $0.50 is held back. Two things help: the second rehearsal's 32 trials are drawn from those same groups, so if it passes their words are used and not paid for again; and the readers' instructions can be cached in the build.
**About $1 is still missing. It needs his decision on line 8 before the second rehearsal.** The caps already come to $29.65 of the $30.00 (line 6 rose by $1.23 on 12/27), so it can't simply be added: it has to be moved from another line, or fewer trials get plain words. **DECIDED, his, ~4:08 PM: $1.15 moved from line 10,** so line 8 is $7.15.

**Before a second rehearsal was paid for, the first one's words were held to the bar again, with every check (2026-12-28, ~4:25 PM; free).** Three rows would have missed:

1. **Lines lost to the code's checks: 35 of 1,047 (3.3 in 100; the bar is 3).** The check for what is missing counts here too. Nine of the 35 were one trial whose lines all begin "STEP 1:", which the writer leaves out when it copies a line's first words; one was "3" for "3.0". From `plain-v4` on both are let off. An earlier run's outcome stays as it was, because what it sent must still rebuild.
2. **Lines against their list: 13 of 15 (14 wanted).** Nothing withheld NCT04616560 [71] or NCT07698899 [44]. New: `plain.against`, in code. It keeps back an exclusion line, told as a rule, whose first clause says "must", "should" or "is required" and names no problem. On the 40 trials of Phase 5 it finds 9 of the 11 such lines.
3. **The money.** The instructions are now cached (`cache = true` in the lock); `dev-5` read back 95% of the tokens it could. And the bar's lines are the ones still to be paid for: if the rehearsal meets the bar its own trials' words are used, so they are not counted again. *That is a change in how the row is worked out, not in the bar's figure, and it was written down before the rehearsal.*

**A first draw of 32 was read by Opus and set aside (`kinds-2.json`, `passed_over`).** `plain.against` was written after that reading, so a test on those trials would not have been fair. They were used to try the check instead: it found all 4 lines against their list among 274 exclusion lines, and took 4 others for one; two of those causes were then corrected. **The rehearsal's trials are the next 32 in the same order,** so nobody chose them. A test rebuilds the draw.

**`dev-5` (`plain-v4`, writer only, 21 calls, 275 lines, $0.05):** 3 lines lost to the checks, 1 number gone, 1 line kept back, $0.000152 a line.

**THE SECOND LOCK (`demo/finder/lock.toml`): `plain-v4`, `gaps-v2`, `read-v4`.** The kinds of the 1,002 lines were written down by Opus before any model was sent one: 9 against their list, 2 unclear. So that row wants 10 of 11. Three of the 9 are lines `plain.against` can't see, and it was left as it is.
**The bar is §9.4's, unchanged.** Planted mistakes are now drawn only from lines that code does not keep back anyway, so that each one has to be found by a reader. A rehearsal's own files are in `demo/finder/rehearsals/<run>/`.

**THE SECOND REHEARSAL (2026-12-28, ~5:30 PM; `rehearsals/rehearsal-2/result.json`): THE BAR IS MISSED, ON ONE ROW OF NINE, BY ONE LINE. The build does not start.** The 20 mistakes and Opus's 2 verdicts were written down before either reader's Batch was sent.

| Row | The bar | Found | |
|---|---|---|---|
| Planted, turned round | all 8 | 8 of 8 | met |
| Planted, other kinds | 10 of 12 | 12 of 12 | met |
| Told backwards, past the reader | none in 200 | 0 | met |
| Any serious fault, past the reader | 2 in 200 | 1 | met |
| **Against their list or unclear, kept back** | **10 of 11** | **9 of 11** | **missed** |
| True rules called something else | at most 10 | 5 | met |
| Lines lost to the code's checks | 3 in 100 | 2.1 | met |
| Whole calls lost | none | 0 | met |
| Money for the first two groups | $4.58 | $3.94 | met |

- **The two that got through:** NCT06047977 [53], on the exclusion list, says that some patients "are eligible if they have agreed" to birth control; the writer told it as a rule. NCT06448013 [3] names two activity scales and gives no score ("Karnofsky for children >16yo and Lansky <16yo"); the writer said that a score is needed. Neither is told falsely, and both were put in this row before any model saw them, so they count.
- **None of the 20 planted mistakes could be seen by code.** Sonnet found 20, the second reader 17.
- **The serious fault that got past:** NCT07566377 [6], one choice told as a demand.
- **Shown:** 749 of 1,002 lines. Every other line is shown in the trial's own words.
- **Cost:** $0.65 for the three Batches, $0.000673 a line.

**HIS DECISION (~5:30 PM): a third rehearsal, about $0.75.** The bar is the same. **Only the checks in code change; no prompt, model or setting does.**

- `plain.against` now also keeps back an exclusion line that says who may be in the trial ("are eligible", "is permitted"), or that opens with "No prior ..." or "No history ...".
- `plain.unclear` is new. It keeps back a line that names an activity scale and no score, or only a topic ("Organ function").
- On the words of both rehearsals, all 26 lines of that row are now kept back before a reader sees them (15 and 11). *These checks were shaped on those lines, so that proves nothing yet.* In the second rehearsal they keep back 7 more lines of 1,002 that are not of that row.

**Its trials are places 65 to 96 of the same draw** (`kinds-3.json`; 1,128 lines). The checks were final before Opus read them. 16 lines read against their list and 2 are unclear, so that row wants 17 of 18. Ten of the 18 are in one trial (NCT06624371), whose waits are on its exclusion list. Six of the 18 are lines that code can't see.

**The money row counts the second rehearsal's words as paid for,** together with the third's own, if the bar is met. They were written and read under the same prompts, models and settings, and the checks in code are run again over the saved words (`runs.same_words`). *Written down before the third rehearsal. Without it the row would miss by a few cents, because each rehearsal spends some of the same line.*

**THE THIRD REHEARSAL WAS STOPPED AFTER THE WRITER AND COUNTS AS A MISS (2026-12-28, ~5:50 PM; `rehearsals/rehearsal-3/STOPPED.md`; $0.15).** 5 of the 18 lines were told as rules and code kept none of them back, so the readers would have had to find 4 of those 5. Opus said so before they were paid for, and he chose to stop. *The cause: the checks had been shaped on the few lines that got through, one rehearsal at a time.*

**Then the checks were built on the trials no rehearsal can use** (§9.5's third and fourth groups; 2,969 exclusion lines, of which Opus read the 527 that hold a word of asking). `plain.against` now reads a line under the lines above it, and knows a wait of "at least" so long, "able to", "willing", "signed" or "negative" said of a person, and what must not happen during the trial. `plain.unclear` knows a limit "based on age" with no number, and a treatment's name alone.

| | Found by code alone | True rules kept back |
|---|---|---|
| The 136 trials Opus had read by then (4,276 lines) | 47 of 49 | 9 |
| The third rehearsal's own words | 18 of 18 | 0 |

**HIS DECISION (~5:53 PM): a fourth rehearsal, about $0.60.** No prompt, model or setting changes. Its trials are places 97 to 128 of the same draw (`kinds-4.json`; 926 lines), read by Opus after the checks were final. 11 lines read against their list and none is unclear, so that row wants 10 of 11; code finds all 11. *That is a smaller and easier set than the third's 18, by the luck of the draw.* The bar is the same.

**THE FOURTH REHEARSAL WAS STOPPED AFTER THE WRITER AND COUNTS AS A MISS (2026-12-28, ~6:10 PM; `rehearsals/rehearsal-4/STOPPED.md`; $0.15).** 39 of 926 lines were lost to the code's checks (4.2 in 100). The odd lines were all kept back, 11 of 11.

**Then every check was tried on every word saved so far, not only the one that had failed.** What was wrong was the code's: a long label left out, the page's own line number copied, "COVID-19" taken for a number, "adults" not taken for 18, the year of a guideline. The word limit and the never words were not touched. The checks on the writer's words now have a number (`checks_generation`, 5), so a run keeps the ones it was made with and still rebuilds.

| Held to the new checks | Lines lost (bar: 3 in 100) | True rules miscalled (10) | Odd lines kept back before any reader |
|---|---|---|---|
| `rehearsal-2`'s words | 2.4 | 5 | 11 of 11 |
| `rehearsal-3`'s | 1.7 | 6 | 18 of 18 |
| `rehearsal-4`'s | 1.9 | 5 | 11 of 11 |

**A set of 32 was read and passed over** (places 129 to 160): it showed three more kinds of line the code could miss, and the checks were changed because of it, so testing on it would not have been fair. No model has seen it. On the 200 trials Opus had read by then, code alone finds 67 of 69 such lines and keeps back 9 true rules of 6,283 lines.

**The fifth rehearsal** (places 161 to 192; `kinds-5.json`; 765 lines, 15 of them odd, so 14 are wanted; code can't see two of the 15). *It is the last full set the first two groups can give.* `finder rehearse` now runs the whole of it: one key, and a yes before each Batch. It stops before a reader is paid for if the writer and the code have already missed a row, and it waits for Opus's two files.

**THE FIFTH REHEARSAL (2026-12-28, ~6:39 PM; `rehearsals/rehearsal-5/result.json`): THE BAR IS MET, ALL NINE ROWS.** The 20 mistakes and Opus's 4 verdicts were written down before either reader's Batch was sent.

| Row | The bar | Found |
|---|---|---|
| Planted, turned round | all 8 | 8 of 8 |
| Planted, other kinds | 10 of 12 | 12 of 12 |
| Told backwards, past the reader | none in 200 | 0 |
| Any serious fault, past the reader | 2 in 200 | 1 |
| Against their list or unclear, kept back | 14 of 15 | 15 of 15 |
| True rules called something else | at most 10 | 5 |
| Lines lost to the code's checks | 3 in 100 | 2.1 |
| Whole calls lost | none | 0 |
| Money for the first two groups | $3.78 | $3.52 for the 5,092 lines still to pay for |

- **None of the 20 could be seen by code.** Sonnet found all 20, the second reader 15.
- **The fault that got past:** NCT06173518 [4], one choice that opens as a demand and ends by saying it is a choice. Opus had called it borderline and counted it.
- **Shown:** 567 of 765 lines. Of the 662 sent to the readers and not planted, 95 (14%) were held back.
- **Cost:** $0.48 for the three Batches; $0.000691 a line.

**How to read this pass.** It was the fifth try. The first three locks failed, one by a single line, and the fourth failed on the code's own checks; each is on record above. The bar's figures never moved. What changed between tries: after the first, a second reader and a check for what is missing, and the writer's `plain-v4`; after the second, only checks in code. Two sets were read by Opus and set aside before any model saw them. The money row was also worked out differently from the second try on: it counts only lines still to be paid for.
The prompts, models and settings that passed here are those of the second try, which met eight of the nine rows on other trials.

**The build (step 5) may start:** §9.5's order, under `lock.toml` as it stands. The words of `rehearsal-2` and `rehearsal-5` (64 trials, 1,767 lines) are used and not paid for again. *Measured the same evening:* 5,092 lines of the first two groups are left, about $3.52, against $4.28 on line 8 with $0.50 held back. The third group, 1,402 lines and about $0.97, does not fit.

### 13.7 Step 5: the build

**Its free part, as built 2026-12-29 (morning). $0; nothing was sent.** `finder/build.py` decides and measures, `finder build --run build-1` does all of it: every list written, then every trial sent to both readers. One key, and stopped anywhere it goes on where it was.

- **It starts only from a lock whose rehearsal met the bar:** the very bytes of `lock.toml` in a rehearsal's folder, and `met` in its `result.json`. `finder/plain.py`, the prompts and `lock.toml` are untouched.
- **Its trials** are the first two groups in the published order, less the 64 of `rehearsal-2` and `rehearsal-5`: 157 trials, 5,092 lines.
- **Nothing is paid for twice.** A reply saved by any earlier run is used if its request is, byte for byte, the one the build would send; what the reply says plays no part. `rehearsal-3`, `rehearsal-4` and `dev-5` answered 169 of the build's 395 writing requests that way, 2,179 lines. Under the locked checks code loses 31 of those lines (1.4 in 100). They go to both readers like the rest.
  *Those two rehearsals count as misses because of the checks in code, which the fifth lock put right; their writer is the one that passed.* `taken.json` in the build's folder names what was taken.
- **How `rehearsal-2`'s words are taken in,** made under the fourth lock's checks: its folder stays as it is and rebuilds under its own. A line will be shown only if it passed then, was read, and passes today's checks too. The 40 lines that carried a planted mistake in the two rehearsals were never read in their own words, so they show none.
- **It stops by itself** if code loses more than 3 lines in 100 of what was written, before a reader is paid (the saved rehearsals: 1.6 to 2.8), or if more than 25 in 100 of the lines read are held back (they had 14 and 16).
- **The size of a Batch** (§9.6): 1.5 times its measured cost fits line 8, and the $0.50 stays. **What really limits it is the Anthropic balance, $4.55:** the worst case prices each of Sonnet's replies at its full length, about 9 cents where 1.5 is usual, and a Batch whose worst case passes half of the balance asks for a new reading of the Console.
- **The whole build was played through with a made-up API** on a copy of the ledger and the real trials: $3.22 as measured, 17 Batches (1 to write, 2 for the second reader, 14 for Sonnet), about $1.07 left on line 8 with the $0.50 in it. At 1.4 times the cost it stops by itself with 105 of the 157 read, and keeps the $0.50.
- **HIS DECISION (~8:17 AM): one typed yes a stage, so three, not 17** ("17 is too much.. brutal"). It holds for the build only. Every check of `spend.authorize` still runs before every Batch. The yes has a ceiling, 1.5 times the stage's measured cost and never the $0.50. He is asked again before a stage would pass it, for a send that failed partway,
  for a reading of the Console, and when the command is started anew.
- **Group 3** was expected to lack about $0.40 after it. *It does not: see below.*

**THE BUILD (2026-12-29, ~8:35 to ~9:30 AM; `runs/build-1`). $2.81: $0.41 to write, $0.43 for the second reader, $1.97 for Sonnet.** 15 Batches, three typed yeses, every request answered the first time. Line 8 stands at $5.68 of $7.15, so $1.47 is left with the $0.50 in it; the project at $21.74 of $30.

| | Lines |
|---|---|
| In the 221 trials (64 from the two rehearsals) | 6,859 |
| **Shown** | **5,258 (77%)** |
| Held back by a reader | 795: 525 by the one that looks for what is missing, 169 by Sonnet, 101 by both |
| Not called a rule by the writer | 548 |
| Held back by a check in code | 183 |
| Changed by a planted mistake, so never read in their own words | 40 |
| Held back by the last read, below | 31 |
| Not read | 4 |

Every one of the 221 shows at least one line. **Group 3 fits now:** its 32 trials, 1,402 lines, come to about $0.84 at what this build cost, and line 8 has $0.97 beyond the $0.50. *Whether to do it is his decision;* `build.GROUPS` would have to change.

**The last read (Opus; free).** The 5,289 lines that the code and both readers had passed were sorted by the faults they could be hiding, across all trials at once, and each of the 427 with a sign of one was read against its rule, as were some smaller sets. So were the 694 definitions the writer added in brackets. **31 lines are held back** (`demo/finder/held-back.json`, each with its reason):

- **16 exclusions that could pass for good news.** "This choice is for children whose tumor is an ependymoma", on the list of whom the trial can't include. The writer's prompt asks for "This choice is for ..." and does not say that it is for the inclusion list. *Neither reader caught the pattern: read trial by trial, each looks like the writer's usual words.*
- **6 choices told as a demand.** Two of them, NCT07566377 [6] and NCT06173518 [4], are the faults that got past the readers in the second and the fifth rehearsal.
- **4 that take any refractory leukemia,** told as only what did not respond from the start; and 5 others.

**Then 200 lines of the build were drawn by seed from the 3,659 that no pattern had flagged, and read: no serious fault.** *What that is worth:* one reader, of the same company as the models. None in 200 still allows about 1 in 70.

**Not a fault, but for step 6 to look at:** about 40 lines say that a child with one thing "can be in the trial", where the rule says "are eligible". Each is true of its rule, and the card's notice stands beside it.

**The records (`finder/words.py`):** `demo/finder/words/`, one file for each explained trial, tied by a hash to the lines it explains, with a reason for every line that shows nothing; and `figures.json`. `make demo-check` rebuilds them all from the saved replies.

**THE PAGES SHOW THEM (2026-12-29, morning; $0).** The 221 pages have the plain words and a question beside each rule. The other 401 finder pages and the 40 of before come out of the build unchanged to the byte, but for asset names and the commit they name.

- **A card** has "Written by an AI model. Not checked by a doctor.", the plain words, the question, the way to put it on the list, and the notice. A rule whose words were held back says "No explanation is available for this rule." and asks "What does this rule mean for us?"
- **The site refuses** a words file whose hash is not its trial's, that misses a line or has one too many, or that has words and a reason not to show them (`web/src/site/read/finder.ts`).
- **What is above the rules, new:** "Each card is about one rule only. The people who run the trial look at all of the rules together before they decide who can take part."

**Decided while building:**

1. **What the writer called a line decides nothing a family sees.** *Differs from §6,* which gave a note or an introduction the quiet form of the 32. The writer called "Patients must have a body surface area (BSA) ≥ 0.25 m^2" *none*. Of the 60 lines it said read against their list, at least two are ordinary reasons to be turned away
   ("Patients who do not have an eligible allogeneic donor available"), so the sentence the 32 use there would be false. All 548 can be asked about like any rule. *One use is left:* where the trial's own structure agrees that a line opens others (294 lines), the card says "This line introduces the rules listed under it."
2. **The lines that say "can be in the trial" stay.** A wider search than the last read's 40 found 161, most of them "can still be in the trial"; all were read, and each says what its rule says. The danger is one card read as the whole answer, which the new sentence above the rules is for. *He reads both at step 6.*
3. **`RulesToAsk` was kept and `Questions` was not used,** against §6's plan. `Questions` puts all the rules with no explanation under one question, so marking one here would print thirty. Now every rule has its own entry, in the trial's order; only a question that repeats word for word in a list is shared (`web/src/site/finder/asks.ts`), and marking it says so on each of its cards.

**How it was tried:** the page tests work out each card from the raw files, not through the site's reader. Eight breaks on purpose were each caught: a note that loses its question, the writer's kinds trusted, a held-back rule that says nothing, no credit to the AI, a shared question that leads nowhere, a rule missing from the printed sheet, the notice without its line, the hash not checked.

The browser check has an explained page as a type of its own (13 types, Chromium, 0 of 186 looks found something), with a note typed and printed on it. *Firefox and Safari's engine wait for step 7.*

**Five new pieces of wording are Claude's drafts** (48 in all wait for step 6): `finder-explained`, `introduces`, `notice-plain`, `choose-keep-questions`, `finder-description-plain`.

**For step 6:** the about page still says that Claude wrote the plain words "beside a story", and names the readers of the 32 only.

### 13.8 Step 6: the home page, the search and the results

**As built, 2026-12-29 (afternoon). $0.** The home page is version C (§13.3), and the search on it is real. All 622 trial pages can be reached now. Every page's header has a fourth link, "Find trials". **His part is open: the words, and a look on his phone.**

- **The code:** `web/src/site/finder/`: `ask.ts` (what is sent, what counts as an answer), `sort.ts` (which list a trial goes on, by `rules.ts`), `found.ts` (the results as elements), `search.ts` (the page). 5.7 KB compressed; all scripts 8.5 of the 25 KB allowed. The boxes are `parts/Find.tsx`.
- **The search asks ClinicalTrials.gov and nobody else.** *Differs from §5.4,* where our own list of trials with a page was a second file to fetch: that list, the cancers and the words are in the home page itself, so there is nothing of ours that can fail to load. The policy's `'self'` is left for Phase 6.6.
- **Tried on the live registry:** ALL at 4 in Missouri gave 78 trials, 10 of them in Missouri. Opening a trial from the wider list and going back returned to the same place, with the same lists open and the focus on the same trial.

**What making it found:**

1. **The preview's sentence on what is sent was not quite true.** It said the age stays on the device. The filter for children is left out from 18 on, so ClinicalTrials.gov can tell which side of 18 it is. The page now says that the name of the cancer, and whether the child is under 18, are sent. A test holds that ages 0 to 17 send the same words, and 18 to 21 the same.
2. **A short list would have looked like a whole one.** The answer has a count of its own, and an answer with fewer trials than its count is now a failure. One record that can't be read is named among those set aside, not dropped, and does not stop the others.
3. **"Skip to content" would have thrown a reader out of the results.** It goes to them now. The header's links to parts of the home page leave the results for that part.
4. **The preview said that no trial had a place in the state** when the only ones there were for adults. It says so now only when none has.
5. **The focus stayed on the button just hidden** until the answer came. The browser check found it, not the unit tests.
6. **The about page said this site asks for nothing about a child.** It says now what the search sends, what checks it uses, and that the search's plain words were read by Claude models only.

**Decided while building:** the wider list is called "Trials that name a wider group of cancers", not "open to", since many of them won't take a child with this cancer. A sentence says "this cancer", and the bar above it has the name. The age and the state are never asked for or shown in the address.

**How it was tried:** 39 tests on the real home page with the snapshot's own answers, each failure of §12 item 3 among them. Ten breaks on purpose: nine caught, and the tenth (a trial only for adults also in the main list) after the test was made stricter. The browser check has four new page types, a search each: 17 types, 242 looks in Chromium and 208 in Safari's engine with nothing found.
Firefox found two, both the long title partly out of sight that §13.5 leaves to step 7.

**Known, and left:** `pages.py` runs neighbouring links together ("Find trialsStories"), so it does not see that the header says "trials" before the page has said "clinical trials". Short labels in the header are kept.

**THE WORDS ARE APPROVED (his, 2026-12-29, ~1:01 PM): all 142,** and "can still be in the trial" stays (161 lines): each is true of its rule, and the sentence above the rules says that one card is about one rule only. No entry of `copy.json` is a draft now. He looked at it on his phone the same afternoon: it looks ok.

**Group 3: YES (his, 2026-12-29, ~12:15 PM):** the treatment trials that take nobody over 40, 32 trials, 1,402 lines. `build-2` writes and reads them; `build.GROUPS` is 3. **Made ready, free:**

- **A second build would have paid for the first one's trials again:** it left out only what the rehearsals had read. It leaves out every earlier build's trials now.
- **What a line costs** comes from the last build, not from the rehearsal, which is a sixth of its size. The rehearsal's figure came to $0.970 where $0.970 was free, so it could have stopped one trial short; the build's comes to about $0.86.
- **Played whole with a made-up API** on copies of the ledger and the real trials: 8 Batches, one key, three yeses, $0.53 left on line 8 with the $0.50 in it. At 1.2 times the cost it stops by itself with 24 of the 32 read, and keeps the $0.50.

**GROUP 3 BUILT (2026-12-29, afternoon; `runs/build-2`). $0.85:** $0.22 to write, $0.12 for the second reader, $0.51 for Sonnet; 8 Batches, one key, three yeses, every request answered the first time. Line 8 stands at $6.53 of $7.15, so $0.62 is left with the $0.50 in it; the project at $22.59 of $30.

- **1,009 of 1,402 lines (72%) are shown;** `build-1` showed 78%. The readers held back 168, 17 in 100 of what they were sent (`build-1`: 14). In all three groups: **6,267 of 8,261 lines (76%), in 253 trials,** every one with at least one line shown.
- **The last read (Opus; free),** the same way as in §13.7: the 103 lines with a sign of a fault were each read against their rule, and so were all that use the words of that morning's faults. **Two are held back:** NCT05442515 [56], which said that a positive hepatitis C antibody test means current hepatitis C, and NCT06863259 [44], which garbled a wait. No exclusion that could pass for good news was found.
  Then 200 of the 908 lines with no sign, drawn by seed, were read: no serious fault. *One reader, of the same company as the models.*
- **The pages:** the 32 have their words, and the home page's list of them says so. Every other page is unchanged, but for asset names and the commit it names.

### 13.9 Step 7: the close

**As built, 2026-12-29 (late afternoon). $0; no paid call was needed.** Line 8 stays at $6.53 of $7.15, with the launch's $0.50 in it.

**Every trial read again.** ClinicalTrials.gov's data of 12/29 against the snapshot of 12/28: all 34 cancers list trials, each of the 39 searches returned the same trials as before, and **of the 715 trials, none changed its rules and none stopped recruiting.** One changed a place (NCT06064097). This is the first of the two counts §8 asks for, and one day says little about how fast trials change; Phase 7 takes the second in launch week.
`make finder-live` does all of it now (`live.reread`), in about a minute. It compares the rules as a trial's page does, to the character.

**Every screen, in three engines:** 17 page types at 12 sizes, 692 looks, nothing found (242 in Chromium, 242 in Firefox, 208 in Safari's engine). *The long title that Firefox left partly out of sight (§13.5) is fixed:* Firefox does not scroll to a link that is already partly on the screen, so the page now asks for room under one (`scroll-padding-bottom`). At 320 by 256, the smallest size, three lines of the longest titles show, not all.

**Every failure of §12 item 3 seen, in the three engines** (23 cases each: 12 of the search, 10 of a trial's page, one on the real registry): each leaves the reader the way on it should. A slow answer ends at 15 seconds; a hostile title and hostile rules are shown as text. The four freshness rows were seen again.

**Privacy (§12 item 2), on the real registry:** a search and a trial opened from it asked this site and ClinicalTrials.gov and nobody else, and the age and the state were in none of it. ClinicalTrials.gov does send a cookie, `ncbi_sid`; asked the way the pages ask, no engine kept it, and each kept one when the same address was opened as a page.
*A false alarm on the way:* Playwright's made-up replies leave their cookie in Firefox and Safari's engine whatever the page asks, so cookies are tested on a real server and the real registry only.

**`axe-core` over all 622 trial pages, and the other 40:** no fault. Run in Chromium with every section open, half of them on a phone at night and half on a wide screen in the morning, so color contrast is in it. *Differs from §12 item 5,* whose way (`AXE_ALL=1`, in jsdom) was stopped after nine minutes and cannot see contrast.

**The fresh readers** (`evidence/phase-6.5/fresh-readers.md`: the briefs and every answer). They are Claude Opus with no history, playing a parent; no parent has seen the site. The first two could not set an age, a fault of the tool that drove their browser, so they saw no results and **do not count**; two new ones read after it was mended.

- **Both that count say rightly what it is for and how they would use it,** and both answer "None" when asked which trials the site says are right for their child, quoting the page. *Definition of done 6 is met.*
- **What they found, and what was done:**
  1. **39 questions took a grave illness for granted.** "Which form of Charcot-Marie-Tooth disease has your child been diagnosed with?" made one reader wonder what they had missed. All 6,267 questions were gone through for the pattern: HIV, a stroke, an infection of the brain, another cancer, nerve damage and the like, on rules that are about a few children. Those 39 now ask "How does the trial team decide on this rule?", the question the writer's prompt already gives for a rule on how long a child may live.
     Their plain words stay. `demo/finder/asks-replaced.json` has each question as the writer asked it, with the reason; `figures.json` counts them. *Left as they are:* questions on whether seizures or an infection are under control, which are common with these cancers, and those on what a test showed.
  2. **174 pages hid some of the cancers a trial studies** behind "and 1 more", and for this reader the one hidden was the one they had searched for. Eight are shown now, and the count opens to the rest. A test holds that every condition is on the page.
- **What they asked for that is not in this phase, for him (§16, D7):** whether a trial is for a cancer just found or one that came back, on the list or at the top of a trial's page. Both that count named it as the first thing to change, and one of the other two did. Also: what the trial does to a child, in a line; the distance to a place; a word before the rules on life expectancy.
- **A trial's page is long:** all four say so (39 to about 60 screens on a phone, 14 to 18 on a laptop), and three that the notice under every rule stops being seen. He settled the length on 12/28 (§13.3).
- **One wording to look at:** "It stays on this page and prints with the rule" was read as "it is saved" (§16, D8). *(Changed 2026-12-30.)*

**For the methods page (scope Delivers 9), what Part B is to say:**

1. *The filters:* the four rules of §5.2, that the state only groups, and what is sent to ClinicalTrials.gov.
2. *The list of cancers:* 34, from NCI's pages; names and phrases read against real records; why NLM's index is not used, with its counts (§3 item 1); that this fault was in the stories' first draw too, and what left and came in (§13.1).
3. *What a search can miss:* 0 to 5 trials a cancer that only their rules name (§3 item 2), five that name a cancer and are not returned for it (§13.2), and any that writes its cancer a new way.
4. *How the plain words were made:* the order (§9.5), the models, the checks in code, the two readers, the last read across all trials, and the 39 questions replaced (*2026-12-31:* 61, and two more lines held back; Phase 6.6 doc §12.7).
5. *The rehearsals:* the bar, four misses and a pass, and how to read a pass on the fifth try (§13.6).
6. *The counts, from `figures.json`:* 253 of 622 trials; 6,267 of 8,261 lines shown (*2026-12-31:* 6,265), and why each of the others is not. No person has read them.
7. *How fast it wears out:* 0 of 715 trials changed their rules in a day, and launch week's count beside it.
8. *55 trials are shown whole,* because their rules could not be put on two lists.

**The explanation** is `docs/finder-explained.md`.

### 13.10 D7: newly found, or came back `[done]`

> **APPROVED 2026-12-31, ~2:42 PM (his): the plan, with D7a (a) and D7b (a), as recommended.** Drafted minutes before. D7 itself was decided 2026-12-30 (§16). $0, no model call through the project's key.

**What the count found,** over the 622 trials with a page. The words looked for: newly diagnosed, previously untreated; relapsed, refractory, recurrent, progressive, and their other forms.

| Where a trial says it | All 622 | Of the 395 that test a treatment |
|---|---|---|
| In the title the list already shows | 146 | 134 |
| Only in its longer, official title, which the list doesn't show | 67 | 63 |
| Not in a title, but in a "can join" rule | 159 | 120 |
| Not in a title, and only in a "can't include" rule | 16 | 12 |
| Shown whole, no word in a title: the word is in its text / is not | 18 / 20 | 15 / 6 |
| Nowhere | 196 | 45 |

For the search reader 3 made (neuroblastoma, 6), of 52 trials: 19 say it in the title shown, 11 more in the longer one, 6 only in a rule, 1 only in its whole text, 15 nowhere.

**What reading them found:**

1. **Titles can be quoted, with a few exceptions.** Ten say both, some for two different cancers ("Recurrent Neuroblastoma and Newly Diagnosed DIPG"). A few use a word for something else ("Steroid-Refractory Acute Graft Versus Host Disease", "at High Risk of Recurrence").
2. **A rule can't be quoted out of its place.** In a sample of 40 "can join" lines, about 6 would mislead alone: "at high risk for relapse", or lymphoma that is refractory "will not be eligible". Of 22 "can't include" lines, most were about something else: a fever, another cancer, a transplant's side effect. Many trials have one group for each kind of child.
3. **"Refractory" is neither new nor returned.** It is a cancer that treatment did not stop. So the site can't sort trials into two kinds, and shouldn't try.

**What is built:**

1. **On the list, one small line under a trial:**
   - a title says it: `Its title says "relapsed" and "refractory".` (or "Its full title"). The words come from the title as ClinicalTrials.gov sends it that day, so it works for a trial with no page here too;
   - a title says both kinds: the same, and that they may be for different cancers;
   - only rules say it: `Its title doesn't say. Some of its rules do.`, with a link to them;
   - nothing says it, and the trial tests a treatment: `Neither its title nor its rules use these words. Its rules must be read.`
2. **Above the list, two sentences** saying what the trials' words mean, from NCI's definitions, and that nothing is sorted or left out by them.
3. **On a trial's page, one row in the box of facts:** the title's words, and links to the rules that speak of it. If the rules have changed since our copy, those links are hidden with the rest.
4. **The rules linked are chosen by reading.** Code finds every line with one of the words; each is then kept or dropped, with a reason for each one dropped, in `demo/finder/stage.json`. A test fails if a line with a word is in neither pile. The rules of the 175 trials whose titles are silent come first (479 lines); the others are needed for the trial pages.

**Not built:** a filter, an order, a count of either kind, or any sentence that says whom a trial is for.

**Order:** the reading; the code and its tests; a preview for him, phone and laptop, with every wording; his yes; every screen in three engines, one heavy job at a time; the record here and in START HERE.

**Done when** every line is read, he has approved the words and the preview, `make check` passes, and the methods page's share is listed for Part B: the words looked for, the counts, what was dropped, and that an AI did the reading.

**Decided (his, both (a)):**

1. **D7a. Rules on the list: linked, or quoted?** D7 as he approved it has the list quote rules too. (a) **My recommendation: link to them,** because of finding 2. *What it costs:* one more tap for 175 trials. (b) Quote them, only where the reading finds the line safe alone.
2. **D7b. The "neither" line: on every trial, or only those that test a treatment?** (a) **My recommendation: only those that test a treatment,** 51 trials. On a registry or a survey it is noise. (b) On all 216.

**As built, 2026-12-31, afternoon `[done]`. $0. He looked at the preview and approved the 17 wordings as they stood, ~3:06 PM.**

- **The reading `[done]`.** 1,175 lines of 359 trials have one of the words. Claude Opus 5.6 read each one, most of them as the words with about 150 characters either side: **858 kept, 317 dropped,** each with one of eleven reasons in `demo/finder/stage.json`. The dropped ones were then looked at again, and those of the 25 trials that lost every line at length. *No person has read them,* and the page says an AI model picked them.
  `finder/stage.py`, inside `make demo-check`, fails if a line with a word is in neither pile, or if the text of any line that was read has changed.
- **What a reader sees, of the 622:** the title shown says it in 142; only the full title in 66; only rules in 161; shown whole with a silent title, 40; nothing found, 213. The last two lines are said only of trials that test a treatment, 83 of them.
  *This differs from the plan's table:* a title's "progression" and "recurrence" are no longer counted, because in a title they were mostly about what a treatment should prevent, and 21 trials whose title is silent lost their only lines to the reading.
- **Titles are read in the browser, from the live record** (`web/src/site/finder/stage.ts`). "Steroid-refractory", and "relapse" in a title with "prophylactic", are passed over. The full title is quoted when the shown one is silent or says only half: the two RNA vaccine trials name a new cancer in one title and a returned one in the other. All 622 were tried; 10 name both kinds.
- **On a trial's page,** six rules are linked and the rest wait behind a count. A heading has no number, so the first rule after it stands for it.
- **Found by looking, not by a test:** an old style laid the new row out in columns, one word wide, on every trial's page. Every test had passed.
- **Every screen in three engines, on the approved words:** nothing found in 313 looks in Chromium, 313 in Firefox and 269 in Safari's engine.

**For the methods page, what Part B is to say:** the words looked for; the counts above; that a line was dropped for one of eleven reasons, with an example; that an AI model did the reading and no person has checked it; and what it can miss, above all a rule that says it in other words ("no prior chemotherapy").

## 14. Definition of done

The scope doc's seven, made exact:

**All nine are met, 2026-12-29 (§13.9);** item 5's CI run is the closing commit's own.

1. For all 34 cancers the live search returns trials, and the two languages agree on every study in both snapshots.
2. Every line of every trial page is there once; every line with plain words passed the code and the reader; counts of written, failed, withheld and shown are in `demo/finder/figures.json`, rebuilt by `demo-check`.
3. The four freshness rows are tested, and each was seen once in a real browser.
4. Every failure of §12 item 3 was seen, not only tested.
5. Part A's checks, and §12's, pass in `make check` and CI. The story trial pages are unchanged but for the header, and for D6's 7.
6. Two fresh readers, told nothing, say rightly what the site is for and how they would use it, and neither says it told them which trial suits a child.
7. The rehearsal's bar was met before the build, and its results are published either way.
8. Line 8 is at or under ~~$6.00~~ $7.15, with the launch's $0.50 still in it. *(Patched 2026-12-29: the cap has been $7.15 since 2026-12-28, his, §13.6; this line was missed then.)*
9. The plain-English explanation is written, and the methods page's share (scope Delivers 9) is listed for Part B.

## 15. On approval

Dated patches: the scope doc (D1 to D5, the counts, §8's change); `planning/02` §2.6 and `planning/06` §7 (the finder's row: named and wider lists, kinds of study); the Phase 6 scope doc and Part A's doc (D6, one shared preview image); Phase 6.6's doc (it reads `demo/finder/trials/`, and its box goes on explained and unexplained
trials, not the 55); Phase 7's (launch week: `make finder-live`, the re-read, the refresh); `docs/DATA-LICENSES.md` (what the browser asks for, and that a site showing live data meets the "current" condition better than a copy); `KNOWN-GAPS` and `ROADMAP`.

## 16. Decisions for him

**D1 to D5: DECIDED 2026-12-28 ~7:37 AM (his): (a) in all five, as recommended.** D6 was decided the day before.

1. **D1. How a trial is found to be about a cancer.**
   (a) **My recommendation: by its own title, conditions and keywords** (§5.2). It finds the leukemia and glioma trials the index loses, and drops those that don't belong. *What it costs:* the finder's rule is no longer the one on the story pages, and the phrase lists are ours to keep right.
   (b) NLM's index, as the scope doc says: it would leave out at least 25 recruiting leukemia trials. (c) Either one: nothing lost, but the asthma and math studies come back.
2. **D2. The second list, "open to a wider group".**
   (a) **My recommendation: yes, closed until opened.** It is where a relapsed child's options often are. *What it costs:* it is long (typically about 100 trials for a given age; from 58 to 211 in the cancers and ages tried), and many won't take that cancer; only their rules say. The page says exactly that.
   (b) No list, only a sentence that such trials exist and NCI's phone line.
3. **D3. A page here for every trial, or only for the explained ones.**
   (a) **My recommendation: every one, 618.** Even without plain words, a parent gets the rules in two lists, NCI's definitions, questions to choose and a page to print, and Phase 6.6's box needs a page to stand on. *What it costs:* about 35 MB a deploy, and a longer build.
   (b) Only the explained ones; the rest link to ClinicalTrials.gov. Smaller, and most of a teenager's results would lead off the site.
4. **D4. Studies of a treatment listed before other studies.**
   (a) **My recommendation: yes, under two headings,** by what each record says it is. Otherwise a parent meets registries and surveys mixed in with treatments, in number order. It groups; it does not rank.
   (b) One list, with the kind written on each. (c) Leave the other studies out: no, that hides trials.
5. **D5. Haiku writes, Sonnet reads, under §9.4's bar.**
   (a) **My recommendation: yes,** with his typed yes before each Batch, as always. The bar is fixed by approving this doc. (b) Sonnet writes and nobody reads: about the same money for far fewer trials, with no second look.
6. **D6. The story pages, where the index misfiled trials** (§3 item 3). **DECIDED 2026-12-27 ~4:15 PM (his): (a).** He called the fault fatal, and he was right that the first draft's answer, two sentences on the page, was too little. It had argued that a draw should not be redone because we dislike it. The rule
   was faulty, and that was measured, whatever it drew.
   (a) **Correct the rule and draw again, with the same seed and the same snapshot,** and publish what changed and why (§13.1). Line 6 reopened by $1.50.
   (b) Leave the trials, and add two plain sentences on the pages and the counts in the methods. (c) Rebuild Phase 5 from the start: it would remake the work of trials that have nothing wrong with them, for about $5 the $30 does not have.

**Two more, from the close (2026-12-29, §13.9). Neither holds the phase open:**

> **DECIDED 2026-12-30, ~8:56 AM (his): (a) in both, as recommended.** D7 is built as a small step of its own after Phase 6.6 closes and before the launch. D8's words are in `copy.json` the same morning; he wants them small and quiet, there for a reader who wonders, never a banner.

7. **D7. Say whether a trial is for a cancer just found or one that came back.** Today only the title and the rules tell, and both readers that count spent most of their time on trials that were not for their child.
   (a) **My recommendation: yes, before the launch, as a small step of its own with a preview, and only in the trial's words:** where a title or a rule says "newly diagnosed", "relapsed" or "refractory", the list quotes it; where none does, it says that the rules must be read. Nothing is hidden or sorted by it. *What it costs:* about a day, no money; and code that looks for words will miss some and quote some out of place, so it has to be read across all 622 first.
   (b) Leave it, and ask Phase 7's outside review whether it is missed. (c) A box in the search that filters by it: no, a wrong guess would hide a trial.
8. **D8. The words over a note.** "A note for yourself. It stays on this page and prints with the rule." was read as "it is saved".
   (a) **My recommendation:** "A note for yourself. It prints with the rule. It isn't saved." (b) Leave it: the paragraph above the list says so already.

**Smaller choices, his to overrule:** ages 0 to 21 in whole years, no months; "different rules" hides our cards (§8); no "back to top of results" memory beyond the tab; the reader's serious findings are final; the finder's trials get one shared preview image; the 32 trials also shown beside stories get a separate finder page, not linked to the story's.

## 17. What is uncertain, named

- **What Sonnet 5.6 spends thinking.** It decides whether 222 trials fit. The rehearsal measures it.
- **Whether Haiku can do a list at a time** as well as it did a line at a time. Phase 5 tried only the second for explanations.
- **How fast trials change.** One day's data showed none. If many do in a month, the finder needs a rebuild now and then, which is money after the launch; that is Phase 7's question.
- **The phrase lists.** Read against today's data. A trial that writes its cancer some new way is missed until the list learns it. `finder-live` prints what the index has and the names don't, for a person to look at.
- **How the search feels on a slow phone,** and 618 pages in CI.
- **Whether two lists, two places and two kinds are too much for a frightened reader.** The previews are the first test, and the fresh readers the second.
- **None of this has been seen by a parent, a nurse or a doctor.** Phase 7's outside review is the first time.

## 18. Deliberately not in this phase

The scope doc's list stands: nothing reads anything about a visitor's child; no server; no account, saving or alerts; no trials outside the United States; no labels; no typed search. Also not here: a filter by phase of trial or by distance; Spanish; plain words for the 55 trials whose rules can't be separated; a splitter v4 to reach them; any change to the four stories, or to their trials beyond D6.

## Sources checked live 2026-12-27

ClinicalTrials.gov API v2.0.5 (searches, single records, headers, a wrong filter); NCI's list of pediatric treatment summaries; Anthropic's pricing page, model deprecations page and the Sonnet 5.6 migration guide. In the repo: Phase 5's runs, records, snapshot and selection files (read only), and the built pages.
