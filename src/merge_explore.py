import numpy as np
import pandas as pd

pm = pd.read_csv("data/processed/pm25_clean_hourly.csv", parse_dates=["time_local", "time_utc"])
era = pd.read_csv("data/processed/era5_hourly_c43.00_74.50.csv", parse_dates=["time_utc"])

# Derived weather variables
era["t2m_c"] = era["t2m"] - 273.15
era["d2m_c"] = era["d2m"] - 273.15
era["ws"] = np.hypot(era["u10"], era["v10"])
es = lambda T: 6.112 * np.exp(17.62 * T / (243.12 + T))
era["rh"] = 100 * es(era["d2m_c"]) / es(era["t2m_c"])
era["sp_hpa"] = era["sp"] / 100
era["ventilation"] = era["blh"] * era["ws"]

# Merge on UTC time
df = pm.merge(era, on="time_utc", how="left").set_index("time_local")
print("Rows:", len(df), "| rows without ERA5:", int(df["blh"].isna().sum()))
print("PM2.5 missing:", int(df["pm25"].isna().sum()))
df.to_csv("data/processed/merged_hourly.csv")

# 1. Spearman correlation with PM2.5 in winter (Dec-Feb), hourly
w = df[df.index.month.isin([12, 1, 2])]
cols = ["blh", "ws", "t2m_c", "rh", "sp_hpa", "ventilation"]
print("\nSpearman correlation with PM2.5, winter hours:")
print(w[["pm25"] + cols].corr(method="spearman")["pm25"].drop("pm25").round(2))

# 2. Time alignment check: correlation of PM2.5 with BLH shifted by k hours
print("\nWinter Spearman corr of PM2.5 with BLH shifted by k hours (k>0: weather from k hours earlier):")
for k in range(-3, 4):
    print(k, round(w["pm25"].corr(df["blh"].shift(k).loc[w.index], method="spearman"), 3))

# 3. Episode vs normal winter days (provisional rule: P90 of winter daily PM2.5, 2019-2022)
g = df.resample("D")
daily = pd.DataFrame({"pm25": g["pm25"].mean(), "n": g["pm25"].count(),
                      "blh": g["blh"].mean(), "ws": g["ws"].mean(),
                      "t2m": g["t2m_c"].mean(), "rh": g["rh"].mean()})
daily.loc[daily["n"] < 18, "pm25"] = np.nan
winter = daily[daily.index.month.isin([12, 1, 2])].dropna(subset=["pm25"]).copy()
thr = winter[winter.index.year <= 2022]["pm25"].quantile(0.90)
winter["episode"] = winter["pm25"] > thr
print(f"\nEpisode threshold (P90 of winter days up to 2022): {thr:.1f} ug/m3")
print("Episode days per year:")
print(winter.groupby(winter.index.year)["episode"].sum())
print("\nMean daily weather, episode vs normal winter days:")
print(winter.groupby("episode")[["pm25", "blh", "ws", "t2m", "rh"]].mean().round(1))