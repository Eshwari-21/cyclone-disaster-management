
"""Build validated rainfall-derived features from cumulative GPM history."""

from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

HISTORY_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "history" / "gpm_rainfall_history.csv"
)

OUTPUT_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "features" / "live_rainfall_features.csv"
)

REQUIRED_COLUMNS = {
    "grid_id",
    "observation_time",
    "rainfall_mm_hr",
}

EXPECTED_INTERVAL_MINUTES = 30


def build_rainfall_features():

    if not HISTORY_PATH.exists():
        raise FileNotFoundError(HISTORY_PATH)

    print("Loading cumulative historical rainfall observations...")

    data = pd.read_csv(HISTORY_PATH)

    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if data.empty:
        raise ValueError("Rainfall history is empty.")

    data["grid_id"] = data["grid_id"].astype("string").str.strip()

    if data["grid_id"].isna().any() or data["grid_id"].eq("").any():
        raise ValueError("Missing or empty grid IDs.")

    data["observation_time"] = pd.to_datetime(
        data["observation_time"], errors="raise", utc=True
    )

    data["rainfall_mm_hr"] = pd.to_numeric(
        data["rainfall_mm_hr"], errors="raise"
    )

    if data["rainfall_mm_hr"].dropna().lt(0).any():
        raise ValueError("Negative rainfall values found.")

    if data.duplicated(["grid_id", "observation_time"]).any():
        raise ValueError("Duplicate grid-time observations found.")

    data = data.sort_values(["grid_id", "observation_time"])

    timestamps = pd.DatetimeIndex(
        sorted(data["observation_time"].unique())
    )

    if len(timestamps) < 2:
        raise ValueError("At least two timestamps are required.")

    expected_interval = pd.Timedelta(
        minutes=EXPECTED_INTERVAL_MINUTES
    )

    intervals = timestamps.to_series().diff().dropna()
    irregular_intervals = intervals[intervals != expected_interval]

    # Count the number of globally expected timestamps.
    expected_timestamps = pd.date_range(
        start=timestamps.min(),
        end=timestamps.max(),
        freq=expected_interval,
    )

    missing_global_timestamps = len(
        expected_timestamps.difference(timestamps)
    )

    print("\nTEMPORAL COVERAGE")
    print("-----------------")
    print("Unique timestamps:", len(timestamps))
    print("First observation:", timestamps.min())
    print("Latest observation:", timestamps.max())
    print("Irregular intervals:", len(irregular_intervals))
    print("Missing expected timestamps:", missing_global_timestamps)

    grouped = data.groupby("grid_id")

    features = (
        grouped.agg(
            max_rainfall_mm_hr=("rainfall_mm_hr", "max"),
            latest_rainfall_mm_hr=("rainfall_mm_hr", "last"),
            valid_observations=("rainfall_mm_hr", "count"),
            observation_count=("observation_time", "size"),
            first_observation_time=("observation_time", "min"),
            latest_observation_time=("observation_time", "max"),
        )
        .reset_index()
    )

    def calculate_observed_accumulation(group):

        group = group.sort_values("observation_time")

        time_difference = group["observation_time"].diff()

        previous_rate = group["rainfall_mm_hr"].shift(1)

        valid_pair = (
            time_difference.eq(expected_interval)
            & group["rainfall_mm_hr"].notna()
            & previous_rate.notna()
        )

        interval_depth = (
            (previous_rate + group["rainfall_mm_hr"])
            / 2
            * (EXPECTED_INTERVAL_MINUTES / 60)
        )

        accumulated = interval_depth[valid_pair].sum()

        skipped_intervals = int(
            (
                time_difference.notna()
                & ~valid_pair
            ).sum()
        )

        if not valid_pair.any():
            accumulated = float("nan")

        return pd.Series({
            "observed_rainfall_mm": accumulated,
            "skipped_intervals": skipped_intervals,
            "valid_accumulation_intervals": int(valid_pair.sum()),
        })

    accumulation = grouped.apply(
        calculate_observed_accumulation,
        include_groups=False,
    ).reset_index()

    features = features.merge(
        accumulation,
        on="grid_id",
        how="left",
        validate="one_to_one",
    )

    # Count missing values and missing timestamp records separately.
    features["missing_observations"] = (
        features["observation_count"]
        - features["valid_observations"]
    )

    features["missing_timestamp_records"] = (
        len(timestamps) - features["observation_count"]
    )

    if features["grid_id"].duplicated().any():
        raise ValueError("Duplicate grid IDs in output.")

    if len(features) != data["grid_id"].nunique():
        raise ValueError("Unexpected grid feature count.")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    features.to_csv(OUTPUT_PATH, index=False)

    print("\nRAINFALL FEATURE GENERATION COMPLETED")
    print("-------------------------------------")
    print("Grid cells:", len(features))
    print("Total observations:", len(data))
    print("Unique timestamps:", len(timestamps))
    print(
        "Global irregular intervals:",
        len(irregular_intervals),
    )
    print(
        "Total skipped grid intervals:",
        int(features["skipped_intervals"].sum()),
    )
    print(
        "Grid cells with missing rainfall:",
        int(features["max_rainfall_mm_hr"].isna().sum()),
    )
    print(
        "Grid cells with missing timestamp records:",
        int(features["missing_timestamp_records"].gt(0).sum()),
    )
    print(
        "Grid cells without calculable accumulation:",
        int(features["observed_rainfall_mm"].isna().sum()),
    )
    print("Saved to:", OUTPUT_PATH)

    return features


if __name__ == "__main__":
    build_rainfall_features()
