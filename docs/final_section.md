# Which weather features explain winter PM2.5 forecasts in Bishkek? An ERA5 feature-group ablation with SHAP

Nurdan Abdyganiev (I03), Track A, Task A3. Mentor: Tauheed Khan. Repository: github.com/nurdanabdyganiev-bit/internship26 (branch a3/i03).

## 1. Introduction

Winter air pollution in Bishkek is severe. Emission modelling puts winter daily mean PM2.5 at 200-300 ug/m3, with coal heating as a leading source (Guttikunda et al., 2024). Emissions alone do not explain the worst days, because the valley setting favours temperature inversions and stagnant air, and most inversion days fall in the heating season (Isaev et al., 2022). Studies elsewhere link winter episodes to a shallow boundary layer, cold air and weak wind: radiosonde data from Almaty show a much lower boundary layer on high-PM2.5 winter days (Tursumbayeva et al., 2022), and an explainable tree-model study near Paris attributes winter episodes to a mixed layer below 500 m, low temperature and weak wind (Stirnberg et al., 2021). Reanalysis data such as ERA5 can feed machine-learning models of PM2.5 (Wang et al., 2023).

In the nine papers we reviewed, none combined a systematic feature-group ablation with a stability analysis of explanations for Bishkek. We ask which groups of ERA5 weather features carry the predictive information for winter PM2.5, and whether this changes on pollution-episode days. We tested three hypotheses. H1: boundary layer height causes the largest error increase when removed on episode days. H2: an inversion proxy adds information beyond boundary layer height. H3: weather matters more on episode days than on other winter days, with a stable SHAP ranking.

## 2. Data and methods

**Data.** We used hourly PM2.5 from the US Embassy monitor in Bishkek (AirNow) for 2019-02-06 to 2024-12-31 (51,738 hours; the network stopped sharing data in March 2025). Missing codes and flagged values became missing, duplicates were removed, 1,259 slightly negative values were set to zero, and 10 isolated spikes were removed. Daily means required at least 18 valid hours. The AirNow files are preliminary and not fully validated. ERA5 hourly series (10 m wind, 2 m temperature and dew point, surface pressure, boundary layer height) came from the Copernicus Climate Data Store. The grid cell nearest to the city lies in the foothills (mean surface pressure 842 hPa), so we used the valley-floor cell at 43.00 N, 74.50 E (931 hPa) as the main cell and the foothill cell as a check. Pressure-level temperature (six-hourly) gave three inversion features: potential temperature difference between 850 hPa and the surface, and temperature differences of 850 and 925 hPa against 2 m temperature.

**Model and groups.** LightGBM forecast PM2.5 24 hours ahead from PM2.5 lags and calendar variables (base) plus five weather groups: wind, temperature and humidity, pressure, boundary layer height, and inversion. In the diagnostic mode the weather at the target hour is used; in the strict mode only weather known at issue time is used.

**Evaluation.** We ran a walk-forward test over four winters (2020/21 to 2023/24), training each time on data before 1 December. An episode day is a winter day above the 90th percentile of winter daily means in the training data: 57 of 349 winter days. For each group we removed it from the full model and added it to the base model, and measured the change in MAE. Intervals come from a block bootstrap (seven-day blocks), and paired comparisons use the Diebold-Mariano test with Holm correction within each day set and mode. SHAP values were summed by group. We used five seeds throughout. Settings, code and decisions are in the repository; the baseline was reproduced exactly from a clean clone.

## 3. Results

**Baseline.** On the pooled test period (2023-01-01 to 2024-06-30) the weather at the target hour lowered MAE from 19.7 to 18.4 ug/m3 over all hours and from 160.9 to 140.4 during episode hours, compared with LightGBM without weather. Persistence gave 20.0 and 151.5 ug/m3.

**Weather helps, most on episode days.** In the walk-forward test, adding all weather groups to the base model lowered MAE by 6.99 ug/m3 over winter days (95% interval 3.78 to 10.60) and by 25.43 on episode days (16.36 to 38.51). The Diebold-Mariano test agreed (7.19 and 26.30 ug/m3, significant after correction). With weather known only at issue time (strict mode) the gains were smaller (4.47 and 16.86 ug/m3) but still significant.

**Which groups matter.** Removing wind raised MAE by 1.79 ug/m3 over winter days and by 5.25 on episode days, significant in every day set. Removing temperature and humidity raised MAE by 5.39 on episode days (significant) but not over all winter days (1.16, interval including zero). Removing the inversion group raised MAE by 0.60 over winter days (significant) and by 0.64 on episode days (not significant). Removing boundary layer height (0.14 and 0.43) or pressure (-0.07 and 0.45) never made a significant difference. Adding boundary layer height alone to the base model helped slightly over winter days (0.60 ug/m3) but not on episode days. In the strict mode no removal was significant, although adding wind, temperature and humidity, or pressure to the base model was.

Table 1 summarises the unique and stand-alone contribution of each group (change in MAE in ug/m3, walk-forward, weather at the target hour; * means the interval excludes zero).

| Group | Remove, winter days | Remove, episode days | Add, episode days |
|---|---|---|---|
| Wind | +1.79 * | +5.25 * | +11.33 * |
| Temperature + humidity | +1.16 | +5.39 * | +14.44 * |
| Inversion | +0.60 * | +0.64 | +6.97 * |
| Pressure | -0.07 | +0.45 | +7.57 * |
| Boundary layer height | +0.14 | +0.43 | +1.31 |

**What the model uses.** On episode days, PM2.5 history accounted for 50.5% of mean absolute SHAP value, temperature and humidity 22.1%, wind 9.6%, calendar variables 9.0%, inversion 4.1%, pressure 3.4% and boundary layer height 1.4%. Boundary layer height was the weakest group in every winter and in both modes. Group ranks were stable across seeds (Spearman 0.98-1.00) and across winters (0.92 over normal days; 0.96 on episode days, available for two winters only). In the strict mode wind fell to 5.7% and pressure rose to 15.4%.

**Robustness.** A second ERA5 cell gave a similar total weather gain but different effect sizes for single groups. Shifting the weather by one hour in either direction changed MAE only slightly and did not change which groups matter.

## 4. Discussion and limitations

H3 is supported: the weather gain is about 3.6 times larger on episode days (25.43 against 6.99 ug/m3), and the SHAP ranking is stable. H2 is partly supported: the inversion proxy has a small but reliable unique contribution over winter days, not on episode days. H1 is not supported: boundary layer height added almost nothing, in the ablation, the tests and SHAP. This does not mean the boundary layer is physically unimportant. Plausible reasons, which we did not test, are that hour and month already encode its daily and seasonal cycle, that it is correlated with wind and temperature, and that a 28 km grid cannot resolve valley-scale mixing.

The ablation and SHAP agree on the main groups, which strengthens the picture, but they describe the model, not the atmosphere. Temperature and humidity also reflect heating demand, so their importance may partly reflect emissions that are absent from the features. The contrast between modes matters for use: the importance of wind belongs to weather at the target hour, and a real forecast without future weather relies more on pressure, a slowly changing sign of stagnant conditions.

Two practical points follow. First, the large gain from adding pressure or temperature and humidity to the base model, contrasted with a near-zero loss when pressure is removed from the full model, shows that these groups overlap with others: the same information can be reached through several routes, so the "add" results should be read as evidence of usefulness, not of uniqueness. Second, the episode results depend on very few events, so a single unusual winter could change the ranking of groups; this is why we report intervals and tests and avoid strong wording.

Our results are preliminary. Only 57 episode days are available, mostly from two winters, so "not significant" means "not shown". Multiple-comparison correction covers each day set and mode separately, not all tests together. ERA5 smooths valley inversions, group effects depend on the grid cell, pressure-level data are six-hourly and interpolated in the diagnostic mode, and the time label of the PM2.5 hours (start or end of the hour) is unverified. There is a single monitor, and local sources such as fireworks affect single hours.

## 5. Conclusion

Weather known at the target hour significantly lowers winter PM2.5 forecast error in Bishkek, by 7.0 ug/m3 over winter days and 25.4 ug/m3 on episode days. Wind and temperature with humidity carry most of the weather information, an inversion proxy adds a small reliable contribution, and boundary layer height adds almost nothing in this setup. These findings should be confirmed with more winters, with emission information such as heating-season indicators, and with finer-resolution meteorology that can resolve inversions in the valley. For forecasting practice the main message is that wind, temperature and humidity are the weather inputs worth securing first, while a coarse boundary layer height adds little once hour and season are known.

## References

Guttikunda, S. K. et al. (2024). Mapping PM2.5 sources and emission management options for Bishkek, Kyrgyzstan. Air, 2(4), 362-379.
Isaev, E. et al. (2022). Impact of climate change and air pollution forecasting using machine learning techniques in Bishkek. Aerosol and Air Quality Research. https://doi.org/10.4209/aaqr.210336
Stirnberg, R. et al. (2021). Meteorology-driven variability of air pollution (PM1) revealed with explainable machine learning. Atmospheric Chemistry and Physics, 21, 3919-3948.
Tursumbayeva, M. et al. (2022). Planetary boundary layer and its relationship with PM2.5 concentrations in Almaty, Kazakhstan. Aerosol and Air Quality Research. https://doi.org/10.4209/aaqr.210294
Wang, Z. et al. (2023). Estimation of PM2.5 concentrations with high spatiotemporal resolution in Beijing using the ERA5 dataset and machine learning models. Advances in Space Research.
