
from pathlib import Path

import geopandas as gpd
import folium
import pandas as pd
import streamlit as st

from streamlit_folium import st_folium


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Interactive Cyclone Risk Map",
    page_icon="🗺️",
    layout="wide"
)


# ==================================================
# DATA PATH
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "risk"
    / "live_risk_map.gpkg"
)


# ==================================================
# DASHBOARD DESIGN
# ==================================================

st.markdown("""
<style>

/* Full page background */

.stApp {
    background-color: #f5f7fb;
}

/* Full width content */

.block-container {
    max-width: 100%;
    padding: 1.5rem 2.5rem 2rem 2.5rem;
}

/* Dark blue full-width header */

.dashboard-header {
    background: linear-gradient(120deg, #183b60 0%, #285b85 100%);
    padding: 29px 34px;
    border-radius: 15px;
    margin-bottom: 25px;
    width: 100%;
}

.dashboard-title {
    color: #ffffff !important;
    font-size: 29px;
    font-weight: 650;
    margin: 0 0 9px 0;
}

.dashboard-subtitle {
    color: #d6e4f0 !important;
    font-size: 14px;
    margin: 0;
}

/* Section headings */

.section-heading {
    color: #344f6b;
    font-size: 20px;
    font-weight: 650;
    margin-bottom: 5px;
}

.section-subtitle {
    color: #8292a3;
    font-size: 13px;
    margin-bottom: 13px;
}

/* Visualization and filter panels */

.section-panel {
    background: #edf3f9;
    border: 1px solid #dbe5ef;
    border-radius: 13px;
    padding: 17px 21px;
    margin-bottom: 13px;
}

/* Summary heading */

.summary-heading {
    color: #344f6b;
    font-size: 21px;
    font-weight: 650;
    margin-top: 8px;
    margin-bottom: 17px;
}

/* Metric cards */

.metric-card {
    min-height: 128px;
    border-radius: 13px;
    padding: 17px 18px;
    border: 1px solid rgba(80, 100, 125, 0.13);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    margin-bottom: 8px;
}

.metric-icon {
    font-size: 21px;
    margin-bottom: 8px;
}

.metric-label {
    font-size: 13px;
    font-weight: 550;
    margin-bottom: 8px;
}

.metric-value {
    font-size: 26px;
    font-weight: 650;
    line-height: 1.2;
}

/* Pastel blue */

.metric-blue {
    background: #edf5fc;
    color: #365b7b;
}

.metric-blue .metric-icon {
    color: #789bb9;
}

/* Pastel rose */

.metric-rose {
    background: #fbeeee;
    color: #875656;
}

.metric-rose .metric-icon {
    color: #c58b8b;
}

/* Pastel cream */

.metric-cream {
    background: #fbf4e9;
    color: #876c42;
}

.metric-cream .metric-icon {
    color: #c2a16e;
}

/* Pastel purple */

.metric-purple {
    background: #f1eef9;
    color: #685b89;
}

.metric-purple .metric-icon {
    color: #9a8cbd;
}

/* Pastel green */

.metric-green {
    background: #eef6f0;
    color: #4f735b;
}

.metric-green .metric-icon {
    color: #86a991;
}

/* Input labels */

div[data-testid="stRadio"] label,
div[data-testid="stMultiSelect"] label,
div[data-testid="stSelectbox"] label {
    color: #536b83;
    font-weight: 550;
}

/* Radio spacing */

div[data-testid="stRadio"] {
    padding-top: 5px;
    padding-bottom: 3px;
}

/* Dividers */

hr {
    border-color: #dfe7ef !important;
}

/* Alerts */

div[data-testid="stAlert"] {
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SUMMARY CARD FUNCTION
# ==================================================

def render_metric_card(label, value, icon, card_class):

    st.markdown(
        f"""
        <div class="metric-card {card_class}">
            <div>
                <div class="metric-icon">{icon}</div>
                <div class="metric-label">{label}</div>
            </div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# RISK CATEGORY COLOURS
# ==================================================

RISK_COLORS = {
    "Low": "#2EAD65",
    "Moderate": "#F4C542",
    "High": "#F28C28",
    "Very High": "#D62828"
}


# ==================================================
# LOAD GEOGRAPHIC DATA
# ==================================================

@st.cache_data
def load_risk_data(path):

    gdf = gpd.read_file(path)

    if gdf.empty:
        raise ValueError("The geographic dataset is empty.")

    if gdf.crs is None:
        raise ValueError("The geographic dataset has no CRS.")

    gdf = gdf.to_crs(epsg=4326)

    return gdf


# ==================================================
# PAGE HEADER
# ==================================================

st.markdown("""
<div class="dashboard-header">
    <div class="dashboard-title">
        🗺️ Interactive Cyclone Risk Map
    </div>
    <div class="dashboard-subtitle">
        Geospatial risk monitoring and live rainfall context
        for coastal Andhra Pradesh.
    </div>
</div>
""", unsafe_allow_html=True)


if not DATA_PATH.exists():
    st.error(f"Risk dataset not found: {DATA_PATH}")
    st.stop()

try:
    gdf = load_risk_data(str(DATA_PATH))

except Exception as error:
    st.error(f"Unable to load risk data: {error}")
    st.stop()


# ==================================================
# MAP VISUALIZATION
# ==================================================

st.markdown("""
<div class="section-panel">
    <div class="section-heading">Map Visualization</div>
    <div class="section-subtitle">
        Select the geographical information layer
        you want to visualize.
    </div>
</div>
""", unsafe_allow_html=True)

selected_layer = st.radio(
    "Select Map Layer",
    [
        "Historical Cyclone Risk",
        "Live Rainfall Monitoring"
    ],
    horizontal=True
)


# ==================================================
# MAP FILTERS
# ==================================================

st.markdown("""
<div class="section-panel">
    <div class="section-heading">Map Filters</div>
    <div class="section-subtitle">
        Filter grid cells according to historical risk,
        rainfall status and observation freshness.
    </div>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:

    risk_options = ["All"] + sorted(
        gdf["baseline_risk_category"].dropna().unique().tolist()
    )

    selected_risks = st.multiselect(
        "Historical Risk Category",
        risk_options[1:],
        default=risk_options[1:]
    )

with col2:

    rainfall_options = ["All"] + sorted(
        gdf["live_rainfall_status"].dropna().unique().tolist()
    )

    selected_rainfall = st.selectbox(
        "Rainfall Status",
        rainfall_options
    )

with col3:

    freshness_options = ["All"] + sorted(
        gdf["observation_status"].dropna().unique().tolist()
    )

    selected_freshness = st.selectbox(
        "Observation Freshness",
        freshness_options
    )


# ==================================================
# APPLY FILTERS
# ==================================================

filtered = gdf[
    gdf["baseline_risk_category"].isin(selected_risks)
].copy()

if selected_rainfall != "All":
    filtered = filtered[
        filtered["live_rainfall_status"] == selected_rainfall
    ]

if selected_freshness != "All":
    filtered = filtered[
        filtered["observation_status"] == selected_freshness
    ]


# ==================================================
# DYNAMIC SUMMARY METRICS
# ==================================================

st.divider()

if selected_layer == "Historical Cyclone Risk":

    st.markdown(
        '<div class="summary-heading">Historical Risk Summary</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        render_metric_card(
            "Total Grid Cells",
            f"{len(filtered):,}",
            "▦",
            "metric-blue"
        )

    with col2:

        very_high = (
            filtered["baseline_risk_category"] == "Very High"
        ).sum()

        render_metric_card(
            "Very High Risk Cells",
            f"{very_high:,}",
            "▲",
            "metric-rose"
        )

    with col3:

        high = (
            filtered["baseline_risk_category"] == "High"
        ).sum()

        render_metric_card(
            "High Risk Cells",
            f"{high:,}",
            "◆",
            "metric-cream"
        )

    with col4:

        mean_score = filtered["baseline_risk_score"].mean()

        render_metric_card(
            "Mean Risk Score",
            f"{mean_score:.2f}/100",
            "◉",
            "metric-purple"
        )

else:

    st.markdown(
        '<div class="summary-heading">Live Rainfall Monitoring Summary</div>',
        unsafe_allow_html=True
    )

    fresh_data = filtered[
        filtered["observation_status"] == "Fresh"
    ].copy()

    stale_count = (
        filtered["observation_status"] == "Stale"
    ).sum()

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        render_metric_card(
            "Total Grid Cells",
            f"{len(filtered):,}",
            "▦",
            "metric-blue"
        )

    with col2:

        render_metric_card(
            "Fresh Observations",
            f"{len(fresh_data):,}",
            "◉",
            "metric-green"
        )

    with col3:

        render_metric_card(
            "Stale Observations",
            f"{stale_count:,}",
            "◷",
            "metric-rose"
        )

    with col4:

        if not fresh_data.empty:

            rainfall_positive = (
                pd.to_numeric(
                    fresh_data["latest_rainfall_mm_hr"],
                    errors="coerce"
                ) > 0
            ).sum()

            st.metric(
                "Rainfall-Positive Cells",
                f"{rainfall_positive:,}"
            )

        else:

            st.metric(
                "Rainfall-Positive Cells",
                "Unavailable"
            )

    if fresh_data.empty:

        st.warning(
            "No fresh satellite observations are available. "
            "Current rainfall conditions cannot be determined "
            "from the available dataset."
        )


# ==================================================
# OBSERVATION FRESHNESS
# ==================================================

if not gdf.empty:

    latest_time = pd.to_datetime(
        gdf["latest_observation_time"],
        utc=True,
        errors="coerce"
    ).max()

    latest_age = pd.to_numeric(
        gdf["observation_age_hours"],
        errors="coerce"
    ).max()

    if pd.notna(latest_time):

        st.info(
            f"Latest satellite observation: "
            f"{latest_time.strftime('%d %B %Y, %H:%M UTC')} | "
            f"Maximum observation age: {latest_age:.1f} hours. "
            "Check freshness before interpreting rainfall conditions."
        )


# ==================================================
# INTERACTIVE MAP
# ==================================================

st.divider()

st.subheader("Geographic Risk Distribution")

if filtered.empty:
    st.warning("No grid cells match the selected filters.")
    st.stop()

minx, miny, maxx, maxy = filtered.total_bounds

center_lat = (miny + maxy) / 2
center_lon = (minx + maxx) / 2

risk_map = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=7,
    tiles="OpenStreetMap",
    control_scale=True
)

tooltip_fields = [
    "grid_id",
    "baseline_risk_category",
    "baseline_risk_score",
    "latest_rainfall_mm_hr",
    "observed_rainfall_mm",
    "observation_status"
]

tooltip_aliases = [
    "Grid ID:",
    "Historical Risk:",
    "Risk Score:",
    "Latest Rainfall (mm/hr):",
    "Observed Accumulation (mm):",
    "Freshness:"
]


def style_function(feature):

    properties = feature["properties"]

    if selected_layer == "Historical Cyclone Risk":

        category = properties.get(
            "baseline_risk_category",
            "Unknown"
        )

        color = RISK_COLORS.get(category, "#808080")

    else:

        freshness = properties.get(
            "observation_status"
        )

        rainfall = properties.get(
            "latest_rainfall_mm_hr"
        )

        if freshness != "Fresh":
            color = "#808080"

        elif rainfall is None:
            color = "#808080"

        elif rainfall == 0:
            color = "#E5E7EB"

        elif rainfall < 2.5:
            color = "#A5D8FF"

        elif rainfall < 7.5:
            color = "#339AF0"

        elif rainfall < 15:
            color = "#1971C2"

        else:
            color = "#1864AB"

    return {
        "fillColor": color,
        "color": "#333333",
        "weight": 0.25,
        "fillOpacity": 0.7
    }


folium.GeoJson(
    filtered,
    name="Historical Risk Grid",
    style_function=style_function,
    highlight_function=lambda feature: {
        "weight": 2,
        "color": "#000000",
        "fillOpacity": 0.85
    },
    tooltip=folium.GeoJsonTooltip(
        fields=tooltip_fields,
        aliases=tooltip_aliases,
        sticky=True
    )
).add_to(risk_map)


# ==================================================
# MAP LEGEND
# ==================================================

if selected_layer == "Historical Cyclone Risk":

    legend_html = """
    <div style="position:fixed;bottom:35px;left:35px;
    z-index:9999;background:white;padding:12px;
    border:1px solid grey;border-radius:6px;font-size:13px;">
    <b>Historical Cyclone Risk</b><br>
    <span style="color:#2EAD65;">■</span> Low<br>
    <span style="color:#F4C542;">■</span> Moderate<br>
    <span style="color:#F28C28;">■</span> High<br>
    <span style="color:#D62828;">■</span> Very High
    </div>
    """

else:

    legend_html = """
    <div style="position:fixed;bottom:35px;left:35px;
    z-index:9999;background:white;padding:12px;
    border:1px solid grey;border-radius:6px;font-size:13px;">
    <b>Live Rainfall (mm/hr)</b><br>
    <span style="color:#808080;">■</span> Stale / Unavailable<br>
    <span style="color:#E5E7EB;">■</span> Zero recorded<br>
    <span style="color:#A5D8FF;">■</span> Below 2.5<br>
    <span style="color:#339AF0;">■</span> 2.5 – 7.5<br>
    <span style="color:#1971C2;">■</span> 7.5 – 15<br>
    <span style="color:#1864AB;">■</span> 15 or above
    </div>
    """

risk_map.get_root().html.add_child(
    folium.Element(legend_html)
)


folium.LayerControl().add_to(risk_map)

risk_map.fit_bounds([
    [miny, minx],
    [maxy, maxx]
])


# ==================================================
# DISPLAY MAP
# ==================================================

map_result = st_folium(
    risk_map,
    width=None,
    height=650,
    returned_objects=["last_clicked"],
    key="rescue_ai_risk_map"
)


# ==================================================
# SELECTED GRID INFORMATION
# ==================================================

st.divider()

st.subheader("Selected Grid Cell Information")

clicked = map_result.get("last_clicked")

if clicked:

    from shapely.geometry import Point

    selected_point = Point(
        clicked["lng"],
        clicked["lat"]
    )

    matching = filtered[
        filtered.geometry.covers(selected_point)
    ]

    if not matching.empty:

        selected = matching.iloc[0]

        st.markdown(f"### {selected['grid_id']}")

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Historical Risk",
                selected["baseline_risk_category"]
            )

        with c2:
            st.metric(
                "Risk Score",
                f"{selected['baseline_risk_score']:.2f}/100"
            )

        with c3:
            st.metric(
                "Population",
                f"{selected['population_sum']:,.0f}"
            )

        c4, c5, c6 = st.columns(3)

        with c4:
            st.metric(
                "Latest Rainfall",
                f"{selected['latest_rainfall_mm_hr']:.2f} mm/hr"
            )

        with c5:
            st.metric(
                "Observed Accumulation",
                f"{selected['observed_rainfall_mm']:.2f} mm"
            )

        with c6:
            st.metric(
                "Observation Status",
                selected["observation_status"]
            )

        st.caption(
            "Population is the existing grid-level population estimate. "
            "It is not a count of confirmed affected people."
        )

    else:

        st.info(
            "No grid cell was found at the selected map location."
        )

else:

    st.info(
        "Click inside a grid cell on the map to view its detailed information."
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "RESCUE AI | Historical Risk and Live Rainfall Context"
)
