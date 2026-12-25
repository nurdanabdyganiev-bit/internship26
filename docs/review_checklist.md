# Peer review checklist (Week 3)

Reviewed repository: internship26 (branch a3/i03), self-review, because no peer repository was assigned | Reviewer: Nurdan Abdyganiev (I03) | Date: 2026-12-24

## 1. Can I run it?
- [x] README explains the question, data and how to run.
- [x] Environment installs from scratch (`requirements.txt` was tested in a fresh conda environment; it first failed because of a local build path, fixed in commit a959410).
- [x] Scripts run in the stated order without missing files (tested from a clean clone).
- [x] Results reproduce (baseline rebuilt from a clean clone, maximum difference 0).

## 2. Data and leakage
- [x] Data source, period, cleaning rules and limits are documented (docs/data_card.md).
- [x] Training and test periods are separated in time (pooled split and walk-forward by winter).
- [x] Episode thresholds and models use training data only.
- [x] Missing values, negative values and spikes are handled and explained.

## 3. Results and statistics
- [x] Results table has the agreed format (results/results_v1.csv: task, model, metric, value, seed).
- [x] Five seeds; block-bootstrap intervals and Diebold-Mariano tests with Holm correction.
- [ ] Claims in the text match the tables: README had outdated sentences (see problems).
- [x] Limitations are stated.

## 4. Figures and writing
- [x] Figures have axis labels, units and a legend (final versions with significance marks).
- [ ] Citations are complete: several references in README and docs/literature.md lack volume and page numbers.

## Comments
- Strengths: the whole pipeline is scripted and reproduced exactly from a clean clone; all decisions are written in docs/decisions.md with reasons; uncertainty is reported with intervals and tests; negative results (hypothesis H1) are stated openly.
- Problems found:
  1. README.md still contained "Key figure: to be added in Week 3" and a limitation that said "only about 9 episode days in the test period", which is outdated (57 episode days over four winters); fixed on 2026-12-24.
  2. The AirNow files must be copied by hand (no download script), so the pipeline is not fully automatic.
  3. Walk-forward, Diebold-Mariano and SHAP results are in separate tables with other columns; only results_v1.csv has the agreed format.
  4. Multiple-comparison correction covers each day set and mode separately, not all tests together.
  5. Some references are incomplete (volume and pages).
- Suggestions: add one script that runs the full pipeline; also save the walk-forward results in the standard format (task, model, metric, value, seed); complete the reference list before the final text.