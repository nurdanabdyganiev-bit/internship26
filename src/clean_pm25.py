import numpy as np
import pandas as pd

df = pd.read_csv("data/processed/pm25_hourly.csv",
                 parse_dates=["time_local", "time_utc"], index_col="time_local")

# 0. Keep the study period (2025 is partial: data sharing stopped on 4 Mar 2025)
df = df.loc["2019-02-06 06:00":"2024-12-31 23:00"].copy()
s = df["pm25"].copy()
print("Hours:", len(s), "| missing before:", int(s.isna().sum()))

# 1. Negative values = instrument noise near zero -> set to 0
neg = s < 0
print("Negative values set to 0:", int(neg.sum()))
s[neg] = 0.0

# 2. Isolated spikes: >200 and more than 5x both neighbours -> NaN
spike = (s > 200) & (s > 5 * s.shift(1)) & (s > 5 * s.shift(-1))
print("Isolated spikes removed:", int(spike.sum()))
print(s[spike])
s[spike] = np.nan

df["pm25"] = s
df.to_csv("data/processed/pm25_clean_hourly.csv")

# 3. Daily mean (needs at least 18 valid hours out of 24)
d = s.resample("D").agg(["mean", "count"])
d["pm25_daily"] = d["mean"].where(d["count"] >= 18)
d[["pm25_daily", "count"]].to_csv("data/processed/pm25_daily.csv")

print("\nDays:", len(d), "| valid days:", int(d["pm25_daily"].notna().sum()),
      "| missing days:", int(d["pm25_daily"].isna().sum()))

winter = d.loc[d.index.month.isin([12, 1, 2]), "pm25_daily"].dropna()
print("\nWinter (Dec-Feb) daily mean, quantiles:")
print(winter.quantile([0.5, 0.75, 0.9, 0.95]).round(1))
print("Winter days:", len(winter))
print("\nDaily mean by year, winter share of days above 100 ug/m3 (%):")
print((winter.gt(100).groupby(winter.index.year).mean() * 100).round(0))
print("\nSaved: data/processed/pm25_clean_hourly.csv and pm25_daily.csv")