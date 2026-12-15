# Data card (A3): PM2.5 part

## PM2.5, US Embassy Bishkek (AirNow, U.S. Department of State)
- Files: Bishkek_PM2.5_<year>_YTD.csv, years 2019-2024 used (2025 not used, partial)
- Variable: `Raw Conc.` (ug/m3), hourly. NowCast concentration is not used.
- Period used: 2019-02-06 06:00 to 2024-12-31 23:00 (local time), 51,738 hours
- Time zone: local time, Asia/Bishkek (UTC+6). A UTC column is added for merging with ERA5.
- Time label: whether the hour label marks the start or the end of the hour is to be verified in AirNow documentation.
- Data status: AirNow notes that such data are preliminary and not fully validated.
- Access: Drive (not in GitHub): /Data/

### Cleaning rules (src/clean_pm25.py)
1. `-999` and rows with QC flag other than Valid (Missing, Invalid, Suspect) become missing.
2. 3 duplicate timestamps removed; complete hourly index created.
3. Negative values (1,259 h, between -5 and -1 ug/m3, instrument noise) set to 0.
4. Isolated spikes (value > 200 and more than 5x both neighbours) set to missing: 10 hours (includes New Year fireworks, 2024-01-01 01:00).
5. Long gaps are not filled.
6. Daily mean only if at least 18 valid hours.

### Summary
- Missing before spike removal: 2,086 h (about 4%); valid daily means: 2,053 of 2,156 days.
- Winter (Dec-Feb) daily mean quantiles: median 42.7, P75 74.7, P90 141.1, P95 208.0 ug/m3.
- Winter days above 100 ug/m3: 13% (2019), 19% (2020), 28% (2021), 17% (2022), 18% (2023), 2% (2024).

### Known issues
- AirNow embassy data sharing stopped on 4 March 2025; no newer data.
- Single station (point measurement); local sources such as fireworks affect single hours.
- Strong year-to-year variation in winter pollution (2024 winter low): test results depend on the winter included.
- Episode definition (to be confirmed with mentor): winter day above the 90th percentile of winter daily PM2.5 in the training years (2019-2022); sensitivity check with a fixed 100 ug/m3 threshold.

## ERA5 (Copernicus Climate Data Store)
- Dataset: ERA5 hourly time-series data on single levels (`reanalysis-era5-single-levels-timeseries`), nearest-grid-cell extraction.
- Variables: 10 m u and v wind, 2 m temperature, 2 m dewpoint, boundary layer height (BLH), surface pressure.
- Period: 2019-01-01 to 2024-12-31, hourly, UTC, 52,608 steps, no gaps.
- Main cell: 43.00 N, 74.50 E (valley floor north of the city; mean surface pressure 931 hPa).
- Check cell: 42.75 N, 74.50 E (nearest cell to the city centre, but in the foothills; mean surface pressure 842 hPa, about 1,500 m model height).
- Why not the nearest cell: Bishkek (about 42.87 N, 74.59 E, about 800 m) lies between two grid rows. The southern row is much higher and colder; January 2023 mean BLH was 87-119 m in the 43.00 N row and 45-59 m in the 42.75 N row.
- Derived: wind speed, relative humidity (from 2 m temperature and dewpoint), ventilation proxy (BLH x wind speed).
- Pressure-level temperature (for an inversion proxy): requested, in queue.

## Pressure-level temperature (inversion proxy)
- Dataset: ERA5 hourly time-series data on pressure levels, main cell 43.00 N, 74.50 E, 2019-2024. The dataset delivers 6-hourly steps (00, 06, 12, 18 UTC), 8,768 steps; levels used: 925, 850, 700 hPa (925 hPa is above ground in only about 52% of hours).
- Features: potential temperature difference 850 hPa minus surface, T850 - t2m, T925 - t2m (when valid).
- Diagnostic mode: linear interpolation to hourly values (marked by `observed` = 0); strict mode: last known value.
- Not valid for the check cell 42.75 N (850 hPa is below ground); the check keeps the inversion features of the main cell.

## Robustness checks (see results/robustness.csv)
- Second ERA5 cell (42.75 N, 74.50 E), weather taken from this cell.
- Weather shifted by -1 h and +1 h to test the unverified PM2.5 time label.
## Known issues (ERA5)
- 0.25 degree grid (about 28 km) cannot resolve valley-floor inversions; BLH and temperature are smoothed.
- Cell choice changes weather features; main results are checked with the second cell.
- Time label of the PM2.5 hours (start or end of hour) is unverified; sensitivity check with +/-1 h shift planned.
- Episode definition gives only about 10 episode days in the test period (Jan-Feb 2023, Dec 2023, Jan-Feb 2024); a walk-forward analysis over several winters is considered.
