import geopandas as gpd

grid = gpd.read_file("data/processed/live/grid_shapefile/coastal_ap_grid_1km.shp")
districts = gpd.read_file("data/raw/boundaries/coastal_ap_districts.geojson.gpkg")

grid = grid.to_crs(districts.crs)
grid["geometry"] = grid.geometry.representative_point()

joined = gpd.sjoin(
    grid,
    districts[["district_name", "district_id", "geometry"]],
    how="left",
    predicate="within"
)

mapping = joined[["grid_id", "district_name", "district_id"]]

assert len(mapping) == 17737
assert mapping["grid_id"].is_unique
assert mapping["district_name"].notna().all()

output = "data/processed/live/grid_district_mapping.csv"
mapping.to_csv(output, index=False)

print("Saved:", output)
print("Grid cells:", len(mapping))
print(mapping.groupby("district_name").size())
