
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT = (
    ROOT
    / "data/processed/live/resource_allocation/live_grid_context.csv"
)

OUTPUT = (
    ROOT
    / "data/processed/live/resource_allocation/live_demand_estimates.csv"
)

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

# Set True only for development/testing with stale data.
TESTING_MODE = True

# Maximum permitted observation age for operational mode.
MAX_OBSERVATION_AGE_HOURS = 6

# Planning assumptions (not official standards).
AFFECTED_POPULATION_RATE = 0.10
WATER_LITRES_PER_PERSON_DAY = 15
PLANNING_DAYS = 3
FOOD_KITS_PER_PERSON = 1
MEDICAL_KITS_PER_PERSON = 0.10


def estimate_demand():

    if not INPUT.exists():
        raise FileNotFoundError(
            f"Live grid context not found: {INPUT}"
        )

    df = pd.read_csv(INPUT)

    # -----------------------------------------------------
    # 1. Validate required columns
    # -----------------------------------------------------

    required = {
        "grid_id",
        "district_name",
        "population_sum",
        "risk_score",
        "observation_age_hours"
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df["grid_id"].isna().any() or df["grid_id"].duplicated().any():
        raise ValueError("Missing or duplicate grid IDs found.")

    expected_districts = {
        "Anakapalli", "Kakinada", "Srikakulam",
        "Visakhapatnam", "Vizianagaram"
    }

    if df["district_name"].isna().any():
        raise ValueError("Missing district names found.")

    if set(df["district_name"].unique()) != expected_districts:
        raise ValueError("Unexpected district coverage.")

    numeric_columns = [
        "population_sum", "risk_score", "observation_age_hours"
    ]

    df[numeric_columns] = df[numeric_columns].apply(
        pd.to_numeric, errors="coerce"
    )

    if not __import__("numpy").isfinite(
        df[numeric_columns].to_numpy()
    ).all():
        raise ValueError("Non-finite population, risk or age values.")

    if df[
        ["population_sum", "risk_score", "observation_age_hours"]
    ].isna().any().any():
        raise ValueError(
            "Missing population, risk or observation-age values."
        )

    # -----------------------------------------------------
    # 2. Validate population and risk
    # -----------------------------------------------------

    if (df["population_sum"] < 0).any():
        raise ValueError("Negative population values found.")

    if not df["risk_score"].between(0, 100).all():
        raise ValueError(
            "Risk scores must be between 0 and 100."
        )

    if (df["observation_age_hours"] < 0).any():
        raise ValueError(
            "Invalid negative observation age."
        )

    # -----------------------------------------------------
    # 3. Check data freshness
    # -----------------------------------------------------

    max_age = df["observation_age_hours"].max()
    min_age = df["observation_age_hours"].min()

    is_fresh = max_age <= MAX_OBSERVATION_AGE_HOURS

    if not is_fresh and not TESTING_MODE:
        raise RuntimeError(
            "OPERATIONAL ALLOCATION BLOCKED: "
            f"Risk observations are stale. "
            f"Maximum age: {max_age:.2f} hours. "
            f"Allowed age: {MAX_OBSERVATION_AGE_HOURS} hours."
        )

    if is_fresh:
        data_status = "FRESH_DATA"
        mode_status = "OPERATIONAL"
    else:
        data_status = "STALE_TEST_DATA"
        mode_status = "TESTING_ONLY"

    # -----------------------------------------------------
    # 4. Estimate affected population
    # -----------------------------------------------------

    df["risk_factor"] = df["risk_score"] / 100

    df["estimated_affected_population"] = (
        df["population_sum"]
        * AFFECTED_POPULATION_RATE
        * df["risk_factor"]
    )

    # -----------------------------------------------------
    # 5. Estimate resource demand
    # -----------------------------------------------------

    df["estimated_food_kits"] = (
        df["estimated_affected_population"]
        * FOOD_KITS_PER_PERSON
    ).round().astype(int)

    df["estimated_water_litres"] = (
        df["estimated_affected_population"]
        * WATER_LITRES_PER_PERSON_DAY
        * PLANNING_DAYS
    ).round().astype(int)

    df["estimated_medical_kits"] = (
        df["estimated_affected_population"]
        * MEDICAL_KITS_PER_PERSON
    ).round().astype(int)

    df["priority_score"] = df["risk_score"]

    # -----------------------------------------------------
    # 6. Add data-quality and mode labels
    # -----------------------------------------------------

    df["data_status"] = data_status
    df["execution_mode"] = mode_status

    df["max_observation_age_hours"] = max_age

    df["demand_estimation_status"] = (
        "PLANNING_ESTIMATE_NOT_OFFICIAL_REQUIREMENT"
    )

    # -----------------------------------------------------
    # 7. Save results
    # -----------------------------------------------------

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(OUTPUT, index=False)

    print("\nDEMAND ESTIMATION COMPLETE")

    print("Execution mode:", mode_status)
    print("Data status:", data_status)

    print(
        f"Observation age range: "
        f"{min_age:.2f} - {max_age:.2f} hours"
    )

    print("Grid cells:", len(df))

    print(
        "Estimated affected population:",
        round(df["estimated_affected_population"].sum())
    )

    print(
        "Food kits:",
        df["estimated_food_kits"].sum()
    )

    print(
        "Water litres:",
        df["estimated_water_litres"].sum()
    )

    print(
        "Medical kits:",
        df["estimated_medical_kits"].sum()
    )

    print("Saved:", OUTPUT)

    print("\nDISTRICT DEMAND")

    summary = df.groupby("district_name").agg(
        affected_population=(
            "estimated_affected_population", "sum"
        ),
        food_kits=("estimated_food_kits", "sum"),
        water_litres=("estimated_water_litres", "sum"),
        medical_kits=("estimated_medical_kits", "sum"),
        mean_risk=("risk_score", "mean")
    )

    print(summary.round(2).to_string())

    if not is_fresh:
        print(
            "\nWARNING: STALE DATA. "
            "These results are for testing only. "
            "Do not use for real emergency allocation."
        )


if __name__ == "__main__":
    estimate_demand()
