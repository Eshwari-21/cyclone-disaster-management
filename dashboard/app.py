
from pathlib import Path

import geopandas as gpd
import folium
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

REFERENCE_TIME = "11 December 2026, 01:30 UTC"

RISK_COLORS = {
    "Low": "#2EAD65",
    "Moderate": "#F4C542",
    "High": "#F28C28",
    "Very High": "#D62828",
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
        "geometry",
    ]

    missing = [
        column
        for column in required_columns
        if column not in gdf.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    gdf = gdf.to_crs(epsg=4326)

    gdf["latest_rainfall_mm_hr"] = pd.to_numeric(
        gdf["latest_rainfall_mm_hr"],
        errors="coerce"
    )

    return gdf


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

st.subheader("Geographic Risk Distribution")

selected_layer = st.radio(
    "Map Layer",
    [
        "Live Rainfall Monitoring",
        "Historical Cyclone Risk",
    ],
    horizontal=True,
    key="risk_map_layer",
)

if selected_layer == "Live Rainfall Monitoring":

    st.caption(
        f"GPM Rainfall Observation | {REFERENCE_TIME}"
    )


# ==================================================
# MAP DATA
# ==================================================

filtered = gdf.copy()

if filtered.empty:
    st.warning("No geographic data is available.")
    st.stop()

minx, miny, maxx, maxy = filtered.total_bounds

center_lat = (miny + maxy) / 2
center_lon = (minx + maxx) / 2

risk_map = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=7,
    tiles="OpenStreetMap",
    control_scale=True,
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

        try:
            rainfall = float(rainfall)
        except (TypeError, ValueError):
            rainfall = None

        if rainfall is None or pd.isna(rainfall):
            color = "#808080"

        elif rainfall <= 0:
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
        "color": "#555555",
        "weight": 0.25,
        "fillOpacity": 0.75,
    }


# ==================================================
# MAP TOOLTIP
# ==================================================

tooltip_fields = [
    "grid_id",
    "baseline_risk_category",
    "baseline_risk_score",
    "latest_rainfall_mm_hr",
]

tooltip_aliases = [
    "Grid ID:",
    "Historical Risk:",
    "Risk Score:",
    "Latest Rainfall (mm/hr):",
]


folium.GeoJson(
    filtered,
    name=selected_layer,
    style_function=style_function,
    highlight_function=lambda feature: {
        "weight": 2,
        "color": "#000000",
        "fillOpacity": 0.9,
    },
    tooltip=folium.GeoJsonTooltip(
        fields=tooltip_fields,
        aliases=tooltip_aliases,
        sticky=True,
    ),
).add_to(risk_map)


# ==================================================
# MAP LEGEND
# ==================================================

if selected_layer == "Historical Cyclone Risk":

    legend_html = """
    <div style="
        position:fixed;
        bottom:35px;
        left:35px;
        z-index:9999;
        background:white;
        padding:12px;
        border:1px solid #999;
        border-radius:6px;
        font-size:13px;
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
        position:fixed;
        bottom:35px;
        left:35px;
        z-index:9999;
        background:white;
        padding:12px;
        border:1px solid #999;
        border-radius:6px;
        font-size:13px;
    ">
        <b>Live Rainfall (mm/hr)</b><br>
        <span style="color:#E5E7EB;">■</span> Zero rainfall<br>
        <span style="color:#A5D8FF;">■</span> Below 2.5<br>
        <span style="color:#339AF0;">■</span> 2.5 – 7.5<br>
        <span style="color:#1971C2;">■</span> 7.5 – 15<br>
        <span style="color:#1864AB;">■</span> 15 or above
    </div>
    """

risk_map.get_root().html.add_child(
    folium.Element(legend_html)
)


# ==================================================
# MAP DISPLAY
# ==================================================

risk_map.fit_bounds([
    [miny, minx],
    [maxy, maxx],
])

map_result = st_folium(
    risk_map,
    width=None,
    height=650,
    returned_objects=["last_clicked"],
    key="rescue_ai_risk_map",
)


# ==================================================
# SELECTED GRID CELL INFORMATION
# ==================================================

st.divider()

st.subheader("Selected Grid Cell Information")

clicked = map_result.get("last_clicked")

if clicked:

    selected_point = Point(
        clicked["lng"],
        clicked["lat"],
    )

    matching = filtered[
        filtered.geometry.covers(selected_point)
    ]

    if not matching.empty:

        selected = matching.iloc[0]

        st.markdown(
            f"### Grid ID: {selected['grid_id']}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Historical Risk",
                str(selected["baseline_risk_category"]),
            )

        with col2:
            score = pd.to_numeric(
                selected["baseline_risk_score"],
                errors="coerce",
            )

            st.metric(
                "Risk Score",
                f"{score:.2f}/100"
                if pd.notna(score)
                else "N/A",
            )

        with col3:
            population = pd.to_numeric(
                selected["population_sum"],
                errors="coerce",
            )

            st.metric(
                "Population",
                f"{population:,.0f}"
                if pd.notna(population)
                else "N/A",
            )

        rainfall = pd.to_numeric(
            selected["latest_rainfall_mm_hr"],
            errors="coerce",
        )

        st.metric(
            "Latest Rainfall",
            f"{rainfall:.2f} mm/hr"
            if pd.notna(rainfall)
            else "N/A",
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
    "RESCUE AI | Cyclone Risk Monitoring System"
)
