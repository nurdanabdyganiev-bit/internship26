# A3: ERA5 weather-feature ablation and explainability for winter PM2.5 in Bishkek

**Intern:** Nurdan Abdyganiev (I03) **Mentor:** Tauheed Khan **Track:** A (air quality and time series)

## Question
Which groups of ERA5 weather features carry the predictive information for winter PM2.5 in Bishkek, and does their importance change on pollution-episode days? The study removes weather feature groups from a LightGBM forecasting model (ablation, change in MAE) and explains the model with SHAP, including SHAP rank stability across random seeds.

Working hypotheses (see `docs/proposal.md`):
- H1: Removing boundary layer height causes the largest MAE increase among weather groups on episode days.
- H2: An inversion proxy from pressure-level temperature adds information beyond boundary layer height.
- H3: Weather matters more on episode days than on normal winter days, and the SHAP ranking is stable across seeds.

## Data (source, licence, splits) - see docs/data_card.md
- **PM2.5:** US Embassy Bishkek, hourly, AirNow (U.S. Department of State), 2019-02-06 to 2024-12-31 used. Data sharing stopped on 4 March 2025. AirNow data are preliminary and not fully validated.
- **Weather:** ERA5 hourly time series (Copernicus Climate Data Store), same period. Main grid cell 43.00 N, 74.50 E (valley floor); check cell 42.75 N, 74.50 E (foothills). Licence: Copernicus licence, accepted on the CDS website.
- **Split (working, to be confirmed with the mentor):** training up to 2022-12-31, test 2023-01-01 to 2024-06-30, 24-hour-ahead forecast.
- **Episode day:** winter day (Dec-Feb) above the 90th percentile of winter daily PM2.5 in the training years; sensitivity check with a fixed 100 ug/m3 threshold.
- Raw and processed data are not stored in this repository (`data/` is ignored); they are on the track Drive.

## How to run
Requirements: Python 3.10, a free Copernicus CDS account (licence accepted, API key in `~/.cdsapirc`). Settings (horizon, split, ERA5 cell, groups, seeds, LightGBM parameters) are in `config.yaml`.

1. Create the environment: `conda create -n a3-era5 python=3.10 -c conda-forge --override-channels -y`, `conda activate a3-era5`, `pip install -r requirements.txt`.
2. Download the yearly AirNow files `Bishkek_PM2.5_<year>_YTD.csv` (2019-2024) from the AirNow embassy archive into `data/raw/`.
3. Prepare PM2.5: `python src/load_pm25.py`, `python src/clean_pm25.py`.
4. Download ERA5 (main cell, check cell, pressure levels):
   `python src/get_era5_cell.py 43.0 74.5`, `python src/get_era5_cell.py 42.75 74.5`, `python src/get_era5_pl.py`.
5. Merge and build the inversion proxy: `python src/make_merged.py 43.00_74.50`, `python src/make_merged.py 42.75_74.50`, `python src/make_inversion.py`.
6. Baseline: `python src/run_baseline_cfg.py` (writes `results/results_v1_base.csv`).
7. Ablation and checks: `python src/run_ablation.py diagnostic`, `python src/run_walkforward.py diagnostic 5`, `python src/run_robustness.py 3`.
8. Table of all runs: `python src/make_results_v1.py` (`results/results_v1.csv`, columns: task, model, metric, value, seed); figures: `python src/make_figures.py`.
Reproducibility check: `python src/compare_results.py <old.csv> <new.csv>`.
9. Reproduction check (2026-12-15): the baseline was rebuilt from a clean clone in a fresh conda environment (packages from requirements.txt, data prepared by the scripts above, AirNow files copied by hand); `results/results_v1_base.csv` was reproduced exactly (maximum absolute difference 0).
10. Explainability: `python src/run_shap.py diagnostic 5`, `python src/run_shap_folds.py diagnostic 5`, `python src/make_figures_shap.py` (figure `figures/fig_shap_groups.png`).
11. Significance tests: `python src/run_dm.py diagnostic`, `python src/run_dm.py strict` (needs the walk-forward predictions from step 7).

## Results (table + one key figure)
Baseline (24 h ahead, test 2023-01-01 to 2024-06-30, seed 42, MAE in ug/m3): see `results/results_v1_base.csv` and `results/results_v1.csv`.

Feature-group ablation, four-winter walk-forward (Dec-Feb 2020/21 to 2023/24), weather at the target hour, change in MAE in ug/m3 with 95% block-bootstrap interval (* = interval excludes zero):

<### Weather Feature Group Ablation Results

| Feature Group | Winter: Remove | Winter: Add | Episodes: Remove | Episodes: Add |
|:---|---:|---:|---:|---:|
| **Wind** | +1.79 [+0.88, +2.74] * | +3.55 [+1.90, +5.56] * | +5.25 [+2.59, +8.48] * | +11.33 [+6.17, +18.44] * |
| **Temperature + Humidity** | +1.16 [-0.13, +2.32] | +3.48 [+1.37, +5.78] * | +5.39 [+3.43, +7.31] * | +14.44 [+9.17, +22.28] * |
| **Inversion** | +0.60 [+0.36, +0.85] * | +2.04 [+1.15, +3.09] * | +0.64 [-0.39, +1.66] | +6.97 [+3.76, +10.56] * |
| **Pressure** | -0.07 [-0.53, +0.36] | +0.41 [-0.96, +2.24] | +0.45 [-1.06, +1.98] | +7.57 [+1.03, +16.03] * |
| **Boundary Layer Height** | +0.14 [-0.05, +0.34] | +0.60 [+0.30, +0.94] * | +0.43 [-0.20, +1.07] | +1.31 [-0.27, +2.77] |

### Overall Weather Contribution

| Evaluation Period | Weather vs. Base |
|:---|---:|
| **Winter (349 days)** | **+6.99 [+3.78, +10.60] *** |
| **Episode P90 (57 days)** | **+25.43 [+16.36, +38.51] *** |

*Note: `*` indicates statistical significance. Values are reported with confidence intervals.*>

Key figure: `figures/fig_ablation_diagnostic.png`.
Main findings: weather lowers the error most on episode days; wind and temperature/humidity carry most of the information, the inversion proxy adds a small but reliable contribution, and boundary layer height adds almost nothing beyond calendar features and the other groups (hypothesis H1 not supported). Results with weather known only at issue time (strict mode) are weaker. Results are preliminary: episodes are concentrated in two winters.

Significance (Diebold-Mariano test on daily errors, Holm-corrected within each set; `results/dm_diagnostic.csv`): weather significantly lowers the error in all day sets (gain 7.2 ug/m3 over winter days, 26.3 on episode days). Removing wind significantly hurts everywhere; removing temperature + humidity hurts on episode days; removing the inversion group hurts over winter days; removing boundary layer height never does. With only 57 episode days from two winters, non-significant results mean "not shown", not "no effect".




## Limitations
- Only 57 episode days (P90 rule) in four winters, concentrated in 2020/21 and 2022/23; intervals are block-bootstrap, no multiple-comparison correction.
- ERA5 resolution (about 28 km) smooths valley inversions; results are checked on a second cell and with a +/-1 h time shift (`results/robustness.csv`).
- Temperature and humidity partly reflect heating demand (emissions); SHAP and ablation describe the model, not causal effects.
- Pressure-level data are 6-hourly; hourly values are interpolated in diagnostic mode.
- The PM2.5 time label (start or end of hour) is not verified; see the shift check.

## Results (table + one key figure)
Baseline v0: one seed, 24 hours ahead, test 2023-01-01 to 2024-06-30, MAE in ug/m3.

| Model | MAE all | MAE winter | MAE episode days |
|---|---|---|---|
| Persistence | 20.0 | 43.5 | 154.1 |
| LightGBM, lags + calendar | 19.6 | 43.8 | 162.3 |
| LightGBM, lags + calendar + weather | 19.3 | 43.2 | 142.9 |

Adding weather features lowers MAE on episode days by about 12%. This is a first indication only: one seed, about 9 episode days in the test period, no significance test yet.

Key figure: to be added in Week 3 (feature-group ablation and SHAP summary).

SHAP by feature group (5 seeds, four winters, weather at the target hour; share of mean |SHAP|): on episode days PM2.5 history 50.5%, temperature + humidity 22.1%, wind 9.6%, calendar 9.0%, inversion 4.1%, pressure 3.4%, boundary layer height 1.4%. The weather-group order agrees with the ablation, boundary layer height is the weakest group in every winter, and the ranking is stable across seeds (Spearman 0.98-1.00) and, for the weather groups, across winters (temperature/humidity and wind alternate in the first place; inversion > pressure > boundary layer height in all four winters). SHAP describes the model, not atmospheric causes.


Final figures: `figures/fig_ablation_diagnostic_final.png` and `figures/fig_ablation_strict_final.png` (feature-group ablation, stars mark effects significant after Holm correction), `figures/fig_shap_groups.png` (SHAP by feature group).

## Limitations
- Only about 9 episode days in the test period; episode-specific SHAP may need several winters (walk-forward analysis).
- ERA5 resolution (about 28 km) smooths valley inversions; results depend on the chosen grid cell.
- Emissions (coal heating, traffic) are not in the feature set, so weather explains only part of the variation. SHAP describes the model, not causal effects.
- Single monitoring station; local sources (for example fireworks) affect single hours.
- The PM2.5 time label (start or end of hour) is not verified.
- Pressure-level temperature for the inversion proxy is not yet available.

## References
1. Li, Q. et al. (2020). Characteristics of the atmospheric boundary layer and its relation with PM2.5 during haze episodes in winter in the North China Plain. Atmospheric Environment.
2. Guttikunda, S. K. et al. (2024). Mapping PM2.5 Sources and Emission Management Options for Bishkek, Kyrgyzstan. Air, 2(4), 362-379.
3. Isaev, E. et al. (2022). Impact of Climate Change and Air Pollution Forecasting Using Machine Learning Techniques in Bishkek. Aerosol and Air Quality Research. https://doi.org/10.4209/aaqr.210336
4. Tursumbayeva, M. et al. (2022). Planetary Boundary Layer and its Relationship with PM2.5 Concentrations in Almaty, Kazakhstan. Aerosol and Air Quality Research. https://doi.org/10.4209/aaqr.210294
5. Tursumbayeva, M. et al. (2023). Cities of Central Asia: New hotspots of air pollution in the world. Atmospheric Environment.
6. Stirnberg, R. et al. (2021). Meteorology-driven variability of air pollution (PM1) revealed with explainable machine learning. Atmospheric Chemistry and Physics, 21, 3919-3948.
7. Wang, Z. et al. (2023). Estimation of PM2.5 concentrations with high spatiotemporal resolution in Beijing using the ERA5 dataset and machine learning models. Advances in Space Research.
8. Moustafa, A. et al. (2026). The Impact of Temporal Fluctuations in Temperature Inversions on PM2.5 Levels in Urban Alabama. Earth Systems and Environment.
9. Allen, R. W. et al. (2013). An assessment of air pollution and its attributable mortality in Ulaanbaatar, Mongolia. Air Quality, Atmosphere & Health, 6(1), 137-150.

Full literature table: see `docs/literature.md`.
