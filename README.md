# A3: ERA5 weather-feature ablation and explainability for winter PM2.5 in Bishkek

**Intern:** Nurdan Abdyganiev (I03) **Mentor:** Tauheed Khan **Track:** A (air quality and time series)

## Question
Which groups of ERA5 weather features carry the predictive information for winter PM2.5 in Bishkek, and does their importance change on pollution-episode days? The study removes weather feature groups from a LightGBM forecasting model (ablation, change in MAE) and explains the model with SHAP, including SHAP rank stability across random seeds.

Hypotheses (see `docs/proposal.md`) and their status after Week 3:
- H1: Removing boundary layer height causes the largest MAE increase among weather groups on episode days. **Not supported** (removal never significant; weakest SHAP group).
- H2: An inversion proxy from pressure-level temperature adds information beyond boundary layer height. **Partly supported** (unique contribution significant over winter days, not on episode days).
- H3: Weather matters more on episode days than on normal winter days, and the SHAP ranking is stable across seeds. **Supported.**

## Data (source, licence, splits) - see docs/data_card.md
- **PM2.5:** US Embassy Bishkek, hourly, AirNow (U.S. Department of State), 2019-02-06 to 2024-12-31 used. Data sharing stopped on 4 March 2025. AirNow data are preliminary and not fully validated.
- **Weather:** ERA5 hourly time series (Copernicus Climate Data Store), same period. Main grid cell 43.00 N, 74.50 E (valley floor); check cell 42.75 N, 74.50 E (foothills). Pressure-level temperature (6-hourly) gives the inversion proxy. Licence: Copernicus licence, accepted on the CDS website.
- **Evaluation:** 24-hour-ahead forecast. Pooled split for baselines: training up to 2022-12-31, test 2023-01-01 to 2024-06-30. Main evaluation: walk-forward over four winters (Dec-Feb 2020/21 to 2023/24), each trained on data before 1 December. All decisions are in `docs/decisions.md`.
- **Episode day:** winter day with daily mean PM2.5 above the 90th percentile of winter daily means in the training data (57 episode days of 349 winter days); sensitivity check with a fixed 100 ug/m3 threshold (67 days).
- Raw and processed data are not stored in this repository (`data/` is ignored); they are on the track Drive.

## How to run
Requirements: Python 3.10, a free Copernicus CDS account (licence accepted, API key in `~/.cdsapirc`). Settings (horizon, split, ERA5 cell, groups, seeds, LightGBM parameters) are in `config.yaml`.

1. Create the environment: `conda create -n a3-era5 python=3.10 -c conda-forge --override-channels -y`, `conda activate a3-era5`, `pip install -r requirements.txt`.
2. Download the yearly AirNow files `Bishkek_PM2.5_<year>_YTD.csv` (2019-2024) from the AirNow embassy archive into `data/raw/` (manual step).
3. Prepare PM2.5: `python src/load_pm25.py`, `python src/clean_pm25.py`.
4. Download ERA5: `python src/get_era5_cell.py 43.0 74.5`, `python src/get_era5_cell.py 42.75 74.5`, `python src/get_era5_pl.py`.
5. Merge and build the inversion proxy: `python src/make_merged.py 43.00_74.50`, `python src/make_merged.py 42.75_74.50`, `python src/make_inversion.py`.
6. Baseline: `python src/run_baseline_cfg.py` (writes `results/results_v1_base.csv`).
7. Ablation and checks: `python src/run_ablation.py diagnostic`, `python src/run_walkforward.py diagnostic 5`, `python src/run_walkforward.py strict 5`, `python src/run_robustness.py 3`.
8. Significance tests: `python src/run_dm.py diagnostic`, `python src/run_dm.py strict` (need the walk-forward predictions from step 7).
9. Explainability: `python src/run_shap.py diagnostic 5`, `python src/run_shap.py strict 5`, `python src/run_shap_folds.py diagnostic 5`.
10. Tables and figures: `python src/make_results_v1.py` (`results/results_v1.csv`, columns: task, model, metric, value, seed), `python src/make_figures_final.py`, `python src/make_figures_shap.py`.

Reproduction check (2026-12-15): the baseline was rebuilt from a clean clone in a fresh conda environment (packages from `requirements.txt`, data prepared by the scripts above, AirNow files copied by hand); `results/results_v1_base.csv` was reproduced exactly (maximum absolute difference 0, `python src/compare_results.py <old.csv> <new.csv>`).

## Results
Baseline (24 h ahead, test 2023-01-01 to 2024-06-30, seed 42, MAE in ug/m3; `results/results_v1_base.csv`):

| Model | MAE all | MAE winter | MAE episode hours |
|---|---|---|---|
| Persistence | 20.0 | 43.4 | 151.5 |
| LightGBM, lags + calendar | 19.7 | 43.8 | 160.9 |
| LightGBM + weather at issue time (strict) | 19.4 | 43.3 | 142.0 |
| LightGBM + weather at target hour (diagnostic) | 18.4 | 40.2 | 140.4 |

Feature-group ablation, four-winter walk-forward, weather at the target hour, 5 seeds. Change in MAE in ug/m3 with 95% block-bootstrap interval (* = interval excludes zero):

| Group | Remove, winter | Add, winter | Remove, episodes | Add, episodes |
|---|---|---|---|---|
| Wind | +1.79 [+0.88, +2.74] * | +3.55 [+1.90, +5.56] * | +5.25 [+2.59, +8.48] * | +11.33 [+6.17, +18.44] * |
| Temperature + humidity | +1.16 [-0.13, +2.32] | +3.48 [+1.37, +5.78] * | +5.39 [+3.43, +7.31] * | +14.44 [+9.17, +22.28] * |
| Inversion | +0.60 [+0.36, +0.85] * | +2.04 [+1.15, +3.09] * | +0.64 [-0.39, +1.66] | +6.97 [+3.76, +10.56] * |
| Pressure | -0.07 [-0.53, +0.36] | +0.41 [-0.96, +2.24] | +0.45 [-1.06, +1.98] | +7.57 [+1.03, +16.03] * |
| Boundary layer height | +0.14 [-0.05, +0.34] | +0.60 [+0.30, +0.94] * | +0.43 [-0.20, +1.07] | +1.31 [-0.27, +2.77] |

All weather vs base: **+6.99 [+3.78, +10.60]** in winter (349 days), **+25.43 [+16.36, +38.51]** on episode days (57 days).

Key figure: `figures/fig_ablation_diagnostic_final.png`. Other figures: `figures/fig_ablation_strict_final.png` (weather known at issue time), `figures/fig_shap_groups.png` (SHAP by feature group); stars in the ablation figures mark effects significant after Holm correction.

**Significance** (Diebold-Mariano test on daily errors, Newey-West lag 7 days, Holm correction within each day set and mode; `results/dm_diagnostic.csv`, `results/dm_strict.csv`): weather significantly lowers the error in all day sets (gain 7.2 ug/m3 over winter days, 26.3 on episode days). Removing wind significantly hurts everywhere; removing temperature + humidity hurts on episode days; removing the inversion group hurts over winter days; removing boundary layer height or pressure never does. Weather known only at issue time (strict mode) gives weaker effects.

**SHAP by feature group** (5 seeds, four winters; share of mean |SHAP|, episode days):

| Mode | PM2.5 history | Temp. + humidity | Wind | Calendar | Inversion | Pressure | Boundary layer height |
|---|---|---|---|---|---|---|---|
| Weather at target hour | 50.5% | 22.1% | 9.6% | 9.0% | 4.1% | 3.4% | 1.4% |
| Weather at issue time | 46.5% | 16.0% | 5.7% | 9.4% | 5.7% | 15.4% | 1.2% |

Boundary layer height is the weakest group in both modes and in every winter. The ranking is stable across seeds (Spearman 0.98-1.00) and across winters (0.92 on normal days, 0.96 on episode days from two winters). In the strict mode wind loses and pressure gains importance, so the importance of wind belongs to weather at the target hour. SHAP describes the model, not atmospheric causes.

**Robustness** (`results/robustness.csv`): a second ERA5 cell gives a similar total weather gain but different group effect sizes; shifting the weather by +/-1 h does not change which groups matter.

Results are preliminary: episode days are concentrated in two winters.

## Limitations
- Only 57 episode days (P90 rule) in four walk-forward winters, concentrated in 2020/21 and 2022/23 (the pooled test period has about 10). Non-significant results mean "not shown", not "no effect".
- Holm correction is applied within each day set and mode only, not across all tests.
- ERA5 resolution (about 28 km) smooths valley inversions; group effects depend on the chosen grid cell.
- Temperature and humidity partly reflect heating demand (emissions), which is not in the feature set; ablation and SHAP describe the model, not causes.
- Single monitoring station; local sources (for example fireworks) affect single hours.
- Pressure-level data are 6-hourly; hourly values are interpolated in the diagnostic mode.
- The PM2.5 time label (start or end of hour) is not verified; see the shift check.
- The AirNow files are downloaded by hand.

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

Full literature table: see `docs/literature.md`. Methods: `docs/methods.md`. Decisions: `docs/decisions.md`.