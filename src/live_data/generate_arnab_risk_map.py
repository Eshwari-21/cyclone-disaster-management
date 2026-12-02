
import geopandas as gpd
import matplotlib.pyplot as plt
from pathlib import Path

input_path = Path(
    "data/processed/live/rescue_ai_arnab_event_priority.gpkg"
)

output_path = Path(
    "data/processed/live/rescue_ai_arnab_risk_map.png"
)

# Load event priority layer
data = gpd.read_file(input_path)

# Priority order and map colors
priority_order = [
    "Low Event Priority",
    "Moderate Event Priority",
    "High Event Priority",
    "Very High Event Priority",
    "Rainfall Unavailable",
]

colors = {
    "Low Event Priority": "#2ca25f",
    "Moderate Event Priority": "#fdd835",
    "High Event Priority": "#f28e2b",
    "Very High Event Priority": "#d7191c",
    "Rainfall Unavailable": "#bdbdbd",
}

# Keep categories in a consistent order
data["event_priority"] = data["event_priority"].astype(
    "category"
)

data["event_priority"] = data["event_priority"].cat.set_categories(
    priority_order,
    ordered=True,
)

# Create map
fig, ax = plt.subplots(figsize=(12, 10))

for category in priority_order:
    subset = data[data["event_priority"] == category]

    if len(subset) == 0:
        continue

    subset.plot(
        ax=ax,
        color=colors[category],
        markersize=3,
        label=category,
    )

ax.set_title(
    "Rescue AI - Cyclone Arnab Event Priority Map\n"
    "Coastal Andhra Pradesh | 26-29 October 2026",
    fontsize=15,
)

ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

ax.legend(
    title="Event Priority",
    loc="best",
    fontsize=9,
)

ax.set_aspect("equal")
plt.tight_layout()

# Save map image
plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight",
)

plt.close()

print("Grid cells mapped:", len(data))
print("Map saved to:", output_path)
