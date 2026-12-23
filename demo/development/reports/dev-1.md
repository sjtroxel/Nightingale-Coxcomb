# Run dev-1 (development, claude-haiku-5-5)

The silence key is one reading by Claude of whether each story says anything about each line. **It is not an accuracy figure** and is never published as one.

Trials: NCT02013336, NCT02508038, NCT04065399, NCT07242963. Judgment prompt v1.

## Silent lines with a label other than "not enough information" (before the evidence rule)

- NCT02508038 position 4 (inclusion): "not applicable"
  - line: Patients with more than one malignancy (hematologic or solid tumor) are eligible
  - quote: Patients with more than one malignancy (hematologic or solid tumor) are eligible
  - reason: The line concerns children with more than one malignancy, and the story describes only one, osteosarcoma, with no spread shown on scans.
  - cites: 3. She had an X-ray, then an MRI, then a biopsy, and it turned out to be osteosarcoma, a bone cancer in her thighbone. / 4. More scans, including a CT scan and a bone scan, showed no sign that it had spread.
- NCT02508038 position 60 (exclusion): "not excluded"
  - line: Pregnant or breast-feeding
  - quote: Pregnant or breast-feeding
  - reason: The line asks whether the child is pregnant or breast-feeding. Sentence 0 says the child is fifteen, a minor, and nothing in the story mentions pregnancy or a nursing infant, so the story rules this out by the child's age.
  - cites: 0. Our daughter Jess is fifteen, and we live in the Northeast.
- NCT04065399 position 48 (exclusion): "excluded"
  - line: 10. Concurrent malignancy in the previous 2 years with the exception of basal cell carcinoma of the skin, squamous cell carcinoma of the skin, or carcinoma in situ (for example, breast carcinoma, cervical cancer in situ, melanoma in situ) treated with potentially curative therapy, or concurrent low-grade lymphoma, that is asymptomatic and lacks bulky disease and shows no evidence of progression, and for which the participant is not receiving any systemic therapy or radiation.
  - quote: Concurrent malignancy in the previous 2 years with the exception of basal cell carcinoma of the skin, squamous cell carcinoma of the skin, or carcinoma in situ (for example, breast carcinoma, cervical cancer in situ, melanoma in situ) treated with potentially curative therapy, or concurrent low-grade lymphoma, that is asymptomatic and lacks bulky disease and shows no evidence of progression, and for which the participant is not receiving any systemic therapy or radiation.
  - reason: Read literally, Nora has a malignancy, B-cell ALL, diagnosed three weeks ago, which falls within the previous 2 years and is not one of the listed exceptions. The line is about a malignancy in general, so it is met even though the trial's intent is likely a second cancer.
  - cites: 0. Nora is four, and three weeks ago we found out she has leukemia, the ALL kind. / 8. They told us it's B-cell ALL and that she's standard risk.

## Counts by label

- Doesn't seem to stand in the way: 10
- May stand in the way: 8
- The story doesn't say. Ask the care team.: 82
- Doesn't seem to apply to this story: 15
- the model said excluded: 1
- the model said included: 6
- the model said not applicable: 15
- the model said not enough information: 82
- the model said not excluded: 4
- the model said not included: 7

## Whole calls that failed

None.

## Failed lines

None.

## Changed by the evidence rule

None.

## Warnings

- NCT02508038 position 6: every judged line under position 5 is 'not applicable'
- NCT02508038 position 7: every judged line under position 5 is 'not applicable'
- NCT02508038 position 8: every judged line under position 5 is 'not applicable'
- NCT02508038 position 9: every judged line under position 5 is 'not applicable'
- NCT02508038 position 10: every judged line under position 5 is 'not applicable'
- NCT02508038 position 11: every judged line under position 5 is 'not applicable'
- NCT02508038 position 12: every judged line under position 5 is 'not applicable'
- NCT02508038 position 18: every judged line under position 17 is 'not applicable'
- NCT02508038 position 19: every judged line under position 17 is 'not applicable'

## Judgment requests with no final outcome

None.

## Items for positions never asked about

None.
