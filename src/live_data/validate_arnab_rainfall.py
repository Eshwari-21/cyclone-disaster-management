import pandas as pd
import geopandas as gpd
from pathlib import Path

grid_path = Path("data/processed/coastal_ap_grid_1km.gpkg")
rainfall_path = Path(
    "data/processed/live/RescueAI_GPM_Arnab_Rainfall_20261026_30.csv"
)

grid = gpd.read_file(grid_path)
rainfall = pd.read_csv(rainfall_path)

print("Grid cells:", len(grid))
print("Rainfall rows:", len(rainfall))
print("Unique grid IDs:", rainfall["grid_id"].nunique())

print("Missing grid IDs:",
      len(set(grid["grid_id"]) - set(rainfall["grid_id"])))

print("Extra grid IDs:",
      len(set(rainfall["grid_id"]) - set(grid["grid_id"])))

print("Duplicate grid IDs:",
      rainfall["grid_id"].duplicated().sum())

print("\nCoverage hours:")
print(rainfall["coverage_hours"].describe())

print("\nCoverage percentage:")
print(rainfall["coverage_percent"].describe())

print("\nRainfall summary (mm):")
print(rainfall["rainfall_mm_event"].describe())