
"""Create a geographic dataset separating baseline risk and live rainfall."""

from pathlib import Path

import geopandas as gpd
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

CONTEXT_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "risk" / "live_risk_context.csv"
)

GRID_PATH = (
    ROOT_DIR / "data" / "processed"
    / "decision_support_grid_2024.gpkg"
)

OUTPUT_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "risk" / "live_risk_map.gpkg"
)

FRESHNESS_THRESHOLD_HOURS = 6


def create_live_risk_map():

    print("Loading live risk context...")
    context = pd.read_csv(CONTEXT_PATH)

    print("Loading geographic grid...")
    grid = gpd.read_file(GRID_PATH)

    if grid.crs is None:
        raise ValueError("Geographic grid has no CRS.")

    required_context = {
        "grid_id",
        "risk_score",
        "risk_category",
        "latest_rainfall_mm_hr",
        "observation_age_hours",
        "observed_rainfall_mm",
        "max_rainfall_mm_hr",
    }

    missing = required_context - set(context.columns)

    if missing:
        raise ValueError(
            f"Missing context columns: {sorted(missing)}"
        )

    for name, frame in [
        ("context", context),
        ("grid", grid),
    ]:
        if frame["grid_id"].isna().any():
            raise ValueError(f"{name} has missing grid IDs.")

        if frame["grid_id"].duplicated().any():
            raise ValueError(f"{name} has duplicate grid IDs.")

    if set(context["grid_id"]) != set(grid["grid_id"]):
        raise ValueError("Grid IDs do not match.")

    # Preserve historical risk scores and classifications.
    context = context.rename(
        columns={
            "risk_score": "baseline_risk_score",
            "risk_category": "baseline_risk_category",
        }
    )

    context["baseline_risk_score"] = pd.to_numeric(
        context["baseline_risk_score"],
        errors="raise",
    )

    if not context["baseline_risk_score"].between(
        0, 100
    ).all():
        raise ValueError(
            "Baseline risk scores must be between 0 and 100."
        )

    # Classify observed rainfall separately from baseline risk.
    rainfall = pd.to_numeric(
        context["latest_rainfall_mm_hr"],
        errors="coerce",
    )

    if rainfall.dropna().lt(0).any():
        raise ValueError("Negative rainfall values found.")

    context["live_rainfall_status"] = "Unavailable"

    valid = rainfall.notna()

    context.loc[
        valid & (rainfall == 0),
        "live_rainfall_status"
    ] = "No rainfall observed"

    context.loc[
        valid & (rainfall > 0) & (rainfall < 2.5),
        "live_rainfall_status"
    ] = "Light rainfall"

    context.loc[
        valid & (rainfall >= 2.5) & (rainfall < 7.5),
        "live_rainfall_status"
    ] = "Moderate rainfall"

    context.loc[
        valid & (rainfall >= 7.5) & (rainfall < 15),
        "live_rainfall_status"
    ] = "Heavy rainfall"

    context.loc[
        valid & (rainfall >= 15),
        "live_rainfall_status"
    ] = "Very heavy rainfall"

    # Determine observation freshness.
    context["observation_status"] = "Unavailable"

    age = pd.to_numeric(
        context["observation_age_hours"],
        errors="coerce",
    )

    context.loc[
        age.notna() & (age >= 0)
        & (age <= FRESHNESS_THRESHOLD_HOURS),
        "observation_status"
    ] = "Fresh"

    context.loc[
        age.notna() & (age > FRESHNESS_THRESHOLD_HOURS),
        "observation_status"
    ] = "Stale"

    # Join rainfall context with geographic grid.
    live_map = grid.merge(
        context,
        on="grid_id",
        how="left",
        validate="one_to_one",
    )

    if len(live_map) != len(grid):
        raise ValueError("Unexpected grid row count.")

    if live_map["baseline_risk_category"].isna().any():
        raise ValueError("Missing baseline risk categories.")

    if live_map["baseline_risk_score"].isna().any():
        raise ValueError("Missing baseline risk scores.")

    if live_map.geometry.isna().any():
        raise ValueError("Missing geometries.")

    if live_map.geometry.is_empty.any():
        raise ValueError("Empty geometries.")

    # Confirm baseline risk was not altered.
    if not live_map["baseline_risk_score"].between(
        0, 100
    ).all():
        raise ValueError("Invalid baseline risk scores.")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    live_map.to_file(
        OUTPUT_PATH,
        driver="GPKG",
    )

    print("\nLIVE GEOGRAPHIC CONTEXT GENERATED")
    print("---------------------------------")
    print("Grid cells:", len(live_map))
    print("CRS:", live_map.crs)

    print("\nHistorical baseline risk:")
    print(
        live_map["baseline_risk_category"]
        .value_counts()
        .sort_index()
    )

    print("\nBaseline risk score:")
    print(
        live_map["baseline_risk_score"].describe()
    )

    print("\nLive rainfall status:")
    print(
        live_map["live_rainfall_status"]
        .value_counts()
    )

    print("\nObservation freshness:")
    print(
        live_map["observation_status"]
        .value_counts()
    )

    print("\nSaved to:", OUTPUT_PATH)

    return live_map


if __name__ == "__main__":
    create_live_risk_map()
