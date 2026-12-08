# Phase 1.5 — Score and Publish (v0.1.5)

> **Scope doc.** Written 2026-12-06, the day Phase 1 split (`docs/phases/phase-1-walking-skeleton.md`, decision 1),
> from that doc's Part B and its decisions 6 and 8; `planning/05` §1, §4.3 and §5 (Phase 1's row); `planning/02`
> §2.4, §2.7 and §3; `planning/06` §4.1, §5, §7, §8 and §11; `planning/07` §1, §2.1, §4, §6.3, §6.4 and §7.1;
> `planning/04` §3.1 and §5.3; and Horizon Compact's Phase 1.5 scope and IMPLEMENTATION docs, its `web/` folder,
> Makefile and CI, read 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with both decisions at the end taken as recommended. Two more were made on the Phase 1
> doc before the split (2026-12-06, his): **how CI gets the label file** (that doc's decision 6) and **how the first public
> page is shown** (its decision 8). They are built here and not re-opened.
>
> **Amended 2026-12-06, after the Phase 2 and 2.5 scope docs (no decision here changes).** What those phases need
> from this one's code, written in now so its build does not have to be redone:
> 1. **The label reader, the code that applies the exclusion list (and, from Phase 2, the alignment map), the scorer
>    and the interval code are the instrument,** kept in their own modules apart from the page and the `make` targets,
>    so Phase 2.5's lock can hash exactly them (Phase 2.5 decision 2).
> 2. **The label reader serves the scoring path only,** which never loads a patient note (Delivers 1). Phase 2's
>    label-blind alignment tool reads the criterion-text columns and never a label; its test-set builder reads the
>    numbered notes (Phase 2 decisions 2 and 3). Three narrow readers, each with a test that it reads only its own
>    columns.
> 3. **The exclusion list's format carries a reason and a source for each row,** so Phase 2's second version adds the
>    alignment review's exclusions without a format change.
>
> **Amended 2026-12-06 (his, Phase 3 scope doc decision 1): the whole analysis is built here, before the tag.**
> `planning/07` §14 freezes the analysis at the lock, and this doc had left most of §6.3 to Phase 3, after the tag, where
> the lock could not reach it. Delivers 3, 4 and 6, the definition of done (items 1-3) and "not in this phase" are
> amended in place, each marked. Still $0 and offline; every figure with a known answer on GPT-4's file is proved
> against it, and the rest on constructed arms.
>
> **Amended 2026-12-06, after the Phase 5 scope doc (no decision here changes):** the word check (decision 2) is
> built as a reusable check over any text with a source label, not only over the page's copy file, because Phase 5
> runs it over every story and explanation as a record check (Phase 5 decision 4).
>
> **Amended 2026-12-06, after the Phase 6 scope doc (no decision here changes):** what Phase 6 needs from this phase's
> code, written in now so its build does not have to be redone:
> 1. **The frozen analysis runs from committed files alone, through one `make` target CI can run,** and its output is
>    **byte-for-byte deterministic** on the same inputs (the seeded bootstrap, stable key order, no run timestamps in
>    the JSON), so Phase 6's re-scoring check can recompute the results JSON in CI and fail on any difference (Phase 6
>    decision 4). Its runtime in CI is measured here.
> 2. **The word check's source labels tell the site's own voice from quoted text** (a trial's rule, an NCI
>    definition), so Phase 6 can run it over the whole site and skip what is quoted (Phase 6 finding 5).
> 3. **The copy file and its placeholder test are built to grow to the whole site,** keyed by page, not only this
>    page's strings (Phase 6 Delivers 12).
>
> **Amended 2026-12-08 (his, IMPLEMENTATION doc decision D3): Delivers 7 no longer puts "the commit that scored it" in
> the page's JSON.** A committed file cannot hold its own commit, and CI's byte-for-byte comparison would fail on every
> later commit. The JSON holds the SHA-256 of each instrument file its figures come from, and of the label file and the
> exclusion list; the page shows the commit it was built from. Traceability is kept, and a stale file still fails CI.
>
> **Phase 1.5 is the scoring and publishing half of `planning/05`'s Phase 1.** Both halves are done before Phase 2's
> code starts. Its IMPLEMENTATION doc is written and approved immediately before it is built.

## What this phase is for

The other half of the walking skeleton (`planning/05` §1): **the real scorer reproducing GPT-4's 0.873 from NIH's saved
answers, run in CI, and one page of the real site on Vercel showing that re-scored number.** With Phase 1, every
component of the measurement exists end to end: request, reply, parse (Phase 1); score, interval, page (here).
Alignment, which joins a parsed reply to its labeled judgment, is Phase 2's.

**The test of a good Phase 1.5:** the scorer has been tried against every answer the planning docs already measured,
and matched them; the number on the public page can be traced to the pinned label file and the commit that scored
it; and nothing a worried parent could find on that page reads as advice, a verdict or a promise.

**Nothing here is a result either.** The one number is NIH's own, published in 2024 and re-scored. No arm's reply is
read, scored or shown (`planning/05` §1, §4.3).

## What scoping found

1. **This phase does not depend on Phase 1.** The scorer takes one prediction per labeled judgment (a label, or a
   failure kind), not raw text, so its tests build their predictions directly, and the 0.873 check reads GPT-4's
   labels from the label file. Nothing here needs the backends, the parser or the runner. **The calendar check can
   build it before Phase 1, after it, or between Phase 1's waits** (a Batch reply can take up to 24 hours).
   Horizon Compact's Phase 1.5 depended on its Phase 1's output; this one does not.

2. **The interval's 2026-12-02 measurement left no script.** `planning/07` §7.1 records GPT-4's interval as 0.834 to
   0.907, measured with 10,000 re-draws of patients and seed `20261202`. A search of the planning folder and
   `job-search-headquarters` (2026-12-06) found no code that produced it, so an exact match is not promised: a
   different implementation draws different samples from the same seed. **The check is a tolerance, set before the
   code is run.** If the code misses it, the cause is found and recorded; the seed and the code are never adjusted
   until the figure agrees. Once built, this code's figure is the reference, with the planning figure kept beside
   it.

3. **The page must carry the interval and the count, not the number alone.** `planning/06` §11 item 4: "Every number
   fits a §5 template, with its interval and its count", and §5's template is "agreed with the physicians' consensus
   [X]% of the time ([interval])", on "written case descriptions of adult patients". So the interval code reaches the
   public from the first page, and the page states the count (886 of 1,015) and who the patients were. The 0.873 is
   re-scored from NIH's file, so the same caveat `planning/07` §2.1 requires beside any GPT-4 figure goes beside it:
   the physicians labeled with GPT-4's answers in front of them.

4. **`06` already allows this one page, and its home-page rules apply later.** `planning/06` §8.3: "Nothing beyond the
   skeleton's single page before" Phase 6. Its §7 home page ("no numbers on the home page") is Phase 6's page, which
   replaces this one; the number then moves to the results and methods pages. Until then the skeleton's page sits at
   the site's root and says plainly what it is: a build in progress.

5. **Half of `06`'s notice does not apply yet.** `planning/06` §7 fixes the notice's content: information to discuss
   with the care team, not advice or a decision; the stories are made up; the explanations were written by an AI model
   and not checked by a doctor; not tested on children's records. This page has no stories and no explanations, so it
   carries the parts that apply, plus the independence line (`planning/04` §5.3, `planning/06` §7: not affiliated with
   or endorsed by NIH, and no logos), and NIH's citation, which the license asks for (`docs/DATA-LICENSES.md`). **The
   notice's wording is his** (`planning/06` §7), so its first public wording is written here, earlier than `06` planned.
   Phase 6 can keep it or rewrite it.

6. **Horizon Compact made "his words" a check, not a promise.** Its page kept every reader-facing string in one file,
   with a placeholder (`[his: ...]`) for each sentence of his, and one test that failed while any placeholder remained
   (`horizon-compact/Makefile`, `web-check`, read 2026-12-06). It also set `noindex` by both a response header and a
   meta tag (its Phase 1.5 IMPLEMENTATION doc, decision 3), and checked the built files. Both carry over: the page cannot pass `make check` until he has
   written every sentence, and it cannot be built without `noindex`.

7. **The first public page goes up before `06`'s word check exists.** `planning/06` §11 item 1 proposes a check in
   code that no word from §4.1's "never" column (eligible, qualifies, matches you with trials, cure, breakthrough,
   promising, battle words, "as accurate as a doctor", "arm" on a family page, "trial" alone at first mention) appears
   in the site's own voice. `planning/09` §10 puts it in Phase 6, but this page is public from this phase. Decision 2.

8. **The Vercel project is not linked to GitHub.** Phase 0 claimed `nightingale-coxcomb.vercel.app` by deploying a
   placeholder with the Vercel CLI from a folder outside the repo (Phase 0 IMPLEMENTATION doc, step 10). Horizon
   Compact chose CLI deploys by hand over Git integration (its Phase 1.5 IMPLEMENTATION doc, decision 4, 2026-11-04: no third-party app
   on the repository, no Vercel checks on commits, and a deploy happens only when he means one). Decision 1.

## Delivers

In build order.

1. **The label reader:** reads the pinned label file (`planning/01` §1), and only the columns the scorer needs: the
   judgment's ID, patient, trial, rule type, the consensus label and GPT-4's label (*amended 2026-12-06, Phase 3
   decision 1:* and the physicians' and GPT-4's evidence sentence IDs, for the descriptive evidence figures). **It
   never loads the patient notes,** so the scoring path cannot hand a test patient's text to anything. A parquet library arrives with it; the
   project was standard library only until Phase 1.
2. **The exclusion list, first version:** `planning/07` §4's two rule exclusions (`annotation_id` 883 and 886), as a
   versioned data file the scorer reads. Phase 2 adds the alignment review's exclusions to the next version, and the
   tag freezes it (`planning/07` §14).
3. **The scorer** (`planning/02` §2.4, `planning/05` §4.3): a pure function from one prediction per labeled judgment
   to accuracy over N, with every failure counted as wrong and by kind (`planning/07` §6.1, "refused" included), and
   accuracy on inclusion and on exclusion rules. *Amended 2026-12-06 (Phase 3 decision 1):* **and the rest of the
   analysis**, so the lock freezes all of it: accuracy among parsed answers only; the failure rate by kind; a
   confusion matrix per rule type; recall of "not enough information"; the ruling-out recall and precision on the 33
   (`planning/07` §6.3), each with its interval; the jointly parsed accuracy for each primary pair; the
   evidence-sentence precision and recall, descriptive only (§2.1), which means the label reader also reads the two
   evidence columns, still never a note; cost per judgment at the Batch and standard price, and time per judgment and
   per call, from the replies' recorded usage and timing (§8); the memorization probe's match rule, ten or more words
   in a row (§11); and **the results JSON for arms**, its schema versioned, written by the frozen code so Phase 3 only
   runs it.
4. **The known-answer checks, in CI:** GPT-4's saved labels score **886 of 1,015 = 0.873**, **0.899 on the 356
   inclusion rules and 0.859 on the 659 exclusion rules** (`planning/07` §1, all three matching the paper). The
   scorer also reports GPT-4's re-score on 1,013, after the two exclusions, as the number later results sit beside.
   *Amended 2026-12-06 (Phase 3 decision 1):* also **GPT-4's ruling-out recall, 28 of 33** (`planning/07` §6.3),
   **its ruling-out precision**, recorded in `07` as 28 of 42 from the outside review's reasoning and confirmed or
   corrected here, **and evidence precision 1.000 on the 405 rows with evidence** (§2.1). A figure that does not
   match its planning value is investigated and recorded, never tuned to match.
5. **The scorer's own tests** (`planning/07` §6.4 items 1, 2, 3 and 5; item 4 is the parser's, Phase 1): an arm that
   answers nothing scores 0 with every failure counted by kind; the constant-per-type script scores exactly the floor,
   656 of 1,013; copying the consensus scores 1.000, and copying GPT-4 gives GPT-4's re-score; the paired bootstrap of
   two identical arms gives exactly 0 with a zero-width interval.
6. **The interval code** (`planning/07` §7.1): 10,000 re-draws of the 53 patients with replacement, seed `20261202`,
   percentile interval, and its paired form. It reproduces GPT-4's 0.834 to 0.907 within a tolerance set before it
   runs (finding 2). *Amended 2026-12-06 (Phase 3 decision 1):* **and the comparisons `planning/07` §7.2 fixes**: P1,
   P2 and P3 at 98.3% with the wording each result earns ("distinguishable on this benchmark" or "not
   distinguishable on this benchmark"), the secondary comparisons at 95%, each comparison with GPT-4 carrying §2.1's
   caveat, and the smallest-detectable-difference estimate from a measured disagreement rate, all tested on
   constructed arms whose differences are known.
7. **The page's data:** one small JSON file, with a schema version, written by a `make` target from the scorer: the
   re-score, its count and interval, the published figure beside it, the label file's revision and SHA-256, and the
   commit that scored it. **Committed, and CI re-computes it and fails if the committed file differs**, so the public
   number can never drift from the code that made it (`planning/05` §4.3).
8. **CI gets the label file** (Phase 1 doc, decision 6): the existing fetch, for that one 176 KB file only, its
   checksum checked, cached by GitHub Actions and keyed on the manifest.
9. **The page** (`planning/02` §2.7): Vite, React and TypeScript in `web/` (reserved at the root since Phase 0), plain
   and unstyled beyond legibility, since the visual design is Phase 6's (`planning/06` §8.3). It shows, in his words
   (Phase 1 doc, decision 8):
   - what this is: a build in progress of an independent project;
   - the re-scored figure in `planning/06` §5's form: GPT-4, as NIH published it, agreed with the physicians'
     consensus on 886 of 1,015 judgments, 87.3% (its interval), on written case descriptions of adult patients;
   - `planning/07` §2.1's caveat beside it;
   - the notice, as far as it applies (finding 5), and the independence line;
   - NIH's citation, a link to the repo, and the commit the page was built from.

   Every sentence of his sits in one copy file as a placeholder until he writes it, and **a test fails while any
   placeholder remains** (finding 6). `noindex` by meta tag and response header, checked in the built files (decision
   8). WCAG AA by construction (`planning/06` §8.2), checked with an automated accessibility test as Horizon Compact's
   page was. **The word check** over the page's own text, as decision 2 sets. No analytics, no cookies, no fonts or
   scripts from other sites.
10. **The site's checks in `make check` and CI** (`planning/02` §3): format, strict TypeScript, the tests, and the
    production build, through one `make web-check` target, as Horizon Compact's. Node 22 in CI, from `web/`'s lock
    file. Nothing new at the root: everything the site needs lives in `web/`.
11. **The deploy** (decision 1): the existing Vercel project serves the page, the placeholder is gone, and the live
    response carries `noindex`.
12. **The plain-English explanation** (the phase's third layer, `planning/05` §5): **how a score is checked**:
    re-scoring a published number to prove the arithmetic, what the floor is for, and why the interval re-draws
    patients rather than judgments. With a short check. The bootstrap is new to him (`CLAUDE.md`, teach by building).

## The rules this phase must not break

- **No arm's reply is read, scored or shown.** The scorer is proved on GPT-4's saved labels and on constructed
  predictions only (`planning/05` §2).
- **The scoring path never loads a patient note** (Delivers 1). Reading the test set's labels and GPT-4's answers is
  allowed (`planning/05` §2); its patients' text is not needed, so it is not read.
- **Every sentence a reader sees is his** (Phase 1 doc, decision 8; `CLAUDE.md`). Claude builds the page and its
  numbers, flags medical wording with a neutral alternative, and drafts nothing a reader would take as his.
- **Nothing reaches the public URL without `noindex`, the notice, and his typed command** (decision 1).
- **No number without its interval and its count** (`planning/06` §11 item 4).
- **$0.** No model call.

## Explicitly not in this phase

- **The run path:** backends, raw replies, the runner, the parser. Phase 1.
- **Alignment, and scoring any arm.** Phases 2 and 3.
- **Running any of the analysis on an arm.** Phase 3. *(Amended 2026-12-06, Phase 3 decision 1: this line said the
  rest of §6.3, the results JSON for arms, the paired comparisons and the smallest detectable difference were Phase
  3's; they are built here and frozen by the lock, and Phase 3 only runs them.)*
- **`planning/06`'s site:** the home page, stories, trial cards, the results, methods, help and about pages, the
  visual design and its previews, and the word check over the demo's JSON. Phase 6 (and the demo, Phase 5).
- **Removing `noindex`.** At launch, after a person has read every page (Phase 7).
- **Vercel's free-tier terms.** Checked before launch (`planning/09` §4, Phase 7).
- **Any change to Horizon Compact's or Musical Mycelium's repos.**

## Definition of done

1. **CI re-scores GPT-4 to 886 of 1,015 = 0.873,** and to 0.899 on inclusion and 0.859 on exclusion rules, from the
   pinned label file, and fails if it does not; *amended 2026-12-06:* and checks GPT-4's ruling-out recall (28 of 33),
   its ruling-out precision (as confirmed here) and its evidence precision (1.000 on 405 rows).
2. **`planning/07` §6.4 items 1, 2, 3 and 5 pass in CI,** *amended 2026-12-06:* and every other analysis figure
   (Delivers 3 and 6) is tested on constructed arms with known answers, including the comparisons' wording and the
   results JSON's schema.
3. **The interval code reproduces 0.834 to 0.907 within its stated tolerance,** and its own figure is recorded.
4. **The committed JSON matches what the scorer produces,** checked in CI.
5. **`nightingale-coxcomb.vercel.app` shows the page** as Delivers 9 describes, every sentence his (no placeholder
   left), with `noindex` in the built files and in the live response, and the placeholder gone.
6. **The word check and the accessibility test pass** (decision 2).
7. **`make check` and CI are green,** `make web-check` included, and the root stays under its cap.
8. **The plain-English explanation of how a score is checked exists, and $0 was spent.**

## Prerequisites

- **The scope docs approved and the calendar check done** (`planning/05` §5). Phase 1 is not a prerequisite
  (finding 1).
- **Local:** Node 22.20.0 and npm 11.6.2 (checked 2026-12-04); the Vercel CLI through `npx` (68.6.0 in Phase 0,
  re-checked then); the label file on the laptop (`make fetch`).
- **His:** the Vercel account that owns `nightingale-coxcomb`; every sentence on the page; the deploy command
  (decision 1).

## Cost

**$0.** No model call. The scorer, CI and the static page cost nothing; Vercel's free tier hosts the page (its terms
are re-read before launch).

## Known risks

- **The first public page in this project's subject.** A worried parent could find it. Mitigations: `noindex`, the
  notice, the independence line, his words, the interval and count beside the number, and the word check. The page
  says it is a build in progress.
- **The interval does not reproduce** (finding 2). The tolerance is fixed before the run; a miss is investigated and
  recorded, never tuned away.
- **The deployed page drifts from `main`** (decision 1: deploys are by hand). The page shows the commit it was built
  from, so a stale deploy is visible.
- **The Node toolchain churns fast.** Exact versions, a committed lock file and `npm ci`, as Horizon Compact's, each
  version checked live in the IMPLEMENTATION doc.
- **The parquet library is large.** The IMPLEMENTATION doc weighs the size of each option against what it reads: six
  columns of one 176 KB file.
- **Where the data file sits relative to the deploy.** A CLI deploy from `web/` uploads only `web/`, so the page's
  JSON must be inside it or the page built before upload. The IMPLEMENTATION doc settles which.

## Decisions for him

Recommendations are Claude's; each decision is his.

Both decided 2026-12-06 (his), as recommended. Each keeps its original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), by him with the Vercel CLI.** *Was:* **How the page is deployed.**
   - (a) **Recommended: by him, with the Vercel CLI, from `web/`**, linking the existing project once. A deploy
     happens only when he types the command, so nothing reaches the public URL that he has not chosen to publish: on
     a site a frightened parent might find, that is the point. No third-party app on the repository and no Vercel
     checks on commits, as Horizon Compact decided (2026-11-04). The cost is one command per deploy, and a deploy
     can lag `main` (the page shows its commit).
   - (b) Git integration with `web/` as the root directory, as Musical Mycelium's site: every push to `main`
     redeploys. Hands-off, but anything merged is public within a minute, and Vercel's app gets access to the repo.
2. **DECIDED 2026-12-06 (his): (a), a first version here.** *Was:* **Whether the word check starts now.**
   - (a) **Recommended: yes, a first version here**, over the page's own text only: `planning/06` §4.1's "never"
     list, checked in a test that fails on any match. It is small, and this page is public now. Phase 6 extends it to
     the demo's JSON and the whole site (`planning/09` §10). Quoted material, such as the TrialGPT paper's title in
     the citation, is exempt, as `planning/06` §11 item 1 exempts anything outside the site's own voice.
   - (b) Leave it to Phase 6, as planned, and rely on reading this one page.

## Left for the IMPLEMENTATION doc

The parquet library and its version; the bootstrap's tolerance; the JSON's schema, location and `make` target; how
the build learns its commit; the versions of Vite, React, TypeScript, Vitest, Prettier and the accessibility checker,
starting from Horizon Compact's and each checked live; `actions/setup-node` and `actions/cache` versions; the fetch's
one-file option for CI; `noindex`'s header (a `vercel.json` inside `web/`) and the built-file check; the word list's
form and its exemptions; the copy file and its placeholder test; the CLI deploy steps, with the project linked from
`web/`; the order of his commits, with the exact files in each.
