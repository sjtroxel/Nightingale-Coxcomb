# Alignment review, Phase 2

This is the label-blind alignment review (Phase 2 IMPLEMENTATION doc §7). It was decided before any label was seen: no label, no note and no answer of NIH's or GPT-4's is in this file.

The model answers by number, one answer for each numbered criterion of a trial's inclusion or exclusion text, counted from 0 as the prompt shows them. Each judgment in NIH's label file names its criterion by its words. Code matched each judgment to a numbered criterion by rules written before this review (§7.1). This sheet is where you check the matches the rules could not make plainly, and a sample of the ones they could.

Counts, by the rule that first placed each judgment:

- A 927, B 63, C 8, D 3: placed on a numbered criterion, 1001 in all
- F 12: not placed, proposed for exclusion with a reason
- v1 2: already excluded by exclusions-v1, no answer needed
- E: 12 numbered criteria would carry 32 judgments between them (A 5, B 27, C 0, D 0); every one is proposed for exclusion
- kept, if you agree with every proposal: 969

Rows for your read: 91 (E 32, F 12, B 36, C 8, D 3, as they stand after E). The sample of A: 100 drawn from a pool of 922; 4 of them carry the flag `full text differs` and 1 the flag `also contains numbered criteria`. The rest of A, flagged by code (§7.3): 30 rows, 30 with the flag `full text differs`, 0 with a first-60-characters match to a criterion of the other kind, and 10 with the flag `also contains numbered criteria`. Answer lines in all: 221.

Inputs, by SHA-256:

- label file `14c547184fac9b013cd17441fd028845b40150c76b022e58334f5494077e5234`
- SIGIR trials file `8516049da9f4663b1288086532cc885da232532bd2e081a2b70f54fb035ddb81`
- trial extract `4a7e6e8722a594d9031e0e198836ba47d73ed304edddf16f9fdb0061c44f604f`
- exclusions-v1 `9a5481de6867c10431963ac7b16928ce49b426bac28e1758b9c762d88fd9f609`

## How to answer

Every row for your read, every sampled row and every row of the rest of A has one line `answer 1234:` (with its own annotation ID) on a line of its own, with nothing after the colon. Write your answer after the colon, in one of three forms:

- `answer 1234: agree` : the proposal stands (for a sampled row: the match is right)
- `answer 1234: match 7: your reason` : it belongs on numbered criterion 7
- `answer 1234: exclude: your reason` : it matches no numbered criterion, or is not to be scored

A reason is one line, in your own words. Nothing else in this file is yours to edit: `make align-status` reads the file back and refuses it if any other line has changed. Every text below is escaped so that it renders as exactly its own characters, so read the sheet rendered (VS Code's preview, or GitHub). §7.3 checks all of A if any sampled row is wrong; this sheet already carries that check, in the section after the sample, so that one read covers both. A `match` that puts a judgment on a numbered criterion another judgment is already matched to is refused by `make align-status`, so exclude both, or match one elsewhere.

## E: criteria that would carry two or more judgments (12 criteria, 32 judgments)

One answer cannot be scored as two judgments that may carry different labels, and whether they do could only be seen by reading the labels, which this review does not do. So every judgment on such a criterion is proposed for exclusion.

### `sigir-201413__NCT00163709__exc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Patients presenting with a traumatic cause of dyspnea\, patients with severe renal disease \(serum creatinine level of more than 250 micro mmol\/L\, patients with cardiogenic shock\, and patients who have an early transfer to another hospital \(within 24 hrs\) will be excluded\.

The judgments on it:

#### Annotation 217

- patient `sigir-201413`, trial `NCT00163709`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 217, 218, 219, 220

The criterion text:

> Patients presenting with a traumatic cause of dyspnea

answer 217: agree

#### Annotation 218

- patient `sigir-201413`, trial `NCT00163709`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 217, 218, 219, 220

The criterion text:

> patients with severe renal disease \(serum creatinine level of more than 250 micro mmol\/L

answer 218: agree

#### Annotation 219

- patient `sigir-201413`, trial `NCT00163709`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 217, 218, 219, 220

The criterion text:

> patients with cardiogenic shock

answer 219: agree

#### Annotation 220

- patient `sigir-201413`, trial `NCT00163709`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 217, 218, 219, 220

The criterion text:

> patients who have an early transfer to another hospital \(within 24 hrs\)

answer 220: agree

### `sigir-201416__NCT02374814__inc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Male and non\-pregnant females aged ≥ 18 to ≤ 60 years on the day of inclusion Able to comprehend and give informed consent Able to attend all scheduled visits and to comply with all trial procedures Subject in good health\, based on medical history and physical examination

The judgments on it:

#### Annotation 295

- patient `sigir-201416`, trial `NCT02374814`, inclusion
- rule E (first placed by rule A); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 295, 296, 297, 298

The criterion text:

> Male and non\-pregnant females aged ≥ 18 to ≤ 60 years on the day of inclusion

answer 295: agree

#### Annotation 296

- patient `sigir-201416`, trial `NCT02374814`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 295, 296, 297, 298

The criterion text:

> Able to comprehend and give informed consent

answer 296: agree

#### Annotation 297

- patient `sigir-201416`, trial `NCT02374814`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 295, 296, 297, 298

The criterion text:

> Able to attend all scheduled visits and to comply with all trial procedures

answer 297: agree

#### Annotation 298

- patient `sigir-201416`, trial `NCT02374814`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 4 judgments: 295, 296, 297, 298

The criterion text:

> Subject in good health\, based on medical history and physical examination

answer 298: agree

### `sigir-201422__NCT00723788__exc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Failure to pass MRI metal screening\. Claustrophobia or need for sedation due to inability to hold still\.

The judgments on it:

#### Annotation 418

- patient `sigir-201422`, trial `NCT00723788`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 418, 419

The criterion text:

> Failure to pass MRI metal screening

answer 418: agree

#### Annotation 419

- patient `sigir-201422`, trial `NCT00723788`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 418, 419

The criterion text:

> Claustrophobia or need for sedation due to inability to hold still

answer 419: agree

### `sigir-201422__NCT00723788__inc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Age 8\-18 years\, referred from emergency department for suspected appendicitis and receiving either CT scan or ultrasound of the abdomen for diagnosis

The judgments on it:

#### Annotation 415

- patient `sigir-201422`, trial `NCT00723788`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 3 judgments: 415, 416, 417

The criterion text:

> Age 8\-18 years

answer 415: agree

#### Annotation 416

- patient `sigir-201422`, trial `NCT00723788`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 3 judgments: 415, 416, 417

The criterion text:

> referred from emergency department for suspected appendicitis

answer 416: agree

#### Annotation 417

- patient `sigir-201422`, trial `NCT00723788`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 3 judgments: 415, 416, 417

The criterion text:

> receiving either CT scan or ultrasound of the abdomen for diagnosis

answer 417: agree

### `sigir-201424__NCT02229695__inc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Adults male or female over 18 year old undergoing emergency laparotomy\. Patients that have their abdominal wall closed at the end of surgery by a temporary closure technique\.

The judgments on it:

#### Annotation 454

- patient `sigir-201424`, trial `NCT02229695`, inclusion
- rule E (first placed by rule A); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 454, 455

The criterion text:

> Adults male or female over 18 year old undergoing emergency laparotomy\.

answer 454: agree

#### Annotation 455

- patient `sigir-201424`, trial `NCT02229695`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 454, 455

The criterion text:

> Patients that have their abdominal wall closed at the end of surgery by a temporary closure technique\.

answer 455: agree

### `sigir-20147__NCT00845988__inc`, numbered criterion 2

Numbered criterion 2, as the model sees it:

> Decisional capacity is adequate to provide informed consent or has an authorized appropriate surrogate decision maker\. in a syndromal remission state at least for 2 months \: CGI \- BP ≤ 3

The judgments on it:

#### Annotation 127

- patient `sigir-20147`, trial `NCT00845988`, inclusion
- rule E (first placed by rule A); proposal: exclude
- reason: numbered criterion 2 would carry 2 judgments: 127, 128

The criterion text:

> Decisional capacity is adequate to provide informed consent or has an authorized appropriate surrogate decision maker\.

answer 127: agree

#### Annotation 128

- patient `sigir-20147`, trial `NCT00845988`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 2 would carry 2 judgments: 127, 128

The criterion text:

> in a syndromal remission state at least for 2 months \: CGI \- BP ≤ 3

answer 128: agree

### `sigir-201511__NCT01862510__exc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> Surgical resection of thyroid tissue\, neck irradiation\, radioactive iodine therapy\, prior medical treatment with lithium\, methimazole\, propylthiouracil\, ethionamide\, amiodarone\, or sunitinib\, prior serologic testing for celiac disease\.

The judgments on it:

#### Annotation 722

- patient `sigir-201511`, trial `NCT01862510`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 5 judgments: 722, 723, 724, 725, 726

The criterion text:

> Surgical resection of thyroid tissue

answer 722: agree

#### Annotation 723

- patient `sigir-201511`, trial `NCT01862510`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 5 judgments: 722, 723, 724, 725, 726

The criterion text:

> neck irradiation

answer 723: agree

#### Annotation 724

- patient `sigir-201511`, trial `NCT01862510`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 5 judgments: 722, 723, 724, 725, 726

The criterion text:

> radioactive iodine therapy

answer 724: agree

#### Annotation 725

- patient `sigir-201511`, trial `NCT01862510`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 5 judgments: 722, 723, 724, 725, 726

The criterion text:

> prior medical treatment with lithium\, methimazole\, propylthiouracil\, ethionamide\, amiodarone\, or sunitinib

answer 725: agree

#### Annotation 726

- patient `sigir-201511`, trial `NCT01862510`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 5 judgments: 722, 723, 724, 725, 726

The criterion text:

> prior serologic testing for celiac disease

answer 726: agree

### `sigir-201513__NCT00315042__exc`, numbered criterion 11

Numbered criterion 11, as the model sees it:

> Is currently being treated with systemic antibacterials or has been treated with systemic antibacterials within 14 days prior to enrollment\;\- Has been treated with any investigational medication within the last 30 days\;

The judgments on it:

#### Annotation 777

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule E (first placed by rule A); proposal: exclude
- reason: numbered criterion 11 would carry 2 judgments: 777, 778

The criterion text:

> Is currently being treated with systemic antibacterials or has been treated with systemic antibacterials within 14 days prior to enrollment

answer 777: agree

#### Annotation 778

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 11 would carry 2 judgments: 777, 778

The criterion text:

> Has been treated with any investigational medication within the last 30 days

answer 778: agree

### `sigir-201517__NCT01231945__exc`, numbered criterion 0

Numbered criterion 0, as the model sees it:

> 1\) are not married AND report never having had sexual intercourse 2\) have had a total hysterectomy

The judgments on it:

#### Annotation 860

- patient `sigir-201517`, trial `NCT01231945`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 860, 861

The criterion text:

> are not married AND report never having had sexual intercourse

answer 860: agree

#### Annotation 861

- patient `sigir-201517`, trial `NCT01231945`, exclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 0 would carry 2 judgments: 860, 861

The criterion text:

> have had a total hysterectomy

answer 861: agree

### `sigir-201517__NCT01231945__inc`, numbered criterion 3

Numbered criterion 3, as the model sees it:

> are physically able to undergo routine cervical cancer screening 5\) are able to provide informed consent

The judgments on it:

#### Annotation 858

- patient `sigir-201517`, trial `NCT01231945`, inclusion
- rule E (first placed by rule A); proposal: exclude
- reason: numbered criterion 3 would carry 2 judgments: 858, 859

The criterion text:

> are physically able to undergo routine cervical cancer screening

answer 858: agree

#### Annotation 859

- patient `sigir-201517`, trial `NCT01231945`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 3 would carry 2 judgments: 858, 859

The criterion text:

> are able to provide informed consent

answer 859: agree

### `sigir-201519__NCT02213809__inc`, numbered criterion 1

Numbered criterion 1, as the model sees it:

> Patients\: Diagnosis of COPD registered at the COPD\. Grade of COPD 2\-3 \(GOLD\) at the latest spirometry completed since 2008\.

The judgments on it:

#### Annotation 881

- patient `sigir-201519`, trial `NCT02213809`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 1 would carry 2 judgments: 881, 882

The criterion text:

> Patients\: Diagnosis of COPD registered at the COPD\.

answer 881: agree

#### Annotation 882

- patient `sigir-201519`, trial `NCT02213809`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 1 would carry 2 judgments: 881, 882

The criterion text:

> Grade of COPD 2\-3 \(GOLD\) at the latest spirometry completed since 2008\.

answer 882: agree

### `sigir-20154__NCT00844987__inc`, numbered criterion 2

Numbered criterion 2, as the model sees it:

> indication for coronary angiography\; if necessary with PCI and 4\) signed inform consent\.

The judgments on it:

#### Annotation 642

- patient `sigir-20154`, trial `NCT00844987`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 2 would carry 2 judgments: 642, 643

The criterion text:

> indication for coronary angiography

answer 642: agree

#### Annotation 643

- patient `sigir-20154`, trial `NCT00844987`, inclusion
- rule E (first placed by rule B); proposal: exclude
- reason: numbered criterion 2 would carry 2 judgments: 642, 643

The criterion text:

> signed inform consent

answer 643: agree

## F: not placed (12 rows)

None of the rules placed these. Each is proposed for exclusion with its reason, unless you find its match by eye: then answer `match <n>` with your reason.

### `sigir-201416__NCT02374814__exc`

The trial's exclusion criteria, numbered as the model sees them (5):

> 0: Subject is pregnant\, or lactating\, or of childbearing potential \(to be considered of non\-childbearing potential\, a female must be post\- menopausal for at least 1 year\, surgically sterile\, or using an effective method of contraception or abstinence from at least 4 weeks prior to the first vaccination and until at least 4 weeks after the last vaccination\)\.
>
> 1: Participation in the 4 weeks preceding the first trial vaccination\, or planned participation during the present trial period\, in another clinical trial investigating a vaccine\, drug\, medical device\, or medical procedure\.
>
> 2: Previous history of receiving the rabies vaccine\.
>
> 3: Previous history of receiving rabies immune globulin\.
>
> 4: Any major psychiatric disorder\, such as severe depression\, severe anxiety disorder\, psychosis\, schizophrenia\, other major psychiatric disorders\, or seizures\. History of mild depression or anxiety disorder that is well controlled is not an

#### Annotation 299

- patient `sigir-201416`, trial `NCT02374814`, exclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> Subject is pregnant\, or lactifying\, or of childbearing potential \(to be considered of non\-childbearing potential\, a female must be post\- menopausal for at least 1 year\, surgically sterile\, or using an effective method of contraception or abstinence from at least 4 weeks prior to the first vaccination and until at least 4 weeks after the last vaccination\)\.

answer 299: match 0: the same rule as criterion 0; it differs only by lactifying for lactating

### `sigir-201417__NCT01745731__inc`

The trial's inclusion criteria, numbered as the model sees them (15):

> 0: \- Patients of both sexes aged ≥ 18 years\.
>
> 1: \- Standard analytical parameters\, defined by\:
>
> 2: Leukocytes ≥ 3000
>
> 3: Neutrophils ≥ 1500
>
> 4: Platelets ≥ 100\,000
>
> 5: Aspartate aminotransferase \(AST\) \/ Alanine aminotransferase \(ALT\) ≤ 1\.5 standard range institution
>
> 6: creatinine ≤ 1\.5 mg \/ dl
>
> 7: \- Patients with liver space occupying lesion \(LOE\) that require extended hepatic resection\.
>
> 8: Patient selection should be cautious\, covering basically 5 types of liver damage which must be submitted prior to liver volumetry\:
>
> 9: Metastatic Disease subsidiary right hepatectomy extended to segment IV
>
> 10: Metastatic Disease subsidiary right hepatectomy with suspected diseased liver \(neoadjuvant chemotherapy\) \(in cases of doubt may be used liver function test indocyanine green\)
>
> 11: Bilobar liver metastases with multiple nodules in the right lobe and more than 3 nodules greater than 30 mm in the left hepatic lobe \(LHI\) will perform lumpectomies the LHI \+ right portal branch ligation \(or postoperative percutaneous embolization\) in order to make right hepatectomy 4\-6 weeks \(two stage surgery\)
>
> 12: Subsidiary Hepatocarcinoma extended right hepatectomy
>
> 13: Liver Injury benign \/ malignant \(Hemangiomas\, hydatid cysts or liver tumors \/ primary bile hepatoblastoma\)\, which by extension threatens the viability of the remaining liver tissue\.
>
> 14: 4 \- Patients give their written informed consent for participation in the study and provide sufficient guarantees adherence to protocol according to the opinion of the investigator in charge of the patient care\.

#### Annotation 305

- patient `sigir-201417`, trial `NCT01745731`, inclusion
- rule F; proposal: exclude
- reason: contains one or more whole numbered criteria: 2, 3, 4, 5, 6

The criterion text:

> Standard analytical parameters\, defined by\: Leukocytes ≥ 3000 Neutrophils ≥ 1500 Platelets ≥ 100\,000 Aspartate aminotransferase \(AST\) \/ Alanine aminotransferase \(ALT\) ≤ 1\.5 standard range institution creatinine ≤ 1\.5 mg \/ dl

answer 305: agree

### `sigir-201418__NCT00557219__inc`

The trial's inclusion criteria, numbered as the model sees them (4):

> 0: cardiac surgery
>
> 1: at least one risk factor for acute renal failure\:
>
> 2: oliguria \< 0\.5 ml\/kg\/hour for over 3 hours despite adequate blood volume and furosemide intravenously
>
> 3: at least 60 mg furosemide\/12 hours iv to maintain diuresis \> 1 ml\/kg\/hour

#### Annotation 334

- patient `sigir-201418`, trial `NCT00557219`, inclusion
- rule F; proposal: exclude
- reason: contains one or more whole numbered criteria: 1, 2

The criterion text:

> at least one risk factor for acute renal failure\: oliguria \< 0\.5 ml\/kg\/hour for over 3 hours despite adequate blood volume and furosemide intravenously

answer 334: agree

### `sigir-201421__NCT00997100__inc`

The trial's inclusion criteria, numbered as the model sees them (12):

> 0: Age \> 18 years at the time of signing the informed consent form
>
> 1: Fulfil at least 4 criteria for SLE as defined by the American College of Rheumatology \(ACR\)
>
> 2: Present with active SLE disease with at least one of the following symptoms\:
>
> 3: i\) Arthritis \- \> 2 joints with pain and signs of inflammation \(i\.e\. tenderness\, swelling\, or effusion\) ii\) Inflammatory\-type skin rash iii\) Oral ulcers
>
> 4: Laboratory values as follows
>
> 5: Hemoglobin ≥ 100 g\/L
>
> 6: Absolute neutrophil count ≥ 1\.0 x 109\/L
>
> 7: Total bilirubin ≤ 1\.5 x upper limit of normal \(ULN\)
>
> 8: AST \(SGOT\) \/ ALT \(SGPT\) ≤ 2\.5 x ULN
>
> 9: Ability to take and retain oral medication
>
> 10: Ability to sign and date a written informed consent prior to entering the study
>
> 11: Willingness and ability to comply with the protocol for the duration of the study

#### Annotation 384

- patient `sigir-201421`, trial `NCT00997100`, inclusion
- rule F; proposal: exclude
- reason: contains one or more whole numbered criteria: 4, 5, 6, 7, 8

The criterion text:

> Laboratory values as follows Hemoglobin ≥ 100 g\/L Absolute neutrophil count ≥ 1\.0 x 109\/L Total bilirubin ≤ 1\.5 x upper limit of normal \(ULN\) AST \(SGOT\) \/ ALT \(SGPT\) ≤ 2\.5 x ULN

answer 384: agree

### `sigir-20145__NCT00163709__exc`

The trial's exclusion criteria, numbered as the model sees them (1):

> 0: Patients presenting with a traumatic cause of dyspnea\, patients with severe renal disease \(serum creatinine level of more than 250 micro mmol\/L\, patients with cardiogenic shock\, and patients who have an early transfer to another hospital \(within 24 hrs\) will be excluded\.

#### Annotation 100

- patient `sigir-20145`, trial `NCT00163709`, exclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> Patients with severe renal disease \(serum creatinine level of more than 250 micro mmol\/L

answer 100: agree

#### Annotation 101

- patient `sigir-20145`, trial `NCT00163709`, exclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> Patients with cardiogenic shock

answer 101: agree

#### Annotation 102

- patient `sigir-20145`, trial `NCT00163709`, exclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> Patients who have an early transfer to another hospital \(within 24 hrs\)

answer 102: agree

### `sigir-20149__NCT02615912__inc`

The trial's inclusion criteria, numbered as the model sees them (1):

> 0: Healthy Subjects with Fitzpatrick Skin Types I\, II or III

#### Annotation 155

- patient `sigir-20149`, trial `NCT02615912`, inclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> Subjects with visible skin disease\, tattoos\, skin condition\, or abnormal skin color

answer 155: agree

### `sigir-201513__NCT01255670__inc`

The trial's inclusion criteria, numbered as the model sees them (6):

> 0: referring doctor suspects peritonsillar abscess
>
> 1: patient is voluntary
>
> 2: patient has daily access to his\/her e\-mail
>
> 3: patient speaks and understands Finnish of Swedish
>
> 4: female patients have adequate birth\-control method
>
> 5: patient has peritonsillar abscess

#### Annotation 744

- patient `sigir-201513`, trial `NCT01255670`, inclusion
- rule F; proposal: exclude
- reason: matches a numbered criterion on the first 30 characters but not 60: 3

The criterion text:

> patient speaks and understands Finnish or Swedish

answer 744: match 3: the same rule as criterion 3; it differs only by or for of

### `sigir-201518__NCT00534066__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0: age18 or older
>
> 1: primary diagnosis of CHF in the Emergency Department
>
> 2: admission to the hospital or transfer to the Observation Unit

#### Annotation 873

- patient `sigir-201518`, trial `NCT00534066`, inclusion
- rule F; proposal: exclude
- reason: not found in this kind's criteria

The criterion text:

> age 18 or older

answer 873: match 0: the same rule as criterion 0; it differs only by a space after age

### `sigir-201521__NCT02105714__exc`

The trial's exclusion criteria, numbered as the model sees them (5):

> 0: Individuals in need of immediate intensive or surgical care\.
>
> 1: Individuals who are unable or unwilling to give written informed consent\.
>
> 2: Individuals with clinical jaundice \(assessed by direct observation of the conjunctivae\)\.
>
> 3: Individuals who are unable\, in the study physician\'s opinion\, to comply with the study requirements\.
>
> 4: Individuals who are already participating in other ongoing diagnostic studies and\/or clinical trials\.

#### Annotation 912

- patient `sigir-201521`, trial `NCT02105714`, exclusion
- rule F; proposal: exclude
- reason: in the trial's raw text but in no numbered criterion

The criterion text:

> Individuals who do not meet the inclusion criteria for being a case or control \(e\.g\. people with acute diarrhoea\)\.

answer 912: agree

### `sigir-20153__NCT01139632__exc`

The trial's exclusion criteria, numbered as the model sees them (8):

> 0: Acute coronary syndrome presentation\:
>
> 1: ST segment deviation on ECG and\/or
>
> 2: Cardiac troponin elevation\.
>
> 3: Chest pain in combination with positive tests for myocardial ischemia
>
> 4: Hemodynamic instability on presentation\.
>
> 5: Inability to write inform consent\.
>
> 6: Age \<18 years\.
>
> 7: Participation in an investigational study within the previous 30days\.

#### Annotation 629

- patient `sigir-20153`, trial `NCT01139632`, exclusion
- rule F; proposal: exclude
- reason: contains one or more whole numbered criteria: 0, 1, 2

The criterion text:

> Acute coronary syndrome presentation\: ST segment deviation on ECG and\/or Cardiac troponin elevation\.

answer 629: agree

## B: inside exactly one numbered criterion (36 rows)

Each is proposed as matched to that criterion, marked as part of it: the physicians judged part of a rule the model sees whole.

### `sigir-201410__NCT02097186__inc`

The trial's inclusion criteria, numbered as the model sees them (6):

> 0: Age greater than 18 years
>
> 1: Patient willing to give full informed consent for participation
>
> 2 **[proposed]**: Patients undergoing elective carotid endarterectomy or
>
> 3 **[proposed]**: Patients undergoing open abdominal aortic aneurysm repair or
>
> 4 **[proposed]**: Patients undergoing endovascular abdominal aneurysm repair or
>
> 5: Patients undergoing surgical lower limb revascularisation \(suprainguinal or infrainguinal\)

#### Annotation 161

- patient `sigir-201410`, trial `NCT02097186`, inclusion
- rule B; proposal: match 2 (part of criterion 2)
- reason: the criterion text lies inside numbered criterion 2 only

The criterion text:

> Patients undergoing elective carotid endarterectomy

answer 161: agree

#### Annotation 162

- patient `sigir-201410`, trial `NCT02097186`, inclusion
- rule B; proposal: match 3 (part of criterion 3)
- reason: the criterion text lies inside numbered criterion 3 only

The criterion text:

> Patients undergoing open abdominal aortic aneurysm repair

answer 162: agree

#### Annotation 163

- patient `sigir-201410`, trial `NCT02097186`, inclusion
- rule B; proposal: match 4 (part of criterion 4)
- reason: the criterion text lies inside numbered criterion 4 only

The criterion text:

> Patients undergoing endovascular abdominal aneurysm repair

answer 163: agree

### `sigir-201413__NCT00163709__inc`

The trial's inclusion criteria, numbered as the model sees them (1):

> 0 **[proposed]**: We plan to include all patients presenting to the ED with shortness of breath that are over 40 years old and present with an emergency department triage category of 3 or higher\.

#### Annotation 216

- patient `sigir-201413`, trial `NCT00163709`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> all patients presenting to the ED with shortness of breath that are over 40 years old and present with an emergency department triage category of 3 or higher

answer 216: agree

### `sigir-201413__NCT02264769__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0 **[proposed]**: Elective cesarean delivery under spinal anesthesia\.
>
> 1 **[proposed]**: Written informed consent to participate in this study\.
>
> 2: Term pregnancy

#### Annotation 209

- patient `sigir-201413`, trial `NCT02264769`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> Elective cesarean delivery under spinal anesthesia

answer 209: agree

#### Annotation 210

- patient `sigir-201413`, trial `NCT02264769`, inclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> Written informed consent to participate in this study

answer 210: agree

### `sigir-201417__NCT01745731__inc`

The trial's inclusion criteria, numbered as the model sees them (15):

> 0 **[proposed]**: \- Patients of both sexes aged ≥ 18 years\.
>
> 1: \- Standard analytical parameters\, defined by\:
>
> 2: Leukocytes ≥ 3000
>
> 3: Neutrophils ≥ 1500
>
> 4: Platelets ≥ 100\,000
>
> 5: Aspartate aminotransferase \(AST\) \/ Alanine aminotransferase \(ALT\) ≤ 1\.5 standard range institution
>
> 6: creatinine ≤ 1\.5 mg \/ dl
>
> 7 **[proposed]**: \- Patients with liver space occupying lesion \(LOE\) that require extended hepatic resection\.
>
> 8: Patient selection should be cautious\, covering basically 5 types of liver damage which must be submitted prior to liver volumetry\:
>
> 9: Metastatic Disease subsidiary right hepatectomy extended to segment IV
>
> 10: Metastatic Disease subsidiary right hepatectomy with suspected diseased liver \(neoadjuvant chemotherapy\) \(in cases of doubt may be used liver function test indocyanine green\)
>
> 11: Bilobar liver metastases with multiple nodules in the right lobe and more than 3 nodules greater than 30 mm in the left hepatic lobe \(LHI\) will perform lumpectomies the LHI \+ right portal branch ligation \(or postoperative percutaneous embolization\) in order to make right hepatectomy 4\-6 weeks \(two stage surgery\)
>
> 12: Subsidiary Hepatocarcinoma extended right hepatectomy
>
> 13: Liver Injury benign \/ malignant \(Hemangiomas\, hydatid cysts or liver tumors \/ primary bile hepatoblastoma\)\, which by extension threatens the viability of the remaining liver tissue\.
>
> 14 **[proposed]**: 4 \- Patients give their written informed consent for participation in the study and provide sufficient guarantees adherence to protocol according to the opinion of the investigator in charge of the patient care\.

#### Annotation 304

- patient `sigir-201417`, trial `NCT01745731`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> Patients of both sexes aged ≥ 18 years\.

answer 304: agree

#### Annotation 306

- patient `sigir-201417`, trial `NCT01745731`, inclusion
- rule B; proposal: match 7 (part of criterion 7)
- reason: the criterion text lies inside numbered criterion 7 only

The criterion text:

> Patients with liver space occupying lesion \(LOE\) that require extended hepatic resection\.

answer 306: agree

#### Annotation 308

- patient `sigir-201417`, trial `NCT01745731`, inclusion
- rule B; proposal: match 14 (part of criterion 14)
- reason: the criterion text lies inside numbered criterion 14 only

The criterion text:

> Patients give their written informed consent for participation in the study and provide sufficient guarantees adherence to protocol according to the opinion of the investigator in charge of the patient care\.

answer 308: agree

### `sigir-201419__NCT02509286__exc`

The trial's exclusion criteria, numbered as the model sees them (8):

> 0: Tumors of squamous or other non\-adenocarcinoma histology
>
> 1: Patients with advanced inoperable or metastatic esophageal adenocarcinoma
>
> 2: Stage cT1N0 and cT4b
>
> 3: Gastric carcinoma
>
> 4 **[proposed]**: Prior chemotherapy for cancer\,
>
> 5: Clinically significant \(i\.e\. active\) cardiac disease \(e\.g\. symptomatic coronary artery disease or myocardial infarction within last 12 months\)
>
> 6: Clinical significant lung disease \(FEV1 \<65\% of predicted\)
>
> 7: Peripheral neuropathy Grade \>1

#### Annotation 360

- patient `sigir-201419`, trial `NCT02509286`, exclusion
- rule B; proposal: match 4 (part of criterion 4)
- reason: the criterion text lies inside numbered criterion 4 only

The criterion text:

> Prior chemotherapy for cancer

answer 360: agree

### `sigir-20144__NCT00841789__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0 **[proposed]**: Male Age 2 months to 20 years of age Female Age 2 months to 11 years of age
>
> 1: Provision of Parental Consent
>
> 2: Kawasaki Disease Presentation

#### Annotation 68

- patient `sigir-20144`, trial `NCT00841789`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> Male Age 2 months to 20 years of age

answer 68: agree

### `sigir-20145__NCT00163709__exc`

The trial's exclusion criteria, numbered as the model sees them (1):

> 0 **[proposed]**: Patients presenting with a traumatic cause of dyspnea\, patients with severe renal disease \(serum creatinine level of more than 250 micro mmol\/L\, patients with cardiogenic shock\, and patients who have an early transfer to another hospital \(within 24 hrs\) will be excluded\.

#### Annotation 99

- patient `sigir-20145`, trial `NCT00163709`, exclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> Patients presenting with a traumatic cause of dyspnea

answer 99: exclude: criterion 0 would carry four judgments (99 with F's 100, 101, 102), as rule E; one answer cannot stand for them

### `sigir-20145__NCT00163709__inc`

The trial's inclusion criteria, numbered as the model sees them (1):

> 0 **[proposed]**: We plan to include all patients presenting to the ED with shortness of breath that are over 40 years old and present with an emergency department triage category of 3 or higher\.

#### Annotation 98

- patient `sigir-20145`, trial `NCT00163709`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> all patients presenting to the ED with shortness of breath that are over 40 years old and present with an emergency department triage category of 3 or higher

answer 98: agree

### `sigir-20146__NCT00015626__exc`

The trial's exclusion criteria, numbered as the model sees them (3):

> 0: Critically ill patients\, patients will congestive heart failure\, renal or liver insufficiency
>
> 1 **[proposed]**: Inability to give consent\.
>
> 2: History of poor compliance with physician\'s recommendations

#### Annotation 123

- patient `sigir-20146`, trial `NCT00015626`, exclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> Inability to give consent

answer 123: agree

### `sigir-20147__NCT01863628__exc`

The trial's exclusion criteria, numbered as the model sees them (7):

> 0 **[proposed]**: DSM\-IV defined Axis I disorders\;
>
> 1 **[proposed]**: Serious general medical illness\;
>
> 2 **[proposed]**: mental retardation\;
>
> 3 **[proposed]**: was\/is treated with antipsychotic drugs\;
>
> 4: unable to complete neuropsychological tests due to physical conditions\;
>
> 5 **[proposed]**: in pregnancy and lactation\;
>
> 6: was taking thyroxine therapy in the last three months or is taking hormone therapy

#### Annotation 135

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> DSM\-IV defined Axis I disorders

answer 135: agree

#### Annotation 136

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> Serious general medical illness

answer 136: agree

#### Annotation 137

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule B; proposal: match 2 (part of criterion 2)
- reason: the criterion text lies inside numbered criterion 2 only

The criterion text:

> mental retardation

answer 137: agree

#### Annotation 138

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule B; proposal: match 3 (part of criterion 3)
- reason: the criterion text lies inside numbered criterion 3 only

The criterion text:

> was\/is treated with antipsychotic drugs

answer 138: agree

#### Annotation 140

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule B; proposal: match 5 (part of criterion 5)
- reason: the criterion text lies inside numbered criterion 5 only

The criterion text:

> in pregnancy and lactation

answer 140: agree

### `sigir-201513__NCT00315042__exc`

The trial's exclusion criteria, numbered as the model sees them (16):

> 0: Symptoms that collectively suggest nonstreptococcal T\/P \(eg\, laryngitis\, coryza\, conjunctivitis\, diarrhea\, cough\)\;
>
> 1: History of positive throat culture for Streptococcus pyogenes in the absence of clinical signs and symptoms of T\/P\;
>
> 2: Infection of the deep tissues of the upper respiratory tract \(eg\, epiglottitis\, retropharyngeal or buccal cellulitis\, or abscess of the retropharynx\, tonsil\, or peritonsillar area\) or of the suprapharyngeal respiratory tract and its connecting structures \(eg\, sinusitis\, otitis media\, or orbital\/periorbital cellulitis\)\;
>
> 3 **[proposed]**: History of rheumatic heart disease\;
>
> 4: Females of childbearing potential \(ie\, have reached menarche\)\;
>
> 5 **[proposed]**: Known congenital prolonged QT syndrome\;
>
> 6: Known or suspected uncorrected hypokalemia \(≤3 mmol\/L \[mEq\/L\]\)\, or hypomagnesemia or bradycardia \(\<50 bpm\)\;
>
> 7 **[proposed]**: Myasthenia gravis\;
>
> 8: Known impaired renal function\, as shown by creatinine clearance ≤25 mL\/min
>
> 9: The subject\:
>
> 10: Is being treated with drugs not permitted by the study protocol ie\, cisapride\, pimozide\, astemizole\, terfenadine\, ergotamine\, dihydroergotamine\, Class IA \(eg\, quinidine and procainamide\) or Class III \(eg\, dofetilide\) antiarrhythmic agents\, simvastatin\, lovastatin and atorvastatin\;
>
> 11: Is currently being treated with systemic antibacterials or has been treated with systemic antibacterials within 14 days prior to enrollment\;\- Has been treated with any investigational medication within the last 30 days\;
>
> 12: Has been treated with rifampicin\, phenytoin\, carbamazepine\, or St\. John\'s wort within the last 2 weeks\.
>
> 13: History of hypersensitivity or intolerance to macrolides\, penicillins\, or cephalosporins\;
>
> 14: Previous enrollment in this study or previous treatment with telithromycin\;
>
> 15: Children of the investigator or subinvestigator\, research assistant\, pharmacist\, study coordinator\, other staff\, or relative thereof directly involved in the conduct of the protocol\.

#### Annotation 770

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule B; proposal: match 3 (part of criterion 3)
- reason: the criterion text lies inside numbered criterion 3 only

The criterion text:

> History of rheumatic heart disease

answer 770: agree

#### Annotation 772

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule B; proposal: match 5 (part of criterion 5)
- reason: the criterion text lies inside numbered criterion 5 only

The criterion text:

> Known congenital prolonged QT syndrome

answer 772: agree

#### Annotation 774

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule B; proposal: match 7 (part of criterion 7)
- reason: the criterion text lies inside numbered criterion 7 only

The criterion text:

> Myasthenia gravis

answer 774: agree

### `sigir-201513__NCT00315042__inc`

The trial's inclusion criteria, numbered as the model sees them (8):

> 0 **[proposed]**: Age 6 months to less than 13 years of age \(\<13\)\;
>
> 1: Clinical diagnosis of acute tonsillitis\/pharyngitis caused by Streptococcus pyogenes based on\:
>
> 2: A positive result from a rapid detection throat swab test for Group A streptococcal antigen and submission of a throat swab specimen for bacterial culture\, identification\, and antibiotic\-susceptibility testing\; and
>
> 3: A sore and scratchy throat and\/or pain on swallowing \(odynophagia\) together with at least 2 of the following clinical signs\:
>
> 4: Tonsil and\/or pharyngeal erythema and\/or exudate\;
>
> 5: Cervical adenopathy\;
>
> 6: Uvular edema\;
>
> 7: Fever

#### Annotation 759

- patient `sigir-201513`, trial `NCT00315042`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> Age 6 months to less than 13 years of age \(\<13\)

answer 759: agree

### `sigir-201514__NCT01308112__exc`

The trial's exclusion criteria, numbered as the model sees them (9):

> 0: Failure to provide a blood sample
>
> 1: Initial haemoglobin concentration \<90 g\/L
>
> 2: Reported medical history suggestive of sickle cell anaemia\, epilepsy\, diabetes
>
> 3: Obstetric history suggestive of eclampsia or pre\-eclampsia
>
> 4 **[proposed]**: Obvious mental retardation or metabolic disorder\;
>
> 5: No written consent
>
> 6: Carrying multiples
>
> 7: Woman planning to leave the homestead or to be absent for prolonged periods in the course of the pregnancy or within a 1\-month period thereafter
>
> 8 **[proposed]**: Woman planning to deliver outside the research clinic\.

#### Annotation 789

- patient `sigir-201514`, trial `NCT01308112`, exclusion
- rule B; proposal: match 4 (part of criterion 4)
- reason: the criterion text lies inside numbered criterion 4 only

The criterion text:

> Obvious mental retardation or metabolic disorder

answer 789: agree

#### Annotation 793

- patient `sigir-201514`, trial `NCT01308112`, exclusion
- rule B; proposal: match 8 (part of criterion 8)
- reason: the criterion text lies inside numbered criterion 8 only

The criterion text:

> Woman planning to deliver outside the research clinic

answer 793: agree

### `sigir-201517__NCT01231945__exc`

The trial's exclusion criteria, numbered as the model sees them (5):

> 0: 1\) are not married AND report never having had sexual intercourse 2\) have had a total hysterectomy
>
> 1 **[proposed]**: 3\) have a history of cervical cancer
>
> 2 **[proposed]**: 4\) are physically or mentally unable to undergo routine cervical cancer screening or unable to provide informed consent\.
>
> 3 **[proposed]**: 5\) are pregnant or have been pregnant in the last month
>
> 4: \-Women who are currently menstruating at the time of enrollment will be deferred from participating\, and will become eligible to participate 7\-14 days after menstruation has ended\. The menstruating women will be advised to return for the screening 7 to 14 days after their menstrual period has concluded\.

#### Annotation 862

- patient `sigir-201517`, trial `NCT01231945`, exclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> have a history of cervical cancer

answer 862: agree

#### Annotation 863

- patient `sigir-201517`, trial `NCT01231945`, exclusion
- rule B; proposal: match 2 (part of criterion 2)
- reason: the criterion text lies inside numbered criterion 2 only

The criterion text:

> are physically or mentally unable to undergo routine cervical cancer screening or unable to provide informed consent

answer 863: agree

#### Annotation 864

- patient `sigir-201517`, trial `NCT01231945`, exclusion
- rule B; proposal: match 3 (part of criterion 3)
- reason: the criterion text lies inside numbered criterion 3 only

The criterion text:

> are pregnant or have been pregnant in the last month

answer 864: agree

### `sigir-201517__NCT01446198__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0: the sample had an aliquot with a valid positive or negative APTIMA HPV Assay TIGRIS System result \(from testing under protocol 2007HPVASCUS30\)
>
> 1 **[proposed]**: an aliquot is available and suitable for testing\, and
>
> 2 **[proposed]**: the sample was randomly selected for inclusion\.

#### Annotation 867

- patient `sigir-201517`, trial `NCT01446198`, inclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> an aliquot is available and suitable for testing

answer 867: agree

#### Annotation 868

- patient `sigir-201517`, trial `NCT01446198`, inclusion
- rule B; proposal: match 2 (part of criterion 2)
- reason: the criterion text lies inside numbered criterion 2 only

The criterion text:

> the sample was randomly selected for inclusion

answer 868: agree

### `sigir-20154__NCT00844987__exc`

The trial's exclusion criteria, numbered as the model sees them (2):

> 0 **[proposed]**: known past history of a myocardial infarction\;
>
> 1 **[proposed]**: not signed informed consent\.

#### Annotation 644

- patient `sigir-20154`, trial `NCT00844987`, exclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> known past history of a myocardial infarction

answer 644: agree

#### Annotation 645

- patient `sigir-20154`, trial `NCT00844987`, exclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> not signed informed consent

answer 645: agree

### `sigir-20154__NCT00844987__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0 **[proposed]**: typical chest pain\;
>
> 1 **[proposed]**: ST segment elevation or depression in ECG\;
>
> 2: indication for coronary angiography\; if necessary with PCI and 4\) signed inform consent\.

#### Annotation 640

- patient `sigir-20154`, trial `NCT00844987`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> typical chest pain

answer 640: agree

#### Annotation 641

- patient `sigir-20154`, trial `NCT00844987`, inclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> ST segment elevation or depression in ECG

answer 641: agree

### `sigir-20157__NCT01632319__exc`

The trial's exclusion criteria, numbered as the model sees them (7):

> 0: Meeting criteria for substance dependence or abuse \(any substance\) in the past six months \(students with alcohol abuse will not be excluded\)\.
>
> 1 **[proposed]**: Diagnosis of bulimia\, psychosis\, or bipolar disorder\.
>
> 2: Having received any psychosocial treatment for depression or substance abuse in the past month\.
>
> 3: Having received CBT for depression and\/or alcohol use in the previous 6 months\.
>
> 4: If receiving pharmacological treatment for depression or substance abuse\, has not been on a stable dose for at least 4 weeks\.
>
> 5: Discontinued an antidepressant medication less than 1 month ago\.
>
> 6: Meeting criteria for severe depression or posing a serious suicide or homicide risk\.

#### Annotation 665

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule B; proposal: match 1 (part of criterion 1)
- reason: the criterion text lies inside numbered criterion 1 only

The criterion text:

> Diagnosis of bulimia\, psychosis\, or bipolar disorder

answer 665: agree

### `sigir-20157__NCT02633449__inc`

The trial's inclusion criteria, numbered as the model sees them (1):

> 0 **[proposed]**: \- unipolar major depressive disorder

#### Annotation 671

- patient `sigir-20157`, trial `NCT02633449`, inclusion
- rule B; proposal: match 0 (part of criterion 0)
- reason: the criterion text lies inside numbered criterion 0 only

The criterion text:

> unipolar major depressive disorder

answer 671: agree

## C: identical duplicates (8 rows)

Two or more numbered criteria are identical, so the match is the lowest-numbered one; judgments on one set take them in annotation-ID order.

### `sigir-201520__NCT00880347__exc`

The trial's exclusion criteria, numbered as the model sees them (29):

> 0: AD group \:
>
> 1: Any pathology\, medical condition or symptoms that may lead to reconsider the initial diagnosis of probable AD\, or that may rend the initial diagnosis of probable AD doubtful at entry\, according to the opinion of the investigator\.
>
> 2 **[proposed]**: Current or recent history of drug or alcohol abuse or dependence\.
>
> 3: Diagnostic of Mild Cognitive Impairment defined by subjective complaints from the patient regarding memory and\/or cognitive symptoms\, objective memory and\/or cognitive impairment at testing but not meeting AD diagnostic criteria\, and not affecting daily living activities\.
>
> 4 **[proposed]**: Current diagnosis of brain tumour\.
>
> 5: Any current pathology or medical condition\, for which blood sampling may involve a risk for the patient\'s health\, according to the opinion of the investigator\.
>
> 6 **[proposed]**: Pregnancy\.
>
> 7 **[proposed]**: Patient who is not registered at Sécurité Sociale\.
>
> 8 **[proposed]**: Current participation in another study using an investigational non\-marketed product\.
>
> 9: Non\-AD demented group \:
>
> 10: Any pathology\, medical condition or symptoms that may lead to reconsider the initial diagnosis of dementia the patient is suffering from\, or that may rend the initial diagnosis of dementia doubtful at entry\, according to the opinion of the investigator\.
>
> 11: Diagnostic of Mild Cognitive Impairment defined by subjective complaints from the patient regarding memory and\/or cognitive symptoms\, objective memory and\/or cognitive impairment at testing but not meeting the diagnostic criteria for dementia\, and not affecting daily living activities\.
>
> 12: Current diagnosis of brain tumour\.
>
> 13: Any current pathology or medical condition for which blood sampling may involve a risk for the patient\'s health\, according to the opinion of the investigator\.
>
> 14: Current or recent history of drug or alcohol abuse or dependence\.
>
> 15: Pregnancy\.
>
> 16: Patient who is not registered at Sécurité Sociale\.
>
> 17: Current participation in another study using an investigational non\-marketed product\.
>
> 18: Cognitive impairment\-free control group \:
>
> 19: Subject spontaneously complaining from significant cognitive impairment\.
>
> 20: Known family history of dementia\.
>
> 21: Diagnosis of any type of dementia \(either AD or non\-AD dementia\)\, Mild Cognitive Impairment\, or any current or past history of CNS pathology \(including but not limited to brain injury\, brain tumour\, stroke\, normal pressure hydrocephalus\, Parkinson\'s disease\, epilepsy\, multiple sclerosis\,…\) that may be responsible for the occurrence of dementia\.
>
> 22: History or current clinically significant psychiatric pathology \(including but not limited to psychotic disorders\, bipolar disorder\, personality disorders\)\.
>
> 23: Current major depressive disorder\, either treated or not\, associated with clinically significant symptoms\.
>
> 24: Any current pathology or medical condition for which blood sampling may involve a risk for the subject\'s health\, according to the opinion of the investigator\.
>
> 25: Current or recent history \(within one month\) of clinically significant pathology\, medical condition \(including hospitalization\) or symptoms\. However\, chronic diseases or medical conditions which are considered stable are accepted\, provided that they are compatible with other study selection criteria\.
>
> 26: Current or recent history of drug or alcohol abuse or dependence\.
>
> 27: Subject who is not registered at Sécurité Sociale\.
>
> 28: Current participation in another study using an investigational non\-marketed product\.

#### Annotation 901

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule C; proposal: match 2
- reason: numbered criteria 2, 14, 26 are identical; this is judgment 1 of 1 on them, and takes criterion 2

The criterion text:

> Current or recent history of drug or alcohol abuse or dependence\.

answer 901: agree

#### Annotation 903

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule C; proposal: match 4
- reason: numbered criteria 4, 12 are identical; this is judgment 1 of 1 on them, and takes criterion 4

The criterion text:

> Current diagnosis of brain tumour\.

answer 903: agree

#### Annotation 905

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule C; proposal: match 6
- reason: numbered criteria 6, 15 are identical; this is judgment 1 of 1 on them, and takes criterion 6

The criterion text:

> Pregnancy\.

answer 905: agree

#### Annotation 906

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule C; proposal: match 7
- reason: numbered criteria 7, 16 are identical; this is judgment 1 of 1 on them, and takes criterion 7

The criterion text:

> Patient who is not registered at Sécurité Sociale\.

answer 906: agree

#### Annotation 907

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule C; proposal: match 8
- reason: numbered criteria 8, 17, 28 are identical; this is judgment 1 of 1 on them, and takes criterion 8

The criterion text:

> Current participation in another study using an investigational non\-marketed product\.

answer 907: agree

### `sigir-201520__NCT00880347__inc`

The trial's inclusion criteria, numbered as the model sees them (26):

> 0: AD group \:
>
> 1 **[proposed]**: Male or female patient\, aged ≥ 40 years old included at entry\.
>
> 2: Patients having a clinical diagnosis of probable AD according to DSM\-IV TR \[F00\.xx\] and National Institute of Neurological and Communicative Disorders and Stroke\/Alzheimer\'s Disease and Related Disorders Association \(NINCDS\-ADRDA\) criteria\.
>
> 3 **[proposed]**: Written informed consent obtained from the patient or\, if appropriate\, from legal representative according to local laws and regulations\.
>
> 4: Evidence that brain imaging \(either cerebral CT\-scan or cerebral MRI\) was performed to settle the AD diagnosis\, and that the results are compatible with AD diagnosis\.
>
> 5: Neurological exam without any particularities or without any specific focal signs likely to be related to other conditions than AD\.
>
> 6 **[proposed]**: Patient compliant with study procedures\.
>
> 7: Non AD demented group \:
>
> 8: Male or female patient\, aged ≥ 40 years old included at entry\.
>
> 9: Patients having a clinical diagnosis of dementia which can be one of the following \:
>
> 10: VaD according to NINDS\-AIREN criteria or\,
>
> 11: LBD according to McKeith\'s criteria\, or\,
>
> 12: FTD according to Neary\'s or Lund \& Manchester criteria or\,
>
> 13: PDD according to DSM\-IV TR criteria \[F02\.x\] or\,
>
> 14: Mixed dementia which is defined in this study as patients fulfilling DSM\-IV TR criteria \[F02\.8\] for dementia with multiple aetiologies focussing on dementia of Alzheimer type with secondary occurrence of vascular dementia\.
>
> 15: Written informed consent obtained from the patient or\, if appropriate\, from legal representative according to local laws and regulations\.
>
> 16: Evidence that brain imaging \(either cerebral CT\-scan or cerebral MRI\) was performed to settle the diagnosis of dementia\, and that the results are compatible with the diagnosis of dementia\.
>
> 17: Absence of other signs or symptoms that may be better related to another type of dementia than the current dementia diagnosis\.
>
> 18: Patient compliant with study procedures\.
>
> 19: Cognitive impairment\-free control group \:
>
> 20: Male or female subject\, aged ≥ 60 years old included at entry\.
>
> 21: Written informed consent obtained from the subject\.
>
> 22: Absence of spontaneously reported significant cognitive complaints from the subject at entry\.
>
> 23: MMSE ≥ 27 at entry\.
>
> 24: Subject with no impairment in daily living activities\.
>
> 25: Subject compliant with study procedures\.

#### Annotation 894

- patient `sigir-201520`, trial `NCT00880347`, inclusion
- rule C; proposal: match 1
- reason: numbered criteria 1, 8 are identical; this is judgment 1 of 1 on them, and takes criterion 1

The criterion text:

> Male or female patient\, aged ≥ 40 years old included at entry\.

answer 894: agree

#### Annotation 896

- patient `sigir-201520`, trial `NCT00880347`, inclusion
- rule C; proposal: match 3
- reason: numbered criteria 3, 15 are identical; this is judgment 1 of 1 on them, and takes criterion 3

The criterion text:

> Written informed consent obtained from the patient or\, if appropriate\, from legal representative according to local laws and regulations\.

answer 896: agree

#### Annotation 899

- patient `sigir-201520`, trial `NCT00880347`, inclusion
- rule C; proposal: match 6
- reason: numbered criteria 6, 18 are identical; this is judgment 1 of 1 on them, and takes criterion 6

The criterion text:

> Patient compliant with study procedures\.

answer 899: agree

## D: the full text picks one (3 rows)

Two or more numbered criteria start alike; exactly one equals the judgment's full text.

### `sigir-201520__NCT00880347__exc`

The trial's exclusion criteria, numbered as the model sees them (29):

> 0: AD group \:
>
> 1 **[proposed]**: Any pathology\, medical condition or symptoms that may lead to reconsider the initial diagnosis of probable AD\, or that may rend the initial diagnosis of probable AD doubtful at entry\, according to the opinion of the investigator\.
>
> 2: Current or recent history of drug or alcohol abuse or dependence\.
>
> 3 **[proposed]**: Diagnostic of Mild Cognitive Impairment defined by subjective complaints from the patient regarding memory and\/or cognitive symptoms\, objective memory and\/or cognitive impairment at testing but not meeting AD diagnostic criteria\, and not affecting daily living activities\.
>
> 4: Current diagnosis of brain tumour\.
>
> 5: Any current pathology or medical condition\, for which blood sampling may involve a risk for the patient\'s health\, according to the opinion of the investigator\.
>
> 6: Pregnancy\.
>
> 7: Patient who is not registered at Sécurité Sociale\.
>
> 8: Current participation in another study using an investigational non\-marketed product\.
>
> 9: Non\-AD demented group \:
>
> 10: Any pathology\, medical condition or symptoms that may lead to reconsider the initial diagnosis of dementia the patient is suffering from\, or that may rend the initial diagnosis of dementia doubtful at entry\, according to the opinion of the investigator\.
>
> 11: Diagnostic of Mild Cognitive Impairment defined by subjective complaints from the patient regarding memory and\/or cognitive symptoms\, objective memory and\/or cognitive impairment at testing but not meeting the diagnostic criteria for dementia\, and not affecting daily living activities\.
>
> 12: Current diagnosis of brain tumour\.
>
> 13: Any current pathology or medical condition for which blood sampling may involve a risk for the patient\'s health\, according to the opinion of the investigator\.
>
> 14: Current or recent history of drug or alcohol abuse or dependence\.
>
> 15: Pregnancy\.
>
> 16: Patient who is not registered at Sécurité Sociale\.
>
> 17: Current participation in another study using an investigational non\-marketed product\.
>
> 18: Cognitive impairment\-free control group \:
>
> 19: Subject spontaneously complaining from significant cognitive impairment\.
>
> 20: Known family history of dementia\.
>
> 21: Diagnosis of any type of dementia \(either AD or non\-AD dementia\)\, Mild Cognitive Impairment\, or any current or past history of CNS pathology \(including but not limited to brain injury\, brain tumour\, stroke\, normal pressure hydrocephalus\, Parkinson\'s disease\, epilepsy\, multiple sclerosis\,…\) that may be responsible for the occurrence of dementia\.
>
> 22: History or current clinically significant psychiatric pathology \(including but not limited to psychotic disorders\, bipolar disorder\, personality disorders\)\.
>
> 23: Current major depressive disorder\, either treated or not\, associated with clinically significant symptoms\.
>
> 24: Any current pathology or medical condition for which blood sampling may involve a risk for the subject\'s health\, according to the opinion of the investigator\.
>
> 25: Current or recent history \(within one month\) of clinically significant pathology\, medical condition \(including hospitalization\) or symptoms\. However\, chronic diseases or medical conditions which are considered stable are accepted\, provided that they are compatible with other study selection criteria\.
>
> 26: Current or recent history of drug or alcohol abuse or dependence\.
>
> 27: Subject who is not registered at Sécurité Sociale\.
>
> 28: Current participation in another study using an investigational non\-marketed product\.

#### Annotation 900

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule D; proposal: match 1
- reason: its first 60 characters equal numbered criteria 1, 10; only criterion 1 equals its full text

The criterion text:

> Any pathology\, medical condition or symptoms that may lead to reconsider the initial diagnosis of probable AD\, or that may rend the initial diagnosis of probable AD doubtful at entry\, according to the opinion of the investigator\.

answer 900: agree

#### Annotation 902

- patient `sigir-201520`, trial `NCT00880347`, exclusion
- rule D; proposal: match 3
- reason: its first 60 characters equal numbered criteria 3, 11; only criterion 3 equals its full text

The criterion text:

> Diagnostic of Mild Cognitive Impairment defined by subjective complaints from the patient regarding memory and\/or cognitive symptoms\, objective memory and\/or cognitive impairment at testing but not meeting AD diagnostic criteria\, and not affecting daily living activities\.

answer 902: agree

### `sigir-201520__NCT00880347__inc`

The trial's inclusion criteria, numbered as the model sees them (26):

> 0: AD group \:
>
> 1: Male or female patient\, aged ≥ 40 years old included at entry\.
>
> 2: Patients having a clinical diagnosis of probable AD according to DSM\-IV TR \[F00\.xx\] and National Institute of Neurological and Communicative Disorders and Stroke\/Alzheimer\'s Disease and Related Disorders Association \(NINCDS\-ADRDA\) criteria\.
>
> 3: Written informed consent obtained from the patient or\, if appropriate\, from legal representative according to local laws and regulations\.
>
> 4 **[proposed]**: Evidence that brain imaging \(either cerebral CT\-scan or cerebral MRI\) was performed to settle the AD diagnosis\, and that the results are compatible with AD diagnosis\.
>
> 5: Neurological exam without any particularities or without any specific focal signs likely to be related to other conditions than AD\.
>
> 6: Patient compliant with study procedures\.
>
> 7: Non AD demented group \:
>
> 8: Male or female patient\, aged ≥ 40 years old included at entry\.
>
> 9: Patients having a clinical diagnosis of dementia which can be one of the following \:
>
> 10: VaD according to NINDS\-AIREN criteria or\,
>
> 11: LBD according to McKeith\'s criteria\, or\,
>
> 12: FTD according to Neary\'s or Lund \& Manchester criteria or\,
>
> 13: PDD according to DSM\-IV TR criteria \[F02\.x\] or\,
>
> 14: Mixed dementia which is defined in this study as patients fulfilling DSM\-IV TR criteria \[F02\.8\] for dementia with multiple aetiologies focussing on dementia of Alzheimer type with secondary occurrence of vascular dementia\.
>
> 15: Written informed consent obtained from the patient or\, if appropriate\, from legal representative according to local laws and regulations\.
>
> 16: Evidence that brain imaging \(either cerebral CT\-scan or cerebral MRI\) was performed to settle the diagnosis of dementia\, and that the results are compatible with the diagnosis of dementia\.
>
> 17: Absence of other signs or symptoms that may be better related to another type of dementia than the current dementia diagnosis\.
>
> 18: Patient compliant with study procedures\.
>
> 19: Cognitive impairment\-free control group \:
>
> 20: Male or female subject\, aged ≥ 60 years old included at entry\.
>
> 21: Written informed consent obtained from the subject\.
>
> 22: Absence of spontaneously reported significant cognitive complaints from the subject at entry\.
>
> 23: MMSE ≥ 27 at entry\.
>
> 24: Subject with no impairment in daily living activities\.
>
> 25: Subject compliant with study procedures\.

#### Annotation 897

- patient `sigir-201520`, trial `NCT00880347`, inclusion
- rule D; proposal: match 4
- reason: its first 60 characters equal numbered criteria 4, 16; only criterion 4 equals its full text

The criterion text:

> Evidence that brain imaging \(either cerebral CT\-scan or cerebral MRI\) was performed to settle the AD diagnosis\, and that the results are compatible with AD diagnosis\.

answer 897: agree

## The sample of A (100 of 922)

Rule A matched each of these to the one numbered criterion whose first 60 characters equal its own. They were drawn with `random.Random(20261202)` from the 922 A judgments that are scored (the ones E took are not in the pool), and are listed by annotation ID. A row flagged `full text differs` has a numbered criterion that is not, in full, its own text; one flagged `also contains numbered criteria` has other whole numbered criteria of its call inside its text.

### Annotation 0

- call `sigir-20141__NCT01397994__inc`, matched to numbered criterion 0

The criterion text:

> Patients of chronic stable angina with abnormal Exercise Myocardial Perfusion Spect Scan with reversible and partially reversible ischemic changes\.

Numbered criterion 0:

> Patients of chronic stable angina with abnormal Exercise Myocardial Perfusion Spect Scan with reversible and partially reversible ischemic changes\.

answer 0: agree

### Annotation 8

- call `sigir-20141__NCT01397994__exc`, matched to numbered criterion 3

The criterion text:

> Unstable angina

Numbered criterion 3:

> Unstable angina

answer 8: agree

### Annotation 11

- call `sigir-20141__NCT01397994__exc`, matched to numbered criterion 6

The criterion text:

> Cardiac arrhythmias or II or III degree AV block

Numbered criterion 6:

> Cardiac arrhythmias or II or III degree AV block

answer 11: agree

### Annotation 36

- call `sigir-20142__NCT02618655__exc`, matched to numbered criterion 2

The criterion text:

> patients leave with automatic discharge

Numbered criterion 2:

> patients leave with automatic discharge

answer 36: agree

### Annotation 69

- call `sigir-20144__NCT00841789__inc`, matched to numbered criterion 1

The criterion text:

> Provision of Parental Consent

Numbered criterion 1:

> Provision of Parental Consent

answer 69: agree

### Annotation 74

- call `sigir-20144__NCT00841789__exc`, matched to numbered criterion 3

The criterion text:

> Hemoglobin\, hematocrit\, or red blood cell count outside 30\% of the upper or lower limits of normal for the Lab

Numbered criterion 3:

> Hemoglobin\, hematocrit\, or red blood cell count outside 30\% of the upper or lower limits of normal for the Lab

answer 74: agree

### Annotation 77

- call `sigir-20144__NCT00841789__exc`, matched to numbered criterion 6

The criterion text:

> Subjects who have known hypersensitivity to Enbrel or any of its components or who is known to have antibodies to etanercept

Numbered criterion 6:

> Subjects who have known hypersensitivity to Enbrel or any of its components or who is known to have antibodies to etanercept

answer 77: agree

### Annotation 81

- call `sigir-20144__NCT00841789__exc`, matched to numbered criterion 10

The criterion text:

> Active severe infections within 4 weeks before screening visit\, or between the screening and baseline visits\.

Numbered criterion 10:

> Active severe infections within 4 weeks before screening visit\, or between the screening and baseline visits\.

answer 81: agree

### Annotation 107

- call `sigir-20146__NCT02512159__inc`, matched to numbered criterion 4

The criterion text:

> Patients with comorbidities associated as Diabetes Mellitus \, Hypertension\, stroke\, heart disease\, nephropathy\, venous insufficiency and arterial insufficiency\, etc\.

Numbered criterion 4:

> Patients with comorbidities associated as Diabetes Mellitus \, Hypertension\, stroke\, heart disease\, nephropathy\, venous insufficiency and arterial insufficiency\, etc\.

answer 107: agree

### Annotation 119

- call `sigir-20146__NCT00015626__inc`, matched to numbered criterion 1

The criterion text:

> And\/or presence of complications of insulin resistance such as acanthosis nigricans\, dyslipidemia\, elevated blood pressure\, hyperandrogenism

Numbered criterion 1:

> And\/or presence of complications of insulin resistance such as acanthosis nigricans\, dyslipidemia\, elevated blood pressure\, hyperandrogenism

answer 119: agree

### Annotation 121

- call `sigir-20146__NCT00015626__inc`, matched to numbered criterion 3

The criterion text:

> Family history of type II diabetes\.

Numbered criterion 3:

> Family history of type II diabetes\.

answer 121: agree

### Annotation 131

- call `sigir-20147__NCT00845988__exc`, matched to numbered criterion 1

The criterion text:

> history of neurological and medical illness

Numbered criterion 1:

> history of neurological and medical illness

answer 131: agree

### Annotation 149

- call `sigir-20148__NCT01519271__exc`, matched to numbered criterion 4

The criterion text:

> Taking certain types of medications may be an

Numbered criterion 4:

> Taking certain types of medications may be an

answer 149: agree

### Annotation 152

- call `sigir-20148__NCT01628315__exc`, matched to numbered criterion 0

The criterion text:

> MRI images unable to be processed

Numbered criterion 0:

> MRI images unable to be processed

answer 152: agree

### Annotation 172

- call `sigir-201410__NCT02097186__exc`, matched to numbered criterion 7

The criterion text:

> Patients with severe respiratory disease \(for the trial\, defined as patients requiring home oxygen therapy\)

Numbered criterion 7:

> Patients with severe respiratory disease \(for the trial\, defined as patients requiring home oxygen therapy\)

answer 172: agree

### Annotation 173

- call `sigir-201410__NCT02097186__exc`, matched to numbered criterion 8

The criterion text:

> Patients previously enrolled in the trial representing for a further procedure

Numbered criterion 8:

> Patients previously enrolled in the trial representing for a further procedure

answer 173: agree

### Annotation 177

- call `sigir-201410__NCT02264964__inc`, matched to numbered criterion 2

The criterion text:

> Maintenance hemodialysis after central vena catheterization\.

Numbered criterion 2:

> Maintenance hemodialysis after central vena catheterization\.

answer 177: agree

### Annotation 182

- call `sigir-201410__NCT02264964__exc`, matched to numbered criterion 3

The criterion text:

> Advanced cancer patients\.

Numbered criterion 3:

> Advanced cancer patients\.

answer 182: agree

### Annotation 189

- call `sigir-201411__NCT01526382__inc`, matched to numbered criterion 5

The criterion text:

> at least 1 of 3 signs of hypoperfusion \(urine output \< 0\.5mL\/kg of body weight per hour for 1 hour or more\; neurologic dysfunction defined by confusion\, psychosis\, or a Glasgow coma scale score of ≤ 6\; plasma lactate higher than the upper limit of the normal value\)\.

Numbered criterion 5:

> at least 1 of 3 signs of hypoperfusion \(urine output \< 0\.5mL\/kg of body weight per hour for 1 hour or more\; neurologic dysfunction defined by confusion\, psychosis\, or a Glasgow coma scale score of ≤ 6\; plasma lactate higher than the upper limit of the normal value\)\.

answer 189: agree

### Annotation 196

- call `sigir-201411__NCT01723137__exc`, matched to numbered criterion 0

The criterion text:

> Less than 18 years of age

Numbered criterion 0:

> Less than 18 years of age

answer 196: agree

### Annotation 205

- call `sigir-201412__NCT01551498__exc`, matched to numbered criterion 0

The criterion text:

> having evidence of end\-stage thyroiditis

Numbered criterion 0:

> having evidence of end\-stage thyroiditis

answer 205: agree

### Annotation 225

- call `sigir-201414__NCT01624545__exc`, matched to numbered criterion 1

The criterion text:

> Foreseeable difficulties in follow\-up due to geographic reasons \(e\.g\. patients living abroad\)

Numbered criterion 1:

> Foreseeable difficulties in follow\-up due to geographic reasons \(e\.g\. patients living abroad\)

answer 225: agree

### Annotation 230

- call `sigir-201414__NCT01869855__inc`, matched to numbered criterion 0

The criterion text:

> Patient at least 18 years of age presenting with a symptomatic chronic subdural hematoma

Numbered criterion 0:

> Patient at least 18 years of age presenting with a symptomatic chronic subdural hematoma

answer 230: agree

### Annotation 232

- call `sigir-201414__NCT01869855__exc`, matched to numbered criterion 0

The criterion text:

> The surgeon decides based on intraoperative conditions to perform a craniotomy \(e\.g\. acute hematoma indicating a craniotomy\)

Numbered criterion 0:

> The surgeon decides based on intraoperative conditions to perform a craniotomy \(e\.g\. acute hematoma indicating a craniotomy\)

answer 232: agree

### Annotation 249

- call `sigir-201415__NCT00180739__inc`, matched to numbered criterion 8

The criterion text:

> 7\. Tumor\(s\) are clearly visible on non\-contrast MRI\.

Numbered criterion 8:

> 7\. Tumor\(s\) are clearly visible on non\-contrast MRI\.

answer 249: agree

### Annotation 254

- call `sigir-201415__NCT00180739__exc`, matched to numbered criterion 3

The criterion text:

> 4\. Patients with fibroid that is more than 50\% sub\-mucosal or with hysteroscopically resectable

Numbered criterion 3:

> 4\. Patients with fibroid that is more than 50\% sub\-mucosal or with hysteroscopically resectable

answer 254: agree

### Annotation 266

- call `sigir-201415__NCT00180739__exc`, matched to numbered criterion 15

The criterion text:

> 16\. Patient weight \>110 kg

Numbered criterion 15:

> 16\. Patient weight \>110 kg

answer 266: agree

### Annotation 267

- call `sigir-201415__NCT00180739__exc`, matched to numbered criterion 16

The criterion text:

> 17\. Subject with extensive abdominal scarring in an area of the abdomen directly anterior to the treatment area\.

Numbered criterion 16:

> 17\. Subject with extensive abdominal scarring in an area of the abdomen directly anterior to the treatment area\.

answer 267: agree

### Annotation 293

- call `sigir-201416__NCT02238756__exc`, matched to numbered criterion 15

The criterion text:

> History of any life\-threatening anaphylactic reactions

Numbered criterion 15:

> History of any life\-threatening anaphylactic reactions

answer 293: agree

### Annotation 307

- call `sigir-201417__NCT01745731__inc`, matched to numbered criterion 8; flag: full text differs; flag: also contains numbered criteria 9, 10, 11, 12, 13

The criterion text:

> Patient selection should be cautious\, covering basically 5 types of liver damage which must be submitted prior to liver volumetry\: Metastatic Disease subsidiary right hepatectomy extended to segment IV Metastatic Disease subsidiary right hepatectomy with suspected diseased liver \(neoadjuvant chemotherapy\) \(in cases of doubt may be used liver function test indocyanine green\) Bilobar liver metastases with multiple nodules in the right lobe and more than 3 nodules greater than 30 mm in the left hepatic lobe \(LHI\) will perform lumpectomies the LHI \+ right portal branch ligation \(or postoperative percutaneous embolization\) in order to make right hepatectomy 4\-6 weeks \(two stage surgery\) Subsidiary Hepatocarcinoma extended right hepatectomy Liver Injury benign \/ malignant \(Hemangiomas\, hydatid cysts or liver tumors \/ primary bile hepatoblastoma\)\, which by extension threatens the viability of the remaining liver tissue\.

Numbered criterion 8:

> Patient selection should be cautious\, covering basically 5 types of liver damage which must be submitted prior to liver volumetry\:

answer 307: exclude: spans criterion 8 and the criteria under it (9 to 13), which the model answers one by one; no one answer stands for this judgment

### Annotation 314

- call `sigir-201417__NCT01745731__exc`, matched to numbered criterion 5

The criterion text:

> Adjunctive therapy including hyperbaric oxygen\, vasoactive substances\, agents or angiogenesis inhibitors against Cox\-II\.

Numbered criterion 5:

> Adjunctive therapy including hyperbaric oxygen\, vasoactive substances\, agents or angiogenesis inhibitors against Cox\-II\.

answer 314: agree

### Annotation 317

- call `sigir-201417__NCT01745731__exc`, matched to numbered criterion 8

The criterion text:

> Proliferative retinopathy\.

Numbered criterion 8:

> Proliferative retinopathy\.

answer 317: agree

### Annotation 318

- call `sigir-201417__NCT01745731__exc`, matched to numbered criterion 9

The criterion text:

> Concomitant disease that reduces life expectancy to less than a year\.

Numbered criterion 9:

> Concomitant disease that reduces life expectancy to less than a year\.

answer 318: agree

### Annotation 319

- call `sigir-201417__NCT01745731__exc`, matched to numbered criterion 10

The criterion text:

> Difficulty in monitoring\.

Numbered criterion 10:

> Difficulty in monitoring\.

answer 319: agree

### Annotation 330

- call `sigir-201418__NCT01260883__exc`, matched to numbered criterion 2

The criterion text:

> Gastrointestinal bleeding history

Numbered criterion 2:

> Gastrointestinal bleeding history

answer 330: agree

### Annotation 343

- call `sigir-201419__NCT00256529__exc`, matched to numbered criterion 1

The criterion text:

> Inability to provide informed consent

Numbered criterion 1:

> Inability to provide informed consent

answer 343: agree

### Annotation 350

- call `sigir-201419__NCT02509286__inc`, matched to numbered criterion 5

The criterion text:

> Adequate cardiac function \( Patients with a cardiac history \(e\.g\. myocardial infarction\, heart failure\, coronary artery disease\) should have a cardiology review\)

Numbered criterion 5:

> Adequate cardiac function \( Patients with a cardiac history \(e\.g\. myocardial infarction\, heart failure\, coronary artery disease\) should have a cardiology review\)

answer 350: agree

### Annotation 352

- call `sigir-201419__NCT02509286__inc`, matched to numbered criterion 7

The criterion text:

> Adequate respiratory function\. Symptomatic Patients should have pulmonary function tests with FEV1 \>65\% of predicted\)

Numbered criterion 7:

> Adequate respiratory function\. Symptomatic Patients should have pulmonary function tests with FEV1 \>65\% of predicted\)

answer 352: agree

### Annotation 353

- call `sigir-201419__NCT02509286__inc`, matched to numbered criterion 8

The criterion text:

> Adequate renal function \(GFR \>60ml\/min\)

Numbered criterion 8:

> Adequate renal function \(GFR \>60ml\/min\)

answer 353: agree

### Annotation 366

- call `sigir-201420__NCT02255487__inc`, matched to numbered criterion 2; flag: full text differs

The criterion text:

> Has experienced abdominal trauma\, blunt or penetrating\, requiring open abdominal laparotomy with primary closure

Numbered criterion 2:

> Has experienced abdominal trauma\, blunt or penetrating\, requiring open abdominal laparotomy with primary closure or

answer 366: agree

### Annotation 373

- call `sigir-201420__NCT02255487__exc`, matched to numbered criterion 5

The criterion text:

> Abdominal incision created prior to operating room \(i\.e\. incision made in trauma bay to cross clamp the aorta\)

Numbered criterion 5:

> Abdominal incision created prior to operating room \(i\.e\. incision made in trauma bay to cross clamp the aorta\)

answer 373: agree

### Annotation 377

- call `sigir-201420__NCT01594385__inc`, matched to numbered criterion 2

The criterion text:

> Life expectancy longer than 48 hours

Numbered criterion 2:

> Life expectancy longer than 48 hours

answer 377: agree

### Annotation 394

- call `sigir-201421__NCT00997100__exc`, matched to numbered criterion 6

The criterion text:

> B\-cell depletion therapy \(such as treatment with Rituximab\) within 12 months prior to the first dose of study medication\.

Numbered criterion 6:

> B\-cell depletion therapy \(such as treatment with Rituximab\) within 12 months prior to the first dose of study medication\.

answer 394: agree

### Annotation 400

- call `sigir-201421__NCT00997100__exc`, matched to numbered criterion 12

The criterion text:

> History of\, or current\, ischemic CNS disease\.

Numbered criterion 12:

> History of\, or current\, ischemic CNS disease\.

answer 400: agree

### Annotation 422

- call `sigir-201422__NCT00236912__inc`, matched to numbered criterion 2

The criterion text:

> If female\, using birth control

Numbered criterion 2:

> If female\, using birth control

answer 422: agree

### Annotation 427

- call `sigir-201422__NCT00236912__exc`, matched to numbered criterion 4

The criterion text:

> HIV positive with current or past CD4 count \< 200\/mm\^3

Numbered criterion 4:

> HIV positive with current or past CD4 count \< 200\/mm\^3

answer 427: agree

### Annotation 428

- call `sigir-201422__NCT00236912__exc`, matched to numbered criterion 5

The criterion text:

> Low platelet count \(bleeds easily\)

Numbered criterion 5:

> Low platelet count \(bleeds easily\)

answer 428: agree

### Annotation 433

- call `sigir-201423__NCT02219360__exc`, matched to numbered criterion 0

The criterion text:

> The first diagnosis which caused hospitalization is not acute exacerbation of chronic obstructive pulmonary disease

Numbered criterion 0:

> The first diagnosis which caused hospitalization is not acute exacerbation of chronic obstructive pulmonary disease

answer 433: agree

### Annotation 434

- call `sigir-201423__NCT02219360__exc`, matched to numbered criterion 1

The criterion text:

> Chest radiography shows congestive heart failure

Numbered criterion 1:

> Chest radiography shows congestive heart failure

answer 434: agree

### Annotation 447

- call `sigir-201423__NCT00170222__exc`, matched to numbered criterion 7

The criterion text:

> Other disease likely to require antibiotic therapy\.

Numbered criterion 7:

> Other disease likely to require antibiotic therapy\.

answer 447: agree

### Annotation 466

- call `sigir-201425__NCT00282269__exc`, matched to numbered criterion 3

The criterion text:

> have proven cervical spinal cord injury

Numbered criterion 3:

> have proven cervical spinal cord injury

answer 466: agree

### Annotation 480

- call `sigir-201425__NCT02378311__exc`, matched to numbered criterion 5

The criterion text:

> If an eligible patient dies during their admission\, they will be withdrawn from further involvement in the study and the family will not be contacted

Numbered criterion 5:

> If an eligible patient dies during their admission\, they will be withdrawn from further involvement in the study and the family will not be contacted

answer 480: agree

### Annotation 482

- call `sigir-201426__NCT00373048__inc`, matched to numbered criterion 1

The criterion text:

> Males and non pregnant adults between 18 and 50 years old\.

Numbered criterion 1:

> Males and non pregnant adults between 18 and 50 years old\.

answer 482: agree

### Annotation 483

- call `sigir-201426__NCT00373048__inc`, matched to numbered criterion 2

The criterion text:

> Having a CD4 cell count of least 350 perµL at enrolment

Numbered criterion 2:

> Having a CD4 cell count of least 350 perµL at enrolment

answer 483: agree

### Annotation 496

- call `sigir-201426__NCT00497471__exc`, matched to numbered criterion 3

The criterion text:

> Clinical signs of cerebral asphyxia

Numbered criterion 3:

> Clinical signs of cerebral asphyxia

answer 496: agree

### Annotation 508

- call `sigir-201427__NCT01187901__exc`, matched to numbered criterion 1

The criterion text:

> Malignancies within the past 3 years except for adequately treated carcinoma of the cervix or basal or squamous cell carcinomas of the skins\.

Numbered criterion 1:

> Malignancies within the past 3 years except for adequately treated carcinoma of the cervix or basal or squamous cell carcinomas of the skins\.

answer 508: agree

### Annotation 515

- call `sigir-201427__NCT01713881__inc`, matched to numbered criterion 0

The criterion text:

> Any adenoma found on screening\/surveillance colonoscopy \(ICD9\-211\.3\, Procedure code 45385 or 45380\)

Numbered criterion 0:

> Any adenoma found on screening\/surveillance colonoscopy \(ICD9\-211\.3\, Procedure code 45385 or 45380\)

answer 515: agree

### Annotation 521

- call `sigir-201429__NCT01978834__exc`, matched to numbered criterion 0

The criterion text:

> Those who have opted out of being contacted for research on their general Park Nicollet clinic consent will not be recruited by mail

Numbered criterion 0:

> Those who have opted out of being contacted for research on their general Park Nicollet clinic consent will not be recruited by mail

answer 521: agree

### Annotation 522

- call `sigir-201429__NCT01978834__exc`, matched to numbered criterion 1

The criterion text:

> Inability to sign consent form due to cognitive impairment\. Those with dementia \(ICD\-9 diagnosis codes 331\.0\, 294\.1\, 294\.10\, 294\.11\, or 294\.8\) will excluded from mailed recruitment

Numbered criterion 1:

> Inability to sign consent form due to cognitive impairment\. Those with dementia \(ICD\-9 diagnosis codes 331\.0\, 294\.1\, 294\.10\, 294\.11\, or 294\.8\) will excluded from mailed recruitment

answer 522: agree

### Annotation 524

- call `sigir-201429__NCT01978834__exc`, matched to numbered criterion 3

The criterion text:

> Open leg or arm wounds at sites where ultrasound measurements are supposed to be taken\, precluding such measurements

Numbered criterion 3:

> Open leg or arm wounds at sites where ultrasound measurements are supposed to be taken\, precluding such measurements

answer 524: agree

### Annotation 528

- call `sigir-201429__NCT00703417__inc`, matched to numbered criterion 3

The criterion text:

> Able to move without walkers and without a history of long periods \(\>3 months\) of inactivity

Numbered criterion 3:

> Able to move without walkers and without a history of long periods \(\>3 months\) of inactivity

answer 528: agree

### Annotation 529

- call `sigir-201429__NCT00703417__inc`, matched to numbered criterion 4

The criterion text:

> Fractures of the proximal humerus and femur as well as the ankle and foot should have occurred after the onset of diabetes and should have been caused by a low energy trauma such as falling from standing height\. All fractures will be verified by radiographs\.

Numbered criterion 4:

> Fractures of the proximal humerus and femur as well as the ankle and foot should have occurred after the onset of diabetes and should have been caused by a low energy trauma such as falling from standing height\. All fractures will be verified by radiographs\.

answer 529: agree

### Annotation 554

- call `sigir-201430__NCT00721006__inc`, matched to numbered criterion 1

The criterion text:

> Limb ischemia with ABI of \< 0\.7 in the index lower extremity in two consecutive examinations done at least 1 week apart\.

Numbered criterion 1:

> Limb ischemia with ABI of \< 0\.7 in the index lower extremity in two consecutive examinations done at least 1 week apart\.

answer 554: agree

### Annotation 562

- call `sigir-201430__NCT00721006__exc`, matched to numbered criterion 4

The criterion text:

> Any illness\, which might affect the patient\'s survival after enrollment in the protocol\.

Numbered criterion 4:

> Any illness\, which might affect the patient\'s survival after enrollment in the protocol\.

answer 562: agree

### Annotation 588

- call `sigir-20151__NCT00843063__exc`, matched to numbered criterion 0

The criterion text:

> concurrent erosive or ulcerative esophagitis

Numbered criterion 0:

> concurrent erosive or ulcerative esophagitis

answer 588: agree

### Annotation 592

- call `sigir-20151__NCT00843063__exc`, matched to numbered criterion 4

The criterion text:

> renal failure with estimated creatinine clearance less than 10 ml \/ min

Numbered criterion 4:

> renal failure with estimated creatinine clearance less than 10 ml \/ min

answer 592: agree

### Annotation 595

- call `sigir-20151__NCT00843063__exc`, matched to numbered criterion 7

The criterion text:

> pregnancy\, lactation\, child\-bearing potential in the absence of contraception

Numbered criterion 7:

> pregnancy\, lactation\, child\-bearing potential in the absence of contraception

answer 595: agree

### Annotation 602

- call `sigir-20152__NCT02532452__inc`, matched to numbered criterion 3

The criterion text:

> Clinical status must allow tapering of steroids to \< 0\.5mg\/kg prednisone or other steroid equivalent

Numbered criterion 3:

> Clinical status must allow tapering of steroids to \< 0\.5mg\/kg prednisone or other steroid equivalent

answer 602: agree

### Annotation 603

- call `sigir-20152__NCT02532452__inc`, matched to numbered criterion 4

The criterion text:

> Must be able to receive CTL infusion in Cincinnati

Numbered criterion 4:

> Must be able to receive CTL infusion in Cincinnati

answer 603: agree

### Annotation 611

- call `sigir-20152__NCT00034437__inc`, matched to numbered criterion 2

The criterion text:

> Informed consent given

Numbered criterion 2:

> Informed consent given

answer 611: agree

### Annotation 615

- call `sigir-20152__NCT00034437__exc`, matched to numbered criterion 3

The criterion text:

> Diagnosis of HIV infection

Numbered criterion 3:

> Diagnosis of HIV infection

answer 615: agree

### Annotation 619

- call `sigir-20153__NCT01326507__inc`, matched to numbered criterion 0

The criterion text:

> patients with acute pulmonary embolism diagnosed in the emergency departement

Numbered criterion 0:

> patients with acute pulmonary embolism diagnosed in the emergency departement

answer 619: agree

### Annotation 627

- call `sigir-20153__NCT01139632__inc`, matched to numbered criterion 2

The criterion text:

> Able to provide written informed consent\.

Numbered criterion 2:

> Able to provide written informed consent\.

answer 627: agree

### Annotation 669

- call `sigir-20157__NCT01632319__exc`, matched to numbered criterion 5; flag: full text differs

The criterion text:

> Discontinued an antidepressant medication less than 1 month ago

Numbered criterion 5:

> Discontinued an antidepressant medication less than 1 month ago\.

answer 669: agree

### Annotation 677

- call `sigir-20157__NCT02633449__exc`, matched to numbered criterion 5

The criterion text:

> treatment with electroconvulsive therapy \(lifetime\)

Numbered criterion 5:

> treatment with electroconvulsive therapy \(lifetime\)

answer 677: agree

### Annotation 710

- call `sigir-201510__NCT01377519__inc`, matched to numbered criterion 2

The criterion text:

> Symptomatic fibroids

Numbered criterion 2:

> Symptomatic fibroids

answer 710: agree

### Annotation 721

- call `sigir-201511__NCT01862510__inc`, matched to numbered criterion 0

The criterion text:

> Patients with the diagnosis of hypothyroidism that require thyroid replacement therapy\.

Numbered criterion 0:

> Patients with the diagnosis of hypothyroidism that require thyroid replacement therapy\.

answer 721: agree

### Annotation 738

- call `sigir-201512__NCT02467309__exc`, matched to numbered criterion 4

The criterion text:

> Patients with tuberculosis

Numbered criterion 4:

> Patients with tuberculosis

answer 738: agree

### Annotation 747

- call `sigir-201513__NCT01255670__exc`, matched to numbered criterion 0

The criterion text:

> allergy to penicillin

Numbered criterion 0:

> allergy to penicillin

answer 747: agree

### Annotation 749

- call `sigir-201513__NCT01255670__exc`, matched to numbered criterion 2

The criterion text:

> use of metronidazole in preceding one month

Numbered criterion 2:

> use of metronidazole in preceding one month

answer 749: agree

### Annotation 751

- call `sigir-201513__NCT01255670__exc`, matched to numbered criterion 4

The criterion text:

> breast\-feeding

Numbered criterion 4:

> breast\-feeding

answer 751: agree

### Annotation 761

- call `sigir-201513__NCT00315042__inc`, matched to numbered criterion 2

The criterion text:

> A positive result from a rapid detection throat swab test for Group A streptococcal antigen and submission of a throat swab specimen for bacterial culture\, identification\, and antibiotic\-susceptibility testing\; and

Numbered criterion 2:

> A positive result from a rapid detection throat swab test for Group A streptococcal antigen and submission of a throat swab specimen for bacterial culture\, identification\, and antibiotic\-susceptibility testing\; and

answer 761: agree

### Annotation 762

- call `sigir-201513__NCT00315042__inc`, matched to numbered criterion 3

The criterion text:

> A sore and scratchy throat and\/or pain on swallowing \(odynophagia\) together with at least 2 of the following clinical signs\:

Numbered criterion 3:

> A sore and scratchy throat and\/or pain on swallowing \(odynophagia\) together with at least 2 of the following clinical signs\:

answer 762: agree

### Annotation 775

- call `sigir-201513__NCT00315042__exc`, matched to numbered criterion 8

The criterion text:

> Known impaired renal function\, as shown by creatinine clearance ≤25 mL\/min

Numbered criterion 8:

> Known impaired renal function\, as shown by creatinine clearance ≤25 mL\/min

answer 775: agree

### Annotation 800

- call `sigir-201515__NCT00932425__inc`, matched to numbered criterion 2

The criterion text:

> Onset of stroke or TIA symptoms within the previous 60 days

Numbered criterion 2:

> Onset of stroke or TIA symptoms within the previous 60 days

answer 800: agree

### Annotation 803

- call `sigir-201515__NCT00932425__exc`, matched to numbered criterion 2

The criterion text:

> Source found by echocardiography \(TEE not required\)

Numbered criterion 2:

> Source found by echocardiography \(TEE not required\)

answer 803: agree

### Annotation 814

- call `sigir-201515__NCT01550588__exc`, matched to numbered criterion 1

The criterion text:

> Subjects with intracardiac thrombus or tumor\, dilated cardiomyopathy\, prosthetic heart valve or mitral stenosis\, endocarditis

Numbered criterion 1:

> Subjects with intracardiac thrombus or tumor\, dilated cardiomyopathy\, prosthetic heart valve or mitral stenosis\, endocarditis

answer 814: agree

### Annotation 816

- call `sigir-201515__NCT01550588__exc`, matched to numbered criterion 3

The criterion text:

> Subjects who have an acute or recent \(within 6 months\) myocardial infarction or unstable angina

Numbered criterion 3:

> Subjects who have an acute or recent \(within 6 months\) myocardial infarction or unstable angina

answer 816: agree

### Annotation 866

- call `sigir-201517__NCT01446198__inc`, matched to numbered criterion 0

The criterion text:

> the sample had an aliquot with a valid positive or negative APTIMA HPV Assay TIGRIS System result \(from testing under protocol 2007HPVASCUS30\)

Numbered criterion 0:

> the sample had an aliquot with a valid positive or negative APTIMA HPV Assay TIGRIS System result \(from testing under protocol 2007HPVASCUS30\)

answer 866: agree

### Annotation 884

- call `sigir-201519__NCT00806091__inc`, matched to numbered criterion 0

The criterion text:

> COPD\, smoker

Numbered criterion 0:

> COPD\, smoker

answer 884: agree

### Annotation 891

- call `sigir-201520__NCT00182832__exc`, matched to numbered criterion 0

The criterion text:

> Previously enrolled in the study during prior hospitalization \(for multiple admissions\; only data from the first admission will be used\)

Numbered criterion 0:

> Previously enrolled in the study during prior hospitalization \(for multiple admissions\; only data from the first admission will be used\)

answer 891: agree

### Annotation 910

- call `sigir-201521__NCT02105714__exc`, matched to numbered criterion 0

The criterion text:

> Individuals in need of immediate intensive or surgical care\.

Numbered criterion 0:

> Individuals in need of immediate intensive or surgical care\.

answer 910: agree

### Annotation 960

- call `sigir-201523__NCT00084240__inc`, matched to numbered criterion 2

The criterion text:

> Positive rapid diagnostic test \(Binax NOW ICT\) for P\. falciparum

Numbered criterion 2:

> Positive rapid diagnostic test \(Binax NOW ICT\) for P\. falciparum

answer 960: agree

### Annotation 962

- call `sigir-201523__NCT00084240__exc`, matched to numbered criterion 0

The criterion text:

> Severe or complicated malaria including subjects with any of the following\: a\.\) Impaired consciousness\, seizures or abnormal neurologic exam b\.\) Jaundice c\.\) Respiratory distress d\.\) Persistent vomiting e\.\) Hematuria\, as reported by the patient f\.\) Parasite density \> 100\,000 parasites\/mL g\.\) Presence of non\-falciparum species on microscopy

Numbered criterion 0:

> Severe or complicated malaria including subjects with any of the following\: a\.\) Impaired consciousness\, seizures or abnormal neurologic exam b\.\) Jaundice c\.\) Respiratory distress d\.\) Persistent vomiting e\.\) Hematuria\, as reported by the patient f\.\) Parasite density \> 100\,000 parasites\/mL g\.\) Presence of non\-falciparum species on microscopy

answer 962: agree

### Annotation 967

- call `sigir-201523__NCT00084240__exc`, matched to numbered criterion 5

The criterion text:

> History of treatment with any antimalarial drug \(chloroquine\, quinine\, mefloquine\, Malarone\, SP\, artemisinin compounds\) or antibacterial with known antimalarial activity \(macrolides\, doxycycline\, clindamycin\) within 2 weeks prior to enrollment into the study

Numbered criterion 5:

> History of treatment with any antimalarial drug \(chloroquine\, quinine\, mefloquine\, Malarone\, SP\, artemisinin compounds\) or antibacterial with known antimalarial activity \(macrolides\, doxycycline\, clindamycin\) within 2 weeks prior to enrollment into the study

answer 967: agree

### Annotation 990

- call `sigir-201524__NCT00540072__inc`, matched to numbered criterion 1; flag: full text differs

The criterion text:

> Adults\, 18 years of age or older of either gender and of any race weighing up to 150 kg\.

Numbered criterion 1:

> Adults\, 18 years of age or older of either gender and of any race weighing up to 150 kg\. Female patients of childbearing potential MUST be nonpregnant \(confirmed by negative serum pregnancy test\)\, nonlactating\, and must be willing to practice reliable birth control measures during and for at least 30 days after treatment with study drug\(s\)\.

answer 990: agree

### Annotation 991

- call `sigir-201524__NCT00540072__inc`, matched to numbered criterion 2

The criterion text:

> Have a new pulmonary infiltrate on chest radiograph\.

Numbered criterion 2:

> Have a new pulmonary infiltrate on chest radiograph\.

answer 991: agree

### Annotation 997

- call `sigir-201524__NCT00540072__exc`, matched to numbered criterion 0

The criterion text:

> Patients with Grade V pneumonia \(based on Fine Score\; Attachment 8\)\.

Numbered criterion 0:

> Patients with Grade V pneumonia \(based on Fine Score\; Attachment 8\)\.

answer 997: agree

### Annotation 1001

- call `sigir-201524__NCT00540072__exc`, matched to numbered criterion 8

The criterion text:

> Clinical evidence of bacterial meningitis \(based on lumbar puncture results\)\.

Numbered criterion 8:

> Clinical evidence of bacterial meningitis \(based on lumbar puncture results\)\.

answer 1001: agree

### Annotation 1005

- call `sigir-201524__NCT00540072__exc`, matched to numbered criterion 12

The criterion text:

> Inability to tolerate ceftriaxone or history of allergy to beta\-lactam antibiotics \(history of rash alone will not exclude a patient\)\.

Numbered criterion 12:

> Inability to tolerate ceftriaxone or history of allergy to beta\-lactam antibiotics \(history of rash alone will not exclude a patient\)\.

answer 1005: agree

## The rest of A, flagged by code (30 rows)

§7.3 checks all of A, code first. These are every A row outside the sample whose full text differs from its numbered criterion, or whose first 60 characters a criterion of the other kind shares. Each is proposed as matched, as rule A placed it: `agree` keeps the match, or answer `match <n>` or `exclude` with a reason. The call's numbered criteria are listed in full because a row that holds other criteria is judged against all of them.

### `sigir-201410__NCT02097186__exc`

The trial's exclusion criteria, numbered as the model sees them (10):

> 0: Pregnancy
>
> 1: Significant upper limb peripheral arterial disease
>
> 2: Previous history of upper limb deep vein thrombosis
>
> 3 **[proposed]**: Patients on glibenclamide or nicorandil \(these medications may interfere with RIPC\) Patients with an estimated pre\-operative glomerular filtration rate \< 30mls\/min\/1\.73m2
>
> 4: Patients with a known history of myocarditis\, pericarditis or amyloidosis
>
> 5 **[proposed]**: Patients with an estimated pre\-operative glomerular filtration rate \< 30mls\/min\/1\.73m2\.
>
> 6: Patients with severe hepatic disease defined as an international normalised ratio \>2 in the absence of systemic anticoagulation
>
> 7: Patients with severe respiratory disease \(for the trial\, defined as patients requiring home oxygen therapy\)
>
> 8: Patients previously enrolled in the trial representing for a further procedure
>
> 9: Patients with previous axillary surgery

#### Annotation 168

- patient `sigir-201410`, trial `NCT02097186`, exclusion
- rule A; proposal: match 3
- flags: full text differs

The criterion text:

> Patients on glibenclamide or nicorandil \(these medications may interfere with RIPC\)

answer 168: agree

#### Annotation 169

- patient `sigir-201410`, trial `NCT02097186`, exclusion
- rule A; proposal: match 5
- flags: full text differs

The criterion text:

> Patients with an estimated pre\-operative glomerular filtration rate \< 30mls\/min\/1\.73m2

answer 169: agree

### `sigir-201415__NCT00180739__inc`

The trial's inclusion criteria, numbered as the model sees them (10):

> 0 **[proposed]**: 1\. Subject with uterine fibroids\, who desire pregnancy within 12 months and has the one of the following criteria\: Women 20\-40 age\. Women age \< 46 years old who plan to have egg donation\. Women above 38 should test for normal ovarian function as judged by endocrinological evaluation\.
>
> 1: If the couple has failed to conceive for more that 1 year\, the woman should test for normal ovarian function as judged by endocrinological evaluation\, and the male must have adequate sperm test\.
>
> 2: Women undergoing fertility treatment or plan to have sperm donation\.
>
> 3: 2\. Use or non use of non\-steroidal treatments for excessive vaginal bleeding such as antifibrinolytic agents \(e\.g\. Tranexamic acid\) or non\-steroidal anti\-inflammatory drugs \(e\.g\. Mefanamic Acid\) has been maintained for the three months prior to the planned date of the study procedure and the patient has agreed to maintain this use or non\-use through the 6\-month follow\-up period\.
>
> 4: 3\. Clinically normal PAP smear within timing of National Guidelines in the country of the clinical site\.
>
> 5: 4\. Able and willing to give consent and able to attend all study visits
>
> 6: 5\. Able to communicate sensations during the MRgFUS procedure
>
> 7: 6\. Having uterine fibroids that are device accessible \(i\.e\.\, positioned in the uterus such that they can be accessed without being shielded by bowel or bone\)\.
>
> 8: 7\. Tumor\(s\) are clearly visible on non\-contrast MRI\.
>
> 9: 8\. Largest fibroid 8 cm in diameter or 12 cm if receiving GnRH

#### Annotation 243

- patient `sigir-201415`, trial `NCT00180739`, inclusion
- rule A; proposal: match 0
- flags: full text differs; also contains numbered criteria 1, 2

The criterion text:

> 1\. Subject with uterine fibroids\, who desire pregnancy within 12 months and has the one of the following criteria\: Women 20\-40 age\. Women age \< 46 years old who plan to have egg donation\. Women above 38 should test for normal ovarian function as judged by endocrinological evaluation\. If the couple has failed to conceive for more that 1 year\, the woman should test for normal ovarian function as judged by endocrinological evaluation\, and the male must have adequate sperm test\. Women undergoing fertility treatment or plan to have sperm donation\.

answer 243: exclude: spans criterion 0 and the criteria under it (1 and 2), which the model answers one by one; no one answer stands for this judgment

### `sigir-201421__NCT00997100__inc`

The trial's inclusion criteria, numbered as the model sees them (12):

> 0: Age \> 18 years at the time of signing the informed consent form
>
> 1: Fulfil at least 4 criteria for SLE as defined by the American College of Rheumatology \(ACR\)
>
> 2 **[proposed]**: Present with active SLE disease with at least one of the following symptoms\:
>
> 3: i\) Arthritis \- \> 2 joints with pain and signs of inflammation \(i\.e\. tenderness\, swelling\, or effusion\) ii\) Inflammatory\-type skin rash iii\) Oral ulcers
>
> 4: Laboratory values as follows
>
> 5: Hemoglobin ≥ 100 g\/L
>
> 6: Absolute neutrophil count ≥ 1\.0 x 109\/L
>
> 7: Total bilirubin ≤ 1\.5 x upper limit of normal \(ULN\)
>
> 8: AST \(SGOT\) \/ ALT \(SGPT\) ≤ 2\.5 x ULN
>
> 9: Ability to take and retain oral medication
>
> 10: Ability to sign and date a written informed consent prior to entering the study
>
> 11: Willingness and ability to comply with the protocol for the duration of the study

#### Annotation 383

- patient `sigir-201421`, trial `NCT00997100`, inclusion
- rule A; proposal: match 2
- flags: full text differs; also contains numbered criteria 3

The criterion text:

> Present with active SLE disease with at least one of the following symptoms\: i\) Arthritis \- \> 2 joints with pain and signs of inflammation \(i\.e\. tenderness\, swelling\, or effusion\) ii\) Inflammatory\-type skin rash iii\) Oral ulcers

answer 383: exclude: spans criterion 2 and the criteria under it (3), which the model answers one by one; no one answer stands for this judgment

### `sigir-201427__NCT01187901__exc`

The trial's exclusion criteria, numbered as the model sees them (20):

> 0: Prior treatment with any investigational drug within the preceding 4 weeks\.
>
> 1: Malignancies within the past 3 years except for adequately treated carcinoma of the cervix or basal or squamous cell carcinomas of the skins\.
>
> 2 **[proposed]**: Patients who have any severe and\/or uncontrolled medical conditions or other conditions that could affect their participation in the study as determined by the Principal Investigator such as\:
>
> 3: Unstable angina pectoris\, symptomatic congestive heart failure\, myocardial infarction ≤ 6 months prior to first study treatment\, serious uncontrolled cardiac arrhythmia
>
> 4: Severely impaired lung function
>
> 5: Any active \(acute or chronic\) or uncontrolled infection\/ disorders\.
>
> 6: Nonmalignant medical illnesses that are uncontrolled or whose control may be jeopardized by the treatment with the study therapy
>
> 7: Liver disease such as cirrhosis\, chronic active hepatitis or chronic persistent hepatitis
>
> 8 **[proposed]**: Screening clinical laboratory values that indicate any of the following\:
>
> 9: anemia
>
> 10: thrombocytopenia
>
> 11: leucopenia
>
> 12: elevations of transaminases greater than 2X ULN
>
> 13: elevation of bilirubin \> 1\.5 X ULN
>
> 14: alkaline phosphatase elevation \> 1\.5 X ULN
>
> 15: increased creatinine\, urinary protein\, or urinary casts outside the clinically normal range\.
>
> 16: Gastrointestinal bleeding \(symptoms including dyspnea\, fatigue\, angina\, weakness\, malaise\, melena\, hematochezia\, hematemesis\, anemia or abdominal pain will require clinical assessment to rule out gastrointestinal bleeding\)\.
>
> 17: Patient who is currently taking any anti\-coagulation medication\.
>
> 18: Women who are pregnant or breast feeding\.
>
> 19: Patients with a known hypersensitivity to sulindac or erlotinib or to their excipients

#### Annotation 509

- patient `sigir-201427`, trial `NCT01187901`, exclusion
- rule A; proposal: match 2
- flags: full text differs; also contains numbered criteria 3, 4, 5, 6, 7

The criterion text:

> Patients who have any severe and\/or uncontrolled medical conditions or other conditions that could affect their participation in the study as determined by the Principal Investigator such as\: Unstable angina pectoris\, symptomatic congestive heart failure\, myocardial infarction ≤ 6 months prior to first study treatment\, serious uncontrolled cardiac arrhythmia Severely impaired lung function Any active \(acute or chronic\) or uncontrolled infection\/ disorders\. Nonmalignant medical illnesses that are uncontrolled or whose control may be jeopardized by the treatment with the study therapy Liver disease such as cirrhosis\, chronic active hepatitis or chronic persistent hepatitis

answer 509: exclude: spans criterion 2 and the criteria under it (3 to 7), which the model answers one by one; no one answer stands for this judgment

#### Annotation 510

- patient `sigir-201427`, trial `NCT01187901`, exclusion
- rule A; proposal: match 8
- flags: full text differs; also contains numbered criteria 9, 10, 11, 12, 13, 14, 15

The criterion text:

> Screening clinical laboratory values that indicate any of the following\: anemia thrombocytopenia leucopenia elevations of transaminases greater than 2X ULN elevation of bilirubin \> 1\.5 X ULN alkaline phosphatase elevation \> 1\.5 X ULN increased creatinine\, urinary protein\, or urinary casts outside the clinically normal range\.

answer 510: exclude: spans criterion 8 and the criteria under it (9 to 15), which the model answers one by one; no one answer stands for this judgment

### `sigir-20147__NCT01863628__exc`

The trial's exclusion criteria, numbered as the model sees them (7):

> 0: DSM\-IV defined Axis I disorders\;
>
> 1: Serious general medical illness\;
>
> 2: mental retardation\;
>
> 3: was\/is treated with antipsychotic drugs\;
>
> 4 **[proposed]**: unable to complete neuropsychological tests due to physical conditions\;
>
> 5: in pregnancy and lactation\;
>
> 6: was taking thyroxine therapy in the last three months or is taking hormone therapy

#### Annotation 139

- patient `sigir-20147`, trial `NCT01863628`, exclusion
- rule A; proposal: match 4
- flags: full text differs

The criterion text:

> unable to complete neuropsychological tests due to physical conditions

answer 139: agree

### `sigir-201512__NCT02467309__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0 **[proposed]**: Probable bacterial meningitis patients\: Clinical manifestation \(Any person with sudden onset of fever \(\> 38\.5 °C rectal or 38\.0 °C axillary\) and one of the following signs\: neck stiffness\, altered consciousness or other meningeal sign\) with cerebrospinal fluid examination showing at least one of the following\:
>
> 1: A\. turbid appearance\; B\.leukocytosis \(\> 100 cells\/mm3\)\; C\.leukocytosis \(10\-100 cells\/ mm3\) AND either an elevated protein \(\> 100 mg\/dl\) or decreased glucose \(\< 40 mg\/dl\)
>
> 2: Confirmed bacterial meningitis patients\: A case that is laboratory\-confirmed by growing \(i\.e\. culturing\) or identifying \(i\.e\. by Gram stain or antigen detection methods\) a bacterial pathogen \(Hib\, pneumococcus or meningococcus\) in the cerebrospinal fluid or from the blood in a child with a clinical syndrome consistent with bacterial meningitis

#### Annotation 732

- patient `sigir-201512`, trial `NCT02467309`, inclusion
- rule A; proposal: match 0
- flags: full text differs; also contains numbered criteria 1

The criterion text:

> Probable bacterial meningitis patients\: Clinical manifestation \(Any person with sudden onset of fever \(\> 38\.5 °C rectal or 38\.0 °C axillary\) and one of the following signs\: neck stiffness\, altered consciousness or other meningeal sign\) with cerebrospinal fluid examination showing at least one of the following\: A\. turbid appearance\; B\.leukocytosis \(\> 100 cells\/mm3\)\; C\.leukocytosis \(10\-100 cells\/ mm3\) AND either an elevated protein \(\> 100 mg\/dl\) or decreased glucose \(\< 40 mg\/dl\)

answer 732: exclude: spans criterion 0 and the criteria under it (1), which the model answers one by one; no one answer stands for this judgment

### `sigir-201513__NCT00315042__exc`

The trial's exclusion criteria, numbered as the model sees them (16):

> 0 **[proposed]**: Symptoms that collectively suggest nonstreptococcal T\/P \(eg\, laryngitis\, coryza\, conjunctivitis\, diarrhea\, cough\)\;
>
> 1 **[proposed]**: History of positive throat culture for Streptococcus pyogenes in the absence of clinical signs and symptoms of T\/P\;
>
> 2 **[proposed]**: Infection of the deep tissues of the upper respiratory tract \(eg\, epiglottitis\, retropharyngeal or buccal cellulitis\, or abscess of the retropharynx\, tonsil\, or peritonsillar area\) or of the suprapharyngeal respiratory tract and its connecting structures \(eg\, sinusitis\, otitis media\, or orbital\/periorbital cellulitis\)\;
>
> 3: History of rheumatic heart disease\;
>
> 4 **[proposed]**: Females of childbearing potential \(ie\, have reached menarche\)\;
>
> 5: Known congenital prolonged QT syndrome\;
>
> 6 **[proposed]**: Known or suspected uncorrected hypokalemia \(≤3 mmol\/L \[mEq\/L\]\)\, or hypomagnesemia or bradycardia \(\<50 bpm\)\;
>
> 7: Myasthenia gravis\;
>
> 8: Known impaired renal function\, as shown by creatinine clearance ≤25 mL\/min
>
> 9: The subject\:
>
> 10 **[proposed]**: Is being treated with drugs not permitted by the study protocol ie\, cisapride\, pimozide\, astemizole\, terfenadine\, ergotamine\, dihydroergotamine\, Class IA \(eg\, quinidine and procainamide\) or Class III \(eg\, dofetilide\) antiarrhythmic agents\, simvastatin\, lovastatin and atorvastatin\;
>
> 11: Is currently being treated with systemic antibacterials or has been treated with systemic antibacterials within 14 days prior to enrollment\;\- Has been treated with any investigational medication within the last 30 days\;
>
> 12 **[proposed]**: Has been treated with rifampicin\, phenytoin\, carbamazepine\, or St\. John\'s wort within the last 2 weeks\.
>
> 13 **[proposed]**: History of hypersensitivity or intolerance to macrolides\, penicillins\, or cephalosporins\;
>
> 14 **[proposed]**: Previous enrollment in this study or previous treatment with telithromycin\;
>
> 15 **[proposed]**: Children of the investigator or subinvestigator\, research assistant\, pharmacist\, study coordinator\, other staff\, or relative thereof directly involved in the conduct of the protocol\.

#### Annotation 767

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 0
- flags: full text differs

The criterion text:

> Symptoms that collectively suggest nonstreptococcal T\/P \(eg\, laryngitis\, coryza\, conjunctivitis\, diarrhea\, cough\)

answer 767: agree

#### Annotation 768

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 1
- flags: full text differs

The criterion text:

> History of positive throat culture for Streptococcus pyogenes in the absence of clinical signs and symptoms of T\/P

answer 768: agree

#### Annotation 769

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 2
- flags: full text differs

The criterion text:

> Infection of the deep tissues of the upper respiratory tract \(eg\, epiglottitis\, retropharyngeal or buccal cellulitis\, or abscess of the retropharynx\, tonsil\, or peritonsillar area\) or of the suprapharyngeal respiratory tract and its connecting structures \(eg\, sinusitis\, otitis media\, or orbital\/periorbital cellulitis\)

answer 769: agree

#### Annotation 771

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 4
- flags: full text differs

The criterion text:

> Females of childbearing potential \(ie\, have reached menarche\)

answer 771: agree

#### Annotation 773

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 6
- flags: full text differs

The criterion text:

> Known or suspected uncorrected hypokalemia \(≤3 mmol\/L \[mEq\/L\]\)\, or hypomagnesemia or bradycardia \(\<50 bpm\)

answer 773: agree

#### Annotation 776

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 10
- flags: full text differs

The criterion text:

> Is being treated with drugs not permitted by the study protocol ie\, cisapride\, pimozide\, astemizole\, terfenadine\, ergotamine\, dihydroergotamine\, Class IA \(eg\, quinidine and procainamide\) or Class III \(eg\, dofetilide\) antiarrhythmic agents\, simvastatin\, lovastatin and atorvastatin

answer 776: agree

#### Annotation 779

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 12
- flags: full text differs

The criterion text:

> Has been treated with rifampicin\, phenytoin\, carbamazepine\, or St\. John\'s wort within the last 2 weeks

answer 779: agree

#### Annotation 780

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 13
- flags: full text differs

The criterion text:

> History of hypersensitivity or intolerance to macrolides\, penicillins\, or cephalosporins

answer 780: agree

#### Annotation 781

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 14
- flags: full text differs

The criterion text:

> Previous enrollment in this study or previous treatment with telithromycin

answer 781: agree

#### Annotation 782

- patient `sigir-201513`, trial `NCT00315042`, exclusion
- rule A; proposal: match 15
- flags: full text differs

The criterion text:

> Children of the investigator or subinvestigator\, research assistant\, pharmacist\, study coordinator\, other staff\, or relative thereof directly involved in the conduct of the protocol

answer 782: agree

### `sigir-201516__NCT00839124__inc`

The trial's inclusion criteria, numbered as the model sees them (12):

> 0 **[proposed]**: Normal lung function\, defined as \(Knudson 1976\/1984 predicted set\)\:
>
> 1: FVC of \> 80 \% of that predicted for gender\, ethnicity\, age and height FEV1 of \> 80 \% of that predicted for gender\, ethnicity\, age and height FEV1\/FVC ratio of \> \.75
>
> 2: Oxygen saturation of \> 94 \% and normal blood pressure \(Systolic between 150 \- 90\, Diastolic between 90\-60 mm Hg\)
>
> 3: Symptom Score no greater than 6 \(out of a possible 24\) for total symptom score with a value no greater than 2 for any one score\.
>
> 4: Negative methacholine inhalation challenge as performed in the screening protocol\. \(Less than a 20\% decrease in FEV1 at a maximum methacholine concentration of 10 mg\/ml\)
>
> 5: \-\-Negative pregnancy test for females
>
> 6: Negative allergy skin test \(AST\)
>
> 7: History of episodic wheezing\, chest tightness\, or shortness of breath after age of 6 years consistent with asthma\, or physician diagnosed asthma after age of 6 years\.
>
> 8: Positive methacholine test\.
>
> 9: FEV1 of at least 80\% of predicted and FEV1\/FVC ratio of at least \.70 \(without use of bronchodilating medications for 12 hours\)
>
> 10: Allergic sensitization to at least one of the following allergen preparations\: \(House Dust Mite f\, House dust mite p\, Cockroach\, Tree mix\, Grass Mix\, Weed Mix\, Mold Mix 1\, Mold Mix 2\, Rat\, Mouse\, Guinea Pig\, Rabbit\, Cat or Dog\) confirmed by positive AST\.
>
> 11: Negative allergy skin test as performed in the screening protocol\.

#### Annotation 830

- patient `sigir-201516`, trial `NCT00839124`, inclusion
- rule A; proposal: match 0
- flags: full text differs; also contains numbered criteria 1

The criterion text:

> Normal lung function\, defined as \(Knudson 1976\/1984 predicted set\)\: FVC of \> 80 \% of that predicted for gender\, ethnicity\, age and height FEV1 of \> 80 \% of that predicted for gender\, ethnicity\, age and height FEV1\/FVC ratio of \> \.75

answer 830: exclude: spans criterion 0 and the criteria under it (1), which the model answers one by one; no one answer stands for this judgment

### `sigir-201523__NCT02334514__inc`

The trial's inclusion criteria, numbered as the model sees them (3):

> 0 **[proposed]**: clinical presentation that suggest influenza virus infection\, including sudden onset of high fever\, cough\, headache\, muscle and joint pain\, severe malaise\, sore throat and runny nose\,
>
> 1: positive to influenza virus by PCR test
>
> 2: anti viral treatment was indicated

#### Annotation 977

- patient `sigir-201523`, trial `NCT02334514`, inclusion
- rule A; proposal: match 0
- flags: full text differs

The criterion text:

> clinical presentation that suggest influenza virus infection\, including sudden onset of high fever\, cough\, headache\, muscle and joint pain\, severe malaise\, sore throat and runny nose

answer 977: agree

### `sigir-201524__NCT00540072__exc`

The trial's exclusion criteria, numbered as the model sees them (22):

> 0: Patients with Grade V pneumonia \(based on Fine Score\; Attachment 8\)\.
>
> 1: Patients in respiratory failure or incipient respiratory failure if the patient is not a candidate for mechanical ventilation \(for any reason\)\.
>
> 2 **[proposed]**: Any of the following pulmonary conditions that may preclude interpretation of study results\:
>
> 3: Cystic fibrosis
>
> 4: Primary lung cancer or another malignancy metastatic to the lungs
>
> 5: Known bronchial obstruction or a history of post\-obstructive pneumonia
>
> 6: Known or suspected active tuberculosis\.
>
> 7: Severe shock \(systolic blood pressure \<90 mm Hg for \>30 minutes not corrected by fluid bolus\)\.
>
> 8: Clinical evidence of bacterial meningitis \(based on lumbar puncture results\)\.
>
> 9: Severe renal impairment \(calculated creatinine clearance \<30 mL\/min\)\.
>
> 10: Moribund clinical condition\: high likelihood of death during the first 48 hours\.
>
> 11: If HIV positive\, known CD4 counts \<200\/mm3 or evidence of Pneumocystis carinii pneumonia\.
>
> 12: Inability to tolerate ceftriaxone or history of allergy to beta\-lactam antibiotics \(history of rash alone will not exclude a patient\)\.
>
> 13: Any individual previously treated with a potentially effective anti\-infective agent for \> 24 hours \(or one dosing day\) within 72 hours of enrollment\, or prior treatment with any investigational drug \(including experimental biologic agents\) in previous 30 days or prior therapy with daptomycin\.
>
> 14: Patients who must continue HMG\-CoA reductase inhibitor therapy \(e\.g\.\, simvastatin\, lovastatin\, etc\.\) during the study treatment period\.
>
> 15: Anticipation that a second non\-protocol systemic antibiotic will be required\.
>
> 16: Induction chemotherapy within 2 weeks prior to enrollment \(or exogenous therapies which are anticipated to result in PMN counts of \<200 mm3 during Treatment Phase\)\, or patients with severe neutropenia \(\<200 PMN cells\/mm3\)\.
>
> 17: Patients considered unreliable to return for visits or to comply with study procedures\.
>
> 18: Progressive neoplastic disease \(Note\: patients with malignancies in remission are eligible\)\.
>
> 19: Women who are pregnant or nursing\/lactating\.
>
> 20: Patients presenting with nosocomial pneumonia \(i\.e\.\, \<14 days after discharge from a skilled nursing facility or hospital with an initial hospitalization of \>\=3 days duration\)\.
>
> 21: Clinical suspicion of Legionella pneumonia\.

#### Annotation 999

- patient `sigir-201524`, trial `NCT00540072`, exclusion
- rule A; proposal: match 2
- flags: full text differs; also contains numbered criteria 3, 4, 5, 6

The criterion text:

> Any of the following pulmonary conditions that may preclude interpretation of study results\: Cystic fibrosis Primary lung cancer or another malignancy metastatic to the lungs Known bronchial obstruction or a history of post\-obstructive pneumonia Known or suspected active tuberculosis\.

answer 999: exclude: spans criterion 2 and the criteria under it (3 to 6), which the model answers one by one; no one answer stands for this judgment

### `sigir-201524__NCT00540072__inc`

The trial's inclusion criteria, numbered as the model sees them (13):

> 0: Provide signed and dated informed consent\.
>
> 1: Adults\, 18 years of age or older of either gender and of any race weighing up to 150 kg\. Female patients of childbearing potential MUST be nonpregnant \(confirmed by negative serum pregnancy test\)\, nonlactating\, and must be willing to practice reliable birth control measures during and for at least 30 days after treatment with study drug\(s\)\.
>
> 2: Have a new pulmonary infiltrate on chest radiograph\.
>
> 3 **[proposed]**: Exhibit at least two of the following clinical symptoms of pneumonia on history or physical\:
>
> 4: Cough
>
> 5: Production of purulent sputum or change in character of sputum
>
> 6: Auscultatory findings on pulmonary examination of rales and\/or evidence of pulmonary consolidation \(dullness to percussion\, bronchial breath sounds\, or egophony\)
>
> 7: Dyspnea or tachypnea
>
> 8: Documented fever\, defined as body temperature \>38\.0 ºC \(100\.4 ºF\) taken orally\; \>38\.5 ºC \(101\.2 ºF\) tympanically\; or \>39\.0 ºC \(102\.2 ºF\) rectally or hypothermia\, defined as core body temperature of \<35\.0 ºC \(95\.0 ºF\)
>
> 9: An elevated total peripheral white blood cell count \(WBC \>10\,000\/mm3\)\; or \>15\% immature neutrophils \(bands\)\, regardless of total peripheral white count\; or leukopenia with total WBC \<4500\/mm3\.
>
> 10: Hypoxemia with a PO2 \< 60 mmHg \(on room air\) or O2 saturation \<90\% on room air
>
> 11: Pneumonia which requires hospitalization and intravenous therapy for at least 5 days\.
>
> 12: Willingness to participate in this study and to complete all follow\-up assessments\.

#### Annotation 992

- patient `sigir-201524`, trial `NCT00540072`, inclusion
- rule A; proposal: match 3
- flags: full text differs; also contains numbered criteria 4, 5, 6, 7, 8

The criterion text:

> Exhibit at least two of the following clinical symptoms of pneumonia on history or physical\: Cough\, Production of purulent sputum or change in character of sputum\, Auscultatory findings on pulmonary examination of rales and\/or evidence of pulmonary consolidation \(dullness to percussion\, bronchial breath sounds\, or egophony\)\, Dyspnea or tachypnea\, Documented fever\, defined as body temperature \>38\.0 ºC \(100\.4 ºF\) taken orally\; \>38\.5 ºC \(101\.2 ºF\) tympanically\; or \>39\.0 ºC \(102\.2 ºF\) rectally or hypothermia\, defined as core body temperature of \<35\.0 ºC \(95\.0 ºF\)

answer 992: exclude: spans criterion 3 and the criteria under it (4 to 8), which the model answers one by one; no one answer stands for this judgment

### `sigir-20153__NCT01139632__inc`

The trial's inclusion criteria, numbered as the model sees them (7):

> 0: Patients at intermediate risk for significant CAD was admitted to the hospital with the diagnosis of chest pain or undergoing elective CT coronarography due to suspection of coronary artery disease\.
>
> 1: Male and female 18years or older\.
>
> 2: Able to provide written informed consent\.
>
> 3 **[proposed]**: Intermediate Risk patients for having significant CAD is deﬁned as\:
>
> 4: chest pain or dyspnea in the presence of negative stress tests\;
>
> 5: the absence of chest pain but positive stress tests\;
>
> 6: the absence of chest pain and of positive stress tests but intermittent arrhythmias

#### Annotation 628

- patient `sigir-20153`, trial `NCT01139632`, inclusion
- rule A; proposal: match 3
- flags: full text differs; also contains numbered criteria 4, 5, 6

The criterion text:

> Intermediate Risk patients for having significant CAD is deﬁned as\: chest pain or dyspnea in the presence of negative stress tests\; the absence of chest pain but positive stress tests\; the absence of chest pain and of positive stress tests but intermittent arrhythmias

answer 628: exclude: spans criterion 3 and the criteria under it (4 to 6), which the model answers one by one; no one answer stands for this judgment

### `sigir-20157__NCT01632319__exc`

The trial's exclusion criteria, numbered as the model sees them (7):

> 0 **[proposed]**: Meeting criteria for substance dependence or abuse \(any substance\) in the past six months \(students with alcohol abuse will not be excluded\)\.
>
> 1: Diagnosis of bulimia\, psychosis\, or bipolar disorder\.
>
> 2 **[proposed]**: Having received any psychosocial treatment for depression or substance abuse in the past month\.
>
> 3 **[proposed]**: Having received CBT for depression and\/or alcohol use in the previous 6 months\.
>
> 4 **[proposed]**: If receiving pharmacological treatment for depression or substance abuse\, has not been on a stable dose for at least 4 weeks\.
>
> 5: Discontinued an antidepressant medication less than 1 month ago\.
>
> 6 **[proposed]**: Meeting criteria for severe depression or posing a serious suicide or homicide risk\.

#### Annotation 664

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule A; proposal: match 0
- flags: full text differs

The criterion text:

> Meeting criteria for substance dependence or abuse \(any substance\) in the past six months \(students with alcohol abuse will not be excluded\)

answer 664: agree

#### Annotation 666

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule A; proposal: match 2
- flags: full text differs

The criterion text:

> Having received any psychosocial treatment for depression or substance abuse in the past month

answer 666: agree

#### Annotation 667

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule A; proposal: match 3
- flags: full text differs

The criterion text:

> Having received CBT for depression and\/or alcohol use in the previous 6 months

answer 667: agree

#### Annotation 668

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule A; proposal: match 4
- flags: full text differs

The criterion text:

> If receiving pharmacological treatment for depression or substance abuse\, has not been on a stable dose for at least 4 weeks

answer 668: agree

#### Annotation 670

- patient `sigir-20157`, trial `NCT01632319`, exclusion
- rule A; proposal: match 6
- flags: full text differs

The criterion text:

> Meeting criteria for severe depression or posing a serious suicide or homicide risk

answer 670: agree

### `sigir-20158__NCT02562040__exc`

The trial's exclusion criteria, numbered as the model sees them (19):

> 0: Previous tonsillectomy\, including partial tonsillectomy
>
> 1: Recurrent tonsillitis that merits prompt adenotonsillectomy \(AT\) per the American Academy of Otolaryngology\-Head and Neck Surgery Clinical Practice Guidelines \(i\.e\.\, ≥7 episodes\/yr in the past year\; ≥5 episodes\/year over the past 2 years or ≥3 episodes\/yr over the past 3 years\.\)
>
> 2: Severe obesity \(body mass index \(BMI\) z\-score ≥3\)\.
>
> 3: Failure to thrive\, defined as either height or weight being below the 5th percentile for age and gender\.
>
> 4 **[proposed]**: Severe chronic health conditions that might hamper participation or confound key variables under study\, including but not limited to\:
>
> 5: Severe cardiopulmonary disorders such as cystic fibrosis\, and congenital heart disease\.
>
> 6: Bleeding disorders
>
> 7: Sickle Cell Disease
>
> 8: Epilepsy requiring medication
>
> 9: Significant cardiac arrhythmia noted on PSG including\: non\-sustained ventricular tachycardia\, atrial fibrillation\, second degree atrioventricular block\, sustained bradycardia\, or sustained tachycardia\.
>
> 10: Other severe chronic health problems such as diabetes\, narcolepsy\, and poorly controlled asthma\.
>
> 11: Known genetic\, craniofacial\, neurological or psychiatric conditions likely to affect the airway\, cognition or behavior\;
>
> 12: Current use of psychotropic medication \(other than medications for attention deficit hyperactivity disorder\, hypnotics\, antihypertensives\, hypoglycemic agents including insulin\, anticonvulsants\, anticoagulants\, or growth hormone\.
>
> 13: Diagnosis of autism spectrum disorder\.
>
> 14: Intellectual deficit or assigned to a self\-contained classroom for all academic subjects\.
>
> 15: History of severe developmental disability or Adaptive Behavior Assessment System \(ABAS\-3\) score ≤60\.
>
> 16: Children\/caregivers planning to move out of the area within the year\.
>
> 17: Children in foster care\.
>
> 18: Children\/caregivers who do not speak English or Spanish well enough to complete the neurobehavioral measures\.

#### Annotation 687

- patient `sigir-20158`, trial `NCT02562040`, exclusion
- rule A; proposal: match 4
- flags: full text differs; also contains numbered criteria 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15

The criterion text:

> Severe chronic health conditions that might hamper participation or confound key variables under study\, including but not limited to\: Severe cardiopulmonary disorders such as cystic fibrosis\, and congenital heart disease\. Bleeding disorders Sickle Cell Disease Epilepsy requiring medication Significant cardiac arrhythmia noted on PSG including\: non\-sustained ventricular tachycardia\, atrial fibrillation\, second degree atrioventricular block\, sustained bradycardia\, or sustained tachycardia\. Other severe chronic health problems such as diabetes\, narcolepsy\, and poorly controlled asthma\. Known genetic\, craniofacial\, neurological or psychiatric conditions likely to affect the airway\, cognition or behavior\; Current use of psychotropic medication \(other than medications for attention deficit hyperactivity disorder\, hypnotics\, antihypertensives\, hypoglycemic agents including insulin\, anticonvulsants\, anticoagulants\, or growth hormone\. Diagnosis of autism spectrum disorder\. Intellectual deficit or assigned to a self\-contained classroom for all academic subjects\. History of severe developmental disability or Adaptive Behavior Assessment System \(ABAS\-3\) score ≤60\.

answer 687: exclude: spans criterion 4 and the criteria under it (5 to 15), which the model answers one by one; no one answer stands for this judgment

### `sigir-20158__NCT02562040__inc`

The trial's inclusion criteria, numbered as the model sees them (6):

> 0 **[proposed]**: Diagnosis of mild sleep\-disordered breathing \(MSDB\) defined as meeting all of the following criteria\:
>
> 1: Caregiver report of habitual snoring that occurs most of the night on at least three nights per week\, and has been present for at least three months \(on average occurring \> 3 nights per week or more half of sleep time\) and
>
> 2: Centrally\-scored polysomnogram \(PSG\) confirming an obstructive apnea index \(OAI\) \<1\/hour and apnea\-hypopnea index \(AHI\) ≤3\/hour and no oxygen saturation \(SpO2\) desaturation \< 90\% in conjunction with obstructive events\, confirmed on PSG\.
>
> 3: Tonsillar hypertrophy ≥2 based on a standardized scale of 0\-4\.
>
> 4: Deemed to be a candidate for AT by otolaryngologist \(ENT\) evaluation \(i\.e\.\, no technical issues that would be a contraindication for surgery such as submucous cleft palate\.\)
>
> 5: Primary indication for AT is nocturnal obstructive symptoms \(i\.e\.\, not recurrent infections or other indications\)\.

#### Annotation 678

- patient `sigir-20158`, trial `NCT02562040`, inclusion
- rule A; proposal: match 0
- flags: full text differs

The criterion text:

> Diagnosis of mild sleep\-disordered breathing \(MSDB\) defined as meeting all of the following criteria\: Caregiver report of habitual snoring that occurs most of the night on at least three nights per week\, and has been present for at least three months \(on average occurring \> 3 nights per week or more half of sleep time\)

answer 678: exclude: spans criterion 0 and the criteria under it (1), which the model answers one by one; no one answer stands for this judgment

## Already excluded by exclusions-v1 (no answer needed)

- 883
- 886
