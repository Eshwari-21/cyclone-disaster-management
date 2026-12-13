
"""Combine baseline cyclone risk with live rainfall features."""

from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

BASELINE_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "risk_analysis_results_2024.csv"
)

RAINFALL_FEATURES_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "features"
    / "live_rainfall_features.csv"
)

OUTPUT_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "risk"
    / "live_risk_context.csv"
)


def build_live_risk_context():

    if not BASELINE_PATH.exists():
        raise FileNotFoundError(BASELINE_PATH)

    if not RAINFALL_FEATURES_PATH.exists():
        raise FileNotFoundError(RAINFALL_FEATURES_PATH)

    print("Loading historical risk results...")
    baseline = pd.read_csv(BASELINE_PATH)

    print("Loading live rainfall features...")
    rainfall = pd.read_csv(RAINFALL_FEATURES_PATH)

    # Validate grid identifiers.
    for name, frame in [
        ("baseline", baseline),
        ("rainfall", rainfall),
    ]:
        if "grid_id" not in frame.columns:
            raise ValueError(
                f"{name} is missing grid_id."
            )

        frame["grid_id"] = (
            frame["grid_id"].astype("string").str.strip()
        )

        if frame["grid_id"].isna().any():
            raise ValueError(
                f"{name} contains missing grid IDs."
            )

        if (frame["grid_id"] == "").any():
            raise ValueError(
                f"{name} contains empty grid IDs."
            )

        if frame["grid_id"].duplicated().any():
            raise ValueError(
                f"{name} contains duplicate grid IDs."
            )

    # Ensure both datasets cover exactly the same grid cells.
    baseline_ids = set(baseline["grid_id"])
    rainfall_ids = set(rainfall["grid_id"])

    if baseline_ids != rainfall_ids:
        raise ValueError(
            "Baseline and rainfall grid IDs do not match. "
            f"Missing rainfall IDs: "
            f"{len(baseline_ids - rainfall_ids)}; "
            f"Extra rainfall IDs: "
            f"{len(rainfall_ids - baseline_ids)}."
        )

    # Keep the historical risk outputs unchanged.
    baseline_columns = [
        "grid_id",
        "risk_score",
        "risk_category",
        "gnn_cluster",
        "gnn_profile",
    ]

    missing_baseline = (
        set(baseline_columns) - set(baseline.columns)
    )

    if missing_baseline:
        raise ValueError(
            "Baseline results missing columns: "
            f"{sorted(missing_baseline)}"
        )

    rainfall_columns = [
        "grid_id",
        "max_rainfall_mm_hr",
        "latest_rainfall_mm_hr",
        "observed_rainfall_mm",
        "valid_observations",
        "observation_count",
        "missing_observations",
        "first_observation_time",
        "latest_observation_time",
    ]

    missing_rainfall = (
        set(rainfall_columns) - set(rainfall.columns)
    )

    if missing_rainfall:
        raise ValueError(
            "Rainfall features missing columns: "
            f"{sorted(missing_rainfall)}"
        )

    baseline_data = baseline[baseline_columns].copy()
    rainfall_data = rainfall[rainfall_columns].copy()

    # Merge historical risk with live rainfall context.
    live_context = baseline_data.merge(
        rainfall_data,
        on="grid_id",
        how="inner",
        validate="one_to_one",
    )

    if len(live_context) != len(baseline):
        raise ValueError(
            "Unexpected row count after integration."
        )

    if live_context["risk_score"].isna().any():
        raise ValueError("Missing baseline risk scores.")

    if live_context["risk_category"].isna().any():
        raise ValueError("Missing baseline risk categories.")

    # Calculate observation age without assigning
    # an arbitrary fresh/stale classification.
    latest_time = pd.to_datetime(
        live_context["latest_observation_time"],
        utc=True,
        errors="raise",
    )

    current_time = pd.Timestamp.now(tz="UTC")

    live_context["observation_age_hours"] = (
        (current_time - latest_time).dt.total_seconds()
        / 3600
    )

    if (live_context["observation_age_hours"] < 0).any():
        raise ValueError(
            "Future rainfall observation timestamps found."
        )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    live_context.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print("\nLIVE RISK CONTEXT GENERATED")
    print("--------------------------------")

    print("Total grid cells:", len(live_context))

    print(
        "Mean baseline risk score:",
        round(live_context["risk_score"].mean(), 2),
    )

    print("\nBaseline risk categories:")
    print(
        live_context["risk_category"]
        .value_counts()
        .sort_index()
    )

    print(
        "\nLatest rainfall observation:",
        latest_time.max(),
    )

    print(
        "Observation age (hours):",
        round(live_context["observation_age_hours"].max(), 2),
    )

    print("\nSaved to:", OUTPUT_PATH)

    return live_context


if __name__ == "__main__":
    build_live_risk_context()
