import numpy as np
import xarray as xr

ds = xr.open_dataset("data/raw/era5_test_2023_01.nc")
sp = ds["sp"].mean("valid_time") / 100          # hPa
t2 = ds["t2m"].mean("valid_time") - 273.15      # deg C
blh = ds["blh"].mean("valid_time")              # m
elev = 44330 * (1 - (sp / 1013.25) ** 0.1903)   # approximate height, m

def show(name, da, fmt="{:7.1f}"):
    print(f"\n{name}  (rows: latitude, columns: longitude)")
    print("lat\\lon", "  ".join(f"{x:7.2f}" for x in da.longitude.values))
    for lat in da.latitude.values:
        print(f"{lat:7.2f}", "  ".join(fmt.format(v) for v in da.sel(latitude=lat).values))

show("Mean surface pressure, hPa (January 2023)", sp)
show("Approx. height of the cell, m", elev, "{:7.0f}")
show("Mean 2 m temperature, deg C", t2)
show("Mean boundary layer height, m", blh)
print("\nBishkek: about 42.87 N, 74.59 E; surface pressure there roughly 920 hPa (about 800 m)")