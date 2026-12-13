
import ee
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone


# ==========================================
# 1. CONFIGURATION
# ==========================================

GEE_PROJECT = "rescueai-516300"

GRID_ASSET = (
    "projects/rescueai-516300/assets/coastal_ap_grid_1km"
)

GPM_COLLECTION = "NASA/GPM_L3/IMERG_V07"

BATCH_SIZE = 1000

# Internal marker for missing rainfall.
# It will be converted back to None before saving.
NO_DATA_VALUE = -9999

OUTPUT_DIR = Path("data/processed/live")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. INITIALIZE EARTH ENGINE
# ==========================================

def initialize_earth_engine():

    ee.Initialize(project=GEE_PROJECT)

    print("Earth Engine initialized successfully.")


# ==========================================
# 3. PREPARE GRID
# ==========================================

def prepare_grid():

    grid = ee.FeatureCollection(GRID_ASSET)

    # Convert all geometries into centroid Points.
    grid = grid.map(
        lambda feature: feature.setGeometry(
            feature.geometry().centroid(1)
        )
    )

    # Store centroid coordinates as properties.
    def add_coordinates(feature):

        coordinates = feature.geometry().coordinates()

        return feature.set({

            "longitude": coordinates.get(0),

            "latitude": coordinates.get(1)

        })

    grid = grid.map(add_coordinates)

    total_count = grid.size().getInfo()

    print("Total study-area grid cells:", total_count)

    return grid, total_count


# ==========================================
# 4. GET LATEST GPM OBSERVATION
# ==========================================

def get_latest_gpm_image():

    collection = ee.ImageCollection(GPM_COLLECTION)

    latest_image = collection.sort(
        "system:time_start",
        False
    ).first()

    observation_time = ee.Date(
        latest_image.get("system:time_start")
    ).format("YYYY-MM-dd HH:mm:ss").getInfo()

    rainfall_image = latest_image.select("precipitation")

    print("Latest GPM observation:", observation_time)

    return rainfall_image, observation_time


# ==========================================
# 5. EXTRACT RAINFALL IN BATCHES
# ==========================================

def extract_rainfall(
    grid,
    total_count,
    rainfall_image,
    observation_time
):

    records = []

    # Fill masked pixels with a temporary marker.
    # This ensures grid cells are not dropped during sampling.
    # The marker will be converted back to missing data.
    sampling_image = rainfall_image.unmask(
        NO_DATA_VALUE,
        False
    )

    for offset in range(0, total_count, BATCH_SIZE):

        current_batch = min(
            BATCH_SIZE,
            total_count - offset
        )

        print(
            f"\nProcessing grid cells "
            f"{offset + 1} to {offset + current_batch}"
        )

        # Retrieve the current batch on the server.
        batch = ee.FeatureCollection(
            grid.toList(BATCH_SIZE, offset)
        )

        # Sample rainfall and retrieve grid properties
        # together in a single Earth Engine request.
        sampled = sampling_image.sampleRegions(

            collection=batch,

            properties=[
                "grid_id",
                "longitude",
                "latitude"
            ],

            scale=10000,

            geometries=False,

            tileScale=4

        )

        sampled_features = sampled.getInfo()["features"]

        # Convert sampled features into records.
        for feature in sampled_features:

            properties = feature["properties"]

            grid_id = properties.get("grid_id")

            rainfall_value = properties.get(
                "precipitation",
                NO_DATA_VALUE
            )

            # Restore missing values.
            if (
                rainfall_value is None
                or rainfall_value == NO_DATA_VALUE
            ):

                rainfall_value = None

            records.append({

                "grid_id": grid_id,

                "observation_time": observation_time,

                "rainfall_mm_hr": rainfall_value,

                "longitude": properties.get("longitude"),

                "latitude": properties.get("latitude")

            })

        print(
            f"Completed {len(records)} "
            f"of {total_count} grid cells"
        )

    return pd.DataFrame(records)


# ==========================================
# 6. VALIDATE RESULTS
# ==========================================

def validate_results(df, expected_count):

    print("\n========== VALIDATION ==========")

    total_rows = len(df)

    unique_ids = df["grid_id"].nunique()

    available = df["rainfall_mm_hr"].notna().sum()

    missing = df["rainfall_mm_hr"].isna().sum()

    print("Expected grid cells:", expected_count)

    print("Total output rows:", total_rows)

    print("Unique grid IDs:", unique_ids)

    print("Available rainfall values:", available)

    print("Missing rainfall values:", missing)

    if total_rows != expected_count:

        raise ValueError(
            "Grid row count validation failed."
        )

    if df["grid_id"].isna().any():

        raise ValueError(
            "Missing grid IDs detected."
        )

    if unique_ids != expected_count:

        raise ValueError(
            "Duplicate or missing grid IDs detected."
        )

    if df["longitude"].isna().any():

        raise ValueError(
            "Missing longitude values detected."
        )

    if df["latitude"].isna().any():

        raise ValueError(
            "Missing latitude values detected."
        )

    if available + missing != expected_count:

        raise ValueError(
            "Rainfall count validation failed."
        )

    print("\nAll validation checks passed.")


# ==========================================
# 7. SAVE CSV
# ==========================================

def save_results(df):

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    output_file = OUTPUT_DIR / (
        f"gpm_rainfall_optimized_{timestamp}.csv"
    )

    df.to_csv(output_file, index=False)

    print("\nRainfall data saved successfully.")

    print("Output file:", output_file)


# ==========================================
# 8. MAIN EXECUTION
# ==========================================

def collect_latest_rainfall():

    initialize_earth_engine()

    grid, total_count = prepare_grid()

    rainfall_image, observation_time = (
        get_latest_gpm_image()
    )

    df = extract_rainfall(
        grid,
        total_count,
        rainfall_image,
        observation_time
    )

    validate_results(df, total_count)

    save_results(df)


if __name__ == "__main__":

    try:

        collect_latest_rainfall()

    except Exception:

        import traceback

        print("\nRAINFALL COLLECTION FAILED")

        traceback.print_exc()
