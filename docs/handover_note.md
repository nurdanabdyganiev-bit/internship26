# Handover note: A3 (ERA5 weather-feature ablation and explainability, winter PM2.5 in Bishkek)

Intern: Nurdan Abdyganiev (I03) | Mentor: Tauheed Khan | Date: 2026-12-30 | Repository: github.com/nurdanabdyganiev-bit/internship26 (branch a3/i03; tags week1-i03, week2-i03, week3-i03)

## Status
The main work is done: data preparation, feature-group ablation, four-winter walk-forward evaluation, significance tests, SHAP, robustness checks, Methods text, final section (about 1,470 words) and poster. Results are preliminary (57 episode days, two winters).

## Where things are
- `README.md`: question, how to run, results tables, limitations. `docs/decisions.md`: every design decision and its reason. `docs/methods.md`, `docs/final_section.md`, `docs/data_card.md`, `docs/literature.md`.
- `config.yaml`: all settings. `src/`: scripts (run in the order given in the README). `results/`: result tables (`results_v1.csv` has the agreed format: task, model, metric, value, seed). `figures/`: final figures.
- Data are not in the repository: raw and processed files are on the project Drive.

## How to reproduce (about 1 hour, plus ERA5 download time)
1. `pip install -r requirements.txt` in Python 3.10; CDS account with the ERA5 licence accepted and a key in `~/.cdsapirc`.
2. Copy the AirNow files `Bishkek_PM2.5_<year>_YTD.csv` (2019-2024) into `data/raw/` (manual step).
3. Run the scripts in README steps 3-10. The baseline was reproduced exactly from a clean clone (`python src/compare_results.py`).

## Open points
- The PM2.5 time label (start or end of hour) is unverified; a +/-1 h shift check did not change the conclusions.
- Only 57 episode days from two winters; Holm correction covers each day set and mode separately.
- ERA5 (about 28 km) smooths valley inversions; group effects depend on the grid cell (main 43.00 N, 74.50 E; check 42.75 N, 74.50 E).
- AirNow embassy data end in March 2025; the AirNow download is manual.

## Ideas for the extension
Add emission proxies (heating-season indicators), finer-resolution weather, more winters, nonlinear and lagged weather features, and a causal-style sensitivity analysis; save walk-forward results in the standard format; one script for the whole pipeline.
