import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from live_system.resource_allocation.demand_estimator import estimate_demand
from live_system.resource_allocation.allocation_engine import run_allocation
from live_system.resource_allocation.allocation_reporter import generate_report
from live_system.resource_allocation.readiness_reporter import generate_readiness_report

DATA = ROOT / "data/processed/live/resource_allocation"
DEMAND_FILE = DATA / "live_demand_estimates.csv"
INVENTORY_FILE = DATA / "resource_inventory.csv"


def main():
    try:
        print("\nSTEP 1: ESTIMATING DEMAND")
        estimate_demand()

        print("\nSTEP 2: CHECKING DATA FRESHNESS")
        demand = pd.read_csv(DEMAND_FILE)

        if demand.empty or demand["data_status"].isna().any():
            raise RuntimeError("Demand data is empty or has missing status.")

        if not (
            (demand["data_status"] == "FRESH_DATA").all()
            and (demand["execution_mode"] == "OPERATIONAL").all()
        ):
            print("Operational allocation blocked: stale or non-operational data.")
            print("\nGenerating readiness report...")
            generate_readiness_report()
            return

        print("\nSTEP 3: CHECKING INVENTORY")
        if not INVENTORY_FILE.exists():
            raise FileNotFoundError("Inventory file missing.")

        inventory = pd.read_csv(INVENTORY_FILE)

        stock_columns = [
            "food_kits_available",
            "water_litres_available",
            "medical_kits_available",
            "rescue_teams_available"
        ]

        if inventory.empty or inventory[stock_columns].isna().any().any():
            print("Operational allocation blocked: inventory incomplete.")
            print("\nGenerating readiness report...")
            generate_readiness_report()
            return

        print("\nSTEP 4: ALLOCATING RESOURCES")
        run_allocation()

        print("\nSTEP 5: GENERATING ALLOCATION REPORT")
        generate_report()

        print("\nSTEP 6: GENERATING READINESS REPORT")
        generate_readiness_report()

        print("\nLIVE RESOURCE ALLOCATION PIPELINE FINISHED")

    except Exception as error:
        print("\nPIPELINE STOPPED")
        print(f"Reason: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
