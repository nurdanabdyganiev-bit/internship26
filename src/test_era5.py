import cdsapi
import xarray as xr
from pathlib import Path

Path("data/raw").mkdir(parents=True, exist_ok=True)
target = "data/raw/era5_test_2023_01.nc"

dataset = "reanalysis-era5-single-levels"
request = {
    "product_type": ["reanalysis"],
    "variable": [
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "2m_dewpoint_temperature",
        "2m_temperature",
        "surface_pressure",
        "boundary_layer_height",
    ],
    "year": ["2023"],
    "month": ["01"],
    "day": [f"{d:02d}" for d in range(1, 32)],
    "time": [f"{h:02d}:00" for h in range(24)],
    "data_format": "netcdf",
    "download_format": "unarchived",
    "area": [43.25, 74.25, 42.5, 75],
}

client = cdsapi.Client()
client.retrieve(dataset, request, target)

ds = xr.open_dataset(target)
print(ds)
print("\nBLH summary (m):")
print(ds["blh"].to_series().describe().round(1))