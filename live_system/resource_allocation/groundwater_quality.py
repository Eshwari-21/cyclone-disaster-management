from pathlib import Path
from datetime import datetime, timezone
import json
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

TELEMETRY_FILE = (
    ROOT_DIR / "data" / "raw" / "groundwater" /
    "groundwater_telemetry_20261213_200619.csv"
)

GROUNDWATER_DIR = (
    ROOT_DIR / "data" / "processed" / "live" /
    "resource_allocation" / "groundwater"
)

APWRIMS_DIR = GROUNDWATER_DIR

OUTPUT_DIR = (
    ROOT_DIR / "data" / "processed" /
    "live" / "resource_allocation"
)

TARGET_DISTRICTS = [
    "SRIKAKULAM",
    "VIZIANAGARAM",
    "VISAKHAPATNAM",
    "ANAKAPALLI",
    "KAKINADA"
]

ANOMALY_THRESHOLD_M = -50.0
FRESHNESS_LIMIT_HOURS = 24


def load_latest_apwrims():

    files = sorted(
        APWRIMS_DIR.glob("apwrims_groundwater_*.json")
    )

    if not files:
        raise FileNotFoundError("No APWRIMS snapshot found.")

    with files[-1].open(encoding="utf-8") as file:
        return json.load(file)


def process_groundwater():

    if not TELEMETRY_FILE.exists():
        raise FileNotFoundError(TELEMETRY_FILE)

    print("Loading NWDP telemetry...")

    df = pd.read_csv(TELEMETRY_FILE, low_memory=False)

    df["District"] = df["District"].astype(str).str.upper().str.strip()

    df["reading_m"] = pd.to_numeric(
        df["Groundwater Level Telemetry 6 Hourly (meter)"],
        errors="coerce"
    )

    df["timestamp"] = pd.to_datetime(
        df["Data Acquisition Time"],
        errors="coerce",
        utc=True
    )

    df = df.dropna(
        subset=["District", "Station", "reading_m", "timestamp"]
    )

    df["quality_flag"] = "REVIEW"

    df.loc[
        df["reading_m"] < ANOMALY_THRESHOLD_M,
        "quality_flag"
    ] = "EXTREME_REVIEW"

    df.loc[
        df["reading_m"] >= ANOMALY_THRESHOLD_M,
        "quality_flag"
    ] = "WITHIN_PROVISIONAL_SCREEN"

    latest = (
        df.sort_values("timestamp")
        .groupby(["District", "Station"], as_index=False)
        .tail(1)
        .copy()
    )

    now = datetime.now(timezone.utc)

    latest["observation_age_hours"] = (
        now - latest["timestamp"]
    ).dt.total_seconds() / 3600

    latest["freshness_status"] = "FRESH"

    latest.loc[
        latest["observation_age_hours"] > FRESHNESS_LIMIT_HOURS,
        "freshness_status"
    ] = "STALE"

    latest["quality_flag"] = "REVIEW"

    latest.loc[
        latest["reading_m"] < ANOMALY_THRESHOLD_M,
        "quality_flag"
    ] = "EXTREME_REVIEW"

    latest.loc[
        latest["reading_m"] >= ANOMALY_THRESHOLD_M,
        "quality_flag"
    ] = "WITHIN_PROVISIONAL_SCREEN"

    summaries = []

    for district in TARGET_DISTRICTS:

        district_data = latest[
            latest["District"] == district
        ]

        screened = district_data[
            district_data["quality_flag"] ==
            "WITHIN_PROVISIONAL_SCREEN"
        ]

        if district_data.empty:
            summaries.append({
                "district": district,
                "telemetry_available": False,
                "station_count": 0,
                "screened_station_count": 0,
                "median_latest_reading_m": None,
                "latest_observation": None,
                "fresh_station_count": 0,
                "stale_station_count": 0,
                "extreme_review_station_count": 0
            })
            continue

        summaries.append({
            "district": district,
            "telemetry_available": True,
            "station_count": int(len(district_data)),
            "screened_station_count": int(len(screened)),
            "median_latest_reading_m": (
                float(screened["reading_m"].median())
                if not screened.empty else None
            ),
            "latest_observation": (
                district_data["timestamp"].max().isoformat()
            ),
            "fresh_station_count": int(
                (district_data["freshness_status"] == "FRESH").sum()
            ),
            "stale_station_count": int(
                (district_data["freshness_status"] == "STALE").sum()
            ),
            "extreme_review_station_count": int(
                (district_data["quality_flag"] == "EXTREME_REVIEW").sum()
            )
        })

    apwrims = load_latest_apwrims()

    output = {
        "generated_at": now.isoformat(),
        "telemetry_source": "NWDP",
        "telemetry_measurement": (
            "Groundwater Level Telemetry 6 Hourly (meter)"
        ),
        "anomaly_screening_threshold_m": ANOMALY_THRESHOLD_M,
        "freshness_limit_hours": FRESHNESS_LIMIT_HOURS,
        "threshold_note": (
            "Provisional screening threshold only; "
            "not a validated physical groundwater limit."
        ),
        "telemetry_districts": summaries,
        "apwrims_source": "APWRIMS",
        "apwrims_retrieved_at": apwrims["retrieved_at"],
        "apwrims_districts": apwrims["districts"]
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = now.strftime("%Y%m%d_%H%M%S")

    latest.to_csv(
        OUTPUT_DIR / f"nwdp_latest_station_status_{timestamp}.csv",
        index=False
    )

    with (
        OUTPUT_DIR /
        f"groundwater_quality_summary_{timestamp}.json"
    ).open("w", encoding="utf-8") as file:
        json.dump(output, file, indent=4)

    print("\nGROUNDWATER PROCESSING COMPLETED")
    print("--------------------------------")
    print("Raw telemetry records:", len(df))
    print("Latest station records:", len(latest))
    print("Extreme review readings:", int(
        (df["quality_flag"] == "EXTREME_REVIEW").sum()
    ))

    print("\nDISTRICT SUMMARY")

    print(pd.DataFrame(summaries).to_string(index=False))

    print("\nAPWRIMS districts:", len(apwrims["districts"]))
    print("Output directory:", OUTPUT_DIR)

    return output


if __name__ == "__main__":
    process_groundwater()
