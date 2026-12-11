import zipfile
from pathlib import Path
import pandas as pd
import xarray as xr

RAW = Path("data/raw")
TS = RAW / "ts"
TS.mkdir(exist_ok=True)
Path("data/processed").mkdir(parents=True, exist_ok=True)

# 1. Unpack: the downloaded .nc files are zip archives
for f in sorted(RAW.glob("era5_ts_*.nc")):
    period = f.stem.replace("era5_ts_", "")
    out = TS / f"era5_ts_{period}.nc"
    if out.exists():
        print("already unpacked:", out.name)
        continue
    with zipfile.ZipFile(f) as z:
        names = z.namelist()
        with z.open(names[0]) as src, open(out, "wb") as dst:
            dst.write(src.read())
    print("unpacked:", out.name)

# 2. Open, check and merge
frames = []
for f in sorted(TS.glob("era5_ts_*.nc")):
    ds = xr.open_dataset(f)
    print("\n", f.name, "| dims:", dict(ds.sizes), "| vars:", list(ds.data_vars))
    for c in ("latitude", "longitude"):
        if c in ds.coords:
            print("   ", c, ds[c].values.ravel()[:3])
    df = ds.to_dataframe().reset_index()
    ds.close()
    frames.append(df)

df = pd.concat(frames, ignore_index=True)
tcol = "valid_time" if "valid_time" in df.columns else "time"
df = df.rename(columns={tcol: "time_utc"})
keep = ["time_utc"] + [c for c in ["u10", "v10", "d2m", "t2m", "blh", "sp"] if c in df.columns]
df = df[keep].drop_duplicates("time_utc").sort_values("time_utc").set_index("time_utc")

print("\nMerged:", df.index.min(), "->", df.index.max(), "| rows:", len(df))
print("Expected rows for 2019-2024: 52608")
print("Missing hours:", len(pd.date_range(df.index.min(), df.index.max(), freq="h")) - len(df))
print("\nDescribe (raw units: K, m/s, Pa, m):")
print(df.describe().round(2).T[["count", "mean", "min", "max"]])

df.to_csv("data/processed/era5_hourly_raw.csv")
print("\nSaved: data/processed/era5_hourly_raw.csv")