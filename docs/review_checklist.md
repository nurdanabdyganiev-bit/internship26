# Peer review checklist (Week 3)

Reviewed repository: internship26 | Reviewer: Nurdan Abdyganiev (I03) | Date: 2026-12-23

## 1. Can I run it?
- [ ] README explains the question, data and how to run.
- [ ] Environment file installs from scratch (`environment.yml` or `requirements.txt`).
- [ ] Scripts run in the stated order without missing files.
- [ ] Results reproduce (same numbers as in the README or results table).

## 2. Data and leakage
- [ ] Data source, period, licence and cleaning rules are documented (data card).
- [ ] Training and test periods are separated in time; no future information in features.
- [ ] Thresholds or preprocessing are computed on training data only.
- [ ] Missing values and outliers are handled and explained.

## 3. Results and statistics
- [ ] Results table has the agreed format (task, model, metric, value, seed).
- [ ] Several seeds or repeated runs; uncertainty or tests reported.
- [ ] Claims in the text match the numbers in the tables.
- [ ] Limitations are stated honestly.

## 4. Figures and writing
- [ ] Figures have axis labels, units, legend and are readable.
- [ ] Text uses own wording, citations are complete.

## Comments
- Strengths: (2-3 points)
- Problems found: (list, with file and line if possible)
- Suggestions: (2-3 concrete changes)
