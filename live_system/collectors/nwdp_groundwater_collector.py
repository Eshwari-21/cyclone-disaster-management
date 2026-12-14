
from pathlib import Path
import requests
import pandas as pd
from datetime import datetime

# Project paths
ROOT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT_DIR / "data" / "raw" / "groundwater"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# NWDP resource
RESOURCE_ID = "0e97a298-62b4-444c-81d6-599264010ebd"
API_URL = "https://nwdp.nwic.gov.in/api/3/action/datastore_search"

DISTRICTS = [
    "VISAKHAPATNAM",
    "SRIKAKULAM",
    "VIZIANAGARAM",
]

PAGE_SIZE = 1000


def fetch_district_data(district):
    print(f"\nFetching {district}...")

    records = []
    offset = 0

    while True:
        params = {
            "resource_id": RESOURCE_ID,
            "filters": (
                '{"State":"Andhra Pradesh",'
                f'"District":"{district}",'
                '"Agency":"Andhra Pradesh GW"}'
            ),
            "sort": "_id desc",
            "limit": PAGE_SIZE,
            "offset": offset,
        }

        response = requests.get(
            API_URL,
            params=params,
            timeout=60
        )
        response.raise_for_status()

        result = response.json()["result"]
        page_records = result["records"]

        records.extend(page_records)

        print(
            f"  Retrieved {len(records)} / "
            f"{result['total']} records"
        )

        if not page_records or len(records) >= result["total"]:
            break

        offset += PAGE_SIZE

    return records


def main():
    all_records = []

    for district in DISTRICTS:
        try:
            records = fetch_district_data(district)
            all_records.extend(records)
        except Exception as error:
            print(f"ERROR fetching {district}: {error}")

    if not all_records:
        print("\nNo groundwater records retrieved.")
        return

    df = pd.DataFrame(all_records)

    df["Data Acquisition Time"] = pd.to_datetime(
        df["Data Acquisition Time"],
        format="%d-%m-%Y %H:%M",
        errors="coerce"
    )

    df["Groundwater Level Telemetry 6 Hourly (meter)"] = (
        pd.to_numeric(
            df["Groundwater Level Telemetry 6 Hourly (meter)"],
            errors="coerce"
        )
    )

    df = df.sort_values(
        "Data Acquisition Time",
        ascending=False
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_file = (
        OUTPUT_DIR /
        f"groundwater_telemetry_{timestamp}.csv"
    )

    df.to_csv(output_file, index=False)

    print("\nGROUNDWATER COLLECTION COMPLETED")
    print("--------------------------------")
    print("Total records:", len(df))
    print("Districts:", df["District"].nunique())
    print("Latest observation:", df["Data Acquisition Time"].max())
    print("Saved to:", output_file)


if __name__ == "__main__":
    main()
