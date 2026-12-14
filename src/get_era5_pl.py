import zipfile
from pathlib import Path
import cdsapi
import pandas as pd
import xarray as xr

LAT, LON = 43.0, 74.5
TAG = f"{LAT:.2f}_{LON:.2f}"
RAW = Path("data/raw") / f"pl_{TAG}"
RAW.mkdir(parents=True, exist_ok=True)
Path("data/processed").mkdir(parents=True, exist_ok=True)

DATASET = "reanalysis-era5-pressure-levels-timeseries"
LEVELS = [925, 900, 850, 800, 700]
CHUNKS = [("2019-01-01", "2020-12-31"), ("2021-01-01", "2022-12-31"),
          ("2023-01-01", "2024-12-31")]

client = cdsapi.Client()


def too_large(err):
    t = str(err).lower()
    return "cost limits" in t or "too large" in t


def fetch(start, end):
    """Download one period (skips if already on disk); returns list of .nc files."""
    nc = RAW / f"era5_pl_{start}_{end}.nc"
    if nc.exists():
        print(f"{start} to {end}: already downloaded, skipping")
        return [nc]
    zp = RAW / f"{start}_{end}.zip"
    request = {"variable": ["geopotential", "temperature"],
               "location": {"longitude": LON, "latitude": LAT},
               "date": [f"{start}/{end}"], "data_format": "netcdf"}
    print(f"{start} to {end}: requesting ...", flush=True)
    try:
        client.retrieve(DATASET, request, str(zp))
    except Exception as err:
        if too_large(err) and start[:4] != end[:4]:
            print("  too large, splitting by year")
            out = []
            for y in range(int(start[:4]), int(end[:4]) + 1):
                out += fetch(f"{y}-01-01", f"{y}-12-31")
            return out
        raise
    if zipfile.is_zipfile(zp):
        with zipfile.ZipFile(zp) as z, z.open(z.namelist()[0]) as src:
            nc.write_bytes(src.read())
        zp.unlink()
    else:
        zp.rename(nc)
    return [nc]


files = []
for s, e in CHUNKS:
    files += fetch(s, e)

frames = []
for f in sorted(files):
    ds = xr.open_dataset(f)
    lev = [d for d in ds.dims if "level" in d.lower()][0]      # 'pressureLevel' in these files
    print(f.name, "| dims:", dict(ds.sizes), "| vars:", list(ds.data_vars),
          "| cell:", ds["latitude"].values.ravel()[:1], ds["longitude"].values.ravel()[:1])
    levels_in_file = [int(x) for x in ds[lev].values]
    use = [l for l in LEVELS if l in levels_in_file]
    t = ds["t"].sel({lev: use}).to_series().unstack(lev)
    z = (ds["z"].sel({lev: use}) / 9.80665).to_series().unstack(lev)   # geopotential height, m
    t.columns = [f"t{int(c)}" for c in t.columns]
    z.columns = [f"zh{int(c)}" for c in z.columns]
    both = pd.concat([t, z], axis=1)
    both.index.name = "time_utc"
    frames.append(both)
    ds.close()

df = pd.concat(frames).sort_index()
df = df[~df.index.duplicated()]
df.to_csv(f"data/processed/era5_pl_c{TAG}.csv")

print("\nRows:", len(df), "| (hourly would be 52608, 6-hourly 8766) |", df.index.min(), "->", df.index.max())
print("Median time step:", df.index.to_series().diff().median())
print("Hours of day (UTC) present:", sorted(df.index.hour.unique()))
print("\nMean temperature (K) and mean geopotential height (m) by level:")
print(df.mean().round(1))
print("\nSaved:", f"data/processed/era5_pl_c{TAG}.csv")