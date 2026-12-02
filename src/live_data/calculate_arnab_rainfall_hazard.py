
import geopandas as gpd
import pandas as pd
from pathlib import Path

input_path = Path(
    "data/processed/live/rescue_ai_arnab_risk_overlay.gpkg"
)

output_path = Path(
    "data/processed/live/rescue_ai_arnab_rainfall_hazard.gpkg"
)

# Load integrated risk and rainfall layer
data = gpd.read_file(input_path)

# Create rainfall hazard classes
bins = [0, 50, 100, 150, 200, float("inf")]

labels = [
    "Very Low",
    "Low",
    "Moderate",
    "High",
    "Very High",
]

data["rainfall_hazard_class"] = pd.cut(
    data["rainfall_mm_event"],
    bins=bins,
    labels=labels,
    include_lowest=True,
)

# Create an ordinal hazard level
level_map = {
    "Very Low": 1,
    "Low": 2,
    "Moderate": 3,
    "High": 4,
    "Very High": 5,
}

data["rainfall_hazard_level"] = (
    data["rainfall_hazard_class"]
    .map(level_map)
    .astype("Int64")
)

# Save the new rainfall hazard layer
data.to_file(output_path, driver="GPKG")

print("Total grid cells:", len(data))

print("\nRainfall hazard class distribution:")
print(
    data["rainfall_hazard_class"]
    .value_counts()
    .sort_index()
)

print("\nCells without rainfall data:",
      data["rainfall_mm_event"].isna().sum())

print("\nSaved to:", output_path)
