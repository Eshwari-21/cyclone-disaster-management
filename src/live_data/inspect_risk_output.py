
from pathlib import Path
import pandas as pd
import geopandas as gpd

data_folder = Path("data/processed")

print("Searching processed data files...\n")

for path in data_folder.rglob("*"):
    if not path.is_file():
        continue

    if path.suffix.lower() not in [".gpkg", ".csv"]:
        continue

    # Skip the live rainfall files for now
    if "live" in path.parts:
        continue

    try:
        if path.suffix.lower() == ".gpkg":
            data = gpd.read_file(path)
        else:
            data = pd.read_csv(path, nrows=5)

        print("=" * 60)
        print("File:", path)
        print("Columns:", list(data.columns))

        if "risk_score" in data.columns:
            print("Risk score column found!")

    except Exception as error:
        print("Could not read:", path)
        print("Error:", error)
