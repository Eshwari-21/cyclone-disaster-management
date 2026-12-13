
"""Validate and maintain cumulative GPM rainfall observations."""

from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

CLEANED_DIR = ROOT_DIR / "data" / "processed" / "live" / "cleaned"
HISTORY_DIR = ROOT_DIR / "data" / "processed" / "live" / "history"
HISTORY_FILE = HISTORY_DIR / "gpm_rainfall_history.csv"

REQUIRED_COLUMNS = [
    "grid_id",
    "observation_time",
    "rainfall_mm_hr",
    "longitude",
    "latitude",
]


def load_latest_observation():
    files = list(CLEANED_DIR.glob("gpm_rainfall_*_cleaned.csv"))

    if not files:
        raise FileNotFoundError(
            f"No cleaned rainfall files found in {CLEANED_DIR}"
        )

    latest_file = max(files, key=lambda file: file.stat().st_mtime)

    print("New observation file:", latest_file)

    return pd.read_csv(latest_file)


def validate_observation(df):
    missing = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("Observation is empty.")

    df = df.copy()

    df["grid_id"] = df["grid_id"].astype("string").str.strip()

    if df["grid_id"].isna().any() or df["grid_id"].eq("").any():
        raise ValueError("Missing or empty grid IDs.")

    if df["grid_id"].duplicated().any():
        raise ValueError("Duplicate grid IDs detected.")

    df["observation_time"] = pd.to_datetime(
        df["observation_time"], errors="coerce", utc=True
    )

    if df["observation_time"].isna().any():
        raise ValueError("Invalid observation timestamps.")

    if df["observation_time"].nunique() != 1:
        raise ValueError("Expected exactly one observation timestamp.")

    df["rainfall_mm_hr"] = pd.to_numeric(
        df["rainfall_mm_hr"], errors="coerce"
    )

    if df["rainfall_mm_hr"].dropna().lt(0).any():
        raise ValueError("Negative rainfall values detected.")

    for column in ["longitude", "latitude"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

        if df[column].isna().any():
            raise ValueError(f"Invalid coordinates: {column}")

    if not df["longitude"].between(-180, 180).all():
        raise ValueError("Invalid longitude values.")

    if not df["latitude"].between(-90, 90).all():
        raise ValueError("Invalid latitude values.")

    print("Observation validation passed.")
    print("Grid cells:", len(df))
    print("Observation timestamp:", df["observation_time"].iloc[0])
    print("Missing rainfall values:", df["rainfall_mm_hr"].isna().sum())

    return df


def load_history():
    if not HISTORY_FILE.exists():
        raise FileNotFoundError(
            f"Existing history file not found: {HISTORY_FILE}"
        )

    history = pd.read_csv(HISTORY_FILE)

    missing = set(REQUIRED_COLUMNS) - set(history.columns)

    if missing:
        raise ValueError(
            f"History file is missing columns: {sorted(missing)}"
        )

    history["grid_id"] = (
        history["grid_id"].astype("string").str.strip()
    )

    history["observation_time"] = pd.to_datetime(
        history["observation_time"], errors="coerce", utc=True
    )

    history["rainfall_mm_hr"] = pd.to_numeric(
        history["rainfall_mm_hr"], errors="coerce"
    )

    for column in ["longitude", "latitude"]:
        history[column] = pd.to_numeric(
            history[column], errors="coerce"
        )

    if history["observation_time"].isna().any():
        raise ValueError("History contains invalid timestamps.")

    if history["grid_id"].isna().any() or history["grid_id"].eq("").any():
        raise ValueError("History contains invalid grid IDs.")

    if history["rainfall_mm_hr"].dropna().lt(0).any():
        raise ValueError("History contains negative rainfall.")

    if history[["longitude", "latitude"]].isna().any().any():
        raise ValueError("History contains invalid coordinates.")

    if history.duplicated(["grid_id", "observation_time"]).any():
        raise ValueError("Existing history contains duplicate grid-time pairs.")

    print("Existing historical records:", len(history))
    print("Existing timestamps:", history["observation_time"].nunique())

    return history


def validate_grid_coverage(new_data, history):
    expected_ids = set(history["grid_id"].unique())
    incoming_ids = set(new_data["grid_id"].unique())

    missing_ids = expected_ids - incoming_ids
    unexpected_ids = incoming_ids - expected_ids

    if missing_ids or unexpected_ids:
        raise ValueError(
            "Incoming grid coverage does not match historical coverage. "
            f"Missing grids: {len(missing_ids)}; "
            f"Unexpected grids: {len(unexpected_ids)}."
        )

    print("Grid coverage validation passed.")
    print("Matched grid cells:", len(incoming_ids))


def update_history(new_data, history):
    validate_grid_coverage(new_data, history)

    combined = pd.concat(
        [history, new_data],
        ignore_index=True,
    )

    duplicate_count = combined.duplicated(
        ["grid_id", "observation_time"]
    ).sum()

    combined = combined.drop_duplicates(
        ["grid_id", "observation_time"],
        keep="last",
    )

    combined = combined.sort_values(
        ["observation_time", "grid_id"]
    ).reset_index(drop=True)

    if combined.duplicated(["grid_id", "observation_time"]).any():
        raise ValueError("Duplicate grid-time pairs remain.")

    print("\n========== HISTORY UPDATE ==========")
    print("Incoming observation rows:", len(new_data))
    print("Duplicate pairs replaced:", duplicate_count)
    print("Total historical records:", len(combined))
    print("Unique timestamps:", combined["observation_time"].nunique())

    return combined


def save_history(history):
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file before replacing the history file.
    temporary_file = HISTORY_FILE.with_name(
        HISTORY_FILE.stem + "_temporary.csv"
    )

    history.to_csv(temporary_file, index=False)
    temporary_file.replace(HISTORY_FILE)

    print("\nHistorical rainfall data saved.")
    print("History file:", HISTORY_FILE)


def main():
    print("Loading latest cleaned observation...")

    new_data = load_latest_observation()
    new_data = validate_observation(new_data)

    history = load_history()

    updated_history = update_history(new_data, history)

    save_history(updated_history)

    return updated_history


if __name__ == "__main__":
    main()
