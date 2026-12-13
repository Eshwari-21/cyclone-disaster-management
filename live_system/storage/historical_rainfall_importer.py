
"""One-time import of historical GPM rainfall observations into cumulative history."""

from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

RAW_HISTORY_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "history"
    / "raw"
    / "gpm_rainfall_history_20261212_090056.csv"
)

CLEANED_DIR = ROOT_DIR / "data" / "processed" / "live" / "cleaned"

HISTORY_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "history"
    / "gpm_rainfall_history.csv"
)

REQUIRED_RAW = ["grid_id", "observation_time", "rainfall_mm_hr"]
REQUIRED_CLEANED = [
    "grid_id",
    "longitude",
    "latitude",
]


def main():
    print("Loading raw historical rainfall data...")
    raw = pd.read_csv(RAW_HISTORY_FILE)

    if not set(REQUIRED_RAW).issubset(raw.columns):
        raise ValueError("Raw historical file is missing required columns.")

    print("Loading grid coordinates...")

    cleaned_files = list(CLEANED_DIR.glob("*_cleaned.csv"))

    if not cleaned_files:
        raise FileNotFoundError("No cleaned rainfall files found.")

    latest_cleaned = max(cleaned_files, key=lambda path: path.stat().st_mtime)
    coordinates = pd.read_csv(latest_cleaned)

    if not set(REQUIRED_CLEANED).issubset(coordinates.columns):
        raise ValueError("Cleaned file is missing coordinate columns.")

    coordinates = coordinates[REQUIRED_CLEANED].drop_duplicates("grid_id")

    if coordinates["grid_id"].duplicated().any():
        raise ValueError("Duplicate grid IDs in coordinate data.")

    print("Merging rainfall observations with coordinates...")

    historical = raw.merge(
        coordinates,
        on="grid_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    unmatched = (historical["_merge"] != "both").sum()

    if unmatched:
        raise ValueError(f"{unmatched} historical rows have no matching coordinates.")

    historical.drop(columns="_merge", inplace=True)

    historical["observation_time"] = pd.to_datetime(
        historical["observation_time"], utc=True, errors="raise"
    )

    history = pd.read_csv(HISTORY_FILE)
    history["observation_time"] = pd.to_datetime(
        history["observation_time"], utc=True, errors="raise"
    )

    combined = pd.concat([history, historical], ignore_index=True)

    duplicate_count = combined.duplicated(
        subset=["grid_id", "observation_time"]
    ).sum()

    combined = combined.drop_duplicates(
        subset=["grid_id", "observation_time"],
        keep="last",
    )

    combined = combined.sort_values(
        ["grid_id", "observation_time"]
    ).reset_index(drop=True)

    combined.to_csv(HISTORY_FILE, index=False)

    print("\n========== HISTORICAL IMPORT COMPLETE ==========")
    print(f"Imported historical rows: {len(historical)}")
    print(f"Duplicate grid-time records found: {duplicate_count}")
    print(f"Total cumulative records: {len(combined)}")
    print(f"Unique timestamps: {combined['observation_time'].nunique()}")
    print(f"History file: {HISTORY_FILE}")


if __name__ == "__main__":
    main()
