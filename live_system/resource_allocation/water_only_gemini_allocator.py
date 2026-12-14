
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai


ROOT = Path(__file__).resolve().parents[2]

LIVE_GRID_FILE = (
    ROOT / "data/processed/live/resource_allocation/live_grid_context.csv"
)

APWRIMS_FILE = (
    ROOT
    / "data/processed/live/resource_allocation/groundwater/"
    / "apwrims_five_district_availability.csv"
)

OUTPUT_DIR = (
    ROOT / "data/processed/live/resource_allocation/water_only"
)

# Illustrative planning assumptions, not official standards.
WATER_LITRES_PER_PERSON_PER_DAY = 15
PLANNING_DAYS = 3

FRESHNESS_LIMIT_HOURS = 6
MODEL_NAME = "gemini-3.5-flash-lite"


def load_inputs():
    print("Loading integrated risk and population data...")

    grid = pd.read_csv(LIVE_GRID_FILE)

    print("Loading APWRIMS water availability...")

    water = pd.read_csv(APWRIMS_FILE)

    required_grid = {
        "grid_id",
        "risk_score",
        "risk_category",
        "population_sum",
        "district_name",
        "observation_age_hours",
        "latest_rainfall_mm_hr",
        "max_rainfall_mm_hr",
    }

    required_water = {
        "district",
        "reported_available_groundwater_tmc",
        "reported_availability_billion_litres",
    }

    missing_grid = required_grid - set(grid.columns)
    missing_water = required_water - set(water.columns)

    if missing_grid:
        raise ValueError(
            f"Missing grid columns: {sorted(missing_grid)}"
        )

    if missing_water:
        raise ValueError(
            f"Missing APWRIMS columns: {sorted(missing_water)}"
        )

    numeric_columns = [
        "population_sum",
        "risk_score",
        "observation_age_hours",
        "latest_rainfall_mm_hr",
        "max_rainfall_mm_hr",
    ]

    for column in numeric_columns:
        grid[column] = pd.to_numeric(
            grid[column], errors="coerce"
        )

    grid["population_sum"] = grid["population_sum"].fillna(0)

    for column in [
        "reported_available_groundwater_tmc",
        "reported_availability_billion_litres",
    ]:
        water[column] = pd.to_numeric(
            water[column], errors="coerce"
        )

    return grid, water


def build_district_summary(grid, water):

    print("Calculating district-wise water priorities...")

    grid["district_name"] = (
        grid["district_name"].astype(str).str.strip()
    )

    grid["risk_category_normalized"] = (
        grid["risk_category"].astype(str).str.strip().str.lower()
    )

    high_risk_categories = {
        "high",
        "very high",
        "severe",
        "critical",
    }

    grid["high_risk_population"] = grid.apply(
        lambda row: (
            row["population_sum"]
            if row["risk_category_normalized"]
            in high_risk_categories
            else 0
        ),
        axis=1,
    )

    summary = grid.groupby("district_name").agg(
        total_population=("population_sum", "sum"),
        high_risk_population=("high_risk_population", "sum"),
        average_risk_score=("risk_score", "mean"),
        maximum_risk_score=("risk_score", "max"),
        maximum_rainfall_mm_hr=("max_rainfall_mm_hr", "max"),
        latest_rainfall_mm_hr=("latest_rainfall_mm_hr", "max"),
        maximum_observation_age_hours=(
            "observation_age_hours", "max"
        ),
        grid_cells=("grid_id", "nunique"),
    ).reset_index()

    category_population = grid.pivot_table(
        index="district_name",
        columns="risk_category",
        values="population_sum",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()

    category_population.columns = [
        (
            "population_in_"
            + str(column).lower().replace(" ", "_")
            if column != "district_name"
            else column
        )
        for column in category_population.columns
    ]

    summary = summary.merge(
        category_population,
        on="district_name",
        how="left",
    )

    # Illustrative demand scenario for population in high-risk cells.
    summary["scenario_water_demand_litres"] = (
        summary["high_risk_population"]
        * WATER_LITRES_PER_PERSON_PER_DAY
        * PLANNING_DAYS
    )

    summary["risk_data_status"] = summary[
        "maximum_observation_age_hours"
    ].apply(
        lambda age: (
            "STALE - PLANNING ONLY"
            if pd.isna(age) or age > FRESHNESS_LIMIT_HOURS
            else "WITHIN FRESHNESS LIMIT"
        )
    )

    water["district"] = (
        water["district"].astype(str).str.strip()
    )

    result = summary.merge(
        water,
        left_on="district_name",
        right_on="district",
        how="left",
        validate="one_to_one",
    )

    result.drop(columns=["district"], inplace=True)

    if result["reported_available_groundwater_tmc"].isna().any():
        missing = result.loc[
            result["reported_available_groundwater_tmc"].isna(),
            "district_name",
        ].tolist()

        raise ValueError(
            f"APWRIMS data missing for districts: {missing}"
        )

    if len(result) != 5:
        raise ValueError(
            f"Expected five districts, found {len(result)}"
        )

    return result.sort_values(
        "high_risk_population",
        ascending=False,
    )


def generate_gemini_report(district_data):

    print("Connecting to Gemini...")

    load_dotenv(ROOT / ".env")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY not found. Check the project's .env file."
        )

    client = genai.Client(api_key=api_key)

    data_text = district_data.to_string(index=False)

    prompt = f"""
You are an AI water resource decision-support analyst
for RESCUE AI, a cyclone disaster management project
covering five coastal districts of Andhra Pradesh.

YOUR TASK:
Analyse the supplied district-wise data and prepare
water resource prioritization and allocation recommendations.

STRICT SCOPE:
Work ONLY on water.
Do not discuss food, medicines, rescue teams,
or any other disaster resources.

DATA INTERPRETATION:

1. POPULATION AND RISK

Use total_population and high_risk_population
to understand district-level population exposure.

high_risk_population represents people living in
grid cells classified as High, Very High, Severe,
or Critical risk.

It is an exposure indicator, NOT confirmed affected population.

2. WATER DEMAND

scenario_water_demand_litres is an illustrative
planning scenario calculated using:

{WATER_LITRES_PER_PERSON_PER_DAY} litres/person/day
for {PLANNING_DAYS} days.

It is not an official standard or confirmed demand.

3. APWRIMS WATER AVAILABILITY

The reported groundwater figures are source-reported
groundwater availability.

They are NOT verified potable water or deployable
emergency water stock.

Do not assume this groundwater can be immediately
distributed to affected populations.

Do not calculate dispatch quantities from APWRIMS volumes.

Mention that groundwater quality, extraction capacity,
safe yield, infrastructure, and field availability
must be verified before operational use.

4. DATA FRESHNESS

Check risk_data_status and
maximum_observation_age_hours.

If the risk data is stale, clearly label all
recommendations as planning-only.

Do not describe stale observations as live conditions.

REPORT FORMAT:

A. Project and data overview

B. Five-district comparison

C. District-wise water demand and risk assessment

D. District prioritization
Explain which districts need greater attention
and why, based on:
- High-risk population exposure
- Average and maximum risk scores
- Rainfall indicators
- Reported groundwater availability

E. District-wise water allocation recommendations

For each district explain:
- Population exposure
- Risk situation indicated by supplied data
- Illustrative water demand
- Reported groundwater availability
- Recommended water planning actions

F. Operational limitations and verification requirements

IMPORTANT:
- Separate supplied facts, planning estimates,
  and AI recommendations.
- Do not fabricate values.
- Do not invent water stocks or allocation quantities.
- Do not assume reported groundwater is potable.
- Do not distribute groundwater volumes proportionally.
- Clearly identify uncertainty and stale data.

DISTRICT DATA:

{data_text}
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    grid, water = load_inputs()

    print(f"Grid records: {len(grid)}")
    print(f"APWRIMS districts: {len(water)}")

    district_data = build_district_summary(
        grid,
        water,
    )

    print("\nDISTRICT-WISE WATER SUMMARY")

    display_columns = [
        "district_name",
        "total_population",
        "high_risk_population",
        "average_risk_score",
        "reported_available_groundwater_tmc",
        "scenario_water_demand_litres",
        "risk_data_status",
    ]

    print(
        district_data[display_columns].to_string(index=False)
    )

    print("\nGenerating Gemini water recommendations...")

    report = generate_gemini_report(district_data)

    report_path = (
        OUTPUT_DIR / "gemini_water_allocation_recommendations.md"
    )

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(
            "# RESCUE AI - Water Allocation Recommendations\n\n"
        )
        file.write(report)

    print("\nWATER-ONLY GEMINI ANALYSIS COMPLETED")
    print(f"Districts analysed: {len(district_data)}")
    print(f"Report saved: {report_path}")


if __name__ == "__main__":
    main()
