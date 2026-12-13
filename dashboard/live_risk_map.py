from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd
import streamlit as st

from shapely.geometry import Point
from streamlit_folium import st_folium


# ==================================================
# PATHS AND CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "live"
    / "risk"
    / "live_risk_map.gpkg"
)

REFERENCE_TIME = pd.Timestamp(
    "2026-12-11 01:30:00",
    tz="UTC"
)

RISK_COLORS = {
    "Low": "#2EAD65",
    "Moderate": "#F4C542",
    "High": "#F28C28",
    "Very High": "#D62828"
}

RAINFALL_COLORS = {
    "zero": "#E5E7EB",
    "very_low": "#A5D8FF",
    "low": "#339AF0",
    "moderate": "#1971C2",
    "high": "#1864AB",
    "unknown": "#808080"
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

    required_columns = [
        "grid_id",
        "baseline_risk_category",
        "baseline_risk_score",
        "population_sum",
        "latest_rainfall_mm_hr",
        "latest_observation_time",
        "geometry"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in gdf.columns
    ]

    if missing_columns:
        raise ValueError(
            "Required columns are missing: "
            + ", ".join(missing_columns)
        )

    gdf = gdf.to_crs(epsg=4326)

    gdf["latest_rainfall_mm_hr"] = pd.to_numeric(
        gdf["latest_rainfall_mm_hr"],
        errors="coerce"
    )

    gdf["baseline_risk_score"] = pd.to_numeric(
        gdf["baseline_risk_score"],
        errors="coerce"
    )

    gdf["population_sum"] = pd.to_numeric(
        gdf["population_sum"],
        errors="coerce"
    )

    return gdf


# ==================================================
# FORMATTING HELPERS
# ==================================================

def format_number(value, decimals=2):

    if pd.isna(value):
        return "Not available"

    return f"{value:,.{decimals}f}"


def get_rainfall_color(value):

    if pd.isna(value):
        return RAINFALL_COLORS["unknown"]

    if value == 0:
        return RAINFALL_COLORS["zero"]

    if value < 2.5:
        return RAINFALL_COLORS["very_low"]

    if value < 7.5:
        return RAINFALL_COLORS["low"]

    if value < 15:
        return RAINFALL_COLORS["moderate"]

    return RAINFALL_COLORS["high"]


# ==================================================
# PAGE HEADER
# ==================================================

st.title("Geographic Risk Monitoring")

st.caption(
    "Cyclone risk distribution and satellite-derived rainfall "
    "monitoring across coastal Andhra Pradesh."
)

if not DATA_PATH.exists():
    st.error(f"Risk dataset not found: {DATA_PATH}")
    st.stop()

try:
    gdf = load_risk_data(str(DATA_PATH))

except Exception as error:
    st.error(f"Unable to load geographic data: {error}")
    st.stop()


# ==================================================
# MAP LAYER SELECTION
# ==================================================

selected_layer = st.radio(
    "Map Layer",
    [
        "Live Rainfall Monitoring",
        "Historical Cyclone Risk"
    ],
    horizontal=True,
    key="risk_map_layer"
)

st.divider()


# ==================================================
# OBSERVATION REFERENCE
# ==================================================

if selected_layer == "Live Rainfall Monitoring":

    st.caption(
        "GPM Rainfall Observation | "
        "11 December 2026, 01:30 UTC"
    )


# ==================================================
# MAP PREPARATION
# ==================================================

if gdf.empty:
    st.warning("No geographic records are available.")
    st.stop()

minx, miny, maxx, maxy = gdf.total_bounds

center_lat = (miny + maxy) / 2
center_lon = (minx + maxx) / 2

risk_map = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=7,
    tiles="OpenStreetMap",
    control_scale=True
)


# ==================================================
# MAP STYLING
# ==================================================

def style_function(feature):

    properties = feature["properties"]

    if selected_layer == "Historical Cyclone Risk":

        category = properties.get(
            "baseline_risk_category"
        )

        color = RISK_COLORS.get(
            category,
            "#808080"
        )

    else:

        rainfall = properties.get(
            "latest_rainfall_mm_hr"
        )

        color = get_rainfall_color(rainfall)

    return {
        "fillColor": color,
        "color": "#555555",
        "weight": 0.25,
        "fillOpacity": 0.75
    }


def highlight_function(feature):

    return {
        "weight": 2,
        "color": "#000000",
        "fillOpacity": 0.9
    }


# ==================================================
# MAP TOOLTIP
# ==================================================

tooltip_fields = [
    "grid_id",
    "baseline_risk_category",
    "baseline_risk_score",
    "latest_rainfall_mm_hr"
]

tooltip_aliases = [
    "Grid ID:",
    "Historical Risk:",
    "Risk Score:",
    "Latest Rainfall (mm/hr):"
]


# ==================================================
# ADD GEOGRAPHIC GRID
# ==================================================

folium.GeoJson(
    gdf,
    name=selected_layer,
    style_function=style_function,
    highlight_function=highlight_function,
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
    <div style="
        position: fixed;
        bottom: 30px;
        left: 30px;
        z-index: 9999;
        background: white;
        padding: 12px 15px;
        border: 1px solid #999;
        border-radius: 6px;
        font-size: 13px;
        box-shadow: 0 1px 5px rgba(0,0,0,0.2);
    ">
        <b>Historical Cyclone Risk</b><br>
        <span style="color:#2EAD65;">■</span> Low<br>
        <span style="color:#F4C542;">■</span> Moderate<br>
        <span style="color:#F28C28;">■</span> High<br>
        <span style="color:#D62828;">■</span> Very High
    </div>
    """

else:

    legend_html = """
    <div style="
        position: fixed;
        bottom: 30px;
        left: 30px;
        z-index: 9999;
        background: white;
        padding: 12px 15px;
        border: 1px solid #999;
        border-radius: 6px;
        font-size: 13px;
        box-shadow: 0 1px 5px rgba(0,0,0,0.2);
    ">
        <b>Live Rainfall (mm/hr)</b><br>
        <span style="color:#E5E7EB;">■</span> Zero recorded<br>
        <span style="color:#A5D8FF;">■</span> Below 2.5<br>
        <span style="color:#339AF0;">■</span> 2.5 – 7.5<br>
        <span style="color:#1971C2;">■</span> 7.5 – 15<br>
        <span style="color:#1864AB;">■</span> 15 or above<br>
        <span style="color:#808080;">■</span> Missing value
    </div>
    """

risk_map.get_root().html.add_child(
    folium.Element(legend_html)
)


# ==================================================
# MAP EXTENT
# ==================================================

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
# SELECTED GRID CELL INFORMATION
# ==================================================

st.divider()

st.subheader("Selected Grid Cell Information")

clicked = (
    map_result.get("last_clicked")
    if map_result
    else None
)

if clicked:

    selected_point = Point(
        clicked["lng"],
        clicked["lat"]
    )

    matching = gdf[
        gdf.geometry.covers(selected_point)
    ]

    if not matching.empty:

        selected = matching.iloc[0]

        st.markdown(
            f"### Grid Cell: {selected['grid_id']}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Historical Risk",
                str(selected["baseline_risk_category"])
            )

        with col2:
            st.metric(
                "Risk Score",
                format_number(
                    selected["baseline_risk_score"]
                ) + "/100"
            )

        with col3:
            st.metric(
                "Population",
                (
                    f"{selected['population_sum']:,.0f}"
                    if pd.notna(selected["population_sum"])
                    else "Not available"
                )
            )

        st.metric(
            "Latest Rainfall",
            format_number(
                selected["latest_rainfall_mm_hr"]
            ) + " mm/hr"
            if pd.notna(selected["latest_rainfall_mm_hr"])
            else "Not available"
        )

        st.caption(
            "Population represents the existing grid-level "
            "population estimate, not confirmed affected people."
        )

    else:

        st.info(
            "No grid cell was found at the selected map location."
        )

else:

    st.info(
        "Select a grid cell on the map to view its information."
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "RESCUE AI | Cyclone Risk and Rainfall Monitoring"
)