import pytest
import numpy as np

from app.analytics.predictive import forecast_dataset


@pytest.fixture
def sample_records():
    return [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-02", "sales": 200},
        {"date": "2025-01-03", "sales": 300},
        {"date": "2025-01-04", "sales": 400},
        {"date": "2025-01-05", "sales": 500},
    ]


def test_forecast_dataset_successfully(sample_records):
    result = forecast_dataset(
        sample_records,
        "date",
        "sales",
        periods=3
    )

    assert result["model"] == "Linear Regression"
    assert result["target_column"] == "sales"
    assert result["date_column"] == "date"
    assert result["forecast_periods"] == 3
    assert result["training_points"] == 5
    assert len(result["forecast"]) == 3
    assert result["trend"] == "increasing"


def test_forecast_predictions_are_numeric(sample_records):
    result = forecast_dataset(
        sample_records,
        "date",
        "sales",
        periods=2
    )

    for item in result["forecast"]:
        assert isinstance(item["predicted"], float)
        assert isinstance(item["raw_predicted"], float)


def test_forecast_empty_dataset():
    with pytest.raises(ValueError, match="no records"):
        forecast_dataset([], "date", "sales")


def test_forecast_missing_date_column(sample_records):
    with pytest.raises(ValueError, match="Date column"):
        forecast_dataset(
            sample_records,
            "missing_date",
            "sales"
        )


def test_forecast_missing_target_column(sample_records):
    with pytest.raises(ValueError, match="Target column"):
        forecast_dataset(
            sample_records,
            "date",
            "missing_sales"
        )


def test_forecast_rejects_same_date_and_target_column(sample_records):
    with pytest.raises(ValueError, match="must be different"):
        forecast_dataset(
            sample_records,
            "date",
            "date"
        )


@pytest.mark.parametrize("periods", [0, -1, 91])
def test_forecast_rejects_invalid_periods(sample_records, periods):
    with pytest.raises(ValueError, match="between 1 and 90"):
        forecast_dataset(
            sample_records,
            "date",
            "sales",
            periods=periods
        )


@pytest.mark.parametrize("periods", [1.5, "7", True])
def test_forecast_rejects_non_integer_periods(
    sample_records,
    periods
):
    with pytest.raises(ValueError, match="whole number"):
        forecast_dataset(
            sample_records,
            "date",
            "sales",
            periods=periods
        )


def test_forecast_rejects_invalid_aggregation(sample_records):
    with pytest.raises(ValueError, match="Aggregation"):
        forecast_dataset(
            sample_records,
            "date",
            "sales",
            aggregation="median"
        )


def test_forecast_rejects_invalid_non_negative_type(sample_records):
    with pytest.raises(ValueError, match="non_negative"):
        forecast_dataset(
            sample_records,
            "date",
            "sales",
            non_negative="yes"
        )


def test_forecast_requires_at_least_three_distinct_dates():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-02", "sales": 200},
    ]

    with pytest.raises(ValueError, match="At least 3 distinct dates"):
        forecast_dataset(records, "date", "sales")


def test_forecast_rejects_invalid_date_column():
    records = [
        {"date": "Laptop", "sales": 100},
        {"date": "Phone", "sales": 200},
        {"date": "Tablet", "sales": 300},
    ]

    with pytest.raises(ValueError, match="not recognized as a date"):
        forecast_dataset(records, "date", "sales")


def test_forecast_rejects_unusable_numeric_values():
    records = [
        {"date": "2025-01-01", "sales": "invalid"},
        {"date": "2025-01-02", "sales": "invalid"},
        {"date": "2025-01-03", "sales": "invalid"},
    ]

    with pytest.raises(ValueError, match="no usable numeric values"):
        forecast_dataset(records, "date", "sales")


def test_forecast_supports_mean_aggregation(sample_records):
    result = forecast_dataset(
        sample_records,
        "date",
        "sales",
        aggregation="mean"
    )

    assert result["aggregation"] == "mean"
    assert len(result["historical_data"]) == 5


def test_forecast_supports_non_negative_predictions():
    records = [
        {"date": "2025-01-01", "sales": 500},
        {"date": "2025-01-02", "sales": 400},
        {"date": "2025-01-03", "sales": 300},
        {"date": "2025-01-04", "sales": 200},
        {"date": "2025-01-05", "sales": 100},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales",
        periods=3,
        non_negative=True
    )

    assert result["non_negative"] is True

    for item in result["forecast"]:
        assert item["predicted"] >= 0


def test_forecast_returns_frequency_information(sample_records):
    result = forecast_dataset(
        sample_records,
        "date",
        "sales"
    )

    assert result["frequency_method"] in [
        "inferred",
        "estimated"
    ]
    assert len(result["historical_data"]) == 5


def test_forecast_ignores_missing_dates_and_values():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": None, "sales": 200},
        {"date": "2025-01-03", "sales": None},
        {"date": "2025-01-04", "sales": 400},
        {"date": "2025-01-05", "sales": 500},
        {"date": "2025-01-06", "sales": 600},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales"
    )

    assert result["training_points"] == 4
    assert len(result["historical_data"]) == 4


def test_forecast_aggregates_duplicate_dates():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-01", "sales": 150},
        {"date": "2025-01-02", "sales": 200},
        {"date": "2025-01-03", "sales": 300},
        {"date": "2025-01-03", "sales": 350},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales",
        aggregation="sum"
    )

    assert result["training_points"] == 3
    assert len(result["historical_data"]) == 3
    assert result["historical_data"][0]["actual"] == 250
    assert result["historical_data"][2]["actual"] == 650


def test_forecast_supports_constant_values():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-02", "sales": 100},
        {"date": "2025-01-03", "sales": 100},
        {"date": "2025-01-04", "sales": 100},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales"
    )

    assert result["trend"] == "stable"
    assert result["slope_per_day"] == 0.0

    for item in result["forecast"]:
        assert item["predicted"] == 100.0


def test_forecast_estimates_irregular_date_frequency():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-02", "sales": 200},
        {"date": "2025-01-05", "sales": 300},
        {"date": "2025-01-06", "sales": 400},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales",
        periods=2
    )

    assert result["frequency_method"] == "estimated"
    assert len(result["forecast"]) == 2


def test_forecast_supports_large_numeric_values():
    records = [
        {"date": "2025-01-01", "sales": 1_000_000_000},
        {"date": "2025-01-02", "sales": 2_000_000_000},
        {"date": "2025-01-03", "sales": 3_000_000_000},
        {"date": "2025-01-04", "sales": 4_000_000_000},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales"
    )

    assert result["trend"] == "increasing"

    for item in result["forecast"]:
        assert np.isfinite(item["predicted"])
        assert item["predicted"] > 0


def test_forecast_mean_aggregates_duplicate_dates():
    records = [
        {"date": "2025-01-01", "sales": 100},
        {"date": "2025-01-01", "sales": 300},
        {"date": "2025-01-02", "sales": 200},
        {"date": "2025-01-03", "sales": 400},
    ]

    result = forecast_dataset(
        records,
        "date",
        "sales",
        aggregation="mean"
    )

    assert result["training_points"] == 3
    assert result["historical_data"][0]["actual"] == 200