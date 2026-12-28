# Phase 6.5 — The Trial Finder (v0.6.5)

> **Scope doc. Drafted 2026-12-27 (Opus). APPROVED the same morning, ~9:23 AM (his), and the money ~9:28 AM** (`phase-6.6-own-situation.md`, decision 2). Written after he decided, the same morning, that v1.0 must let a family use the site for
> their own child, and that both halves of that (this phase and Phase 6.6) come before the launch. From `planning/00` §4, §6 and §8, `planning/02` §2.6, §2.7
> and §4, `planning/04` §3, `planning/05` §3.2, §5 and §6, `planning/06` (all of it), the Phase 5, 6 and 7 docs, `docs/DATA-LICENSES.md`, the demo's code, and
> live checks and measurements made that day (listed at the end).
> **Its companion is `phase-6.6-own-situation.md`.** This phase needs no server and receives nothing a visitor types. That one needs both, so its risks are
> kept in a phase of their own.
> The IMPLEMENTATION doc is written and approved immediately before the build, as always.
>
> **Patched 2026-12-28 (his approval of the IMPLEMENTATION doc, D1 to D5). Where this doc differs, that one governs:**
> 1. **A trial is about a cancer when its own title, conditions or keywords name it,** not when NLM's index files it there (findings 2, 3 and 9, Delivers 1 and 2). The index hid at least 25 recruiting leukemia trials and let in studies of asthma and of math skills.
> 2. **A second list, closed until opened,** holds trials that name only a wider group, such as "solid tumors". This answers finding 9.
> 3. **Every trial the finder can list has a page here,** about 625, with or without plain words (Delivers 4).
> 4. **Studies that test a treatment come before other studies,** under two headings, inside each place group (Delivers 3).
> 5. **Haiku 5.5 writes and Sonnet 5.6 reads every line,** in a published order until line 8 runs out, not a fixed 212 (Delivers 5).
> 6. **When a trial's rules have changed, our cards, plain words and questions are all hidden,** and its current text is shown whole (finding 6, Definition of done 3).

## What this phase is for

**A parent picks a kind of childhood cancer, an age and a state, and sees the trials recruiting in the United States now. Then they open any of them and read
its rules, in the trial's own words with plain words beside them.**

Until now the site has shown four made-up children and 32 trials drawn by chance. That proves the pipeline works, and it is a poor answer to the question a
parent arrives with. He found this on 2026-12-27, first as a gap on the home page (nothing says how to use the site) and then as the real problem: **no visitor's
child is one of the four, and asking a parent to pick the closest is bad advice**, because children and cancers differ too much. The four stories stay, as worked
examples.

**The test of a good Phase 6.5:** a parent who has never seen the site can say within ten seconds what they would do on it, reaches a list of real, recruiting
trials for their child's kind of cancer, and leaves with a printed page of questions. At no point does the site say, or seem to say, whether their child can be in
one.

## What scoping found

1. **A web page can search ClinicalTrials.gov by itself.** Its API answers any site's page (`access-control-allow-origin: *`, checked on the search and on a single
   record, 2026-12-27). So the search needs no server, costs nothing, and **what a parent enters never reaches this project**. Only the name of the cancer goes out,
   to ClinicalTrials.gov, and later the number of any trial they open. The age and the state are used on the parent's own device. (Like any site, ClinicalTrials.gov and Vercel can see the visitor's internet address.) *Not a documented promise:* if the header went away, the page would fall back
   to a link to the live search.

2. **It is small enough for a phone.** One search is about 20 KB compressed when it asks only for US trials open to children, and 63 to 135 KB without that
   filter. It answered in under a second. **ClinicalTrials.gov's own filter loses nothing:** in eight cancers' searches it returned all 593 trials our
   own rules keep (some counted under two cancers), and 3 more that our rules then drop.

3. **There is enough to find.** 21 searches (the common childhood cancers, a few rare ones, and "childhood cancer") gave **535 different trials** that take a child
   under 18 and have a US site recruiting. The locked splitter can place the rules of **492 of them (92%)**: 11,947 rules, a median of 20.5 a trial, 97 at most. **212 of
   the 492 have an upper age limit of 30 or less**, so they are the ones written with children and young adults in mind (5,602 rules). All 32 trials already shown are among them.

4. **Finders like this exist; what sits behind each result does not, as far as we could find.** NCI's search, Children's Oncology Group's pages (which point to it) and
   CureSearch's finder list trials. In July 2026 Beat Childhood Cancer, a consortium at Penn State, launched an AI tool from WeTrials that gives simplified study
   information **for its own trials**; nothing read says it goes rule by rule. So the search is here because the site is hard to use without it, not because it is new. What is
   new is the next screen: every rule, quoted, with plain words. *A handful of pages and searches, not proof that nobody does this.* The README may not claim to be the first.

5. **The plain words can be made in advance, and that is safer than making them live.** What a rule means does not depend on whose child is reading. So it can be written
   once per trial by the pipeline that already exists, checked, and shipped as a file:
   - every line passes the same checks as Phase 5's, and a second model reads it, **before any parent sees it**;
   - a stranger cannot spend the project's money by clicking;
   - it opens at once.

   Explaining a rule to everyone is also what Anthropic's Usage Policy calls general information, with no individual in it (Phase 6.6, finding 1).

6. **The price of making them in advance is that they go out of date.** Of the 535 trials, 38 had some field changed in the last 7 days, 119 in the last 30 and 259 in
   the last 90. Most of those are probably not changes to the rules (*not measured*). **So the page checks:** it reads the live record, compares its rules with the text the plain
   words were written from, and if they differ it hides the plain words and says why.

7. **Phase 5's prompt cannot be reused as it is.** It explains a rule *against a story*. This one has no child in it, and it asks about a whole list in one call instead
   of a line at a time, or the cost would be about $34. And nobody has read which of these lines are rules, notes or exceptions: `demo/roles.json` covers 40 trials. In the 32
   shown, 88 of 1,001 lines needed something other than the default. So the model must say when a line is not a rule, and that is tested against the 40 trials whose answer is known.

8. **The wording rules need one change, and only one.** `planning/06` §2 says the site "does not find trials for a child". It will now list them. What stays true, and is the
   line that matters: **it does not match, rank or choose trials for a child, and never says whether a child can be in one.** The filters are published and are the same for
   everyone. "Finds trials for you" and "matches" stay on the never list, and the check in code does not change.

9. **Some trials will be missing, and the page must say so.** The condition rule is NLM's index. A trial open to "any solid tumor" may not be filed under osteosarcoma. 0 to 9 trials a
   search carry no index at all. *How many are missed is not measured;* the IMPLEMENTATION doc measures it. NCI's phone line stays on the page because its people search by hand.

10. **The repo's root is full** (16 of 16 entries), so the new files live inside `demo/` and `web/`.

## Delivers

1. **The list of cancers** (`demo/finder/`, a committed file): the kinds of childhood cancer a parent would look for, in plain names from NCI's childhood cancer pages, each with
   the search term and the NLM index terms it stands for, and a source. A "something else, or not sure" choice leads to the live search and NCI's phone line.
2. **The search:** cancer, age and (if wanted) state. Then the project's hard rules, in the browser: age, condition, and a US site that is itself recruiting. They are the rules Phase 5 published, and
   **a test holds the two versions equal** on every study in the committed snapshot.
3. **The results:** how many trials were returned and how many passed; trials with a site recruiting in the chosen state first, then the others, each group in NCT-number order.
   **Location groups trials and never removes one** (`planning/00` §4, principle 3). The trials set aside are listed with their reasons, as on the story pages. The live search
   on ClinicalTrials.gov is linked first.
4. **Any trial, rule by rule,** in the card he picked (Phase 6 Part A): the trial's words, plain words, NCI's definitions, a question for the care team, and the notice in every card.
   **There is no label**, because there is no story to read against. A trial we have not read shows its own text and the link to its record.
5. **The plain words,** built in advance for as many trials as the cap allows, those with an upper age limit of 30 or less first. A model writes them a list at a time;
   code checks every line (nothing missing or added, the quote exact, the never words, no number the rule does not have, reading level); a second model reads every
   one, and what it faults is not shown. Built by Phase 5's runner: saved raw, write-once, priced and typed-yes first.
6. **The freshness check** of finding 6, and the date each trial was read.
7. **Notes that stay on the device:** a parent can mark a rule to ask about and type a note beside it. It prints with the question. **Nothing is saved or sent;** it is gone
   when the tab closes, and the page says so. It extends Part A step 6's choosing and printing.
8. **The home page, changed to lead with this:** what the site is, the search, then the four stories as examples of what you will see. Two or three throwaway previews in the look he picked;
   he chooses. This replaces the three-step "how to use this site" draft, which is withdrawn.
9. **The methods page's share** (built in Phase 6 Part B): the filters, the list of cancers, how the plain words were made and checked, how many were withheld, and what the search can miss.
10. **The plain-English explanation:** why a page can search a government database with no server, and what a "same rules in two languages" test proves.

## The rules this phase must not break

- **Rule zero.** No verdict, no "matches", no ranking, no count of rules met. "N trials passed these filters" is a fact about the filters, and is worded that way.
- **Every rule is shown, in the trial's own text, whether or not it has plain words.** A trial never loses a rule because a check failed.
- **Nothing a visitor enters is sent anywhere, except the name of the cancer and the number of a trial they open, to ClinicalTrials.gov,** and the page says so beside the button. No cookie is accepted from it (its API sets one; the page asks
  without credentials, and a test proves none is kept).
- **The security policy opens to exactly one new host,** `https://clinicaltrials.gov`.
- **No paid call without the runner's checks and his typed yes.**
- **The page works without JavaScript as far as it can:** a reader without it gets the live search's link and the four stories.
- **Nothing touches the benchmark:** no file under `src/nightingale_coxcomb/instrument/`, no test patient.

## Explicitly not in this phase

- **Reading anything about the visitor's child with an AI.** That is Phase 6.6.
- **A server, an account, saved searches, email alerts.** A trial watch stays after v1.0 (`planning/05` §6).
- **Trials outside the United States; adult cancers; illnesses that are not cancer.**
- **Labels on the finder's trials,** made-up children in them, or any tally.
- **Searching with typed free text.** The parent picks from a list, so nothing is misread.

## Definition of done

1. For every cancer on the list, the search returns the live trials, and its three rules agree with the Python ones on every study in the snapshot, by test.
2. Every line of every built trial is on its page exactly once; every one with plain words passed the code's checks and a second model's read; the counts are published.
3. A trial whose live rules differ from the ones we read shows no plain words and says why (tested with a changed record).
4. With the network blocked, a wrong answer from ClinicalTrials.gov, or no JavaScript, the page still leads somewhere useful.
5. Part A's checks cover the new pages: words, notice, accessibility, weight, privacy, every screen width.
6. **A fresh reader, told nothing, says what the site is for and how they would use it for their own child,** and is right.
7. Spend is inside line 8, and `make check` and CI are green.

## Prerequisites

Phase 6 Part A steps 6 and 7 (questions, choosing, printing; every screen). His: the choice between the home previews, and the new wording (drafts are flagged and block a deploy, as now).

## Cost

**Line 8, new: at most $6.00.** *Estimated from `build-1`'s measured tokens, not measured:*

| Who writes, who reads | the 212 | all 492 |
|---|---|---|
| Haiku 5.5 writes, Sonnet 5.6 reads | about $4 | about $8 |
| Sonnet 5.6 writes, nobody reads | about $7 | about $15 |
| Haiku 5.5 writes, nobody reads | under $1 | about $1 |

**Recommended: the first row, the 212 first.** Phase 5 found Haiku once turned a rule backwards, which is why a stronger model reads every line rather than trusting it. A rehearsal on the
development trials decides, and prices it, before the build. The search itself is free.

## Known risks

- **A plain sentence that is wrong and that both models miss.** The trial's own words are always beside it, and the page says no person or doctor checked it. Three models can share a blind spot (Phase 5 §18g).
- **"Found by this site" read as "right for my child".** The results page says what the filters are and what they cannot tell. The cold read asks about exactly this.
- **ClinicalTrials.gov changes its API, or is down.** The page says so and links to the site and to NCI's phone line.
- **The list of cancers is wrong or too coarse,** and a parent cannot find their child's. It comes from NCI's pages, and "not sure" is always a choice.
- **Going out of date after launch** (finding 6). Without rebuilds, plain words disappear one trial at a time. That is the safe direction, and it is still a loss. Phase 7's after-launch plan gets a line for it.

## Decisions for him

1. **DECIDED 2026-12-27 (his): the money,** line 8, at most $6.00 (`phase-6.6-own-situation.md`, decision 2).

*Taken as recommended under his go-ahead of 2026-12-27, and his to overrule on reading this:* plain words made in advance, not live (finding 5); the 212 trials first; the search on the home page, by previews;
no labels in the finder; notes stay on the device.

## Left for the IMPLEMENTATION doc

The list of cancers and its index terms; how many trials the index misses; the address and the page's structure (one page that reads a file per trial, or a page per trial; the free plan takes 100 MB
an upload); the prompt and its reply format; the code's checks and the second model's brief; the rehearsal and its bar, written before it runs; how the built files are stored (about 10 MB of splits as they are now);
the comparison in the freshness check; the previews; the order of his commits.

## Checked live 2026-12-27

- **ClinicalTrials.gov's API** (version 2.0.5, data of 2026-12-22): headers, sizes and times above, read with a script at under one request a second; the counts by running this repo's splitter over the records.
  The 21 searches overlap and are not the final list. The records are not in the repo.
- **Vercel's limits page** (100 MB a CLI upload on the free plan).
- **Penn State's announcement of WeTrials** (2026-07-07) and two web searches for tools like this one.
- **Anthropic's price list:** Haiku 5.5 $0.10 in and $0.50 out a million tokens, Sonnet 5.6 $2 and $10, half that by Batch.
