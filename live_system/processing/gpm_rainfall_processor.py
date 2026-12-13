
"""Clean and validate the latest GPM rainfall observation."""

from pathlib import Path
import pandas as pd
import traceback


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = ROOT_DIR / "data" / "processed" / "live"
OUTPUT_DIR = INPUT_DIR / "cleaned"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REQUIRED_COLUMNS = [
    "grid_id",
    "observation_time",
    "rainfall_mm_hr",
    "longitude",
    "latitude",
]


def find_latest_file():
    """Find the newest original collector output."""

    files = list(INPUT_DIR.glob("gpm_rainfall_*.csv"))

    files = [
        file for file in files
        if not file.name.startswith("gpm_rainfall_optimized_")
    ]

    if not files:
        raise FileNotFoundError(
            "No original GPM rainfall CSV files found."
        )

    latest_file = max(
        files,
        key=lambda file: file.stat().st_mtime,
    )

    print("Input file:", latest_file)

    return latest_file


def load_data(file_path):
    df = pd.read_csv(file_path)
    print("\nOriginal dataset shape:", df.shape)
    return df


def validate_columns(df):
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    print("Required columns verified.")


def clean_data(df):
    df = df.copy()

    df["grid_id"] = (
        df["grid_id"]
        .astype("string")
        .str.strip()
    )

    if df["grid_id"].isna().any() or (df["grid_id"] == "").any():
        raise ValueError("Missing or empty grid IDs.")

    if df["grid_id"].duplicated().any():
        raise ValueError("Duplicate grid IDs detected.")

    df["rainfall_mm_hr"] = pd.to_numeric(
        df["rainfall_mm_hr"],
        errors="coerce",
    ).astype("float64")

    # Missing rainfall remains NaN; it is never converted to zero.
    if (df["rainfall_mm_hr"].dropna() < 0).any():
        raise ValueError("Negative rainfall values detected.")

    for column in ["longitude", "latitude"]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    if df[["longitude", "latitude"]].isna().any().any():
        raise ValueError("Invalid grid coordinates.")

    if not df["longitude"].between(-180, 180).all():
        raise ValueError("Invalid longitude values.")

    if not df["latitude"].between(-90, 90).all():
        raise ValueError("Invalid latitude values.")

    # Standardize all timestamps to UTC.
    df["observation_time"] = pd.to_datetime(
        df["observation_time"],
        errors="coerce",
        utc=True,
    )

    if df["observation_time"].isna().any():
        raise ValueError("Invalid observation timestamps.")

    unique_times = df["observation_time"].nunique()

    if unique_times != 1:
        raise ValueError(
            f"Expected one observation timestamp, found {unique_times}."
        )

    df = df.sort_values("grid_id").reset_index(drop=True)

    return df


def validate_processed_data(df):
    print("\n========== PROCESSING VALIDATION ==========")

    print("Total records:", len(df))
    print("Unique grid IDs:", df["grid_id"].nunique())
    print("Available rainfall:", df["rainfall_mm_hr"].notna().sum())
    print("Missing rainfall:", df["rainfall_mm_hr"].isna().sum())
    print("Observation timestamp:", df["observation_time"].iloc[0])

    if df.empty:
        raise ValueError("Processed dataset is empty.")

    if len(df) != df["grid_id"].nunique():
        raise ValueError("Duplicate grid IDs detected.")

    print("\nAll processing checks passed.")


def save_data(df, input_file):
    output_file = OUTPUT_DIR / (
        input_file.stem + "_cleaned.csv"
    )

    df.to_csv(output_file, index=False)

    print("\nCleaned data saved successfully.")
    print("Output file:", output_file)


def process_rainfall():
    input_file = find_latest_file()
    df = load_data(input_file)

    validate_columns(df)
    df = clean_data(df)
    validate_processed_data(df)
    save_data(df, input_file)


if __name__ == "__main__":
    try:
        process_rainfall()

    except Exception:
        print("\nRAINFALL PROCESSING FAILED")
        traceback.print_exc()
        raise
