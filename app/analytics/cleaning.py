
import pandas as pd
import numpy as np


def records_to_dataframe(records):
    """Convert dataset records into a validated DataFrame."""

    if not records:
        raise ValueError(
            "Cannot analyze or clean an empty dataset."
        )

    df = pd.DataFrame(records)

    if df.empty or len(df.columns) == 0:
        raise ValueError(
            "The dataset does not contain usable columns."
        )

    return df


def inspect_data_quality(records):
    """Generate a data quality report without modifying records."""

    df = records_to_dataframe(records)

    total_rows = len(df)
    total_columns = len(df.columns)

    column_reports = []

    for column in df.columns:
        missing_count = int(df[column].isna().sum())

        column_reports.append({
            "column": str(column),
            "data_type": str(df[column].dtype),
            "missing_count": missing_count,
            "missing_percentage": round(
                (missing_count / total_rows) * 100,
                2
            ),
            "unique_values": int(
                df[column].nunique(dropna=True)
            )
        })

    total_missing = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())

    return {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_missing_values": total_missing,
        "duplicate_rows": duplicate_count,
        "columns": column_reports
    }


def clean_dataset(
    records,
    missing_strategies=None,
    remove_duplicates=False,
    trim_whitespace=True
):
    """
    Clean a separate DataFrame copy.

    Supported missing-value strategies:
    - keep
    - drop_rows
    - mean
    - median
    - mode
    - zero
    - empty_string
    - custom

    Custom strategies use:
    {"method": "custom", "value": "your value"}
    """

    df = records_to_dataframe(records).copy(deep=True)

    if missing_strategies is None:
        missing_strategies = {}

    # 1. Trim unnecessary whitespace.
    if trim_whitespace:

        for column in df.columns:

            if (
                pd.api.types.is_object_dtype(df[column])
                or pd.api.types.is_string_dtype(df[column])
            ):

                df[column] = df[column].apply(
                    lambda value: (
                        value.replace("\t", "").strip()
                        if isinstance(value, str)
                        else value
                    )
                )

                df[column] = df[column].replace(
                    "",
                    pd.NA
                )

    # 2. Apply missing-value strategies.
    for column, configuration in missing_strategies.items():

        if column not in df.columns:
            raise ValueError(
                f"Column '{column}' does not exist."
            )

        if isinstance(configuration, str):
            method = configuration
            custom_value = None

        elif isinstance(configuration, dict):
            method = configuration.get("method", "keep")
            custom_value = configuration.get("value")

        else:
            raise ValueError(
                f"Invalid cleaning configuration for '{column}'."
            )

        if method not in [
            "keep",
            "drop_rows",
            "mean",
            "median",
            "mode",
            "zero",
            "empty_string",
            "custom"
        ]:
            raise ValueError(
                f"Unsupported missing-value strategy: {method}"
            )

        if method == "keep":
            continue

        if method == "drop_rows":

            df = df.dropna(
                subset=[column]
            )

        elif method in ["mean", "median"]:
            numeric_column = pd.to_numeric(
                df[column],
                errors="coerce"
            )

            numeric_column = numeric_column.replace(
                [np.inf, -np.inf],
                pd.NA
            )

            original_values = df[column].dropna()

            if (
                original_values.empty
                or numeric_column.loc[original_values.index].isna().any()
            ):
                raise ValueError(
                    f"Column '{column}' must be numeric "
                    f"to use {method}."
                )

            fill_value = (
                numeric_column.mean()
                if method == "mean"
                else numeric_column.median()
            )

            if pd.isna(fill_value):
                raise ValueError(
                    f"Cannot calculate {method} for "
                    f"column '{column}'."
                )

            df[column] = numeric_column.fillna(fill_value)

        elif method == "mode":

            modes = df[column].mode(dropna=True)

            if modes.empty:
                raise ValueError(
                    f"Cannot calculate mode for column '{column}'."
                )

            df[column] = df[column].fillna(
                modes.iloc[0]
            )

        elif method == "zero":

            df[column] = df[column].fillna(0)

        elif method == "empty_string":

            df[column] = df[column].fillna("")

        elif method == "custom":

            if custom_value is None:
                raise ValueError(
                    f"A custom fill value is required for '{column}'."
                )

            df[column] = df[column].fillna(
                custom_value
            )

    # 3. Remove duplicate rows.
    if remove_duplicates:

        df = df.drop_duplicates(
            keep="first"
        )

    return df.reset_index(drop=True)
