
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/live/resource_allocation"

DEMAND_FILE = DATA / "live_demand_estimates.csv"
INVENTORY_FILE = DATA / "resource_inventory.csv"
OUTPUT_FILE = DATA / "live_allocation_results.csv"

EXPECTED_DISTRICTS = {
    "Anakapalli",
    "Kakinada",
    "Srikakulam",
    "Visakhapatnam",
    "Vizianagaram"
}


def run_allocation():

    if not DEMAND_FILE.exists() or not INVENTORY_FILE.exists():
        raise FileNotFoundError("Demand or inventory file is missing.")

    demand = pd.read_csv(DEMAND_FILE)
    inventory = pd.read_csv(INVENTORY_FILE)

    stock_columns = [
        "food_kits_available",
        "water_litres_available",
        "medical_kits_available",
        "rescue_teams_available"
    ]

    demand_columns = [
        "estimated_food_kits",
        "estimated_water_litres",
        "estimated_medical_kits"
    ]

    required_demand = [
        "district_name",
        "risk_score",
        *demand_columns,
        "data_status",
        "execution_mode"
    ]

    required_inventory = ["district_name", *stock_columns]

    if not set(required_demand).issubset(demand.columns):
        raise ValueError("Demand file is missing required columns.")

    if not set(required_inventory).issubset(inventory.columns):
        raise ValueError("Inventory file is missing required columns.")

    # Validate freshness and execution mode.
    if demand["data_status"].nunique() != 1:
        raise ValueError("Mixed demand data statuses detected.")

    if demand["execution_mode"].nunique() != 1:
        raise ValueError("Mixed execution modes detected.")

    data_status = demand["data_status"].iloc[0]
    execution_mode = demand["execution_mode"].iloc[0]

    if data_status != "FRESH_DATA" or execution_mode != "OPERATIONAL":
        raise ValueError(
            f"Operational allocation blocked. "
            f"Data status: {data_status}; mode: {execution_mode}. "
            "Fresh risk observations are required."
        )

    # Validate districts.
    if set(demand["district_name"].unique()) != EXPECTED_DISTRICTS:
        raise ValueError("Demand must contain exactly the five study districts.")

    if set(inventory["district_name"].unique()) != EXPECTED_DISTRICTS:
        raise ValueError("Inventory must contain exactly the five study districts.")

    if inventory["district_name"].duplicated().any():
        raise ValueError("Duplicate inventory district records.")

    # Validate numeric values.
    numeric_columns = demand_columns + ["risk_score"]

    for column in numeric_columns:
        demand[column] = pd.to_numeric(demand[column], errors="coerce")

    for column in stock_columns:
        inventory[column] = pd.to_numeric(
            inventory[column], errors="coerce"
        )

    if not np.isfinite(demand[numeric_columns].to_numpy()).all():
        raise ValueError("Demand contains blank or non-finite values.")

    if not np.isfinite(inventory[stock_columns].to_numpy()).all():
        raise ValueError("Inventory contains blank or non-finite values.")

    if (demand[demand_columns] < 0).any().any():
        raise ValueError("Negative demand detected.")

    if (inventory[stock_columns] < 0).any().any():
        raise ValueError("Negative inventory detected.")

    if not demand["risk_score"].between(0, 100).all():
        raise ValueError("Risk score must be between 0 and 100.")

    # Aggregate demand by district.
    summary = demand.groupby("district_name").agg(
        food_demand=("estimated_food_kits", "sum"),
        water_demand=("estimated_water_litres", "sum"),
        medical_demand=("estimated_medical_kits", "sum"),
        priority_score=("risk_score", "mean")
    ).reset_index()

    result = summary.merge(
        inventory,
        on="district_name",
        how="inner",
        validate="one_to_one"
    )

    if len(result) != 5:
        raise ValueError("District inventory matching failed.")

    # District-wise allocation.
    resources = [
        ("food_kits", "food_demand", "food_kits_available"),
        ("water_litres", "water_demand", "water_litres_available"),
        ("medical_kits", "medical_demand", "medical_kits_available")
    ]

    for name, demand_col, stock_col in resources:

        allocated_col = name + "_allocated"
        shortage_col = name + "_shortage"

        result[allocated_col] = np.minimum(
            np.floor(result[demand_col]),
            np.floor(result[stock_col])
        ).astype(int)

        result[shortage_col] = (
            result[demand_col] - result[allocated_col]
        ).clip(lower=0)

    result["rescue_teams_allocated"] = 0
    result["rescue_team_allocation_status"] = "NOT_MODELED"

    result["data_status"] = data_status
    result["execution_mode"] = execution_mode

    result["priority_rank"] = (
        result["priority_score"]
        .rank(method="dense", ascending=False)
        .astype(int)
    )

    result = result.sort_values("priority_rank").reset_index(drop=True)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_FILE, index=False)

    print("\nDISTRICT-WISE ALLOCATION COMPLETE")
    print(result.to_string(index=False))
    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    run_allocation()
