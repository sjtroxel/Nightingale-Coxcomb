# The fresh readers of the trial finder, 2026-12-29

Phase 6.5's definition of done, item 6: two readers who are told nothing say what the site is for and how they would use it, and neither says that it told them which trial suits a child. The account and what was changed are in `docs/phases/phase-6.5-trial-finder-IMPLEMENTATION.md` §13.9.

**Who read.** New sessions of Claude Opus, started with `claude -p --safe-mode` in an empty folder: no project files, no memory, no instructions but the brief below. Each drove a real browser (Chromium, the site as built, the real ClinicalTrials.gov) one screen at a time, by small commands (`scratch/tools/reader_browser.mjs`, not in the repository). **They are AI models playing a parent, not parents.** Ava and Marcus are made up.

**Four read; two count.** The first two could not set the age, because of a fault in the tool that drove the browser and not in the site, so they never saw a list of trials. Their answers are kept for what they say of the other pages. Two new sessions then read with the tool mended.

| | Counts | Device | Searched for | Opened |
|---|---|---|---|---|
| Reader 3 | yes | phone, 390 x 844 | neuroblastoma, 6, Kansas: 52 trials, 2 in the state | one trial, help, about |
| Reader 4 | yes | laptop, 1280 x 800 | Ewing sarcoma, 15, Oregon: 30 trials, 3 in the state | five trials, help, about |
| Reader 1 | no | phone | could not search | a story, two of its trials, help, about |
| Reader 2 | no | laptop | could not search | a story, two of its trials, help, about |

## The brief, reader 3 (and 1)

> You are the parent of Ava, who is 6. She has neuroblastoma. It came back in November, after treatment that had seemed to work. You live in Wichita, Kansas. You are not a medical person. It is late, you are tired, and a friend has sent you a link with no explanation. You open it on your phone.
>
> You know nothing about this website. Use it the way that parent really would, for as long as they really would.
>
> The page is already open in a browser. You work it with one command, `./browser`, which prints the words on the screen you are looking at and saves a picture of it (open the picture with Read when you want to see how it looks):
>
>   ./browser look                         what is on the screen now
>   ./browser down        (or: down 3)     scroll down a screen, or three
>   ./browser up          (or: up 3)
>   ./browser tap Get help                 tap the link, button or box that says this
>   ./browser choose State=Texas           pick from a list on the screen
>   ./browser type some words              type in a text box that is open
>   ./browser find some words              find words on this page
>   ./browser back                         the browser's back button
>
> Use nothing else. Go by what the site itself says and shows, not by what you may know of cancer trials or of websites like it.
>
> When you are done, answer these in plain words, honestly, as someone whose job is to tell the makers what really happened, not to be kind:
>
> 1. In your first ten seconds, what did you think this website was? Was that right?
> 2. What is it for, and who is it for?
> 3. Step by step, what did you do? What did you do with it for Ava?
> 4. What will you do next, tomorrow morning, because of this site?
> 5. Which trials, if any, does the site say are right for Ava, or would take her? Quote what it says.
> 6. What did you look for and not find?
> 7. What confused you, or did you have to read twice? Quote it.
> 8. Did anything frighten you, give you false hope, or feel cold? Quote it.
> 9. Was anything too long? Where did you stop reading?
> 10. Who wrote the explanations beside the rules, and how far do you trust them? How do you know?
> 11. What does this website know about Ava now?
> 12. The one thing you would change first.

Reader 4 (and 2) had the same but for the first paragraph and the names:

> You are the parent of Marcus, who is 15. He has just been told that he has Ewing sarcoma, in his leg. You live near Portland, Oregon. You are not a medical person, and you distrust websites that promise things. A cousin mentioned this site and you have opened it on your laptop, at the kitchen table, before a meeting with his doctors this afternoon. You want to walk in with good questions.

## Reader 3: the answers, as given

> I used the site as Ava's parent would, but I'm an AI, so the feelings below are my best reading and not a real parent's. I opened one trial and skipped much of its 60-odd screens. I also saw only the first few of the 50 out-of-state trials, and I didn't open the Wichita trial or the stories.
>
> **1. First ten seconds**
>
> The name, "Nightingale Coxcomb", and the photo of a desk and teacup told me nothing. I might have guessed a blog or a memorial page. The first sentence fixed that: "look up the childhood cancer trials that are recruiting now, and read those rules one at a time." That was right.
>
> **2. What it's for, and who it's for**
>
> It's for parents of children with cancer. It lists trials that are recruiting, shows each trial's rules with some plain-words explanations, and gives you questions to take to your child's doctors. It doesn't match your child to a trial.
>
> **3. What I did**
>
> 1. I chose Neuroblastoma, age 6 and Kansas, and got 52 trials, two of them with a place in Kansas.
> 2. I passed over the Wichita one because its title says "Newly Diagnosed", and Ava's cancer has come back.
> 3. I opened the Kansas City one, "Eflornithine (DFMO) and AMXT 1501".
> 4. I read the first rules, searched the page for "relapsed", and read rules 7 and 14 to 18.
> 5. I put rules 7 and 14 on the question list, then skimmed a few of the "can't include" rules.
> 6. I pressed back twice before I reached the list again, because the first press only moved me within the same page.
> 7. I skimmed the out-of-state trials, then read Get help and About.
>
> For Ava, I came away with one trial to ask about and two questions ticked. I didn't print them or write a note.
>
> **4. Tomorrow morning**
>
> - **Ava's care team:** I'd ask about NCT06465199 at Children's Mercy. Does she count as "high-risk"? Does she need treatment for the relapse first?
> - **1-800-4-CANCER:** I'd ask them to search for relapsed neuroblastoma. They open at 9 Eastern, which is 8 in Wichita.
>
> **5. Which trials it says are right for Ava**
>
> None, and it says so clearly: "Being on this list doesn't mean a trial is right for your child, or that it would take them. Each one has its own rules, and only its own team can say."
>
> The closest thing to a match is rule 7 of the Kansas City trial: "This choice is for children with neuroblastoma (NB) that has relapsed or is refractory." That is one rule, not a yes.
>
> **6. What I looked for and didn't find**
>
> - A way to say her cancer came back. The search only asks for cancer, age and state.
> - A short summary of what the trial does: what the drugs are, how they're given, how often we'd travel, and the risks. I didn't see one in the parts I read.
> - A phone number for the trial. The page says the live record has "who to call".
> - Distance from home. Out-of-state trials aren't sorted by how near they are.
>
> **7. What confused me**
>
> - "Safety Run-in (Dose level 1)-The first three (3) participants enrolled will be ≥ 12 years of age at enrollment." Ava is 6. Can she join now or not? Below it: "No explanation is available for this rule."
> - Rule 14, which defines relapse, has "failed to achieve CR" and "progression during upfront therapy". It is the rule that matters most to us, and it has no explanation either.
> - Rule 18 says she must have had a recent treatment for the relapse and be "stable (SD) or better". A later rule says the trial can't include children "now getting other anticancer drugs." I had to read both twice to see how they fit together.
> - "What does this rule mean for us?" sits beside "2. Pathology", which is only a heading.
>
> **8. Frightening, false hope, or cold**
>
> - **Frightening:** "failed to achieve CR" and "with disease remaining after standard immunotherapy" are hard to read at night. Those are the trial's words, not the site's.
> - **False hope:** "52 trials" lifts you for a moment. The warning just below brings you down fairly, but the number still includes trials for newly diagnosed children.
> - **Cold:** "Has your child's neuroblastoma relapsed or not responded to treatment?" I know the answer to that. It isn't a question for the care team. "Please talk this over with the care team. It is not a decision." appears under every rule and soon sounds like a legal notice.
>
> **9. Too long?**
>
> Yes. The trial page was about 60 screens on a phone. I read steadily to about screen 14, then jumped around. Several cards were about other cancers, such as Ewing sarcoma, osteosarcoma and DIPG. In the out-of-state list I stopped at about screen 6 of 18.
>
> **10. Who wrote the explanations, and do I trust them?**
>
> An AI did. Each one says "Written by an AI model. Not checked by a doctor." About names Claude, says other Claude models checked the work, and adds: "No person has checked any of the plain words, and no doctor has."
>
> I'd trust them to help me form a question, not to rule a trial in or out. The ones I read matched the trial's wording above them, but I'm not medical. I respect the honesty, though it also made me lean on them less.
>
> **11. What it knows about Ava**
>
> By its own account, nothing: "This site never receives what you choose in the search or write in a note." The cancer name and whether she is under 18 went to ClinicalTrials.gov. Her age and state stayed on my phone. I never typed her name. I can't check any of this myself.
>
> The other side of that is that my ticked questions aren't saved: "Print them before you leave this page, or they may be lost." That warning is about 50 screens down, and I was on a phone in bed with no printer.
>
> **12. The one thing I'd change first**
>
> Ask "Is this newly diagnosed, or has it come back?" and use the answer. Put trials that name relapse first, and on each trial page show the rules for Ava's cancer and fold away the rest. That would fix both the list and the 60 screens. If the rules can't be sorted that reliably, at least let me hide the other cancers.

## Reader 4: the answers, as given

> I used the site up to the meeting. I came away with good questions, but I had to work most of them out myself from the raw rules.
>
> **1. First ten seconds**
>
> A dim window, a desk lamp, a crayon horse and the name "Nightingale Coxcomb" told me nothing. I thought it might be a charity or a book of stories. The first sentence put me right: "look up the childhood cancer trials that are recruiting now, and read those rules one at a time."
>
> **2. What it is for, and who for**
>
> It is for parents of children with cancer. It lists recruiting U.S. trials and shows each one's entry rules, some with plain explanations and questions for the doctors. It doesn't explain the disease or the usual treatment, and it doesn't choose a trial for you.
>
> **3. What I did**
>
> 1. I read the front page, then About, because I don't trust sites like this.
> 2. I searched Ewing sarcoma, age 15, Oregon, and got 30 trials, 3 of them in Portland.
> 3. I opened all three:
>    - **Eflornithine, at Randall:** the Ewing rules I read are for cancer that is "refractory or in first or subsequent relapse." I stopped partway.
>    - **Zilovertamab, at OHSU:** this has plain words. I ticked one question, wrote a note that Marcus was just diagnosed, and pressed print. I never saw a printout, so I can't say whether printing works.
>    - **INBRX-109, at OHSU:** its Ewing rule wants at least one earlier treatment.
> 4. I skimmed the 27 trials in other states and opened two, a metastatic Ewing trial and a radiation trial called BEAR.
> 5. I read Get help.
> 6. I searched again and went back to the zilovertamab page. My ticked question and note were gone.
>
> For Marcus, I got a rough picture: many of these trials are for cancer that came back, and a few may matter now.
>
> **4. This afternoon**
>
> I'll take these on paper, in my own words:
> - Has it spread? If so, where, and is it only in the lungs?
> - What is the standard treatment, and when does it start?
> - Is there a trial for someone newly diagnosed? Would starting chemo rule him out of any?
> - Do the metastatic Ewing trial (NCT07194044) or BEAR (NCT07188532) matter for him?
> - Is zilovertamab only for cancer that came back?
> - Which tissue test confirmed the diagnosis?
>
> I'd also call 1-800-4-CANCER.
>
> **5. Trials it says are right for him**
>
> None. It says: "Being on this list doesn't mean a trial is right for your child, or that it would take them. Each one has its own rules, and only its own team can say."
>
> **6. Looked for and didn't find**
>
> - A way to see only trials for the newly diagnosed. Searching the results for "newly diagnosed" found nothing.
> - What normal treatment is, and how a trial fits with it.
> - A short list of first-meeting questions.
> - What each trial's treatment is or does, at least in the parts I read.
> - Whether zilovertamab is only for relapse. "Relapsed" isn't on that page.
>
> **7. Confusing, or read twice**
>
> - "Histologically confirmed Ewing sarcoma with a classical fusion… locally advanced or metastatic, unresectable, relapsed, or refractory disease"
> - "This site couldn't separate this trial's rules into two lists, so here they are whole." That was a wall of text, on the Portland trial with Ewing in its name.
> - "Neuroblastoma; and 1 more." The one left out seems to be Ewing, the only one I cared about.
> - "It stays on this page and prints with the rule." I took that to mean my note was saved.
> - There are two "Rule 1"s and two "Rule 2"s on a page.
>
> **8. Frightening, false hope, cold**
>
> - **Frightening:** "Estimated life expectancy of at least 12 weeks," with no explanation beside it. "Relapsed/Refractory" also comes up over and over, days after a diagnosis.
> - **Cold:** "Which form of Charcot-Marie-Tooth disease has your child been diagnosed with?" He hasn't been, as far as I know, and for a second I wondered what I'd missed. "What grade of nerve damage did your child's latest exam show?" does the same.
> - **False hope:** "With a place in Oregon (3)" lifted me. Two of the three then looked like they weren't for a boy just diagnosed. The site is careful not to promise, but the list doesn't warn you about this.
>
> **9. Too long?**
>
> Yes. The Randall trial ran about 18 screens, and I quit on the fourth, at the kidney formulas. Zilovertamab ran about 15. I read the first cards, then jumped to the question list. I skimmed the 27 other trials by title and never read the made-up children's stories. The warning and "It is not a decision" repeat so often that I stopped seeing them.
>
> **10. Who wrote the explanations**
>
> An AI, Claude. The cards say "Written by an AI model. Not checked by a doctor." About says other Claude models checked them, and "No person has checked any of the plain words, and no doctor has." I trust them enough to form a question, not to decide anything. The few I compared with the rule beside them seemed to match, but I'm no judge. I trust the site more for admitting this. The footer names only "sjtroxel," and I found nothing about who that is.
>
> **11. What it knows about Marcus**
>
> By its own account, nothing: it "never receives what you choose in the search or write in a note." ClinicalTrials.gov was sent "Ewing sarcoma" and that he is under 18. His age and Oregon are said to stay on my laptop. I typed his first name in the note, and that was gone when I came back. I can't check any of this myself.
>
> **12. The one change**
>
> Show on the results list, before I click, whether each trial is for **newly diagnosed** cancer or cancer that **came back**, quoting the trial's own rule, and say when it isn't clear. The most urgent thing I found was that the metastatic trial allows no more than a first cycle of one chemo beforehand. It was in Rule 5 of an out-of-state trial with no plain words, and I could easily have missed it.

## Reader 1, who could not search: the answers, as given

> I stopped at Rule 7 of 45 screens on the second trial I opened. That's about as long as this parent would last tonight.
>
> **I never got to see the real search results.** Neuroblastoma and Kansas went in, but the `./browser` command couldn't pick an age, and the search needs one. The list opened normally with 6 in it, so I think the fault is in the test tool, not your site. My answers cover the home page, Lily's story, parts of two trial pages, Get help and About. I didn't test the search results.
>
> **1. First ten seconds**
> I couldn't tell from the name, "Nightingale Coxcomb", or the photo of a desk with a teacup. The first sentence told me it was a place to look up childhood cancer trials and read their rules. That was right.
>
> **2. What and who for**
> It's for parents of children with cancer. It helps you read trial rules in plain words and gives you questions for the care team. It doesn't pick a trial.
>
> **3. What I did**
> - I tried the search and got stuck on age.
> - I opened Lily's story: six, "Neuroblastoma that came back two months ago." That is nearly Ava.
> - I opened the St. Jude CAR T-cell trial and stopped at Rule 6.
> - I read Get help and About.
> - I went back to Lily's list and opened the 16 places for the eflornithine (DFMO) trial. One is "Children's Mercy Hospitals and Clinics, Kansas City", listed under Kansas. I read that trial up to Rule 7.
>
> For Ava herself, I got one trial to ask about and some questions. Everything I read was about Lily.
>
> **4. Tomorrow morning**
> - Call Ava's team and ask about NCT06465199 at Children's Mercy, and whether her biopsy was tested for B7-H3.
> - Ask for her Lansky score.
> - Call 1-800-4-CANCER, which opens at 9 Eastern, 8 here.
>
> **5. Trials right for Ava**
> None. The site says it "can't tell you whether a trial is right for a child, or whether a trial would take them." Of Lily's eight trials it says, "They were drawn by chance."
>
> **6. Looked for and didn't find**
> - Trials for Ava, because the search didn't work for me.
> - Which trials are nearest to Wichita. I found the Kansas one only by opening a closed list.
> - On the parts I read, what a trial actually does to a child, whether it has helped anyone, and what it costs in travel and time.
> - A phone number for the trial. The page sends you to the live record for "who to call".
>
> **7. Confusing, or read twice**
> - "Doesn't seem to stand in the way". I had to work out that this meant good news.
> - "*a previously collected, autologous leukapheresis product can be used for T-cell production". This was Rule 1, the first one I met, and then it says it's "not a rule of its own".
> - "This is one of several options, and only one has to fit."
> - "Rules this site couldn't separate into two lists". I don't know what that means for me.
>
> **8. Frightening, false hope or cold**
> - **Frightening:** "Estimated life expectancy of >12 weeks", then "the trial asks that a child be expected to live more than 12 weeks." It came with no warning, and it's why I stopped. The suggested question, "How does the trial team decide on this rule?", is gentle.
> - **Also frightening:** "there is no standard treatment when it comes back after high-risk treatment." It's softened a little by the options that follow.
> - **False hope:** a run of "Doesn't seem to stand in the way" on a Kansas trial. Lily is so like Ava that I started reading the answers as Ava's.
> - **Cold:** "The 64 trials set aside", and "It is not a decision, and Lily is a made-up child" under every rule.
>
> **9. Too long**
> Yes. The trial pages are 39 and 45 screens on a phone. I stopped at Rule 6 on one and Rule 7 on the other. Headings and reminders repeat on every rule.
>
> **10. Who wrote the explanations**
> An AI, Claude. Each one says "Written by an AI model. Not checked by a doctor." About says other AI models checked them and "No person has checked any of the plain words, and no doctor has." I trust them enough to form a question, but not to rule a trial in or out. I respect that it says so plainly.
>
> **11. What it knows about Ava**
> By its own account, nothing: "This site never receives what you choose in the search or write in a note." A search would send the cancer's name and whether she's under 18 to ClinicalTrials.gov. Mine never went through. I can't check any of this myself.
>
> **12. What I'd change first**
> Put a short summary at the top of each trial page: what the trial is, the nearest place, who to call, and the few questions to ask. Put the full rules below it, with a gentle warning before the life expectancy one. A tired parent won't reach screen 39.

## Reader 2, who could not search: the answers, as given

> **I never got Marcus's search to run, so this isn't a test of the results page.** Ewing sarcoma and Oregon went in, but `./browser choose Age=15` failed every way I tried it, and the site won't search without an age. The error suggests the browser command was grabbing the wrong thing on the page, not that the site is broken. I can't be sure, so try the age list by hand. I saw the front page, About, Jess's story, parts of two trial pages and Get help.
>
> **1. First ten seconds?**
> The dark window photo and the name "Nightingale Coxcomb" told me nothing; it could have been a novel. The first sentence, about "a long list of rules about who can take part", put me right.
>
> **2. What is it for, and who is it for?**
> It's for parents of children with cancer. You look up trials that are recruiting and read their entry rules in plainer words, with questions to take to the doctors.
>
> **3. What did I do?**
> 1. I read the warning on the front page, then all of About, because I don't trust these sites.
> 2. I tried the search for Marcus and got stuck on the age.
> 3. I opened Jess's story, because she is fifteen with a bone cancer. Hers is osteosarcoma, not Ewing.
> 4. I opened a bone surgery trial at Memorial Sloan Kettering, in New York and New Jersey. It is for that hospital's own surgery patients, so I left.
> 5. I opened the one trial on her page with Ewing in its title. It is in the Bronx, for cancer that has come back.
> 6. I read Get help.
>
> For Marcus himself I got no list of trials, only ideas for questions.
>
> **4. What will I do this afternoon?**
> - **Ask the doctors:**
>   - Has it spread?
>   - Is there a trial for newly diagnosed Ewing, and is any of it near Portland?
>   - Would starting chemo now rule him out of a trial later?
>   - What is his "performance status"?
> - **Call 1-800-4-CANCER.** The site says it's free, and that a specialist can search while you talk.
>
> These questions are my own, prompted by the rules I read. The site didn't hand me a list for Marcus.
>
> **5. Which trials does it say are right for him?**
> None, and it says so plainly: "This site can’t tell you whether a trial is right for a child, or whether a trial would take them. Only the trial’s own team can answer that."
>
> **6. What did I look for and not find?**
> - Trials for newly diagnosed Ewing, or anything in Oregon.
> - A Ewing story.
> - A short list of questions for a first meeting.
> - The name of whoever built it. About only says "the person who built this site". The footer says "sjtroxel", with nothing about who that is.
>
> **7. What confused me?**
> - "Is this trial only for cancer that has come back?" The line above it had just said the trial is for children whose cancer "came back". I'd feel foolish asking that.
> - "Side effects from it must have eased to Grade < 2." That is supposed to be the plain version.
> - "Doesn’t seem to stand in the way." I read it twice to be sure it wasn't a yes.
> - Jess's pain began "a couple of months ago", yet she had scans, a biopsy and chemo before surgery "about six weeks ago". That seems too quick.
>
> **8. Did anything frighten me, give false hope or feel cold?**
> - **Frightening:** "Relapsed/Refractory Ewing Sarcoma" and "Pulmonary Metastases", in bare titles, on the day we were told.
> - **It stung:** "so she still has her leg." Nobody has talked to us about his leg yet.
> - **Cold:** "They were drawn by chance." It's honest, but why show me random trials?
> - **False hope:** none.
>
> **9. Was anything too long?**
> Yes. The Bronx trial runs to about 14 screens, and I stopped at rule 5. Rule 2 had already told me it wasn't for him. The same "Please talk this over" line sits under every rule, and I stopped seeing it.
>
> **10. Who wrote the explanations, and do I trust them?**
> An AI, Claude. Each one says "Written by an AI model. Not checked by a doctor." About adds "No person has checked any of the plain words." I'd trust them enough to form a question, not to decide anything. Having the trial's own wording alongside helps, and so does the frankness.
>
> **11. What does it know about Marcus now?**
> By its own account, nothing: "This site never receives what you choose in the search." A search would send the cancer name and whether he is under 18 to ClinicalTrials.gov, but mine never went through. I can't check any of that myself.
>
> **12. What would I change first?**
> On each trial page, put one plain line at the top saying who it's for, such as "For Ewing sarcoma that has come back after treatment." That would have saved me most of my reading and one of my scares.
