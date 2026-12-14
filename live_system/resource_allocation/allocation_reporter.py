
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/live/resource_allocation"

INPUT = DATA / "live_allocation_results.csv"
OUTPUT = DATA / "live_allocation_report.csv"

EXPECTED_DISTRICTS = {
    "Anakapalli",
    "Kakinada",
    "Srikakulam",
    "Visakhapatnam",
    "Vizianagaram"
}


def generate_report():

    if not INPUT.exists():
        raise FileNotFoundError(
            "Allocation results unavailable. "
            "Verified inventory and successful allocation are required."
        )

    df = pd.read_csv(INPUT)

    required_columns = [
        "district_name",
        "priority_rank",
        "priority_score",
        "food_demand",
        "food_kits_available",
        "food_kits_allocated",
        "food_kits_shortage",
        "water_demand",
        "water_litres_available",
        "water_litres_allocated",
        "water_litres_shortage",
        "medical_demand",
        "medical_kits_available",
        "medical_kits_allocated",
        "medical_kits_shortage",
        "rescue_teams_available",
        "rescue_teams_allocated",
        "rescue_team_allocation_status",
        "data_status",
        "execution_mode"
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(
            f"Allocation results missing columns: {sorted(missing)}"
        )

    if df[required_columns].isna().any().any():
        raise ValueError("Allocation results contain missing values.")

    if df["district_name"].duplicated().any():
        raise ValueError("Duplicate district allocation records.")

    if set(df["district_name"]) != EXPECTED_DISTRICTS:
        raise ValueError("Allocation report must contain exactly five districts.")

    if df["data_status"].nunique() != 1:
        raise ValueError("Mixed data statuses in allocation results.")

    if df["execution_mode"].nunique() != 1:
        raise ValueError("Mixed execution modes in allocation results.")

    data_status = df["data_status"].iloc[0]
    execution_mode = df["execution_mode"].iloc[0]

    report = df[required_columns].copy()

    report = report.sort_values(
        "priority_rank"
    ).reset_index(drop=True)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(OUTPUT, index=False)

    print("\nLIVE RESOURCE ALLOCATION REPORT")
    print("Execution mode:", execution_mode)
    print("Data status:", data_status)

    if data_status != "FRESH_DATA" or execution_mode != "OPERATIONAL":
        print(
            "\nWARNING: NON-OPERATIONAL RESULTS. "
            "NOT FOR REAL EMERGENCY DEPLOYMENT."
        )

    print("\nDISTRICT-WISE ALLOCATION")
    print(report.to_string(index=False))

    print("\nTOTAL DEMAND, ALLOCATION AND SHORTAGE")

    resources = [
        ("Food kits", "food_demand", "food_kits_allocated", "food_kits_shortage"),
        ("Water litres", "water_demand", "water_litres_allocated", "water_litres_shortage"),
        ("Medical kits", "medical_demand", "medical_kits_allocated", "medical_kits_shortage")
    ]

    for label, demand_col, allocated_col, shortage_col in resources:
        print(
            f"{label}: "
            f"Demand={df[demand_col].sum():,.0f}, "
            f"Allocated={df[allocated_col].sum():,.0f}, "
            f"Shortage={df[shortage_col].sum():,.0f}"
        )

    print("\nRescue teams: availability recorded; allocation not modelled.")
    print("\nSaved:", OUTPUT)


if __name__ == "__main__":
    generate_report()
