# The demo, explained

**First half: how the demo chooses a trial and reads its rules.** Written 2026-12-22 at the close of Phase 5 Part A, from
the code (`src/nightingale_coxcomb/demo/`) and the committed data (`demo/`). The as-built record is
`docs/phases/phase-5-demo-part-a-IMPLEMENTATION.md`. The second half, below, is about the AI model's part.

No AI model has touched anything described in this half. It is all ordinary code, so anyone can run it again and get the same
files, byte for byte.

## Why a search is not enough

On 2026-12-21 the project asked ClinicalTrials.gov for recruiting studies of each story's cancer and saved the answers
as they came. For the leukemia story that was 469 studies. A search is generous: it returns studies for adults only,
studies whose every site is in another country, and studies about a neighboring disease that mention this one.

So four rules in code look at every study the search returned:

1. **Age.** The child in the story is inside the study's age limits.
2. **Condition.** The study names the story's cancer in its own title, conditions or keywords. *(Until 2026-12-27 this rule trusted ClinicalTrials.gov's index instead. See the end of this half.)*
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

## The rule that was wrong

On 2026-12-27 the second rule turned out to be a bad one. It had asked ClinicalTrials.gov's index, which files each study under medical headings by software. Nobody had checked what that index leaves out or lets in.

It was wrong in both directions. Many trials that say "B-cell ALL" are filed under a different disease, Burkitt lymphoma, and those were set aside from a story about B-cell ALL. Trials for Ewing sarcoma came up for osteosarcoma, because one heading sits under the other.
And a few studies that list "Pediatric ALL" mean *all children*, and were filed under leukemia. That is how a study of oxygen sensors ended up beside Nora's story.

**The fix was to the rule, not to the results.** A trial left only if it failed the corrected rule, and the next in the same draw took its place. 25 of the 32 stayed as they were, 7 are new, and the first draw is kept beside the second so that anyone can compare them. Changing a draw because you don't
like what came out would be cheating. Changing a rule that is measurably wrong is not, as long as you say so.

**The lesson:** when a rule leans on somebody else's labels, count what it hides, not only what it shows.

## A short check

1. A study passes all four rules. What does that tell a parent, and what does it not?
2. Why would "we chose eight good examples" be weaker than the draw, even if the same eight came out?
3. The splitter meets a rule with no heading above it. What are the two things it could do, and why does it do the one
   it does?
4. The score was 97.2% for all three versions. Why was version 3 still worth making?

---

**Second half: how the demo explains a rule.** Written 2026-12-23 at the close of Phase 5. The as-built record is
`docs/phases/phase-5-demo-part-b-IMPLEMENTATION.md`; the figures are in `docs/phases/evidence/phase-5/part-b-figures.md`.

From here on an AI model, Claude Sonnet 5.5, does the reading and the writing. Code and other models check it.

## Two steps, not one

For each rule the model is asked two separate questions, in two separate requests.

1. **What does this story say about this rule?** The answer is one of four labels, with the numbers of the sentences it
   rests on.
2. **Now explain that to a parent.** The second request is given the settled label. It cannot change it.

Asked for both at once, a model can write a smooth paragraph and then pick the label that suits the paragraph. Split in
two, the label is checked before a word of explanation exists.

## Why a story's silence is not good news

A trial says: no one with a serious infection. Lily's story does not mention an infection. It is tempting to say she is
clear of that rule. But her parent wrote a short story, not a medical record, and most of what a trial asks about was
never going to be in it.

So silence has its own label: **"The story doesn't say. Ask the care team."** The code enforces it. A label that says
anything else must name a sentence in the story, or the code changes it to that one. In this build it never had to: all
63 labels that said nothing seemed to be in the way named a sentence.

It is the most common label by far. That can look unhelpful. It is the honest answer, and it turns into a question a
family can ask.

## What the code can check, and what it can't

Code checked that the model quoted the rule it was given, word for word; that every sentence it named exists; that the
explanation kept the label; and that no word on the site's never-use list appeared. Of 869 rules the model judged, 853
passed. Of the 863 explanations written, 862 did. A failed one is not fixed or asked again. The page shows the trial's own
rule and says that no explanation is available.

**Code cannot tell whether an explanation is right.** "Transfusions are allowed" and "transfusions are not allowed" both
pass every check above.

## Who read them

So three other AI models read them.

- **Claude Opus 5.6** and **GPT-6.2 Sol**, from two different companies, each read all 862.
- They disagreed about how strict to be. Sol called 191 more cards seriously wrong than Opus would. A third model, **Gemini 4
  Hydrogen**, from a third company, settled those and six that Opus was unsure of. It sided with Sol on 21 of the 197.

To see whether the outside models were really reading, eight explanations were spoiled on purpose and mixed in: a limit
turned round, an allowance reversed. Each caught all eight. Gemini was also handed five false complaints about good
explanations, and rejected all five.

In the end 58 cards were taken off that first build. *(Since the draw was corrected on 2026-12-27, a second small build covers the 7 new trials, with the same prompts and the same three readers: 20 of its 191 were taken off, and 818 are shown in all.)* The most common fault was small and easy to miss: "only one
of these has to fit", said of rules that must all be met.

**No person read them, and no doctor.** The plan was for a person to read a share. It turned out that what the models
disagreed on was medical fine print, and nobody on this project is trained to settle that. The site says so. Three models
agreeing is some evidence. It is not proof, because they can all miss the same thing.

What protects a reader most is simpler: the trial's own words are always right beside the explanation.

## What a reading-level formula can tell

The formulas count two things: how long the sentences are, and how many syllables the words have. Out comes a school
grade. The target was grade 8. The middle trial came out at 9.0, and only 4 of the 32 met the target.

Part of that is names. "Methotrexate" and "neuroblastoma" are long words that a parent in this position may know better than
anyone. The formula can't tell a hard word from a familiar one. It also can't tell whether a sentence is true, or kind.
**A low grade means short words and short sentences, and nothing more.** The numbers are published as they came out.

## A short check, second half

1. A story never mentions the child's kidneys. A trial needs healthy kidneys. Which label, and why not "Doesn't seem to
   stand in the way"?
2. Why is the label settled before the explanation is written?
3. Give one mistake the code would catch, and one it would let through.
4. Two models from the same company agree that an explanation is fine. Why does the project want a third from somewhere
   else?
