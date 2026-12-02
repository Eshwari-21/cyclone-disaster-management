
import geopandas as gpd
import pandas as pd
from pathlib import Path

original_path = Path("data/processed/risk_map_2024.gpkg")

integrated_path = Path(
    "data/processed/live/rescue_ai_arnab_risk_overlay.gpkg"
)

original = gpd.read_file(original_path)
integrated = gpd.read_file(integrated_path)

print("Original risk cells:", len(original))
print("Integrated cells:", len(integrated))

# Check grid IDs
print(
    "Missing grid IDs:",
    len(set(original["grid_id"]) - set(integrated["grid_id"]))
)

print(
    "Extra grid IDs:",
    len(set(integrated["grid_id"]) - set(original["grid_id"]))
)

# Compare historical risk scores
scores = original[["grid_id", "risk_score"]].merge(
    integrated[["grid_id", "risk_score"]],
    on="grid_id",
    suffixes=("_original", "_integrated"),
    validate="one_to_one",
)

print(
    "Risk scores unchanged:",
    (
        scores["risk_score_original"]
        == scores["risk_score_integrated"]
    ).all()
)

# Check historical risk categories
categories = original[["grid_id", "risk_category"]].merge(
    integrated[["grid_id", "risk_category"]],
    on="grid_id",
    suffixes=("_original", "_integrated"),
    validate="one_to_one",
)

print(
    "Risk categories unchanged:",
    (
        categories["risk_category_original"]
        == categories["risk_category_integrated"]
    ).all()
)

print(
    "Cells with rainfall:",
    integrated["rainfall_mm_event"].notna().sum()
)

print(
    "Cells without rainfall:",
    integrated["rainfall_mm_event"].isna().sum()
)
