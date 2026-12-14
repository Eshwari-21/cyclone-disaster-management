from pathlib import Path
from playwright.sync_api import sync_playwright
from datetime import datetime, timezone
import re
import json


ROOT_DIR = Path(__file__).resolve().parents[2]

OUTPUT_DIR = (
    ROOT_DIR / "data" / "processed" /
    "live" / "resource_allocation" / "groundwater"
)

DASHBOARD_URL = (
    "https://apwrims.ap.gov.in/mis/groundwater/levels"
    "?sourceOfData=IMD"
    "&locationHierarchy=ADMIN"
    "&locationLevel=STATE"
    "&timeStepFormat=yyyyMMdd"
    "&startDate=20261201"
    "&endDate=20261213"
    "&cType=DISTRICT"
    "&pType=STATE"
    "&timePeriod=monsoon"
    "&hierarchyId=GW_LEVELS_ADMIN_HIE"
    "&location=AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349"
    "&page=GW_LEVEL"
    "&gwLatestDate=20261130"
)

TARGET_DISTRICTS = [
    "Srikakulam",
    "Vizianagaram",
    "Visakhapatnam",
    "Anakapalli",
    "Kakinada"
]


def collect_groundwater():

    results = {}

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        page = browser.new_page()

        try:
            print("Connecting to APWRIMS...")

            page.goto(
                DASHBOARD_URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            page.locator("table tr").filter(
                has_text="Srikakulam"
            ).wait_for(timeout=60000)

            print("Groundwater table loaded.")

            rows = page.locator("table tr").all()

            for row in rows:

                cells = [
                    cell.strip()
                    for cell in row.locator("th, td").all_inner_texts()
                ]

                district = next(
                    (
                        name for name in TARGET_DISTRICTS
                        if name.lower() in
                        [cell.lower() for cell in cells]
                    ),
                    None
                )

                if not district:
                    continue

                district_index = next(
                    i for i, cell in enumerate(cells)
                    if cell.lower() == district.lower()
                )

                numeric_values = []

                for cell in cells[district_index + 1:]:

                    matches = re.findall(
                        r"-?\d+(?:\.\d+)?",
                        cell.replace(",", "")
                    )

                    numeric_values.extend(
                        float(value) for value in matches
                    )

                if len(numeric_values) < 8:
                    raise ValueError(
                        f"Incomplete row for {district}"
                    )

                values = numeric_values[:8]

                results[district] = {
                    "current_level_m_bgl": values[0],
                    "last_year_level_m_bgl": values[1],
                    "pre_monsoon_level_m_bgl": values[2],
                    "post_monsoon_level_m_bgl": values[3],
                    "change_since_last_year_m": values[4],
                    "change_since_pre_monsoon_m": values[5],
                    "change_since_post_monsoon_m": values[6],
                    "available_groundwater_tmc": values[7]
                }

        finally:
            browser.close()

    missing = set(TARGET_DISTRICTS) - set(results)

    if missing:
        raise RuntimeError(
            f"Missing groundwater data for: {sorted(missing)}"
        )

    return {
        "source": "APWRIMS",
        "retrieved_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "district_count": len(results),
        "districts": results
    }


def save_groundwater_snapshot(data):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        OUTPUT_DIR /
        f"apwrims_groundwater_{timestamp}.json"
    )

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    print("\nGROUNDWATER SNAPSHOT SAVED")
    print("Output:", output_file)

    return output_file


if __name__ == "__main__":

    data = collect_groundwater()

    save_groundwater_snapshot(data)

    print("\nAutomatic groundwater collection successful!")

    print(json.dumps(data, indent=4))
