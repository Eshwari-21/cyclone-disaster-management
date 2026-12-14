import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "live" / "resource_allocation"
CONTEXT_FILE = DATA / "live_grid_context.csv"
DEMAND_FILE = DATA / "live_demand_estimates.csv"
INVENTORY_FILE = DATA / "resource_inventory.csv"

OUTPUT_CSV = DATA / "live_allocation_readiness.csv"
OUTPUT_JSON = DATA / "live_allocation_readiness.json"

DISTRICTS = {
    "Anakapalli", "Kakinada", "Srikakulam",
    "Visakhapatnam", "Vizianagaram"
}

def generate_readiness_report():
    DATA.mkdir(parents=True, exist_ok=True)

    context = pd.read_csv(CONTEXT_FILE)
    inventory = pd.read_csv(INVENTORY_FILE)

    required_inventory = [
        "district_name",
        "food_kits_available",
        "water_litres_available",
        "medical_kits_available",
        "rescue_teams_available",
    ]

    missing = set(required_inventory) - set(inventory.columns)
    if missing:
        raise ValueError(f"Inventory missing columns: {sorted(missing)}")

    districts = set(context["district_name"].dropna().unique())
    if districts != DISTRICTS:
        raise ValueError("Live context does not contain exactly the five expected districts.")

    ages = pd.to_numeric(
        context["observation_age_hours"], errors="coerce"
    )

    if ages.isna().any():
        raise ValueError("Observation ages contain missing or invalid values.")

    max_age = float(ages.max())
    fresh = max_age <= 6

    inventory = inventory.copy()
    inventory["district_name"] = inventory["district_name"].astype(str).str.strip()

    quantities = inventory[required_inventory[1:]].apply(
        pd.to_numeric, errors="coerce"
    )

    inventory_complete = (
        len(inventory) == 5
        and inventory["district_name"].nunique() == 5
        and set(inventory["district_name"]) == DISTRICTS
        and quantities.notna().all().all()
        and quantities.ge(0).all().all()
    )

    status = (
        "READY_FOR_REVIEW"
        if fresh and inventory_complete
        else "BLOCKED"
    )

    rows = []
    for district in sorted(DISTRICTS):
        rows.append({
            "district_name": district,
            "grid_cells": int(
                (context["district_name"] == district).sum()
            ),
            "max_observation_age_hours": max_age,
            "risk_data_status": "FRESH" if fresh else "STALE",
            "inventory_status": (
                "ENTERED_NOT_VERIFIED"
                if inventory_complete
                else "UNVERIFIED_OR_INCOMPLETE"
            ),
            "readiness_status": status,
            "operational_allocation_permitted": False,
        })

    report = pd.DataFrame(rows)
    report.to_csv(OUTPUT_CSV, index=False)

    summary = {
        "district_count": len(DISTRICTS),
        "grid_cells": len(context),
        "max_observation_age_hours": max_age,
        "risk_status": "FRESH" if fresh else "STALE",
        "inventory_status": (
            "ENTERED_NOT_VERIFIED"
            if inventory_complete
            else "UNVERIFIED_OR_INCOMPLETE"
        ),
        "readiness_status": status,
        "operational_allocation_permitted": False,
        "limitations": [
            "Inventory quantities require independent verification.",
            "Groundwater telemetry is not verified emergency water stock.",
            "Rescue team allocation is not modeled.",
            "Demand figures are planning estimates, not official requirements."
        ]
    }

    OUTPUT_JSON.write_text(json.dumps(summary, indent=4), encoding="utf-8")

    print("\nLIVE ALLOCATION READINESS")
    print(json.dumps(summary, indent=4))
    print(f"\nCSV: {OUTPUT_CSV}")
    print(f"JSON: {OUTPUT_JSON}")

    return summary

if __name__ == "__main__":
    generate_readiness_report()
