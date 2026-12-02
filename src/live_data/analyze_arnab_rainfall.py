import pandas as pd
from pathlib import Path

input_path = Path(
    "data/processed/live/gpm_arnab_rainfall_clean.csv"
)

df = pd.read_csv(input_path)

print("Total complete grid cells:", len(df))

print("\nRainfall statistics (mm):")
print(df["rainfall_mm_event"].describe())

print("\nTop 10 highest rainfall grid cells:")

top10 = df.nlargest(10, "rainfall_mm_event")

print(
    top10[
        ["grid_id", "rainfall_mm_event",
         "coverage_hours", "coverage_percent"]
    ].to_string(index=False)
)

print("\nRainfall categories:")

bins = [0, 50, 100, 150, 200, float("inf")]
labels = [
    "0-50 mm",
    "50-100 mm",
    "100-150 mm",
    "150-200 mm",
    "Above 200 mm"
]

df["rainfall_category"] = pd.cut(
    df["rainfall_mm_event"],
    bins=bins,
    labels=labels,
    include_lowest=True
)

print(df["rainfall_category"].value_counts().sort_index())