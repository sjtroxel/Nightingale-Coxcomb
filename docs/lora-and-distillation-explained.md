# LoRA and distillation, explained

Written 2026-12-18, at the close of Phase 4 Part 1, after the toy run trained the first adapter. What an adapter is,
what a small model can and cannot learn from a larger model's answers, why a slice of patients is held out of
training, and why the toy run merged an adapter that had learned nothing. Every number below was measured on the Part
1 rental unless it says otherwise; the record is `docs/phases/evidence/phase-4/toy-run.md`, and the plan is
`docs/phases/phase-4-fine-tuned-arm-part-1-IMPLEMENTATION.md`.

## What the fifth arm is

Arm 4 is Qwen3.5-4B as its publisher released it. Arm 5 is the same model after it has been shown a few thousand
answers written by a larger open model, Qwen3.5-27B (the *teacher*), to TREC 2021's patient-and-criterion questions,
and trained to answer the way the teacher did. Training a small model on a larger model's answers is called
**distillation**. The question arm 5 asks is narrow: **how much of the teacher's accuracy does the 4B reach** when it
learns from the teacher's answers, for a few dollars of rented GPU time?

## What an adapter is

The 4B holds about 4.66 billion numbers (its *weights*). Changing all of them, *full fine-tuning*, needs room on the
GPU for the weights, a gradient for each and the optimizer's memory of each: several times the model's own 9 GB.

**LoRA** (low-rank adaptation) leaves every one of those weights as it is, *frozen*, and adds a small set of new
ones beside some of the model's layers. Each adapted layer gets two thin matrices, A and B; the layer's output becomes
its original output plus what A and B add. Only A and B are trained. The *rank* (here 16) is how thin they are.

- **In this model:** the adapter sits on the feed-forward block of all 32 layers and on the attention projections of
  the 8 full-attention layers (the other 24 layers use a different kind of attention, which the guide's seven module
  names do not reach). **21,233,664 trainable weights**, about 0.5% of the model; the adapter file is 85 MB.
- **B starts at zero.** So before training, A × B adds nothing, and the adapted model answers exactly as the
  original does. That fact is what the zero-step check below uses.
- **Merging:** after training, A × B is added into the frozen weights once, and the adapter disappears into an
  ordinary model of the original size. That merged model goes through Phase 2's export, unchanged, to the same
  `Q4_K_M` file type the base arm uses, so the laptop runs arm 5 exactly as it runs arm 4.
- **bf16:** the frozen weights are kept in 16-bit floating point while training, not compressed to fewer bits (QLoRA
  compresses them to 4), because `05` judged a compressed base to be a second difference between arms 4 and 5. *On the rental,
  the training library compressed the frozen base to int8 by default on this card*, and said so in one line of its
  log. The toy run switched it off by hand; `train.py` now does it itself (deviations entry 7). A default that changes
  what was decided, announced in one log line, is the kind of thing the toy run exists to find.

## What the student learns, and only from what

Each training example is one TREC prompt and the teacher's reply to it, exactly as Ollama returned it. **The loss is
computed on the reply only**: the model is graded on how well it predicts the teacher's answer, token by token, never
on predicting the prompt it was given. Before the first step, `train.py` passes the first examples through the
trainer's own batching and refuses to start unless the prompt's tokens come out masked (an older version of the
library would have silently trained on the prompt too). The toy run printed "the collator keeps the labels: the loss
is on the completion only".

What that cannot teach (`04` §2.3):

- **Only the visible answer.** The teacher answers with thinking off, so there is no reasoning to copy; the student
  learns which label the teacher gives each criterion, and how it explains it, not how it got there.
- **The teacher's mistakes along with its right answers.** TREC 2021 has no physician's label for each criterion, so
  no reply can be checked before it is trained on. The student learns the teacher's wrong answers as faithfully as its
  right ones, so **the teacher's own test score is roughly the student's ceiling.** That is why the teacher answers the
  test set first in Part 2: if it does not beat the base arm, a student of it could only be reported as uninterpretable,
  and no training money is spent.
- **Replies the parser cannot read are dropped**, and counted (3 of 50 in the toy run). A reply that parses is kept
  whole, including a criterion it skipped.

## Why ten patients are held out

Training lowers the *training loss* almost by definition: the model gets better at the examples it is shown. Past a
point it starts memorising them instead of learning anything that carries over, and a lower training loss then means
a worse model. The training loss cannot show when that point comes.

So 10 of TREC 2021's 75 patients, drawn by a seed before any teacher call (`held-out-v1.toml`), are never trained on.
The teacher answers some of their calls too (V = 300 in Part 2), and after each pass over the training examples (an
*epoch*), the model is graded on those. That is the **validation loss**. Stage 1 fixed the rule before anything ran:
train at most 3 epochs, and **keep the epoch with the lowest validation loss** (a tie goes to the earlier). The toy
run trained one epoch on 47 examples; its validation loss was 0.3227 on 5 held-out examples, a number that only
proves the measurement works.

Holding out whole *patients*, not random calls, matters: a patient's calls share one note, so a random split would
grade the model on notes it had already been trained on.

## Why an adapter that learned nothing was merged first

Arms 4 and 5 must differ by the adapter alone (`05` §3.1). If the merge or the export changed anything else, a
dropped tensor, a converted type, a renamed architecture, the comparison of arm 5 with arm 4 would measure the
pipeline as well as the fine-tune, and nothing in a score would show it.

Because B starts at zero, an adapter merged before any training step must leave every weight exactly as it was. So
the **zero-step check** merges an untrained adapter, exports the result by Phase 2's path, and compares every tensor
with a base model exported the same way. If anything differs, the pipeline changed something. **On the rental: 393
tensors, every one equal.**

It also found something it was not looking for. The pod's export of the *unchanged* base model was not byte for byte
the laptop's: 35 of 768 numbers in 21 small tensors differed in their last binary digit, because the converter
computes them with `exp`, and the pod's AMD processor and the laptop's Intel one round its last bit differently. A
difference of one part in ten million, in weights the adapter never touches, is still a difference between the arms
that is not the fine-tune. Part 2 will make arm 5's export where the base arm's was made, or take those tensors from
it. A check that compares bytes, not "close enough", is what made it visible.

## What the toy run measured, and what Part 2 inherits

The toy run was never meant to make a good model: one epoch on 47 examples, never scored, deleted after one check
call parsed. It proved each step works, and measured what the size rule needs: 7.37 s per valid teacher answer at 4
parallel requests on a $0.237-an-hour RTX 3090, 766.5 training tokens per second, 18,768 MiB of the card's 24,576 at peak.
From those and the money left, the rule set Part 2's sample: **3,000 training calls and 300 validation calls**,
written into stage 2 of the addendum and hashed before any test patient is sent.

## What the number turned out to be (written 2026-12-20, after the reveal)

Everything above was written before arm 5 had a score. This section was written after, from
`benchmark/results/eval-v1-arm5.json`, and says so.

**Training.** One rented RTX 3090, three epochs over the teacher's 2,798 TREC answers in 1 hour 34 minutes. The
validation loss went 0.289, 0.281, 0.288: down, then back up, the overfitting the fourth check question below asks
about. The rule written before training kept **epoch 2**. The export on the laptop differed from the base arm's in
128 tensors, every one a tensor the adapter touches, and in nothing else.

**The score, on the 959 test judgments.** The base 4B was right on 563 (58.7%). **The fine-tuned 4B was right on 678
(70.7%).** P2, the comparison fixed before any run, is **12.0 points, 98.3% interval 1.4 to 21.3: distinguishable on
this benchmark.** In plain words: training on the teacher's answers made the small model better at this task, by
enough that the benchmark can tell; the best estimate is 12 points, and the true gain could be as small as about 1.5
or as large as about 21.

**The student matched its teacher.** The 27B teacher was also right on 678 (70.7%); the difference is 0.0 points
(95% interval -7.3 to 6.7). Equal totals do not mean the same judgments were right, only the same number.

**Where the 115 extra right answers came from.** The spec (`07` §7.2) asks whether a gain is better judgment or just
fewer broken replies, so both are counted:

| | base 4B | fine-tuned 4B |
|---|---|---|
| a wrong label | 313 | 249 |
| unreadable, missing or invalid | 79 | 32 |
| cut off at the length limit | 4 | 0 |

About 64 of the 115 are fewer wrong labels; about 51 are answers the base model never gave in the required form. On
only the answers each model gave in readable form, the base 4B was right 64.3% of the time and the fine-tuned 4B
73.1%. Both kinds of improvement are real; neither is the whole story.

**One behaviour changed sharply.** The fine-tuned model almost stopped answering "not enough information": of the 274
judgments where the physicians chose it, the base model agreed on 62% and the student on 26%. It learned the
teacher's habit of picking a definite answer, which follows the prompt's own instruction to treat a fact the note
does not mention as not true. Whether that is right depends on the reader: for a family reading a trial's rules
(Phase 5), a story's silence is never reassurance, and this is the measurement that says why that rule matters.

**Where it sits.** Below the three Claude models from Phase 3 (Haiku 74.0%, Sonnet 77.4%, Opus 79.1%), and those
comparisons are descriptive: no claim of difference was fixed in advance for them. It runs free on a laptop GPU,
fully in its 6 GB, at the same speed as the base model.

## A short check

1. The adapter's B matrices start at zero. What does that let the zero-step check expect, and what would it mean if
   the zero-step export differed from the base export in a tensor the adapter never touches?
2. The teacher gets a criterion wrong in 20% of its TREC replies. Can training on 3,000 of them teach the student to
   do better than the teacher? What in Part 2's order of runs guards the spend against a teacher that is no better
   than the base model?
3. Why are the held-out calls whole patients' calls, and not a random tenth of all calls?
4. The training loss falls every epoch; the validation loss falls after epoch 1 and rises after epoch 2. Which epoch
   is kept, and why is that rule written down before training?
5. *(After the reveal.)* About 51 of arm 5's 115 extra right answers are replies the base model never gave in a
   readable form. Is a model that answers in the required format more often "better at the task"? What number above
   answers that without the format question in the way?
