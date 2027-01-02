# Chatgpt's reply, as pasted 2027-01-02 ~2:26 AM (the free app, its default model, not recorded)

Worked for 15s
Overall assessment
1. What I would tell you about this project — three sentences

This looks like a serious, unusually transparent piece of experimental work, rather than somebody inventing impressive-looking AI statistics to promote a website. The person has clearly put considerable thought into experimental controls, reproducibility, statistical uncertainty, and admitting limitations, although there are some weaknesses and inconsistencies that I would want explained before giving the work my full confidence. My biggest reservation is that the experiment establishes performance on a small, artificial, potentially contaminated benchmark, not competence in the childhood-cancer setting that gives the project its purpose.

That is my honest overall judgment: promising and conscientious technical work, but not strong evidence of clinical usefulness.
2. The strongest case against it: the skeptical statistician's argument

I think a skeptical statistician could make a fairly devastating argument without accusing the author of dishonesty or incompetence.

It would go something like this.

The experiment measures agreement with a particular set of physician judgments, not clinical correctness.

That distinction matters enormously.

The physicians' answers are treated as the reference standard. But page 2 admits that those physicians had GPT-4's answers in front of them when they made their judgments.

The project acknowledges that this may have influenced the physicians. It also acknowledges that models resembling GPT-4 might consequently receive an advantage.

This is not a minor technical qualification. It means that the experiment may partly measure how well models reproduce an existing AI-assisted set of judgments.

The physician consensus is a reference standard, but it is not an independently established truth.

Second, the sample is very small for the conclusions people might want to draw.

There are 959 scored judgments, which initially sounds substantial.

But those judgments come from just 53 patients.

The author correctly recognises that judgments from the same patient are correlated and uses patient-level resampling rather than pretending that all 959 observations are independent.

That is good statistical practice.

However, 53 patients remain 53 patients. The benchmark contains relatively few independent examples, and the intervals are correspondingly uncertain.

There is also a fundamental generalisation problem: the patients are synthetic, their descriptions are short and tidy, and the benchmark is not specifically about childhood cancer.

The 191 judgments concerning children do not solve this problem. Those judgments concern children whose descriptions do not mention cancer.

Third, the benchmark may not be independent of the models' training histories.

The author says the patient descriptions have been public since 2016 and the physicians' answers since 2024.

That means the models might have encountered the material during training.

The contamination check is particularly weak:

    The free model was given the first half of 10 descriptions and asked to go on, and what it wrote was held against the real second half. It repeated 10 or more words in a row in 0 of the 10.

This does not establish that the model had not encountered the benchmark.

The author admits as much, which is commendable. But the underlying problem remains unresolved.

Only one model was checked, and the check does not test whether a model remembers the answers without remembering the exact wording.

Fourth, the statistical comparisons are more fragile than the headline results might suggest.

The author has made three comparisons primary in advance, which is considerably better than selecting whichever results look impressive afterwards.

But there are only 53 patients, the intervals are bootstrap intervals, and the author acknowledges that their coverage may be imperfect.

There is also an important distinction between statistical detectability and practical importance.

For example, Opus beats Haiku by 5.1 percentage points. The interval excludes zero, so the difference is statistically distinguishable under the chosen procedure.

That does not establish that the difference matters in practice, that either model is sufficiently accurate, or that Opus would be preferable in a clinical setting.

Likewise, a 70.7% agreement score is not a demonstration of safe clinical-trial matching.

Fifth, the benchmark rewards reproducing the physicians' categorical answers, not necessarily reasoning correctly.

This is particularly important because the models provide explanations, but nobody has checked those explanations.

A model could give a correct answer for a completely incorrect reason.

It could also give a wrong answer despite having identified the relevant clinical issue correctly.

The scoring system cannot distinguish these situations.

The project is therefore measuring answer agreement, not the quality of clinical reasoning.

The statistician's final verdict would be:

This is a reasonably well-designed benchmark experiment with a carefully described scoring procedure. It is not a validation study of an AI clinical decision-support system, and its results should not be presented as evidence that these models can reliably identify suitable childhood-cancer trials.

I think that is the strongest criticism, and it is largely supported by the author's own disclosures.
3. Which sentences claim more than their evidence supports?

There are several. Some are genuinely problematic; others are mostly matters of statistical wording.
A. Statistical uncertainty is described incorrectly

    "The line through it is its interval, the range the true share probably sits in, which is wide because 959 judgments from 53 patients are not many."

The phrase "the range the true share probably sits in" is not a technically correct description of a frequentist confidence interval.

A 95% confidence interval does not mean there is a 95% probability that the true value lies inside this particular interval.

It means that the procedure used to construct the intervals would cover the relevant parameter in approximately 95% of repeated samples, assuming its statistical assumptions hold.

The distinction matters because the project is trying to educate readers about uncertainty.

I would prefer something like:

"The interval shows the uncertainty around the estimated score. Under the assumptions of this method, intervals constructed this way would contain the underlying value in approximately 95% of repeated samples."

There is a further question about what underlying population the author wants to generalise to. The 53 patients are a fixed benchmark, not a random sample demonstrably representative of future clinical-trial patients.
B. The description of general performance is too broad

    "So these scores show how well AI models read the rules of clinical trials in general."

Not quite.

They show how five particular configurations performed on one particular benchmark of synthetic patient descriptions and clinical-trial criteria.

That is evidence about a particular task, not AI models' ability to read clinical-trial rules generally.

The author should distinguish between:

    Performance on this benchmark.

    Performance on other synthetic clinical-trial matching datasets.

    Performance on actual clinical records.

    Performance in a real clinical workflow.

Those are different questions.

The sentence would be much stronger if it said the scores show how well these particular setups performed on a general clinical-trial matching benchmark.
C. The description of the reference answers risks overstating their authority

    "Three physicians had already settled the answer to each."

This sounds reassuring, but the methods page reveals that the physicians saw GPT-4's answers before forming their own.

The reference answers are consequently not simply three independent physicians' judgments.

They are an adjudicated set of judgments potentially influenced by another AI system.

The author eventually explains this, but the opening description gives the reference standard more authority than it deserves.
D. The reproducibility claim needs a qualification

    "A check scores them again each time the project changes, and must get exactly these figures."

This is defensible if it means that the saved responses are rescored using the project's code.

But it could easily be understood as saying the experiment itself can be repeated and will reproduce the same results.

It cannot.

The author later explains that Claude's responses are stochastic and that repeated runs can differ.

The distinction should be made explicit in the headline claim:

The saved data and scoring procedure are reproducible; the original model outputs are not necessarily reproducible.
E. The claim about safeguards against bias is too reassuring

    "What stands against a tilt is that the rules were locked before any setup was scored, that another company’s model reviewed them first, and that every reply is public, so anyone can score them again."

This is one of the sentences I would challenge most strongly.

Locking the rules before scoring is a meaningful safeguard against changing the analysis to obtain attractive results.

Making the data public is also valuable.

But an AI model from another company reviewing the rules is not an independent scientific audit.

It is another model reviewing work produced substantially with AI assistance.

There is no indication that an independent statistician, clinical-trial methodologist, or physician unaffiliated with the project audited the experiment.

The sentence makes the safeguards sound more substantial than they are.
F. The budget claim is misleading

    "The project set itself a limit of $30.00 for everything, this site included."

Later:

    "The total is what was paid for AI models and for rented graphics cards. It leaves out the Claude subscription the project was built with, the laptop and its electricity."

These statements do not sit comfortably together.

If the subscription, laptop, and electricity are excluded, then the $30 budget was not a budget for everything.

It was a budget for certain direct expenses.

That is not necessarily a serious financial problem, but the wording should be corrected.
G. The comparison language could encourage overinterpretation

    "The two are distinguishable on this benchmark."

This is technically defensible given the stated intervals and decision rule.

However, a nontechnical reader could interpret "distinguishable" as meaning that one model is meaningfully or reliably better in the real world.

It means only that the chosen statistical comparison produced an interval excluding zero on this benchmark.

The author should be careful not to let this become a claim about practical superiority.
H. The contamination check is described more positively than its value warrants

    "One check cost nothing."

This is true financially, but the check's evidential value is very limited.

The author does acknowledge this immediately afterwards.

I would not call it dishonest or seriously misleading, but I would not give this check much weight in assessing the benchmark's independence.
4. What contradicts something else, or looks wrong?

There are a few things worth raising directly with the author.
A. The $3.56 training cost is described differently on the two pages

Page 1:

    "Training it cost $3.56 once, for rented graphics cards."

Page 2:

    "Rented graphics cards, for the teacher and the training | $3.56"

These are not the same description.

The second says that the $3.56 covers both running the teacher model and training the smaller model.

The first attributes the entire amount to training.

This is a straightforward reporting inconsistency. It should be corrected.
B. The number of requests needs clarification

Page 2 says:

    "The code of the second entry learned to score the teacher and the fifth setup, and was locked again before the teacher took the test."

And, under the reproducibility section:

    "make requests-check The test set and the locked settings make all 2,100 requests that were sent in the official runs, byte for byte."

But the table under "Every run" lists:

    Free model, as published: 210 requests.

    Free model memory check: 10 requests.

    Haiku: five runs of 210 requests each.

    Sonnet: 210 requests.

    Opus: 210 requests.

    Teacher: 210 requests.

    Fine-tuned model: 210 requests.

That adds up to 2,110 requests.

There is a possible explanation: the 10-request memory check may have been excluded from the 2,100 official requests.

But the wording does not make that distinction clear.

I would ask the author to confirm it.
C. The number of judgments and the number of rules in requests are not reconciled

Page 2 says:

    "That comes to 1,015 judgments."

Later:

    "That is 210 requests, with 1,094 rules in them."

There are 79 more rules in the requests than there are judgments in the original benchmark.

This may have a legitimate explanation arising from how rules were grouped into requests and how the physicians' records were structured.

But the page does not explain it.

Given how much attention the author pays to counting and exclusions, I would expect an explicit reconciliation.

It is not enough to say that 959 judgments were scored and 56 excluded. That accounts for 1,015 judgments, not 1,094 rules.
D. The name "as published" is potentially misleading

Page 1:

    "Free model, as published Qwen3.5-4B, on a laptop"

Page 2:

    "Both copies of the free model were made from its publisher’s own files in the same way, and cut down to about 5 bits a number so that they fit on a laptop’s graphics card."

And:

    "The copy made here and the ready-made one in Ollama’s library gave the same answer on 60 of 124 rules."

The model called "as published" is not necessarily the untouched published model.

It is a particular quantised copy derived from the publisher's files.

The author does explain this in the methods, which is good. But the results-page label is not sufficiently precise.

I would call it something like "base model, quantised for laptop use."

That makes the comparison easier to understand.
E. The training-selection procedure deserves clarification

Page 2:

    "The training went over those answers three times. After each pass the model was tried on 285 answers about 10 patients it was never trained on; the copy from pass two did best, and was the one kept."

This is a reasonable approach to selecting a training checkpoint.

However, the validation set is only 10 patients.

There is also a separate selection process in which the model was picked from three candidates using another patient set.

Neither is necessarily improper, but the resulting model has been selected and tuned using limited data.

That matters when interpreting its final benchmark performance.

I would want to know whether the validation patients were independent of all other model-selection activities and whether there were any overlapping source documents between the training and test datasets.
F. The comparison with GPT-4 is not a clean model comparison

Page 1:

    "On the same judgments they agree with the physicians’ on 842 of 959: 87.8% ... more often than any of the five."

Page 2 explains that the physicians saw GPT-4's answers when forming their own judgments.

The author correctly excludes GPT-4 from the main chart.

But even mentioning its superior score invites readers to compare it with the other models.

The author acknowledges the problem, so I would not call this an outright error.

However, the GPT-4 result should be regarded as a historically interesting observation, not evidence that GPT-4 is better than the five tested setups.
5. What would I expect a careful project to tell me that these pages leave out?

This is where I would focus if I were interviewing the person.

The methods are extensive, but there are some important missing pieces.
1. A clearer account of the human reference standard

I would want to know:

    Were the three physicians specialists in clinical-trial eligibility?

    What was their relevant clinical experience?

    Were they independent of the original NIH research team?

    How frequently did they disagree before reaching consensus?

    Were they allowed to revisit their answers?

    Was their agreement measured before adjudication?

Most importantly, did anyone independently re-evaluate a sample of the reference answers without seeing GPT-4's output?

The current pages describe the potential GPT-4 influence, but do not quantify the underlying reliability of the physician judgments.
2. A more complete account of contamination risk

The author acknowledges possible exposure to the benchmark during model training.

I would expect a stronger investigation of:

    Whether any test patients appear in the TREC training material.

    Whether any trial descriptions or eligibility rules overlap between training and test material.

    Whether the fine-tuning data contains examples that are very similar to the benchmark.

    Whether any model provider can confirm the relevant training cutoff or data exclusions.

I realise some of this information may be impossible to obtain.

But the absence of evidence of contamination is not evidence of its absence.
3. A meaningful clinical error analysis

The results contain interesting error categories, especially the handling of insufficient information and exclusion criteria.

But the analysis stops short of asking what those errors would mean in practice.

For instance:

    Which mistakes could incorrectly suggest that a child is eligible?

    Which mistakes could wrongly rule out a potentially suitable trial?

    How often does a model confuse missing information with an actual exclusion?

    Are certain kinds of clinical criteria systematically misunderstood?

The author should not need to claim that the experiment establishes clinical safety to provide a more informative error analysis.
4. An analysis of the children separately

The page says:

    "The children were not scored apart, because that was not planned before the results were known."

I respect the decision not to manufacture a post-hoc finding.

However, there are 191 judgments concerning children.

I would expect at least a clearly labelled exploratory analysis, with appropriate warnings about its small sample and post-hoc nature.

It would be particularly relevant given that the website is about childhood cancer.

The author could report the results without pretending that they establish anything about childhood cancer.
5. Independent human review of the explanations

The project explicitly says:

    "Nobody has checked whether the reasons the setups gave for their answers were right."

That is a significant omission.

The models are being asked to interpret eligibility criteria, and their explanations may be central to how someone using the system would assess their output.

I would want a physician to examine a sample of explanations, looking at whether:

    The model identified the relevant criterion.

    Its interpretation of the patient's description was correct.

    It overlooked contradictory information.

    Its stated reasoning actually supported its answer.

A model that gives the right answer for the wrong reason is not necessarily a dependable tool.
6. An independent replication

The project has a great deal of internal reproducibility machinery.

That is valuable, but it is not the same as independent replication.

I would want another person, preferably someone with statistical and clinical-trial expertise, to run the scoring independently and review the methodology.

Even better would be an independent evaluation using a genuinely separate dataset.
7. More precise model identification

The pages give model names and settings, but I would want exact immutable model-version identifiers, API version information, and any relevant provider-side configuration details.

This is particularly important because the author says the providers' default randomness settings applied.

The author is commendably honest about stochastic outputs, but an experiment is easier to reproduce if the exact model versions and execution environment are documented as precisely as possible.
8. A clearer distinction between the research experiment and the actual website

This is especially important.

The author repeatedly explains that:

    The benchmark is not about childhood cancer.

    The stories are fictional.

    The plain-language descriptions were AI-written.

    Those descriptions have not been checked by a doctor.

    The website has not been tested using children's medical records.

I would want to understand exactly what the website does with a visitor's information.

Does it merely help someone search for trials? Does it interpret patient circumstances? Does it suggest potential eligibility?

What safeguards prevent someone from interpreting a search result as a clinical recommendation?

The benchmark does not answer those questions.

My biggest missing item is a clear independent assessment of the actual website's behaviour. A good benchmark experiment does not automatically make a good patient-facing service.
6. What was hard to follow, even for me?

There are several passages where the writing is unusually difficult to follow.

The author clearly wants to use plain English, which is admirable. But sometimes the effort to avoid technical vocabulary makes the explanation less precise.
A. The explanation of the training decision

    "One decision did rest on the test. A rule written beforehand said that nothing would be trained unless the teacher’s score was clearly above the free model’s, with the whole of the 95% interval above zero."

I understand the intended meaning, but it takes some work.

The author means that the larger teacher model had to demonstrate a statistically supported advantage over the untrained smaller model before its answers were used for training.

That is a sensible decision rule.

But the explanation would be clearer if it directly said that.
B. The explanation of the exclusion criteria

    "Four of the five said this more than twice as often as the physicians did, so most of the times they said it, the physicians didn’t agree."

This is understandable after studying the table, but not immediately.

The author is mixing two different concepts:

    How often the model predicted exclusion.

    How often that prediction agreed with the physician reference.

I would prefer an explicit precision measure, alongside the sensitivity measure.

The table actually contains enough information to calculate it, but the reader must work it out.
C. The explanation of the bootstrap procedure

    "53 patients are drawn at random from the 53, some of them more than once, and the score is worked out on those; this is done 10,000 times, and a 95% interval is the range that the middle 95% of the scores fall in."

This is a reasonable plain-language description of a patient-level bootstrap.

But it would be easier to understand with one sentence explaining why the same patient can contribute multiple judgments.

The reader needs to understand that judgments from the same patient are not independent.
D. The description of the model copies

    "Both copies of the free model were made from its publisher’s own files in the same way, and cut down to about 5 bits a number so that they fit on a laptop’s graphics card."

"Cut down to about 5 bits a number" is not a particularly clear explanation.

The technical concept is quantisation: reducing the precision used to store model weights so the model takes less memory.

That changes the model's numerical behaviour and can affect its answers.

The author should probably use the word quantisation, followed by a plain-language explanation.
E. The most confusing passage: how the requests are assembled

    "Take the patient’s description from note, in any of that patient’s rows of the physicians’ file, and use it exactly as it stands."

Then:

    "If nobody has it, take its record from the extract."

Then:

    "Cut the text wherever two line breaks stand together, and trim the blank space from both ends of each piece."

These instructions are reproducible, but they are not particularly accessible.

A simple worked example would help enormously.

For example, show one patient, one trial, the resulting two requests, and how the rules are numbered.

That would make the whole procedure much easier to understand.
F. The description of the changes after locking

    "The training script turned out to hold the model in a rougher form than the plan allowed. That was corrected before the training."

This is especially vague.

What does "rougher form" mean?

Was it a precision problem? A quantisation issue? A file-format issue? Did the original training plan specify something different?

This is exactly the sort of sentence where plain English becomes too vague to be useful.

I would ask the author to explain it technically.
G. The description of the physician agreement

    "Where a physician had no strong view, GPT-4’s answer may have stood."

This is important, but the phrase "may have stood" leaves me wondering exactly what happened.

Was there a formal procedure for accepting GPT-4's answer? Did the physicians explicitly adopt it? Was there a recorded uncertainty category?

The methodological implications are significant enough to deserve a more precise explanation.

My overall assessment of the writing: The author has clearly tried hard to make a complicated experiment understandable to ordinary people. That is a strength. But some of the plain-language writing sacrifices precision, and several explanations would benefit from worked examples or more exact terminology.
7. What can I fairly conclude about this person's skill, and what can I not?

This is perhaps the most important question if you are considering interviewing the person.

I would separate what the pages demonstrate from what they merely suggest.
What the pages provide good evidence of

Strong evidence Experimental discipline

The person understands that you should decide what you are testing before looking at the results.

They describe locking the experimental rules, recording changes, distinguishing primary comparisons from exploratory ones, and explaining why certain observations were excluded.

That is encouraging.

Strong evidence Reproducibility and software engineering

The attention to saved requests, checksums, versioned files, scoring scripts, and independent reconstruction of requests is impressive.

The project is not merely presenting a spreadsheet of results.

It is attempting to make the underlying experiment inspectable and repeatable.

That suggests meaningful competence in practical software development and research infrastructure.

Strong evidence Statistical awareness

The author understands several important statistical concepts:

    Correlation between observations belonging to the same patient.

    Patient-level bootstrap resampling.

    Multiple comparisons.

    The difference between statistical significance and practical importance.

    The limitations of small samples.

    The instability of model outputs.

There are also signs of statistical maturity in the decision to distinguish primary comparisons from exploratory ones.

There are weaknesses in the explanations, and I would want a statistician to examine the implementation, but the author is not displaying statistical naivety.

Strong evidence Intellectual honesty

This is one of the strongest aspects of the pages.

The author volunteers information that makes the project look less impressive:

    The GPT-4 reference answers may be biased.

    The benchmark may have been seen during training.

    The free model's results are not necessarily representative of other copies.

    The trained model's gain comes partly from fewer unusable answers.

    The reasons given by the models have not been checked.

    The childhood-cancer application has not been validated.

    The more expensive model is not dramatically better than the cheaper one.

Someone trying to sell an exaggerated AI success story would have strong incentives to omit or bury these facts.

Here, they are quite prominent.

That is a meaningful positive signal.
What the pages suggest, but do not establish

Reasonable indication Ability to work with modern AI systems

The person has evidently worked with several model families, local inference, model quantisation, fine-tuning, teacher-generated training data, API calls, and structured outputs.

This is not beginner-level experimentation.

However, I cannot tell whether they understand the underlying mathematics and engineering deeply, or whether they have successfully assembled existing tools and followed their documentation.

Both are useful skills, but they are different levels of expertise.

Reasonable indication Ability to conduct independent research

The project has a coherent experimental question, documented decisions, a benchmark, comparisons, and an attempt at independent scrutiny.

That suggests research ability.

But there is no independent peer review or replication in the material supplied.

I would not yet equate this with established academic research competence.
What the pages do not establish

I cannot conclude that this person:

    Is a qualified statistician or can independently design sophisticated statistical studies.

    Has deep expertise in machine learning architecture or training mathematics.

    Is a qualified clinical researcher or understands the complexities of clinical-trial eligibility in practice.

    Can build a clinically safe patient-facing system.

    Can independently identify subtle clinical errors in AI explanations.

    Has produced a project that is ready for use by families dealing with childhood cancer.

    Has had the work independently verified by another expert.

There is another important consideration.

The author says:

    "Much of this was made with Claude, and three of the five setups are Claude models. Claude Code, Anthropic’s programming tool, wrote the project’s code and drafted this page; the person who runs the project decided what to measure and how, and approved the words."

This is a significant disclosure.

It means that the project is not necessarily evidence of the author's ability to write all the code or prose independently.

But that does not make the work trivial.

Using AI tools effectively to build a reproducible experiment requires judgment, oversight, debugging, and the ability to recognise when an output is wrong.

The real question is whether the person understands and can defend the work that the AI helped produce.

That is something an interview can establish much better than these pages.
My recommendation about the interview

I would interview this person.

Not because the experiment proves that their website is clinically useful. It doesn't.

I would interview them because these pages show an unusually strong combination of transparency, technical ambition, and willingness to disclose weaknesses.

I would be particularly interested in whether the person can explain the work without relying on the written presentation.

Here are the five questions I would prioritise.

1. "Your physicians had GPT-4's answers in front of them. How confident are you that your reference answers represent independent clinical judgment rather than agreement with an AI system?"

2. "If your benchmark contains only 53 patients and none of the children's descriptions mentions cancer, what exactly do you think your results justify claiming about a childhood-cancer website?"

3. "Can you explain how you would distinguish a model that gets the right eligibility answer for the wrong reason from one that genuinely understands the patient's circumstances and the trial criteria?"

4. "What did Claude Code actually do, what did you personally verify, and could you independently explain and modify the scoring code if Claude were unavailable?"

5. "If you had another month and a modest budget, what would you do next to establish whether this system could genuinely help families find appropriate clinical trials?"

The fourth question is especially revealing. I would not penalise somebody for using AI to write code. I would be concerned if they could not explain, audit, or defend the code that their conclusions depend on.
Final judgment

My assessment is that this person deserves a serious interview.

The pages show evidence of real technical work, thoughtful experimental design, and a degree of intellectual honesty that I find encouraging.

There are genuine weaknesses: the small and potentially contaminated benchmark, the compromised reference standard, the lack of clinical validation, some statistical imprecision, and a handful of reporting inconsistencies.

But I do not see sufficient evidence here to dismiss the project as superficial AI theatre.

The most interesting thing about these pages is not that the author has demonstrated that AI can help children with cancer. They have not. It is that the author appears to understand why demonstrating that would be difficult, and has made a substantial effort to distinguish what they have actually shown from what they would like the project eventually to achieve.

That is a good reason to meet the person. It is not yet a reason to trust the clinical application.
