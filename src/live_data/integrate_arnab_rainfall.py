
import pandas as pd
import geopandas as gpd
from pathlib import Path

risk_path = Path("data/processed/risk_map_2024.gpkg")

rainfall_path = Path(
    "data/processed/live/RescueAI_GPM_Arnab_Rainfall_20261026_30.csv"
)

output_path = Path(
    "data/processed/live/rescue_ai_arnab_risk_overlay.gpkg"
)

# Load existing risk map and rainfall data
risk = gpd.read_file(risk_path)
rainfall = pd.read_csv(rainfall_path)

# Select rainfall fields
rainfall = rainfall[
    [
        "grid_id",
        "rainfall_mm_event",
        "coverage_hours",
        "coverage_percent",
    ]
]

# Join rainfall with existing risk map
live_risk = risk.merge(
    rainfall,
    on="grid_id",
    how="left",
    validate="one_to_one",
)

# Preserve historical risk score and category
live_risk["historical_risk_score"] = live_risk["risk_score"]
live_risk["historical_risk_category"] = live_risk["risk_category"]

# Save the combined risk overlay
live_risk.to_file(output_path, driver="GPKG")

print("Original risk cells:", len(risk))
print("Integrated cells:", len(live_risk))
print("Cells with rainfall:",
      live_risk["rainfall_mm_event"].notna().sum())
print("Cells without rainfall:",
      live_risk["rainfall_mm_event"].isna().sum())

print("Historical risk score preserved:",
      live_risk["historical_risk_score"].equals(
          live_risk["risk_score"]
      ))

print("Saved to:", output_path)
