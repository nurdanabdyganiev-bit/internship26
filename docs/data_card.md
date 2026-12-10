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

# ERA5 part: to be added after download