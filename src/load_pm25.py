from pathlib import Path
import pandas as pd

RAW = Path("data/raw")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

# 1. Read all yearly files
files = sorted(RAW.glob("Bishkek_PM2.5_*_YTD.csv"))
print("Files:", [f.name for f in files])
df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
print("Rows read:", len(df))

# 2. Parse local time and rename columns
df["time_local"] = pd.to_datetime(df["Date (LT)"], format="%Y-%m-%d %I:%M %p")
df = df.rename(columns={"Raw Conc.": "pm25_raw", "QC Name": "qc"})
print("\nQC flags:\n", df["qc"].value_counts())

# 3. Missing values: -999 and non-Valid rows become NaN
df["pm25"] = df["pm25_raw"].where((df["pm25_raw"] != -999) & (df["qc"] == "Valid"))

# 4. Remove duplicate timestamps, sort, build a complete hourly index
n_dup = df["time_local"].duplicated().sum()
print("Duplicate timestamps:", n_dup)
df = df.drop_duplicates("time_local").sort_values("time_local")
full = pd.date_range(df["time_local"].min(), df["time_local"].max(), freq="h")
s = df.set_index("time_local")["pm25"].reindex(full)
out = s.to_frame("pm25")
out.index.name = "time_local"

# 5. Add UTC time (Bishkek is UTC+6, ERA5 is in UTC)
out["time_utc"] = out.index.tz_localize("Asia/Bishkek").tz_convert("UTC").tz_localize(None)
out.to_csv(OUT / "pm25_hourly.csv")

# 6. Summary
print("\nPeriod:", out.index.min(), "->", out.index.max(), "| hours:", len(out))
print("\nMissing share by year (%):")
print((out["pm25"].isna().groupby(out.index.year).mean() * 100).round(1))
print("\nMean PM2.5 by month (ug/m3):")
print(out["pm25"].groupby(out.index.month).mean().round(1))
print("\nDescribe:\n", out["pm25"].describe().round(1))
print("\nSaved:", OUT / "pm25_hourly.csv")