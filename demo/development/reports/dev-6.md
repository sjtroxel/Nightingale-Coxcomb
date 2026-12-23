# Run dev-6 (development, claude-haiku-5-5)

The silence key is one reading by Claude of whether each story says anything about each line. **It is not an accuracy figure** and is never published as one.

Trials: NCT02013336, NCT07087002. Judgment prompt v5.

## Silent lines with a label other than "not enough information" (before the evidence rule)

None.

## Counts by label

- Doesn't seem to stand in the way: 5
- May stand in the way: 1
- The story doesn't say. Ask the care team.: 43
- Doesn't seem to apply to this story: 9
- the model said included: 5
- the model said not applicable: 9
- the model said not enough information: 43
- the model said not included: 1

## Whole calls that failed

None.

## Failed lines

None.

## Changed by the evidence rule

None.

## Warnings

- NCT07087002 position 4: every judged line under position 2 is 'not applicable'
- NCT07087002 position 5: every judged line under position 2 is 'not applicable'
- NCT07087002 position 6: every judged line under position 2 is 'not applicable'
- NCT07087002 position 7: every judged line under position 2 is 'not applicable'
- NCT07087002 position 8: every judged line under position 2 is 'not applicable'

## Judgment requests with no final outcome

None.

## Items for positions never asked about

None.

## Explanations (prompt v4)

- NCT02013336 position 2: Doesn't seem to stand in the way (grade 11.4)
  - warnings: Flesch-Kincaid grade 11.4, above 8
  - means: The trial is for children whose cancer is one of four types: Ewing sarcoma, rhabdomyosarcoma, neuroblastoma, or osteosarcoma. The type must be confirmed by looking at a tissue or cell sample under a microscope.
  - story: Lily's tumor was biopsied, and the cancer was found to be neuroblastoma, one of the four listed types.
- NCT02013336 position 3: Doesn't seem to stand in the way (grade 6.3)
  - means: A child whose cancer has grown or spread after earlier treatment. Locally advanced means spread nearby; metastatic means spread to other parts of the body.
  - story: Lily's cancer spread to her bones at diagnosis. About two months ago, scans showed it had come back in her bones after her first treatment.
- NCT02013336 position 4: The story doesn't say. Ask the care team. (grade 6.8)
  - means: The cancer must be measurable on scans, by RECIST v1.1 rules, a standard way to measure tumors.
  - story: The story says the cancer came back in Lily's bones, but not whether it can be measured on scans.
  - ask: Can Lily's bone disease be measured on scans under RECIST v1.1?
- NCT02013336 position 5: Doesn't seem to stand in the way (grade 4.9)
  - means: The trial asks that children be between 12 months and under 21 years old.
  - story: Lily is six, almost seven, so she is within this age range.
- NCT02013336 position 6: The story doesn't say. Ask the care team. (grade 6.3)
  - means: The trial asks that children's bone marrow, liver and kidneys are working well enough. This is a check that the body can handle the treatment.
  - story: The story doesn't say how well Lily's bone marrow, liver or kidneys are working.
  - ask: What do Lily's latest bone marrow, liver and kidney tests show?
- NCT02013336 position 7: The story doesn't say. Ask the care team. (grade 8.2)
  - warnings: Flesch-Kincaid grade 8.2, above 8
  - means: Lily must have recovered from the effects of earlier surgery or cancer treatment.
  - story: Lily had surgery, chemo, a stem cell transplant and radiation. The story doesn't say if she has recovered, though she has bone pain and tiredness and still goes to first grade most days.
  - ask: Has Lily recovered from her earlier surgery and cancer treatments?
- NCT02013336 position 8: The story doesn't say. Ask the care team. (grade 5.6)
  - means: A parent or legal guardian gives informed consent for a child under 18. Children aged 11 to 18 also give written assent.
  - story: Lily is six, so the parent's consent rule applies to her. The story doesn't say whether consent has been given.
  - ask: What consent would Lily's parent need to give for her to be in this trial?
- NCT02013336 position 10: The story doesn't say. Ask the care team. (grade 11.4)
  - warnings: Flesch-Kincaid grade 11.4, above 8
  - means: The trial can't include children with stomach or bowel disorders that matter medically (clinically significant).
  - story: The story doesn't say whether Lily has any stomach or bowel problems.
  - ask: Does Lily have any stomach or bowel problems that her team considers serious?
- NCT02013336 position 11: The story doesn't say. Ask the care team. (grade 9.3)
  - warnings: Flesch-Kincaid grade 9.3, above 8
  - means: The trial can't include children with serious heart failure (NYHA Class III or IV), dangerous heart rhythm problems, or blood pressure that is not controlled.
  - story: The story doesn't say anything about Lily's heart or blood pressure.
  - ask: Does Lily have any heart failure, irregular heart rhythm, or uncontrolled blood pressure?
- NCT02013336 position 12: The story doesn't say. Ask the care team. (grade 7.0)
  - means: The trial can't include children who have an active infection, or a fever with no known cause, when they would start the trial.
  - story: The story doesn't mention an infection or a fever for Lily. It does mention bone pain and tiredness.
  - ask: Does Lily have any infection or unexplained fever right now?
- NCT02013336 position 13: The story doesn't say. Ask the care team. (grade 11.5)
  - warnings: Flesch-Kincaid grade 11.5, above 8
  - means: The trial can't include a child with a known allergy (hypersensitivity) to MM-398 or other liposomal drugs, which are drugs packed in tiny fat bubbles.
  - story: The story doesn't mention any allergy or reaction to MM-398 or to any liposomal drug.
  - ask: Has Lily ever had a known allergic reaction to MM-398 or a liposomal drug?
- NCT02013336 position 14: The story doesn't say. Ask the care team. (grade 8.5)
  - warnings: Flesch-Kincaid grade 8.5, above 8
  - means: The trial can't include children who have recently had a treatment still being tested, called investigational therapy. This rule is about timing.
  - story: The story lists Lily's past treatments but doesn't say whether any were still being tested. It also doesn't say when her last treatment ended.
  - ask: Was any of Lily's recent treatment investigational, and when did it end?
- NCT02013336 position 15: Doesn't seem to apply to this story (grade 6.3)
  - means: The trial can't include anyone who is pregnant or breast feeding. Girls and women who could become pregnant must have a negative pregnancy test when they start the trial.
  - story: The rule is for females who could become pregnant. Lily is six, almost seven, so it doesn't seem to apply to her.
- NCT07087002 position 2: Doesn't seem to stand in the way (grade 11.4)
  - warnings: Flesch-Kincaid grade 11.4, above 8
  - means: The tumor must be confirmed by examining tissue under a microscope, and be medulloblastoma or a similar brain tumor of the embryonal kind.
  - story: An MRI found a brain tumor in Sam, and the team named it medulloblastoma, the type this rule names.
- NCT07087002 position 4: Doesn't seem to apply to this story (grade 9.0)
  - warnings: Flesch-Kincaid grade 9.0, above 8
  - means: This is one of several tumor types the trial accepts, and only one has to fit. It covers embryonal tumor with multilayered rosettes (ETMR), a tumor of the brain or spine.
  - story: Sam's brain tumor was named medulloblastoma, not ETMR, so this option doesn't apply to him. Medulloblastoma is already covered by the main diagnosis line above this rule.
- NCT07087002 position 5: Doesn't seem to apply to this story (grade 7.4)
  - means: A child whose tumor is a pineoblastoma, a tumor that starts in the pineal gland deep in the brain. This is one of several options, and only one has to fit.
  - story: The story says Sam's brain tumor is called medulloblastoma. It does not describe a pineoblastoma, so this rule doesn't seem to apply to Sam.
- NCT07087002 position 6: Doesn't seem to apply to this story (grade 6.1)
  - means: A child with an atypical teratoid/rhabdoid tumor (ATRT) of the brain or spine can be in the trial. This is one of several options, and only one has to fit.
  - story: Sam's brain tumor was named medulloblastoma, not ATRT. The story doesn't mention ATRT.
- NCT07087002 position 7: Doesn't seem to apply to this story (grade 8.4)
  - warnings: Flesch-Kincaid grade 8.4, above 8
  - means: This is one of several options, and only one has to fit. It names a brain tumor type the trial calls CNS neuroblastoma, FOXR2-activated.
  - story: Sam's brain tumor was called medulloblastoma, a different type from this one, so this option doesn't fit.
- NCT07087002 position 8: Doesn't seem to apply to this story (grade 6.3)
  - means: A tumor of the embryonal kind, in the brain or spine, that has no more specific name (NOS means not otherwise specified). This is one of several options, and only one has to fit.
  - story: The story says the team called Sam's brain tumor medulloblastoma, a named type. So this option doesn't seem to fit Sam.
- NCT07087002 position 9: May stand in the way (grade 6.6)
  - means: The trial is for children whose cancer came back or grew after first treatment, or did not respond to standard treatment.
  - story: Sam's tumor was removed four weeks ago, and his radiation and chemo are only about to start. The story doesn't say the cancer has come back or grown.
  - ask: Is this trial only for cancer that has come back?
- NCT07087002 position 10: The story doesn't say. Ask the care team. (grade 4.8)
  - means: A lab test of a tumor sample must show a GPC2 score of 100 or higher. The score is an H-score, a number on the trial's own scale, from a test called IHC staining. The test can be from any time since diagnosis.
  - story: The story doesn't mention a GPC2 test or any score for Sam's tumor.
  - ask: What GPC2 score did Sam's tumor sample get, if it was tested?
- NCT07087002 position 11: The story doesn't say. Ask the care team. (grade 3.9)
  - means: The trial asks for cancer seen on scans, or in spinal fluid, from tests done within 28 days before starting the trial.
  - story: Sam's brain scan found a tumor. After surgery, his spine scan and spinal tap showed no spread. The story doesn't give their dates.
  - ask: When were Sam's brain and spine scans and spinal tap done?
- NCT07087002 position 12: The story doesn't say. Ask the care team. (grade 5.7)
  - means: A child who already has a VP shunt (a thin tube that drains extra fluid from the brain to the belly) must have a programmable one. A shunt is not required for this trial.
  - story: The story doesn't mention a shunt for Sam, so it doesn't say whether he has one.
  - ask: Does Sam have a VP shunt, and if so, is it programmable?
- NCT07087002 position 13: The story doesn't say. Ask the care team. (grade 7.1)
  - means: Side effects from earlier treatment must be stable or recovered to Grade 1 or milder, with minor ones exempt. The child must be on track to finish a waiting period before apheresis.
  - story: Sam's speech and walking problems began after surgery and have improved a little. The story doesn't say how severe they are.
  - ask: How severe are Sam's speech and balance problems by the trial's Grade?
- NCT07087002 position 14: The story doesn't say. Ask the care team. (grade 6.4)
  - means: Children must wait at least 6 weeks after craniospinal (brain and spine) radiation. After small focused radiation (SRS), they must wait at least 14 days.
  - story: Sam's brain and spine radiation is supposed to start in the next few days. The story doesn't say when the trial would start.
  - ask: Would Sam need to wait 6 weeks after his brain and spine radiation before starting this trial?
- NCT07087002 position 15: The story doesn't say. Ask the care team. (grade 6.3)
  - means: Enough time must pass after a whole-body drug treatment before the child starts the trial: 21 days or 5 half-lives, whichever is shorter.
  - story: Sam's chemo is planned to start in the next few days, with radiation. The story doesn't say when any earlier drug treatment ended.
  - ask: When did Sam's last drug treatment end, if he has had one?
- NCT07087002 position 16: The story doesn't say. Ask the care team. (grade 10.9)
  - warnings: Flesch-Kincaid grade 10.9, above 8
  - means: Drugs given before the trial need a set wait: 28 days after bevacizumab, 30 days after any investigational (test) drug, and 12 weeks after immune checkpoint therapy.
  - story: The story mentions surgery four weeks ago, and radiation and chemo still to come. It doesn't say whether Sam has had any of these drugs.
  - ask: Has Sam had bevacizumab, any investigational drug, or immune checkpoint therapy, and when?
- NCT07087002 position 17: Doesn't seem to stand in the way (grade 5.9)
  - means: A child can start the trial at an age from 12 months to 30 years. The first 3 children given GPC2-CAR T cells (a cell treatment given by drip, or infusion) must be at least 3 years old at that time.
  - story: Sam is nine, which fits the age range and is over the 3-year minimum.
- NCT07087002 position 18: The story doesn't say. Ask the care team. (grade 2.6)
  - means: Children under 16 need a Lansky score of 60% or more, or an ECOG score of 2 or lower. These scores rate how active a child is.
  - story: Sam is nine, so this applies to him. The story says he is home and tired, but gives no score.
  - ask: What Lansky or ECOG score did Sam get?
- NCT07087002 position 20: The story doesn't say. Ask the care team. (grade 6.9)
  - means: Blood must have a hemoglobin level of at least 8 g/dL. Hemoglobin is the protein in blood that carries oxygen.
  - story: The story doesn't mention Sam's hemoglobin level, so it can't tell us whether he meets this rule.
  - ask: What was Sam's most recent hemoglobin level?
- NCT07087002 position 21: The story doesn't say. Ask the care team. (grade 4.4)
  - means: The trial asks for a neutrophil count (white blood cells that protect against germs) of at least 1,000/μL, checked in a blood test.
  - story: The story doesn't say what Sam's blood counts showed.
  - ask: What is Sam's most recent neutrophil count?
- NCT07087002 position 22: The story doesn't say. Ask the care team. (grade 5.3)
  - means: The trial asks for a platelet count (cells that help stop bleeding) of at least 75,000/μL. A platelet transfusion can't be given in the 96 hours before the trial starts.
  - story: The story doesn't mention Sam's platelet count or any blood transfusion.
  - ask: What was Sam's most recent platelet count?
- NCT07087002 position 23: The story doesn't say. Ask the care team. (grade 6.8)
  - means: The trial asks that a child's lymphocytes, a type of white blood cell, be at least 150 per microliter in a blood test.
  - story: The story doesn't mention a blood count of any kind, so we don't know Sam's lymphocyte level.
  - ask: What was Sam's most recent lymphocyte count, and when was it measured?
- NCT07087002 position 24: The story doesn't say. Ask the care team. (grade 5.3)
  - means: Blood clotting tests (PT/INR and PTT) must be no more than 1.5 times the normal upper limit for age. The rule also covers kidney, liver, heart and lung health.
  - story: The story doesn't mention any blood clotting tests, or kidney, liver, heart or lung tests, for Sam.
  - ask: What were Sam's blood clotting test results (PT/INR and PTT)?
- NCT07087002 position 25: The story doesn't say. Ask the care team. (grade 7.0)
  - means: Kidney function must pass one of two checks. A creatinine blood test must be under a limit set for age and sex, or a kidney filtering measure must be at least 70 mL/min/1.73 m2.
  - story: The story doesn't mention any kidney tests or their results for Sam.
  - ask: What was Sam's most recent creatinine or kidney filtering (GFR) result?
- NCT07087002 position 26: The story doesn't say. Ask the care team. (grade 5.2)
  - means: A blood test for liver enzymes (ALT or AST) must be no more than 3x the normal upper limit (ULN). Some children may be in the trial if this is higher.
  - story: The story doesn't mention any liver blood tests for Sam, so we can't tell where his levels stand.
  - ask: What were Sam's ALT and AST liver blood test results?
- NCT07087002 position 27: The story doesn't say. Ask the care team. (grade 7.8)
  - means: A blood level of bilirubin, a waste product the liver clears, must be 1.5 mg/dL or lower. Children with Gilbert's syndrome, a harmless liver condition, are exempt.
  - story: The story doesn't mention a bilirubin blood test, or whether Sam has Gilbert's syndrome.
  - ask: What was Sam's most recent bilirubin level from a blood test?
- NCT07087002 position 28: The story doesn't say. Ask the care team. (grade 5.0)
  - means: The child's heart must pump at least 45% of its blood with each squeeze (ejection fraction).
  - story: The story doesn't mention a heart test, so there is no pumping number for Sam.
  - ask: What was Sam's most recent ejection fraction from a heart test?
- NCT07087002 position 29: The story doesn't say. Ask the care team. (grade 6.5)
  - means: The trial asks that a heart ultrasound (ECHO) shows no fluid around the heart that is large enough to matter. Small amounts don't count.
  - story: The story doesn't mention a heart ultrasound (ECHO) or any fluid around Sam's heart.
  - ask: Did Sam's most recent ECHO show any fluid around the heart?
- NCT07087002 position 30: The story doesn't say. Ask the care team. (grade 7.6)
  - means: The trial asks that a heart tracing (ECG), which records the heart's rhythm, show no findings that matter medically.
  - story: The story doesn't mention a heart tracing (ECG) for Sam, so it doesn't say whether one was done or what it showed.
  - ask: Has Sam had an ECG, and did it show anything that matters medically?
- NCT07087002 position 31: The story doesn't say. Ask the care team. (grade 4.7)
  - means: The trial asks that there be no fluid built up around the lungs, in the space between the lung and chest wall, in an amount that matters for health. This is a term the trial uses.
  - story: The story doesn't say whether Sam has fluid around his lungs. Nothing in it mentions his chest or breathing tests.
  - ask: Has Sam been checked for fluid around his lungs, and what did it show?
- NCT07087002 position 32: The story doesn't say. Ask the care team. (grade 6.1)
  - means: Sam's blood oxygen reading must be at least 92% while breathing ordinary room air. Or his lung test must reach at least 50% of the expected value.
  - story: The story doesn't mention Sam's oxygen reading or any lung test.
  - ask: What were Sam's oxygen reading and lung test results?
- NCT07087002 position 33: Doesn't seem to apply to this story (grade 6.0)
  - means: Females who could become pregnant (childbearing potential) must have a negative pregnancy test before the trial. This rule is about girls and women.
  - story: The story calls Sam "he," and Sam is nine. This rule is for females who could become pregnant, so it doesn't seem to apply to Sam.
- NCT07087002 position 34: Doesn't seem to apply to this story (grade 10.6)
  - warnings: Flesch-Kincaid grade 10.6, above 8
  - means: People who could have children must use birth control from the start of the trial until four months after the preparative regimen (the treatment that readies the body), or as long as CAR T cells show in the blood.
  - story: Sam is nine, so this rule for people who could have children does not seem to fit him.
- NCT07087002 position 35: The story doesn't say. Ask the care team. (grade 7.0)
  - means: A parent or guardian, the legal authorized representative (LAR), must agree for anyone under 18. Children over 7 are also asked, when it fits.
  - story: Sam is nine, so he is under 18. The story doesn't say whether a parent or guardian has agreed to the trial for him.
  - ask: Has Sam's parent or guardian been asked to give consent for this trial?
- NCT07087002 position 37: The story doesn't say. Ask the care team. (grade 5.3)
  - means: The trial can't include children whose cancer has spread (metastatic) outside the brain and spinal cord.
  - story: Sam's spine scan and spinal tap showed no sign of spread. The story doesn't say whether the cancer has spread anywhere else.
  - ask: Did any of Sam's tests check for spread outside the brain and spine?
- NCT07087002 position 38: The story doesn't say. Ask the care team. (grade 7.4)
  - means: The trial doctor must judge that the child is willing and able to have a CSF reservoir placed, a small device for giving drugs into the spinal fluid. This does not apply if the child already has a suitable device.
  - story: The story doesn't mention a reservoir or any other device. It also doesn't say whether Sam could or would have one placed.
  - ask: Does Sam already have a CSF reservoir (Ommaya or Rickham) in place?
- NCT07087002 position 39: The story doesn't say. Ask the care team. (grade 7.5)
  - means: The trial can't include children whose brain pressure is dangerously high now, or whose seizures are uncontrolled.
  - story: Sam's headaches and vomiting came before surgery. The story doesn't say whether his brain pressure is high now, or mention seizures.
  - ask: Does Sam now have signs of high brain pressure or uncontrolled seizures?
- NCT07087002 position 40: The story doesn't say. Ask the care team. (grade 8.1)
  - warnings: Flesch-Kincaid grade 8.1, above 8
  - means: The trial can't include a child who has already had a CAR-based therapy, a treatment that uses changed immune cells.
  - story: The story names surgery and planned radiation and chemo. It says nothing about any CAR-based therapy.
  - ask: Has Sam ever received a CAR-based therapy?
- NCT07087002 position 41: The story doesn't say. Ask the care team. (grade 9.8)
  - warnings: Flesch-Kincaid grade 9.8, above 8
  - means: The trial can't include a child who is now getting anticoagulation therapy (blood thinners), medicines that slow blood clotting.
  - story: The story doesn't mention any blood thinner or other medicine that slows clotting, so it doesn't say whether Sam takes one.
  - ask: Is Sam taking any blood thinner medicine right now?
- NCT07087002 position 42: The story doesn't say. Ask the care team. (grade 8.0)
  - warnings: Flesch-Kincaid grade 8.0, above 8
  - means: The trial can't include children with HIV or hepatitis B or C. Past hepatitis B or C is allowed if a blood test (PCR) finds no detectable virus.
  - story: The story doesn't mention HIV, hepatitis, or any infection history for Sam.
  - ask: Has Sam ever had HIV or hepatitis B or C, or been tested for them?
- NCT07087002 position 43: Doesn't seem to apply to this story (grade 6.1)
  - means: This rule is about a woman who has recently given birth or is breastfeeding. It can't include a child who is not a female who has just had a baby.
  - story: Sam is a nine-year-old boy, so this rule is for a different group of people than Sam.
- NCT07087002 position 44: The story doesn't say. Ask the care team. (grade 12.0)
  - warnings: Flesch-Kincaid grade 12.0, above 8
  - means: A child who is allergic to, or very sensitive to, any medicine or material used in this study can't be in the trial.
  - story: The story doesn't mention any allergy or sensitivity to medicines or other materials used in the study.
  - ask: Does Sam have any allergies or sensitivities that would matter for this trial's treatments?
- NCT07087002 position 45: The story doesn't say. Ask the care team. (grade 8.8)
  - warnings: Flesch-Kincaid grade 8.8, above 8
  - means: The trial can't include a child with an earlier, different cancer, unless it was fully treated over 5 years before starting or needs no follow-up.
  - story: The story mentions only Sam's brain tumor, medulloblastoma. It doesn't say whether he had another cancer earlier.
  - ask: Has Sam had any other cancer before this one?
- NCT07087002 position 46: The story doesn't say. Ask the care team. (grade 11.9)
  - warnings: Flesch-Kincaid grade 11.9, above 8
  - means: The trial can't include children with an immune system problem from birth, or an autoimmune disease that harmed an organ or needed immune-calming medicine in the last 2 years.
  - story: The story doesn't mention any immune problem, autoimmune disease, or immune-calming medicine.
  - ask: Has Sam had any immune system condition or immune-calming medicine in the last 2 years?
- NCT07087002 position 47: The story doesn't say. Ask the care team. (grade 8.4)
  - warnings: Flesch-Kincaid grade 8.4, above 8
  - means: The trial can't include a child who had a heart attack, heart stent, angioplasty, unstable angina, or other serious heart disease in the past 12 months.
  - story: The story doesn't mention any heart problems or heart treatment.
  - ask: Has Sam had any heart problems or heart procedures in the past 12 months?
- NCT07087002 position 48: The story doesn't say. Ask the care team. (grade 10.3)
  - warnings: Flesch-Kincaid grade 10.3, above 8
  - means: The trial can't include a child with a serious illness that the trial doctor judges too risky, such as uncontrolled diabetes, kidney failure or weak immunity.
  - story: The story doesn't mention any other illness for Sam.
  - ask: Does Sam have any other serious illness, such as kidney, liver or lung problems?
- NCT07087002 position 49: The story doesn't say. Ask the care team. (grade 6.2)
  - means: The trial team can leave a child out if they judge the child or parents can't follow the trial's steps and visits.
  - story: The story doesn't say whether Sam's family could keep up with trial visits. He is home and tired, and radiation starts in a few days.
  - ask: How often are the trial's follow-up visits, and what do they involve?
