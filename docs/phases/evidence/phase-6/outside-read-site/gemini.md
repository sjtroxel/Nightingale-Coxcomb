### 1. Stiff, tangled, vague, or squeezed sentences (worst first)

* **“There is also no figure for how often the plain words are right.”**
*Rewrite:* We also don't have a number showing how often these plain-language summaries are accurate.
* **“The other 144 only introduce or explain other lines, or say that there are no rules, so they have no label.”**
*Rewrite:* We didn't put labels on the remaining 144 lines because they either introduce other rules, explain them, or simply state that there are no rules.
* **“The counts on this page say what was checked and what was found, and none of them is a measure of how often the site is right.”**
*Rewrite:* The numbers on this page show what we checked and what errors we found—they don't measure how often the site is accurate.
* **“The model had to copy out each rule it was asked about, so that a label could not end up on the wrong one: it left out nine and copied 873 of the other 880 word for word, not counting a number at the front.”**
*Rewrite:* To make sure each label stayed matched to the right rule, we required the AI to copy out the original rule text. It skipped 9 rules, and of the remaining 880, it copied 873 word for word (ignoring the numbers at the start of the lines).
* **“In the end there were none to remove.”**
*Rewrite:* In the end, every label passed that check, so we didn't have to remove any.
* **“A rule that failed a check shows no label and no plain words.”**
*Rewrite:* If a rule failed one of our checks, we hid both its label and its plain-language summary.
* **“The headings and opening lines above a rule are repeated on its card.”**
*Rewrite:* Whenever a rule sits under a heading or an introductory sentence, we repeat that text on the rule's card so you have the context.
* **“A heading of the trial’s own is left out where it says no more than which list it opens.”**
*Rewrite:* We removed a trial's original headings if they only repeated which list was starting (like "Inclusion Criteria").
* **“Beside a story, the rules that don’t seem to apply to that child are in a closed section at the end of their list, and a line marks each place where some were taken out.”**
*Rewrite:* On the example-story pages, rules that don't seem to apply to that child are tucked into a collapsible section at the bottom of the list, and we leave a line showing where each one was pulled from.
* **“Where the two lists couldn’t be told apart, the text is shown whole, in its own order and with its bullets.”**
*Rewrite:* When our code couldn't tell the "who can join" and "who can't join" lists apart, we show the original text in one block, keeping its original order and bullet points.
* **“Blank lines, comments and backslashes are gone from it too, and codes such as the one for “less than” are shown as the sign.”**
*Rewrite:* We also stripped out blank lines, hidden comments, and stray backslashes, and turned HTML codes into normal symbols (like `<`).
* **“The ages and the kind of study are put in this site’s words.”**
*Rewrite:* We rewrote the age limits and study type in plain language.
* **“Places in the United States that are recruiting are named, with straight apostrophes changed to curly ones, and the other places there are only counted.”**
*Rewrite:* We list the U.S. locations that are actively recruiting (changing straight apostrophes to curly ones), and for all other locations we only show a count.
* **“There, 1,375 of 1,414 paragraphs, or 97.2%, are on the list where NIH has them (95% interval 96.3% to 98.0%, a rough one, because paragraphs of one trial are not independent).”**
*Rewrite:* On that test set, 1,375 of 1,414 paragraphs (97.2%) ended up on the same list where the NIH placed them. (The 95% confidence interval is 96.3% to 98.0%, though that's only a rough estimate because paragraphs from the same trial are related to one another.)
* **“The code refused to place the other 22, because no heading that it could read says which list they belong to.”**
*Rewrite:* Our code left the other 22 paragraphs unsorted because it couldn't find a readable heading to tell it which list they belonged on.
* **“A heading had run into a sentence, the code took it for a rule, and so the four rules under it, “Pregnant or breastfeeding” among them, ended up on the list of who the trial is looking for.”**
*Rewrite:* Because a heading ran straight into a sentence, the code mistook it for a rule. That caused the four rules below it—including “Pregnant or breastfeeding”—to end up on the wrong list (“who the trial is looking for”).
* **“The plan had been to go back to work on the code if it scored under 98%. After the practice trials had been scored, and before the others were, that was changed: any mistake by the code itself would send it back, whatever the score.”**
*Rewrite:* At first, we planned to revise the code only if it scored below 98%. After running the practice trials (and before scoring the final test set), we tightened that rule: any sorting mistake made by the code itself would force a revision, no matter the overall score.
* **“And the code was first written with the text of 95 trials in view, and some of them may be among those that it was scored on.”**
*Rewrite:* We originally looked at 95 trials while writing the code, and some of those same trials may have ended up in the test set we scored it on.
* **“For each rule it first gave a label, which says how the rule and the story compare, and named the sentences of the story that the label rests on.”**
*Rewrite:* For each rule, the AI first assigned a label comparing the rule to the child's story, and cited the exact sentences from the story it used to decide.
* **“Later, in a separate request, it wrote the plain words and the question. It was given the label for that, but not its own reasons, because nothing had checked those.”**
*Rewrite:* Next, in a separate step, we asked the AI to write the plain-language summary and a question for the care team. We gave it the label to work from, but not its earlier reasoning, since nobody had checked that reasoning.
* **“What a story leaves out is treated as unknown.”**
*Rewrite:* If a story doesn't mention a medical detail, we treat it as unknown rather than assuming it isn't true.
* **“Claude decided which was which by reading every line before the model was asked about any, and the reasons are public.”**
*Rewrite:* Before asking the AI to label anything, Claude read every line to sort out which ones actually needed a label, and we published the reasons for each choice.
* **“Mistakes were planted to see whether the two outside models would notice.”**
*Rewrite:* We deliberately planted errors to test whether the two outside AI models would catch them.
* **“These were plain mistakes, so this says little about subtle ones.”**
*Rewrite:* Those planted errors were obvious, so catching them doesn't tell us much about whether the models can spot subtle mistakes.
* **“Over the two rounds of reading there were 240 explanations or labels that it called seriously wrong and Claude did not, or that Claude was unsure of. Gemini agreed that 29 of them were, and put the rest down to wording or detail, or saw nothing wrong with them. The rest were kept.”**
*Rewrite:* Across two rounds of review, GPT-6.2 Sol flagged 240 labels or summaries as seriously wrong where Claude either disagreed or was unsure. Gemini agreed that 29 of those were serious errors and dismissed the rest as minor wording differences or fine as-is, so we kept the other 211.
* **“The aim was for the middle one of the 32 trials to read at eighth-grade level or below, by a formula called SMOG. It is at grade 9.0. The easiest is at 7.7, the hardest at 10.9, and three of the 32 are at eighth grade or below.”**
*Rewrite:* We aimed for a median reading level of 8th grade or below across the 32 trials using the SMOG readability formula. We missed that goal: the median is grade 9.0 (ranging from 7.7 to 10.9), and only 3 of the 32 trials hit 8th grade or below.
* **“You only give whole years, so a trial is set aside only if its age limits leave out that whole year.”**
*Rewrite:* Because you only enter your child's age in whole years, we only exclude a trial if that entire year falls outside its age range.
* **“ClinicalTrials.gov also has an index, built by software, that files each trial under the conditions it is about. This search doesn’t use it, because it gets things wrong in both directions.”**
*Rewrite:* ClinicalTrials.gov uses an automated index to tag trials by condition, but our search doesn't use it because it both misses relevant trials and includes irrelevant ones.
* **“The third try was stopped before the readers were asked, because to pass, they would have had to do better than they ever had.”**
*Rewrite:* We stopped the third rehearsal before running the AI reviewers because the numbers were already too bad to pass, even if the reviewers performed better than they ever had before.
* **“From the second try on, the money was also counted in another way, which left out what had already been paid for.”**
*Rewrite:* Starting with the second rehearsal, we changed how we counted costs, leaving out money we had already spent on earlier tries.
* **“Even a clean result has its limits: if no serious mistake is found in 200 lines, there could still be about one in every 70.”**
*Rewrite:* Even a clean test has limits: finding zero serious mistakes in 200 lines still leaves room for roughly 1 mistake in every 70 lines.
* **“They were done in an order that was set beforehand, as far as the money went: first the trials that test a treatment and take nobody over 30, then other studies with that limit, then the trials of a treatment that take nobody over 40.”**
*Rewrite:* We processed trials in a fixed order until our budget ran out: first treatment trials capped at age 30, then non-treatment studies capped at age 30, and finally treatment trials capped at age 40.
* **“16 of those were rules about who a trial can’t include, worded so that they could be taken for good news, and both readers had let them through.”**
*Rewrite:* Both AI reviewers missed 16 exclusion rules (“who can't join”) that were phrased in a way that made them sound like good news.
* **“Of the 622 trials, 208 say it in a title, and 161 only in their rules. 40 are shown whole and have titles that don’t say, and for the other 213 nothing was found.”**
*Rewrite:* Of the 622 trials, 208 mention new or returned cancer in the title, and 161 mention it only in the rules. Another 40 trials don't mention it in the title and are shown as unseparated blocks of text, and for the remaining 213 trials we found no mention at all.
* **“It answers only in numbers, and nothing that it writes can reach the page.”**
*Rewrite:* The AI only returns number codes to match sentences to rules—none of the text it writes ever appears on the screen.
* **“None of them could quote a sentence of the page that judges the child.”**
*Rewrite:* None of those AI reviewers could point to any sentence on the page that judged the child's eligibility.
* **“Of 13 sentences that were sent twice in the same words, three did.”**
*Rewrite:* When we sent 13 identical sentences twice, 3 of them moved to different rules the second time.
* **“Each time the project changes, its code makes the plain words and the counts from them again, and stops if anything differs.”**
*Rewrite:* Whenever we update the project, our code regenerates the plain-language summaries and the counts on this page, and halts if anything doesn't match.

---

### 2. Words or ideas used before they are explained (or never explained)

* **“the labels beside the stories” / “four labels beside a story”** — First mentioned in *What nobody has checked* and *The label to trust least*, but the four labels themselves are never listed anywhere on the page (only two are quoted: “May stand in the way” and “The story doesn’t say. Ask the care team.”).
* **“a card” / “lines with a card”** — Used in *What was done to the text* and *The plain words beside a story* before explaining what a card looks like on the site.
* **“The first draw” / “the second of those checks”** — Used before defining the exact four-check selection recipe.
* **“Nora” and “Jess”** — Dropped into *The first draw was faulty* as if the reader already knows who these made-up children are.
* **“the box”** — Used repeatedly in *Your own situation* and *What AI readers of the site said* to mean the parent input text box, without clearly calling it that when it first appears.
* **“SMOG” and “Flesch-Kincaid”** — Named briefly as readability formulas, with no explanation of why the same text scored grade 9.0 on one and grade 6.5 on the other.
* **“95% interval”** — Never explained in plain language for non-engineers.
* **“rehearsal”** — Used for the pre-launch test runs on 32 trials; sounds like jargon until you read the table.
* **“last look”** — Used repeatedly without clearly defining it as a final pass by Claude Opus 5.6.
* **“INITIALL”** — Appears inside a quoted rule (*“No prior chemotherapy excluding therapy given on or allowed by INITIALL”*) with no explanation that it's a trial name.
* **“hostile critic”** — Used for the AI personas without saying what that means in practice.
* **“made-up error”** — Mentioned under *Its limits* (“The monthly one was only tested with a made-up error”) with no explanation of a simulated API error.

---

### 3. Contradictions and numbers that don't add up

* **889 vs. 880 vs. 888 (The plain words beside a story)**
* *Quote 1:* “The 32 trials have 1,048 lines with a card, and 889 of them went to the model. 15 more got their label from code, because they read as the opposite of the list they are on, or say too little to judge.”
* *Quote 2:* “The model had to copy out each rule it was asked about, so that a label could not end up on the wrong one: it left out nine and copied 873 of the other 880 word for word, not counting a number at the front.”
* *Quote 3:* “All 888 explanations carry the label they were written for.”
* *Problem:* 889 minus 9 left out equals **880**. Adding the 15 code-labeled lines gives **895**. Neither equals **888** (which is also used for 887 passed checks and 818 remaining explanations). Eight explanations appear out of nowhere.


* **622 trials vs. 715 trials (The search vs. How fast it wears out)**
* *Quote 1:* “On December 28, 2026, 622 recruiting trials that take people under 18 were copied for the search, and each has a page here.”
* *Quote 2:* “All 715 trials that the searches had returned were read again one day after they were copied.”
* *Problem:* The difference of 93 trials is never explained on this page.


* **32 + 4 = 36 vs. 48 (Your own situation)**
* *Quote 1:* “Claude wrote 40 made-up situations the way a parent might, eight of them for practice and 32 for the measurement... The four stories were used as well.”
* *Quote 2:* “Answers that had to be thrown away | at most 1 | 0 of 48 | 0 of 48”
* *Problem:* 32 measurement situations plus 4 stories is **36**, not **48**. Later it adds that only 16 made-up situations were used in the last try, which makes the 48 even harder to reconcile.


* **Passing the timing bar vs. breaking the rule (The wait)**
* *Quote 1:* “19 made it, so the bar was only just met.”
* *Quote 2:* “But six of the 20 had to be asked again later, because the script that timed them had sent them too early, and the box’s own limit turned them away before the model was asked. By the rule written beforehand they should have counted as misses, and then this row would have been missed too.”
* *Problem:* You can't call the bar “met” in one sentence and admit in the next that it failed under the pre-written rule.



---

### 4. Claims that go beyond what the page supports

* **“No doctor, nurse or parent has checked anything on this site.”** — Fine as a disclosure, though earlier it says *“Another part of this project did measure AI models against physicians’ answers”*—that's fine, it's just worth keeping the boundary crisp.
* **“The model had to copy out each rule it was asked about, so that a label could not end up on the wrong one...”** — Copying text reduces the chance of misaligning a label, but it doesn't prove a label *cannot* end up on the wrong rule (especially since it skipped 9 and didn't match 7 word for word).
* **“That suggests that the keys have no careless mistakes in them.”** — One Claude session agreeing with another Claude session's answer key only shows internal consistency between the same company's models, not that the keys are free of mistakes.
* **“The rest were kept.”** (Referring to the 211 items GPT-6.2 Sol flagged as seriously wrong that Gemini downgraded.) — The page doesn't justify why Gemini's tie-break is more reliable than GPT-6.2 Sol's objection, especially since both are just AI models.
* **“None of them could quote a sentence of the page that judges the child.”** — The test only used five Claude sessions playing roles; that doesn't show a real, stressed parent won't feel judged (especially when the very next bullet says all five *still felt* like a rule under “can't include” sounded like a “no”).

---

### 5. Anything that could frighten, mislead, or hurt a parent of a sick child

* **“The children in the stories are made up.” / “No doctor, nurse or parent has checked anything on this site.”** — Right at the top, necessary honesty, though blunt enough that a panicked parent might wonder why the site is public at all without a clearer sentence telling them *how* to safely use it (e.g., to print questions for the care team, never to rule out a trial).
* **“A parent’s own sentence under ‘The trial can’t include people who…’ still feels like a no. All five said so, and all had read the lines that say it isn’t one.”** — This is a real safety risk. A tired parent reading their own child's symptom under an exclusion heading can easily conclude their child is disqualified and stop asking about the trial.
* **“16 of those were rules about who a trial can’t include, worded so that they could be taken for good news, and both readers had let them through.”** — The reverse risk: false hope or thinking a disqualifying rule is actually helpful.
* **“Another two had passed even the last look. They read as an order to avoid a medicine, and were noticed only when an AI model tried the finished site.”** — A parent could mistake a trial rule for medical advice to stop or avoid their child's medication.
* **“Nothing you wrote seemed to be about this rule. It may be one to ask about.”** — As the page notes, when a parent *did* write about spread to the lungs and the tool shows this line, they may assume the rule doesn't matter and skip it.
* **“61 of them assumed something serious, such as that a child had had a stroke.”** — Even though these were replaced, mentioning it casually here shows how easily automated questions can alarm a parent; the site shouldn't leave the impression that similar wording might still slip through.
* **“A child can check the box that says 18 or older, and both critics wrote as a child to show it.”** — Worth flagging as a known limit, though less likely to harm a parent than the eligibility/medication wording above.

---

### 6. Paragraphs that could be cut without losing anything a reader needs

* **“The short version is on the about page. / If you came here about a child, start with the search.”** — Pure navigation clutter; if kept, fold into one line at the top.
* **“The first draw was faulty”** (most of the historical blow-by-blow about Nora, Jess, and the practice-trial replacement order) — A nurse or parent doesn't need the history of a broken draft that was already fixed before launch; an engineer can read the link “The first draw, kept as it was.”
* **“Four misses and a pass”** (the full 9-row rehearsal table) — Excessive detail for a general trust page. One short paragraph noting that it took five tries, what the error limits were, and linking to “Every rehearsal, with the mistakes that were planted” gives every reader what they need without burying the page in internal logs.
* **“The wait”** — A nurse and parent do not need the story of a benchmark script sending six requests too early. One sentence stating that responses usually take about 8 seconds (and time out at 38 seconds) is enough.
* **The exact error messages inside “Its limits”** — Nobody deciding whether to trust the site needs to read the exact UI strings for character limits or monthly Anthropic caps in advance.
