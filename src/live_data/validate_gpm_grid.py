
import pandas as pd
import geopandas as gpd
from pathlib import Path

grid_path = Path("data/processed/coastal_ap_grid_1km.gpkg")
rainfall_path = Path("data/processed/live/RescueAI_GPM_Rainfall_Grid.csv")

grid = gpd.read_file(grid_path)
rainfall = pd.read_csv(rainfall_path)

print("Grid cells:", len(grid))
print("Rainfall rows:", len(rainfall))

print("Unique grid IDs:", rainfall["grid_id"].nunique())
print("Duplicate grid IDs:", rainfall["grid_id"].duplicated().sum())

missing_ids = set(grid["grid_id"]) - set(rainfall["grid_id"])
extra_ids = set(rainfall["grid_id"]) - set(grid["grid_id"])

print("Missing grid IDs:", len(missing_ids))
print("Extra grid IDs:", len(extra_ids))

print("\nCoverage summary:")
print(rainfall["coverage_percent"].describe())

print("\nRainfall preview:")
print(rainfall.head())
