
import pandas as pd
import pytest

import live_system.resource_allocation.allocation_reporter as reporter


@pytest.fixture
def synthetic_results():
    return pd.DataFrame({
        "district_name": [
            "Anakapalli",
            "Kakinada",
            "Srikakulam",
            "Visakhapatnam",
            "Vizianagaram"
        ],
        "food_demand": [100, 200, 300, 400, 500],
        "food_kits_available": [50] * 5,
        "food_kits_allocated": [50] * 5,
        "food_kits_shortage": [50, 150, 250, 350, 450],
        "water_demand": [1000, 2000, 3000, 4000, 5000],
        "water_litres_available": [500] * 5,
        "water_litres_allocated": [500] * 5,
        "water_litres_shortage": [500, 1500, 2500, 3500, 4500],
        "medical_demand": [10, 20, 30, 40, 50],
        "medical_kits_available": [5] * 5,
        "medical_kits_allocated": [5] * 5,
        "medical_kits_shortage": [5, 15, 25, 35, 45],
        "rescue_teams_available": [10] * 5,
        "rescue_teams_allocated": [0] * 5,
        "rescue_team_allocation_status": ["NOT_MODELED"] * 5,
        "priority_score": [50, 60, 90, 80, 70],
        "priority_rank": [5, 4, 1, 2, 3],
        "data_status": ["STALE_TEST_DATA"] * 5,
        "execution_mode": ["TESTING_ONLY"] * 5
    })


@pytest.fixture
def generated_report(tmp_path, monkeypatch, synthetic_results):
    input_file = tmp_path / "synthetic_results.csv"
    output_file = tmp_path / "synthetic_report.csv"

    synthetic_results.to_csv(input_file, index=False)

    monkeypatch.setattr(reporter, "INPUT", input_file)
    monkeypatch.setattr(reporter, "OUTPUT", output_file)

    reporter.generate_report()

    return pd.read_csv(output_file)


def test_report_contains_all_five_districts(generated_report):
    assert len(generated_report) == 5
    assert generated_report["district_name"].nunique() == 5


def test_report_preserves_stale_data_status(generated_report):
    assert set(generated_report["data_status"]) == {
        "STALE_TEST_DATA"
    }


def test_report_preserves_testing_mode(generated_report):
    assert set(generated_report["execution_mode"]) == {
        "TESTING_ONLY"
    }


def test_report_preserves_rescue_team_limitation(generated_report):
    assert set(generated_report["rescue_team_allocation_status"]) == {
        "NOT_MODELED"
    }
    assert (generated_report["rescue_teams_allocated"] == 0).all()


def test_report_has_no_missing_values(generated_report):
    assert not generated_report.isnull().any().any()
