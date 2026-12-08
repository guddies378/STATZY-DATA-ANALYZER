import pandas as pd


def detect_datetime_column(column, series):
    """Determine whether a column contains date/time values."""

    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")

    if not (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
    ):
        return None

    non_missing = series.dropna().astype(str).str.strip()

    if non_missing.empty:
        return None

    column_name = str(column).lower()

    has_date_name = any(
        keyword in column_name
        for keyword in ["date", "datetime", "timestamp"]
    )

    date_pattern = (
        r"^(?:"
        r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}"
        r"|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
        r"|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}"
        r")$"
    )

    date_like_rate = non_missing.str.match(
        date_pattern
    ).mean()

    if not has_date_name and date_like_rate < 0.80:
        return None

    parsed_dates = pd.to_datetime(
        series,
        errors="coerce",
        format="mixed"
    )

    success_rate = parsed_dates.loc[
        non_missing.index
    ].notna().mean()

    if success_rate >= 0.80:
        return parsed_dates

    return None


def analyze_dataset(records):
    """Generate descriptive statistics for a dataset."""

    if not records:
        raise ValueError("This dataset contains no records.")

    df = pd.DataFrame(records)

    results = {
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "columns": {},
        "correlations": {}
    }

    numeric_columns = []

    for column in df.columns:

        series = df[column]
        non_missing = series.dropna()

        # Common information for every column
        column_result = {
            "data_type": "categorical",
            "missing_values": int(series.isna().sum()),
            "unique_values": int(series.nunique())
        }

        # 1. Detect date/time columns
        date_series = detect_datetime_column(column, series)

        if date_series is not None:

            valid_dates = date_series.dropna()

            column_result.update({
                "data_type": "datetime",
                "count": int(valid_dates.count()),
                "earliest": (
                    valid_dates.min().isoformat()
                    if not valid_dates.empty else None
                ),
                "latest": (
                    valid_dates.max().isoformat()
                    if not valid_dates.empty else None
                ),
                "range_days": (
                    int(
                        (valid_dates.max() - valid_dates.min()).days
                    )
                    if len(valid_dates) > 1 else 0
                )
            })

        else:

            # 2. Detect numeric columns
            numeric_series = pd.to_numeric(
                non_missing,
                errors="coerce"
            )

            is_numeric = (
                len(non_missing) > 0
                and numeric_series.notna().all()
            )

            if is_numeric:

                numeric_columns.append(column)
                values = numeric_series

                # Calculate descriptive statistics once
                descriptive = values.describe()

                # Calculate mode
                mode_counts = values.value_counts()

                modes = (
                    mode_counts[mode_counts == mode_counts.max()].index.tolist()
                    if not mode_counts.empty and mode_counts.max() > 1
                    else []
                )

                column_result.update({
                    "data_type": "numeric",
                    "count": int(descriptive["count"]),
                    "mean": float(descriptive["mean"]),
                    "median": float(values.median()),
                    "mode": [float(value) for value in modes],
                    "minimum": float(descriptive["min"]),
                    "maximum": float(descriptive["max"]),
                    "standard_deviation": (
                        float(descriptive["std"])
                        if len(values) > 1 else None
                    ),
                    "variance": (
                        float(values.var())
                        if len(values) > 1 else None
                    ),
                    "sum": float(values.sum()),
                    "quartiles": {
                        "25%": float(descriptive["25%"]),
                        "50%": float(descriptive["50%"]),
                        "75%": float(descriptive["75%"])
                    }
                })

            else:

                # 3. Categorical statistics
                mode_counts = non_missing.value_counts()

                modes = (
                    mode_counts[mode_counts == mode_counts.max()].index.tolist()
                    if not mode_counts.empty and mode_counts.max() > 1
                    else []
                )

                top_values = [
                    {
                        "value": str(value),
                        "count": int(count)
                    }
                    for value, count in mode_counts.head(5).items()
                ]

                column_result.update({
                    "data_type": "categorical",
                    "count": int(non_missing.count()),
                    "mode": [str(value) for value in modes],
                    "top_values": top_values
                })

        results["columns"][column] = column_result

    # 4. Calculate correlations between numeric columns
    if len(numeric_columns) >= 2:

        numeric_df = df[numeric_columns].apply(
            pd.to_numeric,
            errors="coerce"
        )

        correlation_df = numeric_df.corr()

        results["correlations"] = {
            column: {
                other_column: (
                    None if pd.isna(value) else float(value)
                )
                for other_column, value in row.items()
            }
            for column, row in correlation_df.iterrows()
        }

    return results
