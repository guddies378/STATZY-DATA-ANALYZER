
from io import BytesIO

import pandas as pd
import pytest

from app.analytics.analyzer import (
    clean_column_names,
    clean_text_values,
    detect_date_columns,
    read_dataset,
)


def test_read_csv_successfully():
    content = b"name,sales\nLaptop,45000\nPhone,25000"

    df = read_dataset(content, "sales.csv")

    assert len(df) == 2
    assert list(df.columns) == ["name", "sales"]
    assert df.loc[0, "name"] == "Laptop"
    assert df.loc[0, "sales"] == 45000


def test_read_excel_successfully():
    original_df = pd.DataFrame({
        "product": ["Laptop", "Phone"],
        "sales": [45000, 25000],
    })

    buffer = BytesIO()
    original_df.to_excel(buffer, index=False)

    df = read_dataset(buffer.getvalue(), "sales.xlsx")

    assert len(df) == 2
    assert list(df.columns) == ["product", "sales"]


def test_unsupported_file_format():
    with pytest.raises(ValueError, match="Unsupported file format"):
        read_dataset(b"some content", "sales.txt")


def test_empty_csv_is_rejected():
    with pytest.raises(ValueError):
        read_dataset(b"", "empty.csv")


def test_empty_dataset_is_rejected():
    content = b"name,sales\n"

    with pytest.raises(ValueError, match="empty"):
        read_dataset(content, "empty.csv")


def test_clean_column_names():
    df = pd.DataFrame(
        [["Laptop", 45000]],
        columns=[" product ", "sales\t"]
    )

    result = clean_column_names(df)

    assert list(result.columns) == ["product", "sales"]


def test_clean_text_values():
    df = pd.DataFrame({
        "product": [" Laptop ", "\tPhone\t", "   "],
        "sales": [45000, 25000, 10000],
    })

    result = clean_text_values(df)

    assert result.loc[0, "product"] == "Laptop"
    assert result.loc[1, "product"] == "Phone"
    assert pd.isna(result.loc[2, "product"])
    assert result["sales"].tolist() == [45000, 25000, 10000]


def test_detect_date_columns():
    df = pd.DataFrame({
        "date": [
            "2025-01-01",
            "2025-01-02",
            "2025-01-03",
        ],
        "product": ["Laptop", "Phone", "Tablet"],
    })

    result = detect_date_columns(df)

    assert pd.api.types.is_datetime64_any_dtype(result["date"])
    assert pd.api.types.is_string_dtype(result["product"])


def test_invalid_date_text_is_not_converted():
    df = pd.DataFrame({
        "description": [
            "Laptop model A",
            "Phone model B",
            "Tablet model C",
        ]
    })

    result = detect_date_columns(df)

    assert pd.api.types.is_string_dtype(result["description"])
    assert result["description"].tolist() == [
        "Laptop model A",
        "Phone model B",
        "Tablet model C",
    ]
