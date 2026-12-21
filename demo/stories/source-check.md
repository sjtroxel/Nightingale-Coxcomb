# Source check: four story fact sheets against their NCI pages

- **Checked:** `demo/stories/all/facts.md`, `demo/stories/medullo/facts.md`, `demo/stories/osteo/facts.md`,
  `demo/stories/nb/facts.md` (the DRAFT 2026-12-21 versions), against the NCI pages each one cites.
- **When:** 2026-12-21, about 12:05 CST.
- **By:** a fresh Claude subagent, no prior context.
- **Method:** each page was downloaded as HTML and converted to plain text so quotes could be exact. Then each was
  fetched again with WebFetch to confirm the title, the Updated date and the key passages. Only the cited pages were
  used as evidence. Rows marked *invented* or *story choice* in the sheets were not checked; they were only scanned
  for clinical claims hiding behind those labels (see the summary notes).

## Pages fetched

| Sheet | Page (as titled on the page) | URL | Updated (page) | Date in sheet |
|---|---|---|---|---|
| all | Childhood Acute Lymphoblastic Leukemia (PDQ®)–Patient Version | https://www.cancer.gov/types/leukemia/patient/child-all-treatment-pdq | April 15, 2025 | April 15, 2025 (match) |
| medullo | Childhood Medulloblastoma and Other Central Nervous System Embryonal Tumors Treatment (PDQ®)–Patient Version | https://www.cancer.gov/types/brain/patient/child-cns-embryonal-treatment-pdq | December 2, 2024 | December 2, 2024 (match) |
| osteo | Osteosarcoma Treatment (PDQ®)–Patient Version (browser title "Osteosarcoma and UPS of Bone Treatment - NCI") | https://www.cancer.gov/types/bone/patient/osteosarcoma-treatment-pdq | February 25, 2025 | February 25, 2025 (match) |
| nb S1 | Neuroblastoma Treatment | https://www.cancer.gov/types/neuroblastoma/treatment | October 23, 2024 | October 23, 2024 (match) |
| nb S2 | Neuroblastoma Symptoms | https://www.cancer.gov/types/neuroblastoma/symptoms | October 23, 2024 | match |
| nb S3 | Neuroblastoma Diagnosis | https://www.cancer.gov/types/neuroblastoma/diagnosis | October 23, 2024 | match |
| nb S4 | Neuroblastoma Stages & Risk Groups | https://www.cancer.gov/types/neuroblastoma/stages-risk-groups | October 23, 2024 | match |
| nb S5 | Neuroblastoma Treatment by Risk Group | https://www.cancer.gov/types/neuroblastoma/treatment/treatment-by-risk-group | October 23, 2024 | match |
| nb (note) | old PDQ patient URL | https://www.cancer.gov/types/neuroblastoma/patient/neuroblastoma-treatment-pdq | (HTTP 301 to /types/neuroblastoma/treatment) | sheet: "serves" / "also served at" |

To check the nb source note (not cited for any fact), these were also fetched: What is Neuroblastoma?
(`/types/neuroblastoma/what-is-neuroblastoma`), Screening, Causes & Risk Factors and Prognosis. Each says Updated
October 23, 2024, and none has "PDQ" in its text.

## Summary

### Counts per verdict

| Sheet | FOUND | FOUND ELSEWHERE | OVERSTATED | NOT FOUND | UNSOURCED | CONFIRMED ABSENT | ACTUALLY PRESENT |
|---|---|---|---|---|---|---|---|
| all | 14 | 1 | 1 | 0 | 0 | 2 | 0 |
| medullo | 17 | 1 | 0 | 0 | 0 | 2 | 0 |
| osteo | 19 | 0 | 1 | 0 | 1 | 1 | 0 |
| nb | 21 | 0 | 2 | 0 | 2 | 4 | 1 |

### Every row that is not FOUND or CONFIRMED ABSENT, with the change I would make

1. **all: "the whole treatment is long and comes in phases" [S4]: OVERSTATED.** The page gives three phases but never
   says the treatment is long. Drop "long", or label it a story choice.
2. **all: intrathecal chemotherapy for this child: FOUND ELSEWHERE.** S5 says all children get "CNS-directed
   therapy" in induction (which may be high-dose systemic *or* intrathecal). Intrathecal chemotherapy for
   standard-risk ALL specifically is under "Treatment of standard-risk childhood acute lymphoblastic leukemia", and
   "given after the sample of fluid is removed" is under S2 "Lumbar puncture". Add those sections to the key.
3. **medullo: "surgeon removed all of it that could be seen": FOUND ELSEWHERE.** The wording matches Treatment
   Option Overview, "Surgery" ("removes all the cancer that can be seen"), not S3 or S4. S3 still supports
   average risk. Optionally add that section to the key.
4. **osteo: "the story keeps the common case it states": OVERSTATED (minor).** The page calls only limb-sparing
   surgery "often an option". It does not say localized disease, or the path without radiation, is the common
   case. Say "keeps the path the page gives for localized disease".
5. **osteo: "blood and heart test results" (would not know): UNSOURCED.** The page never mentions heart tests.
   The line suggests heart testing happens, which comes from general knowledge. Say "blood test results", or drop
   "heart".
6. **nb: "a swollen belly with a lump the parent felt" [S2]: OVERSTATED.** "A lump in the abdomen" is listed for
   any age, but "a swollen stomach and trouble breathing" is marked "(in infants)", and she was about 4. Drop
   "swollen belly", or keep only "a lump in her belly".
7. **nb: "The options they mentioned: chemotherapy with dinutuximab, iodine-131 MIBG therapy, or a trial" [S5]:
   OVERSTATED (incomplete).** The page lists four options: combination chemotherapy with dinutuximab; iodine
   131-MIBG "to relieve symptoms and improve quality of life" (alone, with chemotherapy, or followed by stem cell
   transplant); chemotherapy; and "a clinical trial of CAR T-cell therapy". It then adds that patients "may want to
   consider a clinical trial". List all four, and keep the MIBG purpose wording so it is not read as more than the
   page says.
8. **nb: "where families most often look for trials": UNSOURCED** (by NCI; it cites `planning/06` §6.1). No NCI
   page says this. Say "where the page says families may want to consider a clinical trial", or keep it clearly
   as a project rationale, not a fact.
9. **nb: "(DFMO)": UNSOURCED (minor).** The abbreviation is not on any cited page; the page says "eflornithine"
   and "ornithine decarboxylase inhibitor therapy". Drop "DFMO", or accept it as a common name.
10. **nb source note: "the content is split across six NCI patient pages": ACTUALLY PRESENT as nine.** The
    neuroblastoma patient navigation lists nine pages, each Updated October 23, 2024: What is Neuroblastoma?,
    Screening, Causes & Risk Factors, Symptoms, Diagnosis, Prognosis, Stages & Risk Groups, Treatment, and
    Treatment by Risk Group. Change "six" to "nine", or say "several". Also, the old PDQ URL *redirects* (HTTP 301)
    to `/types/neuroblastoma/treatment` and does not serve the page itself: "redirects to" is more exact than
    "serves" or "also served at".

### FOUND rows that still need a small wording fix

- **nb: stage M put in quotation marks as "spread to distant areas".** That is not the page's wording, which is
  "has spread to areas far from the tumor". Quote it exactly or drop the quotation marks.
- **nb: consolidation "[S5, in those words]".** The page says "two courses of high-dose *combination* chemotherapy
  followed by stem cell transplant". The sheet leaves out "combination", so either add it or drop "in those
  words".
- **medullo: "with chemotherapy during and after radiation".** The page says chemotherapy "may also be given". The
  sheet quotes the "may" in its bracket, but states it as definite for this child. Label it a story choice, as
  the femur is in osteo.
- **medullo: the tests repeated after surgery.** The page says "Some of the tests used to diagnose the cancer are
  repeated after surgery" to check spread to the spine, but does not name which tests. Naming spine MRI and lumbar
  puncture is a reasonable reading of the diagnosis list, not a quote.

### Clinical content sitting behind *story choice* labels (acceptable, but worth knowing)

- **medullo:** cerebellar mutism "a mild course that is improving". The page describes the signs but says nothing
  about recovery. Its side-effects section says symptoms "may begin before the cancer is diagnosed and continue for
  months or years".
- **osteo:** "the team was pleased with how the chemo worked before surgery". This is a response claim on a factor
  the page lists as prognostic, so a reader may take it as a prognosis (see the wording flags below). Also "tired in
  the days after each round of chemo": the page names no specific side effects and no "rounds" or cycles.
- **nb:** the relapse is "in her bones". The S4 page names only "the site where it began or in the central nervous
  system" as places it may come back. Bone is neither stated nor ruled out, and it is labeled a story choice.
- **all, nb:** day-to-day fatigue, appetite and bone pain are labeled story choices. They match symptoms the pages
  list, so they are low risk.

### Wording a frightened parent could read as a promise or a verdict

No sheet uses "eligible", "qualifies", "cure", "breakthrough", "fight", "battle", "brave", "beat" or "win". Softer
items:

- **"clear"** (medullo line 56: "spine scan and spinal fluid were clear"; osteo line 60: "scans for spread were
  clear"). It reads as an all-clear. Use "showed no sign of spread".
- **"pleased with how the chemo worked"** (osteo line 59). It reads as good news about prognosis, because the page
  lists chemotherapy response as a prognostic factor. Make it neutral ("the team talked about how the tumor
  responded") or drop it.
- **"both are getting better"** (medullo line 44). This is mild reassurance about a syndrome whose course the page
  does not give. It is acceptable as a story choice, but keep it out of any line read as general information.
- **"remission induction"** (all line 35). This is NCI's own phase name, so it is accurate, but "remission" can read
  as a promise. Where the story speaks, the parent's word "induction" (line 53) is safer.

---

## all (acute lymphoblastic leukemia)

| # | Statement (sheet) | Key | Verdict | Page quote |
|---|---|---|---|---|
| 1 | "B cell or T cell is found by immunophenotyping of the bone marrow sample" | S2 | FOUND | "the cancer cells are checked to see if they are B lymphocytes or T lymphocytes" (bone marrow aspiration and biopsy) |
| 2 | "Standard risk: age 1 to younger than 10 years ... under 50,000" | S3 | FOUND | "Children aged 1 to younger than 10 years who have a white blood cell count less than 50,000 per microliter" |
| 3 | Symptoms: tired, pale, bruised easily, small red spots, fevers, legs hurt | S1 | FOUND | "fever"; "easy bruising or bleeding"; "petechiae"; "weakness or fatigue"; "pale skin or looks pale"; "bone or joint pain" |
| 4 | "Her pediatrician ordered a blood count" | S2 | FOUND | "Complete blood count (CBC)" is listed among "The tests used to diagnose childhood acute lymphoblastic leukemia" |
| 5 | "bone marrow aspiration and biopsy from the hipbone" | S2 | FOUND | "inserting a hollow needle into the hipbone or breastbone" |
| 6 | "after the diagnosis, a lumbar puncture ... to check the spinal fluid for leukemia cells" | S2 | FOUND | "This procedure is done after leukemia is diagnosed to find out if leukemia cells have spread to the brain and spinal cord." |
| 7 | "first phase, remission induction"; three phases | S4 | FOUND | "Remission induction is the first phase of treatment."; "The treatment of childhood ALL is done in three phases" |
| 8 | Intrathecal chemo = "medicine put into the spinal fluid during a lumbar puncture" | S5 | FOUND | "inject the drugs directly into the CSF in the lower part of the spinal column" (figure); also S2: "Intrathecal chemotherapy is given after the sample of fluid is removed" |
| 9 | "all children with ALL receive treatment aimed at the brain and spinal cord during induction" | S5 | FOUND | "All children with ALL receive CNS-directed therapy as part of induction therapy" |
| 10 | She, standard risk, receives intrathecal chemotherapy ("spinal taps with chemo") | S5 | FOUND ELSEWHERE ("Treatment of standard-risk childhood acute lymphoblastic leukemia"; S2 "Lumbar puncture") | "Intrathecal chemotherapy is given to prevent the spread of leukemia cells to the brain and spinal cord." |
| 11 | "the whole treatment is long and comes in phases" | S4 | OVERSTATED (phases yes; "long" not stated) | "The treatment of childhood ALL is done in three phases" |
| 12 | "the team checks how fast her counts come down after the first month" | S3 | FOUND | "how quickly and how low the leukemia cell count drops after the first month of treatment" (prognostic factors) |
| 13 | Would not know: WBC count, chromosome or gene results (S3 lists these as risk factors) | S3 | FOUND | "whether there are certain changes in the chromosomes or genes of the lymphocytes"; "the number of white blood cells in the blood at the time of diagnosis" |
| 14 | Would not know: whether leukemia was found in spinal fluid | S3 (implied) | FOUND | "whether leukemia cells are found in the cerebrospinal fluid or the testes at the time of diagnosis" |
| 15 | Would not know: response to induction, "the first month is not over" | S3 (implied) | FOUND | "signs of leukemia after the first 4 weeks of treatment" (very high risk definition) |
| 16 | Down syndrome, Philadelphia chromosome, T-cell, infant ALL, relapse "each changes the treatment the sources describe" | none (meta) | FOUND | Separate sections, e.g. "Treatment of T-cell childhood acute lymphoblastic leukemia"; "Children with T-ALL are given more anticancer drugs" |
| N1 | Negative: "the sources give no phase lengths" | S4 | CONFIRMED ABSENT | No phase duration is given. Durations appear only as response time points ("after the first month of treatment"; "after the first 4 weeks of treatment"), not as phase lengths. |
| N2 | Negative: no port or central line "outside transplant figures" | none | CONFIRMED ABSENT | The only line is the transplant figure caption: "stem cells through a catheter placed into a blood vessel in the chest". Note: the intrathecal figure in S5 describes an "Ommaya reservoir (a dome-shaped container that is placed under the scalp during surgery". That is not a port or central line, but it is a device the page names. |

Unlabeled non-clinical lines (age, sex, region): not clinical claims. Age 4 years 5 months is consistent with S3's
standard-risk age band.

## medullo (medulloblastoma)

| # | Statement (sheet) | Key | Verdict | Page quote |
|---|---|---|---|---|
| 1 | Average risk, "child older than 3 years" | S3 | FOUND | "Treatment of medulloblastoma in children older than 3 years also depends on whether the tumor is average risk or high risk." |
| 2 | "tumor was completely removed ... or only a very small amount remained, and it has not spread" | S3 | FOUND | "The tumor was completely removed by surgery or there was only a very small amount remaining."; "The cancer has not spread to other parts of the body." |
| 3 | "there is no staging system for childhood medulloblastoma" | S2 | FOUND | "There is no staging system used for childhood medulloblastoma" |
| 4 | Headaches worst in the morning | S1 | FOUND | "a headache, especially in the morning, or headache that goes away after vomiting" |
| 5 | Throwing up | S1 | FOUND | "nausea and vomiting" |
| 6 | Trouble with balance and walking | S1 | FOUND | "loss of balance, trouble walking, lack of coordination, or slow speech" |
| 7 | Double vision | S1 | FOUND | "double vision or other eye problems" |
| 8 | "An MRI of the brain found the tumor" | S2 | FOUND | "MRI (magnetic resonance imaging) of the brain and spinal cord with gadolinium" |
| 9 | After surgery, spine MRI and lumbar puncture checked for spread | S2 | FOUND (the page does not name which tests are repeated) | "Some of the tests used to diagnose the cancer are repeated after surgery ... to see if the cancer has spread from the brain to the spine" |
| 10 | Surgery first | S4 | FOUND | "Surgery to remove as much of the tumor as possible." |
| 11 | "the surgeon removed all of it that could be seen" | S3 (story choice within) | FOUND ELSEWHERE (Treatment Option Overview, "Surgery") | "After the doctor removes all the cancer that can be seen at the time of the surgery" |
| 12 | Next: "radiation to the brain and spinal cord" | S4 | FOUND | "This is followed by radiation therapy to the brain and spinal cord." |
| 13 | "chemotherapy during and after radiation" | S4 | FOUND (page says "may"; sheet states it as definite) | "Chemotherapy may also be given during and after radiation therapy." |
| 14 | After surgery, trouble speaking, wobbly (cerebellar mutism syndrome) | S5 | FOUND | "cerebellar mutism syndrome may occur after surgery"; "delayed ability to speak"; "loss of balance, trouble walking" |
| 15 | Working with a therapist on walking and talking (story choice) | none | FOUND (supporting context only) | "rehabilitation specialist" is listed among the specialists |
| 16 | Would not know: molecular or genetic subgroup; page lists chromosome and gene changes among prognostic factors | S3 | FOUND | "whether there are certain changes in the chromosomes, genes, or brain cells" |
| 17 | "the page lists agents generally" | none | FOUND | "Chemotherapy that may be used alone or in combination includes:" (11 drugs, shared across all three tumor types) |
| 18 | High-dose chemotherapy with stem cell rescue is "another option"; the story follows the first option | S4 | FOUND | "Surgery to remove the tumor, radiation therapy, and high-dose chemotherapy with stem cell rescue." |
| N1 | Negative: "does not name a medulloblastoma regimen" | none | CONFIRMED ABSENT | Only a general drug list; no named combination for medulloblastoma. |
| N2 | Negative: "A shunt. The page does not mention one" | none | CONFIRMED ABSENT | Neither "shunt" nor "hydrocephalus" appears (checked in the text and by WebFetch). |

Unlabeled non-clinical lines (age, sex, region): not clinical claims. Age 9 is consistent with "older than 3 years".

## osteo (osteosarcoma)

| # | Statement (sheet) | Key | Verdict | Page quote |
|---|---|---|---|---|
| 1 | Thighbone just above the knee, within "long bones near the knee" (story choice of bone) | S1 | FOUND | "over half of the people with osteosarcoma have it in the long bones near the knee" |
| 2 | "Localized: it has not spread out of the bone where it started" | S4 | FOUND | "Localized osteosarcoma or UPS has not spread out of the bone where the cancer started." |
| 3 | "Most osteosarcoma forms in the long bones of the arms and legs" | S1 | FOUND | "Osteosarcoma usually forms in the long bones of the arms and legs" |
| 4 | "most common in adolescents and young adults" | S1 | FOUND | "This cancer is most common in adolescents and young adults." |
| 5 | Pain above the knee, swelling, a limp | S2 | FOUND | "swelling over a bone or bony part of the body"; "pain in a bone or joint"; "a limp or difficulty walking" |
| 6 | X-ray, MRI, biopsy; imaging before the biopsy | S3 | FOUND | "Imaging tests are done before a biopsy." (X-ray, CT and MRI are listed as diagnostic tests) |
| 7 | CT scan and bone scan after diagnosis to look for spread | S3 | FOUND | "The following imaging tests and procedures may be used to find out if osteosarcoma or UPS has spread:" (lists CT scan and bone scan) |
| 8 | It most often spreads to the lungs | S4 | FOUND | "The cancer most often spreads to the lungs." |
| 9 | Chemotherapy before surgery to shrink the tumor | S5 | FOUND | "Chemotherapy may be given before surgery to make the tumor smaller." |
| 10 | Limb-sparing surgery, often an option for an arm or leg | S5 | FOUND | "Limb-sparing surgery is often an option for children with osteosarcoma in an arm or leg." |
| 11 | Now chemotherapy again, after surgery | S5 | FOUND | "chemotherapy is given to kill any cancer cells that are left"; "usually given before and after surgery" |
| 12 | Treatment of localized disease includes surgery and chemotherapy before or after it | S5 | FOUND | "chemotherapy before or after surgery to remove the tumor" |
| 13 | Methotrexate, doxorubicin and cisplatin are each on the page's list | S5 | FOUND | List includes "cisplatin", "doxorubicin", "methotrexate" under "Chemotherapy drugs used alone or in combination" |
| 14 | Rehabilitation specialist on the care team | S5 | FOUND | "rehabilitation specialist" (Other specialists may include) |
| 15 | Sports named among a family's goals | S5 | FOUND | "your child's and family's goals, such as being able to participate in sports" |
| 16 | How well chemotherapy worked is a prognostic factor | S5 | FOUND (note: this and #15 sit in General Information, "Certain factors may affect prognosis", which the S5 key names but which is not under "Treatment Option Overview") | "how well the chemotherapy worked" |
| 17 | "scans for spread were clear" (parent knows) | S3/S4 (implied) | FOUND | consistent with "Localized osteosarcoma or UPS has not spread out of the bone" |
| 18 | Would not know: surgical margins | none | FOUND (concept present) | "If the surgeon is not able to remove all of the tumor and enough healthy tissue around it" |
| 19 | Would not know: "blood and heart test results" | none | UNSOURCED (the page never mentions heart tests) | — |
| 20 | Amputation, rotationplasty, radiation, lung spread, recurrence "each changes the path the page describes" | S5 | FOUND | Each has its own text, e.g. "radiation therapy if surgery cannot be done or if the tumor was not completely removed" |
| 21 | "the story keeps the common case it states" | S5 | OVERSTATED (minor) | Only limb-sparing surgery is called common: "Limb-sparing surgery is often an option". The page does not say localized disease is the common case. |
| N1 | Negative: "the page names no combination" | S5 | CONFIRMED ABSENT | Only "Chemotherapy drugs used alone or in combination to treat osteosarcoma include:"; no regimen (such as MAP) is named. |

Title note: the sheet gives the title as "Osteosarcoma Treatment (PDQ®)–Patient Version" (title "Osteosarcoma and
Undifferentiated Pleomorphic Sarcoma of Bone Treatment"). The page's H1 is "Osteosarcoma Treatment (PDQ®)–Patient
Version" and its browser title is "Osteosarcoma and UPS of Bone Treatment - NCI". The parenthetical is close
enough.

## nb (neuroblastoma, relapsed)

| # | Statement (sheet) | Key | Verdict | Page quote |
|---|---|---|---|---|
| 1 | "Recurrent: cancer that has come back after it has been treated" | S4 | FOUND | "Recurrent neuroblastoma is cancer that has recurred (come back) after it has been treated." |
| 2 | Risk group depends on stage, age, histology, DNA index, MYCN, surgery | S4 | FOUND | "the stage of the cancer"; "the child's age at diagnosis"; "(tumor histology)"; "(DNA index)"; "MYCN"; "how much of the cancer could be removed by surgery" |
| 3 | "a swollen belly with a lump the parent felt" | S2 | OVERSTATED | "a lump in the abdomen, neck, or chest" (any age); swollen stomach only as "a swollen stomach and trouble breathing (in infants)" |
| 4 | Bone pain | S2 | FOUND | "bone pain" |
| 5 | Tiredness | S2 | FOUND | "feeling tired" (under "Less common signs and symptoms") |
| 6 | Dark circles around her eyes | S2 | FOUND | "dark circles around the eyes ("black eyes")" |
| 7 | Urine tests for VMA and HVA | S3 | FOUND | "vanillylmandelic acid (VMA) and homovanillic acid (HVA)" |
| 8 | MIBG scan, CT scan | S3 | FOUND | "MIBG scan: A procedure used to find neuroendocrine tumors, such as neuroblastoma." ; "CT scan (CAT scan)" |
| 9 | Biopsy of the tumor; bone marrow aspiration and biopsy | S3 | FOUND | "Tumor biopsy"; "Bone marrow aspiration and biopsy: ... This test is also used to stage the tumor." |
| 10 | Tumor tested for MYCN | S3 | FOUND | "MYCN amplification study: A laboratory study in which cells in a sample of tumor or bone marrow are checked" |
| 11 | Spread to bone, within stage M "spread to distant areas" (story choice) | S4 | FOUND (quotation not verbatim) | "In stage M, neuroblastoma has spread to areas far from the tumor." |
| 12 | First treatment in three phases: induction, consolidation, maintenance | S5 | FOUND | "usually receive treatment in three phases: induction, consolidation, and maintenance" |
| 13 | Induction: combination chemotherapy and surgery | S5 | FOUND | "Treatment during induction may include: combination chemotherapy; surgery" |
| 14 | Consolidation: "two courses of high-dose chemotherapy followed by stem cell transplant", radiation; "in those words" | S5 | FOUND (page has "combination" too, so not quite "in those words") | "two courses of high-dose combination chemotherapy followed by stem cell transplant"; "radiation therapy" |
| 15 | Maintenance: dinutuximab (an antibody), GM-CSF, isotretinoin | S5 | FOUND | "monoclonal antibody therapy (dinutuximab), granulocyte-macrophage colony-stimulating factor (GM-CSF), and isotretinoin" |
| 16 | Eflornithine after maintenance, "may be given for two years" | S1, S5 | FOUND | S1: "Eflornithine may be given for two years after maintenance therapy for high-risk neuroblastoma." S5: "Treatment after maintenance may include eflornithine." |
| 17 | "(DFMO)" | S1, S5 | UNSOURCED (minor; the abbreviation is on no cited page) | — |
| 18 | Follow-up tests include urine catecholamine studies and MIBG scans | S1 | FOUND | "Follow-up care for children with neuroblastoma may include: urine catecholamine studies; MIBG scan" |
| 19 | Follow-up tests showed the cancer had come back | S1, S4 | FOUND | "The results of these tests can show if your child's condition has changed or if the cancer has recurred (come back)." |
| 20 | "no standard treatment for this" | S5 | FOUND | "There is no standard treatment for recurrent neuroblastoma in patients first treated for high-risk neuroblastoma." |
| 21 | "mentioned clinical trials" / "may want to consider a clinical trial" | S5 | FOUND | "patients first treated for high-risk neuroblastoma may want to consider a clinical trial" |
| 22 | Options mentioned: chemo with dinutuximab, iodine-131 MIBG therapy, or a trial | S5 | OVERSTATED (incomplete; leaves out an option and the MIBG purpose) | "Iodine 131-MIBG to relieve symptoms and improve quality of life."; also "Chemotherapy." and "A clinical trial of CAR T-cell therapy." |
| 23 | Would not know: MYCN as number of copies, histology, DNA index, ALK | S3, S4 (implied) | FOUND | "checked to see how many copies of the MYCN gene are in the tumor DNA"; "ALK or PHOX2B genetic tests" |
| 24 | CNS relapse, refractory, low/intermediate history "each changes the options the pages list" | S5 | FOUND | Separate sections: "Patients with recurrent CNS neuroblastoma"; "Patients first treated for low-risk neuroblastoma" |
| 25 | "where families most often look for trials" | `planning/06` (not NCI) | UNSOURCED | — |
| N1 | Negative: "the pages give no numeric high-risk definition" | S4 | CONFIRMED ABSENT | The page refers readers to the Health Professional Version for the classification. |
| N2 | Negative: "the page does not say how many transplants" | S5 | CONFIRMED ABSENT | Only "two courses of high-dose combination chemotherapy followed by stem cell transplant". |
| N3 | Negative: "The pages give no length for any phase or for the whole" | S1, S5 | CONFIRMED ABSENT (for induction, consolidation, maintenance and the whole; the only duration is eflornithine's "two years", which the sheet already cites) | — |
| N4 | Negative: none of the pages "calls itself PDQ" | source note | CONFIRMED ABSENT | "PDQ" appears in the text of none of the nine patient pages. On the Treatment page it appears only inside a link URL (`/types/childhood-cancers/late-effects-pdq`). |
| N5 | Source note: "split across six NCI patient pages" | source note | ACTUALLY PRESENT as nine | The patient navigation lists "What is Neuroblastoma?", "Screening", "Causes & Risk Factors", "Symptoms", "Diagnosis", "Prognosis", "Stages & Risk Groups", "Treatment", "Treatment by Risk Group", each "Updated: October 23, 2024". The old PDQ URL returns HTTP 301 to `/types/neuroblastoma/treatment`. |

Unlabeled non-clinical lines (age, sex, region): not clinical claims. Timeline arithmetic: diagnosed at about 4
years 3 months, first treatment ended about 1.5 years later, relapse 2 months ago at 6 years 10 months. That puts
the relapse about a year into the up-to-two-years of eflornithine, which is consistent with "she was on eflornithine
afterward".


---

## Corrections applied (2026-12-21 ~12:20 PM, by the drafting session, not the checker)

Every row above that is not FOUND or CONFIRMED ABSENT, and the small wording fixes, were applied to the sheets as the
checker proposed: `all` "long" dropped, intrathecal chemotherapy keyed to S2 and a new S6, "induction" in the story's
voice; `medullo` surgery wording keyed to a new S6, chemotherapy during radiation marked a story choice ("may"), the
repeated tests marked as the sheet's reading, the mutism course softened with the page's "months or years", "clear"
replaced; `osteo` "heart" dropped, "the path the page gives for localized disease", "pleased" replaced by a response
the story does not report, "clear" replaced; `nb` "swollen belly" dropped, all four recurrence options listed with
the MIBG purpose, the project's reason labeled as its own, "(DFMO)" dropped, nine pages and "redirects", the stage M
quote and "combination" made exact, "in her bones" marked as the story's. The checker's rows are left as it wrote
them.
