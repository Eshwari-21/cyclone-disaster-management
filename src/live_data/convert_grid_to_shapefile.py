
import geopandas as gpd
from pathlib import Path

# Input grid
input_file = Path("data/processed/coastal_ap_grid_1km.gpkg")

# Output folder
output_folder = Path("data/processed/live/grid_shapefile")
output_folder.mkdir(parents=True, exist_ok=True)

# Read the grid
grid = gpd.read_file(input_file)

print("Grid rows:", len(grid))
print("Grid columns:", list(grid.columns))
print("CRS:", grid.crs)

# Convert to WGS84 for Earth Engine
grid = grid.to_crs("EPSG:4326")

# Save as shapefile
output_file = output_folder / "coastal_ap_grid_1km.shp"
grid.to_file(output_file, driver="ESRI Shapefile")

print("Shapefile created:", output_file)
