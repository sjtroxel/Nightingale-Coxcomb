# Phase 6.6 — Your Own Situation (v0.6.6)

> **Scope doc. Drafted 2026-12-27 (Opus). APPROVED the same morning, ~9:23 AM (his):** no label on a real child (decision 1), nothing cut and the launch may move to late January (decision 3), and Anthropic is not written to (Delivers 1).
> **The money (decision 2) was approved ~9:28 AM (his), to be spent sparingly.** Written after he decided, the same morning, that v1.0 must let a family
> put in their own child's situation, before the launch. It was "type your own story", fourth on the after-v1.0 list (`planning/05` §6), which said it needed **its own risk pass**
> first. This doc is that pass. From `planning/00` §4 and §6, `planning/02` §4, `planning/04` §3 and §4, `planning/06` §2 and §4, Phase 5 Part B's doc, Patchwork Assurance's live tool and its spending-safety
> page, and the live checks at the end.
> **Patched 2026-12-30 (his, the IMPLEMENTATION doc's D1, D2 and D5):** no bot check; the daily count is kept in Vercel's own cache; the monthly maximum is $3, since line 10 has held $3.85 since 12/28; no top-up is needed. And one thing this doc missed:
> Vercel's free plan may use what a site transmits to train AI unless that is turned off. His setting is off (he looked that morning).
> **Its companion is `phase-6.5-trial-finder.md`,** which must be built first: this phase adds one thing to the trial pages that one makes.

## What this phase is for

**On any trial the finder opens, a parent can write what is going on with their child, in their own words, and see which of the trial's rules their words speak to.** Each rule then shows the trial's words, the
plain words, **the parent's own sentences that seem to be about it**, and the question for the care team. It prints as a page to take to an appointment.

**It does not say whether a rule is met.** That is a change from what Claude first proposed the same morning (the stories' four labels, on a real child), and finding 1 is why.

**The test of a good Phase 6.6:** a parent comes away with a better list of questions than they could have made alone, and could not quote one sentence from the site that says anything about their child, because
the site never wrote one.

## What scoping found

1. **A live label on a real child runs into Anthropic's Usage Policy.** Read live 2026-12-27; in effect since 2026-12-08. Among the uses it calls high-risk:

   > Healthcare access — setting triage or waitlist priority; determining eligibility for, denying, or discontinuing a treatment, service, or care program.

   For those, "a qualified person must meaningfully review" the output "before it is delivered as advice to an individual who might rely on it", and that person needs training in the field. This project has no
   such person. The policy excludes general information given "without applying it to the individual's circumstances", and work "related to" a high-risk recommendation that does "not actually provide" one.

   **Claude's reading, which is not a ruling:** "May stand in the way", said by a model about a real child and a real trial, is close enough to "determining eligibility" that this project should not do it.
   Setting a parent's own sentence beside a rule decides nothing, and falls on the other side. The four stories are made up, so there is no individual in them, and their labels stay.

2. **Our own numbers say the same thing.** In Phase 5, other models' reads withheld **26 labels of 862**, about one in 33, with nobody there to do that live. On the benchmark, a label meaning "may stand in the way" was right
   **27 times in 68** even with a sentence cited (Phase 6 scope doc, 12/23 amendment). That is the label that would tell a parent a door may be closed.

3. **So the model answers in numbers, and code does the rest.** It is shown the trial's numbered rules and the parent's numbered sentences, and may return only which sentence goes beside which rule. Code
   checks every number and shows the parent's own words. **The model never writes a word about a real child**, which means:
   - it cannot state something false about the child, comfort, alarm or advise, because it has no way to say it;
   - the never-word rules hold by construction;
   - text written to trick it can only move the writer's own sentences around on the writer's own page;
   - its answers are short, so they are cheap.

   What can still go wrong is small and visible: a sentence beside the wrong rule, or a rule marked as not mentioned when it was.

4. **It gives a parent something on most trials.** In Phase 5's records, **543 of the 853 labels a model gave (64%)** rested on at least one sentence of the story; by trial, from 34% to all of them. The rest of the
   page is what the parent did not mention, which is the list of questions. That is the site's purpose (`planning/06` §2), not a failure.

5. **For the first time, a visitor's words leave their device.** They would go to a function on Vercel, then to Anthropic. **The site must say exactly that, before the button.** What is known today:
   - Anthropic says API inputs and outputs are deleted within 30 days, and kept up to 2 years if its systems flag them as breaking its policy. It does not train on them without permission.
   - **Claude Opus 5.6 is one of the models that require 30-day retention**, so it is not used here. Haiku 5.5 and Sonnet 5.6 are not on that list.
   - Vercel keeps a free project's function logs for one hour. Ours will hold no text.
   - This project keeps nothing: no database, no log of what was written, nothing in the address bar.

6. **Health-privacy law was looked at and is not settled here.** HIPAA covers providers, insurers and those working for them, not this. **Washington's My Health My Data Act** has no size threshold, but the
   duties fall on a "legal entity" that does business in the state or aims at people there; whether one person's free site is that was not established. The site is built to its main asks anyway, because they are
   right: separate consent before anything is sent, a health-privacy page linked from the home page, nothing sold, nothing kept. *Not legal advice, and no lawyer has read it.* The FTC's breach rule and the FDA's 2026
   guidance on decision software were searched; neither result settles a tool like this, and the design (nothing kept, nothing recommended) is the answer to both.

7. **It is for adults.** Anthropic asks for extra safeguards in products that serve minors, and a teenager may be a reader (Jess's story is written with one in mind). So the finder, the stories and the plain words are for everyone,
   and **the writing box is for a parent, guardian or adult patient, 18 or over**, who says so.

8. **The hosting can do it, on the free plan.** A function may run 300 seconds; the free plan allows one rate-limit rule (by address, over at most 10 minutes) and a basic bot check. **There is no daily spending cap
   to switch on**, and Patchwork's own limit, kept in memory, would not work here, because Vercel runs many copies of a function. The limit that always holds is Anthropic's: **a workspace with its own key and monthly
   maximum.** A daily count needs a small counter somewhere; the IMPLEMENTATION doc picks it.

9. **It is cheap, if the small model is good enough.** *Estimated:* a trial's rules and a parent's text are about 11,000 tokens in (Phase 5's judgment calls, measured) and perhaps 1,500 out. That is about **0.2
   cents a trial on Haiku 5.5** and 4 cents on Sonnet 5.6. So $5 a month is roughly 2,500 readings on one, or 125 on the other.

10. **Some parents will write things that are not about a trial.** The page will not answer them, by design. So the box carries a line pointing to people: the care team, NCI's phone line, and a crisis line, each checked on
    its own site first.

## Delivers

1. **The design kept inside finding 1, as read.** *Decided 2026-12-27 (his): Anthropic is not asked.* The drafted plan had him send its support a question; he judged that a reply would not change what the policy already says. So the design stays on
   the clear side of it: nothing the model returns says anything about the child. The policy is read again in the week of the launch, and its text and date are recorded in `docs/DATA-LICENSES.md`.
2. **The writing box,** on a trial's page in the finder. Before it: who it is for, what helps to mention, and **what to leave out (names, birth dates, hospitals, record numbers).** Beside the button: what is sent, to whom, how long
   it is kept, and a consent box that starts empty. It takes about 3,000 characters.
3. **A check on the device, before anything is sent:** if the text seems to hold a phone number, an email address, a full date or a long number, the page points to it and waits. It cannot catch a name, and says so.
4. **The function** (`web/api/`): takes a trial's number and the numbered sentences, refuses anything else, asks the model, checks the answer in code, returns numbers. It reads the trial from the built files, never from the
   visitor. It logs counts and errors, never text.
5. **The result on the page:** in every card, either "You wrote:" with the parent's own sentences, or a line saying they didn't mention it, **which is never shown as good news** (`planning/06` §4.2). In the trial's own order, no label,
   no count, no summary, and a sentence on why there is no verdict. The words stay in the open tab, so a second trial does not mean typing again.
6. **The printed page:** the trial, the parent's words beside the rules they speak to, the questions, their notes, the date and the notice.
7. **The limits:** a rate limit by address, ~~a bot check,~~ (*2026-12-30, D1*) a daily count, and the workspace's monthly maximum. **When a limit is reached the site says so plainly, and everything else keeps working.** One setting turns the feature off.
8. **The measurement, with its bar written before the first run** (finding 3's two mistakes):
   - on the four stories and their 32 trials, against the sentences already cited in the records;
   - on new made-up situations written to break it: very short, very long, an adult's cancer, two children, another language, no medical facts, instructions aimed at the model, someone in distress.

   Published as **agreement with an earlier AI's citations, not accuracy**. Haiku 5.5 is tried first, Sonnet 5.6 only if Haiku misses the bar.
9. **The privacy page,** linked from the home page and the box.
10. **The plain-English explanation:** why a model that can only answer in numbers is safer than one told to be careful, and what a spending limit protects.

## The rules this phase must not break

- **No sentence about a real child is ever written by a model or by this site.** No label, score, likelihood, ranking of trials or count.
- **Nothing is sent without consent given on that page, that time.** Nothing sent is stored or logged by this project.
- **A parent's silence is never shown as reassurance.**
- **The key never reaches the browser or the repo.** The live key is a second one, in a workspace of its own, held in Vercel's settings; the local key stays where it is. The build check looks for a key in everything it uploads.
- **Nobody's real situation is used to test, develop or improve this,** including his family's and anything a visitor sends. Tests use made-up children.
- **If the function is off, broke or slow, the finder and the stories are untouched.**

## Explicitly not in this phase

- **Labels on a visitor's situation,** in any wording (decision 1).
- **A chat.** One box, one answer, on one trial.
- **Comparing or sorting trials by what was written.**
- **Uploading records, photos or files.**
- **Accounts, saving, email, sharing links.** Printing is how it leaves the page.
- **Languages other than English on the page itself.** After v1.0.

## Definition of done

1. The bar in Delivers 8 was written first and is met, and the results are published whichever way they fall.
2. A test shows that nothing but valid rule and sentence numbers can get from the model to the page, whatever it replies.
3. Tests show the function refuses wrong, oversized and repeated requests; that its logs hold no text; and that no key is in any built file.
4. Each limit was seen to work on a protected preview, and the page behaves when each is reached.
5. **Fresh readers use it as a parent, a nurse navigator and a hostile critic.** None can point to a sentence that judges the child, and all can say what was sent and where. Any that can't is a fix, tested again.
6. The policy was read again within a week of the launch, and nothing the function can return falls under it as read.
7. Spend is inside line 9; `make check` and CI are green; Phase 7's outside review reads these pages.

## Prerequisites

- **Phase 6.5 built.** *Patched 2026-12-28 (its IMPLEMENTATION doc, approved):* the function reads the trials in `demo/finder/trials/`. The box goes on every finder trial whose rules are in two lists, with plain words or without; the few whose rules can't be separated (55 of 618 when measured) show their text whole and have no box.
- **A protected preview deployment** (free on Vercel's plan), because a function cannot be fully tried on a laptop. *Phase 6 decision 3 said nothing is deployed before the close; patched for previews that only he can open. The public address does not change.*
- **His:** a second workspace and key with a monthly maximum; ~~about $5 more on the Anthropic balance before going live;~~ (*not needed since his top-up, 2026-12-30*) the new wording.

## Cost

| Line | What | At most |
|---|---|---|
| **9, new** | Development and the measurement | $2.00 |
| **10, new** | The first month live | ~~$5.00~~ $3.85 (*2026-12-28*); $3 is the maximum set in the Console |

With Phase 6.5's line 8 ($6.00), **the project would end near $23 and could not pass $28.42**, inside the $30. The room comes from finished lines, closed at what they spent (decision 2).
**After the first month it is his money every month the feature stays on,** never more than the maximum he sets.

## Known risks

| Risk | What is done | What is left |
|---|---|---|
| A parent reads their own sentence beside a rule as "this one is a problem" | The card says why the sentence is there and that it settles nothing; the cold read asks | They may still feel it. The question beside it is the answer |
| A sentence they wrote is missed, and the card says they didn't mention it | The bar; the wording ("we didn't find") | It will happen sometimes |
| A real child's details reach Anthropic | Consent, the leave-out list, the device check, nothing kept here | Up to 30 days there, longer if flagged |
| Someone runs up the bill | Four limits | The feature can go dark for the rest of a month |
| Anthropic reads its policy more strictly | The design writes nothing about the child; the policy is read again before the launch | A warning, or a limit on the key. The feature comes off, and the finder stays |
| The site is taken for medical help | No chat, no answers, people to call | Some will still ask |

## The order, and what gives if time runs short

**The bar and the safety tests do not move. The date does.** Before the date moves, the showcase gives up its days, second half first. **Checkpoint: Friday 2027-01-08.** If the bar is not met by then, the showcase waits.

## Decisions for him

1. **DECIDED 2026-12-27 (his): (a), no label.** *Was:* **No verdict on a real child.**
   - (a) **My recommendation: the parent's own words beside each rule, and no label.** It is safer for the reader, it fits the policy as Claude reads it, and it is honest about what an AI can know here. *What it costs:* it is less striking than "this
     rule may stand in the way", and some visitors will want the verdict. The stories still show what the AI's reading looks like.
   - (b) The four labels, as in the stories. *Not recommended:* findings 1 and 2.
2. **DECIDED 2026-12-27 (his): (a), and spent sparingly:** the caps are ceilings, the cheapest model that passes its bar is used, and every paid step is rehearsed small first. `planning/03` §4 and `ledger.py` patched. *Was:* **The money, for both phases.**
   - (a) **My recommendation:** new lines 8 ($6.00), 9 ($2.00) and 10 ($5.00), with finished lines 1 to 6 closed at what they spent. Highest possible total $28.42. The prepaid Anthropic balance (about $8 after the last charges) covers lines 8 and 9; going live needs
     about $5 more from him. After the first month, **a $5 monthly maximum, his to change or turn off.**
   - (b) A lower monthly maximum. $2 is about 1,000 readings on Haiku.
   - (c) Live for the launch month only, then off.
3. **DECIDED 2026-12-27 (his): (b), nothing is cut, and the launch may move to late January.** The calendar is `planning/05` §5.1. The showcase's second half is still the first thing to give if that date is at risk. *Was:* **What moves to make room.**
   - (a) **My recommendation: the showcase's second half (scene 5 and the finished film) moves to after v1.0.** The first half, the results and the methods stay in. The second cut of the film exists and can carry the LinkedIn post, with a closing card of what was found.
   - (b) Everything stays in, and the launch slides about a week.

## Left for the IMPLEMENTATION doc

The function's language (Node is already here); the prompt; how text is cut into sentences; the bar's numbers; the daily counter; whether the bot check fits the security policy; what a private
browsing window does; the consent words, the leave-out list and the privacy page (his to approve); the exact retention wording, read again that day; the order of his commits.

## Checked live 2026-12-27

- **Anthropic:** the Usage Policy (effective 2026-12-08); "How long do you store my organization's data?" (2026-07-01); "API and data retention" (the list of models that need 30 days); the guidelines for serving minors (2026-03-16); prices;
  Sonnet 5.5 is now a legacy model, not retired before 2027-09-28.
- **Vercel:** function limits, the free plan (2026-11-12), rate limiting (2026-11-20), the bot check, preview protection.
- **Washington:** RCW 19.373.010, the definitions of "regulated entity", "small business" and "consumer health data". The FTC's and FDA's positions from search results only.
