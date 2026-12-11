import pandas as pd

df = pd.read_csv("data/processed/pm25_hourly.csv", parse_dates=["time_local"], index_col="time_local")
s = df["pm25"]

print("Negative values:", (s < 0).sum())
print(s[s < 0].describe().round(2))

print("\nTop 15 highest values with neighbours (prev, value, next):")
top = s.nlargest(15)
for t, v in top.items():
    prev = s.get(t - pd.Timedelta(hours=1))
    nxt = s.get(t + pd.Timedelta(hours=1))
    print(t, "| prev:", prev, "| value:", v, "| next:", nxt)

print("\nValues above 500:", (s > 500).sum(), "| above 300:", (s > 300).sum())

# Longest gaps of missing values
isna = s.isna()
grp = (isna != isna.shift()).cumsum()
gaps = isna.groupby(grp).agg(["first", "size"])
gap_starts = s.index.to_series().groupby(grp).first()
gaps["start"] = gap_starts
long_gaps = gaps[gaps["first"]].sort_values("size", ascending=False).head(10)
print("\nLongest gaps (hours):")
print(long_gaps[["start", "size"]])