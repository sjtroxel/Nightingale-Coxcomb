# Phase 6 — The Site (v0.6)

> **AMENDED 2026-12-24, approved by him ~2:42 AM: a third part, the showcase.** (*Its concept is now the lit window, his, the same morning: Part C doc §1.*) On 2026-12-23, ~7:25 PM, he asked for a
> **dual-purpose site**: one side simple and businesslike, one side with motion graphics, animation and video, and all of
> it right on every screen size. That changes this doc, so it is written here before any code:
> 1. **Phase 6 has three parts.** A: the shell and the family pages. B: results, methods and the re-run checks. **C: the
>    showcase**, one cinematic page for engineers, hiring managers and anyone who arrives from a post. Its plan is
>    `phase-6-site-part-c-IMPLEMENTATION.md`.
> 2. **Decision 6's "no guided story, video or narration" is reversed for the showcase only.** It still holds on every
>    family page. Narration stays out everywhere.
> 3. **"No numbers on the home page" and "the stories lead" stay as they are** (`planning/06` §7). The family home stays
>    at `/`; the showcase has an address of its own (Part C doc, D1 and D2).
> 4. **The order is A, then C's first layer, then B, then C's second layer and the film,** so a finished site exists from
>    the end of B onward (Part C doc §11).
> 5. **Patched the same day:** `planning/06` §7 (a showcase row; a door to it on the home page),
>    §8.1 and §8.3 (motion and its limits, the previews' order) and §10 (who writes the showcase's words);
>    `planning/05` §5's Phase 6 row and §5.1's weeks 4-6; and decision 6 below, marked with this date.
>
> **AMENDED 2026-12-27 (his): two phases go in before this one closes, 6.5 (the trial finder) and 6.6 (a family's own situation).** What changes here:
> 1. **The order:** Part A, then 6.5, then 6.6, then Part B, then Part C's first half. The one deploy, still `noindex`, covers all of it.
> 2. **Decision 3 allows protected previews** that only he can open, because 6.6's function cannot be fully tried on a laptop. The public address still does not change before the close.
> 3. **"No server, no model call" now has one exception,** 6.6's function. The rest of the rule stands: no cookies, analytics or tracking, and one outside host, ClinicalTrials.gov, asked only by the finder.
> 4. **The home page leads with the search,** and the four stories follow as examples. Its previews are in 6.5. Decision 2 (no tally, no ranking) covers the finder too.
> 5. **"Type your own story" leaves the not-in-this-phase list** for a phase of its own. The Spanish version and the trial watch stay after v1.0.
> 6. **Part B's methods page** also covers how the finder filters and what 6.6 measured. Part C keeps both halves, and the launch moves to late January (`planning/05` §5.1).
> 7. *Added 2026-12-28 (his, Phase 6.5's IMPLEMENTATION doc, D6 and its smaller choices):* **7 of the 32 story trials were replaced,** because the check on the cancer was faulty; the methods page says so. **The finder's trial pages share one preview image,** where Part A gave every page its own.
>
> **AMENDED 2027-01-01 (his, Part B's IMPLEMENTATION doc, D2 and D5):** Delivers 8 is **two pages,** `/methods/` for the test and `/methods/site/` for how this site's own words, search and box were made and checked, so that the test's scores never seem to vouch for a child's trial page.
> In Delivers 9 and decision 4, **the fresh session gets the methods page, NIH's own files and the prompt files, and not the code, the test set or a saved request:** the public repo holds the finished requests, so "only the public repo" would let it copy the answer.
>
> **From Phase 5, 2026-12-23 (his):** the rules labeled "Doesn't seem to apply to this story" sit in a **closed section** on the trial page,
> each still there in the trial's own words for a reader who opens it; and the page says that **no person and no doctor checked the
> explanations**, three AI models did. The rest of a trial's cards stay in the trial's own order (decision 2).
>
> **Scope doc.** Written 2026-12-06, before any Phase 6 code, from `planning/06` (all of it: this phase is its main
> subject), `planning/02` §2.6, §2.7, §3 and §4, `planning/04` §3.1-§3.9, §5.1-§5.3, `planning/05` §5 (Phase 6's row)
> and §5.1, `planning/07` §6.3, §12 and §13, `planning/00` §6-§8, `planning/09` §4, §6.3 and §10 (Phase 6's row), the
> scope docs for Phases 1-5, and Horizon Compact's Phase 6 and 6.5 scope and IMPLEMENTATION docs
> (`~/horizon-compact/docs/phases/`), read 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with all seven decisions at the end taken as recommended. Patches applied the same
> day: `planning/06` §7, §8.3 and §10 and its status line; `planning/09` §4 and its status line; `planning/05` §5's
> Phase 6 row and its status line; and amendments to the Phase 1, 1.5, 3 and 5 docs, listed at the end of this doc.
>
> **Amended 2026-12-21, from Phase 5 Part A's IMPLEMENTATION doc (his D4 and D5; no decision here changes):** in
> Delivers 3, **the group heading on a card is quoted as the trial wrote it** ("Listed under: ..."), every enclosing
> heading, and never turned into a sentence about which group the rule is for (`planning/06` §7, patched); and **the
> story page's set-aside reasons include a fourth**, a trial whose rules could not be separated into the trial's own
> inclusion and exclusion lists, in the plain words Phase 5's selection files carry. A card may also carry a rule's
> lead-in (the line above a nested bullet), shown with the rule in the trial's words (D3).
> **And (his D9 (a), the same morning; `docs/DATA-LICENSES.md`):** ClinicalTrials.gov's linking page asks sites not to
> make static copies of studies; the demo keeps its dated copy and meets the page's reason. So **each story page leads
> with the live full search** (before the sample, not after it); **each trial page shows, beside the snapshot date, the
> data's processing date** (the API's `dataTimestamp`) and the line that the live record governs; **attribution names
> NLM and ClinicalTrials.gov**, the name written as "ClinicalTrials.gov"; record links take the form
> `https://clinicaltrials.gov/study/<NCT ID>`; ClinicalTrials.gov's disclaimer is linked from the trial pages; and **the
> methods page states the request, quoted, and why the demo still copies**, with the complete description of how the
> text was modified (the Terms' fourth condition).
>
> **Amended 2026-12-23, from Phase 5 Part B's IMPLEMENTATION doc (his D1-D4 and D7; no decision here changes):**
> 1. **Lines without a label.** A note, an exception or "None" is shown in its place in the trial's words, with no label
>    and no explanation. A lead-in that states a requirement gets its own card and still appears above its bullets.
> 2. **Fixed strings that are his to write:** where a note sits; the line for a rule that reads against its list; "one of
>    several, and only one has to fit"; "the trial lists no rules here".
> 3. **The methods page says** that the benchmark's Sonnet score was measured with NIH's prompt on adult notes and **does
>    not describe the demo**, whose prompt differs; that "may stand in the way" was right 27 times in 68 on the benchmark
>    even with a sentence cited; and that which lines are judged was decided by reading, with the list published.
> 4. **An explanation shows only if its trial is signed as read**; a trial not yet read shows its rules with "no
>    explanation is available for this rule".
>    *Patched 2026-12-23:* what makes an explanation showable is now Part B doc §11.1's reads, not a signed trial.
>
> **The eighth scope doc of the series.** Phase 7's follows, then the calendar check. This phase's IMPLEMENTATION docs
> are written and approved immediately before each part is built.

## What this phase is for

**The site a family actually uses, and the pages a skeptical reader checks.** Phase 1.5 puts one plain page on the
public URL. Phase 3 commits the benchmark's results as data with no page (its decision 5). Phase 5 produces the demo's
records: every rule of every judged trial, with its checked judgment and a read explanation, or the words "no
explanation is available for this rule". This phase builds `planning/06`'s site on top of them. The home page and the
stories come first, then each trial's rule-by-rule view, with the results and methods one click away.

**This is the surface where the project can do harm.** A parent reads it, maybe on a phone in a waiting room, and a
screenshot of one card can travel without the page around it. Every rule in `planning/06` exists for this phase: the
four labels in words, the trial's words set apart from the AI's, the notice inside every card, and no number without
its interval.

**The test of a good Phase 6:** a parent who reads any page, or sees a cropped card or a link preview of one, cannot
come away thinking the site said their child can or cannot join a trial. And a skeptical engineer can recompute
every number on the results page from the published files.

## What scoping found

1. **The two halves have different prerequisites.** The family pages (home, stories, trial pages, help, about) need
   Phase 5's records, which come from Part B of that phase, late in the calendar. The results and methods pages need
   Phase 3's results JSON, plus either Phase 4's arm 5 or its cut on 12/28. Neither half waits on the other. The shell
   and the design previews can start earlier on made-up records shaped by Phase 5's schema, as long as those are
   never deployed. Decision 1, and the calendar check.

2. **Nothing says how a trial's cards are ordered, or whether a page counts labels.** `planning/06` §7 gives every
   card's contents but not their order, and says nothing about a summary. Two obvious designs turn the page into a
   verdict. One is a tally at the top of each trial ("14 rules don't seem to stand in the way, 2 may"). The other is
   cards sorted with "may stand in the way" first. On a story page, a tally beside each of the 8 trials would rank
   them for the child, which is the matching the site must never do (`planning/06` §2). The tally would also
   mislead: one exclusion rule can stop a child, whatever the other fourteen say. Decision 2.

3. **The site could reach the public URL before the pages that frame it.** Deploys are by hand with the Vercel CLI
   (Phase 1.5 decision 1), so nothing goes up unless he runs the command. But nothing yet says what the public URL
   shows while this phase is built. Horizon Compact met the same question. Its answer was a local preview during the
   build, then one complete deploy (its Phase 6 decision 2 and IMPLEMENTATION doc decision 2). Decision 3.

4. **"Re-run every arm from published inputs" has no test.** It is in `planning/05`'s done-when for this phase and
   in `planning/00` §8. Phase 3 commits the results JSON and every official raw reply (`planning/07` §13). But
   Phase 1.5's CI check recomputes only the skeleton page's figure, and Phase 3 adds no check that the results JSON
   matches its raw replies. "Re-run" can mean two things, as Horizon Compact found (its Phase 6 finding 3):
   - **Re-scoring** recomputes every published figure from the published replies with the published code. It must
     match exactly, and CI can check it.
   - **Re-asking** sends the same requests again. For the Claude arms that gives a new sample, not the same numbers.
     For the local arms it needs the publisher's weights, the export path and arm 5's adapter (Phase 4 decision 5).

   Only the requests themselves can be checked: each one rebuilt byte for byte from the pinned inputs. Decision 4.

5. **The word check cannot run over every character on the site.** `planning/06` §11 item 1 puts it over "the site's
   text" in this phase, but much of that text is quoted, not the site's own voice:
   - Pediatric trial criteria likely use "eligible" often ("eligible for autologous transplant"; *expected, not
     measured*; Phase 5's snapshot will show it).
   - NCI's quoted definitions may use words from the list.

   Two of the "never" rules also depend on where a word sits. "Arm" is allowed on the methods page, where it is
   defined (`planning/06` §4.1). "Trial" alone is wrong only at first mention. So the check runs per surface over the
   site's own strings and the explanations, skips quoted text by its markup, and carries the two placement rules as
   page-level tests. This is a design point, not a decision; the IMPLEMENTATION doc sets the mechanics.

6. **"A person has read every page" is a large read, and Phase 5 has already done part of it.** *Estimated, not
   measured:* four stories with up to 8 trials each is up to 32 trial pages, or 40 with a fifth story. Each page has
   15 to 30 rule cards (Phase 5 finding 4's estimate), on top of the home, story, help, about, results and methods pages. Phase
   5's read already covers every explanation's text (its decision 5; *patched 2026-12-23: two models read all of it, he
   reads a stated part, and the site says so, Part B doc §11.1*). **This phase's read is of each page as a page:**
   - the notice is present;
   - the labels are right;
   - the group headings are where they belong;
   - nothing is missing against its records;
   - the questions list prints;
   - nothing a nurse navigator would have to un-say (`planning/06` §11 item 7).

   That is long but bounded, and the check in Delivers 9 makes "nothing missing" mechanical.

7. **Who writes the site's words has a gray zone.** `planning/06` §10 gives him every sentence on the home, story,
   about and help pages, the notice and the section titles. It lets Claude draft the methods page's technical
   descriptions and chart labels. Two kinds of text sit between those lines:
   - **The results page's sentences.** Code fills them in from `planning/06` §5's templates, which are written "in
     substance; wording his".
   - **The fixed strings on every trial card:** "The trial is looking for children who...", "The trial can't include
     children who...", the standing question, and "no explanation is available for this rule". These appear hundreds
     of times.

   Decision 5.

8. **A link preview is a screenshot the site makes itself.** `planning/06` §8.2 rule 3: the notice survives a
   screenshot. A shared link to a trial page shows a preview image and a description in a messaging app. Without one
   it shows the page title alone, with no notice. Horizon Compact built its share cards from the data, with the
   labels inside the image (its Phase 6 decision 6). Its cold-read test, a fresh agent reading the live site as a
   stranger, found one misreading the site caused; that was fixed and re-tested (its Phase 6.5 IMPLEMENTATION doc, step
   8, 2026-11-19). His idea of 2026-12-02 is in `planning/06` §6.2: stick-figure or crayon-style illustration in the
   previews. Decision 6.

9. **NCI's text is committed here, before its policy is re-read.** The definitions at first use are quoted from NCI's
   Dictionary of Cancer Terms with credit (`planning/06` §4.3, decision 5 of `06` §12). The reuse policy was read
   2026-12-02 and is due a re-read in Phase 7 (`planning/09` §4). Phase 5 moved ClinicalTrials.gov's terms ahead of
   the first commit of its text (its decision 3); the same logic applies here, at much lower risk, since the policy has
   already been read once. Decision 7.

10. **Arm 5 may not exist.** If it is cut on 12/28, v1.0 has four setups (`planning/00` §8). The results page must
    show four or five, say plainly that the fifth moved to v1.1 if it did, and show P2 and the teacher's reference
    score only if arm 5 was scored (Phase 4).

11. **Horizon Compact's site took about two weeks of calendar.** Its Phase 6 IMPLEMENTATION doc was approved 2026-11-09
    and Phase 6 closed 11/13. Phase 6.5 was drafted 11/14, its cold read was done 11/19, and v1.0 shipped 11/25. This
    plan gives Phase 6 a share of week 4 (12/28-01/03), with Phase 5 and Phase 7 (`planning/05` §5.1). That is for the
    calendar check to read, not this doc to settle. Finding 1's early start on made-up records is one lever it has.

## Delivers

In two parts, each with its own IMPLEMENTATION doc (decision 1), built locally and deployed once at the close
(decision 3).

**Part A: the shell and the family pages** (needs Phase 5's records; the shell and previews can start earlier)

1. **The design decisions, by previews** (`planning/06` §8.3): three to six throwaway previews per decision, compared
   side by side by him, in a fixed order: **the trial card first**, then the home page, then the story page. The
   previews use made-up records shaped by Phase 5's schema, never deployed, and they test the hard cases:
   - a rule with a group heading;
   - a timing rule;
   - a failed check showing "no explanation is available";
   - a 4,851-character criteria block at phone width.

   His illustration idea is offered in the home page's previews (decision 6).
2. **The data the pages read:** Phase 5's demo records and the snapshot's figures, split so a trial page loads only
   its own records, read as committed and never recomputed in the browser. A build step fails if a record's schema
   version is not the one the site expects.
3. **The pages** (`planning/06` §7), phones first (§8.1):
   - **Home:** what this is, in his words; the stories as the way in; the notice; a quiet link to how it was
     measured. No numbers.
   - **Story pages:** the story, labeled made-up inside its card. The trials in the sample, then the trials set aside
     with their reasons, then "8 of the N recruiting trials that passed these checks" with the link to the full
     search, and each trial's US sites listed. The trials are not ranked and carry no label tally (decision 2).
   - **Trial pages:** title and NCT ID linked to the live record; the snapshot date and the line that the live record
     governs. Then **one card per rule, for every rule the trial has, in the trial's own order** (decision 2). Each
     card holds:
     - the trial's exact words, set as a quotation;
     - inclusion or exclusion in plain words;
     - the group heading, if the trial has one;
     - the label in words (`planning/06` §4.2);
     - the explanation, set as AI-written text with its label (§8.2 rule 2), or "no explanation is available for this
       rule";
     - the question for the care team ("when would this rule be met?" for a timing rule);
     - **the notice, inside the card.**

     At the bottom, the questions gathered in one list, with a print layout.
   - **Where to get help:** the care team first, then NCI's Cancer Information Service and Alex's Lemonade Stand
     Foundation's navigation service, with details checked on each service's own site when the page is built. They are
     re-checked within a week of launch in Phase 7 (`planning/06` §11 item 6).
   - **About:** who built it and why, in his words; the independence line, with no logos (`planning/04` §5.3); and **the
     line saying the stories were drafted with Claude from NCI's patient summaries and checked by him** (Phase 5
     decision 1), in his words.
4. **The notice on every page and inside every card** (`planning/06` §7). Its content is fixed in `06`; Phase 1.5's
   wording is his to keep or rewrite.
5. **Definitions at first use,** quoted from NCI's Dictionary of Cancer Terms and credited (`planning/06` §4.3), for
   `06` §4.3's terms as they appear. The reuse policy is re-read before the first is committed (decision 7).
6. **The link preview** (decision 6): a preview image per page, generated at build time from the data, with the notice
   inside it. The page's description carries the notice too.

**Part B: the results and methods pages, and the checks that make them re-runnable** (needs Phase 3; and Phase 4, or
its cut)

7. **The results page** (`planning/06` §5, §7; `planning/07` §6.3), one click from home, built with the `dataviz`
   skill loaded first (`planning/06` §8.2 rule 5):
   - the four or five setups side by side, each with its accuracy over N, interval and count;
   - the floor beside each setup, plus cost and time per judgment and parse failures by kind;
   - the ruling-out recall and precision, with the line that the benchmark tests this lightly (33 judgments);
   - P1, P3 and, if arm 5 exists, P2, in the wording `planning/07` §7.2 fixes;
   - GPT-4's re-score with the `planning/07` §2.1 caveat;
   - the physicians' own 88.7-90.0% beside every score;
   - every result, whichever way it fell, at the same size.

   Every sentence comes from a `planning/06` §5 template (decision 5), and every number from the committed results
   JSON, never recomputed in the browser. Finding 10 covers four or five setups.
8. **The methods page** (`planning/06` §5, §7; `planning/07` §13): everything needed to re-run each setup. That is:
   - the prompts and their hashes, the split, the exclusion list with reasons, model versions and settings per arm,
     and run counts and the run log;
   - the lock and the tag, and the deviations log;
   - the base arm's export path and the publisher's weights, with arm 5's addendum, training file and adapter asset
     if it exists;
   - the demo's published figures (`planning/07` §12) and the splitter's score.

   It also states every limit in full, above or beside the results it limits, never below them: contamination; the
   arms' different settings; that the physicians labeled with GPT-4's answers in front of them; that the stories are
   Claude-drafted and read by Claude models (Phase 5 finding 1); explanation correctness unmeasured; and no pediatric
   accuracy. "Arm" is defined here, and only used here. The cut list as applied is included, if anything was cut.
9. **The checks** (decision 4):
   - **re-scoring in CI:** the frozen analysis recomputes the results JSON from the committed raw replies and fails on
     any difference;
   - **request reconstruction:** a fresh session given only the public repo and the methods page rebuilds a sample of
     requests per arm, compared byte for byte with the logged ones. It makes no model call;
   - **completeness:** a test that every rule in every judged trial's records is on its page, and that no page shows a
     rule its records lack (`planning/06` §11 item 2).

**Both parts**

10. **The word check over the whole site** (`planning/06` §11 item 1; finding 5). Phase 1.5's check is widened from its
    page and Phase 5's records to every page's own strings. Quoted text is excluded by its markup. "Arm" off the
    methods page and "trial" alone at first mention are tested per page.
11. **Accessibility by construction and by test** (`planning/06` §8.2 rule 4): WCAG AA contrast, real headings,
    labels in words and never by color alone, no red-for-bad or green-for-good. `axe-core` runs on every page type in
    the test suite, as Horizon Compact's did, plus a keyboard pass, a screen-reader pass and a 200% zoom pass on each
    page type, recorded. `prefers-reduced-motion` is respected.
12. **"His words" as a check** (Phase 1.5 finding 6): every reader-facing string of his sits in the copy file, and a
    test fails while any `[his: ...]` placeholder remains.
13. **The cold read** (decision 6): fresh sessions with no access to this repo's history read the built site, each as
    one of `planning/06` §1's readers. Each reports what it concluded about a story's child and each trial. Any
    conclusion that reads as "can join" or "can't join" is a fix, re-tested by a fresh session. The record is
    committed.
14. **His read of every page a visitor can reach** (`planning/04` §3.1; finding 6), against a checklist the
    IMPLEMENTATION doc writes from `planning/06` §11. The pages read and anything fixed are recorded.
15. **The deploy, once, at the close** (decision 3): after items 9-14 pass, by his Vercel CLI command. The response
    still carries `noindex` (Phase 7 removes it), and the page shows the commit it was built from.
16. **The plain-English explanation:** **re-scoring versus re-asking, and what an accessibility check can and cannot
    see.** Why recomputing a number from saved replies proves the arithmetic, why asking again gives a new sample, and
    why an automated checker catches missing labels but never a misleading sentence. With a short check.

## The rules this phase must not break

- **Rule zero** (`CLAUDE.md`, `planning/06` §4.1): no "never" word in the site's own voice; medical wording flagged
  with a neutral alternative.
- **Every rule of every judged trial is shown, always,** in the trial's own words as the splitter cut it
  (`planning/08` H1), and **no page ranks trials or tallies labels for a child** (decision 2).
- **The notice is on every page and inside every trial card** (`planning/06` §7).
- **The trial's words and the AI's words never look alike** (`planning/06` §8.2 rule 2).
- **No number without its interval and its count,** read from committed JSON and never recomputed in the browser
  (`planning/06` §11 item 4).
- **Every sentence of the site's own voice is his** (`planning/06` §10), with the gray zone settled by decision 5.
- **No server, no model call, no visitor tracking:** no cookies, analytics or third-party requests (`planning/02`
  §2.7, §4; Phase 1.5 Delivers 9).
- **No photos of children** (`planning/06` §6.2); illustration only abstract.
- **Nothing reaches the public URL before the close, and `noindex` stays on** (decision 3).
- **Nothing here touches the benchmark's instrument:** the site reads results, never a test patient's note.
- **$0.**

## Explicitly not in this phase

- **New analyses or new figures.** The site shows what the frozen analysis and Phase 5 computed; anything else is
  exploratory and not v1.
- **Any model call,** including to regenerate an explanation found wanting in the page read: such a card shows "no
  explanation is available" until a Phase 5 rebuild, if one is in budget.
- **Phase 7's work:** removing `noindex`; the pre-launch outside review; README, launch post and repo card; the
  project's plain-English write-up; the standing reply for families; the help services re-checked within a week of
  launch; Vercel's free-tier terms; the definition-of-done audit.
- **A guided scroll story, a narrated video, narration of any kind** (*2026-12-24, his: on the family pages; the showcase has the first and a silent film*). Horizon Compact had them; this site's reader is
  not served by motion or sound, and the calendar has no room (decision 6).
- **A Spanish version, a "type your own story" mode, a trial watch.** After v1.0 (`planning/05` §6, `planning/06`
  §12).

## Definition of done

1. **Every page in Delivers 3, 7 and 8 is built** and reads only committed data; the site renders four or five setups
   correctly.
2. **The completeness test passes:** every rule in every judged trial's records is on its page, and nothing else.
3. **Re-scoring runs in CI and matches the committed results exactly;** request reconstruction matched byte for byte on
   its sample, with its record committed.
4. **The word check, `axe-core` and the "his words" test pass in `make check` and CI;** the keyboard, screen-reader and
   zoom passes are recorded.
5. **The cold read's conclusions all fit `planning/06` §2 and §4,** after fixes, with its record committed.
6. **He has read every page a visitor can reach,** against the checklist, with the record committed.
7. **The site is deployed once, complete, with `noindex`,** and the live page shows the commit it was built from.
8. **$0 spent,** by the ledger, and the plain-English explanation exists.

## Prerequisites

- **Phase 1.5:** the `web/` app, its checks in `make check`, the copy file and its placeholder test, the word check,
  and the deploy path.
- **Part A:** Phase 5 closed, its records frozen and every shown explanation read. If ClinicalTrials.gov's terms
  forbid redistribution (Phase 5 risk), the trial pages link to the rule text instead of showing it. That is a redesign
  this phase carries, and the IMPLEMENTATION doc is written after the terms are known.
- **Part B:** Phase 3 closed (the results JSON and raw replies committed); Phase 4 closed or cut on 12/28.
- **His:** every sentence of the site's own voice, including the about page's line on the stories; his choices in the
  previews; the page read; the deploy command.

## Cost

**$0.** No model call. The cold read and request reconstruction run in fresh Claude Code sessions on his plan, not the
project's key. Hosting is Vercel's free tier, whose terms are re-checked in Phase 7.

## Known risks

- **A cropped card or a shared link travels without its page.** The notice is inside every card and every preview
  image (decision 6).
- **Design time balloons.** Previews are a loop with no natural end. The fix is three to six per decision, in a fixed
  order, as Horizon Compact held them.
- **Trial pages are long on a phone.** At 15 to 30 cards, a parent may never reach the questions list. Navigation
  within a page may jump by group heading, but never by label (decision 2).
- **The read is long, over the holidays.** Phase 5's read of the explanations carries most of it. This one is per
  page, not per sentence (finding 6).
- **The calendar** (finding 11). The calendar check settles it; the early start on made-up records is one lever.
- **A late Phase 5 rebuild changes records after the page read.** Any change to the records after the read means a
  re-read of the pages it touches, with the completeness test re-run.

## Decisions for him

Recommendations are Claude's; each decision is his. All seven decided 2026-12-06 (his), as recommended; each keeps its
original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), one phase, two IMPLEMENTATION docs.** *Was:* **One phase or two** (finding 1).
   - (a) **Recommended: one phase, two IMPLEMENTATION docs.** Part A is the shell, previews and family pages. Part B
     is the results and methods pages and the re-run checks. This matches Phases 4 and 5. Each part starts when its
     own prerequisite closes, and the deploy is one event at the end either way.
   - (b) Split into Phase 6 `family-site` and Phase 6.5 `results-and-methods`, as Horizon Compact split its site.
2. **DECIDED 2026-12-06 (his): (a), the trial's own order, no tally.** `planning/06` §7 patched. *Was:* **How a
   trial's cards are ordered, and whether any page counts labels** (finding 2).
   - (a) **Recommended: the trial's own order, and no tally or sort by label on any family page.** Trials on a story
     page appear in a fixed, stated order (by NCT ID) with no label counts. In-page navigation may jump by group
     heading, never by label. A dated patch to `planning/06` §7.
   - (b) A label tally on each trial page and beside each trial on its story page, so a family can see at a glance
     where the open questions are. *Not recommended:* it ranks trials for a child, and it counts one blocking rule the
     same as one easy one.
3. **DECIDED 2026-12-06 (his): (a), one complete deploy at the close.** `planning/06` §8.3 and `planning/05` §5's
   Phase 6 row patched. *Was:* **When the site reaches the public URL** (finding 3).
   - (a) **Recommended: built and previewed locally; the public URL keeps Phase 1.5's page until this phase's close,**
     then one complete deploy after the checks, the cold read and his page read, still `noindex`. Phase 7 removes
     `noindex`. Horizon Compact's practice.
   - (b) Pages deployed as they are built, `noindex` throughout.
4. **DECIDED 2026-12-06 (his): (a), three checks.** `planning/05` §5's Phase 6 row patched; the Phase 1, 1.5 and 3
   docs amended. *Was:* **How "re-run every arm" is shown** (finding 4).
   - (a) **Recommended: three checks.** Re-scoring in CI from the committed raw replies, failing on any difference.
     Request reconstruction by a fresh session, byte for byte, with no model call. The completeness test for the demo.
     The methods page says plainly that re-asking a Claude model gives a new sample, and how to rebuild the local arms
     from the publisher's weights. Horizon Compact's Phase 6 decision 4, plus the demo's check.
   - (b) His read of the methods page only.
5. **DECIDED 2026-12-06 (his): (a).** `planning/06` §10 patched. *Was:* **Who writes the results page's sentences and
   the trial card's fixed strings** (finding 7).
   - (a) **Recommended:** **the results sentences drafted by Claude strictly from `planning/06` §5's templates,** each
     flagged as Claude-drafted, and **approved by him word for word**. **The card's fixed strings are his**, since
     they are the site's voice on the page families read most. Titles and any introductory sentence stay his. The
     methods page's technical descriptions stay Claude-drafted and approved by him (`planning/06` §10). A dated patch
     to `planning/06` §10. Horizon Compact's Phase 6 decision 3.
   - (b) He writes the results sentences too.
6. *Reversed in part 2026-12-24 (his; the amendment at the top): the showcase has a scroll story and a silent film, and the drawings are part of the design.*
   **DECIDED 2026-12-06 (his): (a), the link preview, the cold read, and illustration previews first to cut.**
   `planning/06` §7 patched. *Was:* **The extras** (finding 8).
   - (a) **Recommended: the link-preview image with the notice inside it, and the cold read,** both free and both
     guarding against misreading. **His illustration idea offered in the home page's previews, and first to cut.** No
     guided story, video or narration. A dated patch to `planning/06` §7.
   - (b) The link preview and the cold read only, with no illustration previews.
   - (c) None: the pages as `planning/06` §7 lists them.
7. **DECIDED 2026-12-06 (his): (a), in this phase, before the first definition is committed.** `planning/09` §4
   patched. *Was:* **When NCI's reuse policy is re-read** (finding 9).
   - (a) **Recommended: in this phase, before the first definition is committed,** with the date recorded in
     `docs/DATA-LICENSES.md`. Claude can read the page directly. A dated patch to `planning/09` §4 splits the row: NCI's
     policy moves to Phase 6, while the help services' details stay in Phase 7, within a week of launch.
   - (b) In Phase 7, as planned.

## Amendments this doc made (applied 2026-12-06, on approval)

- **The Phase 1 doc's amendment block** (decision 4): provenance records the SHA-256 of each request exactly as
  sent, over one canonical serialization, and each official request's body is saved beside its raw reply, so a
  reader's rebuilt request can be compared byte for byte.
- **The Phase 1.5 doc's amendment block** (decisions 4 and 5; finding 5): the frozen analysis runs from committed
  files alone through one `make` target that CI can run, and its output is byte-for-byte deterministic; the word
  check's source labels tell the site's own voice from quoted text; the copy file and its placeholder test are built
  to grow to the whole site.
- **The Phase 3 doc** (decision 4): the results JSON is written by that `make` target from the committed replies and
  the pinned label file only, with nothing in it that differs between two runs on the same inputs, so CI can
  re-score it.
- **The Phase 5 doc** (decisions 2 and 4): each demo record carries its rule's position in the trial's criteria as
  the splitter cut them, and the records and the snapshot's figures carry a schema version the site checks.
- **`planning/06` §7, §8.3 and §10; `planning/09` §4; `planning/05` §5's Phase 6 row** (decisions 2, 3, 4, 5, 6 and 7).

## Left for the IMPLEMENTATION docs

Part A: the previews' format and the made-up records they use; the data split and file layout; the component list;
the copy file's keys; the print layout; the preview-image generator; the help services' details as checked; which of
`06` §4.3's terms appear and their NCI entries. Part B: the results page's chart forms through the `dataviz` skill; the
methods page's contents as a ledger of every limit and input, each placed; the re-scoring job and its runtime in CI;
the reconstruction sample and the fresh session's instructions; the completeness test. Both: package and action
versions, checked live; the word check's per-surface rules; the accessibility passes and their record; the cold read's
readers and prompts; his page-read checklist; the deploy steps; the order of his commits.
