import os
from pathlib import Path
import cdsapi
import xarray as xr

OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)

DATASET = "reanalysis-era5-single-levels-timeseries"
VARIABLES = [
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "2m_dewpoint_temperature",
    "2m_temperature",
    "boundary_layer_height",
    "surface_pressure",
]
LOCATION = {"longitude": 74.59, "latitude": 42.87}  # Bishkek
CHUNKS = [
    ("2019-01-01", "2020-12-31"),
    ("2021-01-01", "2022-12-31"),
    ("2023-01-01", "2024-12-31"),
]

client = cdsapi.Client()


def too_large(err):
    text = str(err).lower()
    return "cost limits" in text or "too large" in text


def fetch(start, end):
    target = OUT / f"era5_ts_{start}_{end}.nc"
    if target.exists():
        print(f"{start} to {end}: already downloaded, skipping")
        return
    request = {
        "variable": VARIABLES,
        "location": LOCATION,
        "date": [f"{start}/{end}"],
        "data_format": "netcdf",
    }
    tmp = target.with_suffix(".part")
    print(f"{start} to {end}: requesting ...", flush=True)
    try:
        client.retrieve(DATASET, request, str(tmp))
    except Exception as err:
        if too_large(err) and start[:4] != end[:4]:
            print("  too large, splitting by year")
            for y in range(int(start[:4]), int(end[:4]) + 1):
                fetch(f"{y}-01-01", f"{y}-12-31")
            return
        raise
    os.replace(tmp, target)
    print(f"{start} to {end}: saved {target.name}", flush=True)


for s, e in CHUNKS:
    fetch(s, e)

print("\nCheck:")
for f in sorted(OUT.glob("era5_ts_*.nc")):
    ds = xr.open_dataset(f)
    print(f.name, "| dims:", dict(ds.sizes), "| vars:", list(ds.data_vars))
    for c in ("latitude", "longitude"):
        if c in ds.coords or c in ds:
            print("   ", c, ds[c].values.ravel()[:3])
    tcoord = "valid_time" if "valid_time" in ds.coords else list(ds.coords)[0]
    t = ds[tcoord].values
    print("    time:", str(t[0])[:16], "->", str(t[-1])[:16], "| steps:", len(t))
    ds.close()