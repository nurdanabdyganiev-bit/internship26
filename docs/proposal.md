# A3 Proposal: ERA5 weather-feature ablation and explainability for winter PM2.5 in Bishkek

Intern: Nurdan Abdyganiev (I03) | Track A | Mentor: Tauheed Khan | Date: 2026-12-11

## 1. Research question
Which groups of ERA5 weather features carry the predictive information for winter PM2.5 in Bishkek, and does their importance change during pollution episodes?

## 2. Background and gap
Winter PM2.5 in Bishkek is driven mainly by coal heating emissions (Guttikunda et al., 2024) and accumulates under temperature inversions and stagnant air (Isaev et al., 2022). Studies from Almaty, North China and Paris link low boundary-layer height, weak wind and cold weather to winter episodes (Tursumbayeva et al., 2022; Li et al., 2020; Stirnberg et al., 2021). In the 9 papers reviewed, no systematic feature-group ablation with SHAP stability analysis for Bishkek was found.

## 3. Hypotheses
- H1: Removing the boundary-layer-height group causes the largest increase in MAE among the weather groups on episode days.
- H2: An inversion proxy from ERA5 pressure-level temperature adds information beyond boundary-layer height.
- H3: Weather features matter more on episode days than on normal winter days, and the SHAP ranking is stable across random seeds.

## 4. Data
- PM2.5: US Embassy Bishkek (AirNow), hourly, 2019-02-06 to 2024-12-31, cleaned with documented rules (see docs/data_card.md).
- ERA5 time series (Copernicus CDS), hourly, same period: boundary layer height, 2 m temperature and dewpoint, 10 m wind, surface pressure; main grid cell 43.00 N, 74.50 E (valley floor), check cell 42.75 N, 74.50 E (foothills).
- Pressure-level temperature for the inversion proxy: requested, pending (queue).

## 5. Method
- Task: 24-hour-ahead hourly PM2.5 forecast; training up to 2022-12-31, test 2023-01-01 to 2024-06-30 (to be confirmed with the mentor).
- Model: LightGBM with PM2.5 lags and calendar features as base; weather groups: boundary layer height, wind and ventilation, temperature and humidity, pressure, inversion.
- Ablation: leave-one-group-out and add-one-group-in; metric Delta-MAE; 5 seeds; Diebold-Mariano test.
- Episodes: winter day above the 90th percentile of winter daily PM2.5 in training years; sensitivity check with a fixed 100 ug/m3 threshold.
- Explainability: SHAP (TreeExplainer) by feature group, episode vs normal days; SHAP rank stability across seeds.

## 6. Baseline results (v0, one seed)
| Model | MAE all | MAE winter | MAE episode |
|---|---|---|---|
| Persistence | 20.0 | 43.5 | 154.1 |
| LightGBM, lags + calendar | 19.6 | 43.8 | 162.3 |
| LightGBM, lags + calendar + weather | 19.3 | 43.2 | 142.9 |

Weather features reduce the episode MAE by about 12%; differences are not yet tested statistically.

## 7. Risks
- Only about 9 episode days in the test period; walk-forward analysis over several winters may be needed.
- The ERA5 grid (about 28 km) smooths valley inversions, and results depend on the chosen cell.
- Emissions are not in the feature set, so weather explains only part of the variation; no causal claims.
- Pressure-level data may arrive late.

## 8. Plan
- Week 2: freeze config, reproduce baseline, run main experiments, results table v1, lightning talk.
- Week 3: group ablation with 5 seeds, SHAP, final figures, peer review.
- Week 4: 1,500-word section, poster, talk, release v1.0, handover note.

## 9. Open questions for the mentor
1. Explanatory mode (weather at the target hour) or forecast mode (weather at issue time only)?
2. Confirm the test period and episode definition.
3. Confirm main ERA5 cell 43.00 N, 74.50 E.