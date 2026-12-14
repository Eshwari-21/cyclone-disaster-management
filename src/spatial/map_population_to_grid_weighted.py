
import geopandas as gpd
import pandas as pd
import rasterio
import numpy as np
from pathlib import Path
from shapely.geometry import box
from shapely.ops import transform
from pyproj import Transformer

POP = Path("data/raw/population/ind_ppp_2020_1km_Aggregated_UNadj.tif")
GRID = Path("data/processed/coastal_ap_grid_1km.gpkg")
OUT = Path("data/processed/population_grid_2020_weighted.csv")

print("Loading grid...")
grid = gpd.read_file(GRID).reset_index(drop=True)

if grid.crs is None:
    raise ValueError("Grid CRS is missing.")

with rasterio.open(POP) as src:
    grid = grid.to_crs(src.crs)
    transformer = Transformer.from_crs(
        src.crs, "EPSG:6933", always_xy=True
    ).transform

    # Spatial index for candidate grid cells.
    spatial_index = grid.sindex
    totals = np.zeros(len(grid), dtype=float)

    # Read only the raster window covering the study area.
    bounds = grid.total_bounds
    window = rasterio.windows.from_bounds(
        *bounds, transform=src.transform
    ).round_offsets().round_lengths()
    window = window.intersection(
        rasterio.windows.Window(0, 0, src.width, src.height)
    )

    data = src.read(1, window=window)
    window_transform = src.window_transform(window)

    print("Processing overlapping pixels...")

    for r in range(data.shape[0]):
        for c in range(data.shape[1]):
            value = data[r, c]

            if not np.isfinite(value) or value == src.nodata or value <= 0:
                continue

            left, top = rasterio.transform.xy(
                window_transform, r, c, offset="ul"
            )
            right, bottom = rasterio.transform.xy(
                window_transform, r, c, offset="lr"
            )
            pixel = box(left, bottom, right, top)

            candidates = spatial_index.query(
                pixel, predicate="intersects"
            )

            if len(candidates) == 0:
                continue

            pixel_area = transform(transformer, pixel).area
            if pixel_area <= 0:
                continue

            for idx in candidates:
                overlap = grid.geometry.iloc[idx].intersection(pixel)
                if overlap.is_empty:
                    continue

                overlap_area = transform(transformer, overlap).area
                totals[idx] += value * overlap_area / pixel_area

        if (r + 1) % 100 == 0:
            print(f"Processed {r + 1}/{data.shape[0]} rows")

result = pd.DataFrame({
    "grid_id": grid["grid_id"],
    "population_sum": np.round(totals, 2)
})

if result["grid_id"].duplicated().any():
    raise ValueError("Duplicate grid IDs.")

if not np.isfinite(result["population_sum"]).all():
    raise ValueError("Invalid population values.")

OUT.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(OUT, index=False)

print("\nVALIDATION")
print("Grid cells:", len(result))
print("Unique IDs:", result["grid_id"].nunique())
print("Total allocated population:", round(result["population_sum"].sum(), 2))
print("Saved:", OUT)
