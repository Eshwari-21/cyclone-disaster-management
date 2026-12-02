
import pandas as pd
import geopandas as gpd
from pathlib import Path

grid_path = Path("data/processed/coastal_ap_grid_1km.gpkg")

rainfall_path = Path(
    "data/processed/live/RescueAI_GPM_Arnab_Rainfall_20261026_30.csv"
)

output_path = Path(
    "data/processed/live/coastal_ap_grid_arnab_rainfall.gpkg"
)

# Load original grid and raw rainfall data
grid = gpd.read_file(grid_path)
rainfall = pd.read_csv(rainfall_path)

# Keep only the rainfall fields needed for joining
rainfall = rainfall[
    [
        "grid_id",
        "rainfall_mm_event",
        "coverage_hours",
        "coverage_percent",
    ]
]

# Join rainfall onto the original grid
merged = grid.merge(
    rainfall,
    on="grid_id",
    how="left",
    validate="one_to_one",
)

# Save the complete grid with rainfall attributes
merged.to_file(output_path, driver="GPKG")

print("Original grid cells:", len(grid))
print("Merged grid cells:", len(merged))
print("Cells with rainfall:", merged["rainfall_mm_event"].notna().sum())
print("Cells with missing rainfall:", merged["rainfall_mm_event"].isna().sum())
print("Saved to:", output_path)
