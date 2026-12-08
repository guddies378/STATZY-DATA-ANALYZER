import pandas as pd
import pytest

from app.analytics.statistics import (
    analyze_dataset,
    detect_datetime_column,
)


def test_analyze_numeric_column():
    records = [
        {"sales": 100},
        {"sales": 200},
        {"sales": 300},
        {"sales": 400},
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert result["total_records"] == 4
    assert result["total_columns"] == 1
    assert stats["data_type"] == "numeric"
    assert stats["count"] == 4
    assert stats["mean"] == 250
    assert stats["median"] == 250
    assert stats["minimum"] == 100
    assert stats["maximum"] == 400
    assert stats["sum"] == 1000


def test_analyze_categorical_column():
    records = [
        {"product": "Laptop"},
        {"product": "Phone"},
        {"product": "Laptop"},
        {"product": "Tablet"},
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["product"]

    assert stats["data_type"] == "categorical"
    assert stats["count"] == 4
    assert stats["unique_values"] == 3
    assert "Laptop" in stats["mode"]


def test_analyze_missing_values():
    records = [
        {"sales": 100},
        {"sales": None},
        {"sales": 300},
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["missing_values"] == 1
    assert stats["count"] == 2
    assert stats["mean"] == 200


def test_analyze_datetime_column():
    records = [
        {"date": "2025-01-01"},
        {"date": "2025-01-05"},
        {"date": "2025-01-10"},
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["date"]

    assert stats["data_type"] == "datetime"
    assert stats["count"] == 3
    assert stats["earliest"].startswith("2025-01-01")
    assert stats["latest"].startswith("2025-01-10")
    assert stats["range_days"] == 9


def test_analyze_empty_dataset():
    with pytest.raises(ValueError, match="no records"):
        analyze_dataset([])


def test_detect_datetime_column():
    series = pd.Series([
        "2025-01-01",
        "2025-01-02",
        "2025-01-03",
    ])

    result = detect_datetime_column("date", series)

    assert result is not None
    assert pd.api.types.is_datetime64_any_dtype(result)


def test_detect_datetime_column_rejects_regular_text():
    series = pd.Series([
        "Laptop",
        "Phone",
        "Tablet",
    ])

    result = detect_datetime_column("product", series)

    assert result is None

def test_analyze_column_with_all_missing_values():
    records = [
        {"sales": None},
        {"sales": None},
        {"sales": None}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["data_type"] == "categorical"
    assert stats["missing_values"] == 3
    assert stats["count"] == 0
    assert stats["unique_values"] == 0
    assert stats["mode"] == []
    assert stats["top_values"] == []


def test_analyze_constant_numeric_column():
    records = [
        {"sales": 100},
        {"sales": 100},
        {"sales": 100},
        {"sales": 100}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["data_type"] == "numeric"
    assert stats["mean"] == 100
    assert stats["median"] == 100
    assert stats["minimum"] == 100
    assert stats["maximum"] == 100
    assert stats["standard_deviation"] == 0
    assert stats["variance"] == 0
    assert stats["sum"] == 400
    assert stats["mode"] == [100.0]


def test_analyze_single_numeric_value():
    records = [
        {"sales": 500}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["data_type"] == "numeric"
    assert stats["count"] == 1
    assert stats["mean"] == 500
    assert stats["standard_deviation"] is None
    assert stats["variance"] is None


def test_analyze_duplicate_records():
    records = [
        {"product": "Laptop", "sales": 100},
        {"product": "Laptop", "sales": 100},
        {"product": "Mouse", "sales": 50}
    ]

    result = analyze_dataset(records)

    assert result["total_records"] == 3
    assert result["columns"]["product"]["count"] == 3
    assert result["columns"]["sales"]["count"] == 3
    assert result["columns"]["sales"]["sum"] == 250


def test_analyze_mixed_numeric_and_text_values():
    records = [
        {"value": 100},
        {"value": 200},
        {"value": "unknown"}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["value"]

    assert stats["data_type"] == "categorical"
    assert stats["count"] == 3
    assert stats["unique_values"] == 3


def test_analyze_numeric_column_with_missing_values():
    records = [
        {"sales": 100},
        {"sales": None},
        {"sales": 300},
        {"sales": 400}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["data_type"] == "numeric"
    assert stats["missing_values"] == 1
    assert stats["count"] == 3
    assert stats["mean"] == pytest.approx(266.6666667)
    assert stats["sum"] == 800


def test_analyze_large_numeric_values():
    records = [
        {"sales": 1_000_000_000},
        {"sales": 2_000_000_000},
        {"sales": 3_000_000_000}
    ]

    result = analyze_dataset(records)
    stats = result["columns"]["sales"]

    assert stats["data_type"] == "numeric"
    assert stats["minimum"] == 1_000_000_000
    assert stats["maximum"] == 3_000_000_000
    assert stats["sum"] == 6_000_000_000