import numpy as np
import pandas as pd

TAG = "43.00_74.50"
era = pd.read_csv(f"data/processed/era5_hourly_c{TAG}.csv", parse_dates=["time_utc"], index_col="time_utc")
pl = pd.read_csv(f"data/processed/era5_pl_c{TAG}.csv", parse_dates=["time_utc"], index_col="time_utc")

# 6-hourly pressure-level temperature placed on the hourly grid
pl = pl.reindex(era.index)
observed = pl["t850"].notna()
plh = pl[["t925", "t850", "t700"]].interpolate(method="time", limit=5, limit_area="inside")

p_s = era["sp"] / 100.0                           # surface pressure, hPa
theta = lambda T, p: T * (1000.0 / p) ** 0.2857    # potential temperature, K

feat = pd.DataFrame(index=era.index)
feat["d_theta850"] = theta(plh["t850"], 850.0) - theta(era["t2m"], p_s)
feat["d_t850"] = plh["t850"] - era["t2m"]
feat["d_t925"] = (plh["t925"] - era["t2m"]).where(p_s - 925.0 >= 5.0)
feat["inv850"] = (feat["d_t850"] > 0).astype(float).where(feat["d_t850"].notna())
feat["observed"] = observed.astype(int)           # 1 = real 6-hourly time, 0 = interpolated
feat.to_csv("data/processed/inversion_hourly.csv")

print("Hours:", len(feat), "| missing d_theta850:", int(feat["d_theta850"].isna().sum()))
print("Share of hours with 925 hPa above ground (>=5 hPa):", round(float((p_s - 925 >= 5).mean()) * 100, 1), "%")
print("Surface pressure quantiles (hPa):", p_s.quantile([0.01, 0.1, 0.5, 0.9]).round(1).to_dict())

# Link with PM2.5 at the real 6-hourly times only (no interpolation), winter
pm = pd.read_csv("data/processed/pm25_clean_hourly.csv", parse_dates=["time_local", "time_utc"])
d = pm.merge(feat, left_on="time_utc", right_index=True, how="left")
w = d[(d["observed"] == 1) & d["time_local"].dt.month.isin([12, 1, 2])].dropna(subset=["pm25", "d_theta850"])
print("\nWinter, real 6-hourly times: n =", len(w))
print("Spearman with PM2.5:")
print(w[["d_theta850", "d_t850", "d_t925"]].corrwith(w["pm25"], method="spearman").round(2))
print("\nShare of winter times with T850 > t2m (temperature inversion):",
      round(float(w["inv850"].mean()) * 100, 1), "%")
print("Median PM2.5 (ug/m3) with and without inversion:")
print(w.groupby("inv850")["pm25"].median().round(1))
print("\nMedian PM2.5 by local hour and inversion:")
print(w.assign(hour=w["time_local"].dt.hour).groupby(["hour", "inv850"])["pm25"].median().round(1).unstack())
print("\nSaved: data/processed/inversion_hourly.csv")