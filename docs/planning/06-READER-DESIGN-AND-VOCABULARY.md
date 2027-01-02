# 06 — Reader Design and Vocabulary

- **Status:** APPROVED 2026-12-02 (his six decisions in §12). Facts marked *verified* were checked live that day (sources in §13). Anything marked
  *proposed* is Claude's and waits on his yes.
- **Patched 2026-12-03 (his, `08` §5):** §4.2 a "doesn't stand in the way" label needs evidence (H2); §5 the open-model
  claim template (M1); §7 story and trial pages (H1, H3, M7, M8, M9); §9 SMOG pooled per trial page (M10); §11 checks.
- **Patched 2026-12-03 (publishability, before the public repo):** the header's requirement paraphrased, not quoted; §12 a
  quote of his reply removed (the decisions stand).
- **Patched 2026-12-06 (his, Phase 5 scope doc decisions 1, 4 and 5):** §6.3, §10 and §12 item 2, Claude drafts the
  stories, he edits every line, and the site says how they were made; §11 item 1, the word check runs over the
  stories and the explanations in Phase 5; §7, an explanation no person has read is not shown.
- **Patched 2026-12-06 (his, Phase 6 scope doc decisions 2, 3, 5 and 6):** §7, a trial's cards in the trial's own
  order and no label tally or sort on any family page, a link-preview image carrying the notice, illustration offered
  in the home page's previews and first to cut; §8.3, the site built and previewed locally and deployed once,
  complete; §10, the results page's sentences and the trial card's fixed strings.
- **Patched 2026-12-06 (his, Phase 7 scope doc decision 1):** §10, the plain-English write-up, the release notes and
  the audit are Claude-drafted and reviewed by him, the write-up carrying his disclosure line.
- **Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D4 and D7):** §6.1, four stories and no fifth (the
  12/17 re-plan kept four; D7 closes the line); §7, a rule's group heading is quoted as the trial wrote it, never
  interpreted as a group.
- **Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D9 (a)):** §7, ClinicalTrials.gov's linking page asks
  sites not to make static copies of studies; the demo keeps its dated copy, so the story page leads with the live
  search, the trial page shows the data's processing date, and the methods page states the request and why.
- **Patched 2026-12-23 (his, Phase 5 Part B IMPLEMENTATION doc D1, D2 and D4):** §4.2, the evidence rule covers every
  label, alternatives, and lines shown without a label; §9, the reading-level code is this repo's own.
- **Patched 2026-12-23 (his, Phase 5 Part B doc §18g):** §7, explanations are shown that no person has read, and the page says so;
  the rules labeled "Doesn't seem to apply to this story" sit in a closed section the reader can open.
- **Patched 2026-12-24 (his, Phase 6 scope doc's amendment; Parts A and C IMPLEMENTATION docs):** §7, a showcase page, and the home page's drawings and its door;
  §8.1, minimalist and elegant, and where motion is allowed; §8.3, the previews' order and that they use real records; §10, who writes the showcase's words.
- **Patched 2026-12-26 (Phase 6 Part A step 0):** §7, what the foundation's own page says about its search and its phone number.
- **Patched 2026-12-27 (his decision to add Phases 6.5 and 6.6):** §2, the site now lists trials and still never matches, ranks or judges; §4.1's third row; §4.2, no label on a real child's situation; §7, the home
  page, the finder, the own-situation box and the privacy page. *2026-12-28:* §7's finder row, two lists and two kinds of study. *2026-12-31:* the same row, new or returned cancer.
- **Corrected 2027-01-02 (Phase 6 Part B IMPLEMENTATION doc §11.3):** §5's template said "adult patients". Nine of the test's 53 are children.
- **Patched 2027-01-01 (his, Phase 6 Part B IMPLEMENTATION doc D1 to D3):** §5, the open models' sentence states both scores and no share of a distance; §7, two methods pages, and where the quiet link is.
- **Read after:** `05-EVOLUTION-PLAN`. **Read before:** `07-EVAL-SPEC`.
- **What it settles:** who reads the site and what each needs first; the tone; the words used and the words never
  used; how the patient stories are made; what every surface may claim; the visual direction; the reading-level
  measure; who writes what. It is the owner of most of `04` §3 and §5.
- **His requirement, 2026-12-01, which this doc exists to carry out:** the site must be more welcoming and easier to
  use than Horizon Compact's, which went straight to the statistics; the statistics matter least to parents and
  families. Horizon Compact led with the numbers; this project leads with the stories.

---

## 1. The readers

| Reader | What they need in the first ten seconds | What loses them |
|---|---|---|
| **A parent of a child with cancer** (the main reader) | To know what this is, that it is safe to read, and that it will not tell them anything final about their child | Jargon; statistics first; anything that sounds like a verdict; a cheerful tone that ignores what they are living through |
| **A teenager or young adult with cancer** | The same, without being talked down to | Being addressed as if they were a small child, or as if they weren't in the room |
| **A nurse navigator, social worker or oncologist** | That it is honest about its limits and does not create work for them by overpromising | Any claim that it matches patients to trials; anything a family might bring to clinic as a decision |
| **A hiring manager or engineer** | The measurement, one click away: five setups, a physician-labeled benchmark, cost per judgment | Having to dig past soft copy to find the engineering |
| **A hostile critic** (a clinician or a researcher) | The prompts, the split, the run counts, the results that went the other way | Any claim larger than its evidence; anything that reads as tuned |

**The design consequence:** the first two rows set the home page, the story pages and the tone. The last two set the
results and methods pages, which are one click away and written in a different, plainer-technical register. The
middle row is the check on both: nothing on the site should be something a nurse navigator would have to un-say to a
family.

## 2. What the site is for, in one idea

**It helps a family prepare questions about clinical trials for their child's care team.** It does not find trials
for a child, match a child to a trial, or say whether a child can join one. Every surface is tested against that
sentence (in substance; the public wording is his, §10).

*Patched 2026-12-27 (his):* **it now also lists the trials recruiting for a kind of childhood cancer, by published filters that are the same for everyone.** So "it does not find trials for a child" becomes: **it does not match, rank or choose
trials for a child, and it never says whether a child can join one.** The first sentence above stands, and the new pages are tested against both.

This matters for the demo's feel, and it turns a weakness into the point. A story written the way a parent would tell
it will leave many rules unanswered, because parents do not know every lab value or prior dose. On this site, "the
story doesn't say" is not a failure: it is where the page tells the family what to ask (§4.2).

**A naming constraint that follows from this:** the name should suggest understanding or preparing, not finding or
matching. "Trial finder", the working label, promises the thing the site must not claim. Carried to the naming
restart (`09`).

## 3. Tone

- **Warm, calm and plain.** The register of a good children's-hospital family handout, not a tech product and not a
  charity appeal.
- **Neither hope nor doom.** No "new hope", "breakthrough" or "promising"; no "unfortunately" or "sadly" in front of a
  rule. The page states what a rule says and what the story says, and leaves the meaning to the family and the care
  team.
- **No battle language.** No "fight", "battle", "warrior" or "beat cancer". The metaphors are common, but they imply
  that a child who does not get better did not fight hard enough, and the site has no business implying that.
- **Respect for the reader's time and state.** Short paragraphs, one idea each, the most important thing first. No
  exclamation marks, no emoji, no mascots.
- **The child in a story is a person, not a case.** Stories use a first name and an age, never "the patient". The
  trial's own text keeps its clinical words, since it is quoted exactly (§4.3).

## 4. Vocabulary

### 4.1 Never in public, and the replacement

| Never | Why | Use instead |
|---|---|---|
| eligible, qualifies, can join, can enroll | Only the trial team decides | "this rule doesn't seem to stand in the way" (§4.2) |
| disqualified, ruled out, excluded (as a verdict) | Reads as a door closing | "this rule may stand in the way" (§4.2) |
| matches you / your child with trials; finds trials for you | The site does neither | "shows how one made-up story reads against each rule of a trial"; *2026-12-27, for the finder:* "trials ClinicalTrials.gov lists as recruiting for this cancer" |
| cure, breakthrough, promising, hope (as a promise) | False hope | say what the trial studies, in its own words |
| fight, battle, warrior, beat | §3 | "treatment", "living with" |
| AI doctor, as accurate as a doctor, validated | Not what was measured (`04` §5.1) | the claim templates in §5 |
| arm (on any family-facing page) | In a clinical trial, an arm is a treatment group; the benchmark's "five arms" would confuse it | "the five AI setups" on family pages; "arm" only on the methods page, defined |
| trial (alone, at first mention) | Reads as a courtroom to some readers (his observation, 2026-12-01) | "clinical trial" or "research study" at first mention, then "trial" |

### 4.2 The four labels a rule can get (*proposed; changes `00` §6*)

`00` §6 proposed three labels: "looks like a fit", "looks like it rules out", "can't tell from this story". Two problems
showed up in writing this doc. "Rules out" reads as a verdict. And trials have two kinds of rules that point in
opposite directions: an **inclusion** rule must be met ("has neuroblastoma"), while an **exclusion** rule must *not* be
met ("has had a stem cell transplant"). NIH's labels follow that split, so "meets the rule" means something good on one
kind and something bad on the other. A worried parent should not have to work out a double negative.

**Proposed: every label says one thing, whichever kind of rule it is.**

| Label on the page | Inclusion rule, NIH label | Exclusion rule, NIH label |
|---|---|---|
| **Doesn't seem to stand in the way** | included | not excluded |
| **May stand in the way** | not included | excluded |
| **The story doesn't say. Ask the care team.** | not enough information | not enough information |
| **Doesn't seem to apply to this story** | not applicable | not applicable |

Every rule's card still says whether it is an inclusion or exclusion rule, in plain words ("The trial is looking for
children who..." / "The trial can't include children who..."), and the label is shown in words, never by color alone
(§8.2). **The benchmark keeps NIH's six labels unchanged.** This mapping is display only, done in code from the
judgment, and tested.

**Silence is not reassurance** (*added 2026-12-03, `08` H2*). The physicians labeled exclusion rules a note did not
mention as "not excluded" far more often than as "not enough information": *measured 2026-12-03,* 364 of the 482
"not excluded" labels cite no sentence of the note at all, against 94 "not enough information" labels with none. A
model using NIH's prompt learns that habit. Mapped straight across, a parent could be told that a prior-treatment rule
"doesn't seem to stand in the way" when the story simply never mentioned prior treatment. So, **on the demo only:**
"Doesn't seem to stand in the way" is shown only when the judgment cites at least one sentence of the story as
evidence. Without one, the rule is shown as **"The story doesn't say. Ask the care team."** This is a check in code on
the evidence sentence IDs the prompt already returns (`02` §2.6, step 6), and the count of labels changed this way is
published (`07` §12).

*Patched 2026-12-23 (his, Phase 5 Part B IMPLEMENTATION doc):*

- **The evidence rule covers every label (D2).** "May stand in the way" and "Doesn't seem to apply to this story" also
  need a cited sentence, or the rule is shown as "The story doesn't say. Ask the care team." *Measured:* Sonnet 5.5 gave
  14 "may stand in the way" labels with no sentence on the benchmark; the physicians had "not enough information" on all 14.
- **Alternatives (D4).** Where a trial lists several things and any one is enough, and the story fits one, the others read
  "Doesn't seem to apply to this story", and the explanation says that only one has to fit. If the story fits none, each
  is judged as it stands.
- **Lines without a label (D1).** A note, an exception, or a list that says "None" is shown in its place, in the trial's
  words, with no label. A line that reads as the opposite of the list it is on, or that the record cuts off, gets "The
  story doesn't say. Ask the care team."

*Added 2026-12-27 (his, Phase 6.6 scope doc decision 1):* **the four labels are for the made-up stories only.** A real child's situation gets no label, in any wording. Its card shows the parent's own sentences, or says that nothing they
wrote seemed to be about this rule, and gives the question. The page says why: only the care team can answer that.

### 4.3 Terms that need a plain definition at first use

Clinical trial; research study; inclusion and exclusion rules (the trial's word is "criteria"); phase (of a trial);
randomized; relapse and refractory; stem cell transplant; performance score (Lansky and Karnofsky, common in pediatric
trials); organ function (as trials use it, from blood tests); prior therapy.

**Definitions come from NCI's Dictionary of Cancer Terms where it has one, quoted and credited** (*proposed*). NCI's
reuse policy says its text is free of copyright and may be reused without permission with NCI credited, though the NCI
logo and the PDQ trademark may not be used on adapted material. *Verified 2026-12-02; the policy page is re-read before
launch.* Quoting NCI's definitions means a medical definition on the site has a medical source rather than an AI's
paraphrase or the author's.

## 5. Claim rules: what each page may say

| Where | Allowed (in substance) | Never |
|---|---|---|
| **Results page** | "On NIH's benchmark of [N] physician-labeled judgments, on written case descriptions of ~~adult~~ patients, [setup] agreed with the physicians' consensus [X]% of the time ([interval]). Each physician's own labels, compared with the consensus, scored 88.7-90.0%." (Definition from the paper, `07` §1; never "human accuracy".) | "As accurate as a doctor"; any accuracy number for children; a ranking that the intervals don't support (`04` §1.1) |
| **Results page, the open models** | "A free model running on a laptop agreed with the physicians [X] points less often than [Claude setup] ([interval]), at [cost] per judgment. A script that always gives the most common answer scores 64.8%; the free model closed [Y]% of the distance from that floor to [Claude setup]." (*Patched 2026-12-03, `08` M1:* this template was a ratio, "[X]% of [Claude setup]'s agreement", which reads near 95% for a model that closed less than two-thirds of the real gap, because every arm sits between about 0.65 and 0.90.) *Patched 2027-01-01 (his, Part B D1):* **the "[Y]% of the distance" sentence is dropped for every setup,** because the free model scored under the floor. Both numbers are said instead: "A script that always gives the most common answer scores [F]%. The free model, as published, did no better: [X]% ([interval])." | Any ratio of two scores; "free AI is as good as Claude", unless the paired test says the gap is not distinguishable, and then in those words |
| **Story and trial pages** | "An AI model (Claude Sonnet 5.5) read this made-up story against each rule of this trial, and wrote the explanations below. They have not been checked by a doctor." | Anything that reads as a judgment about a real child |
| **Methods page** | Every limit in full: contamination (`04` §1.2), the arms' different settings (`04` §1.8), what was excluded and why (`04` §1.3), the pediatric pages unscored | Burying a limit below the results |

The numbers above are templates. The real numbers come from `07`, and the wording on the site is his (§10).

## 6. The patient stories

### 6.1 How many, and which

Four or five, all childhood cancer (`00` §6), three if the cut line is used (`05` §5.3). Proposed spread, covering
different ages, cancers and points in treatment:

| Story | Age | Cancer | Point in treatment | Why it is in the set |
|---|---|---|---|---|
| 1 | about 4 | acute lymphoblastic leukemia | newly diagnosed | the most common childhood cancer; many trials (`03` §2.3: 299 recruiting) |
| 2 | about 9 | medulloblastoma | after surgery | a brain tumor; the longest criteria in the measured set |
| 3 | about 15 | osteosarcoma | in treatment | a teenager, so the site must address a reader who may be the patient |
| 4 | about 6 | neuroblastoma | relapsed | relapse, where families most often go looking for trials |
| 5 (optional) | under 2 | a cancer of infancy, to be chosen | newly diagnosed | the youngest age band, where age limits matter most |

*Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D7):* **four stories, no fifth.** The 12/17 re-plan kept
four (no cut to three), and D7 closes the optional fifth. The four stories' exact ages are fixed in that doc's §6.

### 6.2 How a story is written

- **Told the way a parent would tell it,** with the details a parent of a child in treatment usually knows: age,
  diagnosis, what treatment has happened and roughly when, major events (surgery, relapse, a transplant), and how the
  child is doing day to day. Not lab values a parent would not have. Many rules will then come out as "the story
  doesn't say", which is honest and useful (§2).
- **Built from public patient-education sources, never from a real child.** The facts for each story (how that cancer
  typically presents at that age, the usual first treatments) come from NCI's PDQ patient summaries for childhood
  cancers, whose text NCI allows to be reused with credit (§4.3), with each fact sheet listing its sources. Never from
  case reports, news stories, fundraising pages or social media about a real child (`04` §3.6).
- **Made up, and labeled so on every page and inside every story card**, so a screenshot keeps the label (carried
  over from Horizon Compact's memo cards).
- **A common first name, no surname, no hometown finer than a region.** The region matters only because trials have
  sites; a region is enough to show that.
- **No photos of children, real or stock.** A stock photo of a sick child is both misleading and exploitative.
  Illustration, if any, is abstract. *His idea, 2026-12-02, for Phase 6 previews:* stick figures or crayon-style
  people, the way a child might draw them.

### 6.3 Who writes them (*his decision, §12 item 2*)

*Proposed:* **Claude drafts a fact sheet per story** (structured fields with sources: age, diagnosis, treatment so far,
events, what a parent would and would not know), **and he writes each story's paragraph from it.** A story is text a
reader sees, so by `00` §10 it is his. The fact sheet is data, not prose, so drafting it is research work. The story
text he writes is also the input the models read, so it is frozen (versioned and hashed, `05` §3.1) before the final
demo build.

**Changed 2026-12-06 (his, Phase 5 scope doc decision 1):** he asked for Claude to draft the stories. **Claude drafts
each story from its sourced fact sheet**, in a parent's plain register, written to read naturally; **he reads and
edits every line** before it is frozen; and **the about or methods page says, in his words, that the stories were
drafted with Claude from NCI's patient summaries and checked by him**, so the site never implies he wrote them. The
cost §12 item 2 named stands for the models (Claude's prose read by Claude models), and the methods page states it as
a limit of the demo.

## 7. Surface by surface

| Surface | Rules |
|---|---|
| **Home page** | What this is (§2), in two or three sentences of his; the stories as the way in; the notice (below); a quiet link to "how this was measured". No numbers on the home page. *Patched 2026-12-06 (his, Phase 6 decision 6):* his illustration idea (§6.2) is offered in the home page's previews, and is the first thing cut if time runs short. *Patched 2026-12-24 (his, Phase 6 amendment):* the drawings, of things each story's child loves and never of a child, are part of the design, not the first cut; one panel near the bottom is the door to the showcase. *Patched 2026-12-27 (his, Phase 6.5):* **the search leads, and the four stories follow as examples** of what a family will see; how to use the site is plain in the first ten seconds. New previews, his choice. *Patched 2027-01-01 (his, Part B D3):* the quiet link is one line near the foot of home and a link in every footer, both to `/results/`; the header does not change. |
| **The finder and its trial pages** (*added 2026-12-27, Phase 6.5*) | Cancer, age and state; what is sent and what is not, beside the button; the filters named; trials grouped by state, never ranked; set-aside trials with reasons; the live search linked first; what the search can miss, and who searches by hand. A trial opens in the same card, with **no label**. *Patched 2026-12-28 (his, Phase 6.5 D1 to D4):* **a named list and a wider list:** first the trials that name this cancer, then, closed until opened, those that name only a wider group, with a sentence saying many will not take it. In each place, studies that test a treatment come before other studies, by what the record says it is; this groups and does not rank. *2026-12-31 (his, D7):* what a trial says of new or returned cancer: its title quoted, or its rules linked; nothing sorted or left out by it |
| **Your own situation** (*added 2026-12-27, Phase 6.6*) | For a parent, guardian or adult patient, 18 or over. What to leave out; who receives it and for how long; consent before sending. Then the parent's own words beside each rule, in the trial's order, with the question. No label, count or summary. A line to people who can help, with a crisis line. *2026-12-30 (his):* sentences that fit no rule are shown at the end, kindly worded; where the words are kept is said in one quiet line, never a banner. |
| **Privacy** (*added 2026-12-27, Phase 6.6*) | One plain page: what leaves the device, when, to whom and for how long. Linked from the home page and the box. |
| **Story page** | The story, labeled made-up; the trials that were considered, with the ones set aside by the hard rules shown with their reason (`02` §2.6), never silently dropped. **Which trials it shows, and how many there were** (*added 2026-12-03, `08` H3*): a seeded random sample of up to 8 of the trials that passed the hard rules, with a line in substance like "8 of the 212 recruiting trials that passed these checks" and a link to the full search on ClinicalTrials.gov. Each trial's US sites are listed; location never sets a trial aside (`08` M9). *Patched 2026-12-06 (his, Phase 6 decision 2):* the sampled trials are listed in a fixed, stated order (by NCT ID), **never ranked, and with no count of labels beside any trial**: a tally would rank the trials for the child, and one rule can stand in the way whatever the others say. *Patched 2026-12-21 (his, Phase 5 Part A D9 (a)):* **the live full search comes first on the page, before the sample**, because ClinicalTrials.gov asks sites to send readers to its live search rather than show copies. |
| **Trial page** | The trial's title and NCT ID, linked to its live record; the snapshot date and the line that the live record governs (`04` §3.4) (*patched 2026-12-21, D9 (a):* and the date ClinicalTrials.gov processed the data, its `dataTimestamp`, which its Terms ask to be shown); then one card per rule, **for every rule the trial has, always** (`08` H1), **in the trial's own order as the splitter cut it, with no tally of labels and no sorting or filtering by label** (*patched 2026-12-06, his, Phase 6 decision 2*; navigation within the page may jump by group heading, never by label): the trial's exact words as cut from its record (visually a quotation), whether it is an inclusion or exclusion rule in plain words, **the group it applies to if the trial lists rules by group** (~~"This rule is for the trial's relapsed-disease group"~~; *patched 2026-12-21, his, Phase 5 Part A IMPLEMENTATION doc D4:* **the heading the rule sits under, quoted as the trial wrote it**, "Listed under: Stratum 2 (Children and Adolescents)", never a sentence saying which group it is, because code cannot tell a cohort heading from a topic heading reliably; `08` M7), the label (§4.2), the explanation, and for "the story doesn't say" a suggested question for the care team. **A timing rule** ("at least 7 days since the last chemotherapy") gets the question "when would this rule be met?" rather than "may stand in the way" alone (`08` M8). **If an explanation failed a check,** the card still shows the rule, says "no explanation is available for this rule", and gives the standing question for the care team. At the bottom, the questions gathered in one list a family could print. |
| **The notice** | On every page, and inside every trial card so a single cropped card still carries it (*patched 2026-12-06, his, Phase 6 decision 6:* and inside each page's link-preview image and description, generated at build time, so a shared link carries it too): this is information to discuss with the care team, not advice or a decision; the stories are made up; the explanations were written by an AI model and have not been checked by a doctor; it has not been tested on children's medical records. Content fixed here; wording his. |
| **Where to get help** | A page and a short line in the footer, pointing to people whose job this is (`04` §3.5): the child's own care team first; **NCI's Cancer Information Service**, which runs free, tailored clinical trial searches by phone (1-800-4-CANCER, option 2), email or chat, weekdays 9 a.m. to 9 p.m. ET; and **Alex's Lemonade Stand Foundation's Clinical Trials Navigation service**, a free service for childhood cancer families (866-333-1213, or a request form). *Both verified 2026-12-02 from search results, not each service's own page; every detail is re-checked on the service's site before launch.* *Patched 2026-12-26, from the foundation's own page:* its search covers trials within the United States, and 866-333-1213 is the foundation's main number, not a line for this service. |
| **Results page** | One click from home. The five setups side by side (§5), with intervals, cost and time per judgment, parse failures. Written for the technical reader, but still in plain sentences. |
| **Methods page** | Everything needed to re-run each setup; every limit (§5); NIH, the SIGIR and TREC cohorts and ClinicalTrials.gov cited; "arm" defined (§4.1). *Patched 2026-12-21 (his, Phase 5 Part A D9 (a)):* ClinicalTrials.gov's request not to make static copies, quoted, and why the demo still keeps a dated one; and how the trial text was modified (split into rules, headings and lead-ins kept), as its Terms ask. *Patched 2027-01-01 (his, Part B D2):* **two pages,** `/methods/` for the test and `/methods/site/` for this site's own words, search and box; "arm" is used on the first only. |
| **About** | Who built it and why, in his words; independence: not affiliated with or endorsed by NIH, NCI or ClinicalTrials.gov, and no logos of any of them (`04` §5.3). |
| **The showcase** (*added 2026-12-24, his, Phase 6 amendment and Part C doc*) | One cinematic page for engineers and hiring managers, at its own address, which posts link to directly. Scroll-driven motion and a silent film are allowed here and nowhere else; no narration or sound. The notice and a way back to the family pages are always present. None of the four children appears. Every number has its count and interval (§5). Everything the motion says is also in the page's text, and works with motion off. |
| **README, launch post, repo card** | His words (§10). The Salk field trial is a candidate opening (`00` §2). The repo card leads with what it measures; the README leads with what it is for (§2) and gets to the measurement in its second paragraph. |

## 8. Visual direction

### 8.1 The reference class

**Family-facing patient-education pages:** children's-hospital family resources and NCI's own patient pages. Calm,
light, generous spacing, large readable type, clear headings, nothing that moves unless the reader asks it to.
**Not** Horizon Compact's numbers-first research note, **not** Musical Mycelium's dark cinematic look, and **not**
the bright, cartoonish style that children's products sometimes use: the reader is usually the parent.

*Patched 2026-12-24 (his):* the family pages are **minimalist and elegant, not bare**: finished HTML with a small layer of JavaScript that helps a parent
(Part A doc §4.1), and motion only when the reader starts it. The showcase is the exception to "nothing that moves": its scenes follow the reader's
scroll. Both sides should feel like one project; the look is open until his previews. **No page tells what Nightingale's diagrams counted: no war, deaths or
wounds** (his, the same night, after seeing a first sketch); the name gets a sentence or two on the about page.

**Phones first** (*an assumption, not measured*): a parent is likely to open this on a phone, perhaps in a hospital
waiting room. Every page works at phone width first and loads fast from static files (`02` §2.7).

### 8.2 Rules that do real work

These are not taste. Each one protects the reader or the method.

1. **Labels in words, never by color alone,** and **no red-for-bad, green-for-good.** "May stand in the way" is not an
   alarm. If the labels get color at all, it is quiet and paired with a word and a shape.
2. **The trial's words and the AI's words never look alike.** The rule is set as a quotation, with its source; the
   explanation is set as AI-written text with its label. A reader can always tell which is which.
3. **The notice survives a screenshot** (§7).
4. **Accessible by construction:** WCAG AA contrast, real headings, works with a screen reader and at 200% zoom,
   `prefers-reduced-motion` respected.
5. **The results page uses the `dataviz` skill** when it is built (Phase 6); no hand-rolled palette.

### 8.3 Process

At Phase 6 (`05` §5): three to six throwaway previews per decision, compared side by side, as Musical Mycelium and
Horizon Compact did. Order: the trial card first (it is the page families will spend time on), then the home page,
then the results page. Nothing beyond the skeleton's single page before then.

*Patched 2026-12-06 (his, Phase 6 scope doc decision 3):* the previews use made-up records and are never deployed; the
site is built and previewed locally, and the public URL keeps the skeleton's page until Phase 6 closes. Then the
whole site is deployed once, complete, after the checks, a cold read and his read of every page, still `noindex`.
Phase 7 removes `noindex`. Horizon Compact's practice (its Phase 6 decision 2).

*Patched 2026-12-24 (his):* the previews use the real records, which exist now, and are still never deployed. Order: the trial card and the showcase's
opening scene, then the home page, then the story page.

## 9. Reading level

**What the guidance says (checked 2026-12-02):** published studies repeatedly cite a sixth-grade reading level for
patient education materials as the American Medical Association's recommendation, and cite the NIH at sixth or eighth
grade; the sources disagree on NIH's figure, and no primary AMA or NIH document was found in the check. The same
studies find that formulas disagree by up to five grade levels on the same text, that Flesch-Kincaid tends to read two
to three grades lower than SMOG on patient materials, and that formula scores track readers' own sense of difficulty
poorly. So a formula is a guardrail, not proof that a page is clear.

**Proposed measure and target:**

- **Measured on the explanation text only,** not on the quoted rule, which is the trial's own words and cannot be
  changed.
- **Both Flesch-Kincaid grade and SMOG reported,** never one alone, as recent work does, **but each where it works**
  (*patched 2026-12-03, `08` M10*): SMOG was built for samples of 30 sentences and cannot score a two-sentence
  explanation, so **Flesch-Kincaid is measured on each explanation and SMOG on each trial page's explanations pooled.**
  The library is chosen in Phase 5 (`textstat` is the obvious candidate; its exact behaviour on short text is *not yet
  checked*). *Patched 2026-12-23:* checked, and **not used**: it downloads a dictionary on first use and miscounts
  sentences around numbers. Both formulas are a short module of this repo's own, compared once with `textstat`'s.
- **Target: a median at or below grade 8 on SMOG across trial pages** (roughly grade 6 on Flesch-Kincaid, given the
  usual gap), with the whole distribution published on the methods page. A trial page above grade 10 on SMOG, or a
  single explanation above grade 8 on Flesch-Kincaid (about grade 10 on SMOG, given the gap), is flagged for rewording.
- **Medical words that can't be avoided** ("neuroblastoma", "stem cell transplant") count against the formula. They
  stay, and get a definition at first use (§4.3), rather than being swapped for vaguer words to game the score.
- **A person's read beats the formula.** The pre-launch read of every page (`04` §3.1) asks of each explanation: could a
  parent repeat what this rule means after reading it once?

## 10. Who writes what

- **His:** every sentence on the home, story, about and help pages; the notice's wording; the stories themselves
  (§6.3; *patched 2026-12-06:* drafted by Claude and edited by him line by line, with the site saying so); the standing reply for families who write (`04` §3.5); section titles; README, launch post and repo card.
  Claude interviews, outlines and critiques line by line, and flags medical wording with a neutral alternative
  (`00` §10).
- **Claude may draft, he reviews:** the story fact sheets (§6.3); the methods page's technical descriptions; chart
  labels and axis text; code comments; planning and phase docs.
- *Patched 2026-12-06 (his, Phase 6 scope doc decision 5):* **the results page's sentences** are drafted by Claude
  strictly from §5's templates, each flagged as Claude-drafted, and **approved by him word for word**; **the trial
  card's fixed strings** ("The trial is looking for children who...", "The trial can't include children who...", the
  standing question, "no explanation is available for this rule") **are his**, since they are the site's voice on
  the page families read most.
- *Patched 2026-12-06 (his, Phase 7 scope doc decision 1):* **the project-level plain-English write-up and the
  release notes** are drafted by Claude and reviewed by him, like the phase docs; the write-up says at its top, in his
  words, that it was drafted with Claude. **The definition-of-done audit** is Claude-drafted and reviewed by him: a
  record, not prose a reader takes as his. The README, launch post, repo card and standing reply stay his.
- *Patched 2026-12-24 (his):* **the showcase's words are his**, under 250 in all; its sentences that state results follow the results page's rule above.
- **Quoted, not written:** term definitions from NCI's dictionary (§4.3), and every trial rule, from ClinicalTrials.gov.
- **Written by the model, and labeled as such:** the per-rule explanations. They are the product's output, shown with
  the label in §5 and checked as `04` §3.2 says.
- **Why the line sits there:** a reader takes the site's own voice as his, and Claude's prose carries an invisible
  watermark that only rewording in his own words removes. That rule is stricter here than on Horizon Compact, because
  a family may trust a sentence on this site more than they should.
- **The planning folder is Claude-drafted** from his interviews and decisions, and will be public in the repo. As
  with Horizon Compact, `docs/planning/README` says so in one line, in his words (*proposed, carried over*).

## 11. Checks before anything public ships

1. No word from §4.1's "never" column anywhere in the site's own voice, or in an explanation. **A check in code over
   the demo JSON and the site's text** (*proposed*), backed by the person's read. *Patched 2026-12-06 (Phase 1.5
   decision 2, Phase 5 decision 4):* it starts over the skeleton page in Phase 1.5, runs over every story and
   explanation as a record check in Phase 5 (a failing explanation is not shown), and covers the whole site in Phase 6.
2. Every label comes from the §4.2 mapping, and the mapping's tests pass, including the evidence rule (§4.2). Every rule of every judged trial is on its page, and no trial page is missing
   a rule that its record has (`08` H1).
3. The notice is on every page and inside every trial card.
4. Every number fits a §5 template, with its interval and its count.
5. Every explanation's reading level is measured; anything above the flag line is reworded or marked.
6. The help page's phone numbers, hours and links are re-checked on each service's own site within a week of launch.
7. Read it as each reader in §1. In particular: is there anything a nurse navigator would have to un-say to a family?

## 12. Decisions for him

**All six decided 2026-12-02, his, as recommended.** Kept below as written.

1. **The four labels, one direction for both kinds of rule** (§4.2), replacing `00` §6's three. *Recommended: yes.* It
   removes a double negative from the page families will spend the most time on.
2. **Who writes the stories:** Claude drafts sourced fact sheets, and he writes each story from its sheet (§6.3).
   *Recommended: yes.* The alternative, Claude drafting the stories and him rewording them, is faster but puts
   Claude's prose in front of the reader and the models. **Changed 2026-12-06 (his, Phase 5 scope doc decision 1):**
   Claude drafts the stories, he edits every line, and the site says how they were made (§6.3).
3. **The reading-level target:** median at or below grade 8 on SMOG, both formulas reported, a flag above grade 10
   (§9). *Recommended: yes.*
4. **The help page names NCI's Cancer Information Service and Alex's Lemonade Stand Foundation's navigation service**
   (§7), after both are re-checked on their own sites. *Recommended: yes.*
5. **Definitions quoted from NCI's dictionary, credited** (§4.3). *Recommended: yes.*
6. **No photos of children, real or stock** (§6.2). *Recommended: yes.*

**Carried to `09`:** the naming constraint in §2 (understanding or preparing, not finding or matching).

**Later, not v1:** a Spanish-language version of the family pages. Many families who need this read Spanish first;
it is a translation project with its own review, so it goes after v1.0 (`05` §6).

## 13. Sources (accessed 2026-12-02)

- NCI, *Copyright and Reuse of Graphics and Text*, cancer.gov/policies/copyright-reuse (reuse of NCI text, logo and
  PDQ trademark limits).
- NCI, *Contact Center*, cancer.gov/contact/contact-center, and the NCI clinical trials search help page
  (1-800-4-CANCER, hours, option 2 for trial searches). Via search results; re-check on the page.
- Alex's Lemonade Stand Foundation, *For Childhood Cancer Families* (Clinical Trials Navigation service, 866-333-1213).
  Via search results; re-check on the page.
- Studies of reading level in patient education materials, PubMed Central (for example PMC5351135, PMC5764592,
  PMC8205335), and a 2012 review of readability formulas in health materials (PubMed 22835706), for the sixth-grade
  figure, the disagreement between formulas and the Flesch-Kincaid / SMOG gap.

## 14. Bottom line

- **The stories lead and the numbers wait one click away**, as he asked. The site's job is helping a family prepare
  questions, never finding or matching a trial (§2), and that sentence is the test for every page.
- **The biggest design change is the labels** (§4.2): one direction for both kinds of rule, so a frightened reader never
  has to untangle a double negative.
- **Every medical word on the site comes from a medical source or from the trial itself,** and the AI's words are
  always labeled as the AI's.
- **The stories are built on sourced fact sheets,** drafted by Claude and edited by him line by line (*patched
  2026-12-06*), made up and labeled so inside every card, with the site saying how they were made.
- **A person reads every page before launch.** No formula or word list replaces that read.
