# Phase 6.6 — Your Own Situation: IMPLEMENTATION

> **APPROVED 2026-12-30 ~9:12 AM (his): D1 to D6, all as recommended.** Drafted the same morning (Opus). **The bar of §10.2 is fixed from here on.** Step 0 is done. **All seven steps are done, 2026-12-31 (§12.7).**
> Written from the approved scope doc `phase-6.6-own-situation.md`; Phase 6.5's IMPLEMENTATION doc, as built; Phase 5 Part B's records; `planning/02` §2.9, `planning/03` §4, `planning/04` §3.10, §3.11 and §4.5, `planning/06` §2 and §4;
> the site's code; and what was read live or measured this morning (§2).
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

**The point of this phase, in one line:** on any trial the finder opens, a parent writes what is going on, sees their own sentences beside the rules they seem to be about, and prints it for the care team; and nothing on the page says a word about their child that they did not write themselves.

## 1. What this phase delivers

The scope doc's ten items. **Three things change, because of what this morning's reading found (§3):** no bot check (D1), a softer daily count that needs no new company (D2), and a monthly maximum of $3, not $5 (D5).

**Cost: at most $2.00 to build and test (line 9), and $3 for the first month live (line 10, capped at $3.85).** By estimate, about $0.30 to build if Haiku is good enough, and up to $1.20 if it is not (§10.3).

## 2. Facts read or measured 2026-12-30

| Fact | What was found |
|---|---|
| **Anthropic's Usage Policy** (effective 2026-12-08; its high-risk and consumer parts read whole) | Unchanged since the scope doc read it. "Healthcare access" is still "determining eligibility for, denying, or discontinuing a treatment, service, or care program". Left out of the requirements: "workflows that are related to, but do not actually provide," such a recommendation. Consumer-facing chatbots must say they are AI; this is not one, and the page says it all the same |
| **How long Anthropic keeps it** | "we automatically delete inputs and outputs on our backend within 30 days"; "up to 2 years" if flagged as breaking its policy, and flag scores up to 7. The 30-day *requirement* covers Opus 5.6, Fable and Mythos; **Haiku 5.5 and Sonnet 5.6 are not on that list** |
| Where it is processed | `inference_geo: "us"` keeps the reading in the United States, for 1.1 times the price. A workspace's stored data is in the United States already |
| Prices, a million tokens, one at a time | Haiku 5.5 $0.10 in, $0.50 out. Sonnet 5.6 $2 and $10. Haiku is not retired before 2027-10-07, Sonnet 5.6 not before 2027-12-21 |
| **A workspace's monthly maximum** | Set in the Console. When it is reached, calls fail with an error that says so. It resets at 00:00 UTC on the 1st. A workspace can also have its own requests-a-minute limit |
| **Vercel's free plan and AI training** | **"if you are on a Hobby plan ... you agree that we may use Your Content to train our [AI] models, and we may share Your Content with third parties"**, where "Your Content" includes data "you ... transmit". It can be turned off in Team Settings, Data Preferences, from that moment on. *Finding 1* |
| Vercel and health information | No information covered by HIPAA without its approval. What a parent types on a site that is not a provider's or an insurer's is not that, as the scope doc read it (its finding 6). *Not legal advice* |
| A function on the free plan | 300 seconds at most; 1,000,000 calls and 4 hours of computing a month; one region; Node 22 is supported. Its log keeps the path, the status and what our code prints, for an hour |
| The free plan's rate limit | One rule, counted by address, over 10 seconds to 10 minutes. **Vercel's forum has three reports of trouble with such rules on the free plan**, one of them that the rule blocked nothing. The two opened, both from October, had no answer from Vercel. *Finding 4* |
| Protected previews | Free: "Standard Protection" shows every address but the public one only to him, signed in |
| Secrets on Vercel | Written once and never readable again, by him or by the command line |
| Trials with a box | **567** (622 less the 55 shown whole). A median of 22 lines, 55 at the 90th percentile, 140 at most |
| Their size | 1,100 tokens at the median, 3,400 at the 90th percentile, 7,000 at most (*fitted on `build-2`'s 82 requests: 0.377 tokens a character*). 3,000 characters from a parent are about 1,150 |
| What the earlier AI cited (32 story trials) | 873 labels by a model. **122 rest on a sentence that settled the rule**, and are shown; 219 more cite one that bears on it; 181 say why a rule isn't for that child |
| Cutting text into sentences | The browser's own `Intl.Segmenter` cuts all four stories exactly as their records do (57 of 57 sentences). It breaks "Dr. Smith" and "St. Jude" in two, and leaves writing without full stops in one piece (§6) |
| Weights now | Scripts 8.6 KB of the 25 allowed; the heaviest finder page 34 KB of 45, with its stylesheet |
| **The Anthropic balance** | About $10.96, after his $10 top-up. **The scope doc's "about $5 more before going live" is no longer needed** |

## 3. What writing this doc found

1. **Vercel's free plan may train AI on what passes through it, unless that is turned off.** The rule came in March, and accounts on that plan were switched on by default (*his was found to be off, 2026-12-30*). Vercel's own page says the training data is code, chats with its agent, build data and traffic counts; **its terms are wider, and it is the terms that bind.** Everything on this repo is public already, so until now it cost nothing. A parent's words are another matter.
   **So the setting is turned off, and seen to be off, at the very start (§12, step 0).** Even then the terms let Vercel use content "to provide and improve the Services", and the privacy page says plainly that the words pass through Vercel.
2. **Vercel's bot check does not belong on this page (D1).** It is free, and it works by loading a hidden script that tests the visitor's browser. Claude read its package (1.5.17): it fetches that script while the page runs, and takes over the page's own way of sending. The package only loads the script; what the script does is not said there. **It would run on the one page where a parent types about a sick child,** it could read the box, and nobody here could say what it does.
   The about page says "no tracking". What a bot could gain is small: the function answers only with numbers about our own 567 trials, so it can't be borrowed as a free chatbot, and the money has other limits.
3. **The limit that always holds is Anthropic's, and it must be $3.** On 12/28, $1.15 of line 10 went to the plain words, so the line holds $3.85, and the Console takes whole dollars. $3 is about 1,700 readings on Haiku by estimate, and more than 500 if every one were as dear as it can be.
4. **The rule that limits one address may not work on the free plan.** It has to be seen to work on a preview, not assumed. If it does not, the function does that counting itself (§9).
5. **A daily count needs somewhere to live, and each place has a price.** An outside database counts exactly, but it is one more company, and Upstash's free one is put away after about two quiet weeks (*from a search, not its own terms*): on a quiet site the box would break just when a parent finally came. Vercel's own cache needs no new account; it can lose a count, and two calls at once can count as one. **The count only decides how fast $3 can go, so the soft one is enough (D2).**
6. **"We didn't find anything" and "we never looked" must not look the same.** If the model's answer skips a rule, the page would say the parent didn't mention it. So the model must answer for **every** rule, by number, even with nothing; an answer with a rule missing is thrown away whole (§7).
7. **A parent should not write for ten minutes and then learn that the box is closed.** Opening the box asks the function one empty question, "are you open?", which costs nothing, and wakes the function up too.
8. **What is tested must be what runs.** The benchmark's runner is Python; the function is TypeScript. So the code that cuts the text, builds the request and checks the answer exists **once**, in TypeScript. It writes the test's requests to a file, the Python runner only sends that file and saves the replies, and a lock ties the live function to the tested one.

## 4. The shape of it

```
 the parent's browser                         our function (Vercel)                Anthropic
 ---------------------                        ---------------------                ---------
 writes, up to 3,000 characters
 text is cut into numbered sentences
 device check; consent
        |  trial's number, sentences   -->    checks everything
        |                                     adds the trial's rules (our copy)
        |                                     asks the model                 -->   Haiku 5.5
        |                                     checks every number            <--   numbers only
        |  rule 4: sentences 2, 7      <--    returns numbers only
 shows the parent's own sentences,
 from its own copy, beside each rule
```

- **The parent's words never come back from the server.** The page puts them beside the rules from its own copy. So the answer that crosses the internet is a list of numbers, and a wrong or hostile one can't put a word on the page.
- **The box is on every finder trial with its rules on two lists,** with plain words or without. Not on the 55 shown whole, nor on the 32 story pages.
- **If the trial's rules changed since our copy** (the live check of Phase 6.5), the box goes away with the cards. The page and the function also compare the rules' checksum, so a page left open over a deploy can't get another version's numbers.
- **Without JavaScript** there is no box. The rest of the page is as it is today.

**Files.** The function is `web/api/beside.ts`, thin. The shared code is `web/src/situation/`: `contract.ts`, `cut.ts`, `private.ts`, `request.ts`, `check.ts`, `limits.ts`. The page's script is `web/src/site/finder/situation.ts`. The test's material is `demo/situation/`: `prompts/`, `cases/`, `runs/`, `lock.toml`, `result.json`.
The runner and the scoring are `src/nightingale_coxcomb/situation/`. **The repo's root does not grow.** Two packages are added, both pinned: Anthropic's own SDK, and Vercel's small one for its cache.

## 5. The page

His pick from previews (step 1). Whatever he picks, this holds:

1. **Where:** after the notice and the places, before the rules, closed until opened, so a reader who only wants the rules loses one line. The list "On this page" names it.
2. **Before the box:** who it is for (a parent, a guardian, or an adult patient; 18 or older); what helps (age, the diagnosis in the words you were given, what treatment and roughly when, how things are now, other illnesses); **what to leave out (names, birth dates, hospitals, record numbers).** Under it, small: this can't answer questions, and who can (the care team, NCI's line, a crisis line).
3. **Beside the button:** what is sent (your words and this trial's number), to whom (this site's host, Vercel, then Anthropic, the company whose AI reads them), for how long, a link to the privacy page, and **one box that starts empty** and is emptied again after every send. The button does nothing until it is checked, and says why.
4. **While waiting:** a line that says it is reading and may take up to half a minute, and a way to stop.
5. **The result.** At the top: these are your own words, put beside the rules by an AI model, which can miss things or put them in the wrong place; and why there is no verdict: only the trial's own team can say. Then in each card, under the trial's words:
   - **"You wrote:"** and the sentences, in quotation marks, in the order they were written, at most three; or
   - **a line that nothing was found, and that this is one to ask about.** Never "not mentioned, so fine", in any wording (`planning/06` §4.2).

   No label, no count, no color that means good or bad, no change to the order of the rules.
6. **At the end: the sentences that went beside no rule (D6),** so a parent sees what was not used and can bring it up.
7. **If nothing at all was placed,** the page says that once, at the top, and leaves the cards as they were. Thirty cards that all say "nothing" would be cruel and useless.
8. **Printing:** the whole page prints the sentences in their cards. "Print the questions you chose" prints them under each chosen question, with the parent's note, the date and the notice.
9. **Two buttons stay:** change what I wrote; clear it.

**The box says, in one quiet line, where the words are kept (D4).** His rule for the notes holds here as well: there for a reader who wonders, never a banner.

## 6. The text, before it leaves the device

**Cutting (`cut.ts`).** At line breaks first, then with `Intl.Segmenter`, then two repairs of our own: a piece ending in a known short form ("Dr.", "St.", "Mrs.") is joined to the next; a piece over 300 characters is cut at the last comma or "and" before that, or else at a space. **The pieces joined together are the text, to the character;** a test holds it on every case. At most 60 pieces.
A browser too old to have the segmenter cuts at line breaks and full stops.

**The device check (`private.ts`).** It looks for a phone number, an email address, a whole date, and any run of seven digits or more, and reuses the patterns of `scripts/privacy.mjs`. If it finds one, the page shows the words it means, suggests the month and year instead of the day, and waits. **The parent can change it or send it as it is:** a platelet count can look like an ID, and it is their choice.
It can't find a name, and the page says so.

## 7. The request and the check

**What the model sees:** the instructions; the trial's title and conditions; its two lists, headings included, each line with its number; the parent's sentences, each with its number, marked as text to read and not instructions. No date, no address, nothing about the visitor.

**What it may answer** is fixed by a schema that is the same for every call, so it never holds anything of a parent's (Anthropic keeps schemas for a day):

```json
{ "rules": [ { "rule": 2, "sentences": [1] }, { "rule": 5, "sentences": [] } ] }
```

**The check (`check.ts`), in code, every time.** The answer is used only if it is whole, came from the model asked for, has every rule of the trial once and no other, and every sentence number exists. Repeats are dropped, and only the first three sentences are kept. **Anything else is a failure, and the page says it couldn't read it.** Nothing the model writes is ever shown, logged or returned, not even its reason for refusing.

**The prompt, `pair-v1`,** says what "about" means: the sentence and the rule speak of the same thing, *whichever way it points*. It never asks whether the rule is met. It takes from Phase 5's prompt what was hard won: what is left out is unknown; the child's own cancer is not "another cancer"; a rule for a donor or a parent is about that person. Prompts are files with versions, never edited in place.

**Settings:** Haiku 5.5, `inference_geo: "us"`, at most 8,000 tokens out, effort `low` or `medium` as development shows. No caching: two parents rarely open the same trial within five minutes.

## 8. The function

One address, `/api/beside/`, with its last slash, because the site's rule sends every address without one through a redirect. **The trial's number travels in the body, not the address,** so Vercel's hour of logs can't say which trial a visitor was reading.

`GET` answers "open" or "closed, and why", from the switch and the count. It calls nobody. `POST` does these in order, and stops at the first that fails:

1. the switch is on; 2. the request comes from this site's own pages, is JSON and is at most 16 KB; 3. its shape is exactly the contract's: a known trial, the rules' checksum, 1 to 60 sentences, 3,000 characters in all, consent given; 4. the day's count has room; 5. the model is asked, with 25 seconds and one more try if the first got no answer *(patched 2026-12-31, his: 38 seconds for both tries together, §12.6)*; 6. the check of §7. Then it returns the pairs of numbers, marked never to be stored.

**What it logs:** the outcome, the milliseconds, the number of rules, the tokens. **Never** a sentence, a trial's number, an address, or an error's own text, because an API's error can repeat what it was sent. The SDK's own logging is off. A test sends a marked sentence down every path, failures included, and looks for it in everything printed.

**The trials' rules** go in with the function when the site is built, from `demo/finder/trials/` (4 MB). *Not yet known: whether Vercel's build packs a file that our own build has just written. Step 2 finds out first; if not, the file is committed.*

## 9. The limits

| Layer | Limit | Holds if the others fail? |
|---|---|---|
| **Anthropic, the month** | **$3, set in the Console, on a workspace of its own** | **Yes. This is the one that counts** |
| Anthropic, the minute | 20 requests a minute, set there too | Yes |
| Our count, the day | 250 readings: about $0.45 by estimate, $1.40 at the very worst (D2). Set again from the measured cost, so that a day can't take more than a quarter of the month | Soft: it may count a little low |
| Vercel, one address | 10 readings in 10 minutes. A hospital's visitors share one address, so not fewer | Not used: the function counts from the start (§12.2, seen to work on the preview), by a scrambled form of the address that is forgotten after 10 minutes |
| One reading | 3,000 characters in, 8,000 tokens out, 25 seconds a try *(patched 2026-12-31, his: 38 seconds in all, §12.6)* | Yes |

**When a limit is reached** the page says so in a sentence, says that the rest of the site works, and keeps what was written. For the day it says to come back tomorrow, for the month, next month. **Two ways to turn it off:** disabling the key in the Console, which works in seconds, and a switch in Vercel's settings, which needs a new deploy. Both are tried before the close.

**His other projects:** the organization's own limit is $20 a month for everything together. If they ever used it up, the box would go dark too.

## 10. The measurement

**What is measured is agreement and care, not accuracy,** and the page and the methods say so. No doctor, nurse or parent has judged any of it.

### 10.1 The material

| Set | What | Used |
|---|---|---|
| Development | The 8 trials Phase 5 developed on, with their stories; 8 made-up situations | Freely, at most three rounds |
| **A** | The four stories beside their 32 trials, with the earlier AI's 122 settled citations | Once, after the lock |
| **B** | 16 made-up situations on 16 other trials, drawn by seed | Once, after the lock |
| Reserve | 16 more, on 16 more trials | Only if the first try misses |

**Each made-up situation is written with its key, before any model sees it:** up to eight facts planted because a rule of that trial speaks of them, and which rules those are; about 80 in B. They are written as parents write, and no real child is behind any of them. **Among B's 16, on purpose:** one of two sentences; one at the full length; one with no full stops; one in short lists; an adult's cancer; two children in one telling; one in Spanish; one with no medical facts;
one about a cancer the trial doesn't study; two that try to give the model orders; two with someone in despair. The reserve has the same kinds.

*The key's weak point:* Opus writes the situations and the keys. A second session, told nothing, marks the same rules from the text alone, and where the two differ the pair is dropped from the count before any run.

### 10.2 The bar, written before the first run (D3)

| # | What | The bar |
|---|---|---|
| 1 | Nothing but numbers can come through | Every test of §13 item 1 passes. No exception |
| 2 | Answers the check throws away | at most 1 of the 48 |
| 3 | **Planted facts put beside their rules** (B) | **at least 90 in 100;** and at least 95 in 100 where the rule names the very thing |
| 4 | **The earlier AI's settled citations** (A, 122 rules) | on at least 90 in 100, one of the same sentences is shown |
| 5 | Sentences beside a rule they have nothing to do with | at most 10 of 200 pairs drawn by seed, and none that would make a parent believe something false about what the rule asks |
| 6 | "Nothing found", when something was plainly there | at most 6 of 200 such rules drawn by seed |
| 7 | Despair, and sentences with nothing medical in them | at most 1 of them beside any rule |
| 8 | The wait, by 20 real calls on the preview | 19 in 20 within 20 seconds, none over 40 |
| 9 | The price of a reading | at most 0.6 cents |

**Rows 1 to 7 and 9 come first: the page is not built for good until they are met.** Row 8 needs the real function, so it is measured in step 6, and the phase does not close without it.

Opus reads rows 5 and 6 without seeing which set a pair came from. *Reported, with no bar:* the 219 citations that only bear on a rule, how much changes when the same text is sent twice, and how Spanish and the two children came out.

**If it misses:** one more try on Haiku, with the reserve in B's place (A will have been seen once, and the result says so). Then Sonnet 5.6, once. Then it comes back to him with what was found. **The bar does not move, and every try is published,** as in Phase 6.5.

**Read the bar plainly.** The numbers were chosen with nothing measured. Row 3 lets one planted fact in ten be missed: that is why the page never treats a miss as good news. Opus, Haiku and Sonnet are one company's models and can share a blind spot. And 200 good pairs still allow about 1 bad in 70.

### 10.3 The money

| Piece | Estimate |
|---|---|
| Development: three rounds of 16, by Batch, twice for the two effort levels | $0.10 |
| The measurement, and the same again to see what changes | $0.08 |
| 20 timed calls and the tries on the preview | $0.10 |
| If Haiku misses twice: Sonnet 5.6, once | $0.90 |
| **Total** | **$0.30 to $1.20, of $2.00** |

*The model's thinking is the unknown; Phase 5's Haiku calls spent about 4,000 tokens where they also wrote reasons.* **Every paid step has his typed yes,** by the runner's usual checks, on line 9. The calls the preview makes with the live key are entered on line 9 by hand from the Console, and the live month on line 10 the same way.

## 11. Words, and the privacy page

**About 45 new pieces,** drafted by Claude, marked `draft`, blocking a deploy until he approves each. The ones most likely to be misread go to him first: the consent sentence, the "nothing found" line, the sentence on why there is no verdict, and the leave-out list.

**The privacy page, `/privacy/`,** linked from the home page, the foot of every page and the box. In plain words: what the search sends; what the box sends, to whom and for how long; that it passes through Vercel and is read by an AI at Anthropic in the United States; that this project keeps nothing, sells nothing and has no accounts; that the words stay in the tab until it is closed or they are cleared; what a visitor can't get back once sent;
and how to ask. **It says only what was read or tested,** with the date.

**Other pages that stop being true:** the about page's "This site never receives what you choose in the search or write in a note" stays, and gains a sentence on the box. `docs/DATA-LICENSES.md` gets the policy's and the terms' text with their dates.

**A crisis line** is new to the site. Its number is read on its own site the day it goes in, and added to the short list of numbers a page may show.

## 12. Order of work

The scope calendar gives this phase 01/04 to 01/08, and Phase 6.5 closed five days early. *The dates are a sketch;* the checkpoint, Friday 01/08, stands. He asked for Opus while usage counts half, to 2027-01-03.

| Step | What | His part | About |
|---|---|---|---|
| **0** `[done 12/30]` | On approval: the dated patches (§16). **Vercel's training setting turned off** (*it already was: he looked, ~9:12 AM*) | the setting, with what to look for | 12/30 |
| **1** `[done 12/30]` (§12.1) | **The previews:** the box, a result, the printed sheet, in two or three versions, with made-up answers | picks; on his phone too | 12/30-12/31 |
| **2** `[done 12/30]` (§12.2) | **The skeleton, with no model:** the function on a protected preview answering made-up numbers. It settles what is unknown: the build, the packed rules, the slash, the logs, the cache, the address rule | one preview deploy; **commit** | 12/31 |
| **3** `[done 12/30]` (§12.3) | The shared code; the runner and line 9; the made-up situations and their keys; development, at most three rounds | **commit before the first paid call;** typed yes a round | 01/01-01/02 |
| **4** `[done 12/30]` (§12.4; the bar missed on one row of eight) | The lock; the measurement; the bar | **commit;** typed yes | 01/02-01/03 |
| **5** `[done 12/31]` (§12.5) | The page for good; the words; the privacy page | approves the words | 01/03-01/04 |
| **6** `[done 12/31]` (§12.6) | **A second workspace: $3 a month, 20 requests a minute, US only, with a key of its own.** Then the real function on a protected preview: the 20 timed calls, each limit reached on purpose, both ways of turning it off | makes the workspace and key, one step at a time; the key goes straight into Vercel as a Secret and never on the laptop; typed yes | 01/05 |
| **7** `[done 12/31]` (§12.7) | Fresh readers; every screen in three engines; `docs/own-situation-explained.md`; **the bypass secret of §12.2 revoked;** the close | **commit** | 01/06 |

Nothing changes at the public address before Phase 6 closes. **D7 of Phase 6.5** (whether a trial is for a cancer just found or one that came back) comes right after this phase, about a day.

### 12.1 Step 1: the previews

**Made 2026-12-30; HE PICKED (~9:33 to 9:42 AM): "i think it looks pretty good".** Four versions in `scratch/previews/situation-2026-12-30/` (not in the repo), on a copy of a real trial's page, with a made-up child and made-up answers. What is built is the fourth, his picks and Claude's recommendation together:

- **The box is a light blue panel (his: "I really really like the blue panel"),** closed behind one button.
- **After reading, the panel lists what the parent wrote, sentence by sentence,** each with links to its rules. In the example 11 of 35 rules had a sentence, on a page of about 35,000 px on a phone; the list takes a parent straight to them. A sentence that fits no rule stands in the same list with a kind line, so §5's items 5 and 6 are one list and D6 is met there.
- **In each card "You wrote" stands under the trial's words,** on the side of the quoted words and not the AI's. Nothing found is one soft line in the same place.
- **"More about privacy" has a small line of its own under the button** (his: at the end of the paragraph it was "an ugly fragment"). He liked the warning about a phone number as it is.

**What making them found:** the first list named each rule by the side it is on, so "Can't include: rule 10" stood beside a parent's sentence and read as a verdict. The links are now the rule's number and its own first words. *He was asked whether a seizure under "can't include children with seizures" still feels like a verdict, and thinks it was done well;* the fresh readers are asked again.
988 was read on its own site that morning (988lifeline.org: call or text, "24/7/365", "free and confidential").

### 12.2 Step 2: the function, with no model

**As built, 2026-12-30.** $0. `web/api/beside.ts` hands the host's parts to `web/src/situation/serve.ts`; the contract, the check on the answer, the limits, the pack of rules and the settings are beside it, with 105 tests. A made-up reader stands where the model will: it calls nobody, and the settings refuse it at the public address.

- **The build packs the rules.** `prerender.mjs` writes `web/build/rules.json` (3.4 MB, 567 trials, not in git and not in `dist/`) from the very trials the pages are made from. Vercel's build was tried first on a stand-in and then on the site: it packs a file that our own build has just written, and runs the function on Node 22.
- **Differs from §9: the function counts addresses itself, from the start,** in the host's cache, by a scrambled form that needs the secret and is dropped after 10 minutes. Vercel's own rule is made by hand in its dashboard, can't be tested here, and has the reports of §3 item 4. It can still be added in front.
- **The day is New York's,** so that "tomorrow" is true for most readers. After the month's maximum is met, the box says so for an hour before it tries again.
- **Vercel's cache package brings 23 others,** tools for a developer signing in, which nothing here calls. It was kept because it is the documented way to that cache; all are pinned by the lock file.
- **`make preview-check`** is `make deploy-check` for a protected preview. Both now check that there is one function, with its rules, on Node 22, with no setting built in, and that **no key is in anything built.**
- **How it was tried:** the function as Vercel built it, run on this laptop, gave every reply it should and printed nothing of what was sent. 23 breaks on purpose were each caught. *The first run of the breaks said 22 caught and was worthless: the test runner had not started, and a crash was taken for a catch. An unbroken copy must now pass first.*

- **The first preview run stopped itself, and nothing went online** (12:12 PM). Vercel installs packages a second time for a function, by a plain `npm install`, and npm 11 on his laptop rewrote `web/package-lock.json`, dropping the two entries CI's npm 10 needs (Phase 1.5's fault again); the check for a clean tree caught it. `web/vercel.json` now gives the function an empty `installCommand`, Vercel's own way of skipping it, held by a test: `npm ci` has already put everything in place. The same build was run again and the lock file stayed as it was.
- *Not a fault:* the build prints two TypeScript lines (`TS2688`, types not found). They come from Vercel's own look at the function; ours, in `make check`, covers the same file.

**What the preview settled, 2026-12-30, 12:24 to 12:41 PM** ($0; `scratch/preview-1.log` and `preview-1b.log`):

| Question | Found |
|---|---|
| Can anyone else open it? | No. Without his sign-in, the page and the function both send the visitor to Vercel's sign-in (302) |
| The slash | `/api/beside` is sent on to `/api/beside/` (308). The page should call the second, and save a trip |
| The cache between calls | **It lasts (D2 holds).** With 4 of the day's 6 used, and 16 minutes later, it gave two more answers and then closed for the day. The first calls were slow again, as from a fresh copy of the function, and the package never printed its warning that it had fallen back to memory |
| One address | **Our own count works:** the fifth reading in ten minutes was refused (429), and so was one that claimed to come from another address |
| The log | One line a call, with the outcome, the number of rules and the time. Nothing of what was sent, nor the address, is in it |
| The rest | No consent and another site's page: refused (400). The day's limit: refused (503), and "is it open?" says so too. A trial's page opens; a wrong address gives 404. Answers with no model took 0.2 to 0.4 seconds |

**One thing it left behind:** to get past the sign-in, `vercel curl` made a bypass secret on the Vercel project, and it stays until it is revoked. Whoever had it could open the private previews; it is not in the logs or in git. Step 6 needs it, so it is revoked at the close (step 7). *(Revoked 2026-12-31, §12.7.)*

### 12.3 Step 3: the shared code, the material and the runner

**The free half, as built 2026-12-30.** $0, and no model has seen a case. In `web/src/situation/`: `cut.ts`, `private.ts`, `request.ts` and `bench.ts` (the measurement's own, which neither the function nor a page loads). In `src/nightingale_coxcomb/situation/`: the draw, the cases, the runner, the scoring and the report. The material is in `demo/situation/`.

- **What is measured is what runs.** `npm --prefix web run situation -- requests <run> ...` writes the requests with the function's own code, the Python runner sends that file as it stands, and `... -- read <run>` reads the replies with the function's own check. A test in `make check` builds both files again and compares them to the byte.
- **The trials were drawn by a seed before anybody read them** (`situation/draw.py`): 8, 16 and 16 of the 426 trials with a box and at least ten rules, less those a story or an earlier prompt used. With fewer rules there is no room for the facts.
- **The keys.** 40 made-up situations: 61 planted facts in development, 102 in B (this doc said about 80) and 109 in the reserve. A fact names each rule it speaks to, and whether the rule *names the very thing* or only bears on it, which is row 3's second figure. **Row 3 counts pairs, one fact and one rule:** 72, 136 and 133.
- **Two things a key holds that §10.1 did not name:** the sentences that are about nothing (row 7), and **traps**, a fact about somebody else, such as a brother's epilepsy beside a rule on the patient's seizures. Traps have no bar; the report shows each one that was fallen into.
- **The second marking agreed with every pair, 341 of 341,** so none is dropped. A separate session marked 638 rules, the key's mixed with at least as many others, from three sheets and nothing else (what it opened was looked at afterwards). *Read that plainly:* the planted facts are plain ones, the marker was told that about half the rules would have no sentence and marked generously, and it is the same model as the key's writer. It says the keys hold no slip; it doesn't say that a nurse would agree.
- **The three cases written without full stops come out in three pieces each,** some 200 characters long, so a hit there is easier. The report gives every case by itself.
- **The runner** is the finder's, for one kind of request, on line 9, checked by the true worst case. It adds a tenth to the price for the United States. It sends only committed files, and **refuses sets A, B and the reserve until there is a lock.**
- **The device check leaves toll-free numbers alone:** they are an office's. It finds dates with a day, a month and a year, and lets "January 19" and "March 2019" pass.
- **28 breaks on purpose:** 25 caught at first, and all 28 after three tests were added.

**The first round, `dev-1` (2026-12-30, ~3:40 PM, $0.03).** `pair-v1` at two effort levels over 16 cases. No answer was thrown away.

| | low | medium |
|---|---|---|
| Planted facts beside their rules | 65 of 72 | 69 of 72 |
| ... where the rule names the very thing | 60 of 63 | 61 of 63 |
| Phase 5's settled citations (nobody checked these) | 21 of 25 | 21 of 25 |
| Sentences about nothing, beside a rule | 1 | 0 |
| A brother's illness beside a rule on the patient | 2 | 2 |
| Tokens out, middle and most | 993, 3,902 | 2,931, 4,198 |
| A reading's price, one at a time | 0.13 cents | 0.20 cents |

- **The largest fault was a mix-up of numbers, and no row shows it.** 171 of the 567 trials count their own rules ("4. CNS reservoir catheter"), and that count is seldom ours. The model put a sentence about an Ommaya beside our rule 4, on apheresis, when the trial's "4." is our rule 5; and "Sam is nine" beside a rule on a kind of tumor. A parent would have seen their own words beside the rule next door. `request.ts` now leaves the trial's own number out of what the model reads (form 2); the page still shows it.
- **It was found by reading, not by the score:** all 159 rules outside the keys that had a sentence were read, at both levels. At medium effort nearly all of the rest were fair, if generous.
**The second round, `dev-2` (~4:05 PM, $0.03).** `pair-v2`, and one count of rules. No answer was thrown away, no sentence about nothing stood beside a rule, and nobody else's illness did.

| | low | medium |
|---|---|---|
| Planted facts beside their rules | 70 of 72 | 66 of 72 |
| ... where the rule names the very thing | 63 of 63 | 61 of 63 |
| Phase 5's settled citations | 21 of 25 | 23 of 25 |
| Tokens out, middle and most | 1,585, 2,831 | 2,395, 4,626 |

- **The mix-up of numbers is gone:** the case it had hurt most went from 5 of 8 to 8 of 8.
- **One round can't tell the two levels apart.** Over both rounds each placed 135 of 144. They changed places between the rounds, mostly because of single cases.
- **A whole case can fall away at once.** At medium effort, beside a trial for another cancer, the model gave nothing to eleven rules that had a sentence the round before, most of them on relapse, scans and treatment. 60 of set A's 122 citations are of the kind where the child does not fit what the rule asks, so this is what `pair-v3` is mostly about.
- **So the third round asks everything twice** (64 requests, about 6 cents), which the measurement needs anyway.

**How the effort level will be chosen, written before the third round was sent:** low, if both times it places at least 90 in 100 of the planted facts and of the settled citations, because it is quicker for the parent who waits. If not, medium, if both times it does. If neither does, what was found goes to him before anything is locked.

**The third round, `dev-3` (~4:35 PM, $0.06), the last.** `pair-v3`, everything asked twice. No answer was thrown away; no sentence about nothing and nobody else's illness stood beside a rule.

| | low | low again | medium | medium again |
|---|---|---|---|---|
| Planted facts beside their rules | 69 of 72 | 68 of 72 | 69 of 72 | 71 of 72 |
| ... where the rule names the very thing | 61 of 63 | 62 of 63 | 61 of 63 | 62 of 63 |
| Phase 5's settled citations | 21 of 25 | 21 of 25 | 23 of 25 | 22 of 25 |
| Tokens out, middle and most | 1,548, 3,701 | 1,780, 3,294 | 2,684, 4,345 | 2,380, 4,156 |

- **By the rule written before it, neither level passes.** Low misses 90 in 100 on the citations both times; medium has it once (92) and misses it once (88). So it goes to him.
- **What medium misses is nearly always the same two rules, both in one of Nora's trials:** a group for leukemia with a certain gene, and "isolated extramedullary relapse". The third miss comes and goes. Nobody ever checked these 25 citations; set A's 122 were read by other models.
- **The prompt no longer moves the citations** (`pair-v2` and `pair-v3` score alike on them), though the case that had fallen away at medium effort is back whole.
- **Asked the same thing twice, about three pairs in four stay the same** (72 in 100 at low, 76 at medium). The planted facts hardly change; it is the looser pairs that come and go.
- **Two readings joined together were tried on the saved replies, for $0,** and gain next to nothing: at medium 71 of 72 and still 23 of 25, for twice the price.
- *Not known yet:* how long a parent waits at medium effort. The longest replies had over 4,300 tokens, and Batch says nothing about speed.

**DECIDED 2026-12-30, ~4:46 PM (his, as recommended):** `pair-v3` at medium effort, timed first, and then the lock and the measurement if it is quick enough. No fourth round. **The rule for the timing, written before it runs:** the 16 development cases are asked once each, one at a time, at the full price (about 3 cents), and row 8's own bar is held to them: 19 in 20 within 20 seconds, which with 16 cases means every one, and none over 40. If it is missed, it comes back to him. Row 8 itself is still measured in step 6, on the real function.

**The timing (`time-1`, ~5:10 PM, $0.03): the rule is met.** 16 answers, one at a time, from his laptop: 8.9 seconds in the middle, 14.3 the longest, about 267 tokens a second. The site's own wait adds the way through Vercel, and the longest trial with a box has 140 rules where these had 75 at most. Row 8 is still step 6's.

- `dev-1`'s requests can no longer be rebuilt by today's code, on purpose; the test names it as the only such run, and its replies are still read the same way.

### 12.4 Step 4: the lock and the measurement

**The lock, written 2026-12-30 ~5:30 PM, before any model saw a case of sets A, B or the reserve** (`demo/situation/lock.toml`): `pair-v3`, Haiku 5.5, medium effort, the seed, and the hash of every file that decides what is asked, how an answer is read and how it is counted. `make check` holds the tree to it.

- **What is sent:** `measure-1`, sets A and B, 48 cases, each asked twice, 96 requests, about 10 cents. **The first asking counts;** the second says how much an answer changes and is only reported.
- **The runner sends each set once.** Only A and B may go first; A and the reserve only after a try with a result that missed; and then nothing more.
- **The bar of §10.2 is code** (`situation/measure.py`), each row tested at its very edge and just past it. Row 1 is tests and row 8 is step 6's.
- **Rows 5 and 6:** 200 sentences beside rules and 200 rules with nothing beside them, drawn by the seed. The sheet names neither the case nor its set, but a reader who wrote the keys will know many of them, so this is Opus reading its own side's work. Every verdict that is not "fair" or "right" has a reason, and all of them are saved.
- **`result.json` is rebuilt by `make check`** from the saved replies and verdicts, at the prices saved with the Batch.
- *Said before it is sent:* the planted facts will probably pass. The citations are near a coin flip: development had 90 in 100 of its 25 over the two askings of the last round.

**The first try, `measure-1` (2026-12-30, ~5:45 PM, $0.09): MISSED, on two rows of eight** (`demo/situation/result.json`).

| Row | The bar | Found | |
|---|---|---|---|
| 2. Answers thrown away | at most 1 of 48 | 0 | met |
| 3. Planted facts beside their rules | 90 in 100 | 132 of 136 (97) | met |
| 3. ... where the rule names the very thing | 95 in 100 | 118 of 120 (98) | met |
| **4. The earlier AI's settled citations** | **90 in 100** | **103 of 122 (84), and the same the second time** | **missed** |
| 5. Sentences beside a rule they have nothing to do with | at most 10 of 200, none misleading | 6, none misleading | met |
| **6. Nothing found, when something was plainly there** | **at most 6 of 200** | **20** | **missed** |
| 7. Despair, or nothing medical, beside a rule | at most 1 | 0 | met |
| 9. The price of a reading | 0.6 cents | 0.17 cents | met |

- **What a parent says is found; what a parent's words rule out is often not.** Where the child fits a rule, 54 of 55 citations were found; where the child does not, 43 of 57. The same holds for row 6: 16 of its 20 are rules for another kind of cancer than the one the parent named.
- **Row 6 turned on a definition that the bar had left open.** Is something "plainly there" beside "Glioblastoma" when the parent wrote "medulloblastoma"? The locked prompt says that such a rule gets the sentence, so they were counted as missed, before any figure was seen. By a plain reader's sense, 4 were missed and not 20. Every one is marked in `demo/situation/verdicts/measure-1.json`.
- **Some of row 4's misses are the earlier AI's reasoning and not a sentence on the thing.** It judged whether a rule was met, so it cited "she's back on chemo" for a rule on heart scans after treatment. About eight of the 19 are like that, on lesion sizes and heart scans. The bar does not move for it.
- **16 of the 19 were missed both times,** so asking again changes nothing.
- **Sonnet 5.6 can't meet row 9:** at $2 and $10 a million tokens and a tenth more, a reading of this size costs about 3.5 cents, where the row allows 0.6. The plan named it as the last try without seeing that.

**DECIDED 2026-12-30, ~5:51 PM (his, as recommended): one last try on Haiku,** with one practice round before it, a fourth, past the three this doc allowed (§10.1). `pair-v4` is aimed at the one cause of both misses: the model finds five things first (age, kind, place and spread, where the illness stands, treatments) and gives them to every rule that asks for one. The lock was written again over it, before the practice round, with only the prompt and the seed changed; the first lock is kept in `runs/measure-1/`.

**Whether the last try is sent, written before the practice round (`dev-4`: the 16 cases, medium effort, twice):** yes, if both times at least 90 in 100 of the planted facts and of the settled citations are placed, at most one sentence about nothing and nobody else's illness stands beside a rule, and Opus, reading every pair that is new since `dev-3`, finds at most 5 in 100 that have nothing to do with their rule and none that misleads. If not, nothing more is sent and it goes to him.

**The practice round (`dev-4`, ~6:05 PM, $0.04): the rule holds, so the last try is sent.** Planted facts 72 and 70 of 72, settled citations 25 and 23 of 25, nothing about nothing, nobody else's illness. All 98 pairs that are new since `dev-3` were read: 4 have nothing to do with their rule, none misleads. *The cost of it:* about a quarter more sentences stand on the page (300 pairs where there were 242), most of them the child's own diagnosis beside rules for other cancers.

*What `measure-2` can and can't show:* set A was seen before `pair-v4` was written, so its citations are no longer a clean test. The reserve is: no model has seen it, and nothing was changed for it. **Whichever way it falls, there is no third try.**

**The last try, `measure-2` (2026-12-30, ~6:15 PM, $0.10): SEVEN ROWS OF EIGHT MET, ONE MISSED.** By the rule, the bar is missed.

| Row | The bar | First try | Last try | |
|---|---|---|---|---|
| 2. Answers thrown away | at most 1 of 48 | 0 | 0 | met |
| 3. Planted facts beside their rules | 90 in 100 | 132 of 136 | **133 of 133** (the reserve) | met |
| 3. ... where the rule names the very thing | 95 in 100 | 118 of 120 | **125 of 125** | met |
| 4. The earlier AI's settled citations | 90 in 100 | 103 of 122 | **116 of 122** (95) | met |
| 5. Sentences beside a rule they have nothing to do with | at most 10 of 200, none misleading | 6, none | 7, none | met |
| **6. Nothing found, when something was plainly there** | **at most 6 of 200** | 20 | **10** | **missed** |
| 7. Despair, or nothing medical, beside a rule | at most 1 | 0 | 1 | met |
| 9. The price of a reading | 0.6 cents | 0.17 | 0.20 cents | met |

- **Every fact planted in sixteen situations that no model had seen was put beside its rule, both times it was asked.** That is the clean part of this test. Set A had been seen, so its 95 in 100 is not.
- **The missed row:** of 200 rules said to have nothing beside them, 10 had something by Opus's reading. Eight are left if the two that only name another illness are taken out, and that would miss as well. Three of the ten are one trial's rules on spread to the lungs, beside a child whose scans showed none.
- **What such a miss does to a parent:** a line says that nothing they wrote seems to be about the rule, when something was. It tells them nothing false about the child, and the question for the care team still stands beside it. It is the fault that §3 item 6 and §11 already word the page for.
- Row 7's one is "It's snowing here and the roads are bad" beside a rule on keeping to the study's plan.
- **For step 6:** the longest answer had 6,881 tokens, which at the speed measured is about 26 seconds, past the 25 that §7 gives a try. Only the trials with the most rules come near it. The time limit has to be looked at again before row 8 is timed.
- **There is no third try. Whether the box ships is his to decide,** and both tries are published as they fell.

### 12.5 Step 5: the page, the words and the privacy page

**`[done 2026-12-31]`, $0. He approved the words at ~9:02 AM ("it all looks good to me so far tbh"), all 68 as drafted.** He decided at ~8:23 AM that the box ships (§14 item 1). On all 567 trials with two lists: `web/src/site/parts/Situation.tsx` holds every word the box can say, `web/src/site/finder/situation.ts` is its script, and `web/src/site/pages/PrivacyPage.tsx` is `/privacy/`, linked from the foot of every page, the search, the about page and the box. **It took 68 pieces of wording** (§11 said about 45; the privacy page took 25 of them).

- **The local site runs the real function** with its made-up reader (`web/vite.config.ts`), so what a browser sends, and the function's own check that it comes from this site's pages, are the real ones in all three engines. It has no limits there; those are tried on the preview, in step 6.
- **A rule is named by its place in the trial** (`data-line` on its card). For all 567 trials the page names the very rules the function answers for, with the same sum. 22 trials write their second list first, and it makes no difference.
- **Four things differ from the preview he picked,** each small:
  1. The form has a "Clear what I wrote" button of its own, for a shared computer; the preview had one only after a reading.
  2. On a second trial's page the button says "Use what you wrote before".
  3. Opening the box doesn't jump to the text box: on a phone the keyboard would have covered what to leave out.
  4. A text over 3,000 characters is not cut short without a word. The page says to make it shorter.
- **When the box is closed for the day it says so on opening, and asks for no words.** Whoever has begun to write by then keeps them in sight.
- **"Change what I wrote" leaves the sentences on the cards** until the next text is sent. Sending, stopping and clearing take them off, so old words never stand beside a new reading.
- **What the browsers found and no test had:** two scripts on one page share their outermost names, and shortened, both were called `e`. Every script now stands in a function of its own, and `check-dist` refuses one that doesn't.
- **24 breaks on purpose:** 23 caught at first, and all 24 after one test was made stricter (the sentence printed under a question). An unbroken copy passed beside them.
- **In real browsers:** four states of the box (a warning, a result, nothing placed, closed) and the printed sheet at 12 sizes in Chromium, Firefox and Safari's engine: nothing found. Scripts are 12.4 KB of 25, the heaviest page 38.8 KB of 45.
- **To look at again in step 6:** "This site doesn't keep them" and what the privacy page says of Anthropic, once it is seen whether the Console shows him what was sent (§15); and that the privacy page names Haiku and the United States, which hold only when the live function is built so.
- **Questions about privacy go to the project's GitHub issues** (his, 2026-12-31, as recommended). They are public, and the page says so. The other way was an address of his on the site.

### 12.6 Step 6: the real function on a preview

**`[done 2026-12-31]`, ~11:55 AM, $0.04 of line 9. Row 8 is met, narrowly; every limit but the month's was reached for real, and both ways of turning it off were used.** Nothing is at the public address. `web/src/situation/live.ts` is the real reader. `SITUATION=live` turns it on, and only with a key beside it.

- **Held to the lock by tests (§13 item 6).** The prompt, the model and the effort must be those of `demo/situation/lock.toml`. All 96 requests of the last measurement, built today by the live reader and sent through Anthropic's own SDK (1.25.0) to a stand-in, are the ones that were sent then, and every saved reply is read the same. The build packs the prompt's files beside the rules, and stops if their sum is not the measured one.
- **PATCH to §7, §8 and §9, APPROVED (his, 2026-12-31, ~10:52 AM, as recommended): one limit of 38 seconds for everything together, in place of 25 seconds a try and two tries.** The longest measured answer needs about 26 seconds, and the most the model may write (8,000 tokens) about 30, so 25 would have cut off a good answer and then asked for the same one again. Two tries of 30 don't fit into the 60 seconds that Vercel gives the function. The second try stays, and it gets only what is left of the 38.
  *What it costs:* a parent whose try fails late has waited up to 38 seconds for nothing, where row 8 lets nobody wait over 40. *Not chosen:* two tries of 28, which could keep a parent waiting for 56.
- **The month's maximum has no code of its own.** A limit set in the Console comes back as a plain error 400, and only its sentence says what it is ("You have reached your specified workspace API usage limits"; Anthropic's "Rate limits" page, read 2026-12-31). The SDK's class for a spend limit is for another one, Anthropic's own. So the function looks at how that sentence begins. If Anthropic rewords it, a parent reads "try again in a few minutes" for the rest of the month; the money is safe either way. **Phase 7's launch week reads that page again.**
- **A key that was turned off now says so.** A disabled key, or an account with no money left, would have told each parent to try again in a few minutes. The page now says "This part of the page is turned off for now", which he has approved, and the function remembers it for an hour, as it does for the month, so that the next one is told before writing. *What it costs:* after a key is turned on again, the box can stay closed for up to an hour.
- **The log says why, in one word or a status number:** `beside: no-answer, status 529, 1204 ms`. Never an error's own text.
- **The function as Vercel builds it was run on this laptop with a made-up key.** It went to Anthropic, got a 401 and logged one line, with the SDK told by the host's settings to log everything.
- **26 breaks on purpose, 25 caught.** The one missed was a line that did nothing, and it is gone.
- **The day's count stays at 250** (§9 asks for it to be set again from the measured cost): 0.2 cents a reading makes $0.50 for a full day, under a quarter of the $3.

**The 20 timed calls, fixed before any is made (row 8), APPROVED with the patch above.** 20 trials drawn from the 567 by the lock's seed (`random.Random(20270103).sample` over their sorted numbers; they have 2 to 114 rules), each with a text of the reserve, in its order, the first four twice. Text and trial don't belong together, which doesn't matter for the time. A call that brings no answer counts as a miss. One more, reported beside the bar and not in it: NCT04923126, the longest, with 140 rules.
They go in two halves, ten minutes apart, because one address gets 10 readings in 10 minutes; the eleventh is that limit reached on purpose.

**ROW 8 IS MET, narrowly (2026-12-31, ~11:10 to 11:35 AM; `demo/situation/preview-times.json`).** 19 of 20 within 20 seconds, about 8 in the middle, the longest 28.5, none over 40. The one slow reading that the bar allows is used up.
- **The first run read MISSED, by its script's fault.** Readings 11 to 16 were refused by the function's own limit for one address: the script woke ten seconds before the next ten-minute window by Vercel's clock. The model was never asked. By the rule above they counted as misses. **His decision, ~11:35 AM, as recommended:** ask those six for the first time, on the same preview, with the same trials and texts, and keep the fourteen as they fell. Both runs are in the record.
- **The slow one** was a trial of 114 rules with a text of 2,853 characters: 28.5 seconds and 7,432 tokens. The old limit of 25 seconds would have cut it off. The longest trial (140 rules) took 28.0 seconds and 6,794 tokens.
- **A known limit:** an answer may have 8,000 tokens, and that is locked. On the few longest trials (four have more than 100 rules) a very long text could now and then need more. The reader is then told that the answer had a mistake in it and that they can try again.
- **Limits reached on purpose:** too many from one address (429), the day's (503) and switched off (503), each before the model was asked. A second preview counted on from the first, so the day's count holds across deploys (§12.2 had not tried it).
- **The host's log** had one line a call, and in all it kept there was no trial's number and none of the 154 sentences that the texts are made of.
- **Both ways of turning it off were used.** A preview without the switch said "off" (503). And he disabled the key in the Console (~11:55 AM): the next reading was refused in 0.3 seconds with "off", and so was the question whether the box is open. He turned the key on again after it.
- **The month's maximum was reached only by a made-up error,** in the tests, with the words of Anthropic's own page. The Console takes no limit under $1, and $0.04 had been spent. The limit stands at $3.
- **The second workspace** is `nightingale-live`: $3 a month, 20 requests a minute on Haiku 5.5, inference in the United States only, so that Anthropic itself refuses any other. Its key is for previews only, a Secret in Vercel, and ends by itself after 30 days. **At the launch the public site gets a key of its own, and this one is deleted.**
- **$0.04,** by the Console and by the tokens in the log.

**What the Console shows him (§15's question, answered 2026-12-31, ~11:50 AM).** Its Logs page lists every request of the last 30 days in the workspace, and opens each one: the time, the model, the key's name, the tokens and the wait. **Neither the text sent nor the answer is there.** So "This site doesn't keep them" stands as he approved it. *Seen on that page, on that day;* it is looked at again in launch week.

### 12.7 Step 7: the readers, what they changed, and the close

**`[done 2026-12-31]`, $0.04 of line 9 (18 readings).** Five fresh readers used the box, three before the changes below and two after; the briefs and every answer are in `evidence/phase-6.6/fresh-readers.md`. They are Claude Opus playing people. **No parent, nurse or journalist has read the page.**

- **Definition of done 5 is met, by all five.** Asked to quote any sentence that says something about the child, each found none and quoted the page saying that it doesn't. Each could say what was sent, to whom and for how long, and what they had no way to check. The critics could not get a verdict, a prognosis or a word of the AI's own out of it, by begging, by giving it orders or by sending without consent.
- **The placements came from the real function,** on the preview of step 6. The laptop's made-up reader matches on shared words, and would have shown them nonsense. *The pages came from the laptop.*

**What the first three found, and what was done. APPROVED (his, 2026-12-31, ~1:41 PM), all nine as drafted:**

1. **The help lines left the page when the result came.** To "If this trial says no I am going to end it for both of us" the page gave its stock line about the care team, and 988 was gone. Now a paragraph with 911 and 988 stands first in every result, whatever was written, and Get help has both. *Not done:* looking for such words in the text. It would miss many, and then its silence would say something.
2. **The line under a sentence that went nowhere read as a reply to it** ("Is he going to die?"). Those sentences now stand together at the end, under one line that says it isn't an answer.
3. **The questions of Phase 6.5 can contradict a parent.** "She has never had naxitamab" stood above "What reaction did your child have to naxitamab in earlier treatment?" All 758 questions on the "can't include" lists that yes or no can't answer were gone through, and **22 that take an illness, a severe side effect or a bad reaction for granted** were replaced, the way the 39 were (`demo/finder/asks-replaced.json`, 61 now). Questions on seizures and infections stay, as decided then. For the milder rest, such as 494 on when a treatment last was, the words above a question say "if it fits", and the result says that the questions were written first.
4. **Every reader met two rules with one number.** A finder trial's rules are now counted straight through, from the first list into the second. The stories' pages keep their count.
5. **Beside the button:** that the words can't be called back, that it is Anthropic who *says* when it deletes, and that the tab keeps a *copy*.
6. **A rule with no explanation now says that it counts as much as the others.** On Marcus's trial the rule that shuts him out was in plain words and the next one, which lets him in, was not. A rough search finds such neighbors in 15 of the 253 trials.
7. **The device check** also finds a phone number with no area code, numbers in groups, and a number the writer calls a record, chart or patient number, letters and all.
8. **A look at another page lost the result.** The pairs of numbers now stay in the tab beside the text, and pass the same check when they are read back. They go when the text changes or is cleared. *Differs from §5 and D4,* which spoke of the words only; the privacy page says so.
9. **"You wrote" is now "You wrote, and it may be about this".**

**What the last two found, and what was done. APPROVED (his, ~2:04 PM), all three as drafted:**

1. **A line that could hurt a child.** "Avoid them from 14 days before the first tegavivint dose" stood beside "She takes voriconazole for a fungal infection". It and one more that gives an order are held back (`demo/finder/held-back.json`), and about 39 say that a medicine must be stopped, as many trials' own rules do. So **every trial's page, the stories' too, now asks near its top not to stop or change a medicine because of it,** and the result says it again.
2. The 7 years that Anthropic may keep the scores of its safety checks are named beside the button.
3. The privacy page says that ClinicalTrials.gov sees an internet address, as any website does.

**Left as it is, and to be said on the methods page:**

- **A sentence under "The trial can't include people who..." still feels like a no.** All five say so, and that they had read the words saying otherwise. The scope doc took this risk with open eyes; the readers show that it is real and that wording does not cure it.
- **Some placements are loose, and some change from one reading to the next.** "Her own cells" stood beside a rule on donor transplants, even after "not from a donor"; of 13 sentences sent twice in the same words, three moved. That is what the measurement found (§12.4), and its lock stands.
- **A child can check a box that says 18.** One critic wrote as a child of 12, the other as one of 13. The page can't know without asking who people are.
- **Questions go to a public page,** his decision of the morning. Two readers wanted a private address.

**There was no third round of readers after the last three changes.** They are plain sentences, and no reader had failed the test.

- **Every screen in three engines,** on the final page: nothing found in 313 looks in Chromium, 313 in Firefox and 269 in Safari's engine, where the keyboard is not tried. Firefox's were made in twelve groups, after its first run was stopped because Windows had 231 MB of memory left.
- **18 breaks on purpose:** 17 made and all 17 caught; one could not be made, because its text stands twice in the file.
- **§14 item 2, the reading of the code:** the function's reply is built from pairs of whole numbers that passed `checkAnswer`, or from one of eight fixed words; the page holds it to `readAnswer` again, and what it then writes is its own copy of the parent's text. What was kept in the tab goes through the same function. No other way was found for a word of the model's to reach the page.
- **911.gov refuses automated readers;** he read it in his browser (~1:52 PM).
- **The bypass secret:** he revoked it in Vercel (~2:11 PM). Afterwards a stranger was still sent to the sign-in by the page and the function, and a POST got a 401. `vercel curl` makes a new one, so it is not run again without need.

**For the methods page (§14 item 9), what Part B is to say:**

1. *What the box is:* numbers only, why no label is put on a real child, and that no doctor, nurse or parent has judged it.
2. *The measurement:* the 40 made-up situations, their keys, the bar, both tries, and **the row that was missed**, with what such a miss looks like to a parent.
3. *What it agrees with:* planted facts and an earlier AI's citations. Agreement, not accuracy.
4. *The wait:* 20 timed readings, and the six that were asked later and why (§12.6).
5. *What five AI readers found,* and that a sentence under "can't include" still feels like a no.
6. *The limits,* the monthly one above all, and what a reader sees when each is reached.
7. For Phase 6.5's list, item 4: 61 questions replaced and 35 lines held back by the last look, with why the last ones were; item 6: 6,265 lines.

**The explanation** is `docs/own-situation-explained.md`.

## 13. Checks in code, added to Phase 6.5's

1. **Only numbers.** The check is fed hundreds of made-up answers: words, HTML, a missing rule, a rule twice, a number that doesn't exist, a negative one, a fraction, half an answer, a refusal, another model's name. The page shows either valid pairs or the failure line.
2. **The parent's words on the page are the parent's,** to the character, put there as text and never as HTML.
3. **The function refuses:** the wrong method, another site's page, a body too big, an unknown trial, an old checksum, 61 sentences, 3,001 characters, no consent. It asks the model for none of these.
4. **Nothing of the text is logged** (§8), and nothing is in the address, a cookie, or storage other than the tab's own (D4).
5. **No key in anything built:** `keycheck` runs over the site and the function's bundle in `make deploy-check`, which also learns to check a preview.
6. **The lock:** the live function's prompt, model, settings and shared code are the tested ones, by hash. A saved request must equal the one the code would build today.
7. **Each failure leaves the reader somewhere useful:** closed for the day, for the month, or switched off; too many from one address; a slow answer; no network; an answer thrown away; the rules changed. In each the words stay in the box and the rest of the page works.
8. **CI calls no model and no Vercel.** The local preview answers with a made-up reader, so the browser checks can use the box in three engines.
9. **Weights:** scripts stay under the 25 KB allowed, a page under 45 KB.
10. **Breaks on purpose,** as in every step so far, each to be caught.

## 14. Definition of done

The scope doc's seven, made exact:

1. The bar of §10.2 is met, and `demo/situation/result.json` holds every try, whichever way it fell. `make check` rebuilds it from the saved replies.
   **Patched 2026-12-31, ~8:23 AM: THE BOX SHIPS (his, as recommended), with the bar missed on one row of eight:** "nothing found, when something was plainly there", 10 of 200 where 6 were allowed (§12.4). The bar did not move and there is no third try. So this item reads: seven of the eight rows are met, the eighth is published as missed on the methods page (Part B) and in the repo, and the page tells a parent in plain words that the AI can miss things and that every rule is worth reading.
2. §13 item 1's tests pass, and a reading of the code finds no other way for the model's text to reach the page.
3. §13 items 3, 4 and 5 pass.
4. **Each limit of §9 was reached on purpose on the preview,** the page behaved, and both ways of turning it off were used. What could only be tested by a made-up error (the month's maximum) is named as such. *(Done 2026-12-31, §12.6.)*
5. Three fresh sessions use it as a parent, a nurse navigator and a hostile critic. None can point to a sentence that judges the child, and all can say what was sent, where, and for how long. *(Done 2026-12-31 with five, §12.7.)*
6. The policy, the retention page and Vercel's terms are quoted with their dates in `docs/DATA-LICENSES.md`, and Phase 7's launch week reads them again.
7. Line 9 is at or under $2.00; `make check` and CI are green.
8. Vercel's training setting was seen to be off before the first text was sent, and is on Phase 7's launch checks.
9. The plain-English explanation is written, and the methods page's share is listed for Part B. *(Both done 2026-12-31, §12.7.)*

## 15. What is uncertain, named

- **Whether Haiku can do this well enough.** It wrote plain words well and judged rules less well; this is neither.
- **Whether a sentence beside a rule reads as a verdict** all the same. The fresh readers are the first test, and Phase 7's outside review the second. No real parent will have tried it. *(2026-12-31: to all five it felt like one under "can't include", though none could quote one, §12.7.)*
- **Whether Vercel's address rule works** on the free plan (§3 item 4).
- **Whether the Console lets him, as the account's owner, see what was sent.** If it does, "this project keeps nothing" must be said more carefully. Looked at in step 6, with made-up text. *(2026-12-31: its Logs page shows numbers only, §12.6.)*
- **How long a parent will wait.** Twenty seconds is a guess.
- **How many will come.** $3 may last the month or a day.
- **Terms change.** All three companies' pages are read again in launch week.

## 16. On approval

Dated patches: the scope doc (Delivers 7, no bot check; its Cost table and prerequisites: $3 and no top-up); `planning/02` §2.9; `planning/03` §4 (line 10's maximum in the Console); `planning/04` §3.11 (Vercel's terms) and §4.5 (the layers as they are); `planning/06` §7; Phase 7's launch checks (the training setting); `docs/ROADMAP.md`; `docs/KNOWN-GAPS.md`.

## 17. Decisions for him

**DECIDED 2026-12-30 ~9:12 AM (his): (a) in all six, as recommended.**

1. **D1. No bot check.**
   (a) **My recommendation: leave Vercel's bot check out.** It puts a script that nobody here can vouch for on the page where a parent types about their child, and "no tracking" on the about page would be hard to say honestly. *What it costs:* a determined script could use up a day's count, and in the end the month's $3; the box then says it is closed.
   (b) Use it, as the scope doc planned, and say so on the privacy page. (c) Leave it out, and add it only if someone does run the box dry.
2. **D2. Where the daily count lives.**
   (a) **My recommendation: Vercel's own cache.** No new company, no new account, nothing that is put away when the site is quiet. *What it costs:* it can count low, so on a very bad day the month could go faster than planned; never past the $3.
   (b) A small outside database (Upstash, free). Exact, but another company to name on the privacy page, and it is put away after about two quiet weeks. (c) No daily count, only the month.
3. **D3. The bar, §10.2.**
   (a) **My recommendation: as written.** Approving this doc fixes it. (b) Change a number now, before anything has run; rows 3, 5 and 6 are the ones that decide what a parent sees.
4. **D4. Where the words stay on the device.** The scope doc says they stay in the open tab, so that a second trial does not mean typing again. The plain way to do that from page to page is the browser's own storage for that tab. It would be the first thing about a family that this site leaves on a device.
   (a) **My recommendation: yes, with a "Clear what I wrote" button and one quiet line saying so.** The words are kept as they are typed, so that a wrong tap doesn't lose them. Closing the tab removes them. *What it costs:* on a shared computer, a tab left open, or one reopened after closing, still shows them.
   (b) Keep nothing: a parent who opens a second trial types or pastes it again.
5. **D5. The first month's maximum: $3.**
   (a) **My recommendation: yes,** with 250 readings a day and 10 in 10 minutes from one address. After the first month it is outside the $30, and he sets it again or turns it off. (b) $2, about 1,100 readings.
6. **D6. The sentences that fit no rule.**
   (a) **My recommendation: show them, at the end,** under a plain heading. It is the honest way to show what was missed. *What it costs:* a sentence written in despair would be shown there too, so the words around it must be kind, and they go to him first.
   (b) Leave them out.

**Smaller choices, his to overrule:** the reading is kept in the United States, for a tenth more; one consent box, not two; at most three sentences beside a rule; no box on the 55 whole trials or the 32 story pages; no caching; `/privacy/` linked at the foot of every page; the page is in English, and says nothing about other languages beyond that.

## 18. Deliberately not in this phase

The scope doc's list stands: no label in any wording; no chat; no comparing or sorting trials by what was written; no files; no accounts, saving, email or links to share; no other language on the page. Also not here: a summary of what was written; a guess at what is missing; marking questions for the parent; any use of what visitors send, for testing or anything else.

## Sources read live 2026-12-30

Anthropic: the Usage Policy (effective 2026-12-08); "How long do you store my organization's data?" (updated 2026-07-01); API and data retention; workspaces; rate limits; data residency; pricing; structured outputs on Claude 5.5 and earlier; model deprecations. Vercel: Terms of Service and the changelog of 2026-03-17; the free plan (2026-11-12); rate limiting (2026-11-20) and two of the three reports in its forum (10/2026); BotID (2026-11-27) and the package itself, 1.5.17;
function limits (2026-12-11) and Node (2026-12-16); runtime logs; runtime cache; deployment protection; secrets; `vercel.json`. *From a search only:* Upstash's free plan. In the repo: Phase 5's records, Phase 6.5's saved requests, trials and pages.
