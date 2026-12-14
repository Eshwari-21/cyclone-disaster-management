
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]

RISK_FILE = (
    ROOT_DIR / "data" / "processed" / "live" /
    "risk" / "live_risk_context.csv"
)

# Corrected area-weighted population dataset
POPULATION_FILE = (
    ROOT_DIR / "data" / "processed" /
    "population_grid_2020_weighted.csv"
)

MAPPING_FILE = (
    ROOT_DIR / "data" / "processed" / "live" /
    "grid_district_mapping.csv"
)

OUTPUT_DIR = (
    ROOT_DIR / "data" / "processed" /
    "live" / "resource_allocation"
)

OUTPUT_FILE = OUTPUT_DIR / "live_grid_context.csv"

TARGET_DISTRICTS = {
    "Srikakulam",
    "Vizianagaram",
    "Visakhapatnam",
    "Anakapalli",
    "Kakinada"
}


def load_csv(path):
    if not path.exists():
        raise FileNotFoundError(f"Required input missing: {path}")
    return pd.read_csv(path)


def validate_unique_grid_ids(df, name):
    if "grid_id" not in df.columns:
        raise ValueError(f"{name} does not contain grid_id")

    if df["grid_id"].isna().any():
        raise ValueError(f"{name} contains missing grid IDs")

    if df["grid_id"].duplicated().any():
        raise ValueError(f"{name} contains duplicate grid IDs")


def build_live_grid_context():

    print("Loading live risk, weighted population and district mapping...")

    risk = load_csv(RISK_FILE)
    population = load_csv(POPULATION_FILE)
    mapping = load_csv(MAPPING_FILE)

    for df, name in [
        (risk, "Risk context"),
        (population, "Weighted population"),
        (mapping, "District mapping")
    ]:
        validate_unique_grid_ids(df, name)

    required_risk = {
        "grid_id", "risk_score", "risk_category",
        "observation_age_hours"
    }

    required_population = {"grid_id", "population_sum"}

    required_mapping = {
        "grid_id", "district_name", "district_id"
    }

    if not required_risk.issubset(risk.columns):
        raise ValueError(
            f"Missing risk columns: {required_risk - set(risk.columns)}"
        )

    if not required_population.issubset(population.columns):
        raise ValueError("Weighted population file is missing required columns.")

    if not required_mapping.issubset(mapping.columns):
        raise ValueError("District mapping is missing required columns.")

    if population["population_sum"].isna().any():
        raise ValueError("Weighted population contains missing values.")

    if (population["population_sum"] < 0).any():
        raise ValueError("Weighted population contains negative values.")

    combined = risk.merge(
        population[["grid_id", "population_sum"]],
        on="grid_id",
        how="left",
        validate="one_to_one"
    )

    combined = combined.merge(
        mapping[["grid_id", "district_name", "district_id"]],
        on="grid_id",
        how="left",
        validate="one_to_one"
    )

    if combined["population_sum"].isna().any():
        raise ValueError("Population missing for some grid cells.")

    if combined["district_name"].isna().any():
        raise ValueError("District mapping missing for some grid cells.")

    actual_districts = set(combined["district_name"].unique())

    if actual_districts != TARGET_DISTRICTS:
        raise ValueError(
            f"Unexpected district coverage: {actual_districts}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(OUTPUT_FILE, index=False)

    print("\nLIVE GRID CONTEXT CREATED")
    print("--------------------------------")
    print("Population source:", POPULATION_FILE.name)
    print("Total grid cells:", len(combined))
    print("Unique grid IDs:", combined["grid_id"].nunique())
    print("Total weighted population:", round(
        combined["population_sum"].sum(), 2
    ))
    print("Districts:", sorted(actual_districts))
    print("Output:", OUTPUT_FILE)

    print("\nDISTRICT POPULATION")
    print(
        combined.groupby("district_name")["population_sum"]
        .sum().round(2).to_string()
    )

    print("\nRAINFALL OBSERVATION AGE")
    print(combined["observation_age_hours"].describe().to_string())

    return combined


if __name__ == "__main__":
    build_live_grid_context()
