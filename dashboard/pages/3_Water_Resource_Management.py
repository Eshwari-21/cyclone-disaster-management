
from pathlib import Path

import pandas as pd
import streamlit as st


# ==================================================
# PATHS
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

WATER_DATA_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "resource_allocation"
    / "groundwater"
    / "apwrims_five_district_availability.csv"
)

REPORT_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "resource_allocation"
    / "water_only"
    / "gemini_water_allocation_recommendations.md"
)

GRID_CONTEXT_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "resource_allocation"
    / "live_grid_context.csv"
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="RESCUE AI | Water Resources",
    page_icon="💧",
    layout="wide",
)

st.title("💧 Water Resource Management")

st.markdown(
    """
    Monitor reported groundwater availability and explore
    AI-generated water resource prioritization recommendations
    for five coastal districts of Andhra Pradesh.
    """
)

st.divider()


# ==================================================
# LOAD WATER AVAILABILITY
# ==================================================

@st.cache_data
def load_water_data(path):

    data = pd.read_csv(path)

    data["reported_available_groundwater_tmc"] = pd.to_numeric(
        data["reported_available_groundwater_tmc"],
        errors="coerce",
    )

    data["reported_availability_billion_litres"] = pd.to_numeric(
        data["reported_availability_billion_litres"],
        errors="coerce",
    )

    return data


# ==================================================
# LOAD DISTRICT RISK AND POPULATION DATA
# ==================================================

@st.cache_data
def load_district_data(path):

    grid = pd.read_csv(path)

    grid["population_sum"] = pd.to_numeric(
        grid["population_sum"],
        errors="coerce",
    ).fillna(0)

    grid["risk_score"] = pd.to_numeric(
        grid["risk_score"],
        errors="coerce",
    )

    high_categories = {
        "high",
        "very high",
        "severe",
        "critical",
    }

    grid["high_risk_population"] = grid.apply(
        lambda row: (
            row["population_sum"]
            if str(row["risk_category"]).strip().lower()
            in high_categories
            else 0
        ),
        axis=1,
    )

    summary = grid.groupby("district_name").agg(
        total_population=("population_sum", "sum"),
        high_risk_population=("high_risk_population", "sum"),
        average_risk_score=("risk_score", "mean"),
        maximum_observation_age_hours=(
            "observation_age_hours",
            "max",
        ),
    ).reset_index()

    summary["scenario_water_demand_litres"] = (
        summary["high_risk_population"] * 15 * 3
    )

    return summary


# ==================================================
# LOAD GEMINI REPORT
# ==================================================

@st.cache_data
def load_gemini_report(path):

    with open(path, "r", encoding="utf-8") as file:
        return file.read()


# ==================================================
# CHECK INPUT FILES
# ==================================================

missing_files = []

for path in [
    WATER_DATA_PATH,
    REPORT_PATH,
    GRID_CONTEXT_PATH,
]:

    if not path.exists():
        missing_files.append(path)


if missing_files:

    st.error("Required water resource data is missing.")

    for path in missing_files:
        st.write(str(path))

    st.stop()


try:

    water_data = load_water_data(WATER_DATA_PATH)

    district_data = load_district_data(GRID_CONTEXT_PATH)

    gemini_report = load_gemini_report(REPORT_PATH)

except Exception as error:

    st.error(f"Unable to load water resource data: {error}")
    st.stop()


# ==================================================
# DATA FRESHNESS WARNING
# ==================================================

max_age = district_data[
    "maximum_observation_age_hours"
].max()

st.subheader("Data Reliability")

if pd.isna(max_age) or max_age > 6:

    st.warning(
        f"""
        Risk observations are stale.

        Maximum observation age: {max_age:.2f} hours
        (where available).

        All risk-based recommendations must be treated
        as planning-only until fresh observations arrive.
        """
        if pd.notna(max_age)
        else
        "Risk observation age is unavailable. "
        "Recommendations are for planning only."
    )

else:

    st.success(
        f"Risk observations are within the 6-hour freshness limit. "
        f"Maximum observation age: {max_age:.2f} hours."
    )

st.info(
    """
    APWRIMS figures represent reported groundwater availability.
    They are not confirmed potable water stocks or immediately
    deployable emergency supplies. Field verification is required.
    """
)

st.divider()


# ==================================================
# OVERALL WATER AVAILABILITY
# ==================================================

st.subheader("Regional Groundwater Availability")

total_tmc = water_data[
    "reported_available_groundwater_tmc"
].sum()

total_billion_litres = water_data[
    "reported_availability_billion_litres"
].sum()

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Districts Covered",
        len(water_data),
    )

with col2:

    st.metric(
        "Reported Groundwater",
        f"{total_tmc:,.2f} TMC",
    )

with col3:

    st.metric(
        "Reported Availability",
        f"{total_billion_litres:,.2f} Billion L",
    )


# ==================================================
# DISTRICT-WISE AVAILABILITY
# ==================================================

st.divider()

st.subheader("District-wise Water Availability")

availability = water_data[
    [
        "district",
        "reported_available_groundwater_tmc",
        "reported_availability_billion_litres",
    ]
].copy()

availability.columns = [
    "District",
    "Reported Groundwater (TMC)",
    "Reported Availability (Billion Litres)",
]

availability = availability.sort_values(
    "Reported Groundwater (TMC)",
    ascending=False,
)

st.dataframe(
    availability,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Reported Groundwater (TMC)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Reported Availability (Billion Litres)": (
            st.column_config.NumberColumn(format="%.3f")
        ),
    },
)


# ==================================================
# AVAILABILITY CHART
# ==================================================

st.subheader("Groundwater Availability Comparison")

chart_data = availability.set_index("District")[
    ["Reported Groundwater (TMC)"]
]

st.bar_chart(chart_data)


# ==================================================
# DISTRICT RISK AND WATER DEMAND
# ==================================================

st.divider()

st.subheader("District-wise Risk and Water Demand")

display_data = district_data[
    [
        "district_name",
        "total_population",
        "high_risk_population",
        "average_risk_score",
        "scenario_water_demand_litres",
    ]
].copy()

display_data.columns = [
    "District",
    "Total Population",
    "High-Risk Population",
    "Average Risk Score",
    "Illustrative Water Demand (Litres)",
]

st.dataframe(
    display_data,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Total Population": st.column_config.NumberColumn(
            format="%.0f"
        ),
        "High-Risk Population": st.column_config.NumberColumn(
            format="%.0f"
        ),
        "Average Risk Score": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Illustrative Water Demand (Litres)": (
            st.column_config.NumberColumn(format="%,.0f")
        ),
    },
)

st.caption(
    "Demand is an illustrative scenario: 15 litres/person/day "
    "for 3 days, applied to population in High, Very High, "
    "Severe or Critical risk cells. It is not confirmed demand."
)


# ==================================================
# GEMINI RECOMMENDATIONS
# ==================================================

st.divider()

st.header("🤖 Gemini Water Allocation Recommendations")

st.markdown(
    """
    The following report is generated by Gemini using the
    integrated risk, population and APWRIMS groundwater data.
    """
)

st.markdown(gemini_report)


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "RESCUE AI | Cyclone Disaster Management and "
    "Water Resource Decision Support System"
)
