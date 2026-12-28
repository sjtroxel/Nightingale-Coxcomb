# Phase 6 — The Site, Part A (the shell and the family pages): IMPLEMENTATION

> **APPROVED 2026-12-24 ~2:42 AM (his), D1 as rewritten and D3-D6 as recommended (§15). D2, the look, reopened** ~2:55 AM, when he turned down the showcase's 1858 story, **and was settled 2026-12-26 by the three previews (§14.1).** Drafted the same night (Opus). Written from the
> approved scope doc `phase-6-site.md` (Delivers 1-6 and 10-16, its amendments, and the one proposed today);
> `planning/06` (all of it); `planning/04` §3; `planning/02` §2.7; Phase 5 Part B's doc §11.1, §12, §15 and §18g;
> `docs/DATA-LICENSES.md`; the 32 records, four stories and the selection files as committed; `web/` at `e588a03`; and
> Horizon Compact's Phase 6 and 6.5 docs. Facts marked live were checked this morning (§2).
> Its companion is `phase-6-site-part-c-IMPLEMENTATION.md`, the showcase. Part B's doc is written when Part B is due.
> **Revised 2026-12-24, ~2:35 AM, after his comments:** the first draft sent families no JavaScript at all, and he found that extreme. He was right:
> the leading sites of this kind all use it (§2). The aim is **minimalist and elegant, not bare.** D1 is rewritten, §4.1 says what the scripts do, and
> §5 gains drawings. His other answers are recorded in §15.
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

> **2026-12-27 (his):** the home page will lead with a trial search, so its "how to use this site" draft is withdrawn and home is redone in Phase 6.5 (`phase-6.5-trial-finder.md`). Steps 6 and 7 here do not change, and
> step 6's gathered questions, choosing and printing are built as shared parts, because Phases 6.5 and 6.6 use them for any trial.
> **2026-12-28 (his, Phase 6.5's IMPLEMENTATION doc):** 7 of the 32 story trials were replaced (its §13.1), so counts here from before 12/27 evening are of the first draw. The rule that every page has a preview image of its own is loosened for the finder's trial pages only: they share one.

**The point of this part, in one line:** 40 minimalist, elegant pages a frightened parent can read on a phone, where every rule
of every trial is in the trial's own words and nothing can be mistaken for a verdict, and which look as cared-for as
anything a children's hospital publishes.

## 1. What this part delivers

- **The shell:** how pages are built, the type, the colors, the navigation and the notice, shared by all three parts (§4, §5).
- **The family pages:** home, 4 story pages, 32 trial pages, where to get help, about, and a "page not found" page (§6).
- **The card,** the piece the whole family side rests on (§7).
- **The link-preview images** (§9), **the print layout** (§8), and **the checks** (§10-§12).

**Not in this part:** results and methods (Part B); the showcase and its film (Part C). Both use this part's shell.

**Cost: $0.** No model call.

## 2. Facts checked 2026-12-24

| Fact | What was found | How |
|---|---|---|
| What there is to show | 32 trials, each belonging to one story; 1,001 lines; 836 labels and 804 explanations can be shown | the committed records |
| How long the pages are | 171 to 6,767 words a trial page, 62,235 in all. The longest is NCT04978727: 114 lines, 83 on the inclusion list | measured |
| "Doesn't seem to apply" | 161 shown labels; as many as 40 on one page (NCT04978727), none on 8 pages | measured |
| Questions for the care team | 600 shown, 595 distinct within their trial. **One trial has 57**; 7 trials have more than 25 | measured |
| Trials set aside | leukemia 406 of 469, medulloblastoma 21 of 40, neuroblastoma 68 of 108, osteosarcoma 82 of 132, each with its reasons in plain words | `demo/selection/` |
| US sites | 1 to 158 a trial (NCT06172296) | `demo/selection/` |
| Emails or phone numbers in the shown trial text | none found by a pattern search; a test holds it (§10) | measured |
| NCI's reuse policy (scope decision 7) | "All text within National Cancer Institute (NCI) products is free of copyright and may be reused without our permission. Credit the National Cancer Institute as the source." It asks for a link to the original by title; the NCI logo and the PDQ mark may not be used on changed material. Page reviewed 2025-03-12 | live |
| NCI's Cancer Information Service | 1-800-4-CANCER (1-800-422-6237), Monday to Friday, 9 a.m. to 9 p.m. ET; live chat, same hours; NCIinfo@nih.gov; English and Spanish; "free and confidential" | live, NCI's own page |
| Alex's Lemonade Stand Foundation | **Clinical Trials Navigation**, still its own service (the "Resource Navigator" is a separate page): a free search for trials **within the United States**, which a parent or a member of the care team asks for through the *Clinical Trials Search Request Form*; someone follows up with a short consultation. ClinicalTrials@AlexsLemonade.org. Page: `https://www.alexslemonade.org/childhood-cancer/for-families/clinical-trials`; form: `https://www.alexslemonade.org/webform/clinical-trials-search-request-form`. **866-333-1213 is the foundation's main number,** not a line for this service. The form requires the child's name, date of birth and diagnosis, and the name of someone on the care team | **his browser, 2026-12-26** (the site refuses automated readers) |
| Vercel's free plan (added 2026-12-26) | "personal or non-commercial use"; "commercial" is not defined on the pages read, and Claude's reading is that a site with no sales and no ads fits. 100 GB of transfer a month, about 8,900 plays of the 11.2 MB film before counting the pages. Over a limit it can pause the site, which does not resume by itself; nothing read says a free account is billed. Not found: a rule on video, or a largest file size | live, 2026-12-26: its fair-use, Hobby and terms pages |
| **How much JavaScript the leading sites send** (compressed, first page only, counted from the page's own script tags, so scripts loaded later are missed) | GOV.UK 57 KB; NCI's childhood cancer page 67; **Together by St. Jude 116**; Dana-Farber 235; Children's Oncology Group 257; NHS 276; MSK 342; Children's Hospital of Philadelphia 387; Macmillan 419; Cancer Research UK 696. **None sends zero** | measured this morning |
| What they look like | Large headings, a lot of white space, one or two strong colors, search and menus, and **a warm photograph of a family at the top of nearly every one** | screenshots of five, one also at phone width |
| What parents of children with cancer said | In one small study (9 parents tested an online program): fewer words on some pages; an animated hand helped them see what could be clicked; of a drawing of a child without hair, "Some people are really sensitive to that" | a peer-reviewed study, PMC10852099; too small to generalize |
| JavaScript, by the UK government's rule | Build the page to work in HTML first, then use JavaScript to improve it | GOV.UK Service Manual |
| Versions | React 19.3.1 and Vite 8.3.8 as pinned. Vite 8.4.6, Vitest 5.1.2 and TypeScript 7.1.2 exist; nothing here needs them, so the pins stay | npm, live |
| Static pages from Vite | Its own guide documents pre-rendering known routes to HTML at build time | Vite's docs, live |

## 3. What writing this doc found

1. **The current web app cannot carry this site.** It is one page drawn by JavaScript in the browser. A shared link to a
   trial page would have no title, description or notice of its own, and a parent on a weak hospital signal would look at
   a blank page until about 69 KB of React had arrived. **Fix: every page is built as finished HTML** (D1).
2. **Two of his decisions pull against each other, and the fix is small.** The cards stay in the trial's own order
   (12/06), and rules that don't seem to apply sit in a closed section (12/23). Moving them leaves gaps in the order. So
   each card keeps its number ("Rule 14"), and a quiet line marks each gap: "Rules 14 to 16 are in the closed section
   below." Nobody has to wonder where a rule went (§6.3).
3. **The closed section's title must not carry a count.** "40 rules that don't seem to apply" is a tally of labels, which
   his 12/06 decision keeps off every family page.
4. **57 questions is not a list a parent can use.** They are shown under the trial's own headings, in the trial's order,
   with a line that says nobody needs to ask them all (§8). Picking "the most important" for the reader would be ranking, so
   the page does not.
5. **START HERE is out of date on one point.** It says a trial asks the same donor question on some 17 rules in a row. The
   final build has no such run: no question appears more than twice within a trial. Corrected in `KNOWN-GAPS.md` today.
6. **Four kinds of card exist, not one:** label and explanation (804); label only (32); neither, because a read or a check
   removed them (43); and lines that were never judged (122: introductions, notes, one "None"). Each needs its own form
   (§7).
7. **The records' `timing` flag cannot be trusted to change a card.** `planning/06` §7 wants a waiting-period rule to ask
   "when would this rule be met?". 19 "May stand in the way" labels carry the flag, but some are not about time at all ("Diffuse
   leptomeningeal disease"), and of the 17 with an explanation about 5 already ask about time. So the build ignores the flag
   and uses a short committed list instead (D6).
8. **The whole benchmark never appears on this side.** The family pages say only that the test was on
   adults' written case descriptions, never on children's records, and link to how it was measured.

## 4. How the pages are built

- **React writes every page once, at build time, as finished HTML.** A script renders each address with React's static
  renderer and saves an `.html` file, so the words are there at once and a shared link carries its own notice.
- **Then JavaScript makes the page better** (§4.1). If it is slow, blocked or broken, the reader still has every word.
- **The build reads the committed files directly:** `demo/records/`, `demo/stories/`, `demo/selection/`, `demo/sample/`,
  `demo/summary.json`. There is no second copy to drift. The build stops if a file's `schema_version` is not the one the
  code expects, if a record's story hash does not match its story, or if a trial in the sample has no record.
- **Addresses:** `/`, `/stories/nora/` (and `sam`, `jess`, `lily`), `/stories/nora/NCT01853631/`, `/help/`, `/about/`; Part B
  adds `/results/` and `/methods/`; Part C adds its own.
- **Files:** `web/src/site/` holds `pages/`, `parts/` (card, notice, header, footer, term), `read/` (one typed reader per
  data file), `routes.ts` (the list of addresses, the one source for the build, the tests and the previews) and `site.css`.
  `web/scripts/prerender.mjs` writes the pages.
- **The security policy barely moves:** `font-src 'self'` is added for the fonts. No other host, no inline script, no inline
  style, as now.
- **What changes in existing code:** `App.tsx` and its data stay until Part B replaces them, and the public URL keeps
  showing them, since nothing deploys before the close. `deploy.py` looks for the commit in the built JavaScript; it will look
  in the HTML. `check-dist.mjs` learns many pages.

### 4.1 What the JavaScript does

Each of these is there because it helps a parent, and each is small. Together they stay **under 40 KB compressed**, less than any site measured in §2.

1. **Show me where the story says that.** On a card, "What the story says" can open the story beside the rule with the exact sentences lit. The records already
   name the sentences the model cited, so a reader can check the AI's work in one tap. No site measured does this, and it is the project's idea made visible.
2. **Choose your questions.** Each question has a box to tick, and a quiet counter says how many are chosen. At the end, only the chosen ones print. That is
   the real answer to a page with 57 of them. **Nothing is typed, saved or sent;** the choices are gone when the page closes, and the page says so.
3. **What does this word mean?** A dotted term opens NCI's definition in place, without losing the reader's spot.
4. **Where am I?** On a long trial page, the "on this page" list follows along and marks the current section.
5. **Smooth openings.** Sections ease open, a story card grows into its page, a header steps out of the way while reading. All under
   a third of a second, all started by the reader, all off for anyone who has asked for less motion.
6. **Morning or night** *(added 2026-12-26, his)*. The page follows the reader's device setting, and a button in the header switches it. The choice is kept on the reader's own device, so
   the next page has it, and is removed when it is the same as the device's setting. Nothing is sent. Without JavaScript there is no button and the device's setting stands.

## 5. The look

**The look was reopened (his, 2026-12-24, ~2:55 AM) and settled by the previews on 2026-12-26 (§14.1), which govern where this section differs.** The first version took its paper and ink from Nightingale's 1858 booklet. He turned that story down for the whole site (Part C doc §1), so the
previews offer clearly different directions. What holds whichever he picks: warm, calm, minimalist and elegant; and it should not survive swapping in another project's name, which is
the test current design writing suggests for the machine-made look. **No page mentions war, deaths or wounds.**

- **Type for families:** the preview starts from **Atkinson Hyperlegible Next**, drawn by the Braille Institute so that
  letters are hard to confuse. It is free to host and it is chosen for the reader, which is a good answer when someone asks. The
  alternatives are Source Sans 3 and a book serif. Body text is at least 18 px, lines at most about 68 characters.
- **Type for quotations:** the trial's words are in a serif, inset, with a source line. The AI's words are in the site's sans
  under a visible label. The two never look alike, even in a crop (`planning/06` §8.2).
- **Color:** open, with the look. **No red, no green and no amber on any label.** Labels are words with a small shape. A
  dark scheme is offered in the previews and is his to take or leave.
- **Warmth without photographs.** Hospital sites get theirs from pictures of families, and this site will never show a child (`planning/06` §6.2). So each
  story gets **a drawing of something that child loves**, taken from the story's own words: **Nora's horses, Sam's Lego and baseball cards, Jess's soccer
  ball and her dog Biscuit, Lily's dinosaurs and her grandmother's garden.** Fine ink lines with a wash of color, or
  looser, closer to his crayon idea of 12/02; the previews show both. They are drawn as SVG by Claude. No child, no hospital, nothing sad. *This moves
  his illustration idea from "first to cut" to part of the design.*
- **Motion: only what the reader starts** (`planning/06` §8.1; §4.1 item 5). Nothing plays by itself on a family page.
- **Polish is in the details:** real typographic spacing, consistent rhythm down the page, considered hover and focus states, a designed "page not
  found", a proper icon in the browser tab. Minimalist means every remaining thing is finished.
- **What it must not have:** gradients, glass panels, floating shapes, stock photos, emoji, icons in circles, three equal
  cards in a row, or a "trusted by" strip. No photos of children, real or drawn as a likeness.

## 6. The pages

### 6.1 Home

What this is, in two or three sentences of his; the four stories as the way in, each with the first line or two of the
story, the age and the cancer, marked made-up; the notice; where to get help. **Lower on the page, the door to the
showcase** (Part C, D2). No numbers.

### 6.2 A story page

In this order, all of it decided earlier: the story, labeled made-up inside its frame; **the live search on
ClinicalTrials.gov, before anything of ours**; the eight sampled trials in NCT-number order, with "8 of the 63 recruiting
trials that passed these checks" and the plain statement of how they were picked; then the trials set aside, grouped by
reason, in a closed section. Leukemia's 406 are listed by title and reason, never dropped. No label counts beside any trial.

### 6.3 A trial page

1. Title, NCT number, links to the live record; the date we copied it, the date ClinicalTrials.gov processed it, and the
   line that the live record governs. A long title is never cut.
2. The notice in full, then a two-line reminder of the story with a link back to it.
3. **Where the trial is:** US sites by state; more than six go in a closed section (one trial has 158).
4. **"The trial is looking for children who..."**: every line on the inclusion list, in order.
5. **"The trial can't include children who..."**: every line on the exclusion list, in order.
6. In each list, after its other cards, **the closed section** for rules that don't seem to apply, with the gap markers from §3
   item 2. No count.
7. **The questions,** gathered (§8). Then help, then the source and ClinicalTrials.gov's disclaimer.

**Finding your way on a long page:** a small "on this page" list links to the two lists, the trial's own headings and the
questions. It never offers a jump by label. On a phone it sits at the top as a closed section, not a bar over the text.

### 6.4 Where to get help

The care team first; then NCI's service; then Alex's Lemonade Stand Foundation's Clinical Trials Navigation (confirmed 2026-12-26, §2): the request form first, then the
email; its phone number is given as the foundation's main line. The page says the search covers the United States, and that the form asks for the child's name, date
of birth and diagnosis. Phone numbers are links a phone can dial. Both are checked again within a week of launch (Phase 7).

### 6.5 About

Who built it and why; not affiliated with NIH, NCI or ClinicalTrials.gov, no logos; that the stories were drafted with
Claude from NCI's patient information and checked by him; that the explanations were read by three AI models and by no
person and no doctor. His words throughout. *Changed 2026-12-27 (his):* who built it is the footer's, and why is left out (§14.6). *Added 2026-12-26:* that the AI models read the same stories with "she" or "he" where the pages say
the child's name in three places each (§14.5).

## 7. The card

One rule, one card, and each one must survive being cropped out of the page.

| Part | What it shows | Whose words |
|---|---|---|
| Number | "Rule 14", the line's place on its list | code |
| Listed under | the trial's headings and lead-ins above the rule, as written | the trial, quoted |
| The rule | the exact text | the trial, quoted |
| The label | one of the four, in words | fixed in `planning/06` §4.2 |
| What it means; what the story says | the two explanation parts, under "Written by an AI model. Not checked by a doctor." | the model |
| Ask | the question for the care team | the model |
| The notice, short form | one line, in every card | his |

**The other forms.** *Label, no explanation (32):* the label, then "no explanation is available for this rule" and the
standing question. *Neither (43):* the rule, the same sentence, the standing question, **and no label**. *Never judged (122):* the
trial's words in their place, smaller, with no label and no explanation. *A rule that reads against its list (7):* the line that
says so. *Waiting-period rules on the committed list (D6):* the standing question "when would this rule be met?" is added to the
card's own.

**The model's `reason` is never shown.** Each record keeps the judgment step's reason, which no check verified (Phase 5 Part
B doc §5.3, §7), so the build leaves it out and a test proves it.

**The word "criteria" and medical terms:** at first use on a page, a term from `planning/06` §4.3 carries NCI's definition, quoted
and credited with a link, as a small section the reader can open. Counted in the shown rules: relapse 47 times, creatinine
43, performance 34, transplant 29, informed consent 29. The list is fixed in step 3.

## 8. The questions, and printing them

Under the trial's own headings, in the trial's order, each with the rule number it came from. Above them, a line in his
words that nobody needs to ask all of them, and the boxes to tick (§4.1 item 2). The print layout prints **the story reminder, the trial's name and number, the
date, the notice and the questions, with room to write**; a second choice prints the whole page. It is tested as a PDF on
Letter paper for the shortest and the longest trial. Whether a question repeats word for word is settled by showing it once with
both rule numbers.

## 9. Link previews

One image a page (1200 by 630), made at build time from the same data: the page's title, "a made-up story" where it applies,
and the short notice **inside the image**. Title and description carry it too. Horizon Compact's method and package
(`@resvg/resvg-js` 2.6.2, build-time only). A trial's image never shows a label.

## 10. Checks in code

All inside `make check`, so CI runs the same ones:

1. **Completeness:** every line of every record is on its page exactly once, in order or in the closed section, with a marker
   for each gap; no page has a line its record lacks.
2. **Labels:** each shown label equals the record's; a line with `label_shown` false shows none; an explanation appears only
   where `shown` is true.
3. **The notice** is on every page, in every card, in every preview image's text and in every description.
4. **Words:** `wording.py` runs per page over the site's own words and the explanations, and skips what is marked as quoted.
   "Arm" is refused on family pages; "trial" alone is refused at first mention.
5. **No tallies:** no family page's own words hold a number beside a label's name.
6. **His words:** any `[his: ...]` placeholder fails the build.
7. **Accessibility:** `axe-core` on every page, one main heading, no skipped levels, every link named.
8. **Weight:** a family page's HTML and CSS at most 90 KB compressed, fonts at most 120 KB, scripts at most 40 KB. **Every page is also tested
   with JavaScript off:** all its words, labels and notices must still be there. The largest
   page is 6,767 words, so this is comfortable; the numbers are set in step 2 from a real page and only tightened after.
9. **Privacy:** no email address or phone number from trial data; no request to any other host.

## 11. Every screen, from the first day

Each page type is checked at **360, 390, 430, 768, 1024, 1280, 1440, 1920 and 2560 px wide, plus a phone on its side**, in
Chromium, Safari's engine and Firefox. A script takes the pictures, fails on any sideways scrolling, overlapping text or tap
target under 44 px, and saves a contact sheet for Claude to read and for him to glance at. Then the passes a script cannot make: 200% zoom,
keyboard only, and a screen reader, one of each page type, recorded. Playwright 1.66.1, as a development tool. CI runs
the Chromium set; all three engines run before each part closes. **He opens it on his own phone at least twice:** at the card
preview and before the close. Getting his phone to reach a server inside WSL needs a small Windows setting, so step 1 sorts that out first.

## 12. The people checks

- **The cold read** (scope decision 6): fresh Claude sessions with no repo history read the built site as a parent, a
  teenager, a nurse navigator and a hostile critic, and say what they concluded about each story's child. *Added 2026-12-27 (his):* **first, and told nothing about the site, each says what it is for, how they would use it for their own child, and what they looked for and did not find.** Any "can join" or
  "can't join" is a fix, tested again by a new session.
- **The page read** (`planning/04` §3.1). He decided on 12/23 that he reads no explanations and does not judge medical wording, and
  that stands. What is left is whether each page works **as a page**. The completeness test covers the 32 trial pages; Claude reads every
  one against `planning/06` §11's list; he looks at one trial page of each story and every other page. D5.

## 13. The words that are his

About 45 short pieces. They go into `copy.json` as placeholders on day one, so the build itself says what is missing. **Claude
interviews him page by page, or drafts on a pass where he asks for it, flagged as Claude's.** In the order they are needed:

**Approved, his, 2026-12-26 ~1:26 PM:** every sentence in `copy.json` so far, steps 2 and 3, as Claude drafted them. They are Claude's words that he approved, not words he wrote. "This page is not finished yet." keeps its `draft` mark on
purpose, so that no half-built page can be deployed. **Step 4's 15 pieces, the same way, ~2:43 PM. Step 5's 33, on 2026-12-27** (§14.6). **Step 6's 12, the same day, ~10:02 AM** (§14.7).

| When | What | Roughly |
|---|---|---|
| Step 2 | The notice, full and short | 2 |
| Step 3 | The card: the two list openings; "no explanation is available"; the standing question; the AI label; a note's lead; a rule that reads against its list; "the trial lists no rules here"; the closed section's title; the gap marker | 11 |
| Step 4 | Story pages: made-up label, how the trials were chosen, what "set aside" means, the live-search line, dates | 9 |
| Step 5 | Home; help; about; page not found | 18 |
| Step 6 | The questions' opening line; the preview images' line; navigation words | 5 |

## 14. Order of work

Model: Opus for the previews' judgment, the card, the reviews and the cold read; Sonnet for the page builds. Days are an
estimate from Horizon Compact's pace, not a promise.

| Step | What | Days |
|---|---|---|
| 0 | On approval: the dated patches; NCI's policy logged in `DATA-LICENSES.md` `[done 2026-12-24]`. **His browser:** Alex's Lemonade Stand Foundation's page `[done 2026-12-26]`. Vercel's free-tier terms (needed now, because of the film) `[done 2026-12-26, read by Claude]`; its largest file size is still to check before the deploy | 12/24-12/26, around the holiday |
| 1 | **The previews,** throwaway, on his laptop and phone: the trial card (3 to 5 versions, on the real hard cases below), then home, then the story page. He picks each before the next starts. `[done 2026-12-26]`: version A of all three (§14.1) | 12/26-12/27 |
| 2 | The shell: static build, readers, fonts, notice, checks 3, 6, 8 and 9 `[done 2026-12-26]` (§14.2) | 12/27 |
| 3 | The card and the trial page; checks 1, 2, 4, 5 and 7. `[done 2026-12-26]` (§14.3, §14.4) | 12/28 |
| 4 | Story pages `[done 2026-12-26]` (§14.5) | 12/29 |
| 5 | Home, help, about, page not found `[done 2026-12-27]` (§14.6) | 12/29-12/30 |
| 6 | Questions, print, preview images `[done 2026-12-27]` (§14.7) | 12/30 |
| 7 | Every screen (§11), then Opus's review of the whole part `[done 2026-12-27]` (§14.8), except a real screen reader and a real iPhone | 12/31 |

*Added in the revision:* the scripts of §4.1 land with the page they belong to (items 1 to 4 with step 3, item 5 with step 4), and the drawings with step 4.
That is about one more day, so this part ends around 1/01 rather than 12/31.

**The previews' hard cases, from real records:** NCT04978727 (114 lines, headings, 40 for the closed section); NCT06465199's
835-character rule; NCT06013423 (cord blood, lead-ins three deep); a card with a label and no explanation; one with
neither; and NCT00588068, whose exclusion list says only "None". The scope doc planned made-up records because these did
not exist yet. The previews are never deployed.

The deploy, the cold read and the plain-English explainer belong to the phase's close, after Parts B and C.

### 14.1 As built: step 1, the previews

**The trial card, 2026-12-25: three versions made. HE PICKED A, notes in the margin, with both the morning and the night version** (~8:23 AM, as recommended). Throwaway pages in `scratch/previews/card-2026-12-25/` (not in the repo), built from the
real records and the hard cases above, each with a night version. All use the lit window's pictures and colors, EB Garamond for the trial's words and
Atkinson Hyperlegible Next for everything else. The headings and notices in them are Claude's stand-ins, not his words.

| Version | What it is | What it costs |
|---|---|---|
| A, notes in the margin | The trial's words run down one sheet of paper; the label and the plain words sit beside each rule. On a phone they go underneath | Empty space beside a short rule on a wide screen |
| B, the folded card | One card a rule: the trial's words on white paper above, the plain words on a tinted half below | The most boxes; the longest page on a phone |
| C, the quiet book | No boxes, no picture. The plain words open when tapped, with a button that opens them all | A tap for every rule |

Checked in Chromium at 360, 390, 820 and 1440 px: no sideways scrolling, no tap target under 44 px, and nothing from `axe-core` except the preview's own
version bar. Not yet seen on his phone.

**Why A:** it is closest to the lit window, someone's notes beside the hard words, and it stays calm over 114 lines. C hid the plain words, which are what a parent came for.

**The labels' small shapes get QUIET color (his, ~8:32 AM):** brown for "May stand in the way", lamplight gold for "The story doesn't say", window blue for "Doesn't seem to stand in
the way", gray for "Doesn't seem to apply", all from the pictures. He had floated red, yellow and green, saw all three settings side by side, and chose this. `planning/06` §8.2 allows
quiet color beside a word and a shape and rules out red for bad and green for good, because a green mark reads as "go" on a rule only the trial team can settle.

**What making them found, for step 3 to build:**

1. **A note must go where its rule goes.** Three notes with no label (NCT04978727 lines 11 and 34, NCT06172296 line 25) belong to a rule that sits in the closed
   section. Left behind, each is a note about nothing. They move with their rule, and the gap markers count them.
2. **The AI line belongs on every card with a label,** not only on those with an explanation: the 32 label-only cards also show a model's judgment.
3. **The link to the story needs two wordings.** "See this in Sam's story" is false on a card that says the story doesn't say; there it reads "What Sam's story does say".
4. **Each card repeats its list's opening** ("The trial is looking for children who..."), so a cropped card still says which kind of rule it is.

**The home page, 2026-12-25: three versions made. HE PICKED A, the window, with the CRAYON drawings** (~9:00 AM, as recommended). In `scratch/previews/home-2026-12-25/`, in the card's look, each with morning and night, and with the four drawings
in two styles behind a switch (ink with a wash of color, and crayon). The stories' lines are the frozen ones; every other word is a stand-in for his.

| Version | What a parent sees first | What it costs |
|---|---|---|
| A, the window | The kitchen table and window, morning or night, with the page as a sheet of paper on it; then the notice; then the four stories in rows | The stories start lower down |
| B, the drawings | The title and the four children's drawings, large | The notice comes after the stories |
| C, the first lines | The first sentence of each story, set large | The barest; the notice comes after the stories |

Each ends with where to talk to someone, then the lit window at night as the door to the showcase. Checked like the card, at 360, 390, 820 and 1440 px: nothing found.

- **Jess's drawing changed, his ask:** she is fifteen, and Biscuit and a soccer ball alone read young. Biscuit now wears headphones, beside a phone playing music. He suggested an iPhone or
  the TikTok logo; the phone is a plain one, because the site carries no company's logo. The phone and headphones are the one thing in the drawings that is not in a story's own words.
- **The big title is rejected, his:** "The rules of a clinical trial, in plain words" reads as written by an AI. Do not bring back that shape of line ("something, in plain words"). **There is no big title (his,
  ~9:07 AM, as recommended):** the page opens on its paragraph, set larger, and the site's name in the header is the page's main heading.
- **The opening paragraph and the full notice stay as drafted (his, ~9:07 AM).** Claude wrote both and he approved them; both go into `copy.json` at step 5.
- **The story cards' quotes changed, his point:** the first sentence of each story ("Sam is nine, and we live in the South.") says nothing the card has not said. The cards now quote later lines, whole and
  exact, with an ellipsis where sentences are skipped: how the child is doing, and the thing in the drawing. The line under the name says where the child is in treatment. **He kept them (~9:12 AM).**
- **For step 4 to settle:** the crayon texture is drawn by the reader's browser as an SVG filter. If it is slow on a phone, the build makes pictures of the drawings instead, one set for morning and one for night.

**The story page, 2026-12-26: three versions made. HE PICKED A, the letter** (~9:29 AM, as recommended). In `scratch/previews/story-2026-12-26/`, in the home page's look, each with all four stories and with morning and night.
The stories, trial titles, places and reasons are the committed ones; every other word is a stand-in for his, and he has not gone through them yet.

| Version | What it is | What it costs |
|---|---|---|
| A, the letter | The window picture, then one sheet of paper: the child's drawing and the story, the notice, the live search, the eight trials, the trials set aside | The whole story comes before the trials |
| B, side by side | On a wide screen the story stays in view on the left while the trials scroll | The busiest; no window picture |
| C, the drawing | The drawing opens the page, large; the trials are separate sheets in two columns | The longest before a trial |

Checked in Chromium at 360, 390, 820 and 1440 px, not every story at every width: no sideways scrolling, no tap target under 44 px, nothing from `axe-core`. Not yet seen on his phone. **What making them settled or found, for step 4:**

1. **Each trial set aside is listed once, under its first reason,** with its other reasons beside it, in four groups that open. So a group's count is not the count of every trial with that reason (99 of
   leukemia's are grouped under no US site recruiting; 272 have that reason), and the page must say how they are listed.
2. **The eight need a sentence on chance.** Nora's include an Amish and Mennonite research registry and a study of skin color and oxygen sensors. The page says a computer picked them by chance and that some may seem far from the story.
3. **Places:** one US site is named in full; more than one opens as a list by state (153 recruiting for NCT06172296). Sites that are listed but not recruiting are counted in a line, not named.
4. **The stories are broken into paragraphs for reading;** no word changes.

**The tab icon and its set, 2026-12-25 (he asked for one; approved ~9:12 AM).** The lit window: a house window with four gold panes on night blue, one pane brighter. Drawn so every edge lands on a whole pixel at
16 px. The set is an SVG, an `.ico` for older browsers, a phone home-screen icon, two larger sizes with a small manifest, and the browser bar's color. The link-preview
images are still step 6.

**Moved from the previews into the site, 2026-12-25,** because they are final: the tab icon (`web/public/`), the four drawings (`web/src/site/drawings.ts`, `Drawing.tsx`, `drawings.css`) and the fonts
(`web/src/site/fonts/`, made by `web/fonts/make.py` from pinned files). Each has tests. Nothing shows the drawings or fonts yet; the shell is step 2. Two things came out of it:

- **No icon manifest,** so no larger icon sizes: the security policy would have to be loosened to allow one, and it buys almost nothing.
- **Atkinson has no "µ",** which six explanations use ("50 per µL"). The reader's own sans font draws that letter, so the shell's font list must end in one. The font script stops on any other gap.

### 14.2 As built: step 2, the shell

**Built by Sonnet and reviewed by Opus, 2026-12-26.** All 40 pages are written as finished HTML at their real addresses, with the header, footer, notice, pictures and the morning and night switch; inside, each
still says it is not finished. `npm run build` is a Vite build, an SSR build of `web/src/site/render.tsx`, and `web/scripts/prerender.mjs`. `npm --prefix web run dev` builds and serves them.

- **The words:** `copy.json` has a page `site`. An entry marked `"draft": true` is Claude's wording that he has not approved: it never fails `make check`, and `make deploy-check` refuses while any is left (22 now).
  A half-built page carries a draft, so it cannot go public.
- **The readers** refuse an unknown or missing key and any broken link between files, and never return the model's `reason` or its own label. A label or explanation the record does not show comes back empty, so a page cannot show it.
- **Weights:** the heaviest page is 3.0 KB, the switch 0.5 KB, the fonts 104.8 of 120 KB. Step 3 tightens the page budget from the longest real page.
- **The old one-page site** is no longer built (`index.html` and `main.tsx` are gone); its code and data wait for Part B. The public address still shows it, because nothing deploys before the close.
- **Differs from the previews:** the picture is inside the page's header, so a screen reader finds it in a landmark; the trial page's picture is a little taller on a phone, so the links do not run onto the sheet.
- **The review changed three things:** the notice is about 68 characters a line, as §5 says (the preview's width gave about 85); the footer lines up with the sheet above it; a record that cites a sentence its story does not have is refused.

**For step 3:** `check-dist.mjs` and `render.test.tsx` allow one script a page, so the card's scripts must change both on purpose. **For step 5:** `web/scripts/privacy.mjs` lists the addresses and numbers a page may show, exactly as
written; it is empty now. **Before the deploy:** what Vercel does with an address typed without its last slash (`/help`). **Not checked yet (step 7):** Firefox, Safari's engine, his phone, keyboard, screen reader, 200% zoom.

### 14.3 As built: step 3, first half (the card and the trial page)

**Built and reviewed by Opus, 2026-12-26.** All 32 trial pages show every line of their trial, in the look of version A. What came after is §14.4; the gathered
questions are step 6. Item 1 of §4.1 needs no script, because the browser opens the story by itself.

- **A wrong heading in nine records, found and fixed.** In NCT01853631, rules 1 to 9 of the first list named the same heading twice and lost "PROCUREMENT": `roles.py` looked for a heading's
  words inside any earlier heading, and a longer one held them. It now takes the heading that says exactly those words first. The records were rebuilt from the saved run ($0); only that file
  changed, by nine numbers. The model had been sent the right headings, so no label or explanation is touched.
- **Files:** `web/src/site/trial.ts` (numbers, closed section, gaps), `parts/Card.tsx`, `Label.tsx`, `Places.tsx`, `pages/TrialPage.tsx`, `waiting.ts`.
- **Checks 1 and 2** (`trial.test.tsx`) work out what a page should hold from the record files themselves, not from the site's own code. Five deliberate faults were each caught: a note dropped, a note
  left behind, a withheld label shown, a withheld explanation shown, a gap counted wrong.
- **The four findings of §14.1 are in:** notes move with their rule, the AI line is on every card with a label, the story link has two wordings, each card repeats its list's opening.
- **Added to the preview:** the trial's own headings stand above their rules, so "on this page" can link to them, even when every rule under one is in the closed section. When a trial goes back to
  rules under no heading (NCT07390539), the list's own title stands there, so they do not read as part of the group before.
- **Differs from the preview:** lines that were never judged also carry the short notice, because check 3 says every card.
- **Waiting periods (D6): three rules,** in `waiting.ts` with a reason each: NCT03125642 line 48, NCT06395103 line 18, NCT07085325 line 5. Deadlines and "after treatment" rules are not waits. The question is
  drafted as "When would the waiting time in this rule be over?", not D6's "when would this rule be met?", because one of the three is on the "can't include" list, where "met" would mean the opposite.
- **Checked in Chromium** on all 32 pages at 360 and 1440 px, one in each mode, with every section open: no sideways scrolling, no tap target under 44 px outside a sentence, nothing from `axe-core` with contrast
  on. The heaviest page is 22.9 KB of 90. The budget is tightened when the second half is in.
- **Atkinson's zero has no slash now (his, ~12:55 PM):** he likes the font and not the slash. The font has no plain zero of its own, so `web/fonts/make.py` redraws its inside as one oval, at every weight. The
  cost is the reason for the slash: a zero and a capital O are told apart by shape alone, as in most fonts.
- **Words:** 37 more drafts of Claude's (59 now). The four lines about the children are the home page's, which he kept on 12/25.

### 14.4 As built: step 3, second half (words, the list that follows, checks 4, 5 and 7)

**Built and reviewed by Opus, 2026-12-26.** Step 3 is done, two days early. Every line of a trial page is in its HTML; one small script adds to it.

- **What a word means:** 30 words, each with the opening sentences of its entry in NCI's Dictionary of Cancer Terms, unchanged, kept with the whole entry and its date in `web/src/site/definitions.json`. A word is explained on
  the first open card that uses it, in one section a card, and "clinical trial" at the top of the page. It opens in place by itself, so §4.1 item 3 needs no script.
- **Left out on purpose:** "organ function" and "prior therapy" (`planning/06` §4.3 lists them; NCI has no entry, and Claude does not write a medical definition), "randomized" (no rule uses it), and entries that would
  frighten or puzzle beside a rule: "toxicity" ("poisonous"), "leptomeningeal". "Relapse" stops before its line on addiction, and "performance status" stands in for Karnofsky, whose entry speaks of prognosis.
- **On this page:** on a wide screen the list stays at the top of the window, names the section being read, and opens over the page. On a phone it stays where it is, closed (§6.3). `page.ts` is about half a kilobyte.
- **What eases open** does so in CSS alone, where the browser can and the reader has not asked for less motion.
- **Checks 4 and 5** are `src/nightingale_coxcomb/pages.py` (`make pages-check`, after `web-check` in `make check`): every built page as a reader gets it, explanations, screen-reader words and shared-link text included. Quoted
  text is skipped by its markup (`blockquote`, `q`, `data-quoted`). Clean on all 40 pages.
- **Check 7** runs `axe-core` over all 40 pages with every section open. Color contrast needs a real browser: clean in Chromium on all 32 trial pages, both modes.
- **The budgets are tightened** (check 8): a page 45 KB (was 90; the longest is about 26), scripts 10 KB in all (was 40; about 1).
- **Moved to step 6:** choosing questions (§4.1 item 2), because it needs the gathered questions. Until then a trial page still says it is not finished.
- **Words:** 62 drafts of Claude's in all, **61 of them approved by him the same day (~1:26 PM), unchanged** (§13).

### 14.5 As built: step 4, the story pages

**Built by Opus, 2026-12-26, three days early.** All four pages are in the look of version A, made from the committed files, and no longer say they are unfinished. The four things of §14.1 are in.

- **Files:** `web/src/site/story.ts` (paragraphs, the live search, the draw, the groups), `pages/StoryPage.tsx`, and `Places.tsx` with a shorter form for a list of trials.
- **The tests** (`story.test.tsx`) work out what each page should hold from the JSON itself: every word of the story, the eight trials and their places, and every trial set aside, once, with all its reasons. Nine
  deliberate faults were each caught. `story.ts` stops the build if a count does not agree with its list.
- **Differs from the preview, in words:** "A computer picked them by chance" could be taken for an AI, so the page says no person and no AI model chose them. The four checks are named. Group 2 reads "Not filed under osteosarcoma by
  ClinicalTrials.gov", because one trial in it has osteosarcoma in its title. The approved lines on dates and on talking with someone are used again; NCI's phone number comes with step 5.
- **Added:** how many passed the checks and were not drawn (55 for Nora), so that the numbers add up to all the search returned; and NCI's definition of "clinical trial".
- **Differs in look:** the story's lines are about 68 characters (§5), not 78. *Changed 2026-12-27 (his):* the story now fills the sheet, because on a wide screen the right side looked cut off; about 78 characters a line, 83 in a window near 1100 px.
- **The crayon texture stays a live SVG filter.** At a phone's resolution, with the processor slowed six times, Chromium draws the large drawing in about 0.11 seconds and a small one in about 0.03, once each. His phone has the last word.
- **§4.1 item 5:** a drawing the reader chooses moves to its place on the next page in 0.28 seconds, by CSS alone (a view transition), and not for a reader who asked for less motion. A browser that cannot do it just opens the page. The home
  page's cards get it at step 5 by using the same frame (`drawn-nora` and so on).
- **Found and fixed on the way:** `drawings.css` was in no page, so the drawings came out black. `site.css` now brings it in, and a test holds that.
- **Checked in Chromium** at 360, 820 and 1440 px, morning and night, with every section open: no sideways scrolling, no tap target under 44 px, nothing from `axe-core` with contrast on. The heaviest page of the site is now Nora's, 28 KB of 45.
- **The child's name (his, 2026-12-26, ~2:40 PM).** Each story said the name once and then "she" or "he" 18 to 25 times. On every page, three of those are now the name (`NAMED` in `story.ts`). The frozen `story-v1` files are not
  touched, because the labels were made from them; the sentences and their numbers are the same, so what a card lights still fits. A test holds that nothing but the name differs. The about page says so (§6.5).
- **Words:** 15 new drafts of Claude's, **all approved by him the same day (~2:43 PM), unchanged**. He also chose "Nora is in the first phase" over "Nora's in".

### 14.6 As built: step 5 (home, page not found, help, about)

**Built by Opus, 2026-12-27, two days early.** All four pages are finished; only the trial pages still say they are not, until step 6.

- **Files:** `web/src/site/pages/HomePage.tsx`; `parts/Framed.tsx`, `StoryLinks.tsx` and `Talk.tsx`, shared with the story and trial pages; `contacts.ts`, the one place a phone number is written.
- **Home** is version A: the opening paragraph, the notice, the four stories in rows, "Talk with someone". The quotes are the ones he kept, with the names he asked for (`blurbOf` in `story.ts`). One link a row, which covers the row.
- **The opening paragraph's last sentence is changed (his yes, 2026-12-27 ~4:32 AM).** He had approved "Each rule is shown in the trial's own words, with plain words beside it and a question to bring to the care team." That is not true of every rule: of the 879
  judged, 804 have plain words and 675 a question. The page says "most with plain words beside them, and many with a question to bring to the care team."
- **NCI's phone line is in "Talk with someone"** on the home, story and trial pages (37), read on cancer.gov/contact on 2026-12-27: 1-800-4-CANCER (1-800-422-6237), Monday to Friday, 9 a.m. to 9 p.m. ET, "a free and confidential service", in English and Spanish;
  live chat the same hours; NCIinfo@nih.gov. `contacts.ts` and `privacy.mjs` hold it and the foundation's details, which are from his browser on 2026-12-26. A test holds the two lists equal, and that each link dials what is shown.
- **The door to the showcase is not on the page.** It would lead nowhere until Part C is built, so Part C adds it.
- **Page not found** shows the four drawings, each a link to its story, under the way home.
- **Help** (`HelpPage.tsx`): the care team, NCI, then the foundation, with what its form asks for said before the link to it. NCI's help page (updated July 25, 2025) says a specialist will search for trials with the caller, or afterward and send the results.
- **About** (`AboutPage.tsx`): drafted by Claude at his ask. It names Claude as the model that drafted the stories and wrote the plain words, and says that one of the two models that checked them is also a Claude model. A test ties "no person has checked"
  to `demo/figures.json`.
- **No "Who made this" section (his, 2026-12-27 ~4:39 AM).** In its place, **every page ends with the footer of his other projects:** "© 2026 sjtroxel", the GitHub mark linking to this repository, ". All rights reserved.", under the independence line and the
  way to help. §6.5's "who built it and why" is therefore not on the site. *Noted for him:* the repository's licenses are MIT and CC BY 4.0, which grant rights that "All rights reserved" says are kept; Horizon Compact has the same pair and the same line.
- **The footer puts a link to the public repository in front of parents,** so the issue form of Phase 7's decision 5 must be in place before the site can be found.
- **The privacy search** now ignores the space it catches after a number spelled in letters.
- **Tests** (`home.test.tsx`) read the frozen stories from disk; six deliberate faults were each caught. In Chromium at 360, 390, 820 and 1440 px: no sideways scrolling, no tap target under 44 px, nothing from `axe-core`.
- **Words:** four drafts of Claude's for home (`lead-2`, `stories-heading`, `talk-nci`, `talk-call`), **approved by him 2026-12-27 ~4:32 AM**. The 26 for help and about, and the notice's three below, **approved ~4:47 AM.** Only "This page is not finished yet." is still marked.
- **The notice opens with a full sentence (his, 2026-12-27 ~4:40 AM):** "Something to talk over with your child's care team." was a fragment and jarred. It is now "Please talk over anything you read here with your child's care team. This site is not medical
  advice, and it does not decide anything.", and each card's line "Please talk this over with the care team. It is not a decision, and Nora is a made-up child."

### 14.7 As built: step 6 (questions, choosing, printing, preview images)

**Built by Opus, 2026-12-27, three days early.** All 40 pages are finished: "This page is not finished yet." is gone from the site and from `copy.json`.

- **Files:** `web/src/site/questions.ts` (what a page asks, from any laid-out trial) and `parts/Questions.tsx` are the shared parts Phases 6.5 and 6.6 use. `print.css` is the page on paper, `page.ts` has a second part for choosing and printing, and
  `preview.tsx` with `scripts/preview-render.mjs` draws the images.
- **The questions** stand under each list and the trial's own headings, in the trial's order, each linked to its rule. The 600 are all there. A question that repeats word for word in a list is shown once with both rule numbers (five are). Rules in the closed section
  keep their place in the order.
- **Added: the rules with no explanation.** Their cards ask "What does this rule mean for us?", as many as 21 times on one page, and §2's 600 did not count them. Each list has them once, at its end, with every rule number.
- **526 of the 600 questions name the made-up child,** so the opening lines say who they were written about and to change them to fit your own.
- **Added: each rule's own words on the printed sheet.** Many questions say "this rule", which means nothing on paper alone. The rule, and what it is listed under, print whole beneath the question; on the screen they are hidden, because the card is one tap away.
- **Choosing** is a box beside each question. The boxes work without JavaScript; the count and the two buttons are hidden until the script runs. Nothing is stored, and the browser is told not to remember a box.
- **Printing:** "Print the questions" (or "the questions you chose") prints the trial, its dates, the notice, the story reminder and the questions, with two lines to write on. "Print the whole page", and the browser's own print command, print every rule, the
  closed section too. Paper is always in the morning's colors. **On Letter paper, in Chromium:** three chosen questions, 1 page; all the questions, 1 page on the shortest trial (NCT00588068) and 14 on the longest (NCT04978727); the whole page, 3 and 42.
- **Preview images:** 40, 1200 by 630, at `/previews/`: the page's title whole, the story's drawing, "made-up story" on the 36 it is true of, and the short notice. Never a label. `@resvg/resvg-js` 2.6.2, build time only, with three plain TTFs `web/fonts/make.py previews`
  makes; no reader is sent them. The address of an image must be whole, so `routes.ts` now holds the site's address (`ORIGIN`): change it if the site moves.
- **Tests** (`questions.test.tsx`, `preview.test.tsx`, and more in `page.test.ts` and `css.test.ts`) work out each page's questions from the record files. Twelve deliberate faults were each caught. One real fault was found by printing twice: a click beside a button printed again.
  `check-dist` holds that each page names an image of its own that exists. In Chromium at 360 and 1440 px: no sideways scrolling, no tap target under 44 px, nothing from `axe-core`. The heaviest page is about 36 KB of 45, scripts 1.5 KB of 10.
- **For step 7:** the two print buttons in Safari's engine, in Firefox and on his phone. Only Chromium has printed so far.
- **Words:** 12 drafts of Claude's, **approved by him 2026-12-27 ~10:02 AM, unchanged**. The preview images needed none of their own. No entry of `copy.json` is marked `draft` now.

### 14.8 As built: step 7 (every screen, and the review)

**Built and reviewed by Opus, 2026-12-27, four days early.** Clean in Chromium 161, Firefox 162 and Safari's engine (WebKit 27.2).

- **`web/scripts/screens.mjs`** opens each of the 7 page types (the longest and the shortest trial among them) at 12 sizes: §11's nine widths, a phone on its side, and a 1280 px laptop zoomed to 200% (640 by 400) and to 400% (320 by 256). It fails on sideways
  scrolling, text on text, a tap target under 44 px, a browser error, an `axe-core` fault with contrast on, a keyboard reader who cannot see where they are, and a printed page that shows or loses the wrong thing. Nine deliberate faults were each caught.
- **`make screens-check`** is the Chromium part, inside `make check`, so CI runs it (9 seconds here, 14 on two processors). **`make screens-all`** is all three engines, about a minute, with sheets of pictures in `scratch/screens/`; Safari's engine needs system libraries.
  The keyboard part does not run in Safari's engine, which leaves links out of the Tab order unless its owner asks for them.
- **His phone (12/27, ~1:26 PM):** the drawings appear at once; a trial page, choosing and the print preview are right. **Two findings, both fixed.** The site's name was no larger than the words under it, so on a phone it is now 36 px on home and 28 elsewhere (24 before).
  And an address without its last slash gave "Page not found": `trailingSlash` in `vercel.json` sends it to the page, and the preview server does the same. That answers §14.2's open question before the deploy; the first deploy should confirm it.
- **His third remark:** a trial page "is quite long" on a phone (Jess's NCT07172958, 69 lines). Nothing is changed for it: §17 names it, the cold read is to say how much it matters, and Phase 6.5 uses the same page for any trial, so it is asked again there.
- **Found by the keyboard check, fixed:** on a laptop, the bar with the print buttons lay over a question reached with the Tab key.
- **Found by the review, fixed:** the gathered questions and the printed sheet did not say that an AI model wrote them. They now carry the line every card has.
- **What a screen reader is given** was read in Chromium for five pages: the headings nest, each card is named by its rule, each box carries its question. **Not done: a pass with a real screen reader,** and a real iPhone. Both go to the phase's close.

## 15. Decisions for him

*His answer, 2026-12-24, ~2:30 AM: generally in agreement with the recommendations, D1 questioned and rewritten below. **Approved ~2:42 AM.***

1. **D1 (rewritten 2026-12-24). How the family pages use JavaScript.**
   (a) **My recommendation: finished HTML first, then a small, purposeful layer of JavaScript** for the five things in §4.1. It is how the UK government
   builds, it looks and feels modern, and no word depends on it. (b) The first draft's version, none at all: too bare, his view and now Claude's. (c) One
   JavaScript app, as now: slower to appear, and shared links carry no notice of their own.
2. **D2. The look: SETTLED 2026-12-26 by the three previews** (§14.1): the lit window's pictures and colors, one sheet of paper, crayon drawings, morning and night. The first recommendation, the 1858 booklet on both sides, is withdrawn (§5).
3. **D3. The closed section sits at the end of each list, with gap markers and no count.**
   (a) **My recommendation: yes.** (b) One closed section at the bottom of the page, for both lists. (c) Closed in place, each
   where the trial has it: truest to the order, but a long page fills with closed bars.
4. **D4. All the questions, under the trial's headings, with a line that nobody needs to ask them all.**
   (a) **My recommendation: yes.** (b) Only those from "May stand in the way" cards first: shorter, but it ranks by label.
5. **D5. The page read.** (a) **My recommendation:** Claude reads all 32 trial pages as pages; he looks at one per story and
   every other page, for whether it works, never for medicine. The site's sentence that no person checked the explanations stays.
   (b) He looks at all of them.

6. **D6. Waiting-period rules.** (a) **My recommendation:** Claude reads the 19 flagged "May stand in the way" rules, commits a
   list of the ones that really are waiting periods, each with its reason, and those cards also ask "when would this rule be met?".
   It is a question about time, not medicine, and anyone can check the list. (b) Leave the cards as they are, and patch `planning/06`
   §7 to say so.

## 16. Definition of done (this part's share)

1. All 40 pages build from committed files; every check in §10 passes in `make check` and CI.
2. The three previews are recorded: what he saw, what he picked, and why.
3. Every page type passes §11 in three browser engines and on his phone, with the zoom, keyboard and screen-reader passes written down.
4. No placeholder is left in this part's words.
5. $0 spent. Nothing deployed.

## 17. What is uncertain, named

- **The dates.** Horizon Compact's comparable phase took five days and its follow-on eight. This part is sized at about six,
  over a holiday.
- **Whether the longest trial page is readable by anyone.** 6,767 words on a phone is long however it looks. The headings
  and closed sections help; the cold read will say how much.
- **The "his phone" step,** until the WSL setting is tried.
- **Smooth page-to-page transitions** depend on the reader's browser. Without support the page simply changes.
- **Playwright's Safari engine is close to iPhone Safari, not identical.** A real iPhone check needs someone who has one.

## Sources checked live 2026-12-24

NCI, *Copyright and Reuse* (cancer.gov/policies/copyright-reuse) and *Contact* (cancer.gov/contact); Vite's server-side
rendering guide (vite.dev/guide/ssr); the npm registry. Alex's Lemonade Stand Foundation: search results only that day; its own pages read in his browser 2026-12-26.
