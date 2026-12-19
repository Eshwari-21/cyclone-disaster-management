
from pathlib import Path
import html
import pandas as pd
import streamlit as st


# ==================================================
# PATHS
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

WATER_DATA_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "resource_allocation" / "groundwater"
    / "apwrims_five_district_availability.csv"
)

REPORT_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "resource_allocation" / "water_only"
    / "gemini_water_allocation_recommendations.md"
)

GRID_CONTEXT_PATH = (
    ROOT_DIR / "data" / "processed" / "live"
    / "resource_allocation" / "live_grid_context.csv"
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="RESCUE AI | Water Resources",
    page_icon="💧",
    layout="wide",
)


# ==================================================
# COLORFUL DASHBOARD STYLING
# ==================================================

st.markdown("""
<style>
.block-container {
    max-width: 1450px;
    padding-top: 1.8rem;
    padding-bottom: 3rem;
}

.stApp {
    background-color: #f3f7fc;
}

.hero {
    background: linear-gradient(120deg, #102c50, #12659a, #1687b5);
    padding: 32px;
    border-radius: 20px;
    color: white;
    margin-bottom: 25px;
    box-shadow: 0 8px 25px rgba(17, 67, 110, .18);
}

.hero h1 {
    color: white !important;
    font-size: 2.25rem;
    font-weight: 750;
    margin-bottom: 8px;
}

.hero p {
    color: #e2f2ff !important;
    font-size: 1rem;
}

.hero-meta {
    color: #bfe5ff;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.2px;
    margin-top: 18px;
}

.section-heading {
    color: #163b61;
    font-size: 1.35rem;
    font-weight: 750;
    margin-top: 10px;
}

.section-subtitle {
    color: #718096;
    font-size: .88rem;
    margin-top: -5px;
    margin-bottom: 18px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e1eaf4;
    border-radius: 15px;
    padding: 17px;
    box-shadow: 0 4px 14px rgba(35, 70, 110, .06);
}

div[data-testid="stMetricLabel"] {
    color: #60758d;
    font-weight: 600;
}

div[data-testid="stMetricValue"] {
    color: #135d91;
    font-weight: 750;
}

.overview-card {
    background: white;
    border: 1px solid #e2ebf5;
    border-radius: 15px;
    padding: 20px;
    min-height: 135px;
    box-shadow: 0 4px 14px rgba(35, 70, 110, .05);
}

.overview-card h4 {
    color: #174c78;
    margin-bottom: 9px;
    font-size: 1rem;
}

.overview-card p {
    color: #687c91;
    font-size: .85rem;
    margin-bottom: 0;
}

.chart-card {
    background: white;
    border: 1px solid #e1eaf4;
    border-radius: 17px;
    padding: 20px;
    box-shadow: 0 5px 18px rgba(35, 70, 110, .06);
}

.chart-value {
    background: #f1f7fd;
    border: 1px solid #dce9f5;
    border-radius: 11px;
    padding: 12px;
    margin-top: 12px;
    text-align: center;
}

.chart-value strong,
.chart-value span {
    display: block;
    color: #174c78;
    font-size: .8rem;
    margin: 4px 0;
}

.comparison-card {
    background: white;
    border: 1px solid #dce8f4;
    border-radius: 17px;
    padding: 17px;
    box-shadow: 0 5px 18px rgba(35, 70, 110, .06);
}

.district-card {
    background: linear-gradient(145deg, #ffffff, #edf6ff);
    border: 1px solid #d7e7f6;
    border-radius: 17px;
    padding: 17px;
    min-height: 140px;
    box-shadow: 0 5px 15px rgba(27, 76, 125, .07);
    margin-bottom: 8px;
}

.district-card h4 {
    color: #174d7a;
    font-size: 1rem;
    margin-bottom: 9px;
}

.district-card p {
    color: #60758b;
    font-size: .84rem;
    margin: 4px 0;
}

.priority-tag {
    display: inline-block;
    background: #dceeff;
    color: #145c91;
    border-radius: 20px;
    padding: 5px 10px;
    font-size: .72rem;
    font-weight: 750;
    margin-bottom: 9px;
}

div.stButton > button {
    border-radius: 10px;
    border: 1px solid #176da8;
    background: #176da8;
    color: white;
    font-weight: 650;
    min-height: 42px;
    transition: .2s;
}

div.stButton > button:hover {
    background: #104d7b;
    color: white;
    border-color: #104d7b;
}

div.stButton > button:focus {
    color: white;
    border-color: #0e4975;
}

.detail-panel {
    background: linear-gradient(135deg, #10365f, #12699d, #1684b3);
    border-radius: 19px;
    padding: 27px;
    color: white;
    box-shadow: 0 8px 25px rgba(17, 67, 110, .18);
    margin-top: 16px;
    margin-bottom: 20px;
}

.detail-panel h2,
.detail-panel h3,
.detail-panel h4 {
    color: white !important;
}

.detail-panel p,
.detail-panel li {
    color: #e6f3ff !important;
    line-height: 1.7;
}

.detail-panel .detail-label {
    color: #a9dcff;
    font-size: .78rem;
    font-weight: 750;
    letter-spacing: 1px;
}

.limitations-card {
    background: linear-gradient(135deg, #ffffff, #edf5fc);
    border: 1px solid #d5e5f4;
    border-radius: 18px;
    padding: 23px;
    box-shadow: 0 5px 18px rgba(35, 70, 110, .06);
}

.limitation-item {
    background: white;
    border-left: 4px solid #2587bb;
    border-radius: 10px;
    padding: 13px 15px;
    margin: 10px 0;
}

.limitation-item strong {
    color: #174c78;
    display: block;
    margin-bottom: 4px;
}

.limitation-item span {
    color: #687c91;
    font-size: .85rem;
}

.footer-card {
    background: #102f50;
    color: #d8eaff;
    padding: 17px;
    border-radius: 13px;
    text-align: center;
    font-size: .82rem;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

@media(max-width: 700px) {
    .hero h1 {
        font-size: 1.65rem;
    }
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# FORMATTING FUNCTIONS
# ==================================================

def fmt(value, digits=2):
    return (
        f"{value:,.{digits}f}"
        if pd.notna(value)
        else "N/A"
    )


def fmt_population(value):
    return (
        f"{value / 1_000_000:.2f}M"
        if pd.notna(value)
        else "N/A"
    )


def fmt_demand(value):
    if pd.isna(value):
        return "N/A"

    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M L"

    return f"{value:,.0f} L"


# ==================================================
# LOAD DATA
# ==================================================

@st.cache_data
def load_water_data(path):
    data = pd.read_csv(path)

    required_columns = [
        "district",
        "reported_available_groundwater_tmc",
        "reported_availability_billion_litres",
    ]

    missing = [
        c for c in required_columns
        if c not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing groundwater columns: {missing}"
        )

    for column in required_columns[1:]:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    return data


@st.cache_data
def load_district_data(path):
    grid = pd.read_csv(path)

    required_columns = [
        "district_name",
        "risk_category",
        "risk_score",
        "population_sum",
        "max_rainfall_mm_hr",
        "observation_age_hours",
    ]

    missing = [
        c for c in required_columns
        if c not in grid.columns
    ]

    if missing:
        raise ValueError(
            f"Missing live grid columns: {missing}"
        )

    # ----------------------------------------------
    # NUMERIC CONVERSION
    # ----------------------------------------------

    numeric_columns = [
        "population_sum",
        "risk_score",
        "max_rainfall_mm_hr",
        "observation_age_hours",
    ]

    for column in numeric_columns:
        grid[column] = pd.to_numeric(
            grid[column],
            errors="coerce"
        )

    grid["population_sum"] = (
        grid["population_sum"].fillna(0)
    )

    # ----------------------------------------------
    # HIGH-RISK POPULATION
    # ----------------------------------------------

    high_categories = {
        "high",
        "very high",
        "severe",
        "critical",
    }

    grid["high_risk_population"] = (
        grid["population_sum"].where(
            grid["risk_category"]
            .astype(str)
            .str.strip()
            .str.lower()
            .isin(high_categories),
            0
        )
    )

    # ----------------------------------------------
    # DISTRICT-WISE AGGREGATION
    # ----------------------------------------------

    summary = (
        grid.groupby("district_name")
        .agg(
            total_population=(
                "population_sum", "sum"
            ),
            high_risk_population=(
                "high_risk_population", "sum"
            ),
            average_risk_score=(
                "risk_score", "mean"
            ),
            maximum_risk_score=(
                "risk_score", "max"
            ),
            maximum_rainfall=(
                "max_rainfall_mm_hr", "max"
            ),

            # Most recent observation available
            # in each district = smallest age.
            latest_observation_age_hours=(
                "observation_age_hours", "min"
            ),
        )
        .reset_index()
    )

    # ----------------------------------------------
    # ILLUSTRATIVE WATER DEMAND
    # ----------------------------------------------

    summary["scenario_water_demand_litres"] = (
        summary["high_risk_population"] * 15 * 3
    )

    return summary


@st.cache_data
def load_gemini_report(path):
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


# ==================================================
# FILE CHECK
# ==================================================

missing_files = [
    p for p in [
        WATER_DATA_PATH,
        REPORT_PATH,
        GRID_CONTEXT_PATH,
    ]
    if not p.exists()
]

if missing_files:
    st.error("Required water resource data is missing.")

    for p in missing_files:
        st.write(str(p))

    st.stop()


# ==================================================
# LOAD ALL DATA
# ==================================================

try:
    water_data = load_water_data(WATER_DATA_PATH)

    district_data = load_district_data(
        GRID_CONTEXT_PATH
    )

    gemini_report = load_gemini_report(
        REPORT_PATH
    )

except Exception as error:
    st.error(
        f"Unable to load water resource data: {error}"
    )
    st.stop()


# ==================================================
# COMBINE DATA
# ==================================================

combined = pd.merge(
    district_data,
    water_data,
    left_on="district_name",
    right_on="district",
    how="left",
)

district_order = [
    "Srikakulam",
    "Visakhapatnam",
    "Vizianagaram",
    "Anakapalli",
    "Kakinada",
]

combined["_order"] = combined["district_name"].apply(
    lambda x: (
        district_order.index(x)
        if x in district_order
        else len(district_order)
    )
)

combined = (
    combined.sort_values("_order")
    .drop(columns="_order")
    .reset_index(drop=True)
)

# Overall maximum among the five district-level
# latest observation ages.
max_age = combined[
    "latest_observation_age_hours"
].max()

total_tmc = combined[
    "reported_available_groundwater_tmc"
].sum()

total_billion_litres = combined[
    "reported_availability_billion_litres"
].sum()

total_high_risk = combined[
    "high_risk_population"
].sum()


# ==================================================
# DISTRICT GUIDANCE
# ==================================================

guidance = {
    "Srikakulam": {
        "priority": "Priority 1 · Very High",
        "reason": (
            "Highest average and maximum risk scores, "
            "a very large high-risk population and "
            "the highest illustrative water demand."
        ),
        "planning": [
            "Prioritize emergency water planning for highly exposed communities.",
            "Identify and verify accessible groundwater and alternative water sources.",
            "Plan storage, distribution points and backup supply arrangements.",
        ],
        "recommendations": [
            "Coordinate water-supply planning in vulnerable settlements.",
            "Verify source quality and actual extraction capacity.",
            "Monitor risk changes and update supply plans.",
        ],
    },

    "Visakhapatnam": {
        "priority": "Priority 2 · High",
        "reason": (
            "Very high exposed population and the lowest "
            "reported groundwater availability among the "
            "five districts."
        ),
        "planning": [
            "Assess alternative water sources and backup supply options.",
            "Prioritize vulnerable settlements for distribution planning.",
            "Verify accessible groundwater and storage capacity.",
        ],
        "recommendations": [
            "Identify additional supply and tanker options.",
            "Check quality and accessibility of local sources.",
            "Prepare contingency arrangements.",
        ],
    },

    "Vizianagaram": {
        "priority": "Priority 3 · High",
        "reason": (
            "High-risk population and elevated average "
            "and maximum risk scores."
        ),
        "planning": [
            "Identify settlements requiring emergency water support.",
            "Assess accessible sources and local storage facilities.",
            "Prepare district-level distribution arrangements.",
        ],
        "recommendations": [
            "Prioritize supply routes to vulnerable communities.",
            "Verify available groundwater and source quality.",
            "Review local storage and backup arrangements.",
        ],
    },

    "Anakapalli": {
        "priority": "Priority 4 · Moderate",
        "reason": (
            "Smaller high-risk population and illustrative "
            "demand, but moderate-risk exposure requires "
            "preparedness."
        ),
        "planning": [
            "Monitor moderate- and high-risk settlements.",
            "Verify local water sources and storage capacity.",
            "Maintain contingency distribution plans.",
        ],
        "recommendations": [
            "Prepare local distribution plans.",
            "Track changing rainfall and risk conditions.",
            "Keep backup supply arrangements ready.",
        ],
    },

    "Kakinada": {
        "priority": "Priority 5 · Lower",
        "reason": (
            "Lowest average and maximum risk scores, with "
            "no population in the selected high-risk categories."
        ),
        "planning": [
            "Continue monitoring changing risk levels.",
            "Assess normal community water requirements separately.",
            "Maintain emergency supply arrangements.",
        ],
        "recommendations": [
            "Review rainfall and risk indicators regularly.",
            "Verify routine community water requirements.",
            "Retain contingency arrangements.",
        ],
    },
}


# ==================================================
# HERO
# ==================================================

st.markdown("""
<div class="hero">
    <h1>💧 Water Resource Management</h1>
    <p>
        Groundwater availability, district risk and water planning.
    </p>
    <div class="hero-meta">
        COASTAL ANDHRA PRADESH &nbsp; | &nbsp;
        5 DISTRICTS &nbsp; | &nbsp; PLANNING DATA
    </div>
</div>
""", unsafe_allow_html=True)


# ==================================================
# KPI CARDS
# ==================================================

k1, k2, k3, k4 = st.columns(4)

with k1:
    st.metric(
        "Total Reported Groundwater",
        f"{total_tmc:,.2f} TMC"
    )

with k2:
    st.metric(
        "Districts Covered",
        len(combined)
    )

with k3:
    st.metric(
        "High-Risk Population",
        f"{total_high_risk / 1_000_000:.2f}M"
    )

with k4:
    st.metric(
        "Oldest District's Latest Observation",
        f"{max_age:.2f} hours"
        if pd.notna(max_age)
        else "N/A"
    )


# ==================================================
# PROJECT OVERVIEW
# ==================================================

st.markdown(
    '<div class="section-heading">Project & Data Overview</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="section-subtitle">
Understand the information used in this water resource planning view.
</div>
""", unsafe_allow_html=True)

overview = st.columns(3)

overview_items = [
    (
        "💧 Groundwater Availability",
        "Reported APWRIMS groundwater availability across five districts."
    ),
    (
        "🌧️ Risk & Population",
        "Integrated grid-level risk categories, population and observation age."
    ),
    (
        "🤖 Water Planning",
        "Illustrative water demand and Gemini-generated recommendations."
    ),
]

for col, (heading, description) in zip(
    overview, overview_items
):
    with col:
        st.markdown(
            f"""
            <div class="overview-card">
                <h4>{heading}</h4>
                <p>{description}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==================================================
# DATA RELIABILITY
# ==================================================

st.markdown(
    '<div class="section-heading">Data Reliability</div>',
    unsafe_allow_html=True
)

if pd.isna(max_age):

    st.warning(
        "Observation age is unavailable. "
        "Recommendations should be treated as planning-only."
    )

elif max_age > 6:

    st.warning(
        f"At least one district's latest available observation "
        f"is stale. Maximum district-level age: "
        f"{max_age:.2f} hours. Treat recommendations as planning-only."
    )

else:

    st.success(
        f"All five districts have latest available observations "
        f"within the 6-hour freshness limit. "
        f"Maximum district-level age: {max_age:.2f} hours."
    )

st.info(
    "APWRIMS figures represent reported groundwater availability. "
    "They are not confirmed potable water stocks or immediately "
    "deployable emergency supplies. Field verification is required."
)


# ==================================================
# GROUNDWATER CHART
# ==================================================

st.markdown(
    '<div class="section-heading">Groundwater Availability by District</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="section-subtitle">
Reported groundwater availability across the five coastal districts.
</div>
""", unsafe_allow_html=True)

chart_data = (
    combined[
        ["district_name", "reported_available_groundwater_tmc"]
    ]
    .dropna()
    .set_index("district_name")
)

with st.container():

    st.markdown(
        '<div class="chart-card">',
        unsafe_allow_html=True
    )

    st.markdown("**Reported Groundwater (TMC)**")

    st.bar_chart(
        chart_data,
        color="#1684c4",
        height=280,
    )

    value_columns = st.columns(5)

    for col, (_, row) in zip(
        value_columns, combined.iterrows()
    ):

        tmc = row["reported_available_groundwater_tmc"]

        litres = row["reported_availability_billion_litres"]

        with col:
            st.markdown(
                f"""
                <div class="chart-value">
                    <strong>{html.escape(row['district_name'])}</strong>
                    <span>{fmt(tmc)} TMC</span>
                    <span>{fmt(litres, 3)} Billion L</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )


# ==================================================
# FIVE-DISTRICT COMPARISON
# ==================================================

st.markdown(
    '<div class="section-heading">Five-District Comparison</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="section-subtitle">
Compare risk, rainfall, population, groundwater and illustrative demand.
</div>
""", unsafe_allow_html=True)

comparison_metrics = [
    ("Total Population", "total_population", fmt_population),

    ("High-Risk Population", "high_risk_population", fmt_population),

    ("Average Risk Score", "average_risk_score", fmt),

    ("Maximum Risk Score", "maximum_risk_score", fmt),

    (
        "Maximum Rainfall Intensity (mm/hr)",
        "maximum_rainfall",
        fmt
    ),

    (
        "Groundwater (TMC)",
        "reported_available_groundwater_tmc",
        fmt
    ),

    (
        "Illustrative Water Demand",
        "scenario_water_demand_litres",
        fmt_demand
    ),

    (
        "Availability (Billion L)",
        "reported_availability_billion_litres",
        lambda x: fmt(x, 3)
    ),
]

comparison_rows = []

for label, field, formatter in comparison_metrics:

    item = {"Metric": label}

    for _, row in combined.iterrows():

        item[row["district_name"]] = formatter(
            row[field]
        )

    comparison_rows.append(item)


# ----------------------------------------------
# DISTRICT-WISE OBSERVATION FRESHNESS
# ----------------------------------------------

status_item = {
    "Metric": "Latest Observation Age"
}

for _, row in combined.iterrows():

    age = row["latest_observation_age_hours"]

    if pd.isna(age):

        status_item[row["district_name"]] = "Unavailable"

    elif age > 6:

        status_item[row["district_name"]] = (
            f"Stale ({age:.2f} hrs)"
        )

    else:

        status_item[row["district_name"]] = (
            f"Fresh ({age:.2f} hrs)"
        )

comparison_rows.append(status_item)

comparison_table = pd.DataFrame(
    comparison_rows
)

with st.container():

    st.markdown(
        '<div class="comparison-card">',
        unsafe_allow_html=True
    )

    st.dataframe(
        comparison_table,
        use_container_width=True,
        hide_index=True,
        height=390,
    )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

st.caption(
    "Demand is illustrative: 15 litres/person/day for three days, "
    "applied to High, Very High, Severe and Critical risk cells."
)

st.caption(
    "Maximum rainfall intensity is the highest available "
    "max_rainfall_mm_hr value among grid cells in each district. "
    "Latest observation age is the freshest available grid "
    "observation in each district."
)



# ==================================================
# DISTRICT CARDS
# ==================================================

st.markdown(
    '<div class="section-heading">District-wise Risk & Water Demand</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="section-subtitle">
Tap a district card to explore its risk profile and water planning details.
</div>
""", unsafe_allow_html=True)

if "selected_water_district" not in st.session_state:
    st.session_state.selected_water_district = (
        combined.iloc[0]["district_name"]
    )

for start in range(0, len(combined), 3):

    rows = combined.iloc[start:start + 3]
    columns = st.columns(3)

    for col, (_, row) in zip(columns, rows.iterrows()):

        district = row["district_name"]
        info = guidance.get(district, {})

        risk = fmt(row["average_risk_score"])
        groundwater = fmt(
            row["reported_available_groundwater_tmc"]
        )

        priority = html.escape(
            info.get("priority", "Not assigned")
        )

        card_html = f"""
        <div class="district-card">

            <h4>📍 {html.escape(district)}</h4>

            <span class="priority-tag">
                {priority}
            </span>

            <p>
                Average Risk:
                <b>{risk}</b>
            </p>

            <p>
                Groundwater:
                <b>{groundwater} TMC</b>
            </p>

        </div>
        """

        with col:

            st.html(card_html)

            if st.button(
                "Tap to View Details  →",
                key=f"district_{district}",
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.selected_water_district == district
                    else "secondary"
                ),
            ):
                st.session_state.selected_water_district = district
                st.rerun()


# ==================================================
# BLUE DISTRICT DETAIL PANEL
# ==================================================

selected_name = (
    st.session_state.selected_water_district
)

selected_rows = combined[
    combined["district_name"] == selected_name
]

if not selected_rows.empty:

    selected = selected_rows.iloc[0]

    info = guidance.get(selected_name, {})

    planning_html = "".join(
        f"<li>{html.escape(item)}</li>"
        for item in info.get("planning", [])
    )

    recommendations_html = "".join(
        f"<li>{html.escape(item)}</li>"
        for item in info.get("recommendations", [])
    )

    reason = html.escape(
        info.get("reason", "No explanation available.")
    )

    priority = html.escape(
        info.get("priority", "Priority not assigned")
    )

    detail_html = f"""
    <div class="detail-panel">

        <div class="detail-label">
            SELECTED DISTRICT
        </div>

        <h2 style="margin-top:8px;">
            📍 {html.escape(selected_name)}
        </h2>

        <p>{priority}</p>

        <hr style="border-color:rgba(255,255,255,.25);">

        <h3>Why this district has this priority</h3>

        <p>{reason}</p>

        <hr style="border-color:rgba(255,255,255,.25);">

        <h3>Water Resource Planning</h3>

        <ul>
            {planning_html}
        </ul>

        <hr style="border-color:rgba(255,255,255,.25);">

        <h3>Recommendations</h3>

        <ul>
            {recommendations_html}
        </ul>

    </div>
    """

    st.html(detail_html)

    d1, d2, d3, d4 = st.columns(4)

    with d1:

        st.metric(
            "Average Risk",
            fmt(selected["average_risk_score"])
        )

    with d2:

        st.metric(
            "Maximum Risk",
            fmt(selected["maximum_risk_score"])
        )

    with d3:

        st.metric(
            "High-Risk Population",
            f"{selected['high_risk_population']:,.0f}"
        )

    with d4:

        st.metric(
            "Illustrative Water Demand",
            fmt_demand(
                selected["scenario_water_demand_litres"]
            )
        )


# ==================================================
# LIMITATIONS CARD
# ==================================================

st.markdown(
    '<div class="section-heading">Limitations & Data Considerations</div>',
    unsafe_allow_html=True
)

limitations = [
    (
        "⚠️ Risk observations may be stale",
        (
            f"Maximum district-level latest observation age: "
            f"{max_age:.2f} hours."
            if pd.notna(max_age)
            else "Observation age is unavailable."
        ),
    ),

    (
        "💧 Groundwater is not confirmed emergency supply",
        "Reported availability does not guarantee potable water, "
        "accessibility or immediate extraction capacity.",
    ),

    (
        "📊 Water demand is illustrative",
        "The scenario uses 15 litres/person/day for three days "
        "for selected high-risk population categories.",
    ),

    (
        "🤖 Priority explanations are interpretations",
        "These explanations are planning guidance, not validated "
        "predictive scores.",
    ),

    (
        "ℹ️ Zero scenario demand does not mean zero water requirement",
        "Normal community water requirements still exist even when "
        "the selected high-risk population is zero.",
    ),
]

st.markdown(
    '<div class="limitations-card">',
    unsafe_allow_html=True
)

for heading, description in limitations:

    st.markdown(
        f"""
        <div class="limitation-item">
            <strong>{heading}</strong>
            <span>{description}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    '</div>',
    unsafe_allow_html=True
)


# ==================================================
# GEMINI REPORT
# ==================================================

st.markdown(
    '<div class="section-heading">🤖 Gemini Water Allocation Recommendations</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="section-subtitle">
AI-generated recommendations using integrated risk, population and groundwater data.
</div>
""", unsafe_allow_html=True)

with st.expander(
    "View Complete Gemini Recommendation Report"
):

    st.markdown(gemini_report)


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer-card">
    RESCUE AI | Cyclone Disaster Management and Water Resource Decision Support System
</div>
""", unsafe_allow_html=True)
