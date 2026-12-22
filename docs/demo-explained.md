# The demo, explained

**First half: how the demo chooses a trial and reads its rules.** Written 2026-12-22 at the close of Phase 5 Part A, from
the code (`src/nightingale_coxcomb/demo/`) and the committed data (`demo/`). Part B adds the second half: why a story's
silence is not reassurance, and what a reading-level formula can and cannot tell. The as-built record is
`docs/phases/phase-5-demo-part-a-IMPLEMENTATION.md`.

No AI model has touched anything described here. It is all ordinary code, so anyone can run it again and get the same
files, byte for byte.

## Why a search is not enough

On 2026-12-21 the project asked ClinicalTrials.gov for recruiting studies of each story's cancer and saved the answers
as they came. For the leukemia story that was 469 studies. A search is generous: it returns studies for adults only,
studies whose every site is in another country, and studies about a neighboring disease that mention this one.

So four rules in code look at every study the search returned:

1. **Age.** The child in the story is inside the study's age limits.
2. **Condition.** ClinicalTrials.gov's own index files the study under the story's cancer.
3. **A site.** At least one place in the United States is recruiting now.
4. **Readable lists.** The study's text shows which of its two lists each of its rules is on: who can be included, or
   who is left out.

| Story | Found | Passed all four | Shown |
|---|---|---|---|
| Leukemia (ALL) | 469 | 63 | 8 |
| Medulloblastoma | 40 | 19 | 8 |
| Neuroblastoma | 108 | 40 | 8 |
| Osteosarcoma | 132 | 50 | 8 |

A study that fails is not dropped. It stays in the file with **every** rule it failed, in words the site can show ("no
US site is recruiting"). Passing means only that the study is worth reading beside the story. It does not mean the
child could join.

## Why the eight are drawn and not picked

If a person picked the eight, they could pick the ones that read well, or the ones the model does well on, without
meaning to. So a recipe picks them. Take a number fixed in advance (the seed), the story's name and the study's ID, and
run them through a standard scrambling function. Out comes a long number that nobody can steer. The eight studies with
the lowest numbers are shown. Every passing study's number is saved, so anyone can check the draw.

## What the splitter does

A trial's rules arrive as one long block of text. The demo needs them one at a time, so each can be read against the
story and explained. The splitter cuts the block into four kinds of piece:

- **A section heading** says which list follows: "Inclusion Criteria" or "Exclusion Criteria".
- **A heading** names a group or a topic: "Cohort 2 only: Relapsed".
- **A lead-in** is a line that introduces the lines under it: "Adequate liver function defined as:".
- **A rule** is one thing to check: "Total bilirubin no more than 1.5 times the upper limit".

A rule keeps its headings and lead-ins with it, because it can mean nothing without them. "Can be supported by
transfusion" needs the line above it.

**The one error that must not happen** is a rule on the wrong list. "Pregnant" on the exclusion list means one thing, and
on the inclusion list the opposite. So when the text does not say which list a rule is on, the splitter does not guess.
It says so, and the fourth rule above sets the whole study aside. And **nothing is ever thrown away**: every character of
the block ends up in exactly one piece, which a test checks on all 721 saved studies.

## Why it is scored on half an answer key

The benchmark this project uses comes with NIH's own file of trials, where each trial's rules are already separated into
the two lists. 134 of the saved studies still hold that text word for word, so for those there is an answer key: which
list NIH's file has each paragraph on.

The key was split in two by the same kind of draw. The splitter was improved while looking at one half. The other half
was left closed until the splitter was locked, and then scored. A student who studies from the exam questions proves
nothing with the grade, and the same goes for code.

**The score: 97.2%** (1,375 of 1,414 paragraphs on the list NIH has). The 39 others were each read. In 17, NIH's file
contradicts the trial's own heading. In 22, the trial's text has no clear heading and the splitter refused.

## Three versions, and what the score could not see

- **Version 1** scored 97.2% and had one real error: it missed an unusual heading, and four exclusion rules stayed on
  the inclusion list.
- **Version 2** fixed that and scored 97.2% again.
- Then all 32 chosen trials were read against their records. No rule was on the wrong list, but some rules carried the
  wrong group's name: rules for "Cohort 2" under a line that said "Cohort 1".
- **Version 3** fixed those and scored 97.2% a third time.

The score never moved, because it asks only one question: which list? Versions 1 and 2 were wrong in ways it cannot see.
**A good score says the thing it measures is good, and nothing about the rest.** That is why the project also reads.

One caution goes with it. Versions 2 and 3 were written after the closed half had been opened, so only version 1's score
is a true first look. All three are published.

## A short check

1. A study passes all four rules. What does that tell a parent, and what does it not?
2. Why would "we chose eight good examples" be weaker than the draw, even if the same eight came out?
3. The splitter meets a rule with no heading above it. What are the two things it could do, and why does it do the one
   it does?
4. The score was 97.2% for all three versions. Why was version 3 still worth making?
