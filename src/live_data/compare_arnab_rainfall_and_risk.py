
import geopandas as gpd
import pandas as pd
from pathlib import Path

input_path = Path(
    "data/processed/live/rescue_ai_arnab_rainfall_hazard.gpkg"
)

data = gpd.read_file(input_path)

# Compare rainfall hazard with historical risk category
comparison = pd.crosstab(
    data["risk_category"],
    data["rainfall_hazard_class"],
    margins=True,
    dropna=False,
)

print("Historical Risk Category vs Rainfall Hazard")
print(comparison)

print("\nHistorical risk score statistics:")
print(data["risk_score"].describe())

print("\nHistorical risk category counts:")
print(data["risk_category"].value_counts())

print("\nRainfall hazard level counts:")
print(data["rainfall_hazard_level"].value_counts().sort_index())

# Save comparison table
output_path = Path(
    "data/processed/live/arnab_risk_rainfall_comparison.csv"
)

comparison.to_csv(output_path)

print("\nComparison saved to:", output_path)
