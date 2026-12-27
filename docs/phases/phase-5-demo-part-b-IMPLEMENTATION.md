# Phase 5 — The Demo, Part B (the judgments, the explanations, the builds, his read): IMPLEMENTATION

> **APPROVED 2026-12-23 ~4:35 AM (his), D1-D8 all as recommended (§16).** Drafted the same morning (Opus). Each paid
> Batch still waits for his typed yes. Written from the approved scope doc `phase-5-demo.md`
> (Delivers 8-17, decisions 4-5, its amendments); Part A's IMPLEMENTATION doc (§14 what this part cannot change, §21
> what it starts from); `planning/02` §2.6; `planning/03` §3.3 and §4; `planning/04` §3; `planning/05` §4.4;
> `planning/06`; `planning/07` §12; the Phase 6 scope doc; the 32 split files and the four stories; and the code this
> part builds on (`run/spend.py`, `run/backends.py`, `run/store.py`, `wording.py`). Facts marked live were checked this
> morning (§2).
> **CLOSED 2026-12-23: every step done; the audit is §18h.**
> **CORRECTED 2026-12-27:** the condition rule (Part A doc D2) let in trials that are not about the story's cancer. 7 of the 32 trials were replaced by a second build with these same prompts: `phase-6.5-trial-finder-IMPLEMENTATION.md` §13.1. This doc's counts are the first draw's.
> Each step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.

**The point of this part, in one line:** judge every rule of the 32 sampled trials against its made-up story, throw out
in code any label with nothing in the story behind it, explain each one in plain words, and show a family only the
explanations that passed the checks and that he has read.

## 1. What this part delivers

Scope Delivers 8-15 and the second half of 17 (16 was closed by its own rule):

- **a committed list of which lines are judged** (`demo/roles.json`), made before any model call (§4);
- **the judgment prompt and its checks in code** (§5, §6);
- **the explanation prompt and its checks in code** (§7, §8);
- **development on trials no visitor sees**, on Haiku 5.5, then one small Sonnet 5.5 rehearsal (§9);
- **the Sonnet 5.5 build by Batch**, inside line 6 (§10);
- **the review sheets and his read** (§11);
- **the demo records** Phase 6 reads (§12) and **the published figures** (§13);
- **the second half of `docs/demo-explained.md`** (§14).

**Cost: about $3.10 to $3.50 estimated** (§10.2), against caps of $0.50 (line 5) and $5.00 (line 6). *Measured
2026-12-23: about $5.20 for the build, and line 6's cap is now $8.50 (§10.5).*

## 2. Facts checked 2026-12-23

| Fact | What was found | How |
|---|---|---|
| Prices | **Unchanged since 12/10.** Batch, per million tokens in / out: Haiku 5.5 $0.05 / $0.25 (prompts to 100,000 tokens), Sonnet 5.5 $1 / $5 | Anthropic's pricing page, live |
| Sonnet 5.5 and Haiku 5.5 | Both **active**; retirement not sooner than 2027-09-28 and 2027-10-07 | the model deprecations page, live |
| **Sonnet 5.6 exists**, at Sonnet 5.5's price | Listed in the Console as new; retirement not sooner than 2027-12-21. **This part stays on 5.5** (§17) | the same pages; his Console |
| Fixed-format replies ("structured outputs") | Available on both models and in Batches. On 5.5 models, fields come back in the schema's order; a label's **capital letters may differ** from the schema's; the number of items in a list cannot be enforced | the structured outputs pages, live |
| The Anthropic balance | **$7.69**, against $7.68 by the ledger. Organization spend this month $3.21 of $20, resets January 1 | his Console, ~4:15 AM |
| Project spend | $8.31 of $30; nothing yet on lines 5 and 6 | the ledger |
| What there is to judge | **861 rules, 140 lead-ins**: leukemia 143 rules, medulloblastoma 347, neuroblastoma 175, osteosarcoma 196. A rule's median is 93 characters, the longest 758. The largest single list holds 69 rules (NCT04978727, inclusion) | the split files |
| Sonnet's reply length on the benchmark | 62 output tokens a rule, almost no thinking | `eval-v1-sonnet`, 1,094 rules |
| `textstat` 0.7.13 | **Not used** (§8.3). On first use it downloads a dictionary from the network without saying so, and it counts "1.73 m2" as a sentence end. *Its download in this morning's test was removed* | run in a scratch environment |

**What the benchmark says about labels with no sentence behind them** (Sonnet 5.5, adult notes, 959 judgments; read from
the committed replies through the frozen scoring code, nothing written):

| Sonnet's label, in the site's words | Cites a sentence? | Count | Physicians agreed | Physicians said "not enough information" |
|---|---|---|---|---|
| Doesn't seem to stand in the way | yes | 453 | 377 | 61 |
| Doesn't seem to stand in the way | **no** | 233 | 184 | 44 |
| May stand in the way | yes | 68 | 27 | 31 |
| May stand in the way | **no** | 14 | **0** | **14** |
| Doesn't seem to apply | yes | 35 | 27 | 1 |
| Doesn't seem to apply | **no** | 11 | 7 | 3 |

Two things follow. An uncited "may stand in the way" was never right (D2). And **even a cited one was right only 27 times
in 68**, so it is the site's least reliable label, and the methods page should say so (§15).

## 3. What writing this doc found

1. **Many rules are alternatives, and judging them one at a time misleads.** NCT04978727 lists medulloblastoma,
   glioblastoma, astrocytoma and four more as "one of the following". Sam has medulloblastoma. Judged alone, each of the
   other six "may stand in the way", though only one has to fit. Creatinine tables by age and rules for another cohort
   do the same. At least 49 rules sit under an explicit "one of the following". Part A's §21 did not name this. D4.
2. **More lead-ins state a requirement than Part A counted.** §21 said about 30 of 140. Read this morning one by one
   against a written test (§4), it is **about 50**. D1.
3. **Some "rules" are not rules, and judging them can reverse them.** NCT04978727 excludes autoimmune disease "with the
   exception of" vitiligo; judged alone on the exclusion list, vitiligo would "stand in the way" when the trial says the
   opposite. About 20 lines are exceptions, notes ("Note: Estimated GFR ... not acceptable") or the word "None". D1.
4. **NIH's prompt tells the model to do what the demo must not.** It says to use "not enough information" as little as
   possible, because "if the note does not mention a medically important fact, you can assume that the fact is not
   true". That is reasonable for a doctor's note and wrong for a parent's story. The evidence rule catches fewer than
   half of the results (44 of 105). The fix belongs in the prompt. D3.
5. **The label-match check is weaker than it sounds.** The explanation repeats the label it was given, and code compares
   the two. That proves the label was copied, not that the sentences agree with it. Only a reader can check that (§11).
6. **The runner cannot spend on lines 5 and 6 yet.** `spend.authorize` refuses any line but 1 and 2, and the backends
   accept only benchmark patients. Both are right as they stand; §10.1 has the additions.

**Applied 2026-12-23 on his approval (step 0):** a dated amendment block to the scope doc (D1-D8); patches to `planning/06` §4.2 (D2,
D4) and §9 (§8.3), and `planning/02` §2.6 steps 5-6 (D1-D4), each with its status line; and an amendment to the Phase 6
scope doc (§15). **`planning/07` is not patched:** it is hashed by the lock, and its §12 stays true. What this part adds
to §12's figures is published beside them.

## 4. Which lines are judged: `demo/roles.json` (step 1; D1)

Part A's D3 judges the innermost bullets. The split files do not change. This file sits beside them and gives a role to
every line that differs from the default. **Claude reads all 1,001 lines and writes it before any prompt exists; he looks
it over; it is committed and hashed before the first model call.** Each entry has the trial, the position, the role and a
short reason, so anyone can disagree with one.

| Role | The test | What happens to it | How many (shown trials) |
|---|---|---|---|
| *(default)* rule | an innermost bullet | judged, explained | 821 |
| `requirement` | a lead-in that, by itself, states something about the child that its bullets do not ("Patients must have a diagnosis of medulloblastoma that is recurrent ..."). A topic or an introduction ("Organ function:") is not one | judged, explained, on a card of its own | 48 |
| `note` | explains, defines or makes an exception to another line, or asks nothing of the child | shown in its place. No label, no explanation | 29 |
| `none` | the list says it has no rules ("None") | shown. No label | 1 |
| `against_list` | reads as the opposite of the list it is on ("must sign a written informed consent", as an exclusion) | **not judged.** Code gives it "The story doesn't say. Ask the care team."; its explanation says the wording and the list don't seem to agree | 7 |
| `unclear` (*added at step 1*) | the record gives only a topic or a cut-off sentence ("Prior therapies or diagnostics") | **not judged.** The same label from code; its explanation says the record doesn't say what the rule asks | 3 |

So **869 lines are judged and 879 get an explanation** (*counted at step 1; the draft's estimate was about 890*). A test fails
if a position does not exist, a `requirement` is not a lead-in, or a line has two roles.

**The cost of this:** a person's reading, not code, decides what gets a label. That is why it is fixed before any model
answers, committed with reasons, and why every line stays on the page whatever its role.

**As built, 2026-12-23.** Two readings settled while writing it. An **inclusion-list** line that forbids something
("resistant NHL will not be eligible") is judged as what it says; only an exclusion-list line that *asks for* something is
`against_list`. And a lead-in whose bullets are its whole definition ("bulky tumor is defined as") is an introduction, not
a requirement. **`unclear` is new, and goes past what D1 approved** (*he confirmed it 12/23*)**:** NCT07357519 has three such lines, and judged as
written, "Prior therapies" could have told Jess's family that her chemo stands in the way.
The silence key is `demo/development/silence-key.json`; the test is `tests/demo/test_roles.py`.

## 5. The judgment call (step 3)

### 5.1 What is sent

- **One call per trial per list, at most 25 judged lines.** A longer list is cut between groups, never inside one unless
  the group alone passes 25. The benchmark's largest call held 29 rules, so no call here is larger than what was
  measured. *Estimated:* about 80 calls.
- **What each call holds:** the numbered story; the trial's title and conditions; **the whole list as an outline** with
  its headings, lead-ins and notes, so the model can see what is an alternative to what; and the positions to judge.
- **No consent sentence** (Part A D6) and no fact that is not in the story.

### 5.2 What the prompt must say

Two system prompts, inclusion and exclusion, as NIH's are, with NIH's labels ("included", "not excluded" and the rest).
**Code turns those into the site's four labels**, so the model never handles the double negative. It must say:

1. **Silence is "not enough information"** (D3), with examples of what parents leave out: lab values, doses, infections,
   allergies, pregnancy. NIH's line to the contrary is dropped.
2. A label other than "not enough information" names the story sentences it rests on.
3. **Alternatives** (D4): if any one of several lines is enough and the story fits another of them, or the line is for a
   group or age the story's child is plainly not in, the label is "not applicable", with the sentence that shows it. **If
   the story fits none of the alternatives, each is judged as it stands**, so a trial for relapsed disease still says so.
4. What the timing flag means: the rule turns on how long ago something happened, or on something that can change.

### 5.3 What comes back

A fixed JSON format, one item per position, fields in this order so the reason comes before the label: `position`,
`quote` (the whole line, copied), `reason` (one or two sentences, kept in the record, never shown), `sentences`, `label`,
`timing`, `option`.

## 6. The judgment checks, in code (step 3)

In this order. A line that fails 1-4 gets **no label and no explanation**; its card shows the rule, "no explanation is
available for this rule", and the standing question.

1. **The reply is whole:** it finished, parses, came from the model asked, and has each position once. A position
   missing or repeated fails alone, not the whole call.
2. **The label belongs to the list**, compared without regard to capitals (§2).
3. **The quote is this line's own text**, word for word after spacing is evened out. Stricter than `07` §12's "in the
   trial record": a rule quoted from elsewhere in the trial means the wrong rule was judged.
   *Changed 12/23, in development:* a quote may leave out the trial's own number at the front ("4.", "b)"). Haiku dropped it
   from the same nine lines in two rounds, told not to in the second; about a quarter of the shown rules start with one, and
   the words after it still say which rule was judged. Nothing else may differ.
4. **Every cited sentence exists** in the story.
5. **The evidence rule (D2):** any label but "not enough information" with no cited sentence becomes **"The story doesn't
   say. Ask the care team."** The original is kept, and the changes are counted by label.
6. **A warning, not a failure:** every judged line under one lead-in came back "not applicable". Either the alternatives
   rule went wrong or the trial has a group the split does not show. It is marked on the sheet (§11).

## 7. The explanation call (step 4)

- **One call per line (D5)**, only after its judgment has passed §6.
- **It sees only:** the line, its headings and lead-ins, and which list it is on; the final label in the site's words;
  the cited sentences in full; the timing and option flags; and the story's first sentence, so it knows the child's name.
  **It never sees the judgment's `reason`**, which no check has verified, nor the rest of the story.
  *(Changed 2026-12-23, after `dev-3`: from `explanation-v2` it sees **the whole story**, with the cited sentences in a slot
  of their own. Shown only a part, it told readers the story "does not mention any chemotherapy" when it does. Still never
  the `reason`.)*
- **It returns** four fields: `label` (repeated back), `means` (what the rule means, one or two sentences), `story` (what
  the story says about it, one or two), and `ask` (one question for the care team, or empty). `ask` is required when the
  label is "may stand in the way" or "the story doesn't say", or the timing flag is on. *(Changed 2026-12-23: the timing
  flag asks for no question when the label is "doesn't seem to apply"; it made the model ask whether another illness's
  rule could come to apply to the child.)*
- **The prompt must say:** plain words, about a sixth-grade level; the child by name, never "the patient"; the trial's own
  numbers; no advice, no odds, no comfort and no alarm; `planning/06` §4.1's words are never used, with the wording to
  use instead (a "matched donor" is "a donor whose tissue type is close"); a timing rule is one that may be met later; an
  option is "one of several, and only one has to fit".

## 8. The explanation checks, in code (step 4)

### 8.1 Failures: the explanation is not shown

The reply is whole; the label matches the judgment's; `ask` is there when §7 requires it; **no "never" word**
(`wording.check`; its rule about the first "trial" on a page is Phase 6's).

### 8.2 Warnings: marked on the sheet for him

A number that is in neither the rule nor the story *(2026-12-23; first written as the cited sentences)*; Flesch-Kincaid above grade 8; more than 80 words; "the
patient". These can be fine, so he decides.

### 8.3 Reading level

**Our own short module, standard library only**, for Flesch-Kincaid per explanation and SMOG per trial page, so CI can
recompute both with nothing to download. Its syllable counts are compared once with `textstat`'s on the development
explanations. If the two medians differ by more than half a grade, ours is fixed before the build. The target stays
`planning/06` §9's: a median at or below grade 8 on SMOG across trial pages, with the whole spread published.

## 9. Development, on trials nobody is shown (steps 3-5; D6)

- **The trials:** for each story, the two passed trials that come next in Part A's draw order after the eight shown:
  NCT04065399, NCT04195633; NCT07242963, NCT07087002; NCT02013336, NCT01109394; NCT02508038, NCT05400603. They hold 242
  rules. No one chose them, and the prompts are never tuned on a page a family will read, so the build's check counts are
  a first look.
- **The silence key, before the first call:** Opus marks, for each of those lines, whether the story says anything that
  bears on it. It is Claude's reading and is **never published as an accuracy figure**. Its one use is to count
  reassuring labels on lines where the story is silent, which is the mistake this part exists to prevent.
- **On Haiku 5.5 by Batch:** the first Batch is two requests, to prove the format is accepted with our settings. Then
  rounds on one trial a story, then all eight. Each prompt change is a new version file with a line saying why.
- **The rehearsal on Sonnet 5.5:** NCT07087002 and NCT02013336 (56 rules), judged and explained. Haiku and Sonnet do not
  behave alike (Haiku thinks at length; Sonnet hardly at all), so the build model is tried before the build. It also
  measures the cost per line that §10.2's check needs.
- **Ready to build means:** every reassuring label on a silent line has been read, and led to a prompt fix or a
  corrected key; no whole call failed; and he has read about 20 rehearsal explanations and says they are right for the
  reader. No percentage is set, because Part A's 98% trigger showed how a number picked in advance can miss the point.

## 10. The build (step 6)

### 10.1 The runner

- **New code in `src/nightingale_coxcomb/demo/`:** `roles.py`, `requests.py`, `judgments.py`, `explanations.py`,
  `reading.py`, `records.py`, `review.py`, `run.py`. Only `run.py` talks to the API, through the client
  `run/backends.py` already makes. Nothing in `instrument/` changes, so the locks stay green.
- **It can only read `demo/`.** A test fails if it imports the test set or opens a benchmark patient.
- **`run/spend.py` learns lines 5 and 6** and changes nothing for 1 and 2. Line 5 and the rehearsal are checked by true
  worst case against their line. The build is checked by projection (the rehearsal's cost per line x lines x 1.5). Every
  Batch's worst case is still checked against the balance and both monthly limits, and each waits for his typed yes.
- **Saved before it is read:** `demo/runs/<run>/` holds, per Batch, the requests as sent, the replies as returned and the
  provenance, each file written once. `runs-check` is widened to cover it. One file per Batch, not per request, because a
  build is about 970 requests.
- **`demo/build.toml`** names the run the site uses, its model, effort (`high`, the benchmark's), `max_tokens`, and the
  hashes of the prompts, roles, stories and splits.
- **`make demo-check`, already in CI, also rebuilds every record** from the saved replies and fails on any difference.

### 10.2 What it should cost

*Estimated* from the benchmark's 62 tokens a rule, plus the quote, at Batch prices:

| Piece | Calls | Estimate | Line |
|---|---|---|---|
| Haiku development, about four rounds | up to 1,000 | $0.40 | 5 (cap $0.50) |
| Sonnet rehearsal, 56 rules | about 60 | $0.20 | 6 |
| **Build: judgments** | about 80 | $0.85 | 6 |
| **Build: explanations** | about 890 | $1.70-2.00 | 6 |
| **Line 6 with one build** | | **about $2.75-3.05** | cap $5.00 |

After it, the project stands at about $11.50 of $30, under the $15 re-plan point.

***Corrected 2026-12-23, after `dev-5`: the explanations were estimated too low.*** The prompt is now about 3,300 input
tokens a call, almost all of it the same instructions sent about 880 times: about $2.90 of input alone. Re-estimated from
`dev-5`'s counts, **one build is about $4.35 if Sonnet hardly thinks, and up to about $9.50 if it thinks as long as Haiku**.
The runner checks 1.5 times the projection against line 6's room, so **even the lower figure would be refused**. The rehearsal
gives the real cost per line; then he decides between a higher cap for line 6 and fewer, larger calls.

**Worst cases against the balance:** all judgments at 6,000 tokens a reply is about $2.65; all explanations at 800 is about
$4.90, against about $6.20 left by then. It fits. If the rehearsal calls for a higher `max_tokens`, the explanations go
in two Batches. The final `max_tokens` is 1.5 times the longest rehearsal reply, rounded up to the next 100.

### 10.3 The order

Judgments for all 32 trials in one Batch; §6's checks; then the explanations in a second. Two yeses. **A line that fails
is not asked again (D8).**

### 10.4 A second build

By the scope doc's rule, only if the first cost $2.50 or less. **The estimate is above that, so plan on one build.** That
is why development is on Haiku and the rehearsal comes first. **Whether to rebuild is decided before he starts reading**,
because a rebuild would throw his read away.

### 10.5 After the rehearsal: Sonnet writes both, line 6 grows, the instructions are cached (2026-12-23)

**Measured on the rehearsal's 58 lines:** judging costs $0.00102 a line, about $0.89 for the build's 869. An explanation
costs $0.0049, about $4.32 for at most 879. **About $5.20 in all**; the runner's 1.5 times is about $7.81.

**Haiku was tried for the explanations** (`dev-6`, the same 58 rules), because it would have made the build about $1.30. All
58 passed the code checks, but one was backwards: the rule against pregnancy or breastfeeding became "It can't include a
child who is not a female who has just had a baby". No code check can see a rule turned around. **He chose Sonnet.** One
in 58 is a small sample, so it shows that this can happen, not how often. Sonnet had none in its 58, which does not
prove it has none in 879: **the Opus read (§11) looks for reversed rules on purpose.**

**What changes:**

- **Line 6's cap is $8.50 and line 2's is $9.50** (`planning/03` §4); the total is unchanged. One build, no second (§10.4).
- **The build's explanation calls ask for prompt caching.** The instructions are the same in every call; the text the model
  reads does not change by a character. Read back they cost 0.05 times the input price, written 1.25 times (docs, read
  12/23). In a Batch, hits are "best-effort", 30% to 98% by the docs, so this *might* save from about $0.30 to about $2.20.
  The projection assumes no saving, and the worst case prices every token as written. The ledger charges cached tokens at
  their own prices.
- **`max_tokens`: 10,000 for judgments, 2,000 for explanations** (*6,000 and 1,600 until `rehearsal-3`*). The rehearsals'
  largest call held 16 lines and once took 257 tokens a line; the build's hold up to 25. At 1.5 times that, one could need
  about 9,600. A cut-off reply is final, and unused room costs nothing. Explanations: 1.5 times the longest, 1,280.
- **Re-measured on `rehearsal-3`:** v5 is a longer prompt, so an explanation costs $0.0055 without caching, about $4.88 for 879,
  and judging about $1.00. **The build is about $5.90, not $5.20.** It takes the project past the
  $15 re-plan point; he approved that on 12/23 (`planning/03` §4). All the explanations at 1.5 times would not fit line 6's
  room at once; each Batch is checked on its own, and the measured cost fits with about $1.80 to spare.
- **The explanations go in several Batches** (`--limit`), because their worst case together is over the balance. No top-up.

## 11. The read (step 7; D7)

> **CHANGED 2026-12-23 ~4:15 PM (his, before the build): §11.1 replaces "he reads every explanation".** He judged 879 too many to
> read, and asked for an outside model in that role. The rest of this section stands where §11.1 does not change it.

### 11.1 Two models read every explanation; a third settles what they disagree on

***As it stands since 2026-12-23 ~6:50 PM (his decision).*** *Until then it had him read 20 cards at random and the disputed ones.
Three disputed cards were put to him. They turned on medical fine print, which he is not trained to referee, and there is no clinician on
this project. What changed and why is in §18g.*

1. **Opus reads every one, and GPT-6.2 Sol reads every one**, through `review.py`: beside the rule, its headings, the label and the
   whole story. Known mistakes are planted in what the outside models are sent, and how many each catches is published.
2. **Every finding is checked against the rule and the story** by Claude. **A serious one that holds means the explanation is not
   shown:** the card has the rule and "no explanation is available for this rule". Nothing is rewritten or asked again (D8).
   **A wrong label is handled the same way** (his decision, after the build): the trial's rule, with no label and no explanation.
3. **Where Sol called something serious and Claude did not, or was unsure, a third company's model decides**: Gemini 4 Hydrogen. If it
   says the objection holds, the card is withheld.
4. **No person reads the explanations.** The site says exactly this: a model wrote them, code and three other models checked them, and no
   person and no doctor did. **A model's read is never recorded or described as a person's.** The wording on the page is his.

**What is given up:** a person reading the words a family may see. What still stands: the stories are made up, the trial's own rule
is always beside its explanation, and the page says who read what. Sonnet and Opus come from one company; the other two readers do not.
`planning/04` §3.1's look at every page before launch is a separate check, and is Phase 7's.

### 11.2 As approved with the doc

*The signed sheet a trial below was replaced by §11.1 and was never used; §18d says what was built instead.*

- **First, Opus reads every record** in fresh sessions, looking for three things: an explanation that says something the
  rule doesn't, a cited sentence that doesn't support its label, and wording a parent could take as a verdict. It writes
  marks on the sheets and changes nothing. It is Claude checking Claude, so it never counts as the read.
- **The sheets:** one Markdown file per trial, `demo/review/<run>/<NCT ID>.md`. For each line, in the trial's order: the
  rule with its headings and lead-ins, its list, the label (and what it was, if the evidence rule changed it), **the
  cited sentences in full**, the explanation, and any warning or Opus mark.
- **He asks three questions of each:** Does it say what the rule says? Does the sentence support the label? Would it
  frighten or comfort someone wrongly? **"Not sure" counts as no.**
- **He writes only exceptions:** an `x` beside anything that should not be shown, with a word on why if he likes. At the
  bottom of each trial he fills in `Read by:` and the date. **That line is what makes the trial's explanations
  showable.** An unsigned trial shows its rules with "no explanation is available for this rule".
- **Order:** leukemia, neuroblastoma, osteosarcoma, then medulloblastoma, the longest by far (347 of the 861
  rules). He can stop anywhere, and what is unread is simply not shown.
- **How long:** *estimated,* 90,000 to 100,000 words with the rules and cited sentences included, so **roughly 7 to 10
  hours**, best spread over several days. The first signed trial gives a real rate.

**What his read cannot do:** he is not a clinician, and neither is Claude. It catches an explanation that departs from the
rule's words or the story's. It may not catch a medical subtlety. The site already says no doctor has checked these.

## 12. The demo record (what Phase 6 reads)

`demo/records/<NCT ID>.json`, one per sampled trial, with a schema version. **Header:** the story and its version, the NCT
ID and title, the snapshot date, the model, and the hashes of the prompts, roles and split. **Then one entry for every rule
and lead-in, in the trial's order:**

- position, kind, role and list, the text, and the positions of its headings and lead-ins;
- the judgment: the model's label, its reason, the cited sentences, the flags, **the site's label**, and whether the
  evidence rule changed it;
- the explanation's three parts;
- each check's result and each warning; the reading level;
- the models that read it, by name, and in each record's header that no person did; `shown` for the explanation, `label_shown` for the label;
  and, when not shown, why (*changed 2026-12-23 with §11.1*).

`shown` is true only if every check passed, both models read the card, no finding stands against it, and all three reads of §11.1
are finished. **The model's `option` flag is left out** (§18c: it is wrong on some rules). A test proves that every rule and
lead-in in a split file is in its record exactly once.

## 13. What this part publishes

Added to `demo/summary.json` and `docs/phases/evidence/phase-5/part-b-figures.md`:

- **`planning/07` §12's figures:** the quote, label-match and evidence shares; reading level with its spread; how many
  explanations a person read, of how many;
- **beside them:** the evidence rule's changes by original label; lines by role; failures by check; labels by story, for
  the methods page only, **never beside a trial** (Phase 6 decision 2); `x` marks; cost and tokens.

**No accuracy figure.** The demo has no answer key, and the development key does not become one.

## 14. The plain-English explanation

The second half of `docs/demo-explained.md`, written as the part goes: why a story's silence is not reassurance; why the
label is settled and checked before the explanation is written; what the checks can and cannot catch; what a reading-level
formula measures. Three or four questions at the end, as in the first half.

## 15. Carried to Phase 6 (amended on approval)

- **Fixed strings that are his to write:** a note's place on the page; the `against_list` line; "one of several, and only
  one has to fit"; "the trial lists no rules here".
- **A requirement lead-in gets its own card** and still appears above its bullets.
- **The methods page says:** the benchmark's Sonnet score was measured with NIH's prompt on adult notes, and the demo uses
  a different prompt (D3), so **that score does not describe the demo**; "may stand in the way" was right 27 times in 68
  on the benchmark even with a sentence cited; which lines are judged was decided by reading, with the list published.

## 16. Decisions for him (**taken 2026-12-23: (a) on all eight**)

Each has my recommendation first, and why.

1. **D1: which lines get a label** (§3 items 2-3, §4).
   - (a) **Recommended: the roles file.** Lead-ins that state a requirement are judged. Notes and exceptions are shown
     without a label. Lines that read against their list get "the story doesn't say". It fixes the clearest hole Part A
     found and stops exceptions from being judged backwards. The cost is about 50 more cards, and that a reading decides.
   - (b) Judge the innermost bullets only, as now. Simpler, but the page would say nothing about "must be recurrent", the
     rule that matters most for Sam in that trial.
2. **D2: how far the evidence rule goes** (§2's table, §6).
   - (a) **Recommended: every label needs a sentence**, or it becomes "the story doesn't say". Uncited "may stand in the
     way" was wrong 14 times out of 14.
   - (b) Only the reassuring label, as `planning/06` §4.2 has it now.
3. **D3: the demo's prompt says silence means "the story doesn't say"** (§3 item 4).
   - (a) **Recommended: yes, and drop NIH's line that says the opposite.** It is the direct cause of the problem the
     evidence rule only half catches. The cost: the benchmark's score no longer describes the demo's prompt, and the site
     must say so.
   - (b) Keep NIH's wording and rely on the evidence rule and his read.
4. **D4: alternatives** (§3 item 1, §5.2).
   - (a) **Recommended: when the story fits one of several options, the others read "Doesn't seem to apply to this
     story"**, and the explanation says only one has to fit. The risk is a model that uses it too freely, so it needs a
     cited sentence and §6's warning looks for it.
   - (b) Judge each option alone. Sam's page would then say six tumor types he doesn't have "may stand in the way".
5. **D5: one explanation call per rule, or one per group of rules.**
   - (a) **Recommended: per rule**, about $1.70-2.00. Each explanation can use only its own sentences, so a fact from one
     rule cannot slip into another's.
   - (b) Per group of up to 25, about $0.95. That leaves room for a second build, but gives up that guarantee, and no
     check in code would catch a slip.
6. **D6: develop on eight trials nobody is shown, then rehearse on Sonnet** (§9).
   - (a) **Recommended: yes.** About $0.20 more, and the published check counts stay honest.
   - (b) Develop on the shown trials, as the scope doc allows. It fits those pages better and flatters the counts.
7. **D7: how he reads** (§11).
   - (a) **Recommended: one sheet per trial, `x` only what is wrong, sign each trial.** Opus reads first and marks what to
     look at.
   - (b) The same, but he reads **before** seeing Opus's marks. More independent, and slower.
   - (c) A tick on each of about 890 lines. A stronger record, and a lot of ticking.
8. **D8: a line that fails a check** (§10.3).
   - (a) **Recommended: it is not asked again.** Its card shows the rule and "no explanation is available for this rule".
     Asking until something passes would make the published counts mean less.
   - (b) One retry, counted and published.

## 17. Smaller choices (any of them his to overrule)

- **Sonnet 5.5, not 5.6.** 5.5 is his decision and the model the benchmark measured. 5.6 costs the
  same, and nothing here has measured it.
- **The four site labels stay as they are** (`planning/06` §4.2). D4 uses one of them; it adds none.
- **The review sheet is Markdown**, not a small web page. It is less pleasant to read and needs almost no code.
- **Everything goes by Batch**, development included, so there is one path to test.
- ~~**`benchmark/prices.toml` gets today's date** at step 2; its figures were re-read this morning and did not change.~~
  *Not done (12/23, §18a):* many tests load the committed file at a fixed earlier date, which the loader then refuses. The
  file dated 12/10 is accepted **through 2027-01-09**; it only has to change if a paid call is wanted after that.

## 18. Order of work

| Step | What | Who | His commit |
|---|---|---|---|
| 0 `[done 12/23]` | He takes D1-D8; the amendments and patches (§3) | him; Opus | with step 1 |
| 1 `[done 12/23]` | `demo/roles.json` for the 32 shown and 8 development trials, and its test; the silence key; he looks over the roles | Opus; him | yes, **before any prompt** |
| 2 `[done 12/23, `cb7772b`]` | The code: requests, checks, records, sheets, runner, the spend lines, tests on fakes; `prices.toml`'s date | **Sonnet from a `scratch/` prompt; Opus reviews** | yes |
| 3 `[done 12/23: judgment-v5]` | The judgment prompt, developed on Haiku | Opus; his yes per Batch | with step 4 |
| 4 `[done 12/23: explanation-v4]` | The explanation prompt, developed on Haiku; the reading-level comparison | Opus; his yes per Batch | yes |
| 5 `[done 12/23]` | The Sonnet rehearsals; an outside model read the explanations in his place; `build.toml` | Opus; GPT-6.2 Sol; him | yes, before the build |
| 6 `[done 12/23]` | **The build**: two Batches, the checks, the records | his yes, twice | yes |
| 7 `[done 12/23]` | Opus's read and GPT-6.2 Sol's; Gemini's of what they disputed (*changed 12/23, §18g*) | Opus; GPT-6.2 Sol and Gemini, his yes | yes |
| 8 `[done 12/23]` | The figures, the explanation's second half, the audit, Phase 5's close | Opus; him | the close |

**While he reads**, Phase 6 can start: the previews use made-up records, and its results and methods pages need nothing
from here (Part A's D8).

**The calendar:** Part A's §16 gives this part 4-6 days, landing 12/26-12/28, for a v1.0 between 1/05 and 1/13 against the
1/17 target. *Still an estimate.* His read is the longest piece, and the likeliest to run over the holidays; that costs
little, because Phase 6 does not wait for it to finish, only to close.

### 18a. Step 2 as built, 2026-12-23

Built by Sonnet from a `scratch/` prompt, reviewed by Opus. **No call was made, no prompt text exists, $0 spent.** Every
module of §10.1, and four it did not name: `inputs.py` (stories and titles), `runfiles.py` (reads and checks a run's
folder), `build.py` (`build.toml`), `report.py` (the development report). Commands: `run-submit`, `run-collect`,
`run-report`, `review-sheets`, `records`.

- **Built over the real trials with a placeholder prompt:** 79 judgment calls for the 32 shown trials (869 lines) and 19 for
  the eight development trials (239 lines), each line asked about exactly once.
- **What the review changed:** a send that did not finish now says to look in the Console before the yes, because the API may
  have taken it; the build's first yes shows the projection for both stages, since the explanations come out of the same
  cap; `demo-check` reads the sheets before any record exists; a sheet survives what an editor does to line ends.
- **Known and accepted:** the process being killed between the API taking a Batch and its ID being saved is the benchmark
  runner's gap too, and no file can close it. An error that is our request's fault stops the run for good.
- **The runner reaches one test-set module,** `testset.trial_info`, through Part A's locked `known_answer.py`. It reads NIH's
  trial file and holds no patient; a test holds it to that one.
- **`max_tokens`:** the defaults are §10.2's 6,000 and 800. Development passes 16,000 and 4,000 instead, because a cut-off
  reply is final (D8), Haiku may think at length, and at $0.25 a million tokens the room costs almost nothing.

### 18b. Step 3 as it goes: the judgment prompt on Haiku

| Run | Prompt | Lines | Charged | What it showed |
|---|---|---|---|---|
| `dev-1` | v1 | 115, four trials | $0.03 | Effort and the fixed format work together in a Batch. Silence held. **One dangerous error:** a rule about a second cancer was read as Nora's own leukemia. A fifteen-year-old's age was taken as proof she is not pregnant. Nine quotes failed for a missing "1." |
| `dev-2` | v2 | 239, all eight | $0.03 | Those errors gone, on trials the prompt had not seen as well. New: relapsed-only lines came back "not enough information" for a child just diagnosed; "histologically confirmed" was called unknown. The silence key was corrected on two lines (its file says which). One reply used 15,400 of its 16,000 tokens |
| `dev-3` | v3 | 239, all eight | $0.03 | Six labels changed from `dev-2`, all six intended; no failed line, no silent line with another label. **Step 3's prompt is v3**, until the Sonnet rehearsal |
| `dev-4` | v4 | 135, four trials | $0.02 | Its one new sentence worked: no line about returned cancer is marked as timing. **But six silent lines came back "not applicable"** (treatments the story does not mention), where `dev-3` had none under nearly the same prompt, and 12 labels moved in all. So one clean round does not prove a prompt; the rehearsal should measure how steady Sonnet is. v5 says an unmentioned treatment is unknown |
| `dev-5` | v5 | 194, seven trials | $0.03 | All six back to "not enough information"; no failed line. Two silent lines were flagged, neither reassuring. **One slip toward reassurance:** Nora's "blasts ≥5%" called met with no number in the story, which the prompt already forbids. Of 135 lines judged in `dev-3`, `dev-4` and `dev-5`, 120 kept one label throughout, under slightly different prompts |

**Step 3's prompt is v5.** Haiku development stops here (he and Claude set that limit, 12/23): what is left looks like the model
varying, not a gap in the prompt, so the question is how Sonnet does. **The rehearsal's judgments are run twice** to
measure that, a small addition to §9.

**Step 4, the explanation prompt on Haiku.** A new explanation prompt needs a new run, which judges first.

| Run | Prompt | Lines | Charged | What it showed |
|---|---|---|---|---|
| `dev-3` | explanation v1 | 239, all eight | $0.09 | Read in full by Claude. Ten failed on never words, all in harmless senses ("fight germs", "arms or legs"). About 100 ran past 80 words. **Two dangerous kinds:** false statements that the story "does not mention" something it does, because the model was shown only part of it; and a question that hinted a rule for returned cancer might be met after Sam's treatment. About 70 filled a silent answer with the child's age or home |
| `dev-4` | explanation v2 | 135, four trials | $0.06 | Read in full by Claude. Two failed: "matching", and one reply cut off at 3,500 tokens. Median 53 words (75 before), one over 80. No false "does not mention" and no hint of a return found. Left: a few badly aimed questions ("Is Jess pregnant?") and hints of tests the story does not have. SMOG by trial 8.5 to 9.3, still above the target of 8 |
| `dev-5` | explanation v3 | 194, seven trials | $0.09 | Read in full by Claude. **None failed a check.** Median 52 words; longest reply 3,094 tokens. SMOG by trial 8.3 to 10.0. One false statement about a child: Jess's "remaining" bone cancer. A few smaller slips; `CHANGES.md` lists them. v4 repairs them and is first tried in the rehearsal |

**Step 5, the rehearsal,** on NCT02013336 (Lily) and NCT07087002 (Sam), 58 judged lines:

| Run | Model | Prompts | Charged | What it showed |
|---|---|---|---|---|
| `rehearsal-1` | Sonnet 5.5 | judgment v5, explanation v4 | $0.35 | Read in full by Claude, who agreed with all 58 labels. One explanation of 58 failed ("infection-fighting"). Nothing false about either child found. Median 52.5 words; SMOG 9.1 for both trials. Slips: a birth-control rule for those old enough now became "children who could become parents someday"; one "we" |
| `rehearsal-2` | Sonnet 5.5 | judgment v5 | $0.06 | **All 58 labels the same as `rehearsal-1`'s** |
| `dev-6` | Haiku 5.5 | the same | $0.04 | The same 58 labels again. None failed a check, nothing false about either child found, but **one rule explained backwards** (§10.5), and one condition called "harmless" with nothing behind it |

**The read of about 20 explanations was made by an outside model instead (his, 12/23).** GPT-6.2 Sol read all 58 for $0.09 (line 7);
it caught the worse of two planted mistakes and found problems Claude had missed, chiefly waits counted to the wrong
moment. What was taken is in `docs/phases/evidence/phase-5/rehearsal-review-resolutions.md` and became `explanation-v5`.
**`rehearsal-3` tries v5 before the build**, on the same two trials, because a build's prompt cannot be changed once its
first explanation is sent.

**`rehearsal-3`, $0.40, both stages read in full by Claude.**

- **Labels:** 57 of 58 as in both earlier rounds. The one that moved: "at least 6 weeks following craniospinal radiation" came
  back "not applicable" because Sam's radiation has not started, though it starts within days. **For the Opus read: every
  waiting-time rule about a treatment the story says is planned.** The prompt is not changed for one slip in 174.
- **One judgment reply took 4,109 tokens for 16 lines** (2,342 was the longest before), so the build's limit is raised (§10.5).
- **Explanations, v5:** none failed; median 54.5 words, max 71; SMOG 9.3 and 9.5. No rule told backwards. Options, birth
  control and enrollment deadlines now read as the rules do, and "strong" and "dangerous" are gone.
- **Left, for the reads to catch:** one false statement about Sam ("first treatment has not begun", when he has had surgery);
  "The full rule lists more" on three rules that have no more; CAR therapy still "a child's own" cells; old headaches still
  brought up on the rule about pressure now; and one odd line ("the story calls him a boy's name").
- **Prompt work stops here.** v5 is the build's (`demo/build.toml`).

**Reading level against `textstat` 0.7.13 (§8.3), 2026-12-23,** on the 373 whole explanations of `dev-3` and `dev-4`:
Flesch-Kincaid medians 7.30 (ours) and 6.90 (theirs), then 6.88 and 6.53. Both are within half a grade, and ours reads
higher, the stricter side. Run in a throwaway environment, since deleted.

Each version's reasons are in `demo/prompts/CHANGES.md`.

### 18c. Step 6 as it goes: `build-1`

**Judgments, 2026-12-23, $0.98:** 79 replies of 79, none cut off, 869 lines. Checked by Claude before any explanation was sent:
every label that says more than "the story doesn't say" (301), and the 242 of the 562 silent ones that cite a sentence, each
with its reason; the other 320 by the start of the rule only.

- **16 lines failed a check and get no label** (D8). Eleven are one call, NCT04978727's exclusion list: the model put the lead-in
  into two quotes, then left out nine lines. The other five are small misquotes, one of them on that trial's inclusion list. 863
  explanations are left to send, not 879.
- **No rule is called met on a number the story does not give.**
- **Seven labels look wrong, for the reads to settle:**
  - NCT05096481, positions 10 and 11: a wait after radiation called "doesn't seem to apply" because Sam's has not started, though it
    starts within days. The kind `rehearsal-3` showed.
  - NCT07573111, positions 3 and 7: both reason that a transplant is "not plausible" for Nora. The story does not mention one, so both
    should be "the story doesn't say".
  - NCT06465199, position 34: "doesn't seem to apply" because no disease in the brain is mentioned. Silence read as "no".
  - NCT07172958, positions 28 and 54: weeks since the last chemo, "the story doesn't say", though Jess is on chemo now. The same kind of
    rule for Nora (NCT03125642, position 48) came back "may stand in the way".

**Explanations, Batch 1, 2026-12-23: 100 sent, $0.30.** The first six trials, the sixth in part. Read in full by Claude.

- **Caching works:** 97 of 100 calls read the instructions back from the cache, so a call cost $0.0030, not $0.0055.
- None failed a check, no rule is told backwards, and nothing false about a child was found. (The "only one has to fit" fault below
  was missed on this first read; two of its milder cases are in this Batch.)
- **For the reads:** two badly aimed questions, both in NCT03125642: position 22, "Has Nora had any other cancer besides leukemia?",
  and position 48, "How long has Nora been off chemo", when she is on it. NCT01356290 position 2 does not say that its stratum is
  marked completed. "The full rule lists more" still appears where there is no more (NCT03125642, position 51).

**Explanations, Batches 2 and 3, 2026-12-23: 400 sent, $1.08, then 363 sent, $1.08.** All 863 are in. **The build cost $3.44**
against the $5.90 planned; the project is at **$13.07 of $30**. The last Batch cost about as much as the larger one before it
because its replies were longer (418 output tokens a call against 355); caching worked the same in both.

**Code checks on all 863:** one failed, NCT07477457 position 32 ("rule out", a never word), so it is not shown. None was cut off. 13
warnings of a number not in the sources, each looked at and harmless ("15" for "fifteen"). Median 54 words; SMOG 7.7 to 10.9 by
trial against the target of 8.

**Opus's read of all 863 is done** (§11.1 item 1). No limit, number or waiting time was found told backwards. One fault runs across
trials:

- **"Only one has to fit" is said of rules that must all be met.** The judgment call marks a line as one of several options, the
  explanation repeats it, and no code check covers it. All 212 lines so marked were checked against their headings and lead-ins.
  - **Nine where it matters**, because the child could be in that group or the rule stands alone: NCT07477457 positions 6, 12, 13 and
    15 (one cohort's whole list; Jess seems to fit that cohort for 12, 13 and 15); NCT05096481 positions 10 and 11, and NCT04978727
    positions 59 and 60 (two waits after two kinds of radiation); NCT06528496 position 3. **Claude calls these serious: under §11.1
    item 2 they would not be shown.**
  - **About 17 milder ones**, where the group is not the child's and the label is right: the rule is required inside that group
    (NCT04978727, NCT05096481, NCT06465199, NCT06013423). Two more, NCT01853631 positions 4 and 14, have their choices inside one line.
  - **For Phase 6:** the record's `option` field has the same fault. No page may say "only one has to fit" from it.
- **Smaller, for the reads:** NCT07698899 position 39 lists Sam's headaches and double vision, which were before surgery, as if they
  were now, beside a rule on fluid in the brain. NCT06323044 position 5 says the child must speak English or Spanish, in a trial whose
  other rules are about the parent. NCT07188532 position 16 and NCT07390539 positions 70 and 71 say "only one has to fit" of an
  exclusion, which reads as comfort. NCT06528496 position 6 adds "not yet standard". NCT07573111 position 9 asks about either of two
  medicines where the rule says both.

### 18d. Who read what, as built, 2026-12-23

*As first built; the sheets were taken out the same evening (§18g).* Built by Opus, $0. `demo/reads.py` is new; `review.py` and the
read half of `records.py` are rewritten.

- **`demo/review/<run>/reads.toml`** holds each model's read, under a name from a fixed list, and each finding that holds. A finding
  either withholds the card (a wrong label takes the explanation with it; a wrong explanation leaves its label) or sends it
  to him.
- **A person's read is only ever a filled-in sheet:** `person-20.md`, and `person-disputed.md` if any card is sent to him. One answer
  a card, yes or no, and no notes. A sheet counts only when every card is answered and it is signed and dated. A model's name on
  `Read by:` is refused.
- **The 20 are drawn from the cards both model reads left standing**, since they ask what those reads missed. The seed was fixed
  before the build; this way of drawing with it was written after, and it is the repo's usual one (a hash of the seed, the trial and
  the position). No sheet can be made until both model reads are in, and a finding added after he has answered is refused if it
  would change his cards.
- **More than one "no" among the 20 hides everything**, as §11.1 item 4 says.
- **The 32 records are written and nothing in them is shown yet.** Of 1,001 rules and lead-ins: 122 need no explanation, 16 failed the
  judgment's checks, 1 the explanation's, 14 are withheld on Opus's findings (7 labels, 7 explanations), and 848 wait for the reads.
- **Tested by breaking it:** 15 deliberate faults, one at a time. The tests caught 14; the fifteenth (a label shown before the reads
  were finished) has a test now.

### 18e. The outside read, set up 2026-12-23 (written before it was sent)

- **What is sent:** all 862 explanations, in 16 chunks of 46 to 59, one story each, with the rule, what stands above it, the label
  and the whole story. The files are in `evidence/phase-5/build-review/`: `brief.md`, `inputs/`, and `key.tsv` (not sent), which
  says what each item is.
- **Eight mistakes are planted,** two a story, each a real explanation of `build-1` with one thing changed: a limit turned round, an
  exclusion told as a requirement, silence told as fact, silence labeled as good news, comfort with nothing behind it, a rule's
  reach widened, and two allowances reversed. Each sits in another chunk than its original, which is read too.
- **Opus's 14 findings go in unmarked,** so there are two measures: how many of the eight it catches, and how many of the 14. The
  brief does not name the "only one has to fit" fault, so it is not a fair test of a reader who was told.
- **The brief differs from the rehearsal's in three ways:** it asks for no rewrites (none were used), it says what is already settled
  (the rehearsal's "not taken" rows), and it defines *serious* as believing something false about the trial or the child.
- **`review.py` has a new command, `chunks`:** one yes, one typed key and one test call for all 16, under a cap no yes can raise.
  Cap $1.60; *estimated* $1.10 to $1.35, line 6.

### 18f. What the outside read found, 2026-12-23

GPT-6.2 Sol, effort `medium`, 16 chunks, **$0.94** (line 6). Replies: `evidence/phase-5/build-review/sol/`. It accounted for all 870
items, and every finding was checked by Claude against the rule and the story: `resolutions.tsv` there has each one's outcome.

- **The measures.** It caught **8 of the 8** planted mistakes. Of Opus's 14 findings it raised the same fault in **12**. It flagged
  one more for another reason (NCT07573111 position 3) and passed one (NCT07172958 position 28). The planted ones were made to be
  clearly wrong, so 8 of 8 says little about subtle ones.
- **It is much stricter than Claude.** It flagged 288 real cards, 230 of them *serious*. Most are a detail left out or a plainer word
  (`allergy` for `allergy or hypersensitivity`), beside the trial's own rule.
- **It found real faults Opus had missed.** 22 more cards are withheld: 6 labels and 16 explanations. Among them: a trial whose
  people are parents, explained as if they were children (NCT06323044 position 5); a birth control and a pregnancy rule left open
  for a nine-year-old; two parts of trials that are closed or completed, not said to be; and nine more of the "only one has to fit" or
  approval kind. One of the 22 (NCT04978727 position 3) neither had flagged: it has the same fault as position 24, which Sol did.
- **Withheld in all: 36 cards,** 13 labels and 23 explanations. **Six more** Claude was unsure of.
- **Not taken as serious: 191 cards** that Sol called serious. 21 of its label findings go against the approved judgment prompt; 34
  findings are about options between groups or age bands, where a child is in only one; the rest are wording, detail or a loose telling.
  **Claude alone made that call, and both the text and the call come from the same company.** §18g is how it was settled.

### 18g. The third read, and no person's, 2026-12-23

**Why.** §11.1 sent him every serious disagreement, expecting a few; there were 191, and six more Claude was unsure of. He agreed to
read ten of the 191. After three he stopped, rightly: the questions were about transfusion wording and steroid exceptions. *His
answers:* one card he read as Sol did (NCT04696029 position 24), and it is withheld. One he would not put before Sam's parents, being about
another cancer, which became a decision for Phase 6: **rules that don't seem to apply sit in a closed section.** The third he let stand.

**What was sent.** Gemini 4 Hydrogen, effort `medium`, 9 chunks: the 197 cards, each with Sol's objection, to be called *holds*, *minor* or
*wrong*. Mixed in, unmarked: the 8 planted mistakes with Sol's true objections, 5 good cards with false objections, and 13 cards that Opus and
Sol had both faulted. `evidence/phase-5/tiebreak/` has the brief, the inputs, the key and the replies. **$0.82 by the ledger**, line 6.

- **On the known answers:** all 8 planted mistakes upheld, all 5 false objections rejected. Of the 13 both models had faulted it upheld 9; those
  13 are withheld all the same.
- **On the 197:** it upheld **21**. The other 176 it called minor (154) or wrong (22), as Claude had. So Sol's *serious* was mostly strictness,
  and Claude had been too lenient on about one in ten.
- **It is not proof.** The planted mistakes are plain ones, and three models can share a blind spot.

**`planning/07` §12 asks how many explanations a person read.** The answer published is none of 804. That doc is frozen by the
`eval-v1` lock, so it is not patched; this section is the record.

**In all, 58 cards are withheld:** 26 labels and 32 explanations. **804 of the 863 explanations are shown.**

**The code:** the sheets and `demo/review.py` are gone (§18d describes them as first built). `reads.toml` has a `[tie_break]` table naming the
cards the third model read; nothing is shown until all three reads are in; each record names the models that read a card and says
`person_read: 0`. `demo/figures.py` counts §13's figures from the saved replies, writes `demo/figures.json` (its own file, since
`summary.json` is rebuilt from Part A's inputs) and the tables, and `demo-check` counts them again. `review.py chunks` waits out a
hold OpenRouter puts on credit, which stopped this run twice.

### 18h. The audit at the close, 2026-12-23

| §19 | Found |
|---|---|
| 1. Every rule and lead-in in a record | **Yes:** 1,001 lines in 32 records, each with an explanation or a reason; a test compares them with the split files |
| 2. Checked or marked, and rebuilt | **Yes:** `demo-check` rebuilds all 32 and the figures |
| 3. Who read what | **Yes, as patched:** Opus and Sol 862 each, Gemini 197, a person none |
| 4. No label without a cited sentence | **Yes:** none of the 1,001 |
| 5. Spend and figures | **Yes:** line 5 $0.42 of $0.50, line 6 $6.01 of $8.50; `evidence/phase-5/part-b-figures.md` |
| *Found at the close* | Version `0.5.0` could not read `build-1`: a run's recorded package version had to equal today's. Fixed, with a test; what was sent is still compared byte for byte |
| 6. Checks, the word check, the explanation | **Yes:** the word check is part of every explanation's checks; `docs/demo-explained.md` is whole. CI is read after the push |

**Below target, and published:** the median trial's explanations read at SMOG grade 9.0 against a target of 8 (4 of 32 trials meet it).
**Not checked by anyone with medical training:** all of it.

## 19. Definition of done (this part's share of the scope doc's)

1. **Every rule and lead-in of the 32 trials is in a record**, with an explanation, a role that explains why it has none,
   or "no explanation is available" (scope DoD 5).
2. **Every record passed its checks or is marked**, and `demo-check` rebuilds all of them from the saved replies.
3. ~~Every explanation that will be shown was read by him~~ **Every explanation that will be shown was read by Opus and by the
   outside model, and by a third where they disagreed; by no person** (§11.1), and the counts are recorded (scope DoD 6, *as patched
   2026-12-23*).
4. **No label but "the story doesn't say" stands without a cited sentence**, proved by a test over the records.
5. **Spend is inside lines 5 and 6** by the ledger, and §13's figures are published (scope DoD 7).
6. **`make check` and CI are green**, the word check runs over every explanation, and the explanation's second half exists
   (scope DoD 8).

## 20. Deliberately not in this part

Any page, card or fixed string (Phase 6); any accuracy claim about the demo; the local model in the demo (closed by its
rule); a new snapshot or a changed story; a second model reading each explanation back to guess its label (it would test
what §3 item 5 says code cannot, but his read and Opus's cover it); a Spanish version.

## 21. What is uncertain, named

- **Whether Haiku's behavior predicts Sonnet's.** The rehearsal is there because it may not.
- **Whether the new silence instruction overcorrects**, so that nearly everything reads "the story doesn't say". That is
  the safe direction, but a page of nothing else helps no one. The rehearsal shows it.
- **How many cards end with "no explanation".** Unknown until the build. If the word check causes many, the prompt was
  wrong, and that should show in development.
- **Effort and the fixed format in one Batch request:** each is documented; the two together are untested here until §9's
  first two requests.
- **Every cost in §10.2**, until the rehearsal; and **his reading time**.

## Sources checked live 2026-12-23

- `platform.claude.com/docs/en/`: `about-claude/pricing`; `about-claude/model-deprecations`;
  `build-with-claude/structured-outputs`, with its `earlier-models` and `schema-rules` pages.
- PyPI's record for `textstat` 0.7.13, and the package itself in a scratch environment.
- In the repo: the 32 split files, the four stories, `demo/sample/`, the snapshot through the locked splitter (counts for
  the eight development trials), and `eval-v1-sonnet`'s replies through the frozen scoring code (read only).
