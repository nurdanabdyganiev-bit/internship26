import sys
import zipfile
from pathlib import Path
import cdsapi
import pandas as pd
import xarray as xr

lat, lon = float(sys.argv[1]), float(sys.argv[2])
tag = f"{lat:.2f}_{lon:.2f}"
RAW = Path("data/raw") / f"ts_{tag}"
RAW.mkdir(parents=True, exist_ok=True)
Path("data/processed").mkdir(parents=True, exist_ok=True)

DATASET = "reanalysis-era5-single-levels-timeseries"
VARIABLES = ["10m_u_component_of_wind", "10m_v_component_of_wind",
             "2m_dewpoint_temperature", "2m_temperature",
             "boundary_layer_height", "surface_pressure"]
CHUNKS = [("2019-01-01", "2020-12-31"), ("2021-01-01", "2022-12-31"),
          ("2023-01-01", "2024-12-31")]

client = cdsapi.Client()
frames = []
for start, end in CHUNKS:
    nc = RAW / f"era5_ts_{start}_{end}.nc"
    if not nc.exists():
        zp = RAW / f"{start}_{end}.zip"
        request = {"variable": VARIABLES,
                   "location": {"longitude": lon, "latitude": lat},
                   "date": [f"{start}/{end}"], "data_format": "netcdf"}
        print(f"{tag} {start} to {end}: requesting ...", flush=True)
        client.retrieve(DATASET, request, str(zp))
        with zipfile.ZipFile(zp) as z, z.open(z.namelist()[0]) as src:
            nc.write_bytes(src.read())
        zp.unlink()
    ds = xr.open_dataset(nc)
    print(nc.name, "| cell:", ds["latitude"].values.ravel()[:1], ds["longitude"].values.ravel()[:1],
          "| steps:", ds.sizes["valid_time"])
    frames.append(ds.to_dataframe().reset_index())
    ds.close()

df = pd.concat(frames, ignore_index=True).rename(columns={"valid_time": "time_utc"})
keep = ["time_utc", "u10", "v10", "d2m", "t2m", "blh", "sp"]
df = df[keep].drop_duplicates("time_utc").sort_values("time_utc").set_index("time_utc")

print("\nCell", tag, "| rows:", len(df), "(expected 52608) | period:", df.index.min(), "->", df.index.max())
print("Mean surface pressure (hPa):", round(df["sp"].mean() / 100, 1))
print("Mean BLH (m):", round(df["blh"].mean(), 1), "| mean t2m (C):", round(df["t2m"].mean() - 273.15, 1))
out = f"data/processed/era5_hourly_c{tag}.csv"
df.to_csv(out)
print("Saved:", out)