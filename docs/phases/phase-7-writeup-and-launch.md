# Phase 7 — Write-up and Launch (v1.0)

> **Scope doc.** Written 2026-12-06, before any Phase 7 work, from `planning/00` §2, §7, §8 and §10, `planning/03` §4
> (line 7) and §4.1, `planning/04` §3.1, §3.4, §3.5, §4.4, §5.1-§5.3 and §6.2, `planning/05` §5 (Phase 7's row) and
> §6, `planning/06` §7, §10 and §11, `planning/08` §6, `planning/09` §4, §6.3 and §10 (Phase 7's row), the scope docs
> for Phases 1-6, and Horizon Compact's Phase 7 scope doc (including its re-scope of 2026-11-22) and its published
> audit (`~/horizon-compact/docs/v1-audit.md`), read 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with all six decisions at the end taken as recommended. Patches applied the same day:
> `planning/05` §5's Phase 7 row and its status line; `planning/06` §10 and its status line; `planning/04` §3.5 and its
> status line; and an amendment to the Phase 2.5 doc (the review script is reusable).
>
> **Patched 2026-12-27 (his):** the outside review asks two more questions, what is missing and how the words read (Delivers item 6).
>
> **Patched 2026-12-27 (his decision to add Phases 6.5 and 6.6):** the outside review also reads the finder, the own-situation box and the privacy page, and tries them with a made-up child; the launch checks gain four; the after-launch plan
> gains the live feature's bill, its key and the finder's upkeep (Delivers 6, 9 and 12); "type your own story" leaves the after-v1 list.
>
> **The ninth and last scope doc of the series.** The calendar check follows. **Written to be re-scoped:** this phase
> starts after every other phase is built, about four weeks from now. Its purpose, its order and its definition of done
> are fixed here. Much of its content cannot be, because it depends on what the benchmark found and what was cut. The
> section **"What is re-scoped when this phase starts"** lists those openings, so the update is a dated amendment, not
> a rewrite. Horizon Compact's Phase 7 ran this way (re-scoped 2026-11-22, the day it started).

## What this phase is for

**v1.0: the project checked by an outsider, said in words, audited against its own promises, and opened to search.**
By now the benchmark has run and the demo is built. The whole site is deployed, complete, with `noindex` (Phase 6
decision 3). This phase does four things:
- has another vendor's model review the finished site, results and README;
- writes what sends people to it (the README, the write-up and the launch post);
- audits v1 against `planning/00` §8, with evidence for every item;
- only then removes `noindex` and tags v1.0.

It also leaves the project in a state that costs nothing to keep and stays honest as its snapshot ages and its models
retire.

**The test of a good Phase 7:** a hiring manager who reads the README's first screen understands what the project
measures and finds the result stated no more strongly than the data allows. A hostile critic who reads the audit
finds every claim backed and every shortfall already admitted. And a parent who arrives from a search engine on any
single page meets the notice before anything else.

## What scoping found

1. **`planning/05`'s Phase 7 row is out of date in two places.**
   - It still lists "ClinicalTrials.gov's current terms read (`01` §3)". Phase 5 decision 3 moved that to before the
     first commit of trial text, and the patch went into `planning/09` §4 only.
   - NCI's reuse policy moved to Phase 6 (its decision 7).

   The row also omits three of this phase's checks, which sit only in `planning/09` §4 and `KNOWN-GAPS.md`: removing
   `noindex`, the help services re-checked within a week of launch, and Vercel's free-tier terms. A correction, patched
   on this doc's approval (no decision needed).

2. **Removing `noindex` changes who arrives, and where.** Until now a reader comes by a link he shared, usually to the
   home page. Once search engines index the site, a parent searching for a trial for a child's cancer can land
   directly on one trial page, and the first thing they see is the search result itself: the page's title and
   description. Phase 6 put the notice inside every card, every preview image and every page description (its
   decision 6). **This phase checks what a search result shows for each page type before `noindex` comes off**, and
   that check, with the help services' re-check and the outside review's fixes, gates the removal.

3. **The outside review cannot afford to read everything, and the family pages are most of the text.** *Estimated, not
   measured:* up to 32 trial pages at 15 to 30 rules each, each rule with its quoted text and explanation, is on the
   order of 100,000 words. That is before the results, methods, README and audit. Line 7 has at most $1.25 for both of
   the project's outside reviews, and Phase 2.5's takes up to $0.25 of it (`planning/03` §4). So the pre-launch review
   has at least $1.00, from **his own OpenRouter balance** (about $2.49 when last recorded on 2026-12-02, before
   Phase 2.5's review; re-read at the phase's start). The `planning/08` review came back empty and cost $0.97, because
   the model's reasoning used up its whole token budget (`planning/08` §6). So the reasoning budget is set separately
   from the answer's and a test call goes first. Phase 2.5 builds the script with both rules. Decision 3.

4. **A GitHub issue is public, and a parent may post their child's medical details in one.** `planning/04` §3.5
   expects families to write "by email, LinkedIn or a GitHub issue". An email or a LinkedIn message is private; an issue
   on this public repo is not, and is indexed. A parent describing their child's diagnosis and treatment in an issue
   would put a real child's details where this project promised none would appear (`planning/04` §3.6). Decision 5.

5. **The README's numbers can be tested; its claims go stale silently.** Horizon Compact tied every README number to
   the published data with a test, and its claims to audit items (its Phase 7 decision 3, from Musical Mycelium, where
   a later phase falsified five README claims at once). Decision 4.

6. **The snapshot ages after launch, and the reader is a parent.** The demo shows trials as they stood on one date.
   Every trial page shows that date, links the live record and says the live record governs (`planning/04` §3.4).
   But six months on, many of the sampled trials may have closed or changed their rules. A parent who reads a closed
   trial's rules closely is spending hope on nothing. A rebuild is paid work after v1 (`planning/05` §6: anything after
   v1.0 is his cash). The alternative, an "archived" notice, is free. Neither choice exists yet. Decision 6.

7. **The models will retire, and the project's accounts outlive it.**
   - **Models:** Claude 5.5's retirement dates are checked live at the phase's start. The results page names each
     model and its run dates, and a dated line is added when one retires. This is Horizon Compact's finding 6.
   - **Accounts:** the project's Anthropic key, its workspace's balance, and a prepaid RunPod balance if Phase 4 used
     one each need an end. Horizon Compact keeps a dated checklist for its own (dev key by 2027-01-02). Decision 6.

8. **Who writes each piece needs settling piece by piece.** `CLAUDE.md` and `planning/06` §10 make the README, launch
   post, repo card and standing reply his. Claude interviews, outlines and critiques, and drafts only when he asks on
   that pass. He has asked once already (the stories, Phase 5 decision 1). `planning/06` §10 does not place the
   project-level plain-English write-up (`planning/04` §6.2), which Horizon Compact had Claude draft and him review.
   Decision 1.

9. **The order of release decides what a launch post can promise.** Horizon Compact posted last, so the post could
   link the audit and cite nothing it marked partial (its Phase 7 decision 2). Here the order also has to fit the
   outside review and the `noindex` gate (finding 2). Decision 2.

10. **Horizon Compact's Phase 7 took about a week to the tag and eight days to the post.** Re-scoped 11/22, tagged
    v1.0 11/25, posted 11/30. This plan gives Phase 7 the end of week 4 (to about 2027-01-03), shared with Phases 5
    and 6. The target 2027-01-03 is a Sunday; the tag and the post need not be the same day, and the post's timing is
    his. For the calendar check.

## Delivers

In order (decision 2).

1. **The re-scope** (the section below): a dated amendment answering each opening from the repo, approved before the
   IMPLEMENTATION doc.
2. **The README** (`planning/06` §7, §10; decision 1). It leads with what the project is for (`planning/06` §2) and
   reaches the measurement in its second paragraph. It covers:
   - the name's story told right (`planning/00` §2: the 1858 booklet, never "her coxcomb" as the chart);
   - what is new and only that (`planning/04` §5.2): cost and time per judgment, a free model on a laptop as a scored
     setup, distillation into it, and the family layer with checked quotes and measured reading level;
   - the results in `planning/06` §5's wording, with intervals and counts, each failed comparison stated as plainly as
     a passed one (`planning/00` §4, principle 6);
   - what it is not (`planning/00` §7);
   - links to the site, the methods page, the lock and tag, and the audit;
   - the limits.

   **Every number is tied to the published data by a test, and every claim cites an audit item** (decision 4). The
   Salk field trial is a candidate opening (`planning/00` §2), his to take or leave.
3. **The project-level plain-English write-up** (`planning/04` §6.2; decision 1), for a reader who will not open the
   methods page: what was asked, what was built, what was found, what it does not show. It gathers the phases' short
   explanations into one, with a short check of its own. Its last step is a cold walkthrough: he explains the pipeline
   end to end and Claude asks what a skeptical engineer would.
4. **The definition-of-done audit** (`planning/00` §8, `planning/05` §5): every item in `planning/00` §8 and every
   phase's definition of done, each marked met, partial or not met, with its evidence (a commit, a file, a run ID, a
   URL). Partial passes are marked partial. It is published in the repo as `docs/v1-audit.md`, as Horizon Compact's was,
   and **re-verified on a sample by a fresh session** with no working history: at least ten items, including every one
   the README leans on (Horizon Compact's Phase 7 decision 4).
5. **The final cost record:** the ledger's total against the $30, by provider; the Anthropic balance read from the
   dashboard; RunPod's and OpenRouter's balances. It goes on the methods page and in the audit, with any line that went
   over its cap named.
6. **The pre-launch outside review** (`planning/05` Phase 7; decision 3): another vendor's model, chosen at the
   phase's start (`planning/09` §6.3), reads the README, the write-up, the audit, the results and methods pages, the
   home, story, about and help pages, and a seeded sample of trial pages (*2026-12-27:* and the finder, the own-situation box with its result for a made-up child, and the privacy page). It is asked ~~two~~ four things:
   - *patched 2026-12-27 (his), and asked first, before the model is told what the site is for:* **what is this site for, who is it for, what would you do first, and what did you look for and not find?** He found that home never says how to use
     the site, which questions about its sentences would likely have missed;
   - what a parent could misread as a verdict about a child;
   - what claim is larger than its evidence;
   - *patched 2026-12-27 (his idea):* **what sounds stiff, machine-written, confusing or cold to a parent or a nurse.** The model points at lines and says why; it does not rewrite them. The stories are frozen, so
     a finding there can change only how a page shows a sentence, never a fact. It does not make the site "checked by a doctor". All in one sitting, for his sake.
     *2027-01-02:* stiff sentences get a free read first, in Phase 6 (Part B IMPLEMENTATION doc §11.5), so that this one can spend itself on what goes deeper.

   *For the choice of model at the phase's start (2026-12-27, Claude's recommendation, not decided):* two models from two companies, GPT-6.2 Sol ($2/$10 a million) and Gemini 4 Neon ($3/$15), about $0.50 together and $0.75
   at worst for about 35,000 tokens in. Line 7 has $0.59 left, so two need a small raise, his; OpenRouter had about $0.25 on 2026-12-23. Prices are read live again then.

   Run through Phase 2.5's script: test call first, the reasoning budget split, the worst case printed before it
   sends, and his typed yes. The brief, the raw reply and a resolution for each finding are committed, as
   `planning/08a` and `08b` were. **Every finding is verified by Claude against the repo, then fixed or answered in
   writing**; his re-read covers every page a fix touched.
7. **The repo card re-read** against the results and the README (`planning/06` §7: it leads with what the project
   measures); any change is his.
8. **The standing reply for families** (`planning/04` §3.5), in his words, pointing to the care team and the two help
   services. Kept in the repo so it is the same every time. Plus the GitHub issue set-up (decision 5).
9. **The launch checks, then `noindex` off** (finding 2):
   - the help services' numbers, hours and links re-checked on each service's own site within a week of launch
     (`planning/06` §11 item 6);
   - Vercel's free-tier terms read (`planning/04` §4.4);
   - the search-result check: each page type's title and description as a search engine would show them, with the
     notice present;
   - the outside review's findings all resolved;
   - *added 2026-12-27, for Phases 6.5 and 6.6:* Anthropic's Usage Policy and retention page read again that day (*2026-12-31:* and its "Rate limits" page, for how it words a workspace's maximum, which the function knows by its first words); the live workspace's monthly maximum and every limit seen to hold; *2026-12-31:* the public site's own key made in the workspace `nightingale-live`, for Production only, and the preview's key deleted; the Console's Logs page looked at again, to see that it still shows no text; 988's page and 911.gov read again (911.gov by him, it refuses automated readers); the off switch tried; *2026-12-30:* Vercel's terms read again, and its setting for training AI on this account's data seen to be off; the finder
     tried for every cancer on its list. *Patched 2026-12-28:* that is `make finder-live`, its counts set against the last run. Every finder trial is also re-read that week (*2026-12-29:* the same command does it), the ones whose rules changed are counted and published (*2027-01-02:* on `/methods/site/`, "How fast it wears out"; the same page names the box's $3 a month, so the public workspace must have it), and line 8's $0.50 held for it refreshes what it can.

   Then one deploy removes `noindex` by his command, and the live response is checked.
10. **The v1.0 tag and a GitHub release,** created by him (Claude never runs `git tag`). If arm 5 was cut, the release
    notes say v1.1 carries it.
11. **The launch post** (`planning/06` §7, §10; decision 1), last (decision 2). It is held to the same claim rules as
    the site (`planning/06` §5, §4.1): no "eligible", no "matches", no "as accurate as a doctor", and no result beyond its
    interval. How many posts, and when, is his, set at the re-scope.
12. **The after-launch plan** (decision 6): dated reminders in `KNOWN-GAPS.md` for the snapshot's age, the models'
    retirement, the project key and the provider balances; and the after-v1 list (`planning/05` §6) confirmed, each
    item still needing its own budget and his yes before its scope doc. *Added 2026-12-27:* a monthly look at the live feature's bill, and what happens to it after the first month; how many of the finder's trials have lost their plain words, and
    whether to pay for a rebuild.

## The rules this phase must not break

- **Rule zero** (`CLAUDE.md`, `planning/06` §4.1): the README, the write-up, the post and the standing reply are held
  to the same words as the site. Medical wording is flagged with a neutral alternative.
- **Every result, in every surface, fits `planning/06` §5's claims, with its interval and count;** a result that went
  against what was hoped is stated at the same size (`planning/00` §4, principle 6). The project measures; it does not
  argue.
- **Nothing is claimed that the audit does not back.**
- **Public prose follows decision 1, piece by piece,** and every Claude-drafted line bound for a surface a reader would
  take as his is flagged when handed over (the watermark note, `planning/06` §10).
- **No paid call without the runner's checks and his typed yes;** the outside review stays inside line 7, and the
  project's total stays at or under $30.
- **`noindex` comes off only after every launch check passes** (Delivers 9).
- **No real child's details anywhere the project controls** (`planning/04` §3.6; decision 5).
- **Claude never runs `git commit`, `git push` or `git tag`.**

## Explicitly not in this phase

- **Any new run, analysis, demo build or page.** v1 is what Phases 1-6 produced. A fix the outside review requires is
  made to what exists; an issue that needs a new run is stated as a limit and moved to the after-v1 list.
- **Any after-v1 item** (`planning/05` §6): arm 5 if cut (v1.1), more conditions, a second student size, ~~"type your own
  story"~~ (*Phase 6.6, 2026-12-27*), a trial watch. Each needs its own budget and his yes first.
- **Paid promotion of any kind.**
- **His profile, résumé or portfolio pages.** His, outside this repo.

## Definition of done

1. **The outside review ran inside its cap,** after a test call, with its brief, raw reply and a resolution for every
   finding committed.
2. **The README is in the repo,** every number tied to the published data by a test that `make check` runs, every
   claim citing an audit item (decision 4).
3. **The audit is published,** every item marked met, partial or not met with its evidence, and its sample re-verified
   by a fresh session.
4. **The final cost record is on the methods page and in the audit,** with the total at or under $30.
5. **The launch checks passed and `noindex` is off,** with the live response checked (Delivers 9).
6. **The v1.0 tag and release exist** (his).
7. **The launch post is published, or he has set its date** (his), and it passed the same word and claim checks.
8. **The standing reply, the issue set-up and the after-launch reminders are in place** (decisions 5 and 6).
9. **`make check` and CI are green,** and the plain-English write-up exists, its walkthrough done.

## Prerequisites

- **Phase 6 closed:** the whole site deployed once, complete, `noindex` (its decision 3).
- **Phases 3, 5 and 6 closed; Phase 4 closed or cut** by its 12/28 rule.
- **Phase 2.5's review script**, reusable here (an amendment to that doc, on this doc's approval).
- **His:** the README, post, repo card and standing reply under decision 1; his OpenRouter balance for the review; the
  deploy that removes `noindex`; the tag and release; the post.

## Cost

**At most what is left of line 7: $1.25 less Phase 2.5's review, so at least $1.00** (`planning/03` §4), for the
outside review, from his OpenRouter balance and counted in the ledger. Everything else is $0: the fresh-session audit
check runs on his plan, not the project's key, and hosting stays on Vercel's free tier.

## Known risks

- **The outside review comes back empty or cut off,** as `planning/08`'s did. The test call and the split reasoning
  budget exist for this. A failed review is retried once inside the cap; if the cap is gone, it is recorded as not
  done, and the audit marks that line partial.
- **The review finds something that needs a new run.** It is stated as a limit and moved to the after-v1 list, not
  fixed with an unplanned paid call.
- **A parent writes anyway, by email or LinkedIn, about a real child.** The standing reply answers kindly and points to
  the people whose job it is. He never advises on a child (`planning/04` §3.5).
- **The post overclaims under the pressure of a launch.** It is checked by the same word list and claim templates as
  the site, and it goes out last, after the audit.
- **The calendar** (finding 10). The post's date is his and can follow the tag; the tag can follow the target by
  days without changing what v1.0 is.

## What is re-scoped when this phase starts

Expected to change, by a dated amendment to this doc before its IMPLEMENTATION doc:

- **What the results say,** which sets the README's lead result and the post's one sentence, in `planning/06` §5's
  wording, whichever way they fell.
- **What was cut** (`planning/05` §5.3): arm 5, a story, a second demo build, the extra Haiku runs; and how the README,
  the audit and the release notes say so.
- **The reviewer model,** its live price, its reasoning-budget parameter, and his OpenRouter balance.
- **The models' retirement dates,** read live on Anthropic's deprecations page.
- **What the site shipped** in Phase 6 (the link previews, the illustration), and which images the README can use.
- **The launch timing and the number of posts,** his.

## Decisions for him

Recommendations are Claude's; each decision is his. All six decided 2026-12-06 (his), as recommended; each keeps its
original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), by piece.** `planning/06` §10 patched. *Was:* **How each piece of public prose is
   produced** (finding 8).
   - (a) **Recommended: by piece.**
     - **The README, the launch post, the repo card and the standing reply:** his words. Claude interviews, outlines
       and critiques line by line, and drafts a piece only if he asks on that pass, flagged.
     - **The plain-English write-up and the release notes:** Claude drafts and he reviews, like the phase docs. The
       write-up says at its top, in his words, that it was drafted with Claude (as `planning/README`'s disclosure
       line does).
     - **The audit:** Claude drafts and he reviews. It is a record, not prose a reader takes as his.

     A dated patch to `planning/06` §10.
   - (b) Claude drafts every piece and he edits each, as he chose for the stories.
   - (c) Every public piece in his own words, the write-up included.
2. **DECIDED 2026-12-06 (his): (a), the launch post last.** *Was:* **The order of release** (finding 9).
   - (a) **Recommended:**
     1. the README, the write-up and the audit;
     2. the outside review over all of them and the site;
     3. the fixes, his re-read of what changed, and the audit's fresh-session check;
     4. the launch checks, then `noindex` off;
     5. the v1.0 tag and release;
     6. **the launch post last.**

     The review reads what will actually ship, and the post links an audit that is already true.
   - (b) The review first, on the site alone, then the README and the audit; quicker to start, but the README goes out
     without an outside read.
3. **DECIDED 2026-12-06 (his): (a), the own-voice pages in full and a seeded sample of trial pages.** *Was:* **What
   the outside review reads, inside its cap** (finding 3).
   - (a) **Recommended:** **the README, the write-up, the audit, the results and methods pages, and the home, story,
     about and help pages in full, plus a seeded sample of trial pages** (at least one per story, the seed recorded).
     The brief asks two things: what a parent could misread as a verdict, and what claim is larger than its evidence.
     The sample's size is set from the live price so the worst case fits the cap.
   - (b) Everything, every trial page included, with a cheaper model so it fits. *Not recommended:* a weaker reader of
     the pages where a misreading costs most.
4. **DECIDED 2026-12-06 (his): (a), numbers tied to the data, claims tied to the audit.** *Was:* **How the README
   stays true** (finding 5).
   - (a) **Recommended: numbers tied to the data, claims tied to the audit.** Every README number sits between markers
     that a test checks against the published results JSON, run by `make check`. Every claim that is not a number cites
     an audit item, and the audit is re-read against the README at every later change. This is Horizon Compact's
     Phase 7 decision 3.
   - (b) A careful read before launch, no test.
5. **DECIDED 2026-12-06 (his): (a), issues behind a form.** `planning/04` §3.5 patched. *Was:* **Where a family's
   message can land** (finding 4).
   - (a) **Recommended: issues stay open for technical reports, behind a form.** The form's first line asks people not
     to post any child's medical details and links the help page. Blank issues are turned off (*the GitHub setting is
     checked live in the IMPLEMENTATION doc*). The site lists no contact form. Any issue that does describe a child is
     answered with the standing reply, and then the child's details are removed from it. Families who write privately get the standing reply.
   - (b) Issues turned off entirely; technical readers use another channel.
6. **DECIDED 2026-12-06 (his): (a), dated reminders now.** *Was:* **What happens after launch** (findings 6 and 7).
   - (a) **Recommended: dated reminders now, in `KNOWN-GAPS.md`, each with its action.**
     - **Six months after the snapshot's date:** he chooses between a rebuild (paid, after-v1, its own budget and his
       yes) and an "archived" notice on every story and trial page, free, by one deploy. If he has not chosen, the
       notice goes up.
     - **Models:** a dated line on the results page when a model's retirement is announced.
     - **The project's Anthropic key:** revoked after v1.0's last paid call, unless v1.1 is planned with a paid call
       of its own.
     - **RunPod and OpenRouter balances:** recorded at close.
   - (b) Decide each when it arrives.

## Patches and amendments this doc made (applied 2026-12-06, on approval)

- **`planning/05` §5's Phase 7 row** (finding 1): ClinicalTrials.gov's terms removed (Phase 5) and NCI's policy noted
  as Phase 6's; `noindex`, the help re-check and Vercel's terms named; the status line notes it.
- **`planning/06` §10** (decision 1), and **`planning/04` §3.5** (decision 5: the issue form; an issue about a child is
  answered and the child's details removed).
- **The Phase 2.5 doc's amendment block:** the review script takes its brief, inputs and cap as parameters, so Phase 7
  reuses it unchanged.

## Left for the IMPLEMENTATION doc

The README's outline and its marker scheme; the write-up's outline and its check; the audit's format and the fresh
session's sample; the review's brief, input list, sample seed, model, price and reasoning budget; the search-result
check's method; the issue form's text (his) and the setting; the standing reply (his); the reminders' dates; the
release notes; the order of his commits and of the steps on launch day.
