
import geopandas as gpd
import pandas as pd
from pathlib import Path

input_path = Path(
    "data/processed/live/rescue_ai_arnab_rainfall_hazard.gpkg"
)

output_path = Path(
    "data/processed/live/rescue_ai_arnab_event_priority.gpkg"
)

data = gpd.read_file(input_path)

def assign_priority(row):
    historical = row["risk_category"]
    rainfall = row["rainfall_hazard_class"]

    # Do not assume missing rainfall means zero rainfall
    if pd.isna(rainfall):
        return "Rainfall Unavailable"

    historical = str(historical)
    rainfall = str(rainfall)

    if historical == "Very High" or rainfall == "Very High":
        return "Very High Event Priority"

    if historical == "High" and rainfall == "High":
        return "Very High Event Priority"

    if historical == "High" or rainfall == "High":
        return "High Event Priority"

    if historical == "Moderate" or rainfall == "Moderate":
        return "Moderate Event Priority"

    return "Low Event Priority"


data["event_priority"] = data.apply(
    assign_priority,
    axis=1
)

# Save the new event priority layer
data.to_file(output_path, driver="GPKG")

print("Total grid cells:", len(data))

print("\nEvent priority distribution:")
print(data["event_priority"].value_counts())

print("\nOriginal risk score preserved:",
      data["risk_score"].notna().all())

print("\nSaved to:", output_path)
