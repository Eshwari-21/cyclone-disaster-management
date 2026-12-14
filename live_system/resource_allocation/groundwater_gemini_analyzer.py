
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/live/resource_allocation/groundwater"

MODEL = "gemini-3.5-flash-lite"
TMC_TO_BILLION_LITRES = 28.316846592

EXPECTED_DISTRICTS = [
    "Srikakulam",
    "Vizianagaram",
    "Visakhapatnam",
    "Anakapalli",
    "Kakinada",
]

def load_apwrims_data():
    files = sorted(DATA.glob("apwrims_groundwater_*.json"))

    if not files:
        raise FileNotFoundError("APWRIMS snapshot not found")

    with open(files[-1], encoding="utf-8") as f:
        return json.load(f)

def load_historical_model():
    coefficients = pd.read_csv(
        DATA / "groundwater_model_coefficients.csv"
    )
    predictions = pd.read_csv(
        DATA / "groundwater_model_predictions.csv"
    )
    validation = pd.read_csv(
        DATA / "groundwater_model_validation.csv"
    )

    district_validation = (
        validation.groupby("District")
        .agg(
            stations=("Station", "count"),
            mean_MAE_m=("validation_MAE_m", "mean"),
            median_MAE_m=("validation_MAE_m", "median"),
        )
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )

    return {
        "formula": "G_hat(t) = intercept + slope * month_index",
        "station_count": len(coefficients),
        "coefficients": coefficients.to_dict(orient="records"),
        "overall_holdout_MAE_m": round(
            float(predictions["absolute_error_m"].mean()), 3
        ),
        "district_validation": district_validation,
        "historical_coverage": sorted(
            coefficients["District"].unique().tolist()
        ),
    }

def prepare_apwrims_analysis(snapshot):
    districts = snapshot.get("districts")

    if not isinstance(districts, dict):
        raise ValueError("Unexpected APWRIMS district structure")

    records = []

    for district in EXPECTED_DISTRICTS:
        if district not in districts:
            raise ValueError(
                f"APWRIMS data missing for {district}"
            )

        item = districts[district]

        tmc = float(item["available_groundwater_tmc"])

        if tmc < 0:
            raise ValueError(
                f"Invalid groundwater availability for {district}"
            )

        records.append({
            "district": district,
            "current_level_m_bgl": item["current_level_m_bgl"],
            "last_year_level_m_bgl": item["last_year_level_m_bgl"],
            "pre_monsoon_level_m_bgl": item["pre_monsoon_level_m_bgl"],
            "post_monsoon_level_m_bgl": item["post_monsoon_level_m_bgl"],
            "change_since_last_year_m": item["change_since_last_year_m"],
            "change_since_pre_monsoon_m": item["change_since_pre_monsoon_m"],
            "change_since_post_monsoon_m": item["change_since_post_monsoon_m"],
            "reported_available_groundwater_tmc": tmc,
            "reported_availability_billion_litres": round(
                tmc * TMC_TO_BILLION_LITRES, 3
            ),
        })

    result = pd.DataFrame(records)

    output = DATA / "apwrims_five_district_availability.csv"
    result.to_csv(output, index=False)

    return {
        "snapshot_retrieved_at": snapshot.get("retrieved_at"),
        "district_count": len(records),
        "districts": records,
        "total_reported_groundwater_tmc": round(
            result["reported_available_groundwater_tmc"].sum(), 3
        ),
        "total_reported_groundwater_billion_litres": round(
            result["reported_availability_billion_litres"].sum(), 3
        ),
        "conversion": "1 TMC = 28.316846592 billion litres",
    }

def build_prompt(historical, apwrims):
    payload = {
        "PRIMARY_SOURCE_APWRIMS": apwrims,
        "SECONDARY_SOURCE_HISTORICAL_NWDP": historical,
    }

    return f"""
You are the groundwater analysis assistant for RESCUE AI,
a cyclone disaster management decision-support system
for coastal Andhra Pradesh.

IMPORTANT: APWRIMS is the PRIMARY source for current
groundwater availability. Historical NWDP telemetry is
the SECONDARY source for historical trends.

Analyse BOTH sources together.

================================================
1. APWRIMS: CURRENT WATER AVAILABILITY
================================================

Analyse all FIVE districts using APWRIMS:

Srikakulam
Vizianagaram
Visakhapatnam
Anakapalli
Kakinada

APWRIMS provides:
- Current groundwater level in metres below ground level.
- Previous-year groundwater level.
- Pre-monsoon groundwater level.
- Post-monsoon groundwater level.
- Change from previous year.
- Change from pre-monsoon.
- Change from post-monsoon.
- Reported available groundwater in TMC.
- Reported availability in billion litres.

Use the supplied Python-calculated values.

DO NOT ignore reported available groundwater.

Create a table for all five districts with:
District, current level, previous-year level,
pre-monsoon level, post-monsoon level,
reported availability in TMC and billion litres.

Explain which districts have the highest and lowest
reported groundwater availability.

Compare the groundwater levels and explain seasonal
and year-on-year changes.

================================================
2. HISTORICAL NWDP GROUNDWATER MODEL
================================================

The historical formula is:

G_hat(t) = intercept + slope * month_index

It is a station-wise linear regression fitted to
monthly median historical telemetry readings.

Historical coverage:
- Srikakulam
- Visakhapatnam
- Vizianagaram

67 stations were modelled.

Use the supplied coefficients and validation results
to explain historical trends and uncertainty.

Do not extend historical model predictions to
Anakapalli or Kakinada.

================================================
3. COMBINED ANALYSIS
================================================

APWRIMS MUST determine the current five-district
groundwater availability assessment.

Use historical NWDP trends as supporting evidence
for the three districts with historical coverage.

Do not treat missing NWDP telemetry in two districts
as missing APWRIMS data.

Clearly distinguish:
- Reported groundwater availability.
- Groundwater level.
- Historical groundwater trend.
- Verified usable emergency water supply.

================================================
4. CYCLONE DISASTER MANAGEMENT
================================================

Provide district-wise analysis for all five districts.

Discuss:
- Relative groundwater availability.
- Seasonal groundwater changes.
- Potential water-supply vulnerabilities.
- Borewell functionality and power requirements.
- Drinking-water quality and salinity testing.
- Emergency tanker and water-treatment planning.
- Monitoring priorities.

Make recommendations based on the supplied data.
Identify precautionary recommendations separately.

================================================
5. LIMITATIONS
================================================

- Historical telemetry covers only three districts.
- Historical training periods are short.
- The regression is a baseline, not an operational forecast.
- Telemetry readings are not groundwater volume.
- APWRIMS availability is reported resource availability,
  not verified deployable drinking water.
- Actual water quality, extraction capacity and
  infrastructure functionality need field verification.

Do not invent measurements or unsupported claims.

Do not claim that APWRIMS data is missing from
historical telemetry. These are separate datasets.

================================================
OUTPUT
================================================

Generate a detailed, structured report with:

1. Executive summary.
2. Five-district APWRIMS availability table.
3. District-wise water availability comparison.
4. Seasonal and year-on-year analysis.
5. Historical formula and validation analysis.
6. Combined groundwater assessment.
7. District-wise cyclone preparedness recommendations.
8. Data limitations.

Clearly separate observed data, interpretation
and recommendations.

Python performs numerical calculations.
Your role is interpretation and explanation.

SOURCE DATA:
{json.dumps(payload, indent=2, default=str)}
"""

def main():
    load_dotenv(ROOT / ".env")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not configured")

    print("Loading historical groundwater model...")
    historical = load_historical_model()

    print("Loading APWRIMS data...")
    snapshot = load_apwrims_data()

    print("Preparing five-district availability...")
    apwrims = prepare_apwrims_analysis(snapshot)

    print("APWRIMS districts:", apwrims["district_count"])
    print(
        "Total reported availability:",
        apwrims["total_reported_groundwater_tmc"],
        "TMC",
    )

    print("Connecting to Gemini...")
    client = genai.Client(api_key=api_key)

    prompt = build_prompt(historical, apwrims)

    print("Generating combined analysis...")

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty report")

    output = DATA / "groundwater_gemini_analysis.md"

    output.write_text(response.text, encoding="utf-8")

    print("\nGEMINI GROUNDWATER ANALYSIS COMPLETED")
    print("Historical stations:", historical["station_count"])
    print("APWRIMS districts:", apwrims["district_count"])
    print("Report saved:", output)
    print("\n", response.text)

if __name__ == "__main__":
    main()
