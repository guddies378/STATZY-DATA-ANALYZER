import pandas as pd
import pytest

from app.analytics.insights import (
    detect_numeric_columns,
    detect_outliers,
    detect_trends,
    explain_correlations,
    detect_data_quality_issues,
    generate_insights,
)


def test_detect_numeric_columns():
    df = pd.DataFrame({
        "sales": [100, 200, 300],
        "product": ["Laptop", "Phone", "Tablet"],
        "quantity": [1, 2, 3],
    })

    result = detect_numeric_columns(df)

    assert result == ["sales", "quantity"]


def test_detect_numeric_columns_skips_empty_column():
    df = pd.DataFrame({
        "sales": [100, 200, 300],
        "empty": [None, None, None],
    })

    result = detect_numeric_columns(df)

    assert result == ["sales"]


def test_detect_outliers():
    df = pd.DataFrame({
        "sales": [10, 11, 12, 13, 14, 1000]
    })

    result = detect_outliers(df, ["sales"])

    assert len(result) == 1
    assert result[0]["category"] == "outlier"
    assert result[0]["details"]["outlier_count"] == 1
    assert 1000.0 in result[0]["details"]["examples"]


def test_detect_outliers_skips_small_dataset():
    df = pd.DataFrame({
        "sales": [10, 20, 30]
    })

    result = detect_outliers(df, ["sales"])

    assert result == []


def test_detect_increasing_trend():
    df = pd.DataFrame({
        "date": [
            "2025-01-01",
            "2025-01-02",
            "2025-01-03",
        ],
        "sales": [100, 200, 300],
    })

    result = detect_trends(df, ["sales"])

    assert len(result) == 1
    assert result[0]["details"]["direction"] == "increasing"
    assert result[0]["details"]["percentage_change"] == 200.0


def test_detect_decreasing_trend():
    df = pd.DataFrame({
        "date": [
            "2025-01-01",
            "2025-01-02",
            "2025-01-03",
        ],
        "sales": [300, 200, 100],
    })

    result = detect_trends(df, ["sales"])

    assert len(result) == 1
    assert result[0]["details"]["direction"] == "decreasing"


def test_detect_trends_skips_stable_values():
    df = pd.DataFrame({
        "date": [
            "2025-01-01",
            "2025-01-02",
            "2025-01-03",
        ],
        "sales": [100, 100, 100],
    })

    result = detect_trends(df, ["sales"])

    assert result == []


def test_detect_positive_correlation():
    df = pd.DataFrame({
        "sales": [10, 20, 30, 40],
        "quantity": [1, 2, 3, 4],
    })

    result = explain_correlations(
        df,
        ["sales", "quantity"]
    )

    assert len(result) == 1
    assert result[0]["details"]["relationship"] == "positive"
    assert result[0]["details"]["correlation"] == 1.0


def test_detect_negative_correlation():
    df = pd.DataFrame({
        "sales": [10, 20, 30, 40],
        "returns": [40, 30, 20, 10],
    })

    result = explain_correlations(
        df,
        ["sales", "returns"]
    )

    assert len(result) == 1
    assert result[0]["details"]["relationship"] == "negative"


def test_detect_data_quality_issues():
    df = pd.DataFrame({
        "product": ["Laptop", "Phone", "Laptop"],
        "sales": [100, None, 100],
    })

    result = detect_data_quality_issues(df)

    titles = [item["title"] for item in result]

    assert any("Missing values" in title for title in titles)
    assert "Duplicate records detected" in titles


def test_generate_insights():
    records = [
        {"date": "2025-01-01", "sales": 100, "quantity": 1},
        {"date": "2025-01-02", "sales": 200, "quantity": 2},
        {"date": "2025-01-03", "sales": 300, "quantity": 3},
    ]

    result = generate_insights(records)

    assert "summary" in result
    assert "insights" in result
    assert result["summary"]["total_insights"] > 0
    assert result["summary"]["trend_insights"] == 2
    assert result["summary"]["correlation_insights"] == 1


def test_generate_insights_rejects_empty_dataset():
    with pytest.raises(ValueError, match="empty dataset"):
        generate_insights([])