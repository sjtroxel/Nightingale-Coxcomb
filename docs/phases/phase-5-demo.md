# Phase 5 — The Demo (v0.5, the second track)

> **PHASE CLOSED 2026-12-23.** The audits are Part A's doc and Part B's §18h.
>
> **Scope doc.** Written 2026-12-06, before any Phase 5 code, from `planning/06` (all of it), `planning/02` §2.6 and §5,
> `planning/04` §3.1-§3.9, `planning/05` §4.4, §5 (Phase 5's row) and §5.3, `planning/07` §12, `planning/03` §2.3,
> §3.3 and §4, `planning/01` §3 and §5, `planning/09` §4, §6.3 and §10 (Phase 5's row), and the scope docs for Phases
> 1-4, read 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with all five decisions at the end taken as recommended. Decision 1 records a change
> he asked for that day (who drafts the stories). Patches applied the same day: `planning/06` §6.3, §10, §11 item 1,
> §12 item 2 and §14; `planning/04` §3.2; `planning/09` §4; and an amendment to the Phase 1.5 doc (the word check is
> reusable).
>
> **Amended 2026-12-06, after the Phase 6 scope doc (no decision here changes):** each demo record (Delivers 12) also
> carries **its rule's position in the trial's criteria as the splitter cut them**, so the site shows a trial's cards
> in the trial's own order (Phase 6 decision 2); and the records and the snapshot's published figures carry **a schema
> version** the site checks at build time (Phase 6 Delivers 2).
>
> **Amended 2026-12-21, at Part A's IMPLEMENTATION doc (his D1-D8, all as recommended; that doc's §3 has the
> reasons and the measurements):**
> 1. **The calendar (D8).** Part A did not run in the benchmark's waits; none are left. Every Phase 5 day is on the path
>    to v1.0. Phase 6 Part B's IMPLEMENTATION doc and build go into Phase 5's waits, and the 1/17 target is re-read at
>    Part A's close with the measured days.
> 2. **Finding 5 and Delivers 7, the splitter's known answer (D1).** Not NIH's text rejoined: **today's records that
>    still hold NIH's split text word for word** (147 measured 2026-12-21), halved by a recorded seed, the splitter
>    developed on one half and **scored once on the other**. They are in the markdown form the stories' trials are in;
>    NIH's assignment of each paragraph to inclusion or exclusion is the known answer.
> 3. **Delivers 5, the condition rule (D2):** NLM's index decides. The study's condition MeSH terms, or their ancestors,
>    name the story's cancer; a study with no index is set aside with that reason.
> 4. **Delivers 7, what one rule is (D3):** each innermost bullet is a rule, carrying the line(s) above it as a lead-in,
>    shown together in the trial's words.
> 5. **Delivers 7, headings (D4):** quoted as written ("Listed under: ..."), never interpreted by code as a group.
> 6. **Delivers 5, a fourth hard rule (D5):** a trial whose rules the locked splitter cannot place in inclusion or
>    exclusion is set aside before the sample, with that reason shown. The sample is drawn after the splitter is locked.
> 7. **Delivers 3, no consent sentence (D6):** the stories carry none of NIH's appended consent sentence; consent rules
>    read "the story doesn't say".
> 8. **Delivers 2, four stories (D7):** no fifth; the line is closed (the 12/17 re-plan already kept four, his). The
>    fifth story under Prerequisites and "Left for the IMPLEMENTATION docs" is struck by this line.
> 9. **Delivers 16 is closed by its own rule:** the local model's paired difference is -18.8 points against a -3 bar.
>    Nothing is built.
> 10. **Part B starts from a measurement** (no decision): on adult notes, the evidence rule catches 44 of Sonnet's 105
>     unsupported reassuring labels, not all; his read is the backstop, so Part B's review sheet puts the cited
>     sentences beside each explanation.
> 11. **Small things not said here:** the demo lives in `demo/` (the root's sixteenth entry); the stories' ages are fixed
>     in a committed file before the snapshot; CI checks the committed outputs (it has no Punkt and no NIH file).
>
> Patches the same day: `planning/06` §6.1 and §7; `planning/02` §2.6 steps 2 and 4; `planning/04` §3.3; and an
> amendment to the Phase 6 scope doc. **`planning/07` §12 is not patched:** it is hashed by `benchmark/lock.json`
> and never edited again (`benchmark/deviations-eval-v1.md`), and its splitter line, "its score against NIH's split
> trials (`04` §3.3)", stays true under D1.
>
> **Amended 2026-12-23, at Part B's IMPLEMENTATION doc (his D1-D8, all as recommended; that doc's §2 and §3 have the
> measurements and the reasons):**
> 1. **Delivers 8, which lines are judged (D1).** A committed list, `demo/roles.json`, written before any prompt: a lead-in
>    that states a requirement of its own is judged too; a note, an exception or "None" is shown without a label; a line
>    that reads against its list, or that the record cuts off, is not judged and reads "the story doesn't say".
> 2. **Delivers 9, the evidence rule (D2)** covers every label, not only the reassuring one: any label but "the story
>    doesn't say" cites a story sentence or becomes it.
> 3. **Delivers 8, the prompt (D3)** has NIH's shape and labels but not its instruction to read silence as "no". So the
>    benchmark's score does not describe the demo's prompt, and the site says so.
> 4. **Delivers 8, alternatives (D4).** Where any one of several lines is enough and the story fits another of them, the
>    line reads "Doesn't seem to apply to this story", and its explanation says only one has to fit.
> 5. **Delivers 10, one explanation call per line (D5).**
> 6. **Delivers 8 and 10, development (D6)** is on eight trials no visitor sees, the next two in each story's draw order,
>    then a small Sonnet 5.5 rehearsal on line 6. Not on the shown trials.
> 7. **Delivers 14, the read (D7):** one sheet per trial; he marks only what should not be shown and signs each trial; Opus
>    reads first, which never counts as the read.
> 8. **Delivers 12, a line that fails a check is not asked again (D8).**
> 9. **Delivers 11, reading level:** a short module of the project's own, not `textstat`.
>
> Patches the same day: `planning/02` §2.6 steps 5-8 and its cost line; `planning/06` §4.2 and §9; an amendment to the
> Phase 6 scope doc. `planning/07` is not patched, for the reason above.
>
> **The seventh scope doc of the series.** Phases 6 and 7 follow, then the calendar check. This phase's IMPLEMENTATION
> docs are written and approved immediately before each part is built.

## What this phase is for

**The family-facing half.** Four or five made-up childhood-cancer stories, each read against a seeded sample of up to
8 real recruiting trials from a dated ClinicalTrials.gov snapshot, **every rule of every judged trial shown in the
trial's own words**, each judged by the model and checked in code before any explanation is written, and each
explanation checked again before a family can see it. The output is a set of demo records (`planning/05` §4.4); Phase 6
puts them on the site.

**The demo has no answer key** (`planning/00` §6), so it gets no accuracy number. It gets checks, counts and a person's
read instead (`planning/07` §12). It depends on no benchmark result, so it runs on its own track, in the benchmark's
waits (`planning/05` §5).

**The test of a good Phase 5:** for every trial a story is shown, a reader can see every rule the trial has; nothing
on any card reads as "eligible", "ruled out" or a story's silence taken as reassurance; every explanation a family can
see was checked in code and read by a person; and every trial a story was not shown is accounted for by a published
rule and a reason, never by a choice.

## What scoping found

1. **He asked for the stories to be drafted by Claude** (2026-12-06: "I don't want to write up four or five stories
   in my own words can I have you draft them for me ... make them read as if a human wrote it"). `planning/06` §6.3,
   §10 and §12 item 2 had him writing each story from a Claude-drafted fact sheet. `CLAUDE.md` allows Claude to hand
   over public prose when he asks on that pass. Two things follow. **The stories should read naturally**, in a
   parent's plain register (`planning/06` §6.2), without the patterns that make prose read as machine-written; that
   is a matter of style and is fine. **The site must not say or imply that he wrote them**, because it would be
   untrue; `planning/06` §12 item 2 named the cost of this option ("puts Claude's prose in front of the reader and the
   models"), and the honest answer to the reader half is to say how the stories were made. The model half (Claude's
   prose read by Claude models) is a limit to state on the methods page, not a risk to the demo's safety. Decision 1.

2. **The snapshot becomes public before its terms are read.** The demo records carry each rule's text from
   ClinicalTrials.gov, and they are committed to the public repo as the phase goes. `planning/09` §4 puts the terms
   check in Phase 7, "before launch", which is after the first commit of trial text. `planning/01` §3: the current
   terms are not yet read, the site's pages load by script, and the archived terms asked for attribution and no use of
   contact emails. Decision 3.

3. **The word check decides what a family sees, so it belongs here, not only in Phase 6.** `planning/06` §11 item 1
   checks the "never" words over "the demo JSON and the site's text", and `planning/09` §10 puts the check in Phase 6.
   But an explanation that says "eligible" is a failed explanation, and whether a record passes is decided in this
   phase (`planning/05` §4.4). Phase 1.5 builds a first version over its page's text (its decision 2). Decision 4.

4. **An unread explanation should not be shown at all.** `planning/04` §3.2 allows "a published sample with the rest
   marked as unreviewed" if there are too many explanations to read. *Estimated, not measured:* about 32 trials (four
   stories, up to 8 each) at 15 to 30 rules each is 500 to 900 explanations. A family page carrying "not yet read by a
   person" beside an AI's explanation of a rule invites the reader to trust it anyway. The card already has a safe form
   for a rule without an explanation (`planning/06` §7: the rule, "no explanation is available for this rule", and the
   standing question). Decision 5.

5. **The splitter's known answer comes from Phase 2's download.** `planning/04` §3.3 scores the splitter against NIH's
   already-split trials. NIH's `trial_info.json` (1.17 GB, fetched in Phase 2 for the 4 missing pairs) holds each
   trial's inclusion and exclusion criteria separately (`planning/01` §2: "every trial's parsed record";
   *its exact fields are unverified*), so it can serve as the known answer without a second large download. NIH's
   texts are from 2023-2024 and a trial's current text may have changed since, so the splitter is scored on NIH's own
   text, never on a re-fetched record compared with NIH's split.

6. **The stories' sentences need the same numbering as the benchmark's.** The evidence rule (`planning/06` §4.2)
   reads the story sentence IDs the judgment cites. The stories are numbered by the same pinned nltk Punkt that Phase 1
   uses for TREC notes, so one splitter serves both, and a story is numbered once, when it is frozen.

7. **Nothing here waits on the benchmark, but Part B needs Phase 1.** The stories, the snapshot, the hard rules, the
   sample and the splitter call no model. The judgments, the explanations and the builds use Phase 1's backends,
   runner, spend checks and write-once storage.

## Delivers

In two parts, each with its own IMPLEMENTATION doc (decision 2).

**Part A: the stories, the snapshot and the splitter** (no model calls, $0)

1. **ClinicalTrials.gov's current terms read** before the first commit of any trial text (decision 3), and
   `docs/DATA-LICENSES.md` updated; its rate limit checked in practice, at most one request a second with back-off on
   429 (`planning/09` §4).
2. **The fact sheets** (`planning/06` §6.2-§6.3): one per story, structured fields with sources (age, diagnosis, how
   it was found, treatment so far and roughly when, major events, how the child is doing day to day, what a parent
   would and would not know), from NCI's PDQ patient summaries for childhood cancers and never from a real child
   (`planning/04` §3.6). Four stories as `planning/06` §6.1 proposes; the fifth story's cancer of infancy proposed in
   the IMPLEMENTATION doc and chosen by him; three if the 12/17 re-plan uses the cut line (`planning/05` §5.3).
3. **The stories** (decision 1): drafted by Claude from the fact sheets, in a parent's plain register, a first name,
   no surname, a region and no town; **read and edited line by line by him**; checked for the "never" words and for
   any detail that could point to a real child; **then frozen**, versioned and hashed (`planning/05` §3.1), and
   numbered by sentence (finding 6). A story changed after freezing is a new version, and every record names the
   version it read.
4. **The snapshot** (`planning/02` §2.6 step 1): for each story, the recruiting studies for its condition open to its
   age, fetched from the API v2 with the date saved, raw responses kept write-once.
5. **The hard rules in code** (`planning/02` §2.6 step 2, `planning/04` §3.7): age (years, months, weeks, days; no
   maximum), condition, and recruiting at one or more US sites **by each site's own status**; location shown, never used
   to set a trial aside (`planning/08` M9). **Unit tests on real records from the snapshot.** Every trial set aside is
   kept with its reason.
6. **The seeded sample** (`planning/02` §2.6 step 3, `planning/08` H3): up to 8 per story from the trials that passed,
   by a recorded seed, with the count that passed and the full search's link recorded for the page.
7. **The splitter** (`planning/02` §2.6 step 4, §5 item 2; `planning/04` §3.3): the criteria block cut into numbered
   rules, inclusion or exclusion, **each with the group heading it sat under** (`planning/08` M7); **scored against
   NIH's split trials** (finding 5) and **tested on real pediatric records with groups**; split failures logged and
   shown, never guessed. The splitter's score is published (`planning/07` §12).

**Part B: the judgments, the explanations and the builds** (needs Phase 1)

8. **The judgment prompt**, a versioned file in NIH's shape (`planning/02` §2.6 step 5): for each rule, the label, the
   cited story sentence IDs, the rule quoted back, and whether it is a timing rule (`planning/08` M8). Developed on
   Haiku 5.5 (line 5, `planning/03` §4) on the frozen stories.
9. **The judgment checks in code, before any explanation is written** (`planning/02` §2.6 step 6, `planning/08` §8
   A6): the quote is found in the trial's text word for word; the label is valid for the rule type; **a "doesn't seem
   to stand in the way" judgment cites at least one story sentence, or it is shown as "the story doesn't say; ask the
   care team"** (`planning/06` §4.2), and the count changed this way is recorded; the timing flag is read.
10. **The explanation prompt** (`planning/02` §2.6 step 7): it sees only the checked judgment, the rule's text and the
    cited sentences, and writes what the rule means, what the story says, and what to ask the care team ("when would
    this rule be met?" for a timing rule). Developed on Haiku 5.5.
11. **The explanation checks in code** (`planning/02` §2.6 step 8): its label matches the judgment's (`planning/04`
    §3.2); **no "never" word** (decision 4); Flesch-Kincaid on each explanation and SMOG on each trial page's
    explanations pooled (`planning/06` §9), with the library's behaviour on short text checked first (`planning/09`
    §4: `textstat`).
12. **The demo records** (`planning/05` §4.4): one per rule, with the story's version, the trial's NCT ID and snapshot
    date, the rule's text as split, inclusion or exclusion, its group heading, the judgment and its cited sentences,
    the timing flag, the explanation, every check's result, and the prompts' hashes. **A record that fails a check is
    kept and marked, and its rule is shown with "no explanation is available for this rule"** (`planning/08` H1).
13. **The Sonnet 5.5 builds by Batch** (`planning/02` §2.6, `planning/03` §4 line 6): the first; a second only if the
    first cost $2.50 or less and a rebuild is needed (a snapshot change or a prompt fix, `planning/03` §3.3). Through
    the runner's checks and his typed yes.
14. **The person's read** (decision 5; `planning/04` §3.2): he reads the explanations of the final build; every
    explanation shown has been read; anything unread is shown as the rule with "no explanation is available for this
    rule" and the standing question. How many he reads is his decision once the build shows the count (`planning/09`
    §6.3).
15. **The demo's published figures** (`planning/07` §12): the quote, label-match and evidence-change counts; reading
    level, distribution included; the selection rule, its seed, and per story how many passed and how many were
    sampled; the splitter's score and split failures; the set-asides by reason; how many explanations a person read, of
    how many.
16. **The local model in the demo, only if `planning/07` §12's bar is cleared** (after Phase 3): (a) the paired
    difference's lower bound above -3 points against Sonnet 5.5; then (b) its pass rates on the published stories at
    least Sonnet's. Expected not to clear (a); then nothing is built.
17. **The plain-English explanation:** **how the demo reads a trial**: splitting a criteria block, why a rule is never
    hidden, why a story's silence is not shown as reassurance, and what a reading-level formula can and cannot tell.
    With a short check.

## The rules this phase must not break

- **Rule zero** (`CLAUDE.md`, `planning/06` §4.1): no "eligible", "qualifies", "can enroll", "cure", "breakthrough" or
  battle word in anything a family reads, the stories and explanations included. Medical wording is flagged with a
  neutral alternative.
- **Every rule of every judged trial is shown, in the trial's own words as the splitter cut it** (`planning/08` H1),
  whether or not its record passed.
- **A story's silence is never shown as reassurance** (`planning/06` §4.2).
- **No trial is set aside silently, and none is chosen by a model** (`planning/02` §2.6, `planning/08` H3).
- **No story describes a real child** (`planning/04` §3.6), and every story is labeled as made up.
- **No paid call without the runner's checks and his typed yes**; line 5 at most $0.50, line 6 at most $8.50
  (*was $5.00; raised 2026-12-23, `planning/03` §4*).
- **Nothing here touches the benchmark:** no test patient, no SIGIR text, no `eval-v1` file.

## Explicitly not in this phase

- **The site:** pages, cards, the notice's placement, the help page, visual design. Phase 6. This phase produces the
  records the site reads.
- **Any accuracy figure for the demo**, and any claim about children (`planning/06` §5).
- **More conditions, a live "type your own story" mode, a trial watch.** After v1.0 (`planning/05` §6).
- **A Spanish version.** After v1.0 (`planning/06` §12).

## Definition of done

1. **ClinicalTrials.gov's terms are read and recorded** before the first commit of trial text.
2. **The stories are frozen:** drafted from sourced fact sheets, read and edited by him line by line, checked, hashed,
   numbered.
3. **Every story's trials are accounted for:** set aside with reasons, sampled by the published rule, or judged rule by
   rule (`planning/05` §5, Phase 5's row).
4. **The splitter is scored** against NIH's split trials and tested on pediatric records with groups; its score and
   failures are recorded.
5. **Every rule of every judged trial is in a demo record,** with its explanation or "no explanation is available";
   every record has passed its checks or is marked (`planning/08` H1).
6. ~~Every explanation a family can see was read by a person~~ (decision 5), and the count read is recorded. ***Patched
   2026-12-23 (his):*** every explanation a family can see was read by two models, one of them from another company, and by a
   person for a stated part; the site says so, with the counts (Part B doc §11.1). ***Patched again the same evening (his):*** by no
   person. Two models read every one, a third from another company settled what they disagreed on, and the site says no person did.
7. **The spend stayed inside lines 5 and 6,** by the ledger, and `planning/07` §12's figures are computed.
8. **`make check` and CI are green,** the word check runs over every story and explanation, and the plain-English
   explanation exists.

## Prerequisites

- **Part A:** nothing beyond Phase 0 and Phase 1's pinned Punkt; NIH's `trial_info.json` from Phase 2 for the
  splitter's known answer. **His browser** for the terms page (decision 3).
- **Part B:** Phase 1 closed (the backends, runner and spend checks); Phase 1.5's word check, which this phase widens.
- **His:** his read and edit of every story; the fifth story's cancer, or the cut to three at 12/17; the key and his
  typed yes for each build; his read of the explanations; the line for the about or methods page (decision 1).

## Cost

**Line 5, Haiku 5.5 prompt development: central and cap $0.50. Line 6, the Sonnet 5.5 builds: central $5.10 for two,
cap $5.00** (`planning/03` §4), so two builds fit only if the first costs $2.50 or less; otherwise one build, which is
already item 3 of the cut list (`planning/05` §5.3). Part A is free. ***2026-12-23:*** measured at about $5.20 a build, so
one build, and line 6's cap is $8.50 (Part B doc §10.5).

## Known risks

- **The reader may be a frightened parent** (`CLAUDE.md`). Every check above exists for that reader; the person's read
  is the one no check replaces (`planning/04` §3.1).
- **Real pediatric criteria are long and loosely formatted** (`planning/03` §2.3: medulloblastoma's median is 4,851
  characters). The splitter will need iteration (`planning/05` §7), which is why it is scored before it touches a
  story.
- **The review is long.** Several hundred explanations is hours of reading over the holidays. The fallback (decision
  5) keeps it safe at any count; the cut to three stories shortens it.
- **The snapshot goes stale** (`planning/04` §3.4): the snapshot date on every page, a link to each live record, and
  the line that the live record governs.
- **Claude-drafted stories read by Claude models** (finding 1): stated on the methods page as a limit of the demo.
- **The terms forbid redistribution** (finding 2): unlikely for a US government registry, but if so, the records keep
  each rule's text out of the repo, and the site links to it instead. That is a redesign Phase 6 would carry, which is
  why the terms are read first.

## Decisions for him

Recommendations are Claude's; each decision is his. All five decided 2026-12-06 (his), as recommended; each keeps its
original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a).** *Was:* **Who drafts the stories, and what the site says about it** (finding 1).
   He asked for Claude to draft them.
   - (a) **Recommended:** **Claude drafts each story from its sourced fact sheet**, in a parent's plain register;
     **he reads and edits every line** before it is frozen; and **the about or methods page says, in his words, that
     the stories were drafted with Claude from NCI's patient summaries and checked by him.** The stories are already
     labeled as made up on every card, so one honest line covers how they were made. Dated patches to `planning/06`
     §6.3, §10 and §12 item 2.
   - (b) Claude drafts, he edits, and the site says nothing about how the stories were made. *Not recommended:* a reader
     would take them as his, which is the line `planning/06` §10 exists to hold.
2. **DECIDED 2026-12-06 (his): (a), one phase, two IMPLEMENTATION docs.** *Was:* **One phase or two.**
   - (a) **Recommended: one phase, two IMPLEMENTATION docs** (Part A, no model calls; Part B, the model work), as Phase
     4. Nothing between the parts is a decision point, and Part A can start whenever Phase 0's tooling and Phase 1's
     Punkt pin exist.
   - (b) Split into Phase 5 and Phase 5.5.
3. **DECIDED 2026-12-06 (his): (a), first.** *Was:* **When ClinicalTrials.gov's terms are read** (finding 2).
   - (a) **Recommended: first, before any trial text is committed,** by him in a browser (the pages load by script),
     with the date and what they say recorded in `docs/DATA-LICENSES.md`. A dated patch to `planning/09` §4 moves the
     check from Phase 7.
   - (b) In Phase 7, as planned, accepting that trial text sits in the public repo before the terms are known.
4. **DECIDED 2026-12-06 (his): (a), a record check here.** *Was:* **The word check over the explanations** (finding 3).
   - (a) **Recommended: yes, in this phase, as a record check:** an explanation or story with a "never" word fails,
     and its rule is shown with "no explanation is available" (explanations) or the story is rewritten before it is
     frozen (stories). Phase 1.5's check is widened to the demo records; Phase 6 adds the site's own text.
   - (b) In Phase 6 only, as planned, over the finished JSON.
5. **DECIDED 2026-12-06 (his): (a), not shown.** *Was:* **What a family sees for an explanation no person has read**
   (finding 4).
   - (a) **Recommended: the rule, "no explanation is available for this rule", and the standing question**, the same
     form as a failed check. Every explanation shown has then been read by a person, whatever the count; how many he
     reads sets how many rules carry an explanation, not whether an unread one is shown. A dated patch to `planning/04`
     §3.2.
   - (b) As `planning/04` §3.2 allows: a published sample is read, and the rest are shown marked as unreviewed.

## Left for the IMPLEMENTATION docs

Part A: the terms' record; the fact sheet's fields; the fifth story's cancer (his); the API queries per story and the
snapshot's layout; the hard rules' age parsing; the sample's seed; the splitter's design and how NIH's file is read
for its known answer. Part B: both prompts' text; the record's schema; the checks' code; the reading-level library and
its short-text check; the build's batch and its checks; how he reads the explanations (a review sheet, a count, and
what he records); the order of his commits.
