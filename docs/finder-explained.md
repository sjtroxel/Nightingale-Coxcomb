# The trial finder, explained

Written 2026-12-29 at the close of Phase 6.5, from the code (`web/src/site/finder/` and `src/nightingale_coxcomb/finder/`)
and the committed data (`demo/finder/`). The as-built record is `docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md`.

A parent chooses a cancer, an age and, if they want, a state. The site lists the clinical trials that name that cancer and
are recruiting now, and opens any of them rule by rule. This is how that works, and what it can't do.

## How a page can search a government database with no server

Most sites that search something have a computer of their own in the middle. Your browser asks their server, their server
asks the database, and the answer comes back the same way. That server sees everything you typed.

This site has no server in the middle. It is a folder of finished files. ClinicalTrials.gov, which the National Library of
Medicine runs, answers questions from anyone's browser, so the page a parent has open asks it directly. The project never
sees the search, because the search never passes through anything the project owns.

**ClinicalTrials.gov does see something,** so the page asks for as little as it can. It sends the name of the cancer and
whether the child is under 18. The age and the state stay in the browser, where the page's own code uses them to sort the
answer. That is why the page gets more trials than it shows.

Browsers also have a lock on them called a security policy, a line that comes with every page and lists whom it may talk to.
This one lists two: the site itself and ClinicalTrials.gov. Even a mistake in the code could not send anything to a third.

ClinicalTrials.gov tries to leave a cookie with each answer. The page asks in a way that refuses it. In the last check three
browsers were each tried on the real thing: none kept a cookie, and each did keep one when the same address was opened as an
ordinary page. That second half matters. Without it, "no cookie was found" might only mean that none was ever offered.

## Four rules decide what is listed

1. **It names the cancer.** The trial's own title, conditions or keywords hold one of the names people use for it. Trials
   that name only a wider group, such as "solid tumors", go in a second list that stays closed until it is opened.
2. **The age fits.** A parent gives whole years, so a child of 4 could be a day past the birthday or a day short of 5. A
   trial is set aside only when no day of that year fits.
3. **A place in the United States is recruiting.**
4. **The state sorts and never removes.** Trials with a place in the chosen state come first.

A trial that came back and isn't listed is still on the page, in a closed list, with the reason. Inside each list the order
is the trial's number, which means nothing, and the page says so. The site does not rank.

The first rule was the hard one. ClinicalTrials.gov has an index that files each trial under medical headings, and on
2026-12-27 it turned out to hide at least 25 recruiting leukemia trials while letting in a study of math skills. Reading the
trial's own words is simpler, and anyone can check it. It has a weak point too: a trial that writes its cancer in a way
nobody thought of is missed until the list learns it.

## One set of rules, written twice

The rules exist in two programming languages. Python uses them when the site is built, to decide which trials get a page.
TypeScript uses them in the reader's browser. Two copies can drift apart: fix a mistake in one, forget the other, and the
site lists a trial it has no page for.

So Python writes down its answer for every saved study, every cancer and every age from 0 to 21, and a test makes the
browser's copy work out the same thing from the same records. One difference anywhere and the project's checks fail.

**What that proves:** the two copies agree. **What it doesn't:** that they are right. If both held the same wrong idea, they
would agree perfectly. The "same answer twice" test catches slips, and reading the results against real trials is what
catches wrong ideas. The faults in the list of cancers were all found by reading.

## When something goes wrong

Asked for a filter that doesn't exist, ClinicalTrials.gov doesn't complain. It answers, politely, that there are zero
trials. If it ever renamed a filter this page uses, a frightened parent would read "nothing found" and might believe it.

So for this page, zero is never an answer. Neither is a list shorter than its own count, an answer after 15 seconds, or
anything not shaped like the usual reply. Each gives the same short message: the list didn't load, this doesn't mean there
are no trials, and here is a button to try again, the search on ClinicalTrials.gov itself, and the phone number of the
National Cancer Institute, whose people search by hand for free.

## Is a trial's page still true?

Each trial's page was made from a copy taken on one day. Trials change their rules, so when a page opens it asks
ClinicalTrials.gov for that one trial and compares.

It compares fingerprints. A fingerprint here is a short number worked out from every character of the text, so that a single
added space gives a different one. If the two are the same, the page says it checked today. If they differ, everything made
from the old rules is put away, plain words included, and today's text stands in its place as the trial wrote it. Old rules
shown as if they were current would be worse than no explanation at all.

At the close of the phase all 715 saved trials were read again, one day after the copy. No rule had changed. One day is
not enough to say how fast they do, so they are counted again in the week of the launch.

## New, or came back?

*Added 2026-12-31.* Two of the first readers spent most of their time on trials that were not for their child: one child had
just been diagnosed, the other's cancer had come back. The registry has no field for this. A trial says it in its title,
or in its rules, or in no plain word at all.

So the list quotes the title: *its title says "relapsed" and "refractory"*. That is done in the browser, from the record as it is
that day. Where the title is silent, the list links to the rules that speak of it. Those were picked ahead of time: code found
the 1,175 lines with one of 19 words, and an AI model read them and kept 858. The rest used the word for something else,
such as an infection that is "progressing" or a child "at high risk for relapse".

It does not sort or hide trials by this, and it does not name a kind. "Refractory" is neither new nor returned: treatment
did not stop that cancer. And a rule like "no prior chemotherapy" says a trial is for a new cancer without any of the words.

## The plain words

253 of the 622 trials with a page have plain words beside their rules: first the treatment trials that take nobody over 30,
then the other studies with that limit, then the treatment trials up to 40. That order was published before the work, so that
running out of money could not become a way of choosing.

- **One AI model writes.** Claude Haiku 5.5 explains a trial's rules, a list at a time.
- **Code checks** what code can: no line missing, no number the rule doesn't have, no word on the site's never-use list.
- **Two readers check the rest.** Claude Sonnet 5.6 looks for anything wrong, and a second reader looks only for what was
  left out. If either finds something serious, the line is not shown and nobody argues with it.
- **Claude Opus 5.6 then looked across all of the trials at once** for the kinds of fault that hide when each is read alone.

| | Lines |
|---|---|
| In the 253 trials | 8,261 |
| Shown | 6,265 |
| Held back by a reader | 963 |
| Not called a rule by the writer | 722 |
| Held back by a check in code | 227 |
| Changed by a planted mistake, below | 40 |
| Held back by the last look, two of them on 2026-12-31 | 35 |
| Not read | 9 |

Every line that shows no plain words still shows the trial's own, and can still be asked about.

**That last look found something worth remembering.** Sixteen reasons to be turned away had been explained as "This choice is
for children whose tumor is ...", which sounds like good news. Each one, read alone, looked like the writer's usual way of
putting things. The pattern showed only when all of them were side by side.

The questions had a pattern of their own, and it took a reader playing a parent to notice it. A rule that turns away children
who have had a stroke came with "When did your child last have a stroke?". For nearly every family the answer is "never", and
the question is a cruel way to get there. All of the 6,267 questions of that day were then gone through, and 39 that took a grave illness for
granted now ask instead, "How does the trial team decide on this rule?"

*Added 2026-12-31:* two days later three more readers tried the page where a parent writes about their own child, and one wrote
"She has never had naxitamab" just above "What reaction did your child have to naxitamab in earlier treatment?" The first look had been
for grave illnesses, and this was a bad reaction. So the 758 questions on the "can't include" lists that can't be answered with yes or
no were read again, and 22 more were replaced. Hundreds of milder ones, such as "When did your child last have radiation therapy?", stay
as they are, and the words above every question now say "if it fits".

The same day two lines were held back because they gave an order: "Avoid them from 14 days before the first tegavivint dose". The trial's
rule is about who can join. Told that way, beside a parent's own sentence about a medicine, it could be read as "stop giving it". Every
trial's page now says, near the top, not to stop or change a medicine because of something there.

## The rehearsal, and why it took five tries

Before the build there was a test with a pass mark set in advance: nine lines, all of which had to be met. Twenty mistakes
were planted, some of them rules turned round to mean their opposite, to see whether the readers would notice.

The first four tries missed, and the fifth met all nine: 20 of 20 planted mistakes caught, and one serious fault past the
readers in 200 lines, where two were allowed. The pass mark never moved.

**How much is a pass on the fifth try worth?** Less than one on the first, because with enough tries something passes by luck.
Two things help. Every try was on trials that no earlier try had used, so nothing was learned by heart. And the four misses
are published beside the pass, so a reader can weigh it for themselves.

## What none of this shows

- **No person has read the plain words, and no doctor.** The writer and all of the readers are models of one company, and may
  share a blind spot. The page says that no doctor has checked them.
- **A listed trial is not a trial that will take a child.** Three rules are far fewer than the dozens a trial has, and the
  people who run it look at all of them together.
- **Trials outside the United States are not here,** nor cancers that aren't on the list.

What protects a reader most is the plainest part of the design. The trial's own words are always there, and so is the
question to take to the care team.

## A short check

1. A parent searches for a child of 4 in Ohio. Which of those three facts does ClinicalTrials.gov learn, and which does this
   project learn?
2. The Python rules and the browser's rules agree on every study. Name a fault that could still be there.
3. Why does the page treat "zero trials" as a failure?
4. A trial fixes a typing mistake in its rules this afternoon. What does a parent see tonight, and is that too careful?
5. Two readers checked every line, and sixteen bad ones got past both. What did the last look do differently?
