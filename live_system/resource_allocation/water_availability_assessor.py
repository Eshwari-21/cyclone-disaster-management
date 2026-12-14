import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = (
    ROOT / "data" / "processed" /
    "live" / "resource_allocation" / "groundwater"
)

EXPECTED_DISTRICTS = {
    "Anakapalli",
    "Kakinada",
    "Srikakulam",
    "Visakhapatnam",
    "Vizianagaram",
}

LITRES_PER_TMC = 28_316_846_592


def assess_water_availability():

    files = sorted(
        DATA_DIR.glob("apwrims_groundwater_*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not files:
        raise FileNotFoundError("No APWRIMS groundwater snapshot found.")

    with files[0].open(encoding="utf-8") as f:
        snapshot = json.load(f)

    districts = snapshot.get("districts", {})

    if set(districts) != EXPECTED_DISTRICTS:
        raise ValueError("Snapshot does not contain exactly five expected districts.")

    rows = []

    for district in sorted(EXPECTED_DISTRICTS):
        data = districts[district]

        tmc = float(data["available_groundwater_tmc"])

        if not math.isfinite(tmc) or tmc < 0:
            raise ValueError(f"Invalid groundwater quantity for {district}")

        rows.append({
            "district_name": district,
            "current_level_m_bgl": data["current_level_m_bgl"],
            "last_year_level_m_bgl": data["last_year_level_m_bgl"],
            "available_groundwater_tmc": tmc,
            "reported_groundwater_billion_litres": round(
                tmc * LITRES_PER_TMC / 1_000_000_000, 3
            ),
            "data_source": "APWRIMS",
            "retrieved_at": snapshot["retrieved_at"],
            "assessment_status": "REPORTED_GROUNDWATER_ONLY",
            "emergency_water_verified": False,
            "deployable_water_litres": None,
        })

    report = pd.DataFrame(rows)

    csv_file = DATA_DIR / "district_water_availability_assessment.csv"
    json_file = DATA_DIR / "district_water_availability_assessment.json"

    report.to_csv(csv_file, index=False)

    summary = {
        "source": "APWRIMS",
        "retrieved_at": snapshot["retrieved_at"],
        "district_count": len(report),
        "total_reported_groundwater_tmc": round(
            report["available_groundwater_tmc"].sum(), 3
        ),
        "total_reported_groundwater_billion_litres": round(
            report["reported_groundwater_billion_litres"].sum(), 3
        ),
        "emergency_water_verified": False,
        "operational_water_allocation_permitted": False,
        "limitations": [
            "Reported groundwater is not equivalent to deployable drinking water.",
            "Water quality and source accessibility require verification.",
            "Borewell, pumping and distribution capacity are not yet established.",
            "Emergency water inventory is not yet verified."
        ],
        "districts": rows,
    }

    json_file.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8",
    )

    print("\nFIVE-DISTRICT WATER AVAILABILITY ASSESSMENT")
    print(report.to_string(index=False))
    print("\nTotal reported groundwater:", summary["total_reported_groundwater_tmc"], "TMC")
    print("\nSaved:", csv_file)
    print("Saved:", json_file)

    return summary


if __name__ == "__main__":
    assess_water_availability()
