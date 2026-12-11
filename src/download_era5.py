import os
from pathlib import Path
import cdsapi
import xarray as xr

OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)

DATASET = "reanalysis-era5-single-levels"
VARIABLES = [
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "2m_dewpoint_temperature",
    "2m_temperature",
    "surface_pressure",
    "boundary_layer_height",
]
AREA = [43.25, 74.25, 42.5, 75]  # N, W, S, E
YEARS = [2019, 2020, 2021, 2022, 2023, 2024]
QUARTERS = [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]]

client = cdsapi.Client()


def too_large(err):
    text = str(err).lower()
    return "cost limits" in text or "too large" in text


def fetch(year, months):
    target = OUT / f"era5_single_{year}_m{months[0]:02d}-{months[-1]:02d}.nc"
    if target.exists():
        print(f"{year} months {months}: already downloaded, skipping")
        return
    request = {
        "product_type": ["reanalysis"],
        "variable": VARIABLES,
        "year": [str(year)],
        "month": [f"{m:02d}" for m in months],
        "day": [f"{d:02d}" for d in range(1, 32)],
        "time": [f"{h:02d}:00" for h in range(24)],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": AREA,
    }
    tmp = target.with_suffix(".part")
    print(f"{year} months {months}: requesting ...", flush=True)
    try:
        client.retrieve(DATASET, request, str(tmp))
    except Exception as err:
        if too_large(err) and len(months) > 1:
            print(f"  too large, splitting {months} into single months")
            for m in months:
                fetch(year, [m])
            return
        raise
    os.replace(tmp, target)
    print(f"{year} months {months}: saved {target.name}", flush=True)


for year in YEARS:
    for q in QUARTERS:
        fetch(year, q)

print("\nCheck:")
for year in YEARS:
    files = sorted(OUT.glob(f"era5_single_{year}_m*.nc"))
    total = 0
    first = last = None
    for f in files:
        ds = xr.open_dataset(f)
        t = ds["valid_time"].values
        total += len(t)
        first = str(t[0])[:16] if first is None else first
        last = str(t[-1])[:16]
        ds.close()
    print(year, "| files:", len(files), "| hours:", total, "| from", first, "to", last)