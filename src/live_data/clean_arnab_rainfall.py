import pandas as pd
from pathlib import Path

input_path = Path(
    "data/processed/live/RescueAI_GPM_Arnab_Rainfall_20261026_30.csv"
)

output_path = Path(
    "data/processed/live/gpm_arnab_rainfall_clean.csv"
)

df = pd.read_csv(input_path)

# Keep only cells with complete 96-hour coverage
clean_df = df[
    (df["coverage_hours"] == 96) &
    (df["coverage_percent"] == 100) &
    (df["rainfall_mm_event"].notna())
].copy()

clean_df.to_csv(output_path, index=False)

print("Original rows:", len(df))
print("Clean rows:", len(clean_df))
print("Removed rows:", len(df) - len(clean_df))
print("Saved to:", output_path)