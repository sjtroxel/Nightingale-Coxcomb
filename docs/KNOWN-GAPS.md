# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stand, 2027-01-02, ~12:55 PM (PHASE 6 PART B: BOTH METHODS PAGES DONE; NEXT, A FREE OUTSIDE READ OF THE FAMILY PAGES)

> **`/methods/site/` is done, and he approved its words (~12:47 PM)** (`docs/phases/phase-6-site-part-b-IMPLEMENTATION.md` §11.4), $0. To look: `bash scratch/serve-site.sh methods/site/`. No entry of `copy.json` is a draft.
> **It was written twice:** he found the first version stiff, two free outside models agreed, and their replies and what was done are in `docs/phases/evidence/phase-6/outside-read-site/`.
> **Next, step 5b (new, his):** the same free read for the family pages, before the showcase (§11.5). First move: Claude builds the pastes, and he puts them into the two apps. **Then step 6,** the fresh session that rebuilds 12 requests from `/methods/` alone (§9); he starts it. Then step 7, the close of Part B.
> **His, open:** the README's status paragraph (12/29) still says that the own-situation box and the results are to come; both are built and neither is online. Before the deploy at the latest, and an AI sent to the repo reads it first.
> **His, open, for Phase 7's paid review (proposed, not decided):** a hiring manager's question, and weighting its sample to the 253 trials explained by Claude alone.
> **For Phase 7:** launch week's count of changed trials goes into this page's "How quickly it goes out of date"; the public workspace has to keep the $3 a month that the page names.
> **Nothing that `demo/situation/lock.toml` names may change.** The preview's key ends by itself about 1/30.
> **The money:** unchanged, $23.05 of $30.
> It rides in the commit "phase 6: methods page for the site": read its CI first.

### The same day, ~2:35 AM (PHASE 6 PART B: `/methods/` DONE; NEXT, `/methods/site/`)

> **`/methods/` is done, and he approved its words and the results page's ten changed ones (~2:34 AM)** (`docs/phases/phase-6-site-part-b-IMPLEMENTATION.md` §11.3), $0. To look: `bash scratch/serve-site.sh methods/`, or `results/`.
> **Two things the pages had wrong or had not said, both found tonight:** the test's patients are not all adults (nine of the 53 are children, none with cancer mentioned), and four of the test's 103 trials, though no patient, are also in the fifth setup's training data. Both are on the pages now. No score changes.
> **His question, why a site about childhood cancer rests on this test,** is answered near the top of both pages.
> **Gemini's and ChatGPT's free apps read both pages** as someone who might interview him would. 17 points held up and are fixed; each has its answer in `docs/phases/evidence/phase-6/outside-read/resolutions.md`.
> **The page's own steps make all 2,100 requests,** each with its saved checksum (`docs/phases/evidence/phase-6/requests-rebuilt/`).
> **Next:** `/methods/site/` (§7, §10's S rows; S1a's reason must say "mostly adult patients"), and step 6, the fresh session. *(The first is done, ~12:47 PM.)*
> **For Phase 7's paid review (proposed, not decided):** add a hiring manager's question, and weight its sample of trial pages to the 253 explained by Claude alone, which no other company's model has read.
> **His, open, and more urgent than it was:** the README's status paragraph (12/29) is out of date, and it is what an AI sent to the repo reads first.
> **Nothing that `demo/situation/lock.toml` names may change.** The preview's key ends by itself about 1/30.
> **The money:** unchanged, $23.05 of $30.
> It rides in the commit "phase 6: methods page for the test": read its CI first.

### 2027-01-01, ~10:10 AM (PHASE 6 PART B: THE RESULTS PAGE DONE; NEXT, `/methods/`)

> **Part B's IMPLEMENTATION doc is approved, D1 to D6 as recommended** (`docs/phases/phase-6-site-part-b-IMPLEMENTATION.md`): a results page and two methods pages, one for the test and one for this site's own words. Eight days ahead of the calendar.
> **Steps 1 and 2 are done, $0, and committed** (`phase 6: part b planned, every official request checked`, CI green) (its §11.1). `make requests-check` holds all 2,100 official requests to the frozen test set and settings, in CI. The old one-page site's code is gone; `web/src/data/page.json` stays, because the locked `score.py` writes it.
> **Step 3: he picked A, the scores first. Step 4, the results page, is done** (§11.2), and he approved its words. To look at the built site: `bash scratch/serve-site.sh results/`. **Next: step 5,** `/methods/`, then `/methods/site/`. Each is done when its rows of §10 have a place by test and he has approved its words. Nothing waits on him before it starts.
> **The lines the two methods pages have to say are the doc's §10,** 50 of its 60 rows (the results page has its ten), and a test will hold each to its place.
> **His, open:** the README's status paragraph (12/29) still says that the own-situation box and the results are to come; both are built and neither is online. His words; before the deploy at the latest.
> **Nothing that `demo/situation/lock.toml` names may change.** The preview's key ends by itself about 1/30.
> **The money:** unchanged, $23.05 of $30.
> Step 4 rides in the commit "phase 6: results page": read its CI first.

### 2026-12-31, ~3:15 PM (D7 OF PHASE 6.5 DONE; NEXT, PHASE 6 PART B'S IMPLEMENTATION DOC)

> **The finder now says what each trial says about new or returned cancer** (`docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.10). The list quotes the title, or links to the rules that speak of it; a trial's page has the same in its facts. Nothing is sorted, hidden or named a kind by it. He saw the preview and approved all 17 wordings.
> **An AI model read the 1,175 lines behind it, 858 kept and 317 dropped, and no person has.** The page says so. A new snapshot fails `make demo-check` until its new lines are read (`demo/finder/stage.json`).
> **Checked:** every screen in three engines, 895 looks, nothing found; 1,256 site tests; the full Python suite.
> **Next: Phase 6 Part B's IMPLEMENTATION doc, for his approval before any code:** the results page, the methods page, and a fresh session that rebuilds a sample of the requests. The results are computed already, and `make results-check` rebuilds them in CI. What the methods page must say is listed in Phase 6.5's doc (§13.9 and §13.10) and Phase 6.6's (§12.7). The calendar has Part B on 1/09-1/11.
> **After it:** Part C, the showcase, of which only step 1 is done; then the close.
> **Nothing that `demo/situation/lock.toml` names may change.** The preview's key ends by itself about 1/30.
> **The money:** unchanged, $23.05 of $30, line 9 at $0.46 of $2.00.
> It rides in the commit "phase 6.5: each trial's words on new or returned cancer": read its CI first.

### The same day, ~2:15 PM (PHASE 6.6 CLOSED, EIGHT DAYS EARLY)

> **A parent can write about their own child on 567 trial pages, and every step of Phase 6.6 is done** (`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` §12.7). Nothing is at the public address: the box goes live with the launch, on a key of its own (Phase 7's launch checks).
> **Five fresh readers used it, and none could quote a sentence that judges the child.** They are AI models; no parent, nurse or doctor has read it. What they found led to twelve changes, all approved: 911 and 988 at the top of every result, one count of rules on a trial's page, 22 more questions replaced, two lines held back that read as an order to stop a medicine, and a line on every trial's page that asks not to.
> **What wording did not cure:** a sentence under "can't include" still feels like a no to all five. The methods page says so (§12.7 lists Part B's share).
> **Next: D7 of Phase 6.5, about a day** (its IMPLEMENTATION doc §16): whether a trial is for a cancer just found or one that came back. It changes the finder's lists and pages, so begin with a short plan for his yes. Then Phase 6 Part B, the results and methods pages, whose IMPLEMENTATION doc is not written.
> **Nothing that `demo/situation/lock.toml` names may change.** The bypass secret is revoked, and `vercel curl` would make a new one. The preview's key ends by itself about 1/30.
> **The money:** $23.05 of $30, line 9 at $0.46 of $2.00.
> It rides in the commit "phase 6.6: closed, the real function tried and read": read its CI first.

### The same day, ~12:00 PM (PHASE 6.6 STEP 6 DONE)

> **The real function ran on a preview only he can open, and did all it should** (`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` §12.6). **Row 8, the wait, is met, narrowly:** 19 of 20 within 20 seconds, about 8 in the middle, the longest 28.5. The first run read "missed" because its script woke ten seconds early; both runs are in `demo/situation/preview-times.json`.
> **So eight of the bar's nine rows are met;** the one missed is still "nothing found, when something was plainly there".
> **Seen for real:** too many from one address, the day's limit, the switch, a disabled key. The month's maximum only by a made-up error: the Console takes no limit under $1.
> **The Console's Logs page shows him times and tokens, and no text of what was sent.** The privacy page stands as it is.
> **Next, step 7, the close:** fresh readers (a parent, a nurse navigator, a hostile critic), every screen in three engines, `docs/own-situation-explained.md`, **the bypass secret of §12.2 revoked.** Then D7 of Phase 6.5, about a day.
> **A small look first:** the preview's box rests for an hour after the key test of ~11:55 AM; see that it opened again by itself.
> **A known limit:** on the few longest trials a very long text can need nearly all of the 8,000 tokens an answer may have. Past that, the reader is told to try again.
> **Nothing that `demo/situation/lock.toml` names may change.**
> **The money:** $23.01 of $30, line 9 at $0.42 of $2.00.
> **Steps 6 and 7 go into one commit (his, ~12:02 PM), "phase 6.6: closed, the real function tried and read".** Until it is made, step 6's record is only on his laptop: never clean, stash or reset the tree.

### The same day, ~10:50 AM (THE REAL READER BUILT)

> **The function can now ask the real model, and nothing has asked it yet; $0** (`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` §12.6). Tests hold it to `demo/situation/lock.toml`: all 96 requests of the last measurement come out the same, and all 96 replies are read the same.
> **Decided (his, ~10:52 AM, both as recommended, §12.6):** one limit of 38 seconds for a reading in place of two tries of 25, and how the 20 timed calls are chosen, before any is made.
> **Next, with him, one step at a time:** a second workspace ($3 a month, 20 requests a minute, US only) and its key, straight into Vercel and never on the laptop; the preview; the timed calls (row 8) in two halves, ten minutes apart; every limit reached on purpose; both ways of turning it off. About $0.10 of line 9.
> **To look at there:** whether the Console shows him what was sent, and with it two sentences of the privacy page (§12.5, end).
> **Nothing that `demo/situation/lock.toml` names may change.** At the close: revoke the bypass secret (§12.2). D7 of Phase 6.5 comes right after 6.6.
> **The money:** unchanged, $22.97 of $30, line 9 at $0.38 of $2.00.
> It rides in the commit "phase 6.6: the real reader, held to the lock": read its CI first.

### The same day, ~9:05 AM (PHASE 6.6 STEP 5 DONE)

> **The box ships (his, 2026-12-31, ~8:23 AM),** with one row of its bar missed and published as missed (`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` §14 item 1).
> **Step 5 is done, $0 (§12.5):** the box is on all 567 trial pages with two lists, and `/privacy/` is written. It works with the made-up reader in three engines. He approved all 68 pieces of wording (~9:02 AM), and that questions about privacy go to GitHub's public issues.
> **Next, step 6, about $0.10 of line 9:** a second workspace and key ($3 a month, 20 requests a minute), one step at a time with him; the real function on a private preview; 20 timed calls (row 8); every limit reached on purpose. The longest answers take about 26 seconds, past the 25 the plan gives a try: look at that limit first. The live function must be held to the lock by a test. §12.5 names two sentences of the privacy page to look at again there.
> **Nothing that `demo/situation/lock.toml` names may change.** At the close: revoke the bypass secret (§12.2). D7 of Phase 6.5 comes right after 6.6.
> **The money:** unchanged, $22.97 of $30, line 9 at $0.38 of $2.00.
> It rides in the commit "phase 6.6: own-situation box on trial pages, privacy page": read its CI first.

### 2026-12-30, ~6:25 PM (PHASE 6.6 STEP 4 DONE: SEVEN ROWS OF EIGHT MET)

> **The last try met seven of the bar's eight rows and missed one** (`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` §12.4, end; `demo/situation/result.json`). All 133 planted facts of the unseen reserve were put beside their rules, both times; the citations are at 95 in 100. **Missed: "nothing found, when something was plainly there", 10 of 200 where 6 were allowed.** By the rule, that is a miss. There is no third try: every set has been seen.
> ~~**First move tomorrow: his answer. Does the box ship?**~~ *(yes, 2026-12-31)* Claude recommends yes. *What it costs:* the box launches with one row of its bar missed. **Decided with him already, ~6:20 PM: what a parent reads needs no word about a row or a bar,** only a plain caution that the AI can miss things and that every rule is worth reading; the full results, the miss with them, go on the methods page (Part B) and stay in the repo. The other way is to launch with the finder alone.
> **If yes, step 5, in a fresh chat, $0:** the blue panel he picked built for good (`scratch/previews/situation-2026-12-30/` version d), about 45 pieces of wording for his approval, and the privacy page. Begin with a dated patch to that doc's §14 item 1, which says that the bar is met. Done when the page works with the made-up reader in three engines and he has approved every word.
> **Nothing that `demo/situation/lock.toml` names may change** (the prompt `pair-v4`, `cut.ts`, `check.ts`, `request.ts`, `rules.ts`, the cases, the scoring): `make check` refuses it, and nothing clean is left to measure a change with.
> **For step 6:** the longest answers take about 26 seconds, past the 25 the plan gives a try; look at that limit again. The live function must be held to the lock by a test.
> It rides in the commit "phase 6.6: last measurement, seven rows of eight": read its CI first.
> **CI runs `make check` as four jobs at once** (`.github/workflows/ci.yml`): one after another it had come to nine minutes or more, and the first run of the four took three. A test holds the four to the whole. A paid run needs his commit, not a green CI.
> **The money:** line 9 is at $0.38 of $2.00, the project at $22.97 of $30. The ledger still computes the Anthropic balance from the reading of 12/28, before his $10 top-up ($0.51, where the truth is about $10.58). The first run in January asks for a fresh reading by itself.
> **At the close of 6.6:** revoke the bypass secret that `vercel curl` made on the Vercel project (§12.2).
> **D7 of Phase 6.5** (say whether a trial is for a cancer just found or one that came back) is built right after 6.6 closes, about a day.

### The same day, ~12:45 PM (STEP 2 DONE)

> **`docs/phases/phase-6.6-own-situation-IMPLEMENTATION.md` is approved (his, ~9:12 AM), all six decisions as recommended,** and its bar (§10.2) is fixed. Steps 0 and 1 are done (§12.1: he picked the look, a blue panel with the parent's sentences listed first).
> **Step 2, the function with no AI in it, is done (§12.2),** and not on any page yet. On a preview only he can open, everything it left unknown was settled: the count lasts in Vercel's cache, one address can't pass for another, and nothing of what is written reaches the log. $0. The fix the first try needed (Vercel's build rewrote the lock file) rides in the same commit as this line: read its CI first.
> **What changed from the scope doc:** no bot check (D1), a daily count in Vercel's own cache (D2), and a monthly maximum of $3, not $5 (D5), because line 10 has held $3.85 since 12/28. No top-up is needed: the Anthropic balance is about $10.96. Vercel's setting for training AI on his data is off (he looked).

### 2026-12-29, ~4:45 PM (PHASE 6.5 CLOSED, FIVE DAYS EARLY)

> **The trial finder is done** (`docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.9). A family can look up the recruiting trials for 34 childhood cancers and read any of 622 rule by rule, 253 of them with plain words. It is not online yet: nothing is deployed before Phase 6 closes (its decision 3).
> **It rides in the commit "phase 6.5: closed, trial finder checked and read",** with group 3's words, `runs/build-2` and the README: read its CI first.
> **The close, in short:** none of the 715 trials changed its rules since the copy of 12/28. Every page type is clean in Chromium, Firefox and Safari's engine, every failure was seen, nothing is stored and nobody but ClinicalTrials.gov is asked. Two fresh readers (AI models with no history, playing a parent) said rightly what the site is for, and that it told them no trial was right for their child.
> **The readers led to two repairs:** 39 questions that took a grave illness for granted were replaced, and 174 pages no longer hide some of the cancers their trial studies.
> **The money:** nothing was spent at the close. The project is at $22.59 of $30, line 8 at $6.53 of $7.15 with the launch's $0.50 in it. The Anthropic balance is about $10.96 (the Console read $11.81 just before `build-2`); the ledger still computes from the reading of 12/28, so the next paid run should be given a fresh one.
>
> ~~**His, and neither holds anything up**~~ *(both decided 2026-12-30)* (the 6.5 doc's §16):
> - **D7:** say on the list whether a trial is for a cancer just found or one that came back, in the trial's own words. Recommended, about a day, $0, before the launch.
> - **D8:** the words over a note, which one reader took to mean that it is saved.
>
> **Next, Phase 6.6** (`docs/phases/phase-6.6-own-situation.md`, scope approved 12/27): its IMPLEMENTATION doc, for his approval before any code. *His to know first:* it is the only part of the site with a server, and needs a key and a workspace of its own.
> **No person has read the plain words,** and the pages say that no doctor has checked them. The README says the family side is "not online yet": change it at the launch.

### The same day, ~3:50 PM (STEP 6 AND GROUP 3 DONE)

> **253 trials have plain words now, 6,267 of their 8,261 lines** (§13.8, end). Group 3's 32 trials cost $0.85; two of its lines were held back in the last read. He looked at the search on his phone: it looks ok. The README's status paragraph was drafted by Claude at his request and approved by him as it stands.

### The same day, ~1:15 PM (STEP 6 DONE: THE HOME PAGE AND THE SEARCH)

> **The search is real and on the home page** (§13.8). A cancer, an age and a state give the trials recruiting now, from ClinicalTrials.gov, and all 622 trial pages can be reached from it. **He approved all 142 wordings,** and "can still be in the trial" stays. It is `eefc401`, pushed, CI green.

### The same morning, ~9:55 AM (STEP 5 DONE: THE PAGES SHOW THE PLAIN WORDS)

> **221 trial pages now show plain words and a question beside each rule** (`docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.7, last part). 5,258 of their 6,859 lines have them; the rest say that they have none, or that they introduce the rules under them, and can still be asked about. Every other page of the site is unchanged. $0; the project is at $21.74 of $30, line 8 at $5.68 of $7.15.
> **No person has read these words,** and the pages say that no doctor has checked them. Nothing links to the finder's pages yet.
> It rides in "phase 6.5: trial pages show the plain words": read its CI first.
> *To see one:* `npm --prefix web run dev`, then `http://localhost:4173/trials/NCT04726241/`.

### Earlier the same morning (THE PLAIN WORDS WRITTEN, READ AND RECORDED)

> **5,258 of 6,859 lines (77%) have plain words to show, in 221 trials** (`demo/finder/words/`, `demo/finder/figures.json`; §13.7). Every other line has its reason in the file.
> **It cost $2.81.** **The last read found 31 lines to hold back** (`demo/finder/held-back.json`): sixteen were exclusions told so that they could pass for good news, a pattern neither reader caught. Then 200 lines drawn by seed were read with no serious fault.
> It is `54a718f`, pushed, CI green.
> **His, 12/29, for the build only:** one typed yes covers a stage, not a Batch.

### 2026-12-28, ~6:50 PM (STEP 4 DONE, THE PLAIN WORDS PASSED THEIR REHEARSAL)

> **The fifth rehearsal met the bar, all nine rows** (`demo/finder/rehearsals/rehearsal-5/result.json`): 20 of 20 planted mistakes caught, 15 of 15 odd lines kept back, 1 serious fault past the readers (2 allowed). **Tries 1 to 4 are recorded as misses.** The bar's figures never moved. The whole account, and how to read a pass on the fifth try, is in `docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.6.
> **What a family will see:** in that rehearsal 567 of 765 lines would show plain words. Of the lines that reached the readers, 14% were held back. Every other line is shown in the trial's own words only.
> It rides in "phase 6.5: fifth rehearsal meets the bar, all nine rows": read its CI first.
>
> *Done 12/29, above:* **step 5's first part, free and Claude's:** a run kind for the build in `finder/runs.py` and `finder/run.py`; the published order (`finder/order.py`, §9.5); the words of `rehearsal-2` and `rehearsal-5` taken in and not paid for again; the check of §9.6 (1.5 times the measured cost, so it goes in several Batches). Then stop for his yes.
> **It must run exactly `demo/finder/lock.toml`.** Any change to a prompt, a setting or `finder/plain.py` is a new lock and a new rehearsal, and only 10 trials of the first two groups are left that no set has used.
> **The money, measured at $0.000691 a line:** what is left of the first two groups is 5,092 lines, about $3.52. Line 8 has $4.28 (spent $2.87 of $7.15), and $0.50 of it is held back for trials that change. **Group 3 (about $0.97) does not fit.** The project is at $18.93 of $30; the caps total $29.65.
> *Not used yet:* `rehearsal-3` and `rehearsal-4` hold words for 2,054 of those lines, written and paid for but never read, and written before the fifth lock's checks. Reading them without writing them again would save about $0.30.
>
> **Open, his:** whether group 3 (trials of a treatment that take people up to 40) gets plain words at all. It needs about $0.75 more on line 8, moved from another line or added to the limit; he has said he would go to $40 if something needs it. Nothing waits on this until groups 1 and 2 are done.
> **His earlier decision today (~4:08 PM):** $1.15 moved from line 10 to line 8.
> Steps 6 and 7 (home page, results, the close) do not depend on the build.
> **The Anthropic balance** was read on 2026-12-28; the runner refuses a reading older than 7 days.

### The same afternoon (STEPS 0 TO 3 DONE)

> **Step 3 is done** (`docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.5): 622 trial pages at `/trials/NCT.../`, 567 with their rules on two lists and 55 whole; each asks ClinicalTrials.gov whether its rules have changed; notes that stay on the page. No plain words yet, and nothing links to them until step 6. $0.
> It rides in the commit "phase 6.5: 622 trial pages, a live check, notes": read its CI first.
>
> **Two small faults on the story pages are fixed** (his yes; §13.5): an empty "can't include" list on Jess's NCT01790152, and headings missing on Lily's NCT00588068 and NCT04897321. 43 new pieces of wording are drafts until step 6.
>
> **Heavy commands: one at a time, inside a memory limit.** The laptop went down three times on 12/28. The tests are fixed (two workers, 1.3 GB), but browsers, test suites and builds must not be run side by side on it.
>
> ~~**Next: step 4,** the runner and the prompts for the plain words.~~ *Its free half is done, above.*

### The same morning (STEPS 0 TO 2)

> **D1 to D5 are approved, all as recommended (his, ~7:37 AM),** and the dated patches are made. The plan is `docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md`; its §13 is the order of work.
>
> **Step 0 is done.** `demo/finder/cancers.json` holds 34 cancers: the names a parent picks from, the words searched for, the phrases that name each, and NCI's page. Checking it found four faults in the draft, all fixed (§13.2). About 625 trials will have a page.
> He has read the 34 names (~7:50 AM; "im not a doctor", so no medical reader has). **One wrong line on Nora's page is put right** (his): 69 trials pass for her, not 68, and her eight are the same (§13.2, last paragraph).
>
> **Steps 1 and 2 are done** (§13.3, §13.4). **He picked home page C:** the search in three boxes, with "Or see an example first" beside it. **The results take the page over,** under a colored bar that names the search (his, ~8:51 AM). **Ages 18 to 21 (his):** trials only for adults are listed apart, with a line that this site covers trials that take people under 18 for now, and lead to ClinicalTrials.gov. The snapshot has 715 trials, 622 of them to have a page, and the rules in Python and
> TypeScript agree on every study we hold.
>
> **All of steps 0 to 2 rides in the commit "phase 6.5: cancer list, snapshot, rules in two languages"** (*earlier than the doc planned, so that a day's work is not left loose*): read its CI first.
>
> ~~**Next: step 3,** the pages of the 622 trials.~~ *Done the same day.*

### The evening before (PHASE 6 PART A BUILT, ALL SEVEN STEPS; PHASE 6.5'S IMPLEMENTATION DOC DRAFTED)

> **Part A's seven steps are DONE (12/27, four days early; Part A doc §14.7 and §14.8).** Step 6: every trial page gathers its questions, a reader can choose some and print them with room to write, and every page has a picture for a shared link; all its wording is
> approved (his). Step 7: every page type is clean in Chromium, Firefox and Safari's engine at 12 screen sizes, and he has used it on his phone. Step 7 rides in the commit "phase 6: every screen, three browsers, his phone": read its CI first, because **CI now also
> installs a browser and runs `make screens-check`**.
>
> **Left for Phase 6's close, from Part A:** a pass with a real screen reader, a look on a real iPhone, the cold read (which must say whether a trial page is too long on a phone: he found one "quite long"), and, at the first deploy, that `/help` goes to `/help/`.
>
> **THE STORY TRIALS ARE PUT RIGHT (12/27, evening; his "asap").** Phase 5 had trusted ClinicalTrials.gov's own index to say what a trial is about, and the index is wrong too often, so 7 of the 32 trials were the wrong ones. The rule now reads each trial's own words, 25 trials stayed as they were, and 7 are new, built and read as in
> Phase 5 for $1.23. The benchmark never used that index. All of it: `docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.1. It is in two commits pushed together, "phase 6.5: story draw corrected, 7 trials to build" and "phase 6.5: seven new story trials, built, read and shown": read the CI of the second.
> The two new sentences on the story pages are approved (his, 12/27 ~6:00 PM). That approval rides in the finder's first commit: four small changed files left in the tree on purpose. ~~Next, 12/28: his decisions D1 to D5, then the doc's §13, step 0.~~ *Both done.*
>
> **Phase 6.5's IMPLEMENTATION doc is drafted.** D6 is approved; ~~D1 to D5 (§16) wait on him, and no code for the finder comes before them~~ *(approved 12/28)*.
>
> ~~**Next: Phase 6.5's IMPLEMENTATION doc**~~ (the trial finder), from its approved scope doc, for his approval before any code. `web/src/site/questions.ts` and `parts/Questions.tsx` take any trial, as it needs. *(2026-12-29: the finder uses `finder/asks.ts` and `parts/RulesToAsk.tsx` instead; why is in its doc, §13.7. Phase 6.6 should look at both.)*
>
> The block below is this morning's, and still governs everything it says about Phases 6.5 and 6.6, the money and the dates.

### Earlier the same morning (THE SCOPE GREW: TWO NEW PHASES BEFORE THE LAUNCH, APPROVED)

> **His decision, 12/27 ~9 AM: v1.0 must let a family use the site for their own child, not only read four made-up stories.** Both halves come before the launch, and he accepts late January for them (**v1.0 about Sunday 1/24, no later than 1/31**):
> - **Phase 6.5, the trial finder** (`docs/phases/phase-6.5-trial-finder.md`): cancer, age and state give the trials recruiting in the US now, searched from the reader's own browser; any of them opens rule by rule, with plain words made and checked in
>   advance. The home page leads with it, and the four stories become examples.
> - **Phase 6.6, your own situation** (`docs/phases/phase-6.6-own-situation.md`): a parent writes what is going on, and each rule shows the sentences of theirs that seem to be about it, with a question for the care team.
>
> **Both scope docs are approved (his, 12/27 ~9:23 AM). No code for them is written.** They ride in the commit "phase 6.5, 6.6: scope docs, a finder and your own situation". The older docs carry dated patches (`planning/00`, `02`, `03`, `04`, `05`, `06`; the Phase 6 and 7 docs; `ROADMAP`; `CLAUDE.md`).
>
> **Decided, his:** **no label on a real child**, only their own words beside each rule; **nothing is cut**, the date moves instead; **Anthropic is not written to**, so the design stays on the clear side of its policy as read.
> **The money, approved (his, ~9:28 AM), to be spent sparingly:** lines 8 ($6.00), 9 ($2.00) and 10 ($5.00, the first month live), then at most $5 a month. Lines 1 to 6 are closed at what they spent, so the caps total $28.42 and **the runner now refuses any new
> charge to a finished line**. Before going live: about $5 more on his Anthropic balance.
>
> **What is left of Phase 6** (it stays open around the two new phases): Part A steps 6 and 7; **then 6.5 and 6.6**; then Part B (results, methods, the re-run checks), Part C (the showcase, step 1 of it done), and the close (cold reads, his page look, one deploy).
>
> **Why no label:** Anthropic's Usage Policy, in effect since 12/08, asks that a qualified person review anything "determining eligibility for" a treatment before the individual sees it, and Phase 5's reads withheld 26 of 862 labels, which nobody could do live.
>
> ~~**Next: Part A step 6** (below), then~~ *Steps 6 and 7 are done.* Next: Phase 6.5's IMPLEMENTATION doc. The new order and dates are in `planning/05` §5.1. **Step 6's shared parts (questions, choosing, printing) are used by both new phases, so it is not wasted.**
>
> **WITHDRAWN: the "how to use this site" draft for the home page.** Asking a parent to choose the closest of four stories was bad advice. Phase 6.5 redoes the home page, from previews he picks.

### Earlier the same morning (step 5; still true where the block above does not change it)

> **Part A step 5 is DONE (12/27, two days early; Part A doc §14.6):** home, help, about and page not found, with all their wording approved by him (~4:47 AM). It rides in the commit "phase 6: home, help, about, page not found, footer": read its
> CI first. To see them: `npm --prefix web run dev`, then `http://localhost:4173/`, `/help/` and `/about/`.
>
> **Changed for the whole site the same morning, his:** a story's text fills its sheet on a wide screen; every page ends with the footer of his other projects, so about has no "who made this" section ("All rights reserved" beside the MIT and CC BY
> licenses is his choice, settled: do not raise it again); the notice and each card's last line open with full sentences. NCI's phone line is on the home, story and trial pages.
>
> ~~**First, before the rest of step 6: home never says how to use the site (his finding, 12/27 ~4:53 AM).**~~ *Replaced by Phase 6.5's home page, above.*
>
> **Next: Part A step 6:** the gathered questions, choosing them, printing, and the link-preview images (Part A doc §4.1 item 2, §8, §9). Done means: the 32 trial pages no longer say "This page is not finished yet.", that sentence leaves
> `copy.json`, `make check` and the browser scan are clean, his yes on the new words (about 5), and §14.7 is written. Then step 7: every screen size, Safari's engine, Firefox, his phone.
>
> **His idea, 12/27, in Phase 7's plan:** the one outside review before launch also asks what sounds stiff, machine-written, confusing or cold to a parent or a nurse, and what is missing (Phase 7 scope doc, item 6); the cold read asks that too. **Open, his, at Phase 7's start:** one model or two (two
> need a small raise of line 7, which has $0.59 left), and an OpenRouter top-up (about $0.25 there on 12/23).
>
> **Not true any more, his to reword:** the README's status line (12/22) says the demo's pages are not built yet.
>
> **Part A step 4 is DONE (12/26, three days early; Part A doc §14.5):** the four story pages, in the look of version A, each held to its files by tests. The commit is `955990d`; its CI is red
> only because one test ran past five seconds there, and the next commit ("phase 6: a slow test ...") fixes that: read that one's CI. To see them: `npm --prefix web run dev`, then `http://localhost:4173/stories/nora/`. He approved their 15 new pieces of wording (~2:43 PM).
>
> **Part A step 3 is DONE (12/26, two days early; Part A doc §14.3, §14.4):** all 32 trial pages show every rule on version A's card, with NCI's definitions, and checks 1, 2, 4, 5 and 7 hold them. Both halves
> are pushed (`4ee3a44`, `fa58acb`). To see them, on the same server:
> `http://localhost:4173/stories/sam/NCT04978727/` (the longest). Spend is still **$14.83 of $30**; Phase 6 is $0.
>
> **Fixed on the way:** nine rules of NCT01853631 named the wrong heading in their record (`demo/roles.py`). No label or explanation changed. **Atkinson's zero has no slash** (his; `web/fonts/make.py`).
>
> **Model:** he has said to use Opus freely until 1/03, 4 PM Pacific, when the holiday usage offer ends.
> The gathered questions, choosing them and printing are step 6.
>
> **Stands, his:** a **dual-purpose site**: calm, **minimalist and elegant** family pages (`phase-6-site-part-a-IMPLEMENTATION.md`, approved ~2:42 AM, its look settled 12/26), and a cinematic showcase for
> engineers and hiring managers at its own address, which posts link to directly. The family home opens at `/`. Every screen size from the start.
>
> **TURNED DOWN, his, ~2:55 AM: the showcase's story of Nightingale's chart, and all three sketches of it.** This site is about childhood cancer trials: **no war, deaths, disease counts or
> wounds on any page.** A table of numbers means nothing to a parent and bores a recruiter. **Do not bring any version of it back.** Part C doc §1 has it in full; the sketch is in
> `scratch/previews/REJECTED-scene2-2026-12-24/`, for the drawing code only.
>
> **ALSO TURNED DOWN, his, 12/24 ~8:23 AM: the "magic moment"** (a wall of rules breaking apart into cards, 959 dots sorting themselves). He meant a feeling, not a trick.
>
> **THE SHOWCASE IS THE LIT WINDOW, and its plan has his tentative yes (~9:06 AM), at `/window/`** (Part C doc §4, §13): a dark house, one lit window, a kitchen table with a lamp and a printed trial;
> night turns to morning, and the line with the pencil question mark is given in plain words. The pictures are rendered from a 3D scene on his laptop ($0, no image model).
>
> **Part C step 1 is DONE, three days early:** the scene's scripts (`web/scene/`), every borrowed file pinned, 52 pictures for wide and tall screens (`web/src/window/`), and a test. To make them again:
> `python web/scene/fetch.py`, then `uv run web/scene/render.py`, then `uv run web/scene/film.py`. Blender needs the system's `libsm6`, which is **not installed**; Claude used an unpacked copy in a temporary folder.
>
> **Part A step 1 is DONE (12/26), a day early. THE TRIAL CARD IS VERSION A, notes in the margin, with a morning and a night version (his, ~8:23 AM).** The other two, and four things step 3
> must build, are in the Part A doc §14.1. **The labels' small shapes are in quiet colors from the pictures** (his, ~8:32 AM), not red, yellow and green. To see them:
> `python3 -m http.server 8125 --directory scratch/previews/card-2026-12-25/site`, then `http://localhost:8125/a.html`. His phone needs one Windows firewall rule first.
>
> **THE HOME PAGE IS VERSION A, the window, with crayon drawings (his, ~9:00 AM).** It has no big title (he rejected Claude's as AI-sounding); its opening paragraph and notice stand as drafted (Part A doc §14.1). It is at `http://localhost:8125/home/a.html` on the same server.
>
> **THE STORY PAGE IS VERSION A, the letter (his, 12/26 ~9:29 AM):** the window, then the drawing, the story and the trials on one sheet of paper. Four things step 4 must build are in the Part A doc §14.1. To see it:
> `python3 -m http.server 8126 --directory scratch/previews/story-2026-12-26`, then `http://localhost:8126/a-nora.html`.
>
> The home page is settled: its cards quote each story's later lines, and the tab icon is the lit window (his, ~9:12 AM). The page at `/window/` itself is Part C's layer 1, after Part A.
>
> **Open, his:** nothing on wording: **he has approved all 76 pieces written so far (12/26)**, and "This page is not finished yet." stays a `draft` on purpose, to stop a deploy; still open is **whether the name "Nightingale Coxcomb" is flawed**, which he raised at 2:54 AM. Claude's
> view is that it is not. Cost of changing it: the repo, the address, the package and most docs. Raised once more on 12/24 by day; it is left with him, so do not raise it again.
> Also his: `planning/00` §2 has the README tell the name's story through the war's deaths. He wants that off the *site*; the README is his to settle in Phase 7.
>
> **Part A step 0 is done (12/26):** Alex's Lemonade Stand Foundation's page, read in his browser, and Vercel's free-plan terms (Part A doc §2). Its search covers the United States only, and its phone number is the foundation's main line.
> **Still to check before the deploy:** Vercel's largest file size (Claude).
>
> **Part B has no IMPLEMENTATION doc yet, on purpose:** written just before Part B is built, about 1/04.
>
> **Dates:** replaced 12/27 by `planning/05` §5.1: v1.0 about Sunday **1/24**, no later than 1/31.
>
> **Corrected:** the note below that a trial asks one donor question "on some 17 rules in a row" is not true of the final build: no question appears
> more than twice in a trial. The real problem is 57 different questions on one page (Part A doc §8). The `timing` flag is unreliable (its §3 item 7).
>
> **Still true from the block below:** who read the explanations, the money, and what is open for him.

## 2026-12-23, ~7:30 PM — Phase 5 closed (the START HERE block as it stood)

> **Phase 5 is closed** (version `0.5.0`; the audit is Part B doc §18h). **This block rides in the close commit; read its CI first.**
> Spend **$14.83 of $30**; he agreed on 12/23 to go past $15, to about $17.20 (`planning/03` §4).
>
> **What exists:** four made-up stories, 32 real trials, 1,001 rules and lead-ins, each in a record under `demo/records/`. **804 of 863
> explanations can be shown.** Every other line has its reason in the record. Phase 6 reads `demo/records/`, `demo/summary.json` and
> `demo/figures.json`, and nothing under `demo/runs/`.
>
> **Who read the explanations:** Opus and GPT-6.2 Sol read all 862 that passed; Gemini 4 Hydrogen settled the 197 they disagreed on; **no
> person did, his decision** (§11.1, §18g). The site must say so. He is not to be asked to referee medical wording again.
>
> **Next: Phase 6's IMPLEMENTATION doc, Part A** (`docs/phases/phase-6-site.md`), approved by him just before it is built.
>
> **For Phase 6:**
> - **Decided, his:** rules labeled "Doesn't seem to apply to this story" sit in a closed section the reader can open.
> - A card can have its label and no explanation (`label_shown` true, `shown` false), or neither.
> - A trial with a donor list asks "Would Jess need a donor for this trial?" on some 17 rules in a row.
> - No page may say "only one has to fit" from the model's `option` flag: it was wrong on rules that must all be met, so the records
>   leave it out.
> - `planning/04` §3.1 has a person look at every page before launch. That is Phase 7's, and is his to settle then.
>
> **Known and published:** the median trial reads at SMOG grade 9.0 against a target of 8. `planning/07` is frozen by the `eval-v1`
> lock and cannot be patched, so the answer to its "how many did a person read" is in Part B doc §18g and `demo/figures.json`.
>
> **Money:** the Anthropic balance is about $8.08. **OpenRouter has about $0.25**, and the pre-launch review (about $0.43, line 7) needs a
> top-up first. From 12/24 the runner asks for the Console's balance and month's spend. The price file is refused after **2027-01-09**.
>
> **The 1/17 target is kept.**
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the questions at the end of each
> half of `docs/demo-explained.md`.

## 2026-12-23, ~7:15 PM — Phase 5 Part B, step 7 under way (the START HERE block as it stood)

> **DECIDED, his, 12/23 ~6:47 PM, and it replaces the two decisions on reading below: he reads no explanations.** The ten disputed
> cards turned out to be medical fine print, not a fair question for him. A model from a third company reads the disputed cards instead.
> **Next:** (1) Claude goes back through the 191 with a stricter bar (anything the trial's own words do not support is withheld) and
> withholds the 6 it was unsure of; (2) a Gemini model reads what is still disputed, his typed yes first (prices read live 12/23:
> Gemini 4 Hydrogen $1.50/$7.50, Carbon $4/$20 a million; about 36,000 tokens of cards; OpenRouter has about $0.92 left); (3) `reads.py`,
> `review.py` and `records.py` change so that no person's sheet is needed; (4) §11.1, `planning/04` §3.1-§3.2, `06` and `07`'s human
> review line are patched: **the site says plainly that no person read the explanations.** `04` §3.1 also has a person look at every page
> before launch: raise that in Phase 6, not before.
>
> **`build-1` is in:** 879 rules judged, 863 explained, **$3.44** against $5.90 planned (`39ca36a`, CI green). Spend **$13.07 of $30**.
> Findings: Part B doc §18c.
>
> **The records code is built, and the 32 records are written** (`demo/records/`, doc §18d). **Nothing in them is shown yet:** that
> waits for the outside read and his 20. **This block rides in that commit; read its CI first.**
>
> **No explanation:** 16 rules whose judgment failed a check, and one explanation with a never word. None is asked again (D8).
>
> **Opus has read all 863.** The one fault that runs across trials: **"only one has to fit" said of rules that must all be met**, nine
> times where it matters. No code check covers it, and the record's `option` field has it too, so **no Phase 6 page may use that field
> to say so**.
>
> **Decided, his, 12/23:** a wrong **label** is handled like a wrong explanation: the card shows the trial's rule, with no label and no
> explanation (§11.1 item 2). Seven look wrong so far (§18c).
>
> **The outside read is in and settled** (doc §18f, $0.94; spend **$14.01 of $30**, and the plan is looked at again at $15). It caught 8
> of 8 planted mistakes and 12 of Opus's 14. **36 cards are withheld, 6 go to him.** **This block rides
> in that commit; read its CI first.**
>
> **Decided, his, 12/23:** of the 191 more cards Sol called serious and Claude did not, he reads **ten drawn at random**. If more than
> one is not fine, the other 181 are gone through again first.
>
> **Next, in order:** (1) **he reads two sheets**, 36 cards, yes or no, no notes: `demo/review/build-1/person-20.md` and
> `person-disputed.md`; (2) check the ten and the 20 against their limits (one "no" each); (3) `records` again, then step 8.
>
> **From 12/24 the runner asks for the Console's balance and month's spend.** The price file is refused after **2027-01-09**.
>
> **Reading level is above target:** SMOG 7.7 to 10.9 by trial, target 8 (`planning/06` §9). Published either way.
>
> **For Phase 6, his reaction while reading, 12/23:** he would not put a rule for a different cancer in front of Sam's parents, since it
> has nothing to do with him. Every rule must still be shown (`08` H1), so **decided, his:** the "Doesn't seem to apply to this
> story" rules sit in a closed section, seen only if the reader opens it. The Phase 6 doc carries this.
>
> **For Phase 6:** a trial with a donor list asks "Would Jess need a donor for this trial?" on some 17 rules in a row.
>
> **The 1/17 target is kept.** Phase 6 can start beside the reads.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four
> questions at the end of `docs/demo-explained.md`.

## 2026-12-23, ~4:30 PM — Phase 5 Part B, step 5 done (the START HERE block as it stood)

> **The Sonnet rehearsal is done and steady:** all 58 labels came back the same twice, and Claude agreed with each. Haiku was
> tried for the explanations to save about $4; it turned one rule backwards, no code check caught it, and **he chose
> Sonnet for both** (Part B doc §10.5, §18b). Spend **$9.63 of $30**.
>
> **Built for it:** line 6's cap is $8.50 and line 2's $9.50 (total unchanged); the build's explanation calls ask for prompt
> caching, and the ledger prices cached tokens. **One build, no second.**
>
> **An outside model read the rehearsal in his place (his, 12/23):** GPT-6.2 Sol, $0.09;
> `docs/phases/evidence/phase-5/rehearsal-review-resolutions.md`. Its good findings are in **`explanation-v5`**.
>
> **Next: step 6, the build** (`demo/build.toml`, `scratch/send.sh`), about $5.90: judgments, then the explanations in Batches with
> `--limit`, his yes for each. **`rehearsal-3` tried v5 and it holds** (doc §18b); prompt work is over. He is adding $5 to the
> Anthropic balance first.
>
> **His two decisions, 12/23:** the project may go past $15, to about $17.20 (`planning/03` §4); and **two models read all the
> explanations while he reads the disputed ones and 20 at random** (Part B doc §11.1). The site must say exactly that.
>
> **Code still to write, before any record:** `records.py`, the sheets and `demo-check` still treat his signature as the read of a
> whole trial. They must record which kind of read each card had, and never a model's as a person's (§11.1 item 5).
>
> **The Opus read after the build looks on purpose for** reversed rules (§10.5), waiting-time rules about a planned treatment, and
> anything said about treatment the child has or has not had (§18b).
>
> **From 12/24 the runner asks for the Console's balance and month's spend.** The price file is refused after
> **2027-01-09**.
>
> **Reading level is above target:** SMOG 9.1 on the rehearsal, target 8 (`planning/06` §9). Published either way.
>
> **For Phase 6:** a trial with a donor list asks "Would Jess need a donor for this trial?" on some 17 rules in a row.
>
> **The 1/17 target is kept.** Phase 6 can start beside the reads.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four
> questions at the end of `docs/demo-explained.md`.

## 2026-12-23, ~12:30 PM — Phase 5 Part B, steps 3-4 done (the START HERE block as it stood)

> **Both prompts are developed:** `judgment-v5` and `explanation-v4` (`demo/prompts/CHANGES.md` says why each version
> exists). Five Haiku rounds, `demo/runs/dev-1` to `dev-5`, **$0.38 of line 5's $0.50**; what each showed is in the Part B
> doc §18b. **This block rides in the commit of steps 3 and 4; read that commit's CI first.** Spend about **$8.69 of $30**.
>
> **Next: step 5, the Sonnet 5.5 rehearsal** on NCT07087002 and NCT02013336 (line 6, his key and his yes). The judgments
> run **twice**, to measure how steady Sonnet is, because Haiku's labels moved between rounds. Then he reads about 20
> explanations, and `demo/build.toml` is written.
>
> **Watch for in the rehearsal:** a number the story never gives called met; silence read as "no"; any word that some
> cancer is left after surgery; any hint that cancer might come back. `explanation-v4` has not been run on any model yet.
>
> **His decision after the rehearsal: how to pay for the build.** It is now estimated at $4.35 or more, and the runner would
> refuse it under line 6's $5.00 cap (doc §10.2, corrected 12/23).
>
> **Two design changes to the approved doc, 12/23, his yes:** the explanation call sees the whole story (§7), and a rule
> that does not apply needs no question. Also: a quote may leave out the trial's own list number (§6).
>
> **From 12/24 the runner asks for the Console's balance and month's spend** (its last reading is 12/16). The price file is
> refused after **2027-01-09**.
>
> **Reading level is above target:** SMOG 8.3 to 10.0 by trial, target 8 (`planning/06` §9). The medical words kept on
> purpose are much of it. Published either way.
>
> **For Phase 6:** a trial with a donor list asks "Would Jess need a donor for this trial?" on some 17 rules in a row.
>
> **The 1/17 target is kept.** His read is the longest piece, roughly 7 to 10 hours (*estimated*); Phase 6 can start
> beside it.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four
> questions at the end of `docs/demo-explained.md`.

## 2026-12-23, ~6 AM — Phase 5 Part B, step 2 built (the START HERE block as it stood)

> **Step 2, the code, is built and reviewed** (Sonnet built, Opus reviewed). **This block rides in its commit; read that
> commit's CI first.** Requests, checks, runner, records, review sheets, reading level: `src/nightingale_coxcomb/demo/`, as
> built in `docs/phases/phase-5-demo-part-b-IMPLEMENTATION.md` §18a. **Nothing sent, no prompt written;** spend **$8.31 of
> $30**, Console $7.69 on 12/23.
>
> **Next: step 3.** Opus writes the judgment prompt (`demo/prompts/judgment-v1/`), a dry run, then **the first paid call**:
> two Haiku requests on line 5, under a cent, to prove that effort and the fixed reply format work together in a Batch. His
> key and his typed yes.
>
> **The price file is still dated 12/10** and is refused after **2027-01-09**; re-dating it breaks many tests (§18a), so it
> waits unless a paid call is wanted after that.
>
> **Confirmed by him, 12/23:** the role `unclear`, added past D1 for three lines of NCT07357519 the record cuts off (doc §4).
>
> **The 1/17 target is kept.** His read is the longest piece, roughly 7 to 10 hours (*estimated*); Phase 6 can start
> beside it.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four
> questions at the end of `docs/demo-explained.md`.

## 2026-12-23, ~5 AM — Phase 5 Part B approved, steps 0-1 (the START HERE block as it stood)

> **Part B's IMPLEMENTATION doc is approved** (his, 12/23 ~4:35 AM; D1-D8 all as recommended):
> `docs/phases/phase-5-demo-part-b-IMPLEMENTATION.md`. **This block rides in the commit of steps 0 and 1; read that commit's
> CI first.** Step 0: the amendments and patches (the Phase 5 and 6 scope docs, `planning/02`, `planning/06`). Step 1:
> `demo/roles.json` (869 lines judged, 879 explained, in the 32 shown trials), the silence key for the eight development
> trials, and `tests/demo/test_roles.py`. **No prompt exists yet and nothing has been spent on Part B;** spend **$8.31 of
> $30**, Console $7.69 on 12/23.
>
> **Next: step 2, the code** (the doc's §10.1, §18), free: Opus writes a `scratch/` prompt, Sonnet builds, Opus reviews. No
> prompt text is written until the roles are committed. Step 3 is the first paid call (Haiku, line 5), and waits for his
> typed yes.
>
> **Added past D1, his to confirm:** the role `unclear`, for three lines of NCT07357519 the record cuts off (doc §4).
>
> **What Part B found that Part A did not name:** many rules are alternatives ("one of the following"), and judged one at
> a time they mislead (D4); 48 lead-ins are requirements, not 30 (D1); some "rules" are exceptions or notes, and judging
> them reverses them (D1); NIH's prompt itself tells the model to read silence as "no" (D3).
>
> **Checked live 12/23:** prices unchanged (the runner refuses its file after 2027-01-09; step 2 re-dates it); Sonnet 5.5
> and Haiku 5.5 active. Sonnet 5.6 exists at the same price; the demo stays on 5.5.
>
> **The 1/17 target is kept.** His read is the longest piece, roughly 7 to 10 hours (*estimated*); Phase 6 can start
> beside it.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four
> questions at the end of `docs/demo-explained.md`.

## 2026-12-22 ~5:15 PM — Phase 5 Part A closed (the START HERE block as it stood)

> **Part A is closed.** **This block rides in the close commit (steps 7 and 8 together); read that commit's CI first.**
> DoD 1-6 met (Part A doc §17a). 721 studies, 32 sampled, 8 a story; every split read (`demo/split-read.md`), **no rule on
> the wrong list**. The read found v2 errors of another kind in seven trials, so the splitter is at **v3: 97.2%** on the
> unseen half, like v1 and v2; only v1's is a first look. Figures: `docs/phases/evidence/phase-5/part-a-figures.md`.
> Part A cost $0; spend **$8.31 of $30**.
>
> **Next: Phase 5 Part B, its IMPLEMENTATION doc first** (his: "tomorrow we'll start right in on part b"), a fresh Opus
> session. Read the scope doc `phase-5-demo.md` (Delivers 8 on, decisions 4-5), Part A doc **§14** (what Part B cannot
> change) and **§21** (what it starts from). He approves it before any prompt is written or any paid call is made. It must
> settle:
> 1. **Lead-ins that are requirements themselves** (about 30, unlabeled under D3). Recommended: judge them too.
> 2. The evidence rule's two directions, and the call's shape: per rule or per trial (§21).
> 3. Rules that read against the list the record has them on, and the rule "None" (§21).
> 4. Checked live first: the prices page (the runner refuses its file after 2027-01-09), model IDs, the Anthropic balance.
>
> **The 1/17 target is kept** (his, 12/22 ~5:08 PM; Part A doc §16), now with four days or more to spare.
>
> **Open, his:** the README's status line and `SELECTION_WORDS`, to re-read in his own words by Phase 6-7; the four questions at the end of
> `docs/demo-explained.md`.

## 2026-12-22, midday — Part A step 6 (the START HERE block as it stood)

> **Step 6 is done.** **This block rides in its last commit (v2's lock, the selection, v2's score); read that commit's CI
> first.** The splitter's section agreement with NIH's file on the unseen half: **v1 97.2%, with one real error; v2
> 97.2%, with none** (1,375 of 1,414 both times; 95% 96.3% to 98.0%). v1 had left four exclusion rules on the inclusion list,
> unlogged (NCT03721068); v2 refuses that trial. Both scores are published; v2's is not independent of v1's finding.
> Rule 4 is on: **63 / 19 / 40 / 50** trials pass for all / medullo / nb / osteo. Project spend unchanged, **$8.31 of $30**.
>
> **Next: step 7** (Part A doc §10, §13, §18 row 7), free, on the laptop, a fresh Opus session:
> 1. `demo sample` (8 per story, by seed), `demo split`.
> 2. Claude reads every sampled trial's split against its record, `demo/split-read.md` (§13). Look for: a rule on the
>    wrong list, a heading with no colon that stays over general rules, `open_list` items, a rule read as a heading (it
>    would not be judged). A splitter error found here means a v3.
> 3. **His commit**, one for all of it. Then step 8 (`summary.json`, the explanation's first half, Part A's close).
>
> **Open, his:** the README's status line and `SELECTION_WORDS` in `demo/sample.py` were rewritten by Claude at his ask on
> 12/22; he re-reads both in his own words by Phase 6-7. **Calendar:** Part A was estimated to land 12/24-12/26; the 1/17
> target is re-read at Part A's close (D8).

## 2026-12-21, the day's end — Part A steps 0-5 (the START HERE block as it stood)

> **Part A's steps 0-5 were all done on 12/21.** 4b is committed and pushed (`694fe2e`, CI green). **This block rides in
> the step 5 commit; read that commit's CI first** (`gh run list --limit 1`, look for `success`). Step 5: the snapshot
> `demo/snapshot/2026-12-21/` (469 / 40 / 108 / 132 studies for all / medullo / nb / osteo, 721 distinct), the selection
> by rules 1-3 (67 / 20 / 48 / 57 pass), the real-record tests. Every part of `make check` run and green ~4:25 PM:
> 3,506 pytest, 145 Vitest. v1 spend unchanged, **$8.31 of $30**.
>
> **Next: step 6, the splitter's score** (Part A doc §12 with its as-built notes, §18 rows 4 and 6). A fresh Opus
> session, on the laptop, free. In this order:
> 1. `demo splitter-known-answer` (reads NIH's 1.17 GB file; check the extract is under 1,024 KB), `demo splitter-draw`;
>    **his commit**.
> 2. `demo splitter-score --dev`; improve `splitter.py` **reading dev-half trials only**. Known work: §18 row 4. **His
>    commit** of `splitter.py`.
> 3. `demo splitter-lock`, then `demo select` (rule 4 comes on); **his commit, both together** (the lock alone is red).
> 4. `demo splitter-score --test`, **once**; **his commit**. Every disagreement read and named (§12.3).
>
> **Done means:** `score-test-v1.json` committed, `demo-check` green, the score beside its 98% line. Then step 7 (the
> sample, the split files, each one read).
>
> **Open, his, none blocking step 6:** the README's status line (stops at Phase 2; his words); `SELECTION_WORDS` in
> `demo/sample.py` (Claude's placeholder, his to rewrite in Phase 6). **Calendar:** Part A was estimated to land
> 12/24-12/26; the 1/17 target is re-read at Part A's close (D8).

## 2026-12-21, earlier in the day — Part A steps 0 to 4b (the START HERE block as it stood, newest first)

> **12/21 ~4:10 PM: step 4 DONE. 4b built (Sonnet) and REVIEWED (Opus); this block rides in its
> commit, read that commit's CI first.** One defect fixed: a rule that only mentions the other list ("Absence of any
> exclusion criteria") moved every rule after it to the wrong list, unlogged; unreadable list openers now leave their
> rules unplaced (set aside by rule 4). One error in Opus's prompt fixed: headings now count in the splitter's score, as
> §12.2 says. The lock also names the scoring code, the known answer and the draw. `make check` 3,484, web 145. Part A
> doc §11.4, §12.3, §18 row 4. **Next: step 5, the snapshot** (`demo snapshot`, Opus runs it with his OK), **away from
> ClinicalTrials.gov's weekday refresh (about 8 AM Central)**; then `demo select`, the real-record fixtures (§9.2),
> selection sizes under 1,024 KB, his commits. Then step 6 in §18 row 4's order (the known answer and the draw are
> committed **before** the lock; the test half once, last). v1 spend unchanged, $8.31 of $30.

> **12/21 ~3:20 PM, the session's end: Part A steps 0-3 DONE, step 4a DONE.** Commits: `6fe4d58`
> (steps 0-1, terms, D9), `a987a88` (steps 2-3), `1611617` (4a), all pushed; **the four stories FROZEN** (~3:15 PM,
> `story-v1.json`; his commit of the freezes pending, below). **Next, in order:** (1) **4b**: a fresh Sonnet chat, "Read
> `scratch/p5-s4b-splitter-score-sample-prompt.md` and do exactly what it says ...", report to
> `scratch/p5-s4b-report.md`; (2) **a fresh Opus session reviews 4b** from that report (as 4a was reviewed: read the
> code, run `make check`, fix small things, record in the IMPLEMENTATION doc §18 row 4), then his 4b commit; (3) **step
> 5, the snapshot** (`demo snapshot`, Opus runs it with his OK), **away from ClinicalTrials.gov's weekday refresh
> (about 8 AM Central)**; then `demo select`, real-record fixtures for the hard rules (§9.2), selection sizes checked
> under 1,024 KB, his commits (snapshot, then selection). Then step 6 (the splitter: dev half, lock, test half once).
> **CI green on all three pushed commits** (read by him ~3:30 PM: runs 50839441459, 50875678112, 50900601093). v1 spend
> unchanged, $8.31 of $30.

> **12/21 ~12:05 PM: steps 0-1 committed (his `6fe4d58`, pushed; CI to be read by him). STEP 2 DRAFTED, uncommitted:**
> four fact sheets, `demo/stories/{all,medullo,osteo,nb}/facts.md` (Nora 4y5m ALL; Sam 9y2m medulloblastoma; Jess
> 15y7m osteosarcoma; Lily 6y10m relapsed neuroblastoma). **Found: NCI's neuroblastoma patient information is no longer
> PDQ** (nine NCI patient pages, 10/23/2024, five cited; IMPLEMENTATION doc §6). **Fresh-subagent source check DONE**
> (`demo/stories/source-check.md`): nothing NOT FOUND, dates all match, ten rows corrected. **His read ~12:44 PM: approved
> (step 2 done). Step 3: the four story drafts written (`story-v1.txt`, word check clean), **approved by him ~12:48 PM, unchanged**;
> real-child check done. The freeze waits on step 4's code (`demo story-freeze`). His commit `a987a88` (steps 2-3).
> **Step 4 prompts written (~1:45 PM), split 4a / 4b:** `scratch/p5-s4a-...-prompt.md` first (fresh Sonnet), Opus
> reviews from `scratch/p5-s4a-report.md`, his commit; then 4b the same way.** **4a BUILT (Sonnet ~3:00 PM) and REVIEWED
> (Opus ~3:30 PM):** no defect; one fix (`check.py`, `cli.py` off `STDLIB_ONLY`); `make check` 3,369, web 145. Next: his
> 4a commit; then the four freezes (his OK on the numbering); then 4b in a fresh Sonnet chat. Root at its cap (16 of 16) with `demo/`.
> **12/21 ~9:30 AM: step 1 DONE too** (the link form checked by him: 108 / 40 / 132 / 469 recruiting, equal to the
> API's; no official rate limit found on a further search, third-party ~50/min recorded as unverified). **Next: his
> step 0-1 commit, then step 2, the four fact sheets.** **D9 DECIDED ~9:41 AM (his): (a)**: the linking page asks
> sites "please do not make static copies of studies"; the Terms allow distribution on conditions; the demo keeps its
> dated snapshot and meets the page's reason on every page (IMPLEMENTATION doc §19; Phase 6 scope doc amended).
> **12/21 ~9:15 AM: step 0 DONE, step 1 nearly done, nothing committed.** Step 0: the amendment block on
> `phase-5-demo.md`; patches to `planning/06` §6.1 and §7, `planning/02` §2.6, `planning/04` §3.3; the Phase 6 scope
> doc's amendment. **`planning/07` is NOT patched** (the doc's §3 listed it): it is hashed by `benchmark/lock.json`, so
> an edit would fail `lock-check`; its splitter line stays true under D1. Step 1: he read the terms (1/31/2023), the API
> pages and the disclaimer in his browser; quoted in `docs/DATA-LICENSES.md` with what each condition means here
> (redistribution allowed on conditions; **"keep the data current" is not literally met by a snapshot**, answered by
> the date, the live link and the line that the live record governs; **every modification must be described**, a
> Phase 6-7 deliverable); no rate limit stated anywhere. Guard test added. **Left in step 1:** the full-search link
> form, confirmed by his clicks with the four counts (done, above). `make check` green. Then his small first commit.

> **12/21 ~2:12 AM: Part A's doc APPROVED (his), D1-D8 all (a).** **Next, in a fresh session: step 0's rest** (the
> amendment block on `phase-5-demo.md` and the planning patches listed at the end of the doc's §3), **then step 1:
> ClinicalTrials.gov's terms in his browser**, before any trial text is committed. The rest of this block is as drafted.

> **12/21: Phase 4's close is committed and pushed** (his `1c6a63e`, 12/20 1:51 PM, local equal to origin); **the
> `arm5-v1` tag is on it at origin**, so his `gh release create` ran (the release page not read by Claude: `gh` was
> denied in-session). **CI on `1c6a63e` to be read by him** (`gh run list --limit 1`, look for `success`). Recorded in
> the Part 2 doc (§12 row 7, §15 step 9) and ROADMAP's Phase 4 row.
> **Phase 5 Part A's IMPLEMENTATION doc is DRAFTED**, nothing run: `docs/phases/phase-5-demo-part-a-IMPLEMENTATION.md`
> (Part A only, as the scope doc's decision 2 has it; Part B's doc is written from what Part A measures). **None of
> Part A had begun** (the calendar had it from week 1). Live checks that night (its §2), all in scratch, nothing
> committed: the API (2.0.5, data 12/18); **the criteria are nested markdown**; **147 of today's recruiting records
> still hold NIH's split text word for word**, a real known answer for the splitter (D1); the terms page is a script
> shell, so **his browser** (step 1); **Sonnet's measured "not enough information" recall 43.8%, and the evidence rule
> catches 44 of its 105 unsupported reassuring labels** (carried to Part B, §21); the local-model demo bar settled by
> rule (-18.8 vs -3: nothing built). **The scope doc is reviewed in §3**: 11 findings, amendments applied at step 0 on
> his approval. **Next (as drafted): his read and D1-D8 (§19)**; then step 1, the terms in his browser (about 10 minutes), before
> any trial text is committed. Calendar (§16): 1/17 holds at the faster half of every range; D8 puts Phase 6 Part B
> into Phase 5's waits. Ledger unchanged: v1 **$8.31 of $30**.

## 2026-12-20 ~2:15 PM — Phase 4 closed: arm 5 +12.0 points, distinguishable (the START HERE block as it stood)

> **12/20: Phase 4 closed, the close uncommitted** (his call: one close commit after the write-up). Step 7's lock
> `7a59616` pushed, CI green. **`eval-v1-fine`** 12:29-1:19 PM, 210/210, all fully on the GPU, his commit `4ad2838`,
> pushed. **`reveal-fine`, once:** N 959; **P2 +12.0 points, 98.3% interval 1.4 to 21.3: distinguishable on this
> benchmark**; arm 5 70.7% (678), base 58.7% (563), the teacher 70.7% (678; teacher minus arm 5 0.0, 95% -7.3 to 6.7).
> Of the 115: about 64 fewer wrong labels, about 51 fewer unreadable/missing/invalid, 4 fewer cut off; parsed-only
> 64.3% to 73.1%. **Noted for Phase 5:** "not enough information" recall 62% to 26% (the student picks a definite
> answer). Written: the reveal's 4 files; the explainer's post-reveal section; Part 2 doc §10-§12 (DoD 1-7 met; 7's CI
> after his push), §15 steps 8-9; ROADMAP's row; `0.4.0`. **The release** is assembled at `~/nc-arm5/release-arm5-v1/`
> (epoch-2 adapter + config, the two JSONL, Qwen's license, NOTICE, SHA256SUMS). Ledger: v1 **$8.31 of $30**, lines
> 3-4 **$3.56 of $8**. **Next: `make check`; his close commit and push, CI green; his `gh release create` (the
> command is in the session; tag his to confirm); then Phase 5's IMPLEMENTATION doc (the demo), on a calendar well
> ahead of 1/17.**

## 2026-12-20 ~12:15 PM — step 7 done: tensor check passed, stage 3 locked (the START HERE block as it stood)

> **12/20: Part 2 step 7 done** (laptop, free). Step 6 committed `4583f86`. Export by Phase 2's path: `fine-q4_k_m.gguf`
> `624d2b61...`; **the tensor check passed** (128 tensors differ, all LoRA targets, none outside; `evidence/phase-4/
> arm5-export.md`). `nc-qwen3.5-4b-fine` in Ollama, digest `2bb9e8d1...`; `arm5-fine-check` replied and parses. Stage 3
> `addendum-3.toml` committed `7bdf8ac`; **`lock-arm5-3.json` written, his commit + one push + CI green next.** **Open
> before step 8:** the check call ran partly on the CPU (an image app held ~2.5 GB of the 6 GB GPU; 9 tok/s vs the base
> arm's 36, all its calls fully on the GPU). **`eval-v1-fine` waits for `/api/ps` size = size_vram** after the GPU is
> freed and the model reloaded. **~12:13 PM: done, 3,416,417,894 of 3,416,417,894 in VRAM (the base arm's exactly).** Part 2 doc §9 as-built note, §15 step 7 done. Ledger unchanged: v1 **$8.31 of $30**.
> **Next: his lock commit and push; the placement check; then step 8, `eval-v1-fine` (about an hour, him at the
> terminal), then `reveal-fine` once.**

## 2026-12-20 ~11:30 AM — step 6 done: rental B, arm 5 trained, epoch 2 kept (the START HERE block as it stood)

> **12/20: Part 2 step 6 done, uncommitted** (rental B, him at the terminal, Opus reading back). Community **RTX 3090**,
> $0.231/hr, ~8:12-11:12 AM, **$0.70** (ledger: $7.14 to $6.44; $0.02 of it gone before the deploy, unexplained).
> Venv from the pin alone (two passes), freeze = the pin byte for byte; a 16-record probe on the longest examples
> passed (peak 18,222 MiB of 24,576); **525 steps in 1:34:16**; validation loss **0.289 / 0.281 / 0.288, epoch 2 kept**
> by the rule; merge: nothing missing. The 9.3 GB merged folder and all three adapters are in `~/nc-arm5/part2/`, every
> file checked; pod deleted (HTTP 204), console $0.000/hr. **Found:** the pin cannot hold setuptools/wheel (`pip freeze`
> omits them on 3.11); setuptools 84.2.1 + wheel 0.48.0 added with his yes, freeze unchanged. Record:
> `docs/phases/evidence/phase-4/training/training.md` "Rental B" (+ `losses.json`, `MERGE-RECORD.json`,
> `pip-freeze-train.txt`), `evidence/phase-4/rentals.json`; Part 2 doc §8 as-built note, §15 step 6 done. Stage 3's
> loaders read all of it (epoch 2 agrees; freeze difference none). Ledger: v1 **$8.31 of $30**; GPU lines 3-4
> **$3.56 of $8**. **Calendar:** ahead of the doc's pace (Part 2's close ~12/22-12/24); v1.0 target 1/17.
> **Next: his commit of the training evidence; then step 7 on the laptop (free): the export, the tensor check,
> `Modelfile.fine` in Ollama, stage 3 and its lock (§9.1-§9.4).**

## 2026-12-19 ~9:45 AM — step 5 done: the training file, 2,798 + 285 (the START HERE block as it stood)

> **12/19: Part 2 step 5 done, uncommitted** (laptop, free, Opus). `arm5 build-training` wrote `~/nc-arm5/part2-data`:
> **training 2,798 kept** (195 unparseable, 4 cut off, 3 tokenizer gap), **validation 285** (15 unparseable); rebuilt
> once elsewhere, **byte-identical**. **Its first try refused:** 3 of 3,300 prompts hold U+037E GREEK QUESTION MARK
> (trial text, looks like ";"); the pinned tokenizer's NFC normalizer makes it ";", Ollama's llama.cpp does not, so the
> counter read 1, 1, 5 tokens fewer. **His call ~9:28 AM: Opus changed `build_training.py` in-session** to drop such a
> record (only when NFC changes the prompt and Ollama counted more; any other gap still refuses), counted and listed;
> 3 tests; **deviations entry 9**. No test prompt holds such a character (base and teacher 210/210 match): no score
> moves. Record + SHA-256s: `docs/phases/evidence/phase-4/training/` (`training.md`, `summary.json`); Part 2 doc §7
> as-built note, §15 steps 3-5 marked done. `make check` **3,159** pytest + 145 Vitest, green. Ledger unchanged:
> v1 **$7.61 of $30**. **Calendar:** on the doc's pace for Part 2's close ~12/22-12/24; v1.0 target 1/17.
> **Next: his commit of step 5; then rental B's runbook (Opus), then rental B (training, an afternoon, him at the
> terminal).**

## 2026-12-18 ~9:15 PM — rental A done: the rule holds; the sample is in (the START HERE block as it stood)

> **12/18: Part 2 steps 2-4 done.** C2 `91c9cdf` + C3 `18ec733` (`lock-scoring-2.json`) pushed together, CI green.
> **Rental A** (~1:45-9:07 PM, community **RTX 3090 Ti**, $0.28/hr, D6 (a): no 3090 listed; **$2.05**): the teacher's
> digest recurred exactly (`7461781e...`); **`eval-v1-teacher` 210/210, no reply 0, 16 min at P=4**, his commit
> `44b1841`; **`reveal-teacher`, once: teacher 70.7% (678 of 959, 95% 64.3-76.4), teacher minus base +12.0 points
> (95% 4.1-19.5): THE RULE HOLDS**, his commit `f81212c`, pushed. **The sample: validation 300/300, training
> 3,000/3,000, no reply 0** (one stop at 582 when the host's network dropped 4:43-4:54 PM; resumed, nothing lost).
> Surprises, for rental B's runbook: the host carried a removal notice (kept; refuse such hosts next time); its GitHub
> path refused connections (fixed by `~/.curlrc` `retry = 8` + `retry-connrefused`); the network drop. Running log:
> `scratch/phase-4-part-2-log.md`. **CI was red on `f81212c`:** a test-isolation gap my step 2 review missed
> (`test_assemble.py`'s fixture left Part 2's results paths at the repo's own files, which exist since the reveal);
> fixed in the backup commit. Ledger: lines 3-4 **$2.86 of $8**, v1 **$7.61 of $30**, RunPod balance $7.14.
> **Next: step 5, the training file (laptop, free; Opus), then rental B's runbook and rental B.**

## 2026-12-18 ~1:30 PM — Part 2 step 2 built and reviewed (the START HERE block as it stood)

> **12/18 ~1:30 PM: Part 2's step 2 is built (Sonnet) and reviewed (Opus): no defect.** As built: the Part 2
> IMPLEMENTATION doc §5.7. `make check` 3,154 passed, every target green **except `lock-check`, red by design**:
> `lock-scoring.json` hashes `assemble.py`, and its successor can only be written from a commit holding the new file.
> **So C2 and C3 go back to back, pushed once** (Opus's call at his say-so): his C2 (the code and its tests
> alone), then `run lock-scoring --write` from C2 writes `benchmark/lock-scoring-2.json`, then his C3
> (that file, every doc and deviations entry 8), one push, **CI green on C3**. Every official send and both reveals are refused until
> C3. One change at review: stage 3's lock also hashes rental B's own freeze. **Next after C3: the runbook for rental
> A (`scratch/phase-4-part-2-runbook.md`), then rental A, the teacher's 210 test calls and `reveal-teacher`.**
> **~1:30 PM: C2 is `91c9cdf`** (the code alone; the docs ride in C3); **`lock-scoring-2.json` written from it**
> (`assemble.py` `d381529d...`, checked by hand against `git show 91c9cdf`), `make check` fully green, 3,154.
> Ledger unchanged: v1 **$5.56 of $30**.

## 2026-12-18 ~9:35 AM — Part 1 closed; arm 5 kept; Part 2's doc next (the START HERE block as it stood)

> **Part 1 is closed** (its IMPLEMENTATION doc §16c, DoD 1-8 met), with his two commits: `2da3bfe` (stage 2, the
> records, the `train.py` fix; `lock-arm5-check` red there by design) and the close commit (both locks, these docs),
> **pushed together; read CI on the close commit.** **The arm-5 rule: all five conditions hold, arm 5 is kept**
> (`docs/phases/evidence/phase-4/cut-rule.md`). **Stage 2** (`benchmark/arm5/addendum-2.toml`, `lock-arm5-2.json`):
> RTX 3090 community at $0.237/hr, teacher digest `7461781e...`, P=4, **N 3,000, V 300** (3,663 would fit; Part 2
> projected $6.00 of the $7.19 left). **Stage 1 re-locked** as `lock-arm5-1-2.json`: `train.py` now sets
> `UNSLOTH_LORA_BASE_INT8=0` itself (deviations entry 7; no setting changed). **Records:** `toy-run.md` (the rental,
> from the running log; corrections: the training's memory peak was 18,768 MiB, not 21,237, which was the teacher;
> the export time is a bound, about 4 minutes), `toy-run/` (the pod's small files), `benchmark/arm5/pip-freeze-train.txt`,
> `checks.md`'s dashboard line (12/18 ~9:15 AM, his: no pods, no network volumes, $0.000/hr, $9.19), and
> **`docs/lora-and-distillation-explained.md`, with a four-question check for him.** Ledger: v1 **$5.56 of $30**;
> lines 3-4 $0.81 of $8. `make check` green, 3,022.
> **12/18 ~12:45 PM: Part 2 steps 0-1 DONE, step 2's prompt WRITTEN** (all uncommitted; rides in C2 with the code).
> Step 0: the scope doc's amendment block (D1; and D4, which supersedes its Delivers 9 "Committed"), `planning/05`
> patched (§4.5 item 0 and the Phase 4 row also said "exported on the rented machine"). Step 1 (`checks.md`, Part 2
> section): teacher file, Ollama 0.40.22 and all 118 training pins still available; **laptop: hibernate after 15 min
> on AC** (sleep never; on Modern Standby it counts from sleep), screen-off and lid unsettled, so the runbook adds a
> keep-awake. **Next: a fresh Sonnet session builds from `scratch/p4-s2-part2-code-prompt.md`**, reporting to
> `scratch/p4-s2-part2-report.md`; then an Opus review, his C2, then step 3 (`lock-scoring-2.json`, the runbook,
> C3). The prompt carries six refinements to the doc's §5, recorded as its §5.6 (his to overrule): Phase 3's
> `ARM_RUNS` untouched so `eval-v1.json` never moves; two files per reveal; the Part 2 runs kept out of `OFFICIAL`;
> arm 5's one-time costs by rule from the ledger; a new `check_export.py` decides the tensor check; a guard on the
> sample runs until the rule holds.
> **12/18 ~11:20 AM: CI green on the close commit `1170949`** (C-A `2da3bfe` was pushed alone and is red on the
> by-design `lock-arm5-check`; nothing to fix). **Part 2's doc APPROVED, D1-D7 as recommended (his); work continues
> in a new Opus session from step 0 (amendments) and step 1 (live checks), then step 2's Sonnet prompt.**
> **12/18 ~10:20 AM: Part 2's IMPLEMENTATION doc DRAFTED** (`docs/phases/phase-4-fine-tuned-arm-part-2-IMPLEMENTATION.md`,
> committed as a draft with the close at his call, nothing run): **next, his D1-D7 (§13) after his run**, then the
> code (Sonnet), `lock-scoring-2`, rental A. The draft answers each of these, from `toy-run.md` §9: (1) **arm 5's export must match the base arm's**
> (the `ssm_a` 1-ULP finding; Claude recommends converting the merged weights on the laptop); (2) the driver and the
> torch CUDA 12.6 swap; (3) **about 7 h of teacher calls and hours of training**, past the 240-minute timer, so the
> sittings and timers are planned; (4) the longest examples' memory; (5) the gate's and the scoring assembly's
> acceptance of the teacher and arm 5 (Part 1 doc §19); the teacher's 210 test calls first, and the teacher-beats-base
> rule. **Calendar:** about five days ahead; Phase 5's stories fill Part 2's waits.

## 2026-12-17 ~4:45 PM — the rental done, $0.80; step 6's records next (the START HERE block as it stood)

> **Step 5, the rental, is done** (~1:06-4:28 PM, a community **RTX 3090** at $0.24/hr all in; **$0.80**; deleted by
> `pod.sh _fire 0`, HTTP 204; Pods list empty). Every fact is in `scratch/phase-4-rental-log.md`. **Results:** the
> 27B teacher passes `07` §10.1 (19 of 20 valid at P=1 and P=4); **the rule chose parallel 4, 7.37 s per valid
> answer** pooled (`timing.json`, `timing.md`); 17 of 20 replies differ between P=1 and P=4 (recorded). Training files:
> 47 kept, 3 unparseable; 5 validation. **The zero-step check passed on the pod** (393 of 393 tensors equal; nothing
> needed restoring); **the toy adapter trained** (bf16, the collator check passed, 766 tokens/s, eval_loss 0.3227),
> exported, and **its one laptop check call parsed** (`arm5-toy-check`, ok). Adapter: 21,233,664 weights.
> **Findings for Part 2:** (1) **the export is not bit-portable across machines**: the pod's base export differs from
> the laptop's base arm in 35 values of the 21 `ssm_a` tensors, each by 1 ULP (`-exp(A_log)` rounding, Intel vs
> AMD): arm 5's export must match the base arm's (convert on the laptop, or take `ssm_a` from the base arm's GGUF);
> (2) **Unsloth 2026.12 runs a 3090's frozen base in int8 by default**: the toy set `UNSLOTH_LORA_BASE_INT8=0` to
> keep stage 1's bf16; `train.py` needs it (a dated fix, `lock-arm5-1-2`); (3) the host's driver (CUDA 12.5) needed
> torch's cu126 build; (4) the pod's clock ran ~2 h slow; (5) idle SSH drops: use `-o ServerAliveInterval=30`.
> Ledger: lines 3-4 **$0.81 of $8**, gpu balance $9.19, v1 **$5.56 of $30**. One test corrected (every saved run
> pin now may carry a parallel count when its run has invocation files). `make check` green, 3,021.
> **Next:** his backup commit of the run folders and today's records; then **step 6** (Opus): `toy-run.md`, the
> measurements, stage 2 and its lock, the size rule's N, the cut-rule record, the LoRA explainer, ROADMAP.
> **Calendar:** about five days ahead; Part 1 can close 12/18-12/19.

## 2026-12-17 ~11:45 AM — Runpod ready, terminate test passed; the rental next (the START HERE block as it stood)

> **Steps 1-4 of Part 1 are done** (`docs/phases/evidence/phase-4/checks.md`). His Runpod account: **$10 deposited**
> (the console's minimum; **$8 stays the spending stop**, his call), Auto-Pay disabled, signed in through GitHub, no
> API key, Runpod's agent setup declined. SSH key `~/.ssh/nc-runpod` on Credentials. Prices that hour: **community
> 4090 $0.34** but **"Unavailable" with Public IP ticked**; secure 4090 $0.89, unavailable; with a public IP, a
> community **RTX 3090 (24 GB) $0.22** and 3090 Ti $0.27 were listed. **The terminate test PASSED, $0.01:** a
> community 3070 with a public IP took `scp` and `ssh` with the new key, `pod.sh deadman 2` deleted the pod by
> itself (Pods list empty, spend $0.000/hr). Ledger: lines 3-4 **$0.01 of $8**, gpu balance $9.99, v1 $4.76.
> **Next: the rental (§12-§13), one sitting of about three hours with him at the terminal.** Open before it: the
> card (a community 4090 with a public IP when one is listed, or the 3090; the card is stage 2's), the template and
> CUDA version for training, and a runbook of every command in order. **~12:15 PM: the runbook is written**
> (`scratch/phase-4-rental-runbook.md`, twelve steps); **smaller choice 6's copy-back had no code, now built**
> (`benchmark/arm5/restore_untouched.py`, his call; the Part 1 doc §16b item 4). **Uncommitted:** these docs,
> `checks.md`, the ledger, the copy-back and its tests; **his commit is the runbook's step 0**, before deploying. **Calendar:** about five days ahead; Part 1 could close around 12/20-12/23.

## 2026-12-17 ~9:20 AM — stage 1 locked and pushed; his Runpod checks next (the START HERE block as it stood)

> **Steps 2 and 3 are done.** His C2 `9ff6faf` (the Part 1 doc, step 1's `checks.md`, step 2's code with the review's
> three fixes, the draws, `addendum-1.toml`) and C3 `5f37f92` (`benchmark/lock-arm5-1.json`, written from `9ff6faf`)
> are pushed; **CI green** (run 50085143659; `lock-arm5-check` matches). Arm 5's settings are now fixed before the
> teacher's first answer (DoD 2). **Nothing sent, rented or downloaded; lines 3-4 still $0 of $8.** **Next:** his
> RunPod console items (§9.1: the 4090's community and secure prices that day, the deposit of no more than $8 with
> auto-pay off, the zero-balance wording, a new `~/.ssh/nc-runpod` key added, whether community 4090s list a public
> IP with TCP 22) into `checks.md` and a ledger `balance` row; then **the terminate test** (§9.2, about two cents);
> then the rental (§12-§13). **This doc edit is uncommitted and rides with the next commit.** **Calendar:** about
> five days ahead; Part 1 could close around 12/20-12/23.

## 2026-12-17 ~9:15 AM — step 2 reviewed; draws and stage 1 written; his C2 next (the START HERE block as it stood)

> **Step 2's code is built** (Sonnet) **and reviewed** (Opus): no defect in the laptop code; three fixes at review
> (his yes), all in files stage 1 hashes: `train.py` checks that the trainer's collator keeps the completion-only
> labels before the first step; `pod.sh warm` loads the teacher before every timed run (the rule's wording says so);
> `train.py` records which modules the adapter reaches. **His call: the guide's seven LoRA names kept** (every
> layer's feed-forward block, 8 of 32 layers' attention). Record: Part 1 IMPLEMENTATION doc §16b. **Step 3's writes
> are done and ride in C2:** the held-out slice (seed 20261202), both orderings (training 26,538 calls, 773 KB, whole;
> validation 4,336), `addendum-1.toml`; `arm5 draws --check` equal. `make check` green. **Nothing sent, rented or
> downloaded.** **Next, in order:** his read of `benchmark/arm5/addendum-1.toml`; **his C2** (step 0's docs, step 1's
> `checks.md`, step 2's code, the draws, stage 1); `lock-arm5 --stage 1 --write` (Opus); **his C3, the lock alone,
> pushed, CI green: the last commit before any teacher call**; then his RunPod console items (§9.1) and the terminate
> test. **Calendar:** about five days ahead; Part 1 could close around 12/20-12/23.

## 2026-12-17 ~8:15 AM — Part 1 approved; step 2's prompt next (the START HERE block as it stood)

> **Phase 3 fully closed:** his close commit `01d4e15` pushed, CI green (run 49924911008), so its DoD 8 is met (the
> Phase 3 doc still says "pending CI"; recorded here). **The 12/17 halfway re-plan:** nothing slipped, so no lever
> is pulled; the one item parked for it, the three-story cut line, is answered by the calendar: **no cut, four
> stories** as the Phase 5 scope doc plans (his call, 2026-12-17 ~7:35 AM; `planning/05` status line). Phase 5's
> story drafting runs in Phase 4's waits (his, as recommended).
> **Phase 4 Part 1's IMPLEMENTATION doc is APPROVED** (his, ~7:59 AM, D1-D6 all as recommended):
> `docs/phases/phase-4-fine-tuned-arm-part-1-IMPLEMENTATION.md`. Step 0 done: the scope doc's amendment block,
> deviations log entry 6 (`07` §10 made exact by a three-stage addendum), `planning/05` §5.1 and ROADMAP (**arm 5's rule
> is applied as soon as Part 1's record is complete, no later than 1/04**). **Next:** (his C1 folded into C2, his call ~8:05 AM) step 1 (the free
> checks: the teacher file's revision and SHA-256, the 27B's tokenizer against the 4B's, his RunPod console and SSH
> key); then step 2's code by a fresh Sonnet session from `scratch/p4-s2-part1-code-prompt.md` (written ~8:35 AM), reviewed by a separate Opus, then his C2 (step 0's docs included). Found writing the doc: the
> gate still refuses arm 5 (the Phase 2.5 amendment was doc-only; Part 2 builds it); nothing yet proves Unsloth's
> merged save keeps the base arm's tensors (the zero-step check, D6). **Calendar:** about five days ahead; Part 1 could
> close around 12/20-12/23.

## 2026-12-16 ~5:00 PM — Phase 3 closed; his close commit next (the START HERE block as it stood)

> **Phase 3 is closed** (v0.3.0; DoD 1-8 in `docs/phases/phase-3-official-runs-IMPLEMENTATION.md` §16e), pending his
> close commit and its CI read. Every official run ran 2026-12-16 in one afternoon, none stopped, resubmitted or
> retried; the record checks passed; **the reveal ran once at `d6c33be`** (`docs/phases/evidence/phase-3/summary.md`):
> Haiku 74.0%, Sonnet 77.4%, Opus 79.1%, the open base model 58.7% (below the 65.1% floor), GPT-4's saved answers 87.8%
> (a reference, with the anchoring caveat, `07` §2.1); **P1 and P3 both distinguishable on this benchmark**; P2 waits on
> Phase 4; the probe matched 0 of 10. **Line 2 spent $3.00; v1 $4.75 of $30** (`planning/03` patched; the $15 point is
> crossed, at central figures, only at the pre-launch review). New: `docs/paired-tests-explained.md` (his check
> answers pending). **Next:** his close commit, push, CI green; then **Phase 4** (the fine-tuned arm): its
> IMPLEMENTATION doc, approved before any code; arm 5's cut rule runs Monday 2027-01-04 and reads no score. **For
> Phase 6's methods page:** §16e's carried-forward list (Haiku's 4.2-point run spread beside P3's 5.1; rehearsal
> finding 3). **His:** the README's status line (stops at Phase 2). **Calendar:** Phase 3 planned 12/21-12/27, closed
> 12/16: about five days ahead.

## 2026-12-16 ~4:05 PM — every official run done; record checks next (the START HERE block as it stood)

> Every official run complete in one afternoon (the base arm, the probe, eight Batches), line 2 $3.00, v1 $4.75; no
> score seen. Next were his commit of runs 2-5, the record checks and the reveal.

## 2026-12-16 ~2:35 PM — base arm and probe done; the Claude Batches next (the START HERE block as it stood)

> C3 `ea76a84` pushed, CI green; the base arm (210/210, 1 loop) and the probe (10/10) ran 1:20-2:31 PM. Next were
> the eight Claude Batches. (Corrected that day: the runs were about five days ahead, not two weeks.)

## 2026-12-16 ~1:20 PM — step 4 written; his C3 next (the START HERE block as it stood)

> Step 4 written, uncommitted: the scoring lock from `a56f8ae`, `projection.md` (Opus part 2 the tightest money
> point, margin about $0.93), `scratch/phase-3-runbook.md`. Next was C3, pushed, CI green, then the base arm.

## 2026-12-16 ~12:45 PM — rehearsal done; step 4 next (the START HERE block as it stood)

> **Step 3, the rehearsal, is done.** His commit `e1561e3`; `rehearsal-probe-2` sent 4; his commit `a56f8ae`;
> `record-checks --rehearsal` passed every check. Finding 3 decided; his docs commit folded into C3; the hook fix
> for the scoring lock made. Next was step 4.

## 2026-12-16 ~10:15 AM — rehearsal run; fixes built (the START HERE block as it stood)

> **The rehearsal ran 9:09-9:36 AM** (his terminal, at `cbad00d`, the pilot's 5 TREC calls): every send path worked,
> $0.02 on line 1. Write-up: `docs/phases/evidence/phase-3/rehearsal.md`. **Its two code findings are fixed**
> (IMPLEMENTATION doc §16d): the probe's run record now states the options it sends, so the probe runs again as
> `rehearsal-probe-2`; `record-checks --rehearsal` reads the rehearsal's real records, and every passing check names
> what it read. Built by Sonnet, reviewed by Opus (no defect), the third change by Opus at review (his yes).
> `make check` green, 2,846. **Nothing official has been sent; no test patient has been sent.** **Next, in order:**
> his commit of the fixes, these docs, the ledger, the models-check file and all three rehearsal folders (the gate
> refuses a modified tracked file, so this comes before the probe); `official-probe --run rehearsal-probe-2` (Ollama
> on; sent 4); `official-status --run rehearsal-probe-2`; his commit of that folder; `record-checks --rehearsal`,
> every check passed, its table into `rehearsal.md`. **Then step 4:** `lock-scoring --write`, §13's checklist, the
> runbook, C3, CI green, then the official runs. **Open, his:** rehearsal finding 3 (local replies record
> `git_clean: false`; proposed: stated in the methods, no code change). **Spent:** $1.75 of $30. **Calendar:** about
> two weeks ahead (Phase 3's batches were planned for 12/21-12/27).

## 2026-12-15 ~12:00 PM — C2 in, CI green; the rehearsal next (the START HERE block as it stood)

> **C2 `cbad00d` is pushed and CI is green (run `49592989401`):** Phase 3's paid-path code, built by Opus (his
> call), reviewed by a second Opus, every finding fixed; IMPLEMENTATION doc §16b-§16c. **Nothing official has been
> sent; no test patient has been sent.** **Next, in a new chat** (this one ran out of room): **step 3, the
> rehearsal** (IMPLEMENTATION doc §9): his terminal, `models-check --out
> docs/phases/evidence/phase-3/models-check-<today>.json` that morning, then `official-local --run rehearsal-base`
> (free), `official-probe --run rehearsal-probe` (free), `official-submit --run rehearsal-haiku --part 1` / collect /
> `--part 2` / collect (about 1-2 cents on line 1), `official-status` and the rehearsal write-up. **Then step 4:**
> `lock-scoring --write` (only after any rehearsal fix to `assemble.py`), §13's checklist (the projection, arm 5's
> rule, prices, Ollama), the runbook in `scratch/phase-3-runbook.md` with F4's recovery, C3, CI green. **Then the
> official runs.** **Spent:** $1.73 of $30.

## 2026-12-15 ~10:40 AM — Phase 3 code reviewed and fixed (the START HERE block as it stood)

> **Phase 3's paid-path code is built (Opus, his call), reviewed by a second, separate Opus, and every finding
> fixed** (his decisions ~10:09 AM: every fix, F2 (b), logged as the deviations log's entry 4). The review found no
> way to send an official Batch past the gate, the scoring lock, the order check or the money checks. The biggest
> fix (F1): each Batch now records its prices at submit, and the charge, the record checks and the scoring read
> those, so a later price-file re-read can never turn `make check` red. The review, its brief, its mutation script
> and the resolutions: `docs/phases/evidence/phase-3/`. Mutation rerun: 47 of 57 caught (26 before). `make check`
> green, **2,824 passed**. **Next: his C2, pushed, CI read; then the rehearsal** (his terminal; `models-check` that
> morning; about a cent on line 1), **`lock-scoring --write`, §13's checklist, C3, then the official runs.** No test
> patient has been sent; nothing official exists. **Spent:** $1.73 of $30.

## 2026-12-15 ~10:00 AM — Phase 3 code built, awaiting review (the START HERE block as it stood)

> **Phase 3's paid-path code is built, uncommitted, and not yet reviewed.** Built by Opus in-session (his call ~9:28
> AM, after objecting that he was not asked first; the IMPLEMENTATION doc §16a says so). **Next: a second, separate
> Opus reviews it** (how, his choice), then his C2. Everything built and every departure from the doc:
> `docs/phases/phase-3-official-runs-IMPLEMENTATION.md` §16b. `make check` green, **2,798 passed**. The assembly
> reproduces GPT-4's 842 of 959 figure for figure on constructed replies. Found on real data (free, nothing sent):
> a TREC note with a line break inside a sentence, fixed. **After C2:** the rehearsal (his terminal, about a cent on
> line 1), `lock-scoring --write`, §13's checklist, C3, then the official runs. **No test patient has been sent;
> nothing official exists.** **Spent:** $1.73 of $30. **Calendar:** about two weeks ahead of the calendar check.

## 2026-12-15 ~9:10 AM — Phase 3 approved, step 0 done (the START HERE block as it stood)

> **Phase 2.5 is closed:** his commit R `7c02632` is pushed and its CI is green (run `49314273176`); `eval-v1` stands
> on `948d16d`. **Phase 3's IMPLEMENTATION doc is approved** (`docs/phases/phase-3-official-runs-IMPLEMENTATION.md`,
> his ~9:02 AM, D1-D7 as recommended): Opus in two Batches of 105 (no top-up); the scoring assembly `assemble.py`
> written now and frozen by `benchmark/lock-scoring.json` before the first official Batch (the tag holds no code that
> reads a run folder); a rehearsal of the official path on 5 TREC calls first (about a cent); the probe as a raw
> completion; the ledger may differ from `HEAD` by appended rows only; no cut forced. **Step 0 done:** the scope doc's
> amendment block, `planning/05` §3.1 patched, **the deviations log created, `benchmark/deviations-eval-v1.md`**
> (`07` is frozen; never edit it). **Next: steps 1-2, the code (Opus, this session), then his C2.** **No test patient
> has been sent; nothing official exists.** His freezing-explained check answers: skipped by him (12/15).
> **Spent:** $1.73 of $30. **Calendar:** about two weeks ahead of the calendar check (Phase 3's batches were week 4).

## 2026-12-14 ~9:00 AM — `eval-v1` tagged; his commit R closes Phase 2.5 (the START HERE block as it stood)

> **`eval-v1` exists and is checkable from outside.** The lock commit **P `948d16d`** (CI green, run `49310503326`);
> the ruleset `eval tags` (`29484871`: no update, deletion or force push of `eval-*`, no bypass); the tag (object
> `d3d1e09d` -> `948d16dc`); **Software Heritage snapshot `swh:1:snp:a8e0f151...`** (visit 14:42:27Z, the tag ->
> `P`); the release (title `eval-v1`, empty body, his choice). The gate's dry runs from a worktree of the tag: four
> arms accepted, five one-byte changes refused. Every value in `docs/phases/evidence/phase-2.5/tag-record.md`. **His
> sign-off on `07` was a skim, recorded so.** **R is built, uncommitted:** the tag record, the DoD audit (IMPLEMENTATION
> doc §13a: all 8 met; item 4 cost $0.57 against the $0.25 planned, inside line 7), `docs/freezing-explained.md` (a
> four-question check, his answers pending), `ROADMAP.md`, version `0.2.5`. `make check` green. **Next: his commit R,
> pushed, CI on R read; then Phase 3** (`official-runs`; scope doc approved 2026-12-06; its IMPLEMENTATION doc is
> written and approved immediately before it is built). **The test set may now be sent, but only by the official
> path.** **Calendar:** Phase 2.5 was planned for 12/14-12/20 and closes on 12/14; Phase 3 was planned for 12/21-12/27.
> **Spent:** **$1.73 of $30** (line 1 $0.19, line 7 $0.57, line 0 $0.97); tag day called no model.

## 2026-12-14 ~8:30 AM — tag day: lock written, his commit P (the START HERE block as it stood)

> **Tag day (§11) is under way.** CI on C6 `512d6fe` green (run 49150909935). **Step 1 done ~8:14 AM:** `models-check`
> (all three IDs `active`, none deprecated or retiring); Ollama's auto-update off (his, 12/13), `make doctor` 0.40.22;
> **his sign-off on `07` after a skim, the full text not re-read** (six decisions confirmed; recorded so in the
> IMPLEMENTATION doc's §11). **Step 2 done ~8:15 AM:** the `lock` dry run checked by Claude (29 file hashes against
> `sha256sum`, both set hashes recomputed outside the project's code, identities against `eval-v1.toml`); then his
> `lock --write`: `benchmark/lock.json`, written from `512d6fe`, identical to the dry run; `lock-check` 29 match.
> `test_the_real_lock_does_not_exist_yet` rewritten as `test_the_real_lock_matches_the_real_files`; `lock.json`
> excluded from both pre-commit fixers (the end-of-file fixer crashed on the read-only file before commit).
> `make check` green, 2,738. **Next: his commit P, pushed, CI green with its run ID; then the ruleset (step 4), the
> tag (5), Software Heritage (6), the release (7), the dry runs against the tag (8), R (9).** **Spent:** unchanged,
> **$1.73 of $30** (tag day calls no model).

## 2026-12-13 ~1:00 PM — step 5 done, C6 in (the START HERE block as it stood)

> **Step 5 is done, uncommitted.** The outside review finished ($0.57 on line 7, three steps); its nine findings were
> checked by Opus and **decided by him (~12:52 PM): every recommendation, Option A for the local model's loop**; the
> fixes applied to `07` as dated patches, no frozen value changed (`docs/phases/evidence/phase-2.5/
> review-resolutions.md`; the IMPLEMENTATION doc's §14a). `review.py` continues a stopped reply and asks again past
> its cap. `make check` green, 2,738. **C6 is in: `512d6fe`, pushed 2026-12-13 ~1:05 PM** (CI queued then; read it
> first tomorrow). He stopped for the day. **Next, 12/14: step 6, tag day** (§11), three commits (P, the tag, R): first his
> read of the filled `07` (recorded with the time), Ollama's "Auto-download updates" off, `models-check`; then the
> lock. **Calendar:** Phase 2.5 was planned for 12/14-12/20; about three days ahead of 2027-01-17. **Spent (the ledger):** $0.19
> line 1 (Phase 1 $0.02, the pilot $0.17), $0.57 line 7, $0.97 line 0; **$1.73 of $30** in all.

## 2026-12-13 ~12:00 PM — the review in, nine findings (the START HERE block as it stood)

> **The outside review finished** (three steps; $0.543 billed, **$0.57 on line 7**; `docs/phases/evidence/phase-2.5/
> review/review.md`). Verdict "not safe to freeze yet", nine findings. **Every finding checked against the repo by
> Opus** in `docs/phases/evidence/phase-2.5/review-resolutions.md`: 3 confirmed, 5 partly right, 1 rejected as a fix.
> **The biggest, confirmed with new evidence:** the local base model loops (the proof call, re-sent and kept:
> `proof-call-0.40.22.raw.json`). `review.py` now continues a stopped reply and asks again past its cap (his design).
> All uncommitted; `make check` green, 2,738. **Next: his decisions in the resolutions table**, the accepted fixes to
> `07`, then C6. **His, before the tag:** Ollama's "Auto-download updates" off. **Calendar:** about three days ahead
> of 2027-01-17. **Spent:** $0.17 line 1, $0.57 line 7, $0.97 line 0.

## 2026-12-13 ~10:45 AM — the review came back empty, fixed (the START HERE block as it stood)

> **`e760a0d` (Ollama 0.40.22) is in, pushed, CI green.** **Step 5's first review came back EMPTY ($0.22 on line
> 7):** Gemini 4 Carbon spent all 6,500 tokens reasoning, because **Gemini 4 takes no reasoning budget** (OpenRouter's
> Gemini 4 guide, read live after the run; the plan's §2 said it did). The test call could not catch it (18 reasoning
> tokens). **Fixed in `review.py`, uncommitted, `make check` green (2,735):** a cap on a model that takes none is
> refused before any spend; a length stop is continued from its continuation token, each step under the cap;
> `review resume` continues the stopped reply. All in the IMPLEMENTATION doc's §14a, "Step 5, the first review
> attempt and the fix". **~11:36 AM: step 2 ran ($0.23; line 7 now $0.45): reasoning done, the review begun, stopped at its
> room; the worst case corrected from the real steps.** **Next: his decision on step 3** (`bash scratch/resume-review.sh`,
> `--cap 0.26`, worst case $0.2532), then the resolutions and his commit C6. **His, before the tag:** turn off
> "Auto-download updates" in the Ollama app. **Calendar:** about three days ahead of the v1.0 target, 2027-01-17.
> **Spent:** $0.17 on line 1 (the pilot), $0.45 on line 7 (this review so far), $0.97 on line 0 (`08`).

## 2026-12-13 ~9:50 AM — C5 in, Ollama 0.40.22 settled (the START HERE block as it stood)

> **C5 is in: `87533d5`** (step 4: the lock, the gate, the official dry run, `review.py`). **His call (~9:31 AM):
> stay on Ollama 0.40.22.** Done since, uncommitted: **the local proof re-run on 0.40.22, every result equal to
> Phase 2's** (`docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json`); the settings now take Ollama's
> version from the proof, not the export record; **`eval-v1.toml` rewritten, two lines changed** (the version and the
> proof's path); `07` patched (dated); `truncation.py` reads `/api/ps` with the same `:latest` rule. All in the
> IMPLEMENTATION doc's §14a, "Step 4, the Ollama version". **Next: his commit of this (unnumbered; step 5's commit stays C6), pushed, CI green.** **His, before
> the tag:** turn off "Auto-download updates" in the Ollama app's Settings. Then step 5 (the review, his terminal and
> OpenRouter key) and step 6 (tag day). **Calendar:** Phase 2.5 was planned for 12/14-12/20; about three days ahead
> of the v1.0 target, 2027-01-17. Nothing spent since the pilot ($0.17 on line 1).

## 2026-12-13 ~9:55 AM — step 4 built and reviewed (the START HERE block as it stood)

> **Step 4 is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green, 2,709.** The lock (`lock`,
> `lock --write`, `lock-check` in `make check`), the gate, `official --arm ... --dry-run`, the tag-checkout guard,
> `models-check`'s Phase 2.5 path, `review.py`, step 2's message fix. **Checked on the real repository:** every hash
> `lock` printed equals `sha256sum`, both set hashes recomputed outside the module; the official dry run refused with
> `NO_LOCK`. **Three fixes at review:** the official gate wants the lock committed in `HEAD`; the instrument set lists
> every file but bytecode (a `.so` would shadow a `.py`); `lock --write` refuses a modified `uv.lock`. All in the
> IMPLEMENTATION doc's §14a, "Step 4, as built". **Next: his C5.** **Open, his, before the lock: Ollama updated itself
> to 0.40.22** (12/05; it updated llama.cpp); the settings file pins 0.40.21, so the `base` arm is refused at the gate.
> Recommended: turn off "Auto-download updates" in the Ollama app's Settings, then reinstall 0.40.21. Then step 5
> (the review, his terminal and OpenRouter key) and step 6 (tag day). **Calendar:** Phase 2.5 was planned for
> 12/14-12/20; about three days ahead of the v1.0 target, 2027-01-17. Nothing spent since the pilot ($0.17 on line 1).

## 2026-12-13 ~9:00 AM — C4 in, step 4 handed to Sonnet (the START HERE block as it stood)

> **C4 is in: `50f30cd`, committed 2026-12-12 ~1:49 AM, pushed, CI green.** Step 3 is closed: effort `high`,
> `max_tokens` 6,000, 4 extra Haiku runs; `eval-v1.toml` written; `07` filled; `03` re-projected. **Step 4 (C5) is
> handed to Sonnet** through `scratch/p2.5-s4-lock-gate-review-prompt.md`: `run/lock.py` (`lock`, `lock --write`,
> `lock-check` in `make check`), the gate that verifies a lock, `official --arm ... --dry-run`, the tag-checkout guard,
> `models-check` writing Phase 2.5's path, `review.py`, and step 2's small fix (the pilot's open-Batch refusal names
> `pilot-collect`). What writing the prompt found, and OpenRouter's cost field read live, are in the
> IMPLEMENTATION doc's §14a, "Step 4, before the build". **Next:** Sonnet builds; Opus reviews; Sonnet's free `lock`
> dry run is checked against `sha256sum`; his C5. Then step 5 (the review, his terminal and OpenRouter key) and step
> 6 (tag day). **Calendar:** Phase 2.5 was planned for week 2 (12/14-12/20) and is about three days ahead; v1.0
> target 2027-01-17. Nothing spent since the pilot ($0.17 on line 1).

## 2026-12-11 ~12:45 PM — step 3 done, uncommitted (the START HERE block as it stood)

> **C3 is in: `7f566d0`, pushed, CI green. Step 3 is done, uncommitted; `make check` green, 2,569.** His confirmation
> (~12:22 PM): **effort `high`, `max_tokens` 6,000, 4 extra Haiku runs**, as the pilot's rules chose (hand-checked by
> Opus). Written once: `pilot-summary.json` and **`benchmark/settings/eval-v1.toml`** (new `run/eval_settings.py`,
> `pilot-summary --write-settings`, 19 tests); `pilot-summary.md`. **`planning/07` filled** (no `TBD` left; new §14.1)
> and **`planning/03` re-projected** (line 2 $4.11; total central about $16.20). All in the IMPLEMENTATION doc's §14a,
> step 3. **Next: his C4 (tomorrow, 12/12; he is away today), then step 4**: `run/lock.py`, `lock` / `lock-check`, the
> gate, the official dry run, the tag-checkout guard, `review.py` (Sonnet; Opus reviews). About three days ahead.

## 2026-12-11 ~10:20 AM — the pilot ran (the START HERE block as it stood)

> **Step 2 is done: all six pilot Batches submitted and collected in his terminal, 30 of 30 replies, none cut off,
> all parsed in full, $0.17 on line 1** (room left $1.06). Each run read back by Opus; the as-built record is the
> IMPLEMENTATION doc's §14a, step 2. **Sonnet 5.5 did not think at either level** (documented Sonnet 5.5 behavior on
> JSON answers, checked live); **his decision (~10:05 AM): the design unchanged**, reported as a result. **The rules,
> printed (not yet written):** effort `high`, `max_tokens` 6,000, 4 extra Haiku runs. **Next: his C3** (the six run
> folders, the ledger rows, §14a and this block); **then step 3**: `pilot-summary --write`, his confirmation of the
> three results, `eval-v1.toml`, `07` filled, `03` re-projected (C4). About three days ahead.

## 2026-12-11 ~9:10 AM — C2 in, the pilot starting (the START HERE block as it stood)

> **His C2 is in: `08142ac` ("phase 2.5: pilot code, three rules, pilot.toml (step 1)"), pushed 2026-12-10 ~8:30
> AM, CI green.** The rules are committed before the run that informs them. **Now: step 2, the pilot, in his
> terminal:** six Batches in the fixed order (`pilot-haiku-medium`, `pilot-haiku-high`, `pilot-sonnet-medium`,
> `pilot-sonnet-high`, `pilot-opus-medium`, `pilot-opus-high`), each `pilot-submit` then `pilot-collect`, the order
> enforced in code; Opus reads each back. Line 1's room before the first Batch is $1.23 (the IMPLEMENTATION doc's
> §5.3). No money spent yet in this phase. Prices last checked live 2026-12-10. About three days ahead (Phase 2.5 was
> planned for 12/14-12/20).

## 2026-12-10 ~8:40 AM — step 1 built, reviewed, pilot drawn (the START HERE block as it stood)

> **Phase 2.5 step 1 is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green, 2,544.** The two new
> prices, line 1 checked by the true worst case, the Batch times, `run/pilot.py` (the draw, the order check, the
> reading, **the three rules in code**) and the four pilot commands. **The review found no defect**, checked against
> Phase 1's real replies as well as the fakes (the thinking-token field is real; the cost matches by hand). **One
> change at review, his call (~8:30 AM): a level that is not assessable stops Rule 1** (it chooses nothing rather than
> falling through to `medium`; IMPLEMENTATION doc §6.1, amended). **`pick-pilot` run (free):**
> `benchmark/settings/pilot.toml`, 4 drawn calls (2, 4, 2, 5 criteria) and the fixed call
> `trec-202111__NCT00625846__exc` (29). All in the IMPLEMENTATION doc's §14a, step 1. **Next: his C2** (step 0's
> amendments, step 1's code, `pilot.toml`), **pushed and CI green before the first Batch** (the rules are committed
> before the run that informs them); **then step 2, the pilot, in his terminal**: six Batches, cheapest first,
> `pilot-submit` then `pilot-collect` for each; Opus reads each back. No money spent yet in this phase. About four days
> ahead.

## 2026-12-10 ~7:55 AM — step 1 to Sonnet (the START HERE block as it stood)

> **Phase 2.5's IMPLEMENTATION doc is APPROVED (his, ~7:35 AM): D1-D6 all as recommended** (the 29-criterion fixed
> call; the effort rule's projection scaled to the test set; six Batches, one per arm and level, order enforced in
> code; `max_tokens` from the largest thinking plus the largest 29-criterion visible reply; the extra Haiku runs by a
> rule; Gemini 4 Carbon as reviewer). **Step 0 done:** the amendments applied (a dated block on the scope doc;
> `planning/03` §5 and status line; `planning/07` §5, §9, §14 and status line; `ROADMAP.md`). **No C1 (his call,
> ~7:50 AM): step 0's changes stay uncommitted and fold into C2.** **Next: step 1's code by Sonnet** from
> `scratch/p2.5-s1-pilot-code-prompt.md` (gitignored): prices, `pick-pilot`, `pilot-submit` / `pilot-collect` with the
> order check, line 1 by worst case, the Batch times, `pilot-summary` with the three rules in code. Then Opus reviews,
> Opus runs `pick-pilot`, his C2, and the pilot (step 2) in his terminal. No money spent yet in this phase. About four
> days ahead.

## 2026-12-10 ~8:00 AM — Phase 2.5 IMPLEMENTATION doc drafted (the START HERE block as it stood)

> **Phase 2's closing commit is in: `6f0575a`, pushed, CI green** (item 7 read 12/10). **Phase 2.5's IMPLEMENTATION doc
> is drafted, not approved:** `docs/phases/phase-2.5-pilot-and-tag-IMPLEMENTATION.md`. **Next: his six decisions (its
> §15)**, then step 0 (the amendments in its §3 applied), then step 1's code (Sonnet). The headline findings: the
> literal "most criteria" fixed call has 141 criteria and would be cut off everywhere (D1: the 29-criterion call); the
> usage object reports thinking tokens, so scope finding 5 is closed; the pilot's worst case on real counts is about
> $1.21 against line 1's $1.23 room, safe because each batch is checked against the room left; the official
> `max_tokens` decides whether Phase 3 can send Opus in one Batch (about $17.48 worst case at 8,000). **Prices checked
> live 12/10, unchanged.** **His, 12/10:** the README status line updated by Claude at his say-so (Phases 1.5 and 2);
> the quantization check's answers and the export byte-count mismatch left open, his call ("I don't care about these
> things"). About four days ahead (Phase 2.5 was planned for week 2, 12/14-12/20).

## 2026-12-09 ~9:15 PM — Phase 2 closed (the START HERE block as it stood)

> **Phase 2 is closed, uncommitted: DoD 1-8 met (the IMPLEMENTATION doc's §13a), $0, version `0.2.0`.** Steps 6 and 7
> since `07ad3e4`: the token counts and the proof (§14a, step 6), `docs/quantization-explained.md` (his answers to its
> four-question check pending), `ROADMAP.md`. `make check` green, 2,419. **Next: his one commit, and item 7's CI read
> on it; then, tomorrow, Phase 2.5's IMPLEMENTATION doc** (`docs/phases/phase-2.5-pilot-and-tag.md` is its scope doc;
> the `start-a-phase` skill), approved before any code. **Carried into it:** the pilot's fixed call, still "the TREC
> call with the most criteria" (`trec-202134__NCT04141696__inc`, 6,455 tokens on Claude) or the bake-off's 29-criterion
> call (3,656); both are counted. **Carried, open, small:** the export record reads the library copy's text tensors at
> 2,710,300,672 bytes, more than the library's whole model layer as §2 read it from the registry (2,648,593,216); one
> reading is wrong, nothing measured on the export depends on it. **For Phase 2.5's item 4:** `planning/07` §5's three
> `TBD-BAKEOFF` rows are left marked on purpose (2.5 fills every one with the run it came from): the model, Qwen3.5-4B
> (D5, `bakeoff-*` runs); 16,384 and 8,192 (D6 revised, the proof in `evidence/phase-2/ollama-measure-export.json`).
> **His, not done:** the README's status line stops at Phase 1 (closed 2026-12-07); Phase 1.5 (12/08) and Phase 2
> (12/09) are missing. The README is his words, so it was left for him. About five days ahead of the calendar (Phase 2
> was planned for week 2, 12/14-12/20).

## 2026-12-09 ~8:50 PM — step 6 done (the START HERE block as it stood)

> **Step 6 is done, uncommitted (his call, ~8:41 PM: one commit at the end of Phase 2).** **He ran `count-tokens`**
> (~8:44 PM, 636 counts, free): the test set is **305,851 input tokens per Claude model**, identical on all three call
> by call, largest 2,832. **Line 2 re-projected** in `planning/03` (dated): Batch prices checked live, unchanged;
> input 15% over the old estimate; **central $9.17** (was $9.05), ceiling $26.55; cap $13 and the $29.97 total
> unchanged. `make check` green. Everything in the IMPLEMENTATION doc's §14a, step 6. **Next: step 7**
> (`docs/quantization-explained.md` with its short check, version `0.2.0`, `ROADMAP.md`, the DoD audit), **then his
> one Phase 2 commit.** About five days ahead.

## 2026-12-09 ~8:30 PM — step 6's code reviewed, proof passed (the START HERE block as it stood)

> **Step 6's code is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green, 2,419.** **The calibration
> constant is 0 on all 42 bake-off calls** (the code's count equals Ollama's `prompt_eval_count`, cached prefix or
> not). **The largest test prompt is 1,930 tokens**, so the proviso holds (10,122 ≤ 16,384) and **`num_ctx` stays
> 16,384**. **The proof passed on 0.40.21 and the export** (Opus, $0): over-long prompts refused with HTTP 400; the
> proof call `trec-202175__NCT04284436__exc` (1,930) not refused, `prompt_eval_count` 1,930, window check passed.
> **Found:** the proof call's reply ran to the 8,192 cap (214 s, about 38 tokens a second), the first reply seen to
> run out; it would count as "cut off" on a test call, and Phase 3's time budget should allow for it. **Corrected:**
> `tokenizers` brought four packages, not one (`huggingface-hub` and two of its own; never imported); `count-tokens`
> makes 636 counts, not 633. All in the IMPLEMENTATION doc's §14a, step 6. **Next: he runs `count-tokens` in his own
> terminal (free; the key typed in); then Opus re-projects line 2 (`planning/03`); then step 7.** About five days
> ahead.

## 2026-12-09 ~8:05 PM — D6 revised; step 6's code handed to Sonnet (the START HERE block as it stood)

> **C6b is committed (`07ad3e4`, the bake-off runs and D5).** **His call, ~7:50 PM: D6 revised to fixed sizes,
> `num_predict` 8,192 and `num_ctx` 16,384** (the formula's input swung 2-4× between two copies of the same model;
> the longest bake-off reply was 3,144 tokens; the export fits fully at 16,384), provided the largest test prompt plus
> 8,192 fits; patched in the IMPLEMENTATION doc's §10.1 and §15 and `planning/07` §5 (dated). **Step 6's code is
> handed to Sonnet** from `scratch/p2-s6-tokens-counts-prompt.md` (gitignored): the tokenizer pinned (`hf-qwen`,
> copied from step 4's checked download), `testset/tokens.py` (Qwen's chat form in code, calibrated against the
> bake-off's 42 saved `prompt_eval_count`s; a non-constant difference stops it), `count-local`, `measure-ollama
> --proof-call`, and `count-tokens` (his terminal; 636 free counts, the test set plus both candidate pilot calls).
> **Next: Sonnet builds; Opus reviews; Opus runs the proof on the export; he runs `count-tokens`; Opus re-projects
> line 2 (`planning/03`).** About five days ahead.

## 2026-12-09 ~7:50 PM — step 5 done, D5 decided (the START HERE block as it stood)

> **C6 is committed (`44d7b7a`, step 5's code).** **The bake-off ran** (Opus, about 50 minutes of local runs, $0):
> `qwen3.5:4b` 18 of 21 parsed in full, fits fully; `gemma4:e4b` 20 of 21, GPU fit not measurable (`/api/ps` reports
> 256 MB); `qwen3:8b` 18 of 21, 54% on the GPU; the export 19 of 21, **its check passes**; `qwen3.5:4b` at
> `presence_penalty` 1.5, 18 of 21. **His call, ~7:43 PM: D5, Qwen3.5-4B, as the rule gives.** The two Qwen copies
> agree on only 60 of 124 labels (quantization fragility; recorded, and a bf16 run of the export offered, not run).
> Everything is in the IMPLEMENTATION doc's §14a, step 5. **`make check` green, 2,323.** **Next: his commit C6b (the
> eight run folders, the record, a test fix), then step 6**, which starts by reconsidering D6's `num_predict` rule: its
> "largest tokens per criterion" is 581 on the chosen model (a 1-criterion unparsed call), which would give over 25,000
> tokens. About five days ahead.

## 2026-12-09 ~6:35 PM — step 5's code reviewed; bake-off redrawn (the START HERE block as it stood)

> **Step 5's code is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green (2,315 passed; 2,305 + 10
> skipped under `CI=true`: the 9 TREC-input tests as before, and the real-file rebuild of `bakeoff.toml`).** No model
> has been run. **His call, ~6:16 PM: the bake-off redrawn so no call has more than 29 criteria** (the first draw held
> a 36-criteria call; no model had seen it; §9's second dated patch). Same 4 patients and first 5 calls; 136
> criteria in all; fixed call `trec-202111__NCT00625846__exc` (29). **Opus's review changes:** the architecture rule
> that no run/ module names the test set's folder is back to no exceptions (29 is a literal in `run/cli.py`,
> checked against `testset-v1.toml` by a test); "1 criterion" in the file and printout. Everything else held: D3's
> four options reach body, pin and provenance; Phase 1's records load (`PhaseOneOllamaSettings`, both models
> forbid extra keys) and cannot resume; a failed `/api/ps` read never stops a run; `--compare` refuses mismatched
> runs. A call's `seconds` includes the `/api/ps` read (milliseconds). **Next: his commit C6, so the runs pin a
> clean commit; then Opus runs the bake-off with him** (5 runs of 21 calls, then 3 thinking-on calls per candidate),
> **then his choice (D5).** About five days ahead.

## 2026-12-09 ~6:20 PM — step 5's code handed to Sonnet (the START HERE block as it stood)

> **C5 is committed (`969de68`) and CI is green.** **Step 5's code is handed to Sonnet** from
> `scratch/p2-s5-bakeoff-code-prompt.md` (gitignored): D3's options in every Ollama request (`instrument/request_body.py`,
> so `make score` re-runs for the hash), the four options in the settings and provenance (Phase 1's records must still
> load), `pick-bakeoff` (writes `benchmark/settings/bakeoff.toml` once), `local --settings --calls bakeoff` with
> per-run overrides, a `/api/ps` reading per call, and `bakeoff-summary` (with `--compare`, §8.1 step 5's check).
> **His call, ~6:05 PM: the bake-off's 21st call is the TREC call with the most criteria at or below 29**
> (`trec-202111__NCT00625846__exc`), not TREC's largest (141 criteria, cut off for every model); a dated patch to §9.
> The prompt also leaves zero-criterion TREC calls out of the draw (1,278 of 30,874; they test nothing), Opus's
> choice, his to overrule. `gemma4:e4b` is being pulled. **Next: Sonnet builds; Opus reviews; then Opus runs the
> bake-off with him** (5 runs of 21 calls: the three library candidates, the export, and `qwen3.5:4b` at
> `presence_penalty` 1.5; then 3 calls with thinking on per candidate), **then his choice (D5)**. About five days
> ahead.
>
> **Carried, open: Phase 2.5's pilot fixed call** is "the TREC 2021 call with the most criteria" (Phase 2.5 decision
> 3; `planning/03` §5), and so is §11's count of it here. At 141 criteria it would be cut off on Claude at the pilot's
> caps, too. For Phase 2.5's IMPLEMENTATION doc to settle; the bake-off's patch is the likely precedent.

## 2026-12-09 ~5:50 PM — step 4 passed (the START HERE block as it stood)

> **C4 is committed (`e0be01f`) and CI is green.** **Step 4 passed in about 21 minutes of its three-hour timebox.**
> The publisher's Qwen3.5-4B (revision `851bf6e...`, every file checked) was converted by llama.cpp `b12931` at a
> 5.1 GiB peak (WSL's 7 GB was enough) and quantized to `Q4_K_M` (2,815,884,480 bytes, SHA-256 `added93f...8718`, the
> library copy's exact weight count). It is loaded as `nc-qwen3.5-4b-base` on Ollama 0.40.21, **fully on the GPU**.
> Its tensor layout differs from Ollama's own file, and Ollama loads it anyway. **His two calls:** the session split
> from step 5's 20-call check (~5:25 PM), and the export's part passed (~5:41 PM). The exported copy parsed in full
> on both smoke calls; the library copy failed the inclusion call, as it did in Phase 1. Record:
> `benchmark/export/record.md` and §14a, step 4. **Next: his commit C5** (the export files and the docs), **then step
> 5** (D3's options, `pick-bakeoff`, the bake-off runs, his choice; Sonnet for the code). About five days ahead.

## 2026-12-09 ~3:50 PM — step 3 done and reviewed (the START HERE block as it stood)

> **Step 3c is built (Sonnet) and reviewed (Opus); `make check` green (2,219 passed; 2,210 + 9 skipped under
> `CI=true`, the 9 the same TREC-input tests as before).** `benchmark/alignment/alignment-v1.jsonl` (959 lines: A 910,
> B 35, C 8, D 3, review 3; SHA-256 `9b31f1d1...905d`) and `benchmark/exclusions/exclusions-v2.toml` (56: v1 2, E 32,
> F 9, review 13; `d33799a5...0248`) are written once; `make align-check` rebuilds both from the answered sheet and is
> in `make check`. **The final N is 959.** On it, GPT-4 scores **842 of 959 = 0.878** (was 884 of 1,013), the floor
> is 624, and the smallest detectable difference is 5.7 points. Of the 54 newly excluded judgments, GPT-4 was right on
> 42: the label-blind review removed harder-than-average judgments, so the reference rises half a point. **Opus's
> review:** every count re-checked; both architecture rules shown failing on a temporary edit and restored;
> `instrument/results.py`'s docstring made count-free and `make score` re-run; `planning/07` patched (§1, §4, §6.3,
> §7.2, dated) for the 959; the as-built record is the IMPLEMENTATION doc's §14a, step 3c. **Next: his commit C4**
> (all of step 3: 3a, 3b, 3c and the docs). **Then step 4, the export session** (§8, Opus with him). About five
> days ahead.

## 2026-12-09 ~2:50 PM — 3b decided; 3c handed to Sonnet (the START HERE block as it stood)

> **Step 3b is done: his call, ~2:37 PM, the heading-span policy as recommended** (a judgment spanning a heading
> criterion and the criteria under it is excluded: 12 A rows plus F's 4). The answered sheet (SHA-256
> `854306ec...0a61`) gives **959 kept**; all 53 test patients keep at least 3. **Step 3c is handed to Sonnet** from
> `scratch/p2-s3c-map-v2-applier-prompt.md` (gitignored): the writer (`make align-map`, write-once; `make
> align-check`, into `make check`), `alignment-v1.jsonl` (959 lines: A 910, B 35, C 8, D 3, review 3),
> `exclusions-v2.toml` (56: v1 2 with 883's reason corrected to "missing", E 32, F 9, review 13),
> `instrument/alignment.py` (`load_map`, `check_map`, `predictions`), `score.py` on v2 and `make score`. **No C3:
> all of step 3 is his one commit, C4, after Opus's review.** Next: Sonnet builds; Opus reviews; his C4. About five
> days ahead.

## 2026-12-09 ~2:35 PM — 3b filled in the real sheet (the START HERE block as it stood)

> **His decision, ~2:26 PM: Opus fills all 221 answer lines; an outside model through OpenRouter was declined.**
> Patched the same day: the scope doc's amendment and DoD 3, `planning/05` §2's row and status line, and the
> IMPLEMENTATION doc's §7.1, §7.4, §13 and §14 (the as-built entry is §14a, step 3b). **Opus read every row,
> label-blind, and filled a copy of the blank sheet** (`/tmp/claude-1000/s/753676728172/scratchpad/sheet-filled.md`,
> outside the repo): 205 agree, 3 match, 13 exclude; `align-status` on it: kept **959**, collisions none, exit 0.
> **His call, ~2:33 PM: no C3; all of step 3 is one commit, C4.** The answers are now in the real sheet (SHA-256
> `854306ec...0a61`; `align-status` the same: kept 959, collisions none, exit 0); the blank one is its regeneration.
> **Next: his read of the 16 answers that differ from the proposals, and his call on the one policy**
> (a judgment spanning a heading and the criteria under it is excluded: 12 A rows plus F's 4; the alternative keeps
> the 12 on their headings, kept 971). Then step 3c (the map, v2), Sonnet. About five days ahead.

## 2026-12-09 ~2:25 PM — step 3a done (the START HERE block as it stood)

> **Step 3a is done: both passes built (Sonnet), checked by Opus, uncommitted; `make check` green (2,099 passed;
> 2,090 + 9 skipped under `CI=true`).** The sheet `docs/phases/evidence/phase-2/alignment-review.md` (136,500 bytes,
> SHA-256 `781150af...d2ea`) has **221 answer lines, all blank: his read 91, the sample 100, the rest of A 30**;
> `make align-status` reads it back, kept 969, collisions none, exit 0. Every count equals Opus's. **Opus's check of
> the second pass:** the 11 heading-plus-sub-items rows contain criteria that carry no judgment of their own, so no
> answer on them can collide with a row outside the sheet. The as-built record is the IMPLEMENTATION doc's §14a (and
> as-built notes in §7.1, §7.3, §7.6). **Next: his commit C3** (step 3a, the blank sheet, the doc updates), **then his
> read (3b)**, in his own time; steps 4-6 (the export, the bake-off, the counts) do not wait on it. About five days
> ahead.

## 2026-12-09 ~2:15 PM — step 3a built; Opus's check found §7.3's trigger (the START HERE block as it stood)

> **Step 3a is built (Sonnet), uncommitted, `make check` green (2,088 passed); every count equals Opus's.** The sheet
> (`docs/phases/evidence/phase-2/alignment-review.md`, SHA-256 `447eae3c...`) reads back, 191 answer lines, all blank.
> **Opus read every proposal and the sample.** E's 12, C's 8, D's 3 and 35 of B's 36 hold up by eye. **One sampled A row
> is wrong (307: a heading plus its five sub-items, matched to the heading alone), so §7.3's trigger fires: all of A
> is checked, code first.** Code flags 34 A rows (full text differs; 0 share a prefix with the other kind), 30 of them
> outside the sample; 11 are the same heading-plus-sub-items shape as 307, which F excludes when the prefix misses
> (305, 334, 384, 629). Also found: his `match` answers can re-create an overloaded criterion (B 99 plus F 100-102 all
> sit in criterion 0, as E's 217-220 do for another patient); `check_map` would refuse it at 3c, later than it
> should. **His two calls, ~1:57 PM: both yes** (the 30 rows go into the sheet now, regenerated before he answers;
> `align-status` exits 1 on a collision). **Handed to Sonnet** from `scratch/p2-s3a2-rest-of-a-collisions-prompt.md`;
> 221 answer lines after it. (511 also contains another criterion, but its text equals its criterion exactly, so it
> is not flagged.) **Next: Sonnet builds; Opus checks; his read (3b).** About five days ahead.

## 2026-12-09 ~1:40 PM — C2 green; step 3a handed to Sonnet (the START HERE block as it stood)

> **Step 2 is committed (`c3479b2`, C2) and CI is green** (run 48383460545; `testset-check` rebuilt the same SHA-256 on
> GitHub). **Step 3a, the alignment review sheet, is handed to Sonnet** from `scratch/p2-s3a-align-sheet-prompt.md`
> (gitignored): `testset/align.py` (the rules of §7.1 exactly, the sample of A, the sheet and its read-back),
> `make align-sheet`, `make align-status`. **Re-measured by Opus first, counts only, over all 1,015 rows with the
> extract's trials:** A 927, B 63, C 8, D 3, F 12, v1 2; E 12 criteria, 32 judgments (5 A, 27 B); **kept 969** (the
> final N if he agrees with every proposal); **his read 91 rows plus the sample of 100**, not "about 113" (27 of the 28
> rows on the extract's trials are A). The sample's pool is A less E's 5 (922), a choice his to overrule. **Next:
> Sonnet builds; Opus checks every proposal against the sheet; then his read (step 3b).** About five days ahead.

## 2026-12-09 ~1:00 PM — step 2 built and reviewed (the START HERE block as it stood)

> **Phase 2 step 2, the test-set builder, is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green
> (2,030 passed).** `benchmark/testset/testset-v1.jsonl` (1,008,624 bytes, 210 lines, SHA-256 `f0dd0e1e...bc31adc7`) and
> `testset-v1.toml` are written once; `make testset-check` rebuilds them byte for byte in 0.4 s and is in `make check`.
> **Every count equals the pre-measurement** (210 calls; 202 / 2 / 6 by source; 1,094 criteria shown; 29 the most; 2
> with none); the Punkt agreement is 52 of 52, `sigir-201426` the one patient from the label file alone. The size
> pre-estimate (~1,013,896) was Opus's mismeasure (the longest source label on every line), not the file's. The two result files carry two new instrument hash
> lines (`make score`), no figure changed. The as-built record is the IMPLEMENTATION doc's §14a. **Next: his commit
> C2, then its CI read, then step 3a** (the alignment review sheet). About five days ahead.

## 2026-12-09 ~12:55 PM — step 1 committed; step 2 handed to Sonnet (the START HERE block as it stood)

> **Step 1 is committed (`82c7863`, C1) and CI is green** (run 48375496956). **Step 2, the test-set builder, is handed
> to Sonnet** from `scratch/p2-s2-testset-builder-prompt.md` (gitignored): `sentences.from_label_file`,
> `request_builder.build_test` (one private `_build` behind both guards), `testset/build.py`, `testset-v1.jsonl` and
> `.toml`, `make testset` and `make testset-check` (in `make check`). **Measured by Opus first, counts only:** 210 calls
> (202 own SIGIR list, 2 another patient's, 6 the extract), 1,094 criteria shown, 29 the most, 2 with none; **the JSONL
> is about 990 KB, under the large-file hook's 1,024 KB with about 3% to spare** (a bigger v2 would need a dated
> exclusion). Two choices in the prompt, his to overrule: the Punkt agreement (52 of 52) is recorded by a local test and
> the as-built entry, not the TOML (CI fetches neither Punkt nor `queries.jsonl`); the TOML records a `builder_version`
> constant, not the package version. **Next: Sonnet builds; Opus reviews; his C2.** About five days ahead.

## 2026-12-09 ~12:30 PM — Phase 2 step 1 built and reviewed (the START HERE block as it stood)

> **Phase 2 step 1 is built (Sonnet) and reviewed (Opus), uncommitted; `make check` green.** `fetch.py` has the
> pinless `nih-ftp` source and `on_request` files; `testset/` holds the SIGIR loader, the `trial_info.json` reader, the
> extract (`benchmark/testset/trials-from-trial-info-v1.json`, the 3 absent trials, checked against the real file) and
> the two narrow readers; CI fetches the SIGIR file; five architecture rules. The as-built record is the IMPLEMENTATION
> doc's §14a. **Two corrections to the doc, applied:** `last_modified` is recorded, not checked against the server
> (§5.1); annotation 883's text is **null**, not empty (§2), so step 3 says "no text". **The review added** a refusal
> to the trial index (a top-level key it would have skipped) and `extract.py` to `STDLIB_ONLY`. **Next: his commit
> C1** (the approved doc, step 0's patches, step 1), then its CI read (the first run's cache is cold), **then step 2**
> (the test-set builder), from a new `scratch/` prompt. Against the calendar: about five days ahead.

## 2026-12-09 ~12:05 PM — Phase 2 approved; step 1 handed to Sonnet (the START HERE block as it stood)

> **Phase 2's IMPLEMENTATION doc is APPROVED, 2026-12-09 ~11:47 AM (his, D1-D7 all as recommended).** Step 0 done: the
> scope doc's amendment block and the `planning/07` §4 and §5 patches. **Step 1:** `trial_info.json` downloaded by Opus
> and in place (`benchmark/inputs/raw/nih-ftp/`, 1,172,415,692 bytes, SHA-256 `7e927cd9...dfe05eb`, trusted on first
> use; all 3 absent trials in it; the doc's §14a). **Its code is handed to Sonnet** from
> `scratch/p2-s1-inputs-readers-prompt.md` (gitignored): `fetch.py`'s pinless, on-request source; `testset/` with the
> SIGIR loader, the `trial_info.json` reader, the extract, the two narrow readers; CI's SIGIR fetch; the fixers'
> exclusion; five architecture rules. **Next: Sonnet builds step 1; Opus reviews; his commit C1** (it carries the
> approved doc, step 0's patches and step 1). Against the calendar: Phase 2 was planned for week 2 and started
> Wednesday of week 1, about five days early.

## 2026-12-09 ~11:30 AM — Phase 2 IMPLEMENTATION doc drafted (the START HERE block as it stood)

> **Phase 1.5's last read is done:** its closing commit `cb98869` is green in CI (run 48177798452, 2026-12-08), so DoD
> item 7 is met and the phase is closed with nothing pending of its own.
>
> **Phase 2's IMPLEMENTATION doc is DRAFTED, not approved** (`docs/phases/phase-2-test-set-and-local-model-IMPLEMENTATION.md`,
> written 2026-12-09). **Seven decisions for him in its §15 (D1-D7), each with a recommendation**, and §3's amendments
> to the scope doc. No Phase 2 code exists. What writing it found, measured that morning (counts and IDs only; no label
> column read): **the alignment review is about 113 rows, not 44** (by the definition that matters, a match to a
> numbered criterion; 63 of them sit inside one criterion), and 12 criteria would carry 32 judgments between them;
> **3 trials are missing, not 4**; **the pinned Punkt reproduces the label file's numbering on 52 of 52 notes**;
> **Ollama updated itself to 0.40.21** (Phase 1 measured 0.40.17); **the library model ships `presence_penalty 1.5`**,
> which our requests do not override; **Ollama's own import no longer makes `q4_K_M`**, so llama.cpp's converter is
> the one export route; and **the bits-per-weight loose end is closed**: the 3.4 GB includes a 676 MB vision projector,
> and the model alone is 4.90 bits a weight, as the explainer says. **Next: his read of the doc and D1-D7; then step 1.**
> Against the calendar: Phase 2 was planned for week 2 (12/14-12/20) and starts on Wednesday of week 1, about five
> days early.

## 2026-12-08 ~4:50 PM — Phase 1.5 closed (the START HERE block as it stood)

> **Phase 1.5 is closed** (on his closing commit, C6): **DoD 1-8 met** (`docs/phases/phase-1.5-score-and-publish-IMPLEMENTATION.md`
> §13a; **item 7's CI run on the closing commit is to be read**). **Spent: $0** (the ledger unchanged since
> `a3e8fcd`). Version **`0.1.5`**. **Live:** `https://nightingale-coxcomb.vercel.app`, under `noindex` (header and
> meta), built from `5980a24`; the live check passed (`evidence/phase-1.5/deploy.md`). The page re-scores GPT-4 from
> NIH's file: 886 of 1,015, 87.3% (83.4% to 90.7%, 95%).
>
> **New rules from today:** the `web/` lock file is written with **`npx npm@10.9.3 install`** from `web/`, never his
> global npm 11 (CI's `npm ci` refused an npm-11 lock; `web/src/lockfile.test.ts` guards it). A deploy is
> `make deploy-check`, then his `npx vercel@68.6.0 deploy --prebuilt --prod` from `web/`; the folder is linked
> (`web/.vercel/`, ignored by git and Prettier). **The page's five sentences were drafted by Opus at his request and
> approved by him** (his choice on that pass); Phase 6 may reword them.
>
> **Pending, his, none blocking Phase 2:** (1) the C6 commit and its CI read (item 7); (2) his answers to
> `docs/score-checking-explained.md`'s four-question check; (3) the carried items (1)-(4) of the block below,
> unchanged; (4) the Phase 2 loose end on the explainer's bits per weight, unchanged.
>
> **Next: Phase 2 `test-set-and-local-model`** (v0.2): its IMPLEMENTATION doc, written and approved before any of its
> code (`start-a-phase`). **Against the calendar:** week 1 (12/07-12/13) planned Phase 1 then 1.5; **both closed by
> Tuesday 12/08, day two**, so the build is about a week ahead of plan. The re-plan is Thursday 2026-12-17; v1.0 about
> Sunday 2027-01-17.

## 2026-12-08 ~3:15 PM — Phase 1.5 steps 1-7 (the START HERE block as it stood)

> **Phase 1 is closed, all nine DoD items verified:** item 7's CI run on the closing commit `a3e8fcd` read green
> (run 47939975410, 2026-12-08). Spent: $0.02 by the ledger.
>
> **`docs/local-inference-explained.md`'s four-question check, worked through with him 2026-12-08 ~2:15 AM:** he had
> the core of Q1 (prompt plus reply over the window), Q3 (a later Ollama could differ; it is not pinned) and Q4
> (temperature 0; repeatable is not right). Q2 (what quantization changes, the letters of `Q4_K_M`) was mostly
> taught, not answered; the seed in Q4 was filled in. Revisit Q2 when Phase 2's export quantizes the real model.
> **Loose end for Phase 2's bake-off:** 3.4 GB over 4,326,350,848 weights is about 6.3 bits a weight, against the
> explainer's 4.9 (a figure from Llama 3.1 8B, not this model); the explainer does not say why. Not chased: read
> the chosen model's GGUF metadata (its tensor types) in Phase 2 and correct the explainer if it misleads.
>
> **Closing-commit finding (b) fixed, 2026-12-08:** `runs-check`'s working-tree check now runs `git diff
> --no-renames --diff-filter=DMT --name-only HEAD`, so a staged new record passes `make check` before its commit.
> `--no-renames` is there too: without it an uncommitted `git mv` of a record showed only the new name, and the filter
> alone would have passed it. Two tests added (a staged new record passes; a staged rename fails), both shown failing
> on the old code first. Finding (a) was fixed at the closing commit.
>
> **Carried, his decisions, none blocking Phase 1.5:** unchanged from the block below, items (1)-(4).
>
> **Next: Phase 1.5 `score-and-publish`** (v0.1.5). **Its IMPLEMENTATION doc is APPROVED, 2026-12-08 ~2:35 AM
> (his, D1-D7 all as recommended; `docs/phases/phase-1.5-score-and-publish-IMPLEMENTATION.md`). Step 1 is built
> (pyarrow, `fetch --only`, CI's label-file fetch; its §14a), in his C1 with the `runs-check` fix above. Next: step 2,
> the label reader, exclusions, predictions and the scorer with the known-answer counts** (Sonnet from a `scratch/`
> prompt, Opus reviews). *Updated 2026-12-08 ~9:15 AM:* C1 is `c412431`, pushed; its CI run 48022305725 is green
> (its fetch step's log was not readable through `gh`, so only the pass is seen, not the step's output). Step 2's
> prompt is `scratch/p1.5-s2-labels-scorer-prompt.md`, handed to Sonnet. *Updated ~9:40 AM:* **step 2 built (Sonnet) and reviewed (Opus);
> `make check` 1,094 passed.** The known answers reproduce through the phase's own code: 886 of 1,015, 320 of 356, 566
> of 659, 884 of 1,013, the floor 656. One fix at review (`COLUMNS` is eight names, not nine: the doc's miscount;
> §14a). **Next: his commit C2, then step 3** (intervals; the tolerance check is run by Opus, him told first).
> *Updated ~9:50 AM:* C2 is `842e37d`. Step 3 is split: **3a** (`intervals.py`, Sonnet, from
> `scratch/p1.5-s3a-intervals-prompt.md`, which forbids any interval on real data); then Opus's review and **the
> tolerance check, run once, him told first**; then **3b** (`comparisons.py`, item 5 on the real file), a later prompt. *Updated ~10:10 AM:* **3a built (Sonnet, 64 tests)
> and reviewed (Opus, no fix); the tolerance check run once and PASSED: GPT-4 on 1,015, 95%, 0.834101 to 0.906578
> against the planning 0.834 to 0.907 (tolerance 0.003).** This code's figure is now the reference, pinned by
> `tests/test_interval_tolerance.py`; record `docs/phases/evidence/phase-1.5/known-answers.md`. Carry to step 4:
> `analysis.py` must build every figure's counts over all 53 patients (a missing one is silently (0, 0); §14a).
> *Updated ~10:20 AM:* **his call: no commit until all of step 3 is done** (3a and 3b as one, after Opus reviews 3b).
> 3b's prompt is `scratch/p1.5-s3b-comparisons-prompt.md` (`comparisons.py`, item 5 on the real file, the
> teacher-beats-base rule added by a dated note in §9). **Next: Sonnet builds 3b; Opus reviews; his step 3 commit.** *Updated ~10:55 AM:* **3b built (Sonnet, 69 tests) and reviewed (Opus); one fix: `PrimaryResult`, `TeacherRule` and `Primary` now refuse by construction a wording, level, outcome or sides the code would not choose (3 tests). `make check` 1,236 passed.** Item 5 on the real file: GPT-4 against itself exactly 0.0 at both levels; better by one judgment, 98.3% interval 0.0 to 0.003976, not distinguishable. Before-run smallest detectable difference 5.6 points (4.1 without power), checked. §14a has the review. **Next: his commit C3 (all of step 3), then step 4** (`analysis.py`, `costs.py`, `memorization.py`, `results.py`, `score.py`; `analysis.py` reuses `accuracy_counts`). *Updated ~11:50 AM:* C3 is `7b28362`. **His call: step 4 split into 4a** (`analysis.py`, `costs.py`, `memorization.py`; prompt `scratch/p1.5-s4a-analysis-costs-probe-prompt.md`) **and 4b** (`results.py`, `score.py`, the two JSON files, the make targets; its prompt after 4a's review). **Three choices in 4a's prompt, taken as recommended (his):** an unsplittable probe note is reported as not probed, never replaced or counted as a no-match; evidence sentences counted as sets; the floor built into `analysis.py`. Also in 4a: `intervals.py` and `comparisons.py` added to the architecture test's standard-library list (their docstrings claimed it; the 3a and 3b reviews missed that it was not enforced). **Next: Sonnet builds 4a; Opus reviews.** *Updated ~1:00 PM:* **4a built (Sonnet, 127 tests) and reviewed (Opus); GPT-4's known answers reproduce through `analyse` on both N (886 of 1,015, 884 of 1,013, 28 of 33, 28 of 42, 519 of 519 on 405 rows); `analyse` about 0.27 s an arm.** **Two probe-rule changes at review, his yes:** a held-back half of fewer than 10 words is unprobeable (it could never match, and would count as a no-match); words are NFC-normalized before matching (IMPLEMENTATION §10's dated note; 5 tests, each shown failing first). `make check` 1,368 passed. **His call: 4a and 4b land as one commit, C4.** 4b's prompt is `scratch/p1.5-s4b-results-score-prompt.md` (`results.py`, `score.py`, the two committed JSON files, `make score` and `make score-check`). **Next: Sonnet builds 4b; Opus reviews; his commit C4.** *Updated ~1:50 PM:* **4b built (Sonnet, 121 tests) and reviewed (Opus); two fixes, his yes:** the writer now refuses comparisons whose counts are not the handed-in results' accuracy counts, and re-draws over other patients than the scored ones (IMPLEMENTATION §11's dated note); a new architecture rule holds `instrument/` to importing only `instrument/` and `fetch`, and sees `from nightingale_coxcomb import run`, which the old rule missed. `make score` re-run (only the `results.py` hash line changed in each file). `make check` **1,493 passed**, `score-check` about 1 s. GPT-4 read back from `benchmark/results/reference-gpt4.json`: 886 of 1,015 (all three published figures match), 884 of 1,013, floor 656. **Next: his commit C4 (4a and 4b), then step 5** (`web/`). *Updated ~1:50 PM:* **C4 is `7759f91`, pushed; CI run 48145715037 green**, both files matched in CI, `score-check` 0.57 s there. **Next: step 5** (`web/`, Sonnet from a `scratch/` prompt). *Updated ~2:05 PM:* step 5's prompt is `scratch/p1.5-s5-web-prompt.md`. Step 5 lands with step 6 (his words) as C5; until then two checks fail by design (the his-words test and `check-dist`'s placeholder rule), so the prompt has Sonnet prove the rest green once with a temporary fake fill, restored. **Next: Sonnet builds 5; Opus reviews; then his words (step 6).** *Updated ~3:15 PM:* **step 5 built (Sonnet) and reviewed (Opus); three changes, his yes:** the word check catches "may join" and the other modals, "incurable", and "more accurate than / better than a doctor" (all passed before); it checks the first mention of "trial" page by page; a `{level}` slot fills the interval's 95% from `page.json`. `make check` 1,741 pytest, Vitest 141 of 142 (the one failure is `his words are written`, by design). **Next: step 6.** He asked Opus to draft the five sentences for his approval (his choice, 12/08); *Updated ~3:05 PM:* **he approved the drafts and the labels as drafted; they are in `copy.json`; `make check` exits 0** (1,741 pytest, Vitest 142 of 142, `check-dist: ok`, 70.5 KB). *Updated ~3:45 PM:* **his browser review done** (desktop and phone widths, 200% zoom good; only DevTools' own blocked request in the console; §14a). **Next: his commit C5 (steps 5 and 6), then step 7, the deploy.** *Updated ~4:05 PM:* **C5 is `5a74af1`, pushed; its CI run 48169363711 FAILED at `npm ci`:** his npm is 11.6.2, CI's is 10.9.3 (Node 22.20.0's), and npm 11's lock left out two optional packages npm 10 requires. Fixed: the lock rewritten by `npx npm@10.9.3 install` (two entries added, no version changed), and `web/src/lockfile.test.ts` catches it locally (§14a). **The lock is written with `npx npm@10.9.3 install` from `web/` from now on.** **Next: his fix commit, CI green, then step 7.** *Updated ~4:25 PM:* the fix is `b960498`, **CI green** (run 48171651827). **Step 7 part 1 built: `make deploy-check`** (`deploy.py`, 17 tests) and `installCommand: npm ci` in `vercel.json` (§14a). **Next: his commit of it; then, from `web/`, `vercel link` and `vercel pull`; `make deploy-check`; his deploy command; the live check; then step 8.** Carry to step 5: Prettier in `web/` must ignore `src/data/page.json`. Writing the
> doc reproduced every planning figure from the label columns by an independent scratch script (§2; 28 of 42
> ruling-out precision confirmed) and ran no bootstrap, so the interval's tolerance (D2) was set blind. Calendar: week 1 (12/07-12/13) planned Phase 1 then 1.5; Phase 1 closed on day one, so the
> build is **ahead of plan**. Re-plan Thursday 2026-12-17; v1.0 about Sunday 2027-01-17.

## 2026-12-07 ~4:56 PM — Phase 1 closed (the START HERE block as it stood)

> **Phase 1 is closed** (on his closing commit, which holds steps 9-12): **all nine DoD items met**
> (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §12a; item 7's CI run to be read on that commit). One TREC
> 2021 pair through Haiku 5.5 standard, Haiku 5.5 Batch and the local model, saved raw, parsed; resume shown for
> real; the spend checks, the gate and the truncation check shown by test and live. **Spent: $0.02 by the ledger
> ($0.0020 exact).** Version **`0.1.0`**. New: `docs/local-inference-explained.md` (**his answers to its four-question
> check are pending**), `evidence/phase-1/parse-summary.md`.
>
> **Carried, his decisions, none blocking Phase 1.5:** (1) **calls with no criteria** (4.1% of TREC 2021): skip, or
> count apart, before the lock (Phase 2.5); (2) **Claude varies run to run** (1 of 14 labels between standard and
> Batch): for the pilot and Phase 2.5 to weigh; (3) **an uncollected Batch in another run is in no spend room**
> (Phase 2.5, before Phase 3's batches); (4) the 6b carry: a `ModelMismatch` strands a paid Batch's replies (Phase
> 2.5). The 4B stand-in's malformed JSON is a fact for Phase 2's bake-off.
>
> **Found at the closing commit, 2026-12-07 ~5:00 PM, not fixed (closing time; first job tomorrow):** (a) the
> end-of-file fixer crashed on `models-check.json`, which `models-check` writes read-only; fixed the same minute by
> adding it to the two fixers' exclusion beside the run records (`.pre-commit-config.yaml`,
> `tests/test_precommit_config.py`). (b) **`runs-check` fails `make check` while new records are staged but not yet
> committed:** its working-tree check, `git diff --name-only HEAD`, lists staged additions as "differ from HEAD". It
> does not block a commit (the hooks do not run it) and passes once committed; the likely fix is `--diff-filter=DMT`
> there too, as the history check has, with a test for a staged new record.
>
> **Next: Phase 1.5 `score-and-publish`** (v0.1.5): its scope doc is approved (2026-12-06); **its IMPLEMENTATION doc
> is written and approved before any of its code** (`start-a-phase`). Against the calendar: Phase 1 closed Monday
> 2026-12-07, the first day of week 1, which planned Phase 1 then 1.5 for the week: **ahead of plan.** The re-plan
> is Thursday 2026-12-17; v1.0 about Sunday 2027-01-17.

## 2026-12-07 ~4:45 PM — steps 9-10 done (the START HERE block as it stood)

> **Step 8 is committed, `495756a`, CI green (run `47920421152`).** **Steps 9 and 10 are done (his, in his own
> terminal):** `models-check` (all three IDs `active`); `standard` on the skeleton's pair ($0.0013613, charged $0.01);
> the Batch, submitted and collected at the second try ($0.0006314, charged $0.01). Every check printed and waited;
> every reply parsed; the charges reconcile with the billed tokens. Line 1 $0.02 of $1.25; total $0.99 of $30.
> Evidence: `docs/phases/evidence/phase-1/first-paid-call.md`.
>
> **Found:** the organization's monthly limit **resets on the 1st** (the Console: "resets Jan 1"), half of item 5a's
> open question; **the same request gave one different label by Batch than by standard** (13 of 14 agree): Claude
> varies run to run, the local model did not. For the pilot and Phase 2.5 to weigh. Still open from step 8: **calls
> with no criteria (4.1% of TREC 2021), skip or count apart, his decision before the lock.**
>
> **Next: his commit of steps 9-10; then step 11** (the parse summary to evidence, the ledger checked) **and step 12**
> (the plain-English explanation of local inference with its check, `ROADMAP.md`, version `0.1.0`, the DoD audit).
> Against the calendar: Monday of week 1, steps 1-10 of 12 done, ahead of plan.

## 2026-12-07 ~3:10 PM — step 8 done (the START HERE block as it stood)

> **Step 7 is committed, `d1f3b6a`, CI green (run `47912375217`).** **Step 8 is done (Opus, free):** `pick-pair`
> drew `trec-20212` / `NCT02917525`; the local skeleton run sent its 2 calls; **the resume test passed for real**
> (`resume-test-2`: Ctrl-C after the second reply, exit 130; started again, 2 skipped and 4 sent, every earlier file
> byte-identical). The first attempt, `resume-test`, never got the signal (Claude's script started it with SIGINT
> ignored) and is kept as an uninterrupted run. Log: `docs/phases/evidence/phase-1/local-skeleton-and-resume.md`.
>
> **Two findings for him, not acted on.** (1) The 4B stand-in wrote malformed JSON for the skeleton's inclusion call;
> the parser correctly calls it unparseable (a Phase 2 bake-off fact). (2) **A call with no criteria is sent:**
> 1,278 of the 30,874 TREC 2021 calls (4.1%, mostly exclusion), each nothing to score and, on a Claude arm, a paid
> call that counts as unparseable. **Decide before the lock (Phase 2.5): skip them, or count them apart.**
>
> **Next: his commit of step 8 (C5 opens; the run folders become tracked and `runs-check` guards them); then step 9,
> the first paid call, his, in his own terminal:** `models-check`, then `standard`. Against the calendar: Monday of
> week 1, steps 1-8 of 12 done, ahead of plan; $0 spent since Phase 0.

## 2026-12-07 ~2:30 PM — step 7 built and reviewed (the START HERE block as it stood)

> **Step 7 is built (Sonnet) and reviewed (Opus): sound, with one real bug, now fixed.** `make check` 872 passed
> (was 572 before step 7). Prices, the spend checks with item 5a, the gate, the CLI and the ledger changes, as the
> IMPLEMENTATION doc's §9 "as built" block and §11a record. **Haiku 5.5's prices checked live by Opus:** $0.10 / $0.50
> standard, $0.05 / $0.25 Batch, per million, prompts up to 100,000 tokens. **The bug:** a ledger row dated after
> today let a paid command send, then fail to record its charge, and say "Nothing was sent"; a rerun would not
> charge it. **Fixed:** such a row is refused before the key prompt, and a charge that cannot be written after
> sending is `ChargeNotRecorded`, which gives the amount and the row to paste. With it, a run that cannot be resumed
> is now refused before the key prompt, not after the `yes`. **Next: his commit of step 7 (C4); then step 8**
> (`pick-pair`, which will draw `trec-20212` / `NCT02917525`; the first real local run; the resume test for real).
>
> **Carried, for Phase 2.5:** an uncollected Batch in another run is in no spend room (`open_batches` looks in one
> run folder; a Batch's charge reaches the ledger at collect). Cents in Phase 1; Phase 3's checks must count every
> uncollected Batch's worst case, or refuse a submit while any run has one open. The 6b carry (a `ModelMismatch`
> strands a paid Batch's replies) still stands. Against the calendar: Monday of week 1, steps 1-7 of 12 built, on
> plan; $0 spent since Phase 0.

## 2026-12-07 ~12:45 PM — step 7 handed to Sonnet (the START HERE block as it stood)

> **Step 6b is committed, `624421b`** (his, after Opus's review below). **Step 7's question is DECIDED (his, ~12:40
> PM, as recommended): the third spend check.** The worst case is also checked against the workspace's $19 less this
> project's charges over the last 31 days (the ledger alone; 31 days because when the Console's month starts is
> unverified), and the organization's $20 less his Console reading of the month's spend, a new ledger row kind
> `month_spend`, asked for together with the balance reading under the balance's freshness rule, widened. Written as
> IMPLEMENTATION §9 item 5a and a dated patch to `planning/03` §4.1. **Sonnet builds step 7 (prices, spend checks,
> the gate, the CLI, the ledger changes) from `scratch/p1-s7-spend-gate-cli-prompt.md` (gitignored); then Opus
> reviews and he commits (C4).** It reads Haiku 5.5's prices live, for Opus to check. Step 8 next (`pick-pair`, the
> first real local run, the resume test for real). Against the calendar: Monday of week 1, steps 1-6 of 12 done,
> 7 under way, on plan; $0 spent since Phase 0.

## 2026-12-07 ~12:20 PM — step 6b built and reviewed (the START HERE block as it stood)

> **Step 6b, the resume fixes, is built (Sonnet) and reviewed (Opus): sound, as approved.** `make check` 572 passed
> (was 498). (a) `records.check_reply` runs at read time (`view_of`) and after every save; `ModelMismatch`,
> `WindowFilled`, `WindowUnknown` share the base `NotAnAnswer`, no longer `RunStopped`. (b) The sending commands
> re-check every saved reply before any identity read or send. (c) `run.json` pins a run to one backend, settings
> section, prompt and inputs (`RunSetupChanged`). (d) `AttemptRecord.batch_id` makes an interrupted `batch-collect`
> safe to run again. Opus ran nine mutations beyond Sonnet's four (each sending command's re-check, the window
> boundary, `num_ctx` from provenance, the already-replied branch, the collect pin, the backend comparison, a
> re-collected mismatch, the one-prompt guard): all caught. Opus moved two formatter-mangled comments in
> `batch_collect` above their lines and cleared stale "review pending" markers in the IMPLEMENTATION doc.
> **Next: his commit of 6b; then step 7**, which opens with one question for him: the third spend check (§11a, last
> item of steps 1-2).
>
> **Carried, two items.** (1) **Step 7's CLI must catch `NotAnAnswer` and `RunSetupChanged` apart from
> `RunStopped`**: the first two mean "start a new run ID", the last "run it again to resume"; one message for all three
> would tell him to resume a run that refuses to be. (2) **For Phase 2.5:** a run holding a non-answer cannot be
> resumed, so a `ModelMismatch` on a paid Batch run strands the replies already paid for (a new run ID sends them
> again). Phase 2.5's official-run rules decide what happens then (§11a, step 6b, "noticed" (i)). Against the
> calendar: Monday of week 1, steps 1-6 of 12 done, on plan; $0 spent since Phase 0.

## 2026-12-07 ~11:25 AM — steps 3-6 committed, 6b handed to Sonnet (the START HERE block as it stood)

> **Steps 3-6 are committed, `4a20759`** (his, after Opus's review; `make check` 498 passed). The truncation rule
> is built as decided (below). **Opus's review found three resume holes, each reproduced against the fakes:** (1) a
> window-filled reply is skipped, not stopped on, by a resumed run and then scored "cut off" (Sonnet's finding,
> §11a); (2) changed settings mix silently inside one run (Ollama `num_ctx` and `seed`, by test; Anthropic effort
> and `max_tokens`, by reading); (3) an interrupted `batch-collect` wedges on `AlreadyWritten` and would count one
> expiry twice. **Fixes approved (his, ~11:23 AM, as recommended):** (a) the window check moves to read time beside
> the model check (`view_of`); (b) a resumed run re-checks its saved replies before sending; (c) `run.json` pins a
> run to one backend, settings section, prompt and inputs; (d) attempt records carry `batch_id`, so a re-collect is
> safe. **Sonnet builds them as step 6b from `scratch/p1-s6b-resume-fixes-prompt.md` (gitignored); then Opus reviews
> and he commits, before step 8's first real local run.** Then step 7 opens with one question for him: the third
> spend check (§11a, last item of steps 1-2). Against the calendar: Monday of week 1, steps 1-6 of 12 done, on plan;
> $0 spent since Phase 0.

## 2026-12-07 ~10:25 AM — steps 4-6 built, truncation rule decided (the START HERE block as it stood)

> **Steps 4 and 5 are built and step 6 is measured** (Sonnet; `make check` 474 passed; $0). The measurement
> (`docs/phases/evidence/phase-1/ollama-truncation.md`) found §7's premise wrong: **Ollama 0.40.17 refuses an
> over-long prompt with HTTP 400 rather than cutting it**, and a reply that runs out of window ends `done_reason:
> "length"`. **Decided (his, 2026-12-07 ~10:19 AM, as Opus recommended):** the check is (1) that refusal, asked for
> with `"truncate": false` at the top level of the Ollama body; (2) a window check after every reply,
> `prompt_eval_count + eval_count >= num_ctx` stops the run as an instrument fault (a missing count too); (3)
> `num_ctx` below 2,048 refused in the settings (Ollama raises it silently). Rule 1, the tokenizer reference count,
> waits for Phase 2 (its scope doc amended, finding 5). **Two fixes with it:** 408 and 409 retried as transport
> failures, as the installed SDK's own `_should_retry` does (our client sets `max_retries=0`); `run/runs_check.py`
> joins the standard-library-only guard. Sonnet builds them from `scratch/p1-s6-truncation-rule-prompt.md`, which
> also asks it to check that a resumed run cannot score a window-filled reply. **Then Opus reviews steps 3-6 as one
> and he commits.** Against the calendar: Monday of week 1, steps 1-6 of 12 nearly closed, on plan.

## 2026-12-07 ~10:15 AM — step 3 reviewed, steps 4-6 handed to Sonnet (the START HERE block as it stood)

> **Start the next session here.** Phase 1's IMPLEMENTATION doc (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md`)
> was **approved 2026-12-07 (his), D1-D3 all as recommended**. **Steps 1-2 are committed and pushed as C1, `0f09dc8`,
> CI green (run `47851211511`: 224 passed, 6 skipped by name, the tests that read the pinned inputs).** §11a records
> what was built differently and why.
>
> **Step 3, the parser, was built by Sonnet and reviewed by Opus (2026-12-07).** The review found it sound and asked
> for four small changes, folded into the steps 4-6 prompt: catch `ValueError` and `RecursionError` while scanning
> (both crash `parse` today, checked); a diagnostic `candidates` count on `ParsedCall`, changing no score; one more
> unknown stop reason in a test; the doc markers. Opus patched `planning/07` §6.1 with his subset rule (dated; it had
> been patched into the IMPLEMENTATION doc §8 only). **He chose to hold step 3's commit and land steps 3-6 as one
> commit (C2 and C3 merged).**
>
> **Steps 4, 5 and 6 are being built by Sonnet** from `scratch/p1-s4-6-records-backends-prompt.md` (gitignored). It
> assumes four of Opus's recommendations, shown to him before he pasted it: the request body and its hash in
> `instrument/request_body.py`, so the lock covers what is sent; `num_predict` in the skeleton's Ollama settings
> (no doc capped the local reply; Ollama's default is unlimited); the parser's `candidates` count; the stand-in's
> tokenizer not pinned in Phase 1 (Phase 2 pins the real model's). **Step 6 stops after measuring:** the truncation
> rule is picked by him and Opus from `docs/phases/evidence/phase-1/ollama-truncation.md`, then built, then Opus
> reviews steps 3-6 and he commits. If `git status` shows `run/backends.py`, the build has happened: read §11a.
> **Decided (his, 2026-12-07 ~9:45 AM):** `planning/07` §5 gains a TBD-BAKEOFF row for the local arms' reply cap
> (`num_predict`); patched by Opus, dated. Step 7 opens with one question for him: the third spend check (§11a, last item of steps 1-2).
>
> **Against the calendar** (`planning/05` §5.1 as patched by `docs/phases/calendar-check.md`; target v1.0 Sunday
> 2027-01-17): week 1 (12/07-12/13) holds Phase 1 then Phase 1.5. On 12/07 mid-morning, steps 1-3 of Phase 1's 12
> are done, 4-6 under way: on plan. $0 spent since Phase 0 ($0.97 total).
>
> **Carried from Phase 0, now closed:** Phase 0's final commit `ca390e0` is green in CI, run `47572454697` (checked
> live 2026-12-07); every commit since, through `0f09dc8`, is green too.

## 2026-12-06 ~1:45 PM — scope docs and calendar done (the START HERE block as it stood)

> **Start the next session here.** Read, in order: this block; **`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md`**
> (DRAFT, written 2026-12-06 ~1:40 PM; **three decisions for him in §14**: D1 the SDK `anthropic` 2.17.0 on API version
> `2026-10-21`, D2 the skeleton's effort `medium` and `max_tokens` 8,000, D3 every request body saved; each with a
> recommendation); the scope doc it implements, `phase-1-walking-skeleton.md`, with its amendment block items 1-10.
> **On his approval, build from §11 step 1.** Steps 9 and 10 (the first paid calls) are his, in his own terminal,
> never through Claude Code. Nothing in the doc is built yet; no Phase 1 code exists.
>
> **Report where the build stands against the calendar every session** (his, 2026-12-06: "if we end up outpacing the
> calendar that's great and if we don't that's okay just keep me apprised"). The calendar is `planning/05` §5.1 as
> patched by **the calendar check** (`docs/phases/calendar-check.md`, approved 2026-12-06): **target v1.0 Sunday
> 2027-01-17**, the full scope planned, **Phase 1 then Phase 1.5 in week 1 (12/07-12/13)**, Phase 5 Part A from
> week 1 once Punkt is pinned, re-plan Thursday 12/17, **arm 5's rule Monday 2027-01-04**. **Dates in the scope docs
> written before the check (12/28, "week 4", 2027-01-03) read through `planning/05` §5.1 as patched;** only the
> Phase 4 doc carries an amendment line for it. As of this handoff: Phase 0 and every scope doc are done in week 0,
> four or five days ahead of the plan's own calendar; $0 spent since Phase 0 ($0.97 total, the `08` review).
>
> **Uncommitted at handoff** (his choice to delay the commit): the Phase 7 scope doc and its patches (`05`, `06` §10,
> `04` §3.5, the Phase 2.5 amendment); the calendar check and its patches (`05` §5.1 and §8, `00` §8, `04` §6.1, `09`
> §6.3, `ROADMAP.md`, the Phase 4 amendment); the Phase 1 IMPLEMENTATION doc; this block. `make check` was green on
> them. One commit covers them all, or two (Phase 7; the calendar and Phase 1's doc), his call.

> **Nine scope docs exist, every phase's (two splits added 1.5 and 2.5)** (both his, 2026-12-06; `planning/05`'s status line and `ROADMAP.md` §3):
> - `docs/phases/phase-1-walking-skeleton.md`: **approved** (the run path; committed `4973da1`);
> - `docs/phases/phase-1.5-score-and-publish.md`: **approved** (the scorer, the 0.873 check, the first page;
>   committed `4973da1`);
> - `docs/phases/phase-2-test-set-and-local-model.md`: **approved** (all seven decisions as recommended);
> - `docs/phases/phase-2.5-pilot-and-tag.md`: **approved**. **No `low` effort** (his: "I've heard bad things about
>   low"): the pilot runs `medium` and `high`, and the official level is `high` if it passes both tests written before
>   the pilot, else `medium`; the lock freezes the instrument including the label reader, official runs are accepted
>   from any commit whose frozen files match it, and official scoring runs from a checkout of the tag; `max_tokens` is
>   sized for the test set's largest call.
> - `docs/phases/phase-3-official-runs.md`: **approved** (all five as recommended): **the whole analysis moves into
>   Phase 1.5**, before the lock; the rest of v1's spend is projected and any cut decided before the first official
>   batch; a third spend check against the $19 workspace and $20 organization monthly limits; a request with no reply
>   after 3 retries counts as "no reply"; no results page until Phase 6.
> - `docs/phases/phase-4-fine-tuned-arm.md`: **approved** (all five as recommended): one phase, two IMPLEMENTATION
>   docs either side of 12/28; **the 12/28 rule reads no score**; the teacher's test score first, so a teacher that does
>   not beat the base arm saves the training spend; **`07` §10.1's held-out bug fixed** (the held-out patients' teacher
>   answers are the validation set); arm 5's settings in a hashed addendum the lock accepts; RunPod: terminate, never
>   stop; the adapter as a release asset.
> - `docs/phases/phase-5-demo.md`: **approved** (all five as recommended): **Claude drafts the stories from sourced
>   fact sheets, he edits every line, and the site says how they were made** (his request); one phase, two
>   IMPLEMENTATION docs; **ClinicalTrials.gov's terms read first**, before any trial text is committed; the word check
>   over every story and explanation; **an explanation no person has read is never shown**.
> - `docs/phases/phase-6-site.md`: **approved** (all seven as recommended): one phase, two IMPLEMENTATION docs (Part A
>   the family pages, needing Phase 5's records; Part B the results and methods pages, needing Phase 3 and Phase 4 or
>   its cut); **a trial's cards in the trial's own order, and no label tally or sort on any family page** (a tally would
>   rank trials for a child); built and previewed locally, **deployed once, complete, at the close**, still `noindex`;
>   **"re-run every arm" shown by three checks** (re-scoring in CI from the committed replies, request reconstruction
>   byte for byte by a fresh session, a completeness test that every rule is on its page); the results sentences
>   Claude-drafted from `06` §5's templates and approved by him word for word, the card's fixed strings his; a
>   link-preview image carrying the notice, a cold read, his illustration idea in the previews and first to cut;
>   NCI's reuse policy re-read before the first quoted definition is committed. Committed `44098b2`.
> - `docs/phases/phase-7-writeup-and-launch.md`: **approved** (all six as recommended), **written to be re-scoped**
>   when the phase starts (results, cuts, the reviewer model and its price, model retirement dates, launch timing).
>   README, post, repo card and standing reply his words; the write-up, release notes and audit Claude-drafted and
>   reviewed by him; **order: README, write-up, audit, then the outside review, fixes, the launch checks, `noindex`
>   off, the v1.0 tag, the post last**; the review reads the own-voice pages in full and a seeded sample of trial pages,
>   inside what is left of line 7 (at least $1.00, his OpenRouter balance); README numbers tested and claims cited to
>   the audit; **GitHub issues behind a form that asks for no child's details**; dated after-launch reminders (the
>   snapshot at six months: a paid rebuild or a free "archived" notice, the notice by default; model retirement; the
>   project key revoked; balances recorded). **Not yet committed.**
>
> Phases 1, 1.5, 2.5, 3 and 5 carry dated **amendment blocks** (2026-12-06) listing what later phases need from their code,
> so those builds are not redone. **Planning patched 2026-12-06** for every decision made so far (`03` §4 lines 1 and
> 7, §4.1, §4.2, §5; `05` status, §2, §3.1 and §5's Phase 3 row and §5.1; `07` §3, §5, §6.1-§6.3, §10, §14; `06` §6.3, §10-§12, §14; `04`
> §3.2; `09` §4; *from Phase 6:* `06` §7, §8.3, §10; `05` status and §5's Phase 6 row; `09` §4's NCI row; *from Phase 7:* `05` status and §5's Phase 7 row (a correction); `06`
> §10; `04` §3.5; the Phase 2.5 amendment). **Committed and
> pushed:** `4973da1` (1, 1.5), `2446dda` (2, 2.5), `a6d7f20` (3), `5b4b455` (4, 5), `44098b2` (6, with the README and
> `DATA-LICENSES.md` status edits). **Not yet committed:** the Phase 7 doc and its patches and amendment.
>
> **Closed while scoping:** the keyless `ant` sign-in is not used (Claude Code can fall back to it and bill the
> project); no API reports the prepaid balance; prices checked live 2026-12-06 match `03`; the host has 15.7 GB of RAM
> (the export likely needs no rental); NIH's `trial_info.json` is live (1,172,415,692 bytes, 2024-05-28).
>
> **How these were written (for the next session):** the global `start-a-phase` skill is model-blocked; when he says
> "next" or "start phase N", follow the repo's own convention directly, with Phases 0-5's scope docs as the model:
> read the planning sections the phase row cites, check facts live, write findings / delivers / rules / not-in / DoD /
> prerequisites / cost / risks / decisions / left-for-IMPLEMENTATION, then on his decisions apply the dated planning
> patches and add amendment blocks to earlier phase docs for anything a later phase needs from their code. **Run hooks
> on named files only, never the whole `docs/planning/` folder** (a fixer once touched `08b`, the raw review record).
>
> **Next, in order:** his approval of the Phase 1 IMPLEMENTATION doc (and D1-D3), then its build, step by step, his
> commits after each `make check`; then Phase 1.5's IMPLEMENTATION doc.
>
> **What the calendar check read** is in `docs/phases/calendar-check.md` §2-§3 (the splits, Horizon Compact's
> measured phase lengths, the estimate of 35 to 50 days from 12/07).

## 2026-12-05 ~3:45 PM — Phase 0 closed (the START HERE block as it stood)

> **Phase 0 is closed** (2026-12-05): all eleven steps done, DoD 1-9 met with evidence
> (`docs/phases/phase-0-scaffold-and-guardrails-IMPLEMENTATION.md` §12a), **$0 spent**. Commits: C1 `9600021`, the save
> point `4cb8c0a`, C2 `d6708ec` (CI's first run green, `47543154244`), C3 `6366cb7` (green, `47566983549`), then **one
> final commit of his holding C4 (the docs), C5 (the balance row) and the close**. **Check `git log` for its hash and
> record its CI run in the first Phase 1 commit.**
>
> **In place now:** the key check on every commit and message, and over the whole history in `make check` and CI;
> `make setup` / `make doctor`; `make check` identical to CI; the eleven benchmark inputs pinned and on this laptop
> (`make fetch`); the spend ledger ($0.97 charged, $10.85 Anthropic balance on 2026-12-05); `docs/ROADMAP.md`,
> `docs/DATA-LICENSES.md`, `docs/guardrails-explained.md`. **The project's Anthropic key exists** (workspace
> `nightingale-coxcomb`, monthly limit $19, in his password manager; nothing reads it until Phase 1).
> `nightingale-coxcomb.vercel.app` is claimed as a placeholder (`~/nightingale-coxcomb-placeholder/`, outside the repo).
>
> **Next, in order** (`05` §5): **the scope docs for Phases 1-7, one at a time, each approved** (the `start-a-phase`
> skill), then **the calendar check** (`05` §5.1), then Phase 1's IMPLEMENTATION doc and build. No Phase 1 code before
> all seven scope docs are approved.
>
> **Carried into the scope docs:**
> - **Phase 1:** the Console's new keyless sign-in (`ant` CLI): does the SDK read it, and does it stay inside the
>   workspace and its limit? Checked live then; until then the plan's API key stands. The placeholder site is replaced.
> - **Phase 2 or 3:** the $10.85 balance will not cover every Anthropic line; the runner says when a batch's worst case
>   needs a top-up, never past $19.78.
> - **Phase 7:** ClinicalTrials.gov's current terms (`DATA-LICENSES.md`).
>
> **Calendar** (`05` §5.1): week 1 is 12/07-12/13 (all scope docs for Phases 1-7, the calendar check, Phase 1). Phase 0
> landed in week 0, ahead of the calendar. Halfway re-plan Thursday 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0
> about 2027-01-03.

## 2026-12-04 — found while writing the Phase 0 scope doc

- **The first commit's key guard does not guard API keys.** `detect-private-key` (pre-commit-hooks v6.0.0) matches
  PEM and SSH private-key headers only. `09` §9's "the first commit guards those" holds for model files and private
  keys, not for the API key. Phase 0's first step closes it.
- **No hook has ever run here.** `.git/hooks` holds only samples and `pre-commit` is not installed, so both bootstrap
  commits went in unchecked (docs and config only). `make setup` closes it.
- **GitHub's secret scanning and push protection are on** for the repo (read through the API, 2026-12-04): a second
  layer at push, not a replacement.
- **The Console's workspace spend limit is monthly**, so it bounds each month, not the project. The ledger is the only
  project-wide total.

## What exists on disk (2026-12-03)

- `.gitignore`, `.pre-commit-config.yaml` (private keys, large files, merge conflicts; Phase 0 adds the rest),
  `.claude/settings.json` (denies `git commit`, `git push`, `git tag`).
- `CLAUDE.md`, `LICENSE` (MIT for code, CC BY 4.0 for the project's own writing; quoted sources keep their terms),
  `README.md` (placeholder: the repo description and a pointer here; the real README is his prose, Phase 7).
- `docs/planning/` `00`-`09` plus the `08a`/`08b` review records, copied 2026-12-03 from
  `job-search-headquarters/trial-finder-planning/`, which is now **frozen** as the record of how the project was
  planned. **This copy is the live one.**
- Not yet: `docs/ROADMAP.md` (from `05`), `docs/DATA-LICENSES.md` (from `01` §6), the spend ledger, the `uv` project, the
  Makefile, CI. All are Phase 0. *(2026-12-04: the `uv` project, `src/` and `tests/` with the key check now exist;
  START HERE has the current state.)*

## Open, carried from planning

- ~~`09` §6.2: his disclosure line.~~ Done at the bootstrap (12/03).
- `09` §6.3: the scheduled decisions (the open model at the Phase 2 bake-off; effort and `max_tokens` and the noise
  runs at the pilot; the cut list at the 12/17 re-plan; arm 5 on 12/28).
- `09` §4: every open check, with the phase that closes it.
