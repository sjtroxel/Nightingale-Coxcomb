# Nightingale Coxcomb

A measured study of AI reading clinical-trial rules: Claude vs a laptop model on NIH's physician-labeled benchmark,
plus a family-facing demo.

**Status, 2026-12-29: the measurement is done, and the family side is built but not online yet.** All five model
setups have been scored on the benchmark, the last of them (the fine-tuned laptop model) on 2026-12-20. On the
family side, a parent can choose a cancer, an age and a state, see the childhood cancer trials that are recruiting
now on ClinicalTrials.gov, and read a trial's rules one at a time. So far, 253 trials have explanations in plain
words. An AI model wrote them, and no doctor has checked them. Four made-up children's stories, each read beside
eight real trials, show how it works. Still to come: a place for a family to describe their own situation, and the
pages that show the measurement's results.

The design is in [`docs/planning/`](docs/planning/), starting with
[`00-DESIGN-BRIEF`](docs/planning/00-DESIGN-BRIEF.md). Phase by phase: [`docs/ROADMAP.md`](docs/ROADMAP.md). Where the
build is today: [`docs/KNOWN-GAPS.md`](docs/KNOWN-GAPS.md).

Not medical advice, and not affiliated with or endorsed by NIH, NCI or ClinicalTrials.gov.

Data sources and their licenses: [`docs/DATA-LICENSES.md`](docs/DATA-LICENSES.md).
