
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INVENTORY_FILE = (
    ROOT / "data/processed/live/resource_allocation/resource_inventory.csv"
)

REQUIRED_COLUMNS = [
    "district_name",
    "food_kits_available",
    "water_litres_available",
    "medical_kits_available",
    "rescue_teams_available"
]

def load_inventory():
    if not INVENTORY_FILE.exists():
        raise FileNotFoundError(
            f"Actual inventory file not found: {INVENTORY_FILE}. "
            "Create it using verified stock information."
        )

    inventory = pd.read_csv(INVENTORY_FILE)

    missing = set(REQUIRED_COLUMNS) - set(inventory.columns)
    if missing:
        raise ValueError(f"Missing inventory columns: {sorted(missing)}")

    if inventory["district_name"].duplicated().any():
        raise ValueError("Duplicate district inventory records.")

    numeric = REQUIRED_COLUMNS[1:]
    if inventory[numeric].isna().any().any():
        raise ValueError("Inventory contains missing stock values.")

    if (inventory[numeric] < 0).any().any():
        raise ValueError("Inventory cannot contain negative quantities.")

    return inventory

if __name__ == "__main__":
    inventory = load_inventory()
    print("Verified inventory records:", len(inventory))
    print(inventory.to_string(index=False))
