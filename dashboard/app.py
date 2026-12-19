
from pathlib import Path

import geopandas as gpd
import folium
import pandas as pd
import streamlit as st

from shapely.geometry import Point
from streamlit_folium import st_folium


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Geographic Risk Distribution",
    page_icon="🗺️",
    layout="wide",
)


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
# PAGE DESIGN
# ==================================================

st.markdown(
    """
    <style>

    /* Full-width page */
    .block-container {
        max-width: 100% !important;
        width: 100% !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        padding-top: 1.5rem !important;
    }

    /* Background */
    .stApp {
        background-color: #f5f7fb;
    }

    /* Main heading banner */
    .geo-header {
        width: 100%;
        box-sizing: border-box;
        background: linear-gradient(110deg, #183b60, #285b85);
        padding: 28px 32px;
        border-radius: 13px;
        margin-bottom: 25px;
    }

    /* Main heading */
    .geo-title {
        color: white;
        font-size: 30px;
        font-weight: 700;
        margin: 0;
    }

    /* Subtitle */
    .geo-subtitle {
        color: #dce8f3;
        font-size: 14px;
        margin-top: 8px;
    }

    /* Layer heading */
    .layer-heading {
        color: #244665;
        font-size: 20px;
        font-weight: 650;
        margin-bottom: 5px;
    }

    .layer-subtitle {
        color: #75869a;
        font-size: 13px;
        margin-bottom: 15px;
    }

    /* Card content */
    .layer-card-title {
        color: #365b7b;
        font-size: 17px;
        font-weight: 650;
        margin-bottom: 5px;
    }

    .layer-card-description {
        color: #71849a;
        font-size: 13px;
        min-height: 38px;
    }

    /* Buttons */
    div.st-key-live_layer button,
    div.st-key-historical_layer button {
        width: 100%;
        border-radius: 9px;
        min-height: 43px;
        font-weight: 600;
    }

    /* Selected button */
    div.st-key-live_layer button[kind="primary"],
    div.st-key-historical_layer button[kind="primary"] {
        background-color: #dcebf8;
        color: #244665;
        border: 1px solid #8aaccb;
    }

    /* Unselected button */
    div.st-key-live_layer button[kind="secondary"],
    div.st-key-historical_layer button[kind="secondary"] {
        background-color: #ffffff;
        color: #365b7b;
        border: 1px solid #dce5ef;
    }

    /* Hover */
    div.st-key-live_layer button:hover,
    div.st-key-historical_layer button:hover {
        border-color: #789fbe;
        color: #244665;
    }

    /* Section spacing */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 12px;
    }

    /* Divider */
    hr {
        border-color: #dce5ef;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# MAIN PAGE HEADER
# ==================================================

st.markdown(
    """
    <div class="geo-header">
        <div class="geo-title">
            Geographic Risk Distribution
        </div>
        <div class="geo-subtitle">
            Explore cyclone risk patterns and satellite-derived
            rainfall observations across coastal Andhra Pradesh.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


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
        errors="coerce",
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
# MAP LAYER SELECTION - INTERACTIVE CARDS
# ==================================================

if "risk_map_layer" not in st.session_state:
    st.session_state["risk_map_layer"] = (
        "Live Rainfall Monitoring"
    )


st.markdown(
    """
    <div class="layer-heading">
        Select Map Layer
    </div>

    <div class="layer-subtitle">
        Choose a monitoring layer to explore its geographic distribution.
    </div>
    """,
    unsafe_allow_html=True,
)


col1, col2 = st.columns(2, gap="large")


# ------------------------------
# LIVE RAINFALL CARD
# ------------------------------

with col1:

    live_selected = (
        st.session_state["risk_map_layer"]
        == "Live Rainfall Monitoring"
    )

    with st.container(border=True):

        st.markdown(
            '<div class="layer-card-title">'
            '🌧️ Live Rainfall Monitoring</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="layer-card-description">'
            'Explore satellite-derived rainfall distribution '
            'and rainfall intensity across the study area.'
            '</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "Selected ✓" if live_selected else "View Live Rainfall",
            key="live_layer",
            type="primary" if live_selected else "secondary",
            use_container_width=True,
        ):
            st.session_state["risk_map_layer"] = (
                "Live Rainfall Monitoring"
            )
            st.rerun()


# ------------------------------
# HISTORICAL RISK CARD
# ------------------------------

with col2:

    historical_selected = (
        st.session_state["risk_map_layer"]
        == "Historical Cyclone Risk"
    )

    with st.container(border=True):

        st.markdown(
            '<div class="layer-card-title">'
            '🌀 Historical Cyclone Risk</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="layer-card-description">'
            'Explore the baseline cyclone risk categories '
            'and their geographic distribution.'
            '</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "Selected ✓" if historical_selected else "View Historical Risk",
            key="historical_layer",
            type="primary" if historical_selected else "secondary",
            use_container_width=True,
        ):
            st.session_state["risk_map_layer"] = (
                "Historical Cyclone Risk"
            )
            st.rerun()


selected_layer = st.session_state["risk_map_layer"]


if selected_layer == "Live Rainfall Monitoring":

    st.caption(
        f"GPM Rainfall Observation | {REFERENCE_TIME}"
    )


st.divider()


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
            "#808080",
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
