import sys
import numpy as np
import pandas as pd

tag = sys.argv[1] if len(sys.argv) > 1 else "43.00_74.50"
pm = pd.read_csv("data/processed/pm25_clean_hourly.csv", parse_dates=["time_local", "time_utc"])
era = pd.read_csv(f"data/processed/era5_hourly_c{tag}.csv", parse_dates=["time_utc"])

era["t2m_c"] = era["t2m"] - 273.15
era["d2m_c"] = era["d2m"] - 273.15
era["ws"] = np.hypot(era["u10"], era["v10"])
es = lambda T: 6.112 * np.exp(17.62 * T / (243.12 + T))
era["rh"] = 100 * es(era["d2m_c"]) / es(era["t2m_c"])
era["sp_hpa"] = era["sp"] / 100
era["ventilation"] = era["blh"] * era["ws"]

df = pm.merge(era, on="time_utc", how="left").set_index("time_local")
print(f"cell {tag}: rows={len(df)} | rows without ERA5={int(df['blh'].isna().sum())} | PM2.5 missing={int(df['pm25'].isna().sum())}")
df.to_csv(f"data/processed/merged_hourly_c{tag}.csv")
print(f"Saved data/processed/merged_hourly_c{tag}.csv")