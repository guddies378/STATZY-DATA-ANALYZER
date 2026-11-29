
import pandas as pd
import re
from io import BytesIO


def clean_column_names(df):
    """Clean column names."""
    df.columns = [
        str(column).strip().replace("\t", "").replace("\n", " ")
        for column in df.columns
    ]

    return df


def clean_text_values(df):
    """Remove unnecessary whitespace from text values."""
    for column in df.columns:
        if (
            pd.api.types.is_object_dtype(df[column])
            or pd.api.types.is_string_dtype(df[column])
        ):
            df[column] = df[column].apply(
                lambda value: (
                    value.strip().replace("\t", "").strip()
                    if isinstance(value, str)
                    else value
                )
            )

            df[column] = df[column].replace("", pd.NA)

    return df


def detect_date_columns(df):
    """Automatically detect columns containing dates."""

    date_patterns = [
        r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$",
        r"^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}$",
        r"^[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}$"
    ]

    for column in df.columns:

        if pd.api.types.is_datetime64_any_dtype(df[column]):
            continue

        if not (
            pd.api.types.is_object_dtype(df[column])
            or pd.api.types.is_string_dtype(df[column])
        ):
            continue

        non_missing = df[column].dropna().astype(str).str.strip()

        if non_missing.empty:
            continue

        column_name = str(column).lower()

        has_date_name = any(
            keyword in column_name
            for keyword in ["date", "datetime", "timestamp"]
        )

        date_like_rate = non_missing.apply(
            lambda value: any(
                re.match(pattern, value)
                for pattern in date_patterns
            )
        ).mean()

        if not has_date_name and date_like_rate < 0.80:
            continue

        parsed_dates = pd.to_datetime(
            df[column],
            errors="coerce",
            format="mixed"
        )

        success_rate = parsed_dates.loc[non_missing.index].notna().mean()

        if success_rate >= 0.80:
            df[column] = parsed_dates

    return df


def read_dataset(file_content, filename):
    """Read and clean CSV or Excel datasets."""

    extension = filename.lower().split(".")[-1]

    if extension == "csv":
        df = pd.read_csv(BytesIO(file_content))

    elif extension in ["xlsx", "xls"]:
        df = pd.read_excel(
            BytesIO(file_content),
            engine="openpyxl"
        )

    else:
        raise ValueError(
            "Unsupported file format. Upload CSV or Excel."
        )

    if df is None or df.empty:
        raise ValueError("The uploaded dataset is empty.")

    if len(df.columns) == 0:
        raise ValueError("The dataset has no columns.")

    df = clean_column_names(df)
    df = clean_text_values(df)
    df = detect_date_columns(df)

    return df
