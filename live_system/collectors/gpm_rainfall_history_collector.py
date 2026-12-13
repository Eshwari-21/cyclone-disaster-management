
"""Collect historical GPM rainfall observations for every study grid cell."""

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

# First test: one historical day.
START_DATE = "2026-12-05"
END_DATE = "2026-12-06"

OUTPUT_DIR = (
    Path("data/processed/live/history/raw")
)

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

    grid = grid.map(
        lambda feature: feature.setGeometry(
            feature.geometry().centroid(1)
        )
    )

    total_count = grid.size().getInfo()

    print("Total study-area grid cells:", total_count)

    return grid, total_count


# ==========================================
# 4. LOAD HISTORICAL GPM COLLECTION
# ==========================================

def load_historical_collection():

    collection = (
        ee.ImageCollection(GPM_COLLECTION)
        .filterDate(START_DATE, END_DATE)
        .sort("system:time_start")
    )

    total_images = collection.size().getInfo()

    print("\nHistorical collection loaded.")
    print("Start date:", START_DATE)
    print("End date:", END_DATE)
    print("Available observations:", total_images)

    if total_images == 0:
        raise ValueError("No GPM observations found.")

    return collection


# ==========================================
# 5. EXTRACT ONE IMAGE
# ==========================================

def extract_one_observation(
    grid,
    total_count,
    image,
    observation_time
):

    records = []

    rainfall_image = image.select("precipitation")

    for offset in range(0, total_count, BATCH_SIZE):

        current_batch = min(
            BATCH_SIZE,
            total_count - offset
        )

        print(
            f"Processing grid cells "
            f"{offset + 1} to {offset + current_batch}"
        )

        batch = ee.FeatureCollection(
            grid.toList(BATCH_SIZE, offset)
        )

        batch_features = batch.getInfo()["features"]

        sampled = rainfall_image.sampleRegions(
            collection=batch,
            properties=["grid_id"],
            scale=10000,
            geometries=False,
            tileScale=4
        )

        sampled_features = sampled.getInfo()["features"]

        rainfall_lookup = {}

        for sampled_feature in sampled_features:

            properties = sampled_feature["properties"]

            grid_id = properties.get("grid_id")

            if grid_id is not None:
                rainfall_lookup[grid_id] = properties.get(
                    "precipitation"
                )

        for feature in batch_features:

            properties = feature["properties"]

            grid_id = properties.get("grid_id")

            rainfall = rainfall_lookup.get(grid_id)

            records.append({
                "grid_id": grid_id,
                "observation_time": observation_time,
                "rainfall_mm_hr": rainfall
            })

        print(
            f"Completed {len(records)} "
            f"of {total_count} cells"
        )

    result = pd.DataFrame(records)

    if len(result) != total_count:
        raise ValueError(
            "Observation grid row count mismatch."
        )

    if result["grid_id"].duplicated().any():
        raise ValueError(
            "Duplicate grid IDs in observation."
        )

    return result


# ==========================================
# 6. EXTRACT ALL HISTORICAL OBSERVATIONS
# ==========================================

def extract_historical_rainfall(
    grid,
    total_count,
    collection
):

    images = collection.toList(
        collection.size()
    )

    total_images = collection.size().getInfo()

    all_observations = []

    for index in range(total_images):

        print(
            f"\n========== OBSERVATION "
            f"{index + 1}/{total_images} =========="
        )

        image = ee.Image(images.get(index))

        observation_time = (
            ee.Date(
                image.get("system:time_start")
            )
            .format("YYYY-MM-dd HH:mm:ss")
            .getInfo()
        )

        observation = extract_one_observation(
            grid,
            total_count,
            image,
            observation_time
        )

        all_observations.append(observation)

        print(
            "Observation completed:",
            observation_time
        )

    if not all_observations:
        raise ValueError("No observations were extracted.")

    return pd.concat(
        all_observations,
        ignore_index=True
    )


# ==========================================
# 7. VALIDATE COMPLETE HISTORY
# ==========================================

def validate_history(df, expected_grid_count):

    print("\n========== HISTORY VALIDATION ==========")

    expected_timestamps = df["observation_time"].nunique()

    expected_rows = (
        expected_grid_count * expected_timestamps
    )

    print("Total records:", len(df))
    print("Unique grid cells:", df["grid_id"].nunique())
    print("Unique timestamps:", expected_timestamps)
    print("Expected records:", expected_rows)

    print(
        "Missing rainfall:",
        df["rainfall_mm_hr"].isna().sum()
    )

    duplicate_pairs = df.duplicated(
        subset=["grid_id", "observation_time"]
    ).sum()

    print("Duplicate grid-time pairs:", duplicate_pairs)

    if len(df) != expected_rows:
        raise ValueError("Unexpected history row count.")

    if df["grid_id"].nunique() != expected_grid_count:
        raise ValueError("Grid coverage validation failed.")

    if duplicate_pairs:
        raise ValueError("Duplicate grid-time pairs found.")

    df["rainfall_mm_hr"] = pd.to_numeric(
        df["rainfall_mm_hr"],
        errors="raise"
    )

    if (df["rainfall_mm_hr"].dropna() < 0).any():
        raise ValueError("Negative rainfall values detected.")

    print("\nHistory validation successful.")


# ==========================================
# 8. SAVE HISTORICAL CSV
# ==========================================

def save_history(df):

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    output_file = OUTPUT_DIR / (
        f"gpm_rainfall_history_{timestamp}.csv"
    )

    df.to_csv(output_file, index=False)

    print("\nHistorical rainfall saved.")
    print("Output:", output_file)


# ==========================================
# 9. MAIN EXECUTION
# ==========================================

def collect_historical_rainfall():

    initialize_earth_engine()

    grid, total_count = prepare_grid()

    collection = load_historical_collection()

    history = extract_historical_rainfall(
        grid,
        total_count,
        collection
    )

    validate_history(
        history,
        total_count
    )

    save_history(history)


if __name__ == "__main__":

    try:
        collect_historical_rainfall()

    except Exception:

        import traceback

        print("\nHISTORICAL RAINFALL COLLECTION FAILED")

        traceback.print_exc()
