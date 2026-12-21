# Design decisions (A3)

Decided by the intern; the mentor allowed free choice ("do as you see fit, make it work properly"). Date: 2026-12-14.

## D1. Task and split
- Hourly PM2.5, forecast horizon 24 h.
- Main split: train up to 2022-12-31, test 2023-01-01 to 2024-06-30 (same as the track benchmark).
- Extra analysis (walk-forward): expanding training window, one fold per winter (Dec-Feb), to get more episode days than the single test period holds (about 9).

## D2. Weather mode
- Primary: weather at the target hour ("diagnostic" mode). It answers the research question: which weather groups explain PM2.5 variation.
- Secondary: weather known at the issue time only ("strict" mode), reported as a robustness check without future information.
- Both are controlled by one config option (`weather_mode`).

## D3. ERA5 cell
- Main cell: 43.00 N, 74.50 E (valley floor, mean surface pressure 931 hPa).
- Check cell: 42.75 N, 74.50 E (foothills, 842 hPa). Main conclusions must hold in both.

## D4. Episode definition
- Winter day (Dec-Feb) with daily mean PM2.5 above the 90th percentile of winter daily means in the training years; a daily mean needs at least 18 valid hours.
- Sensitivity: 75th percentile and a fixed 100 ug/m3 threshold.

## D5. Model and metrics
- LightGBM with the default squared-error loss; sensitivity run with L1 loss.
- Metrics: MAE (main), RMSE; Delta-MAE for ablation.
- 5 seeds: 42-46. Paired comparison with the Diebold-Mariano test.

## D6. Feature groups
- Base: PM2.5 lags and 24 h mean, calendar (hour, weekday, month, heating season).
- Weather groups: boundary layer height; wind (speed and components); temperature and humidity; pressure; inversion.
- The ventilation proxy (BLH x wind) is not part of any group, because it would carry boundary layer information when the BLH group is removed; it is tested as a separate experiment.
- Ablation: leave-one-group-out and add-one-group-in (groups are correlated, so both are reported).

## D7. Inversion proxy
- ERA5 pressure-level time series (6-hourly: 00, 06, 12, 18 UTC), main cell.
- Features: potential temperature difference between 850 hPa and the surface, temperature difference T850 - t2m, and T925 - t2m (only when 925 hPa is at least 5 hPa above the surface pressure; true in about 52% of hours).
- Diagnostic mode: linear interpolation to hourly values. Strict mode: last known value (no interpolation, because interpolation uses a future point).
- Limitation: ERA5 (28 km) does not resolve shallow valley inversions; 850 hPa is about 870 m above the ground.

## D8. Open data issues
- PM2.5 time label (start or end of hour) is not verified: sensitivity run with the weather shifted by +/-1 h.

## D9. Walk-forward evaluation (added 2026-12-14)
- Four winter folds (Dec-Feb 2020/21 to 2023/24); each model is trained only on data before 1 December of its winter, so the episode threshold (P90 of winter daily PM2.5) and the model use no future information.
- Episode days: 57 (P90 rule) and 67 (fixed 100 ug/m3 rule), concentrated in winters 2020/21 and 2022/23.
- Uncertainty: 7-day block bootstrap over days (2,000 resamples), seed-averaged forecasts (3 seeds in this run; 5 seeds for final tables).
- No multiple-comparison correction; only effects that repeat across modes and episode definitions are treated as robust.
- The temperature and humidity group also reflects heating demand (emissions), so it cannot be read as a purely meteorological effect.

## D11. Explainability setup (added 2026-12-16)
- SHAP (TreeExplainer) for the full LightGBM model in each of the four walk-forward winters (trained on data before 1 December), 5 seeds, weather at the target hour.
- Feature-group contribution = sum of the SHAP values of the group's features; importance = mean absolute value, reported for episode days (P90 rule, 1,309 hours) and other winter days (6,796 hours).
- Seed stability: Spearman correlation of group (feature) ranks between seeds and top-k overlap. Stability across winters is computed separately (run_shap_folds.py).
- Reading caveats: SHAP is in ug/m3 and scales with the PM2.5 level, so episode/normal ratios are compared with the overall ratio (about 2.7); correlated features (temperature and dewpoint; wind components) share credit, so conclusions are drawn at group level; SHAP describes the model, not atmospheric causes.
- Stability across winters (1 seed): the order of the weather groups below the top two is the same in all four winters (inversion > pressure > boundary layer height); temperature/humidity and wind alternate in the first place. Rank correlation across winters: 0.92 on normal days (4 winters); episode days are available in only two winters (2020/21 and 2022/23), with identical order. In 2020/21 the episode threshold (90.4 ug/m3) comes from one previous winter and is much lower than in later winters (141-172 ug/m3), so that winter's "episodes" are milder.

## D12. Significance testing (added 2026-12-21)
- Diebold-Mariano test on daily mean absolute errors of seed-averaged forecasts (Newey-West lag 7 days), for the walk-forward winters; Holm correction over the 11 comparisons within each (mode, day set). Results: `results/dm_diagnostic.csv`, `results/dm_strict.csv`.
- Reading: "remove from the full model" tests a group's unique contribution (stricter); "add to the base" tests whether it carries useful information (easier for correlated groups). Main conclusions use "remove"; "add" is supporting evidence.
- Holm is not applied across the three day sets or the two weather modes, so multiplicity is only partly controlled. With 57 episode days (two winters) power is low: "not significant" means "not shown".
- Results (diagnostic): all weather vs base significant in every set; wind significant in both variants everywhere; temperature + humidity unique contribution significant on episode days (and days above 100 ug/m3) but not over all winter days; inversion unique contribution significant over winter days only; boundary layer height: removal never significant (H1 not supported); pressure never significant.
