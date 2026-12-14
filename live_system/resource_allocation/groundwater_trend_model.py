from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "data/raw/groundwater/groundwater_telemetry_20261213_200619.csv"
OUTPUT = ROOT / "data/processed/live/resource_allocation/groundwater"
VALUE = "Groundwater Level Telemetry 6 Hourly (meter)"

def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT)
    df["date"] = pd.to_datetime(df["Data Acquisition Time"], errors="coerce")
    df["reading"] = pd.to_numeric(df[VALUE], errors="coerce")

    df = df.dropna(subset=["Station", "District", "date", "reading"])
    df = df[df["reading"].between(-50, 50)].copy()

    df["month"] = df["date"].dt.to_period("M")
    monthly = (
        df.groupby(["District", "Station", "month"], as_index=False)
        ["reading"].median()
    )

    monthly["month_index"] = (
        monthly["month"].astype("int64")
    )

    coefficients = []
    predictions = []
    metrics = []

    for (district, station), group in monthly.groupby(
        ["District", "Station"]
    ):
        group = group.sort_values("month_index").copy()

        if len(group) < 4:
            continue

        train = group.iloc[:-2]
        test = group.iloc[-2:]

        x_train = train["month_index"].to_numpy(dtype=float)
        y_train = train["reading"].to_numpy(dtype=float)

        slope, intercept = np.polyfit(x_train, y_train, 1)

        predicted = intercept + slope * test["month_index"].to_numpy()
        errors = test["reading"].to_numpy() - predicted

        coefficients.append({
            "District": district,
            "Station": station,
            "intercept": intercept,
            "slope_m_per_month": slope,
            "training_months": len(train),
            "total_months": len(group),
        })

        for actual, estimate, month in zip(
            test["reading"], predicted, test["month"]
        ):
            predictions.append({
                "District": district,
                "Station": station,
                "month": str(month),
                "actual_m": actual,
                "predicted_m": estimate,
                "absolute_error_m": abs(actual - estimate),
            })

        metrics.append({
            "District": district,
            "Station": station,
            "validation_MAE_m": np.mean(np.abs(errors)),
            "validation_months": len(test),
        })

    pd.DataFrame(coefficients).to_csv(
        OUTPUT / "groundwater_model_coefficients.csv", index=False
    )

    pd.DataFrame(predictions).to_csv(
        OUTPUT / "groundwater_model_predictions.csv", index=False
    )

    pd.DataFrame(metrics).to_csv(
        OUTPUT / "groundwater_model_validation.csv", index=False
    )

    print("GROUNDWATER TREND MODEL COMPLETED")
    print("Stations modelled:", len(coefficients))

    if metrics:
        print(
            "Overall holdout MAE:",
            round(
                pd.DataFrame(predictions)["absolute_error_m"].mean(), 3
            ),
            "m"
        )

    print("Outputs saved to:", OUTPUT)


if __name__ == "__main__":
    main()