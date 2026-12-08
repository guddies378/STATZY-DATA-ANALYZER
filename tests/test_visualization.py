import pandas as pd
import pytest

from app.analytics.visualization import (
    create_bar_chart,
    create_histogram,
    create_line_chart,
    create_correlation_heatmap
)


@pytest.fixture
def sample_dataframe():
    return pd.DataFrame({
        "date": [
            "2026-01-01",
            "2026-01-02",
            "2026-01-03"
        ],
        "product": [
            "Laptop",
            "Mouse",
            "Keyboard"
        ],
        "sales": [100, 200, 300],
        "quantity": [10, 20, 30]
    })


def test_create_bar_chart_with_value(sample_dataframe):
    fig = create_bar_chart(
        sample_dataframe,
        "product",
        "sales"
    )

    assert fig is not None
    assert fig.layout.title.text == "sales by product"
    assert len(fig.data) == 1


def test_create_bar_chart_without_value(sample_dataframe):
    fig = create_bar_chart(
        sample_dataframe,
        "product"
    )

    assert fig is not None
    assert fig.layout.title.text == "Count by product"
    assert len(fig.data) == 1


def test_create_bar_chart_missing_category(sample_dataframe):
    with pytest.raises(ValueError, match="Category column not found"):
        create_bar_chart(sample_dataframe, "unknown")


def test_create_bar_chart_missing_value(sample_dataframe):
    with pytest.raises(ValueError, match="Value column not found"):
        create_bar_chart(
            sample_dataframe,
            "product",
            "unknown"
        )


def test_create_histogram_success(sample_dataframe):
    fig = create_histogram(sample_dataframe, "sales")

    assert fig is not None
    assert fig.layout.title.text == "Distribution of sales"
    assert len(fig.data) == 1


def test_create_histogram_missing_column(sample_dataframe):
    with pytest.raises(ValueError, match="Column not found"):
        create_histogram(sample_dataframe, "unknown")


def test_create_histogram_non_numeric_column(sample_dataframe):
    with pytest.raises(ValueError, match="numeric column"):
        create_histogram(sample_dataframe, "product")


def test_create_line_chart_success(sample_dataframe):
    fig = create_line_chart(
        sample_dataframe,
        "date",
        "sales"
    )

    assert fig is not None
    assert fig.layout.title.text == "sales over time"
    assert len(fig.data) == 1


def test_create_line_chart_missing_date(sample_dataframe):
    with pytest.raises(ValueError, match="Date column not found"):
        create_line_chart(
            sample_dataframe,
            "unknown",
            "sales"
        )


def test_create_line_chart_missing_value(sample_dataframe):
    with pytest.raises(ValueError, match="Value column not found"):
        create_line_chart(
            sample_dataframe,
            "date",
            "unknown"
        )


def test_create_line_chart_without_valid_data():
    df = pd.DataFrame({
        "date": ["invalid", "also invalid"],
        "sales": ["unknown", "unavailable"]
    })

    with pytest.raises(
        ValueError,
        match="No valid date and numeric values available"
    ):
        create_line_chart(df, "date", "sales")


def test_create_correlation_heatmap_success(sample_dataframe):
    fig = create_correlation_heatmap(sample_dataframe)

    assert fig is not None
    assert fig.layout.title.text == "Correlation Heatmap"


def test_create_correlation_heatmap_insufficient_columns():
    df = pd.DataFrame({
        "sales": [100, 200, 300]
    })

    with pytest.raises(
        ValueError,
        match="At least two numeric columns are required"
    ):
        create_correlation_heatmap(df)