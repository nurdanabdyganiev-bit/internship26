# Methods (A3: ERA5 weather-feature ablation and explainability for winter PM2.5 in Bishkek)

## 1. Data

**PM2.5.** We used hourly PM2.5 concentrations ("Raw Conc.") from the US Embassy monitor in Bishkek, distributed through AirNow by the U.S. Department of State, for 2019-02-06 to 2024-12-31 (51,738 hours). Data sharing stopped on 4 March 2025, so later data were not used. The files are preliminary and not fully validated. Values with the missing code -999 or a quality flag other than "Valid" (missing, invalid, suspect) were set to missing; three duplicate time stamps were removed; and a complete hourly index was built. Negative values (1,259 hours, between -5 and -1 ug/m3) are instrument noise near zero and were set to 0. Isolated spikes (a value above 200 ug/m3 and more than five times both neighbouring hours) were set to missing (10 hours, including New Year fireworks on 2024-01-01). Long gaps were not filled. Daily means required at least 18 valid hours. The time label of the files is local time (UTC+6); whether it marks the start or the end of the hour is not documented for these archive files, which we address with a sensitivity check (Section 6).

**Weather.** We used ERA5 hourly time series on single levels from the Copernicus Climate Data Store for 2019-2024: 10 m wind components, 2 m temperature, 2 m dew point, surface pressure and boundary layer height. The nearest cell to the city (42.75 N, 74.50 E) lies in the foothills (mean surface pressure 842 hPa, about 1,500 m model height), whereas the cell at 43.00 N, 74.50 E (931 hPa) lies on the valley floor and is closer to the city's conditions (about 800 m). We therefore used 43.00 N, 74.50 E as the main cell and 42.75 N, 74.50 E as a check cell. Derived variables were wind speed, relative humidity (from temperature and dew point) and pressure in hPa.

**Inversion proxy.** Temperature on pressure levels comes from the ERA5 pressure-level time series for the main cell, which is delivered every six hours (00, 06, 12 and 18 UTC). We computed three features: the difference in potential temperature between 850 hPa and the surface, the difference between the 850 hPa temperature and the 2 m temperature, and the same difference for 925 hPa, which is used only when 925 hPa is at least 5 hPa above the surface pressure (about 52% of hours). In the diagnostic mode (Section 2) the values were linearly interpolated to hourly values; in the strict mode the last known value was used, because interpolation would use a future time point.

## 2. Forecasting task and features

The task is to forecast hourly PM2.5 24 hours ahead. The base features are PM2.5 at lags of 0, 1, 2, 3, 6, 12, 24, 48 and 168 hours, the 24-hour mean, and calendar variables of the target hour (hour, weekday, month, heating season). Weather features are arranged in five groups: wind (speed and both components), temperature and humidity (2 m temperature, dew point, relative humidity), pressure, boundary layer height, and inversion (the three features above). We used two modes. In the diagnostic mode the weather at the target hour is used; it answers which weather information explains PM2.5 and corresponds to a good weather forecast. In the strict mode only weather known at the forecast issue time is used, so no future information enters. A ventilation proxy (boundary layer height times wind speed) was not included in any group, because it would carry boundary layer information when that group is removed.

## 3. Model

We used LightGBM regression with the default squared-error loss and fixed settings (600 trees, learning rate 0.03, 31 leaves, minimum 40 samples per leaf, subsample 0.8, feature fraction 0.8), without tuning. We trained five seeds (42-46). All settings are stored in `config.yaml`. A persistence forecast (the value of the issue hour) serves as a reference.

## 4. Evaluation design

The main evaluation is a walk-forward test over four winters (December to February of 2020/21, 2021/22, 2022/23 and 2023/24). Each winter is predicted by a model trained only on data before 1 December of that winter. A pooled split (training up to 2022-12-31, test from 2023-01-01 to 2024-06-30) is used for baselines.

An episode day is a winter day whose daily mean PM2.5 exceeds the 90th percentile of winter daily means in the training data of that fold. As a sensitivity check we also use a fixed threshold of 100 ug/m3. This gives 349 winter days, of which 57 are episode days (67 days above 100 ug/m3), concentrated in winters 2020/21 and 2022/23. The metric is the mean absolute error (MAE); RMSE is also reported.

## 5. Ablation and explainability

**Ablation.** For each weather group we trained a model without the group (leave-one-group-out, "remove") and a model with the base features plus the group (add-one-group-in, "add"). The effect is the change in MAE relative to the full model or the base model. Because the groups are correlated, the two variants answer different questions: "remove" measures the unique contribution of a group, "add" whether it carries useful information on its own. We base main statements on "remove".

**SHAP.** We computed SHAP values (TreeExplainer) for the full model in each winter and summed them within feature groups (PM2.5 history, calendar and the five weather groups). The importance of a group is the mean absolute SHAP value, shown as a share, separately for episode days and other winter days. Stability was assessed with the Spearman correlation and the top-k overlap of group ranks between seeds and between winters.

## 6. Uncertainty, tests and robustness

We report 95% intervals from a block bootstrap over seven-day blocks (2,000 resamples) of seed-averaged forecasts. For every comparison of two models we also compute the daily mean absolute error and apply the Diebold-Mariano test to the daily loss differences, with a Newey-West variance using a lag of seven days. Within each weather mode and day set, the 11 comparisons are corrected with the Holm procedure. The correction does not extend across day sets and modes.

Robustness checks: (i) the weather from the second ERA5 cell, (ii) the weather shifted by one hour earlier or later, to test the unverified time label of the PM2.5 data. We did not choose the shift that gave the lowest test error, because this would tune the method to the test data.

## 7. Reproducibility

All code, settings and results tables are in the repository (`config.yaml`, `src/`, `results/`); data are stored on the project Drive. The baseline was rebuilt from a clean clone in a fresh environment and reproduced exactly (maximum difference 0). Package versions are in `requirements.txt`.

## 8. Limitations

Only 57 episode days from two winters are available, so non-significant results mean "not shown", not "no effect". The ERA5 grid (about 28 km) smooths valley inversions, and the size of group effects depends on the grid cell. Temperature and humidity partly reflect heating demand and thus emissions, which are not in the feature set. Ablation and SHAP describe the model, not atmospheric causes. The inversion data are six-hourly and interpolated in the diagnostic mode.