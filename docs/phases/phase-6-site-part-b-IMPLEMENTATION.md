# Phase 6 — The Site, Part B (the results and methods pages, and the checks behind them): IMPLEMENTATION

> **APPROVED 2027-01-01 ~9:16 AM (his), D1 to D6 all as recommended (§13).** Drafted the same morning (Opus).
> Written from the approved scope doc `phase-6-site.md` (Delivers 7 to 9 and 16, decisions 4 and 5, its amendments); `planning/06` §4, §5, §7 to §10; `planning/07` §1 to §13; the deviations log; the results files as committed;
> Phase 3's, 4's and 5's as-built notes; Phase 6.5's §13.9 and §13.10 and Phase 6.6's §12.7, which list this part's share; `docs/DATA-LICENSES.md`; `web/` at `484c972`; and Horizon Compact's Phase 6.5 doc, which built the same kind of page.
> **Corrected 2027-01-02: the test's patients are not all adults** (§11.3). Nine of the 53 are children. Where this doc says "adults" of the test, read it with that.
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

**The point of this part, in one line:** a skeptical engineer can see what was measured, find every weakness stated before they find it themselves, and rebuild every number; and a parent who wanders in learns in the first lines that none of it is about their child.

## 1. What this part delivers

- **`/results/`:** what the five setups scored, the three comparisons fixed in advance, where the setups go wrong, and cost and time (§5).
- **`/methods/`:** how the test was run, in enough detail to rebuild it, with every limit (§6).
- **`/methods/site/`:** how the plain words, the search and the box on this site were made and checked, which the test does not cover (§7; D2).
- **The checks:** every saved request held to the frozen inputs in CI; a fresh session that rebuilds requests from the methods page's words alone; every number on the three pages traced to a committed file (§8, §9).
- **The plain-English explanation** (scope Delivers 16), `docs/rebuilding-explained.md`.

**Cost: $0.** No model call through the project's key. Nothing is deployed.

## 2. Facts checked 2027-01-01

| Fact | What was found |
|---|---|
| The results are computed, and CI re-scores them | `make results-check` rebuilds all three pairs of results files from the saved replies, byte for byte. It is in CI's `check-rest` job. CI is green on `484c972`. So the first of scope decision 4's three checks exists |
| **Every official request can be rebuilt** | A scratch script of about 30 lines made all **2,100** requests (ten runs of 210: five Claude Haiku, one Sonnet, one Opus, the free model, the fine-tuned one, the teacher) from the frozen test set and settings. **0 differ,** in under a second. No check in the repo does this yet |
| The chain is then whole | NIH's files to the test set (`testset-check`), to the requests (new), to the saved replies, to the results (`results-check`) |
| The third check exists | "Every rule is on its page" has been in `make check` since Part A (`trial.test.tsx`), and since Phase 6.5 for the finder's trials |
| What a reader needs for the fine-tuned model is public | Release `arm5-v1`: the adapter (85 MB), the training and validation files, Qwen's license, a notice and checksums. `eval-v1` has a release too |
| The money | $23.05 of $30 |
| The old one-page site | `App.tsx` and its words are built by nothing. **But `web/src/data/page.json` has to stay:** `score.py` writes it, `score-check` compares it, and the lock freezes `score.py` |

**The results, as the files have them.** Of 959 judgments:

| Setup | Agreed | Share (95% interval) | Batch price per 1,000 | Time |
|---|---|---|---|---|
| Claude Opus 5.5 | 759 | 79.1% (75.1 to 82.7) | $1.98 | two batches, 111 s and 97 s |
| Claude Sonnet 5.5 | 742 | 77.4% (72.8 to 81.5) | $0.67 | one batch, 87 s |
| Claude Haiku 5.5 | 710 | 74.0% (69.1 to 78.6) | $0.09 | one batch, 170 s |
| Qwen3.5-4B, fine-tuned | 678 | 70.7% (65.5 to 75.5) | no API cost; $3.56 once, for rented GPUs | 3.3 s a judgment on his laptop |
| Qwen3.5-4B, as published | 563 | 58.7% (52.5 to 65.1) | no API cost | 3.6 s a judgment on his laptop |
| *Always the most common answer* | *624* | *65.1% (59.9 to 69.6)* | | |

| Fixed in advance | Difference (98.3% interval) | By the rule |
|---|---|---|
| P1, the free model less Haiku | -15.3 points (-22.8 to -7.6) | distinguishable on this benchmark |
| P2, fine-tuned less the free model | +12.0 points (1.4 to 21.3) | distinguishable on this benchmark |
| P3, Opus less Haiku | +5.1 points (1.2 to 9.2) | distinguishable on this benchmark |

## 3. What writing this doc found

1. **One approved sentence can't be used.** `planning/06` §5 has the page say that the free model "closed [Y]% of the distance" from the most-common-answer line to a Claude setup. It scored under that line, so Y would be below zero. D1.
2. **The scope doc's rebuild check, read literally, proves nothing.** It gives the fresh session "only the public repo and the methods page". The public repo holds the finished requests, the test set with every prompt in it, and the code that made them. So the session must not have those. D5.
3. **The most tempting sentence on the page is one the plan doesn't allow.** The fine-tuned model is 3.3 points under Haiku (95% interval 8.4 under to 1.1 over), which invites "a free model on a laptop, as good as Haiku". That pair was never one of the three fixed in advance, and not being able to tell two apart is not being equal. It goes in the table of every other pair, and into no sentence. The same for the student's tie with its teacher (678 each).
4. **Fine-tuning helped the score and cost it something the score doesn't show.** When the physicians said the note doesn't give enough information (274 of the 959), the free model said so in 171, and after fine-tuning in 72. Every setup is weak here: Opus 141, Sonnet 120, Haiku 102. For a tool near patients, that matters as much as the headline, and `planning/07` §6.3 asks for it by name. It gets a section of its own.
5. **P3 needs its neighbor.** Opus is 5.1 points over Haiku, and Haiku's own five runs are spread over 4.2 points. P3's interval does not include that. Phase 3 asked for the two to stand together, and they do.
6. **The word checks will refuse honest sentences on the methods pages,** in three places: "arm", which may be used there and nowhere else; "excluded", which is the plain word for a judgment left out; and a label's name beside a number ("may stand in the way" was right 27 times in 68). `pages.py` has no way to allow a word on one page. It gets one, which names the page, the word and the reason, and a test that the family pages still refuse all three.
7. **The obligations are scattered.** The things these pages have to say are spread over the planning docs, ten phase docs, the licenses file and the deviations log. §10 gathers them in 60 rows, and a test holds each row to a place on a page. Horizon Compact did this and it worked.
8. **Two kinds of reader want two kinds of page.** One wants to know how five AI setups were scored on adults. The other wants to know who checked the words on a child's trial page. On one page, the first one's numbers would seem to vouch for the second one's words, which is the exact misreading Phase 5 warned of. D2.
9. **No plan asks the pages to say who built the test.** Claude Code wrote this project's code and drafted its pages, and three of the five setups are Claude. A hostile reader will ask. D6.

## 4. How the pages are built

- **Like every other page:** finished HTML, the shell of Part A, the full notice near the top, morning and night, no script of their own. The contents list on the methods pages is plain links.
- **The numbers** are read at build time from `benchmark/results/`, the runs' own `run.json`, `benchmark/lock.json`, `docs/spend-ledger.csv`, `demo/summary.json`, `demo/figures.json`, `demo/finder/` and `demo/situation/`. One reader for each kind, in `web/src/site/read/`, which refuses a schema or a key it doesn't know. The five setups' figures come from `eval-v1-arm5.json`, which holds all of them.
- **A number that lives only in a record** (the paper's 88.7 to 90.0%; 27 of 68) goes into `web/src/site/facts.json` with the file and the exact words it was taken from. A test finds those words in that file.
- **No number is typed into a sentence.** Sentences have slots. A test fails on a bare digit in these pages' words, apart from names such as GPT-4 and Qwen3.5-4B.
- **The words** go into `copy.json` as three new pages, so the word check, the `draft` mark and the deploy's refusal cover them as they are. The old page's ten entries leave, with `App.tsx` and its test. NIH's citation moves to the methods page, and `data.ts` stays as the reader of GPT-4's published figure.
- **Files:** `pages/ResultsPage.tsx`, `pages/MethodsPage.tsx`, `pages/SiteMethodsPage.tsx`; `parts/Interval.tsx` (the charts); `read/results.ts`, `read/record.ts`; `format.ts` learns points, minus signs and money; `routes.ts`, `render.tsx`, `check-dist.mjs` and `screens.mjs` learn three pages; `src/nightingale_coxcomb/requests_check.py`.
- **Nothing in `instrument/`, `score.py`, `assemble.py` or `demo/situation/lock.toml`'s files changes.** Three locks would catch it.

## 5. The results page

In this order. **The sentences are drafted from `planning/06` §5's templates and approved by him word for word** (scope decision 5).

1. **What was asked,** in two or three sentences: physicians' answers on written case descriptions of adults, 959 judgments, five setups. Then that no child's record was in it and that it doesn't describe the plain words on this site, with the way back to the family pages. Then the notice.
2. **The chart:** one row a setup, a dot for the share and a line for its interval, with a thin line at 65.1% (always the most common answer) and a band at 88.7 to 90.0% (each physician's own labels against the consensus, as the paper reports it). Every row has its count, share and interval in words. The order is the Claude models from the largest to the smallest, then the free model fine-tuned and as published. The page says that this order was not chosen by score.
3. **Three questions, fixed before any result:** P1, P2 and P3, each at the same size, with its difference, its interval and the rule's own words, on a second chart with a line at zero. Beside each, what has to be read with it:
   - *P1:* the cut-off rates (0.4% and 0.6%), and the two scores on the 867 judgments both could be read on (64.1% and 76.1%).
   - *P2:* how the gain splits. Of 115 more judgments right, 64 are fewer wrong labels and 51 are fewer answers that could not be used (unreadable, missing, not one of the labels, or cut off). Then the teacher's own score, 70.7%, and that the gain may be as small as 1.4 points.
   - *P3:* Haiku's five runs, from 72.3% to 76.4%.
4. **Where they go wrong:**
   - "Not enough information": how many of the 274 each setup found (finding 4).
   - The 32 judgments where the physicians said that a rule keeps the patient out: how many each setup caught, how many more it named wrongly (Haiku caught 28, and named 107), each with its interval, and that 32 is few.
   - Replies that could not be used, by kind.
5. **Cost and time:** the table of §2, with the standard price beside the Batch price, the date the prices were read (2026-12-10), each setup's thinking tokens, and that a batch's turnaround and a laptop's seconds a judgment can't be compared. Electricity is not counted.
6. **GPT-4's saved answers:** 87.8% on the same 959, above every setup, **with the caveat in the same paragraph and not under it:** the physicians made their labels with GPT-4's answers in front of them. Not on the chart, because a dot can travel without its caveat.
7. **Every other pair,** closed until opened: all 13, with 95% intervals, and the sentence that they only describe.
8. **Where to go from here:** the methods, the data files, the code.

**What no sentence here says:** better, worse, beats, as good as, equal, nearly, "only" or "just" beside a number, a ratio of two scores, or "accuracy" without what it was measured against. The models are named with their versions and the days they ran, because newer ones exist now.

**The charts' form,** by the `dataviz` skill:

- Dots and interval lines on one scale, one quiet color for every setup. A color for each would say that they are different kinds of thing, and a shade by score would rank them. No green and no red.
- The scale runs from 50% to 95% and says so. A dot may start above zero; a bar may not, which is one reason there are no bars.
- Drawn as SVG when the site is built. Places are given in percent, so that it fits any width, and the words are HTML, so that they stay the page's own size on a phone.
- *Differs from the skill:* no tooltips. They need a script, and every value is already written in its row.
- The contrast is computed for morning and night, by the skill's script, before he sees a preview.

**Previews before it is built:** three versions of the first two screens, with real numbers, phone and laptop, morning and night. He picks.

## 6. `/methods/`: the test

| § | Section (working names) | What it holds |
|---|---|---|
| M1 | Two things to know first | The physicians labeled with GPT-4's answers in front of them; the models may have seen the test. The probe, and how little it proves |
| M2 | The benchmark | 105 pairs, 53 adults, three physicians; the six labels; what the most common answer scores; "arm" defined, and from here on used; which patients were used for what; who built this (D6) |
| M3 | Which judgments count | From 1,015 to 959: each reason with its count; a review made without seeing a label, and by whom |
| M4 | The five setups | One table of settings from the runs' own files; why thinking differs; the export; how the fifth was trained, and its teacher |
| M5 | How a request is built | Every step, quoted where it is NIH's, so that a stranger can build one (§9) |
| M6 | How an answer is scored | What is read, what counts as wrong, why nothing is asked twice |
| M7 | Intervals and comparisons | Patients are drawn again, not judgments; the rule for the three; the smallest difference this test can see, as guessed before (5.7 points) and as found after (10.7, 13.8 and 5.4) |
| M8 | What was fixed before, and what changed after | The lock, the tag, the outside copy; all nine entries of the deviations log, each in a sentence |
| M9 | Every run that started | Dates, counts, rehearsals; Opus in two batches, and why |
| M10 | Check it yourself | The chain of §2, the command for each link, the fresh session's result; what can't be had again: asking Claude once more gives a new sample |
| M11 | The money | By line, from the ledger, against $30. Phase 7 makes it final |
| M12 | Every limit, together | One sentence each, with a link up to where it is explained. None appears here first |
| M13 | Sources | NIH, the two patient sets, the paper, the licenses |

**Limits come first or beside, never only at the end** (`planning/06` §5). M12 gathers them; it is not where they live.

## 7. `/methods/site/`: this site's own words

| § | Section (working names) | What it holds |
|---|---|---|
| S1 | What was never measured | The test's scores don't describe this site: other prompts, written descriptions of *mostly* adult patients (*corrected 2027-01-02; this row said "adults' notes"*). There is no answer key here, so no accuracy, only what was checked and by whom. **No doctor, nurse or parent has checked any of it** |
| S2 | The stories | Made up; drafted by Claude from NCI's pages, read and approved by him; Claude's prose read by Claude's models, a limit |
| S3 | The trials' own words | The two copies and their dates; ClinicalTrials.gov's request not to copy, quoted, and why there is a copy; every change made to the text; the splitter's score, and the error its first scoring found |
| S4 | The plain words beside a story | The order of work; silence never shown as good news; the code's checks; three AI readers and what each caught; the counts; the label to trust least; the reading level, which missed its target (a middle of 8.98 where 8 was the aim) |
| S5 | The search | The four rules; the list of cancers; why not the index; the faulty first draw and what it changed; what a search can miss |
| S6 | The plain words in the search | Who wrote, who read; four rehearsals missed and the fifth passed, and how to read that; the counts and why lines are held back; the questions replaced |
| S7 | New or returned cancer | The words looked for, the counts, what was dropped, what it can miss |
| S8 | Your own situation | Numbers only, and why no label; the made-up situations; the bar, both tries, **the row that was missed** and what such a miss looks like to a parent; the wait; the limits; what it agrees with |
| S9 | What AI readers of the site said | Above all: a sentence under "can't include" still feels like a no |
| S10 | How fast it wears out | 0 of 715 trials changed their rules in a day. Launch week's count comes in Phase 7 |

*The table of labels by story is linked, not shown.* Phase 5 allows it on a methods page, but on a page with the children's names it is the tally that no family page may have.

## 8. The checks in code

1. **`make requests-check`** (new, in `check-rest`): each of the 2,100 saved requests equals the one made from the frozen test set and that run's settings, and its saved hash. It fails on a request too many or too few. It uses the frozen builder, so it proves that what was sent is what was frozen. It does not prove that the page explains it; §9 does.
2. **Every number traced** (§4): slots from files, `facts.json` by its exact words, no bare digit.
3. **Every interval is there:** no share or difference on the results page without its count and interval in the same block of text. All five setups and all three comparisons are present, drawn by the same part, in the fixed order.
4. **The wording rule is the file's:** "distinguishable on this benchmark" is read from the results, never typed. §5's list of words is refused on the results page.
5. **The ledger of §10:** every row's ID is on the page it names, in a `data-says` mark on the block that says it. An ID with no block fails, and so does a block with an unknown ID.
6. **GPT-4's figure never stands without its caveat** in the same block, on any page.
7. **The word checks learn one page's exceptions** (finding 6).
8. **Part A's checks** cover the new pages as they are: the notice, `axe-core`, weights, privacy, and every screen in Chromium. All three engines run before the part closes, one heavy job at a time. *To watch:* a hash can look like a phone number to the privacy check, so a page shows a hash's first 12 characters and links to the file.
9. **Breaks on purpose,** as in every step so far: at least one for each check above.

## 9. The fresh session that rebuilds requests

**The question:** can a stranger build a request from the methods page's words, without our code? If not, the page is missing something.

- **First, by rule, before anyone is asked:** Claude writes a script that follows only M5's sentences, and it must build every one of the 210 test prompts. Horizon Compact found its page's worst gap this way.
- **What the reader gets,** in a folder outside the repo: the built methods page; NIH's files as downloaded (the physicians' file and the trials' file), with the small extract for the three trials those lack; the four prompt files; `samples.json`, with each sample's patient, trial, list and setup; a brief. **Not** the code, the test set or a saved request (finding 2; D5).
- **The samples: 12, fixed now.** Two for each of the five setups, one from each list, drawn with the seed 20270101 over the sorted IDs; and two that are awkward on purpose: the first call whose trial comes from the extract, and the first whose list of rules is empty.
- **Who:** a fresh Claude Code session on Sonnet, which he starts. It is kept apart by its folder and its brief, which is not a guarantee, and the record says so.
- **The comparison is a script's,** byte for byte, against the saved request. A request that differs is a gap in the page: fixed there, and tried again by a new session. What it had to guess is fixed too, even where it guessed right.
- **The record** goes to `evidence/phase-6/requests-rebuilt/`, and M10 gives the result, whichever way it falls.

## 10. The ledger: what the pages must say

**How it was made:** every mention of "methods page" in the docs and the code, read in its place; then a second search for promises in other words ("disclosed", "published with", "the site says", "known limit"). *What it can miss:* a promise in words that neither search used. The cold read at the phase's close is the backstop.

**R, the results page**

| ID | Must say | From |
|---|---|---|
| R1 | ~~Adults' written case descriptions, never children's records~~ *Corrected 2027-01-02 (§11.3):* written case descriptions, not records; nine of the 53 are of children, none of them mentioning cancer | `06` §5 |
| R2 | The physicians' 88.7 to 90.0% is each one's own labels against the consensus, by the paper; never "human accuracy" | `07` §1 |
| R3 | What always giving the most common answer scores, beside every setup; the free model did no better than that | `07` §1; Phase 3 §16e |
| R4 | P1 and P2 with both cut-off rates, and where P2's gain comes from | `07` §7.2 |
| R5 | P3 with Haiku's run-to-run spread | Phase 3 §16e |
| R6 | The "not enough information" judgments; the 32 that keep a patient out, and that 32 is few | `07` §6.3 |
| R7 | Cost at both prices, with the date; time on a named laptop; one-time costs apart; electricity not counted | `07` §8 |
| R8 | Each setup's thinking beside its cost and score | `07` §6.3; `04` §1.8 |
| R9 | GPT-4 with its caveat; the other pairs only describe | `07` §2.1, §7.2 |
| R10 | The teacher's score beside its student's; no equality claimed | `07` §10 |

**M, the test**

| ID | Must say | From |
|---|---|---|
| M1a | GPT-4's possible home advantage, whose size can't be measured; fairer between the five, not fair | `07` §2.1 |
| M1b | The patients have been public since 2016 and the labels since 2024; the probe of 10 notes found 0, and that proves little; a hit would have shown the notes, not the labels | `04` §1.2; `07` §11 |
| M2a | The split by patient; test patients never used for a choice, or for training | `07` §3 |
| M2b | Nobody graded the explanations | `07` §6.3 |
| M2c | Claude built this, and three of the setups are Claude (D6) | finding 9 |
| M2d | *(added 2027-01-02, his)* This site is about childhood cancer and the test is not; why it was used all the same; that nothing was measured for a child with cancer. Near the top of both pages, and the first of the limits | `00` §6, §7; his question of that day |
| M3a | 56 left out, by reason; 959 on every result; GPT-4 rises half a point by it, because those judgments were harder than average | `07` §4 |
| M3b | The review was filled in by Claude and decided by him, with no label in view | Phase 2 doc |
| M3c | On 63 rows the physicians' units are finer than NIH's numbered rules, and why isn't known | Phase 2 doc §13 |
| M3d | The note's numbering is the physicians' file's. Ours agrees on all 52 notes that can be checked; one can't be | Phase 2 doc |
| M4a | Every setting of every setup; no sampling value sent to Claude; "high" effort is not the same thinking on three models, and Sonnet did almost none | `07` §5 |
| M4b | The free models ran with thinking off, and why; what thinking cost in the trial runs | `07` §5; Phase 2 doc |
| M4c | The publisher's weights, one export path for both; an export and Ollama's own copy gave the same label on 60 of 124 rules, so 4 bits is fragile | Phase 2 doc |
| M4d | The fifth setup: teacher, 3,000 answers, 2,798 kept, what was dropped; one training setting tried; epoch 2 kept; scored once; the adapter and its data are public; no Claude output in it | `07` §10; Phase 4 |
| M4e | The teacher-beats-base rule, applied before any training was paid for, and its result | `07` §10.7 |
| M6a | Every failure counts as wrong, by kind; nothing is asked twice for its content; one strange key loses a whole call, on purpose | `07` §6 |
| M7a | 53 patients, 10,000 draws; 98.3% intervals may cover a little less than they claim | `07` §7.1 |
| M7b | The smallest difference it can see, before and after | `07` §7.2 |
| M7c | The three comparisons were fixed before any result; anything else describes | `07` §7.2 |
| M8a | The tag, the lock, the release, the archive; the outside review by another company's model before it | `07` §14 |
| M8b | All nine deviations, with their effect on the runs | `benchmark/deviations-eval-v1.md` |
| M9a | Every run, including rehearsals and the five of Haiku; none stopped or sent again; a local reply's `git_clean: false`, and why it doesn't matter | `07` §9; Phase 3 §16e |
| M9b | Opus ran as two batches because of money, decided before any reply | Phase 3 D1 |
| M10a | Scoring again must match; asking again can't | Phase 6 scope, finding 4 |
| M10b | How to rebuild both local setups, and on what machine | Phase 6 scope, decision 4 |
| M11a | The total by line against $30, and any line over its cap | Phase 7 scope, Delivers 5 |
| M13a | The TrialGPT paper, SIGIR's and TREC's patients, ClinicalTrials.gov and NLM, each with its terms | `06` §7; `DATA-LICENSES.md` |

**S, the site's own words**

| ID | Must say | From |
|---|---|---|
| S1a | The test's Sonnet score doesn't describe this site, and why | Phase 5 Part B §15 |
| S1b | "May stand in the way" was right 27 times in 68 on the test, even with a sentence cited | Phase 5 Part B §2 |
| S1c | No doctor, nurse or parent has checked any of it | `07` §12; Phase 6.6 §12.7 |
| S2a | How the stories were made; NCI credited; Claude reading Claude | `06` §6.3; `DATA-LICENSES.md` |
| S3a | ClinicalTrials.gov's request, quoted, and why there is a copy; the record's date and the day it was processed | `DATA-LICENSES.md` |
| S3b | The complete description of the changes to the text | the Terms' fourth condition |
| S3c | The splitter: 1,375 of 1,414 paragraphs on the right list by NIH's file, and whose fault the other 39 are; the one real error its first scoring found ("Pregnant or breastfeeding" on the wrong list), and its fix; that the trigger for a new version was changed after the practice half was seen; that some of its design records may be in the test half | Phase 5 Part A §12 |
| S3d | The first draw was faulty; 7 of 32 trials left and 7 came in, and by what rule | Phase 6.5 §13.1 |
| S4a | `07` §12's figures: quotes, evidence, label match, reading level whole | `demo/figures.json` |
| S4b | Who read the 888 explanations, the planted mistakes each caught, 818 shown, 0 read by a person | Phase 5 Part B §11.1, §18 |
| S4c | Which lines get a label was decided by reading, and the list is public | Phase 5 Part B §15 |
| S5a | The four rules, what is sent, and that a state only groups | Phase 6.5 §5.2 |
| S5b | 34 cancers; why not the index, with its counts; what a search can miss | Phase 6.5 §3, §13.2 |
| S5c | 55 trials are shown whole, and why | Phase 6.5 §13.9 |
| S6a | The order, the models, the checks; four misses and a pass | Phase 6.5 §9, §13.6 |
| S6b | 6,265 of 8,261 lines in 253 of 622 trials; why each other line is not shown; 61 questions replaced and 35 lines held back by the last read | Phase 6.5 §13.9; Phase 6.6 §12.7 |
| S7a | The words, the counts, the eleven reasons with an example, and a rule that says it in other words | Phase 6.5 §13.10 |
| S8a | What the box is: numbers only, no label on a real child | Phase 6.6 §12.7 item 1 |
| S8b | 40 made-up situations and their keys, the bar, both tries, the missed row; the keys are Claude's own | Phase 6.6 §10, §12.4 |
| S8c | Agreement with planted facts and an earlier AI, not accuracy; the same text sent twice gives some different pairs | Phase 6.6 §12.4 |
| S8d | The wait: 20 timed readings, and the six asked later and why | Phase 6.6 §12.6 |
| S8e | The limits, the month's above all, and what a reader sees at each | Phase 6.6 §9 |
| S9a | What five AI readers found; the "no" that wording doesn't cure; loose placements; a child can check a box that says 18 | Phase 6.6 §12.7 |
| S10a | 0 of 715 in a day, and launch week's count | Phase 6.5 §13.9 |

## 11. Order of work

Opus for the words, the previews and the reviews; Sonnet for building the pages.

| Step | What | His part |
|---|---|---|
| 0 `[done 2027-01-01]` | On approval: the dated patches (§14) | |
| 1 `[done 2027-01-01]` (§11.1) | `make requests-check`; the script that follows only M5's sentences, so that the draft of M5 starts right | |
| 2 `[done 2027-01-01, but for what comes with the pages]` (§11.1) | The readers, `facts.json`, the three addresses, the page's exceptions in the word checks, the old page out. ~~The three pages exist, marked unfinished~~ | |
| 3 `[done 2027-01-01]` | Three previews of the results page | **He picked A,** the scores first (~9:39 AM, as recommended) |
| 4 `[done 2027-01-01]` (§11.2) | The results page, whole | **He approved its words** (~9:58 AM) |
| 5 (`/methods/` `[done 2027-01-02]`, §11.3; `/methods/site/` `[done 2027-01-02]`, §11.4) | `/methods/`, then `/methods/site/` | **He approved both** (~2:34 AM and ~12:47 PM) |
| **5b** (*added 2027-01-02, his*; §11.5) | The free outside read of the family pages, and what it changes | **Two or three pastes into each app; his yes to what changes** |
| 6 | The fresh session; fixes | **He starts it** (one command) |
| 7 | Every screen in three engines, the breaks on purpose, Opus's review of the whole part, the explanation, the record here and in START HERE | **A look on his phone** |

- **The calendar** gave this part 1/09 to 1/11. What sets its pace is his reading, in steps 3 to 6.
- **Commits, his:** after steps 1 and 2; after 4; after 5; at the close.
- **If time ran short, cut in this order:** the table of every other pair becomes a link to the file; S7 and S10 become a paragraph each. Never cut: a limit, an interval, a missed bar.

### 11.1 As built: steps 1 and 2, and the previews of step 3

**2027-01-01, morning (Opus). $0.**

- **`make requests-check`** passes on all 2,100 requests, in `check-rest`. Its tests make 13 kinds of fault in a copy, and each is caught, a changed request with its own right hash among them.
- **All 210 test prompts can be built from written rules alone.** `scratch/rebuild/by_the_page.py` uses NIH's two files, the extract and the four prompt files, and none of our code: 210 of 210 the same on its first run. Its three comments are the rules that M5 must state.
- **The results reader** (`read/results.ts`) takes only the keys it knows. It refuses a share that is not its count over its total, answers that don't add up to 959, a difference that isn't of the two setups' own counts, and words that don't follow from their interval. It found a part of the file that this doc had missed: the teacher rule's own result (M4e).
- **The old page is out:** `App.tsx`, its test and nine of its ten entries. NIH's citation waits on the `methods` page of `copy.json`.
- **The word check's exceptions** work by page, with a reason each, and one that its page no longer needs fails. The list is empty until the methods pages exist.
- *Differs from the plan:* the three addresses, `facts.json` and the readers of the records come with the pages that use them (steps 4 and 5). A test of Part A's refuses any page that says it is not finished, and it is right to.
- **Three previews of the results page** (`scratch/previews/results-2027-01-01/`), with every number read from the files: A, the scores first; B, the three questions first; C, the scores with notes beside them. No fault from `axe-core` and no sideways scrolling at 360, 390, 820 and 1280 px. *Found by looking, not by a check:* B's table fell apart on a laptop over a class name the site already uses, and a label stood beside its line and not under it. Both are fixed.
- *The `dataviz` skill's palette check is for several colors told apart.* This chart has one, and what applies to one, its contrast with the paper, passes by day and by night.

### 11.2 As built: step 4, the results page

**2027-01-01, morning (Opus). $0. APPROVED (his, ~9:58 AM): its 95 pieces of words and the two for the links, as drafted. They are Claude's words that he approved (D4).**

- **The page** is `/results/`, in version A's look, with every part of §5. The footer of every page and one line at the end of home link to it (D3). Until the methods pages exist, its link on how the plain words were made goes to the about page.
- **The words can't drift from the data.** A test refuses a typed digit; every share has its count and interval in its own block; GPT-4's figure is never without its caveat; and each sentence that compares ("found the fewest", "nearly as wide as the difference") is held to the files by a test of its own.
- *Two things added to §5's plan.* Each "not enough information" count has beside it **how often the setup said that at all,** because the free model found the most partly by saying it so often (363 times, 171 of them right). It is two columns of the file's own tables added up, so §16's two sums are three. And what the setups gave as reasons is said to be unchecked (M2b), here as well.
- *Counts in place of shares* where the plan had a share with no interval: answers cut off, the judgments both could be read on, and Haiku's five runs.
- **Found by looking:** on a phone two labels under a chart ran into each other, and on paper the tables came out as lists and the last one was cut short. The screen check had passed over the words in every drawing. It reads the charts' words now, and with the old fault put back it fails.
- **The finder trials' pages** may link to exactly five pages now, not four: the footer's new link is the fifth.
- **Checked:** every screen in Chromium, 327 looks, nothing found; `axe-core` on the page; the heaviest page of the site is 40.0 KB of 45. Firefox and Safari's engine wait for step 7.

### 11.3 As built: step 5, `/methods/` (the first of its two pages)

**2027-01-02, night (Opus). $0. APPROVED (his, ~2:34 AM): its 169 pieces of words, about 4,400 words, and the ten changed or added on the results page.** They are Claude's words that he approved (D4).

- **Found while checking the page's facts: the results page said something false, in words already approved.** It called the test's patients adults, in three places. **Nine of the 53 are children,** from 6 months to 15 years old, and 191 of the 959 judgments are about them; one more description is of a group of travelers. None of the nine mentions cancer. NIH calls the patients "synthetic" (its README; `planning/01` §2), so no record of a child is in the test, and the site's notice stands as it is.
  - **Where it came from:** `planning/06` §5's template, which nobody had held against the descriptions. This doc repeated it in four places. Nothing was online.
  - **What changed:** the results page's description, opening and second paragraph (approved again), `planning/06` §5, R1, and a test that counts the children in the test set itself. **No score changes, and none is given for the children:** that was not planned before the results, and §16 allows no new analysis.
  - S1a's reason ("adult notes") has the same fault. `/methods/site/` must say "written descriptions of mostly adult patients".
- **The page** has §6's 13 sections. The sections say everything in §10's rows M1a to M13a, each held to its place by test. "Arm" is defined once and used nowhere else: "setup" reads better, and the page's exception in the word check is then for one sentence.
- **M5 is proved on whole requests, not prompts only.** `evidence/phase-6/requests-rebuilt/by_the_page.py` follows the seven steps with none of the project's code, and reads the two bodies and the models' names from the built page. **2,100 of 2,100 have the checksum that was saved** when they were sent. The fresh session (step 6) still has to show that the words are enough for someone who didn't write them.
- **The numbers:** a new reader, `read/record.ts` (the settings, runs, lock, children, reasons, training and money), and 35 more facts in `facts.json`, each found in its file by the words around it. The two bodies on the page are a saved request's own, with the words taken out, and the reader refuses runs that differ in anything else.
- **Two things said that §6 didn't ask for.** The teacher's rule was one decision that rested on the test (M4). And the differences found in P2 and P3 are smaller than the smallest this test reliably sees, so a new test of its size would miss ones like them more than 20% of the time (M7). Both are readings of numbers the files already hold.
- **His question, reading the draft: why does a site about childhood cancer rest on a test with nine children and no cancer among them?** The pages did not answer it. The design brief does (`planning/00`, 2026-11-29: widened to any condition so that NIH's benchmark applies). A paragraph near the top of both pages now says so, in words he approved ~2:17 AM, and it is the first of the limits (M2d).
- **A free outside read, the same night** (`evidence/phase-6/outside-read/`, with a resolution for each point): he put both pages to Gemini's and ChatGPT's free apps, as someone who might interview him would. 17 points held up and are fixed. **One was a gap nobody here had named: 4 of the test's 103 trials, though no patient, are also in the fifth setup's training data.** More of the results page's words changed for it.
- **Left for step 6:** M10 gives the script's result, and the fresh session's when there is one.
- **Found by looking, not by a check:** "None of those Nine descriptions"; a line saying that the results page opens with the comparisons, which it doesn't; a number beside the wrong line of a phone's contents list.

### 11.4 As built: step 5, `/methods/site/` (the second page)

**2027-01-02, midday (Opus). $0. Built and checked; its 170 pieces of words (about 5,000 words) and the about page's one new link are Claude's words, and he approved them at ~12:47 PM (D4).**

- **The page** has §7's ten sections and one more, "Check it yourself". All 24 of §10's S rows have a place, held by test. What nobody has checked comes first.
- **The numbers** come through a new reader, `read/making.ts`, from the records that `make demo-check` already rebuilds; from the constants the function itself runs on (the limits); and and from 37 more facts in `facts.json`. The facts' test now also reads a number that a record writes as a word. The page's tests count from the raw files again, and not through the reader.
- **Counted again by hand, because a document said so and no test did:** "May stand in the way", with a sentence cited, was right 27 times in 68. Through the frozen scorer on Sonnet's saved replies: 27 and 41, and 0 in 14 without a sentence.
- **Said on the page though §7 didn't ask for it:**
  - Six of the 20 timed readings would have counted as misses by the rule written beforehand, and the wait's row with them.
  - Of 240 cards in dispute between two AI readers, the third upheld 29. The others were kept.
  - Sixteen "can't include" rules worded like good news got past both readers of the search's plain words.
  - The plan had been for a person to read the explanations.
- **The complete description of the changes to a trial's text (S3b)** was written from the code, not from the plans. It names three things no plan had: a heading that only says which list it opens is left out, the codes for signs are turned into signs in a whole text, and the apostrophes in hospitals' names are curled.
- **Links:** the results page's "How those were made" and the same words on `/methods/` lead here, and the about page has "How each part was made and checked, in full".
- **The word check's second exception** (a number beside a label's name) is this page's, as finding 6 foresaw.
- **Found by looking, not by a check:** paragraphs that touched the tables and the quotation, in five places.
- **The words were written twice.** He stopped at the third line ("definitely not how a human would say it"), had no time to go through the rest, and asked for another company's
  model. Gemini's and ChatGPT's free apps read the page as blunt copy editors (`evidence/phase-6/outside-read-site/`, with a resolution for each point). Nearly every sentence is new, as "we" and in plain
  speech. New too: a first section for a reader who reads only one part, the four labels listed before one is doubted, and the two big tables behind a line that opens.
  - **Real gaps they found:** where 888 explanations come from, why 715 trials and not 622, why 48 readings, and that "the label to doubt most" was said without the other labels beside it.
  - **Their rewrites were not pasted in.** At least four of them would have made the page false.
  - **Found while answering them:** the 93 trials without a page are not "only for adults", as was nearly written: 87 name none of our cancers and six have no place in the United States. A test counts them.
- **18 breaks on purpose, all caught** (`scratch/tools/breaks_6b_site.py`).
- **Owed by Phase 7:** S10a's second half, launch week's count, goes into "How fast it wears out". And S8e is true at the launch only if the public site's workspace keeps the $3 a month.

### 11.5 Step 5b: the free outside read of the family pages (added 2027-01-02, ~12:47 PM, his)

**Why.** Two free reads in one day found what every check had passed over: 17 points on the results page and `/methods/`, and nearly every sentence of `/methods/site/`. He asked why the earlier pages
never had one. Phase 7's paid review covers them, but late, and it has one shot. Fresh Claude sessions have read them; no other company's model has. **Before Part C,** because the showcase builds on the home page's words.

- **What is read:** the home page with a search's results, one story, about, help, privacy, one of the search's trial pages with the box used on a made-up child, and one trial page beside a story.
  *If it fits:* the plain words of two or three of the 253 trials, which only Claude models have read. That is a spot check, and doesn't close that gap.
- **What is asked:** first, before the app is told what the site is for, what it is for and what the reader would do first. Then what no person would say; what would confuse, frighten or mislead a parent; and what the page never tells them.
- **How:** Gemini's and ChatGPT's free apps, as on 2027-01-02; `scratch/outside-read/make_site.py` is the pattern. $0. Replies saved as they come, with a resolution for each point.
- **The rules:** no rewrite is pasted in unchecked (at least four of the last ones would have made the page false). The words he approved change only with his yes. The stories are frozen, and so is everything `demo/situation/lock.toml` names.
- **What it can't do:** neither app says which model answered, and neither is a parent, a nurse or a doctor. Phase 7's paid review stands.
- **The README gets the same read** once he has updated its status paragraph.
- **Done when** every point has a written answer, he has approved the changed words, and the site's checks pass.

## 12. Definition of done (this part's share)

1. The three pages are built from committed files, with no draft or placeholder left in their words.
2. `make requests-check` passes on all 2,100 in CI, beside `results-check` and the test that every rule is on its page.
3. The fresh session's 12 requests are equal byte for byte, after fixes if it takes them, with the record committed.
4. Every row of §10 has its place, by test.
5. Every number is traced, and every share has its count and interval, by test.
6. Every screen in three engines and a look on his phone, written down.
7. The explanation exists. $0 spent. Nothing deployed.

**Left to the phase's close, after Part C:** the cold readers, among them a hostile statistician on these pages; his page look; the one deploy.

## 13. Decisions for him

**DECIDED 2027-01-01 ~9:16 AM (his): (a) in all six, as recommended.** Each has my recommendation first.

1. **D1. What replaces "closed [Y]% of the distance".**
   (a) **My recommendation: drop that figure for every setup, and say both numbers plainly:** "A script that always gives the most common answer scores 65.1%. The free model, as published, did no better: 58.7% (52.5 to 65.1%)." Then the same for the fine-tuned one. *What it costs:* no single number for "how much of the gap".
   (b) Give the figure only for setups above the line. The free model's would then be missing, which looks like hiding it.
2. **D2. One methods page or two.**
   (a) **My recommendation: two,** `/methods/` for the test and `/methods/site/` for this site's own words. The test's scores can't then seem to vouch for a child's trial page, "arm" stays on the one page that defines it, and a nurse who wants to know who checked the plain words doesn't have to pass through intervals to find out. *What it costs:* one more page to read and keep.
   (b) One long page in two halves, as the plans had it.
3. **D3. Where the door is.** The plan says "a quiet link" on the home page, with no numbers there.
   (a) **My recommendation: one line near the foot of the home page and a link in every page's footer,** both to `/results/`, and a link from the about page to `/methods/site/`. The header stays as it is, for families. *What it costs:* a hiring manager has to scroll, until the showcase gives them a door of their own.
   (b) "Results" in the header as well: found at once, and one more word a parent has to wonder about.
4. **D4. Who drafts the words.** By your own rule the titles and opening sentences are yours; the rest Claude may draft.
   (a) **My recommendation: I draft all of it, titles too, and you approve or change every line,** as in Phases 6.5 and 6.6. It is technical prose, and there is a lot of it. *What it costs:* these pages are then Claude's words that you approved, with Anthropic's invisible mark in them. (b) You write the titles and the openings, about 30 short pieces, and I interview you for them.
5. **D5. What the fresh session gets.**
   (a) **My recommendation: the page, NIH's own files and the prompt files, but not our code, our test set or the saved requests.** It then tests whether the page explains it. (b) The whole repo, as the scope doc says: it could copy the answer.
6. **D6. Say that Claude built this.** Claude Code wrote the code and drafted the pages, and three of the five setups are Claude models.
   (a) **My recommendation: yes, in the methods page's second section,** with what guards against it: the rules were fixed and locked before any result, another company's model reviewed them first, every reply is public, and anyone can score them again. A critic who finds it unsaid will make more of it than it deserves. (b) Leave it to the README.

**Smaller choices, his to overrule:** the order of setups (§5 item 2); GPT-4 off the chart; no tooltips; labels by story linked and not shown; the full notice on all three pages, though no child's story is on them; the spend read from the ledger at each build; a shared link's picture shows a title and the notice, and no number.

## 14. On approval

Dated patches: the scope doc (Delivers 8, two pages; Delivers 9, what the reader gets); `planning/06` §5 (the open models' sentence) and §7 (the methods row, and the home row's quiet link); `docs/ROADMAP.md`; `docs/KNOWN-GAPS.md`.

## 15. What is uncertain, named

- **Whether anyone will read `/methods/`.** It may come to 5,000 words. The contents list and plain titles help, and the cold read will say how much.
- **Whether the results page reads as an argument.** Three comparisons all came out "distinguishable", which looks like a success story. The section on where the setups go wrong is the same size on purpose.
- **Whether a parent is hurt by it.** "Keeps a patient out" and "got wrong" are hard words for the wrong reader. The first lines send a parent back, and the cold read has one come in by this door.
- **How many tries the rebuild takes.** The joins between the prompt's parts are where Horizon Compact's reader had to guess.
- **The models go on being replaced.** The pages name versions and days, and Phase 7 adds a dated line if one retires.

## 16. Deliberately not in this part

- **Any new figure, comparison or analysis.** What the frozen analysis didn't compute isn't here. Two subtractions are shown, both of counts on the page: P2's split, and what each kind of failure adds up to.
- The showcase and its chart (Part C), which will use this part's readers and its chart; the cold read, his page look and the deploy (the close).
- The README, the final cost record, launch week's count of changed trials, and the definition-of-done audit (Phase 7).
- A download button, a chart to play with, a place to try a judgment.
- Any change to a family page beyond D3's links.
